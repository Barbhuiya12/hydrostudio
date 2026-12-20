"""FastAPI server powering the interactive HydroStudio web workbench."""
from __future__ import annotations

from dataclasses import asdict
import io
from pathlib import Path
import re
import tempfile
import threading
import webbrowser
import zipfile

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
import numpy as np
import pandas as pd

from .. import __version__
from ..calibration import CalibrationConfig, calibrate
from ..data import Basin
from ..models import get_model, list_models
from ..report import export_report
from ..samples import list_samples, load_sample
from ..sensitivity import morris_sensitivity, sobol_sensitivity
from ..water_use import (
    WaterDemand,
    WaterUseConfig,
    domestic_demand,
    irrigation_demand,
    simulate_water_use,
)
from .analytics import (
    basin_series,
    basin_summary,
    compute_diagnostics,
    recommended_warmup,
    sanitize_json,
)
from .schemas import (
    CalibrateRequest,
    CompareRequest,
    CsvImportRequest,
    LoadSampleRequest,
    SensitivityRequest,
    SimulateRequest,
    WaterUseSimulateRequest,
)
from .state import AppState


STATIC_DIR = Path(__file__).parent / "static"


_COLUMN_CANDIDATES: dict[str, tuple[str, ...]] = {
    "date": ("date", "datetime", "time", "timestamp", "day", "period"),
    "precipitation": ("precipitation", "precip", "prec", "prcp", "rain", "rainfall", "p"),
    "pet": ("pet", "et0", "eto", "evap", "evapotranspiration", "ep", "e"),
    "qobs": ("qobs", "q_obs", "qt", "q", "flow", "discharge", "streamflow", "runoff", "obs"),
    "temperature": ("temperature", "tmean", "temp", "tavg", "tair", "t2m", "t"),
}


def _guess_mapping(columns: list[str]) -> dict[str, str | None]:
    normalized = {col: re.sub(r"[^a-z0-9_]", "", col.strip().lower()) for col in columns}
    used: set[str] = set()
    mapping: dict[str, str | None] = {}
    for canonical, candidates in _COLUMN_CANDIDATES.items():
        match = None
        for cand in candidates:
            for col in columns:
                if col in used:
                    continue
                if normalized[col] == cand:
                    match = col
                    break
            if match:
                break
        if match is None:
            for cand in candidates:
                if len(cand) < 3:
                    continue
                for col in columns:
                    if col in used:
                        continue
                    if cand in normalized[col]:
                        match = col
                        break
                if match:
                    break
        mapping[canonical] = match
        if match:
            used.add(match)
    return mapping


def _infer_timestep(frame: pd.DataFrame, date_col: str | None) -> str:
    if not date_col or date_col not in frame.columns or len(frame) < 2:
        return "daily"
    try:
        dates = pd.DatetimeIndex(pd.to_datetime(frame[date_col].iloc[:30])).sort_values().as_unit("ns")
        diffs = np.diff(dates.asi8) / (86400.0 * 1e9)
        median_days = float(np.median(diffs))
        if median_days >= 300:
            return "annual"
        if median_days >= 20:
            return "monthly"
        return "daily"
    except Exception:
        return "daily"


def _normalize_bounds(raw_bounds: dict[str, list[float]] | None) -> dict[str, tuple[float, float]] | None:
    if not raw_bounds:
        return None
    normalized: dict[str, tuple[float, float]] = {}
    for key, pair in raw_bounds.items():
        if len(pair) != 2:
            raise ValueError(f"Bounds for {key!r} must have exactly [min, max].")
        normalized[key] = (float(pair[0]), float(pair[1]))
    return normalized


def _split_indices(basin: Basin, config: CalibrationConfig) -> tuple[int, int | None]:
    n = len(basin.dates)
    end = n
    if config.calibration_end:
        end = int(basin.dates.searchsorted(pd.Timestamp(config.calibration_end), side="right"))
    elif config.calibration_fraction is not None:
        end = int(n * config.calibration_fraction)
    v_start = None
    if end < n:
        if config.validation_start:
            v_start = int(basin.dates.searchsorted(pd.Timestamp(config.validation_start), side="left"))
        else:
            v_start = end
    return end, v_start


