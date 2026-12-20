"""JSON-safe serialization, basin summaries, and hydrological diagnostics for the web app."""
from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from ..data import Basin
from ..metrics import evaluate
from ..models import get_model, list_models


_MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def sanitize_json(obj: Any) -> Any:
    """Recursively convert NumPy/Pandas types and non-finite floats to JSON-safe values."""
    if obj is None:
        return None
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        val = float(obj)
        return val if math.isfinite(val) else None
    if isinstance(obj, np.ndarray):
        if obj.ndim == 0:
            return sanitize_json(obj.item())
        return [sanitize_json(x) for x in obj.tolist()]
    if isinstance(obj, pd.Timestamp):
        return obj.strftime("%Y-%m-%d")
    if isinstance(obj, dict):
        return {str(k): sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize_json(x) for x in obj]
    return obj


def _decimate_indices(n: int, max_points: int) -> np.ndarray:
    if n <= max_points:
        return np.arange(n, dtype=int)
    idx = np.linspace(0, n - 1, max_points, dtype=int)
    return np.unique(idx)


def compatible_models_for_basin(basin: Basin) -> list[str]:
    names = []
    for item in list_models(include_optional=False):
        if item["timestep"] != basin.timestep:
            continue
        model = get_model(item["name"])
        if model.temperature_required and basin.temperature is None:
            continue
        names.append(item["name"])
    return names