def _build_water_use_simulation(basin: Basin, req: WaterUseSimulateRequest):
    if basin.timestep != "daily":
        raise ValueError("Water-use accounting requires a daily catchment.")
    model = get_model(req.model)
    natural_mm = model.simulate(basin, req.parameters)
    n = len(basin.dates) if req.max_days is None else min(len(basin.dates), req.max_days)
    dates = basin.dates[:n]
    precip = basin.precipitation[:n]
    pet = basin.pet[:n]
    natural_m3d = natural_mm[:n] * basin.area_km2 * 1000.0

    demands: list[WaterDemand] = []
    for spec in req.sectors:
        if spec.sector_type == "domestic":
            if spec.population is not None:
                demand_val = domestic_demand(
                    spec.population, litres_per_person_day=spec.litres_per_person_day
                )
            else:
                demand_val = spec.demand_m3_day if spec.demand_m3_day is not None else 0.0
        elif spec.sector_type == "irrigation":
            if spec.irrigated_area_km2 is not None:
                demand_val = irrigation_demand(
                    pet,
                    precip,
                    irrigated_area_km2=spec.irrigated_area_km2,
                    crop_coefficient=spec.crop_coefficient,
                    efficiency=spec.efficiency,
                    effective_rainfall_fraction=spec.effective_rainfall_fraction,
                )
            else:
                demand_val = spec.demand_m3_day if spec.demand_m3_day is not None else 0.0
        else:
            demand_val = spec.demand_m3_day if spec.demand_m3_day is not None else 0.0

        demands.append(
            WaterDemand(
                name=spec.name.strip(),
                demand=demand_val,
                source=spec.source,
                priority=spec.priority,
                consumption_fraction=spec.consumption_fraction,
                groundwater_return_fraction=spec.groundwater_return_fraction,
                return_delay_days=spec.return_delay_days,
                max_withdrawal=np.inf if spec.max_withdrawal is None else spec.max_withdrawal,
            )
        )

    config = WaterUseConfig(
        allocation=req.allocation,
        environmental_flow=req.environmental_flow,
        pumping_capacity=np.inf if req.pumping_capacity is None else req.pumping_capacity,
        external_recharge=req.external_recharge,
        baseflow_fraction=req.baseflow_fraction,
        groundwater_recession=req.groundwater_recession,
        groundwater_initial=req.groundwater_initial,
        groundwater_capacity=np.inf if req.groundwater_capacity is None else req.groundwater_capacity,
        reservoir_capacity=req.reservoir_capacity,
        reservoir_initial=req.reservoir_initial,
        reservoir_release=np.inf if req.reservoir_release is None else req.reservoir_release,
        reservoir_evaporation=req.reservoir_evaporation,
    )
    result = simulate_water_use(dates, natural_m3d, demands, config)
    return result, dates, natural_m3d, model, config


def _safe_filename(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "_", text)[:60] or "basin"