def recommended_warmup(basin: Basin) -> int:
    n = len(basin.dates)
    if basin.timestep == "daily":
        return int(min(365, max(0, n // 4)))
    if basin.timestep == "monthly":
        return int(min(12, max(0, n // 4)))
    return int(min(3, max(0, n // 5)))


def basin_summary(basin: Basin, source: str = "custom", label: str | None = None) -> dict:
    has_qobs = basin.qobs is not None
    missing_qobs = 0
    mean_qobs_mm = None
    mean_qobs_m3s = None
    runoff_ratio = None
    if has_qobs:
        finite = np.isfinite(basin.qobs)
        missing_qobs = int(len(basin.qobs) - np.count_nonzero(finite))
        if np.any(finite):
            mean_qobs_mm = float(np.mean(basin.qobs[finite]))
            mean_qobs_m3s = float(np.mean(basin.to_m3s(basin.qobs)[finite]))
            mean_p_matched = float(np.mean(basin.precipitation[finite]))
            if mean_p_matched > 0:
                runoff_ratio = float(mean_qobs_mm / mean_p_matched)
    return sanitize_json({
        "basin_id": basin.basin_id,
        "label": label or basin.basin_id,
        "source": source,
        "timestep": basin.timestep,
        "area_km2": float(basin.area_km2),
        "latitude": float(basin.latitude),
        "n_steps": len(basin.dates),
        "date_start": basin.dates[0].strftime("%Y-%m-%d"),
        "date_end": basin.dates[-1].strftime("%Y-%m-%d"),
        "has_qobs": has_qobs,
        "has_temperature": basin.temperature is not None,
        "missing_qobs_count": missing_qobs,
        "mean_precipitation": float(np.mean(basin.precipitation)),
        "total_precipitation": float(np.sum(basin.precipitation)),
        "mean_pet": float(np.mean(basin.pet)),
        "mean_qobs_mm": mean_qobs_mm,
        "mean_qobs_m3s": mean_qobs_m3s,
        "runoff_ratio": runoff_ratio,
        "compatible_models": compatible_models_for_basin(basin),
        "recommended_warmup": recommended_warmup(basin),
    })


def basin_series(basin: Basin, unit: str = "mm") -> dict:
    if unit not in {"mm", "m3/s"}:
        raise ValueError("unit must be 'mm' or 'm3/s'.")
    qobs = None
    if basin.qobs is not None:
        qobs = basin.to_m3s(basin.qobs) if unit == "m3/s" else basin.qobs
    return sanitize_json({
        "dates": [d.strftime("%Y-%m-%d") for d in basin.dates],
        "precipitation": basin.precipitation,
        "pet": basin.pet,
        "qobs": qobs,
        "temperature": basin.temperature,
        "unit": unit,
    })


def compute_diagnostics(
    basin: Basin,
    qsim_mm: np.ndarray,
    *,
    warmup: int = 0,
    unit: str = "mm",
    calibration_end_idx: int | None = None,
    validation_start_idx: int | None = None,
) -> dict:
    if unit not in {"mm", "m3/s"}:
        raise ValueError("unit must be 'mm' or 'm3/s'.")
    n = len(basin.dates)
    warmup = max(0, min(int(warmup), n - 1))
    qsim_arr = np.asarray(qsim_mm, dtype=float)
    qsim = basin.to_m3s(qsim_arr) if unit == "m3/s" else qsim_arr
    qobs_mm = basin.qobs
    qobs = (basin.to_m3s(qobs_mm) if unit == "m3/s" else qobs_mm) if qobs_mm is not None else None

    metrics = None
    cal_metrics = None
    val_metrics = None
    if qobs_mm is not None:
        if np.count_nonzero(np.isfinite(qobs_mm[warmup:])) >= 2:
            metrics = evaluate(qobs_mm[warmup:], qsim_arr[warmup:])
        if calibration_end_idx is not None and calibration_end_idx > warmup + 1:
            if np.count_nonzero(np.isfinite(qobs_mm[warmup:calibration_end_idx])) >= 2:
                cal_metrics = evaluate(qobs_mm[warmup:calibration_end_idx], qsim_arr[warmup:calibration_end_idx])
            v_start = validation_start_idx if validation_start_idx is not None else calibration_end_idx
            if v_start < n and np.count_nonzero(np.isfinite(qobs_mm[v_start:])) >= 2:
                val_metrics = evaluate(qobs_mm[v_start:], qsim_arr[v_start:])

    # Flow duration curve on matched post-warmup steps
    keep = np.arange(n) >= warmup
    if qobs is not None:
        keep &= np.isfinite(qobs)
    sel_sim = qsim[keep]
    fdc = None
    if len(sel_sim) >= 2:
        order_sim = np.sort(sel_sim)[::-1]
        exc = 100.0 * np.arange(1, len(sel_sim) + 1) / (len(sel_sim) + 1)
        idx = _decimate_indices(len(sel_sim), 300)
        fdc = {
            "exceedance_pct": exc[idx],
            "sim": order_sim[idx],
            "obs": np.sort(qobs[keep])[::-1][idx] if qobs is not None else None,
        }

    # Monthly regime for daily and monthly basins
    monthly_regime = None
    if basin.timestep in {"daily", "monthly"}:
        df = pd.DataFrame({
            "month": basin.dates.month,
            "qsim": qsim,
            "precipitation": basin.precipitation,
            "pet": basin.pet,
        })
        if qobs is not None:
            df["qobs"] = qobs
        post = df.iloc[warmup:] if len(df) > warmup else df
        grouped = post.groupby("month").mean(numeric_only=True)
        months = list(range(1, 13))
        monthly_regime = {
            "months": _MONTH_LABELS,
            "qsim": [grouped["qsim"].get(m, np.nan) for m in months],
            "qobs": [grouped["qobs"].get(m, np.nan) for m in months] if qobs is not None else None,
            "precipitation": [grouped["precipitation"].get(m, np.nan) for m in months],
            "pet": [grouped["pet"].get(m, np.nan) for m in months],
        }

    # Scatter plot of matched post-warmup points
    scatter = None
    if qobs is not None:
        obs_sel = qobs[keep]
        sim_sel = qsim[keep]
        if len(obs_sel) >= 2:
            idx = _decimate_indices(len(obs_sel), 800)
            min_val = float(min(np.min(obs_sel), np.min(sim_sel)))
            max_val = float(max(np.max(obs_sel), np.max(sim_sel)))
            scatter = {
                "obs": obs_sel[idx],
                "sim": sim_sel[idx],
                "min_val": min_val,
                "max_val": max_val,
            }

    split_dates = {
        "warmup_end_date": basin.dates[warmup - 1].strftime("%Y-%m-%d") if warmup > 0 else None,
        "calibration_end_date": (
            basin.dates[calibration_end_idx - 1].strftime("%Y-%m-%d")
            if calibration_end_idx is not None and 0 < calibration_end_idx <= n
            else None
        ),
        "validation_start_date": (
            basin.dates[validation_start_idx].strftime("%Y-%m-%d")
            if validation_start_idx is not None and 0 <= validation_start_idx < n
            else (
                basin.dates[calibration_end_idx].strftime("%Y-%m-%d")
                if calibration_end_idx is not None and 0 <= calibration_end_idx < n
                else None
            )
        ),
    }

    return sanitize_json({
        "dates": [d.strftime("%Y-%m-%d") for d in basin.dates],
        "qsim": qsim,
        "qobs": qobs,
        "precipitation": basin.precipitation,
        "pet": basin.pet,
        "unit": unit,
        "warmup": warmup,
        "metrics": metrics,
        "calibration_metrics": cal_metrics,
        "validation_metrics": val_metrics,
        "fdc": fdc,
        "monthly_regime": monthly_regime,
        "scatter": scatter,
        "split_dates": split_dates,
    })