def create_app() -> FastAPI:
    app = FastAPI(title="HydroStudio", version=__version__)
    state = AppState()
    app.state.hydrostudio = state

    @app.get("/api/health")
    def health():
        return {
            "status": "ok",
            "version": __version__,
            "python_models": len(list_models(include_optional=False)),
            "total_models": len(list_models(include_optional=True)),
            "samples": len(list_samples()),
            "loaded_basins": len(state.list_basin_entries()),
        }

    @app.get("/api/models")
    def api_models(include_optional: bool = Query(default=False)):
        items = list_models(include_optional=include_optional)
        enriched = []
        for item in items:
            m = get_model(item["name"])
            enriched.append({
                **item,
                "temperature_required": bool(m.temperature_required),
                "category": item["timestep"],
            })
        return sanitize_json(enriched)

    @app.get("/api/samples")
    def api_samples():
        return list_samples()

    @app.post("/api/samples/load")
    def api_load_sample(req: LoadSampleRequest):
        try:
            basin = load_sample(req.sample_id)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        meta = next(item for item in list_samples() if item["id"] == req.sample_id)
        state.set_basin(basin, source="sample", label=meta["name"])
        return {
            "summary": basin_summary(basin, source="sample", label=meta["name"]),
            "series": basin_series(basin, unit="mm"),
        }

    @app.get("/api/basins")
    def api_list_basins():
        return [
            basin_summary(entry["basin"], source=entry["source"], label=entry["label"])
            for entry in state.list_basin_entries()
        ]

    @app.get("/api/basins/{basin_id}")
    def api_get_basin(basin_id: str, unit: str = Query(default="mm")):
        try:
            entry = state.get_basin_entry(basin_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        try:
            series = basin_series(entry["basin"], unit=unit)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {
            "summary": basin_summary(entry["basin"], source=entry["source"], label=entry["label"]),
            "series": series,
        }

    @app.delete("/api/basins/{basin_id}")
    def api_delete_basin(basin_id: str):
        try:
            state.delete_basin(basin_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {"deleted": basin_id}

    @app.post("/api/basins/upload-preview")
    async def api_upload_preview(file: UploadFile = File(...)):
        raw = await file.read()
        if not raw:
            raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")
        try:
            frame = pd.read_csv(io.BytesIO(raw))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Could not parse CSV: {exc}") from exc
        if frame.empty or len(frame.columns) < 2:
            raise HTTPException(status_code=400, detail="CSV must contain at least 2 columns and 1 data row.")
        columns = [str(c) for c in frame.columns]
        mapping = _guess_mapping(columns)
        suggested_timestep = _infer_timestep(frame, mapping.get("date"))
        preview_df = frame.head(8).astype(object).where(pd.notna(frame.head(8)), None)
        preview_rows = [
            {str(k): (v.item() if hasattr(v, "item") else v) for k, v in row.items()}
            for row in preview_df.to_dict(orient="records")
        ]
        filename = file.filename or "uploaded.csv"
        upload_id = state.store_upload(filename, raw)
        return sanitize_json({
            "upload_id": upload_id,
            "filename": filename,
            "columns": columns,
            "row_count": len(frame),
            "preview_rows": preview_rows,
            "suggested_mapping": mapping,
            "suggested_timestep": suggested_timestep,
        })

    @app.post("/api/basins/import")
    def api_import_csv(req: CsvImportRequest):
        try:
            upload = state.get_upload(req.upload_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        try:
            frame = pd.read_csv(io.BytesIO(upload["data"]))
            # Keep only mapped columns and rename CSV headers -> canonical names
            required = {"date", "precipitation", "pet"}
            missing_req = [key for key in required if not req.columns.get(key)]
            if missing_req:
                raise ValueError(f"Please map required columns: {', '.join(missing_req)}")
            rename_map: dict[str, str] = {}
            selected_cols: list[str] = []
            for canonical in ("date", "precipitation", "pet", "qobs", "temperature"):
                source_col = req.columns.get(canonical)
                if not source_col:
                    continue
                if source_col not in frame.columns:
                    raise ValueError(f"Column {source_col!r} not found in CSV.")
                if source_col in rename_map:
                    raise ValueError(f"CSV column {source_col!r} is mapped more than once.")
                rename_map[source_col] = canonical
                selected_cols.append(source_col)
            subset = frame[selected_cols].copy()
            basin = Basin.from_frame(
                subset,
                basin_id=req.basin_id.strip(),
                area_km2=req.area_km2,
                latitude=req.latitude,
                timestep=req.timestep,
                q_unit=req.q_unit,
                columns=rename_map,
            )
        except (ValueError, KeyError, TypeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        label = (req.label or upload["filename"].rsplit(".", 1)[0] or basin.basin_id).strip()
        state.set_basin(basin, source="upload", label=label)
        return {
            "summary": basin_summary(basin, source="upload", label=label),
            "series": basin_series(basin, unit=req.q_unit),
        }

    @app.post("/api/simulate")
    def api_simulate(req: SimulateRequest):
        try:
            entry = state.get_basin_entry(req.basin_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        basin: Basin = entry["basin"]
        try:
            model = get_model(req.model)
            resolved_params = model.parameters(req.parameters)
            qsim_mm = model.simulate(basin, resolved_params)
            diagnostics = compute_diagnostics(basin, qsim_mm, warmup=req.warmup, unit=req.unit)
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return sanitize_json({
            "basin_id": basin.basin_id,
            "model": model.name,
            "variant": model.variant,
            "parameters": resolved_params,
            "defaults": model.defaults,
            "bounds": model.bounds,
            "diagnostics": diagnostics,
        })

    @app.post("/api/simulate/export-csv")
    def api_simulate_export_csv(req: SimulateRequest):
        try:
            entry = state.get_basin_entry(req.basin_id)
            basin: Basin = entry["basin"]
            model = get_model(req.model)
            qsim_mm = model.simulate(basin, req.parameters)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        df = pd.DataFrame({
            "date": basin.dates.strftime("%Y-%m-%d"),
            "precipitation_mm": basin.precipitation,
            "pet_mm": basin.pet,
            "qobs_mm": basin.qobs if basin.qobs is not None else np.nan,
            "qsim_mm": qsim_mm,
            "qobs_m3s": basin.to_m3s(basin.qobs) if basin.qobs is not None else np.nan,
            "qsim_m3s": basin.to_m3s(qsim_mm),
        })
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        filename = f"hydrostudio-{_safe_filename(basin.basin_id)}-{model.name}-sim.csv"
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @app.post("/api/calibrate")
    def api_calibrate(req: CalibrateRequest):
        try:
            entry = state.get_basin_entry(req.basin_id)
            basin: Basin = entry["basin"]
            model = get_model(req.model)
            model.validate_basin(basin)
            if basin.qobs is None:
                raise ValueError(f"Basin {basin.basin_id!r} has no observed discharge for calibration.")
            bounds = _normalize_bounds(req.bounds)
            cal_fraction = None if req.calibration_end else req.calibration_fraction
            config = CalibrationConfig(
                method=req.method,
                objective=req.objective,
                warmup=req.warmup,
                calibration_end=req.calibration_end,
                calibration_fraction=cal_fraction,
                validation_start=req.validation_start,
                seed=req.seed,
                maxiter=req.maxiter,
                popsize=req.popsize,
                samples=req.samples,
                polish=req.polish,
                bounds=bounds,
                fixed=dict(req.fixed),
            )
            # Validate split/bounds early before launching background job
            _split_indices(basin, config)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        job_id = state.create_job(
            "calibrate",
            meta={"basin_id": basin.basin_id, "model": model.name, "method": req.method, "starts": req.starts},
        )

        def worker():
            state.update_job(job_id, status="running", message="Initializing calibration...", progress_pct=2.0)
            try:
                trials = []
                seeds = [config.seed + i for i in range(req.starts)]
                combined_history = []
                for start_idx, seed_val in enumerate(seeds):
                    trial_cfg = CalibrationConfig(**{**asdict(config), "seed": seed_val})

                    def on_progress(event, s_idx=start_idx, s_val=seed_val):
                        if "generation" in event:
                            denom = max(1, config.maxiter)
                            local_frac = min(1.0, event["generation"] / denom)
                        else:
                            denom = max(1, config.samples)
                            local_frac = min(1.0, event.get("evaluation", 0) / denom)
                        pct = 5.0 + 90.0 * ((s_idx + local_frac) / req.starts)
                        entry_ev = {**event, "start": s_idx + 1, "seed": s_val}
                        combined_history.append(entry_ev)
                        state.append_progress(
                            job_id,
                            entry_ev,
                            progress_pct=pct,
                            message=(
                                f"Start {s_idx + 1}/{req.starts} · "
                                f"loss = {event['loss']:.4f}"
                            ),
                        )

                    fit_trial = calibrate(basin, model, trial_cfg, progress=on_progress)
                    trials.append(fit_trial)

                best_fit = min(trials, key=lambda r: r.objective_loss)
                cal_end_idx, val_start_idx = _split_indices(basin, config)
                diagnostics = compute_diagnostics(
                    basin,
                    best_fit.simulated,
                    warmup=config.warmup,
                    unit=req.unit,
                    calibration_end_idx=cal_end_idx,
                    validation_start_idx=val_start_idx,
                )
                with state.lock:
                    state.calibrations[job_id] = {
                        "basin": basin,
                        "fit": best_fit,
                        "model": model.name,
                    }
                payload = {
                    "job_id": job_id,
                    "basin_id": basin.basin_id,
                    "model": best_fit.model,
                    "variant": best_fit.variant,
                    "parameters": best_fit.parameters,
                    "defaults": model.defaults,
                    "bounds": model.bounds,
                    "objective": config.objective,
                    "objective_loss": best_fit.objective_loss,
                    "calibration_metrics": best_fit.calibration_metrics,
                    "validation_metrics": best_fit.validation_metrics,
                    "evaluations": best_fit.evaluations,
                    "elapsed_seconds": best_fit.elapsed_seconds,
                    "converged": best_fit.converged,
                    "message": best_fit.message,
                    "history": best_fit.history,
                    "all_history": combined_history,
                    "trials": [
                        {
                            "start": idx + 1,
                            "seed": seeds[idx],
                            "objective_loss": t.objective_loss,
                            "calibration_metrics": t.calibration_metrics,
                            "validation_metrics": t.validation_metrics,
                            "evaluations": t.evaluations,
                            "elapsed_seconds": t.elapsed_seconds,
                            "converged": t.converged,
                            "parameters": t.parameters,
                            "is_best": t is best_fit,
                        }
                        for idx, t in enumerate(trials)
                    ],
                    "diagnostics": diagnostics,
                }
                state.update_job(
                    job_id,
                    status="completed",
                    progress_pct=100.0,
                    message=f"Completed in {best_fit.elapsed_seconds:.2f}s (loss={best_fit.objective_loss:.4f})",
                    result=payload,
                )
            except Exception as exc:
                state.update_job(job_id, status="failed", error=f"{type(exc).__name__}: {exc}", message=str(exc))

        state.executor.submit(worker)
        return {"job_id": job_id, "status": "pending"}

    @app.get("/api/jobs")
    def api_list_jobs():
        return state.list_jobs()

    @app.get("/api/jobs/{job_id}")
    def api_get_job(job_id: str):
        try:
            return state.get_job(job_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/calibrations/{job_id}/export-zip")
    def api_export_calibration_zip(job_id: str):
        with state.lock:
            record = state.calibrations.get(job_id)
        if record is None:
            raise HTTPException(status_code=404, detail=f"Calibration result {job_id!r} not found.")
        basin: Basin = record["basin"]
        fit = record["fit"]
        model_name: str = record["model"]
        mem = io.BytesIO()
        with tempfile.TemporaryDirectory(prefix="hydrostudio-export-") as tmpdir:
            root = Path(tmpdir)
            fit.export(root / "fit")
            export_report(basin, fit, root / "report", model=model_name)
            with zipfile.ZipFile(mem, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
                for path in sorted(root.rglob("*")):
                    if path.is_file():
                        zf.write(path, arcname=path.relative_to(root).as_posix())
        mem.seek(0)
        filename = f"hydrostudio-{_safe_filename(basin.basin_id)}-{model_name}-report.zip"
        return StreamingResponse(
            mem,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @app.post("/api/compare")
    def api_compare(req: CompareRequest):
        entries = []
        for bid in req.basin_ids:
            try:
                entries.append(state.get_basin_entry(bid))
            except KeyError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
        for name in req.models:
            try:
                get_model(name)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

        job_id = state.create_job(
            "compare",
            meta={"basin_ids": req.basin_ids, "models": req.models, "method": req.method},
        )

        def worker():
            state.update_job(job_id, status="running", message="Running model comparison...", progress_pct=2.0)
            try:
                total_pairs = len(entries) * len(req.models)
                done = 0
                leaderboard = []
                errors = []
                hydrographs: dict[str, dict] = {}
                for entry in entries:
                    basin: Basin = entry["basin"]
                    qobs_plot = (basin.to_m3s(basin.qobs) if req.unit == "m3/s" else basin.qobs) if basin.qobs is not None else None
                    hydrographs[basin.basin_id] = {
                        "basin_id": basin.basin_id,
                        "label": entry["label"],
                        "unit": req.unit,
                        "dates": [d.strftime("%Y-%m-%d") for d in basin.dates],
                        "qobs": qobs_plot,
                        "models": {},
                    }
                    warmup = req.warmup if req.warmup is not None else recommended_warmup(basin)
                    cfg = CalibrationConfig(
                        method=req.method,
                        objective=req.objective,
                        warmup=warmup,
                        calibration_fraction=req.calibration_fraction,
                        maxiter=req.maxiter,
                        popsize=req.popsize,
                        samples=req.samples,
                        seed=req.seed,
                    )
                    for model_name in req.models:
                        done += 1
                        pct = 5.0 + 90.0 * (done / max(1, total_pairs))
                        try:
                            model = get_model(model_name)
                            model.validate_basin(basin)
                            fit = calibrate(basin, model, cfg)
                            qsim_plot = basin.to_m3s(fit.simulated) if req.unit == "m3/s" else fit.simulated
                            hydrographs[basin.basin_id]["models"][model.name] = qsim_plot
                            row = {
                                "basin_id": basin.basin_id,
                                "basin_label": entry["label"],
                                "model": model.name,
                                "status": "ok",
                                "converged": fit.converged,
                                "objective_loss": fit.objective_loss,
                                "cal_nse": fit.calibration_metrics.get("nse"),
                                "cal_kge": fit.calibration_metrics.get("kge"),
                                "cal_rmse": fit.calibration_metrics.get("rmse"),
                                "cal_log_nse": fit.calibration_metrics.get("log_nse"),
                                "val_nse": fit.validation_metrics.get("nse") if fit.validation_metrics else None,
                                "val_kge": fit.validation_metrics.get("kge") if fit.validation_metrics else None,
                                "val_rmse": fit.validation_metrics.get("rmse") if fit.validation_metrics else None,
                                "val_log_nse": fit.validation_metrics.get("log_nse") if fit.validation_metrics else None,
                                "evaluations": fit.evaluations,
                                "elapsed_seconds": fit.elapsed_seconds,
                                "parameters": fit.parameters,
                                "error": None,
                            }
                            leaderboard.append(row)
                        except Exception as exc:
                            err_msg = f"{type(exc).__name__}: {exc}"
                            errors.append({"basin_id": basin.basin_id, "model": model_name, "error": err_msg})
                            leaderboard.append({
                                "basin_id": basin.basin_id,
                                "basin_label": entry["label"],
                                "model": model_name,
                                "status": "error",
                                "converged": False,
                                "objective_loss": None,
                                "cal_nse": None,
                                "cal_kge": None,
                                "cal_rmse": None,
                                "cal_log_nse": None,
                                "val_nse": None,
                                "val_kge": None,
                                "val_rmse": None,
                                "val_log_nse": None,
                                "evaluations": 0,
                                "elapsed_seconds": 0.0,
                                "parameters": {},
                                "error": err_msg,
                            })
                        state.append_progress(
                            job_id,
                            {"completed": done, "total": total_pairs, "basin_id": basin.basin_id, "model": model_name},
                            progress_pct=pct,
                            message=f"Completed {done}/{total_pairs}: {basin.basin_id} · {model_name}",
                        )

                def sort_key(r):
                    if r["status"] != "ok":
                        return (1, float("inf"))
                    score = r["val_nse"] if r["val_nse"] is not None else r["cal_nse"]
                    if score is None:
                        return (0, float("inf"))
                    return (0, -float(score))

                leaderboard.sort(key=sort_key)
                state.update_job(
                    job_id,
                    status="completed",
                    progress_pct=100.0,
                    message=f"Compared {total_pairs} basin/model runs",
                    result={"leaderboard": leaderboard, "errors": errors, "hydrographs": hydrographs, "unit": req.unit},
                )
            except Exception as exc:
                state.update_job(job_id, status="failed", error=f"{type(exc).__name__}: {exc}", message=str(exc))

        state.executor.submit(worker)
        return {"job_id": job_id, "status": "pending"}

    @app.post("/api/sensitivity")
    def api_sensitivity(req: SensitivityRequest):
        try:
            entry = state.get_basin_entry(req.basin_id)
            basin: Basin = entry["basin"]
            model = get_model(req.model)
            model.validate_basin(basin)
            if basin.qobs is None:
                raise ValueError(f"Basin {basin.basin_id!r} has no observed discharge for sensitivity analysis.")
            bounds = _normalize_bounds(req.bounds)
            config = CalibrationConfig(
                objective=req.objective,
                warmup=req.warmup,
                calibration_fraction=req.calibration_fraction,
                seed=req.seed,
                fixed=dict(req.fixed),
            )
            if req.method == "sobol" and (req.samples < 4 or req.samples & (req.samples - 1)):
                raise ValueError("Sobol base samples must be a power of two and at least 4.")
            if req.method == "morris" and req.levels % 2 != 0:
                raise ValueError("Morris levels must be an even integer.")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        job_id = state.create_job(
            "sensitivity",
            meta={"basin_id": basin.basin_id, "model": model.name, "method": req.method},
        )

        def worker():
            state.update_job(job_id, status="running", message=f"Running {req.method.upper()} sensitivity analysis...", progress_pct=15.0)
            try:
                if req.method == "morris":
                    res = morris_sensitivity(
                        basin,
                        model,
                        config,
                        trajectories=req.trajectories,
                        levels=req.levels,
                        seed=req.seed,
                        bounds=bounds,
                    )
                else:
                    res = sobol_sensitivity(
                        basin,
                        model,
                        config,
                        samples=req.samples,
                        seed=req.seed,
                        bounds=bounds,
                        bootstrap=req.bootstrap,
                    )
                state.update_job(
                    job_id,
                    status="completed",
                    progress_pct=100.0,
                    message=f"Completed {res['evaluations']} evaluations",
                    result=res,
                )
            except Exception as exc:
                state.update_job(job_id, status="failed", error=f"{type(exc).__name__}: {exc}", message=str(exc))

        state.executor.submit(worker)
        return {"job_id": job_id, "status": "pending"}

    @app.get("/api/water-use/presets")
    def api_water_use_presets(basin_id: str | None = Query(default=None)):
        area_km2 = 420.0
        if basin_id:
            try:
                area_km2 = float(state.get_basin_entry(basin_id)["basin"].area_km2)
            except KeyError:
                pass
        gw_init = round(area_km2 * 1000.0 * 25.0)
        gw_cap = round(area_km2 * 1000.0 * 120.0)
        res_cap = round(area_km2 * 1000.0 * 30.0)
        return [
            {
                "id": "ag_domestic_mixed",
                "name": "Agricultural & Domestic Mixed Basin",
                "description": (
                    "Balanced catchment with municipal surface supply, climatic irrigation "
                    "split between surface and groundwater, industrial demand, and baseflow aquifer."
                ),
                "allocation": "priority",
                "environmental_flow": round(area_km2 * 400.0),
                "pumping_capacity": round(area_km2 * 900.0),
                "external_recharge": 0.0,
                "baseflow_fraction": 0.25,
                "groundwater_recession": 0.03,
                "groundwater_initial": gw_init,
                "groundwater_capacity": gw_cap,
                "reservoir_capacity": 0.0,
                "reservoir_initial": 0.0,
                "reservoir_release": None,
                "reservoir_evaporation": 0.0,
                "sectors": [
                    {
                        "name": "Domestic",
                        "sector_type": "domestic",
                        "source": "surface",
                        "priority": 0,
                        "consumption_fraction": 0.2,
                        "groundwater_return_fraction": 0.1,
                        "return_delay_days": 1,
                        "population": round(area_km2 * 350.0),
                        "litres_per_person_day": 130.0,
                    },
                    {
                        "name": "Irrigation (Surface)",
                        "sector_type": "irrigation",
                        "source": "surface",
                        "priority": 1,
                        "consumption_fraction": 0.72,
                        "groundwater_return_fraction": 0.45,
                        "return_delay_days": 7,
                        "irrigated_area_km2": round(area_km2 * 0.08, 2),
                        "crop_coefficient": 1.0,
                        "efficiency": 0.7,
                        "effective_rainfall_fraction": 0.8,
                    },
                    {
                        "name": "Irrigation (Groundwater)",
                        "sector_type": "irrigation",
                        "source": "groundwater",
                        "priority": 1,
                        "consumption_fraction": 0.68,
                        "groundwater_return_fraction": 0.5,
                        "return_delay_days": 7,
                        "irrigated_area_km2": round(area_km2 * 0.05, 2),
                        "crop_coefficient": 1.0,
                        "efficiency": 0.75,
                        "effective_rainfall_fraction": 0.8,
                    },
                    {
                        "name": "Industrial",
                        "sector_type": "industrial",
                        "source": "mixed",
                        "priority": 2,
                        "consumption_fraction": 0.25,
                        "groundwater_return_fraction": 0.0,
                        "return_delay_days": 2,
                        "demand_m3_day": round(area_km2 * 180.0),
                    },
                ],
            },
            {
                "id": "urban_reservoir",
                "name": "Urban Reservoir Regulation",
                "description": (
                    "Surface reservoir buffering seasonal variability for high-priority municipal "
                    "water supply, industry, and strict downstream environmental flows."
                ),
                "allocation": "priority",
                "environmental_flow": round(area_km2 * 800.0),
                "pumping_capacity": round(area_km2 * 600.0),
                "external_recharge": 0.0,
                "baseflow_fraction": 0.15,
                "groundwater_recession": 0.02,
                "groundwater_initial": round(gw_init * 0.8),
                "groundwater_capacity": gw_cap,
                "reservoir_capacity": res_cap,
                "reservoir_initial": round(res_cap * 0.65),
                "reservoir_release": round(area_km2 * 2400.0),
                "reservoir_evaporation": round(area_km2 * 18.0),
                "sectors": [
                    {
                        "name": "Municipal Core",
                        "sector_type": "domestic",
                        "source": "mixed",
                        "priority": 0,
                        "consumption_fraction": 0.18,
                        "groundwater_return_fraction": 0.05,
                        "return_delay_days": 1,
                        "population": round(area_km2 * 1200.0),
                        "litres_per_person_day": 140.0,
                    },
                    {
                        "name": "Industrial Park",
                        "sector_type": "industrial",
                        "source": "surface",
                        "priority": 1,
                        "consumption_fraction": 0.3,
                        "groundwater_return_fraction": 0.0,
                        "return_delay_days": 2,
                        "demand_m3_day": round(area_km2 * 420.0),
                    },
                ],
            },
            {
                "id": "allocation_conflict",
                "name": "Water-Stressed Conflict (Priority vs LP)",
                "description": (
                    "Equal-priority Mixed and Surface-only sectors competing for tight surface flow "
                    "with backup groundwater. Toggle Priority vs LP to see LP reduce unmet demand."
                ),
                "allocation": "lp",
                "environmental_flow": round(area_km2 * 500.0),
                "pumping_capacity": round(area_km2 * 1500.0),
                "external_recharge": 0.0,
                "baseflow_fraction": 0.2,
                "groundwater_recession": 0.025,
                "groundwater_initial": round(gw_init * 1.4),
                "groundwater_capacity": round(gw_cap * 1.5),
                "reservoir_capacity": 0.0,
                "reservoir_initial": 0.0,
                "reservoir_release": None,
                "reservoir_evaporation": 0.0,
                "sectors": [
                    {
                        "name": "Mixed Utility",
                        "sector_type": "custom",
                        "source": "mixed",
                        "priority": 1,
                        "consumption_fraction": 0.55,
                        "groundwater_return_fraction": 0.1,
                        "return_delay_days": 2,
                        "demand_m3_day": round(area_km2 * 1100.0),
                    },
                    {
                        "name": "Surface-Only Canal",
                        "sector_type": "irrigation",
                        "source": "surface",
                        "priority": 1,
                        "consumption_fraction": 0.75,
                        "groundwater_return_fraction": 0.3,
                        "return_delay_days": 5,
                        "demand_m3_day": round(area_km2 * 1100.0),
                    },
                ],
            },
        ]

    @app.post("/api/water-use/simulate")
    def api_water_use_simulate(req: WaterUseSimulateRequest):
        try:
            entry = state.get_basin_entry(req.basin_id)
            basin: Basin = entry["basin"]
            result, dates, natural_m3d, model, config = _build_water_use_simulation(basin, req)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        daily = result.daily
        sector_summaries = []
        sector_series = {}
        for name, df in result.sectors.items():
            req_sum = float(df["requested"].sum())
            sw_sum = float(df["surface_withdrawal"].sum())
            gw_sum = float(df["groundwater_withdrawal"].sum())
            supplied_sum = sw_sum + gw_sum
            unmet_sum = float(df["unmet"].sum())
            consumed_sum = float(df["consumed"].sum())
            sector_summaries.append({
                "name": name,
                "requested": req_sum,
                "surface_withdrawal": sw_sum,
                "groundwater_withdrawal": gw_sum,
                "supplied": supplied_sum,
                "unmet": unmet_sum,
                "consumed": consumed_sum,
                "fulfillment_pct": (100.0 * supplied_sum / req_sum) if req_sum > 0 else 100.0,
            })
            sector_series[name] = {
                "requested": df["requested"].to_numpy(),
                "surface_withdrawal": df["surface_withdrawal"].to_numpy(),
                "groundwater_withdrawal": df["groundwater_withdrawal"].to_numpy(),
                "unmet": df["unmet"].to_numpy(),
                "consumed": df["consumed"].to_numpy(),
            }

        summary = result.summary()
        summary["allocation"] = req.allocation
        summary["total_natural_runoff"] = float(np.sum(natural_m3d))
        summary["total_requested"] = float(sum(s["requested"] for s in sector_summaries))
        summary["total_surface_withdrawal"] = float(daily["surface_withdrawal"].sum())
        summary["total_groundwater_withdrawal"] = float(daily["groundwater_withdrawal"].sum())
        summary["total_environmental_deficit"] = float(daily["environmental_deficit"].sum())
        summary["n_days"] = len(dates)

        return sanitize_json({
            "basin_id": basin.basin_id,
            "model": model.name,
            "summary": summary,
            "dates": [d.strftime("%Y-%m-%d") for d in dates],
            "daily": {
                "natural_runoff_m3s": natural_m3d / 86400.0,
                "river_outflow_m3s": daily["river_outflow"].to_numpy() / 86400.0,
                "environmental_flow_m3s": np.full(len(dates), req.environmental_flow / 86400.0),
                "natural_runoff_m3d": natural_m3d,
                "river_outflow_m3d": daily["river_outflow"].to_numpy(),
                "surface_withdrawal": daily["surface_withdrawal"].to_numpy(),
                "groundwater_withdrawal": daily["groundwater_withdrawal"].to_numpy(),
                "consumed": daily["consumed"].to_numpy(),
                "unmet": daily["unmet"].to_numpy(),
                "groundwater_storage": daily["groundwater_storage"].to_numpy(),
                "reservoir_storage": daily["reservoir_storage"].to_numpy(),
                "pending_returns": daily["pending_returns"].to_numpy(),
                "total_storage": daily["total_storage"].to_numpy(),
                "environmental_deficit": daily["environmental_deficit"].to_numpy(),
                "balance_error": daily["balance_error"].to_numpy(),
            },
            "sectors": sector_summaries,
            "sector_series": sector_series,
        })

    @app.post("/api/water-use/export-csv")
    def api_water_use_export_csv(req: WaterUseSimulateRequest):
        try:
            entry = state.get_basin_entry(req.basin_id)
            basin: Basin = entry["basin"]
            result, _, _, model, _ = _build_water_use_simulation(basin, req)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        buf = io.StringIO()
        result.daily.to_csv(buf)
        filename = f"hydrostudio-{_safe_filename(basin.basin_id)}-{model.name}-water-balance.csv"
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    # Static SPA serving (must be declared after /api routes)
    @app.get("/", include_in_schema=False)
    def serve_index():
        index_file = STATIC_DIR / "index.html"
        if not index_file.is_file():
            return JSONResponse(
                status_code=503,
                content={
                    "error": "Frontend bundle not found. Run 'cd frontend && npm install && npm run build'."
                },
            )
        return FileResponse(index_file)

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="API endpoint not found.")
        if STATIC_DIR.is_dir():
            static_root = STATIC_DIR.resolve()
            candidate = (static_root / full_path).resolve()
            if (
                candidate.is_file()
                and (static_root == candidate or static_root in candidate.parents)
            ):
                return FileResponse(candidate)
        index_file = STATIC_DIR / "index.html"
        if index_file.is_file():
            return FileResponse(index_file)
        return JSONResponse(
            status_code=503,
            content={
                "error": "Frontend bundle not found. Run 'cd frontend && npm install && npm run build'."
            },
        )

    return app


def launch_app(*, host: str = "127.0.0.1", port: int = 8000, open_browser: bool = True) -> None:
    """Start the local HydroStudio web server and optionally open a browser tab."""
    import uvicorn

    url = f"http://{host}:{port}"
    print(f"HydroStudio v{__version__} running at {url}")
    if open_browser:
        timer = threading.Timer(1.0, lambda: webbrowser.open(url))
        timer.daemon = True
        timer.start()
    uvicorn.run(create_app(), host=host, port=port, log_level="info")
