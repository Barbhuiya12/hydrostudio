"""Comprehensive tests for the HydroStudio FastAPI backend and SPA serving."""
import io
import time
import zipfile

from fastapi.testclient import TestClient
import numpy as np
import pandas as pd
import pytest

from hydrostudio import __version__, load_sample
from hydrostudio.app import create_app


@pytest.fixture()
def client():
    return TestClient(create_app())


def _poll_job(client: TestClient, job_id: str, timeout: float = 25.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        res = client.get(f"/api/jobs/{job_id}")
        assert res.status_code == 200
        body = res.json()
        if body["status"] in {"completed", "failed"}:
            return body
        time.sleep(0.05)
    raise AssertionError(f"Job {job_id} did not finish within {timeout}s")


def test_health_models_and_samples(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["version"] == __version__
    assert health.json()["python_models"] == 61

    models = client.get("/api/models").json()
    assert len(models) == 61
    hbv = next(m for m in models if m["name"] == "HBV")
    assert hbv["temperature_required"] is True

    samples = client.get("/api/samples").json()
    assert len(samples) == 4


def test_load_sample_and_basin_crud(client):
    loaded = client.post("/api/samples/load", json={"sample_id": "temperate_daily"})
    assert loaded.status_code == 200
    body = loaded.json()
    assert body["summary"]["basin_id"] == "temperate_daily"
    assert body["summary"]["n_steps"] == 2191
    assert len(body["series"]["dates"]) == 2191

    listing = client.get("/api/basins").json()
    assert len(listing) == 1

    fetched = client.get("/api/basins/temperate_daily?unit=m3/s")
    assert fetched.status_code == 200
    assert fetched.json()["series"]["unit"] == "m3/s"

    deleted = client.delete("/api/basins/temperate_daily")
    assert deleted.status_code == 200
    assert client.get("/api/basins").json() == []
    assert client.get("/api/basins/temperate_daily").status_code == 404


def test_csv_upload_preview_and_custom_mapping(client):
    basin = load_sample("continental_annual")
    df = pd.DataFrame({
        "my_date": basin.dates.strftime("%Y-%m-%d"),
        "rain_mm": basin.precipitation,
        "et0": basin.pet,
        "flow_cms": basin.to_m3s(basin.qobs),
        "extra_col": "ignored",
    })
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    preview = client.post(
        "/api/basins/upload-preview",
        files={"file": ("river.csv", csv_bytes, "text/csv")},
    )
    assert preview.status_code == 200
    pbody = preview.json()
    assert pbody["row_count"] == len(basin.dates)
    assert pbody["suggested_timestep"] == "annual"
    assert len(pbody["preview_rows"]) == 8

    imported = client.post(
        "/api/basins/import",
        json={
            "upload_id": pbody["upload_id"],
            "basin_id": "custom_annual",
            "label": "Custom Annual",
            "area_km2": basin.area_km2,
            "latitude": basin.latitude,
            "timestep": "annual",
            "q_unit": "m3/s",
            "columns": {
                "date": "my_date",
                "precipitation": "rain_mm",
                "pet": "et0",
                "qobs": "flow_cms",
                "temperature": None,
            },
        },
    )
    assert imported.status_code == 200
    summary = imported.json()["summary"]
    assert summary["basin_id"] == "custom_annual"
    assert summary["mean_qobs_m3s"] == pytest.approx(float(np.mean(basin.to_m3s(basin.qobs))), rel=1e-5)


def test_simulate_and_export_csv(client):
    client.post("/api/samples/load", json={"sample_id": "temperate_daily"})
    sim = client.post(
        "/api/simulate",
        json={"basin_id": "temperate_daily", "model": "GR4J", "warmup": 365, "unit": "m3/s"},
    )
    assert sim.status_code == 200
    body = sim.json()
    assert body["model"] == "GR4J"
    assert body["diagnostics"]["metrics"]["nse"] is not None
    assert body["diagnostics"]["fdc"] is not None
    assert body["diagnostics"]["monthly_regime"] is not None
    assert body["diagnostics"]["scatter"] is not None

    exported = client.post(
        "/api/simulate/export-csv",
        json={"basin_id": "temperate_daily", "model": "GR4J", "warmup": 365, "unit": "mm"},
    )
    assert exported.status_code == 200
    assert "text/csv" in exported.headers["content-type"]
    frame = pd.read_csv(io.StringIO(exported.text))
    assert len(frame) == 2191
    assert {"date", "qsim_mm", "qsim_m3s"}.issubset(frame.columns)


def test_calibrate_de_and_zip_export(client):
    client.post("/api/samples/load", json={"sample_id": "continental_annual"})
    started = client.post(
        "/api/calibrate",
        json={
            "basin_id": "continental_annual",
            "model": "GR1A",
            "method": "de",
            "objective": "nse",
            "warmup": 2,
            "calibration_fraction": 0.7,
            "maxiter": 5,
            "popsize": 4,
            "seed": 42,
            "unit": "mm",
        },
    )
    assert started.status_code == 200
    job_id = started.json()["job_id"]
    job = _poll_job(client, job_id)
    assert job["status"] == "completed", job.get("error")
    res = job["result"]
    assert res["calibration_metrics"]["nse"] > 0.5
    assert res["validation_metrics"] is not None

    zip_resp = client.get(f"/api/calibrations/{job_id}/export-zip")
    assert zip_resp.status_code == 200
    assert "application/zip" in zip_resp.headers["content-type"]
    with zipfile.ZipFile(io.BytesIO(zip_resp.content)) as zf:
        names = set(zf.namelist())
        assert "fit/fit.json" in names
        assert "fit/simulation.csv" in names
        assert "report/index.html" in names
        assert "report/diagnostics.png" in names


def test_calibrate_lhs_multi_objective_and_fixed_param(client):
    client.post("/api/samples/load", json={"sample_id": "mediterranean_monthly"})
    started = client.post(
        "/api/calibrate",
        json={
            "basin_id": "mediterranean_monthly",
            "model": "GR2M",
            "method": "lhs",
            "objective": {"nse": 0.6, "kge": 0.4},
            "warmup": 6,
            "calibration_fraction": 0.7,
            "samples": 20,
            "fixed": {"x2": 0.85},
            "unit": "mm",
        },
    )
    assert started.status_code == 200
    job = _poll_job(client, started.json()["job_id"])
    assert job["status"] == "completed", job.get("error")
    assert job["result"]["parameters"]["x2"] == pytest.approx(0.85)
    assert job["result"]["evaluations"] == 20


def test_compare_models_arena(client):
    client.post("/api/samples/load", json={"sample_id": "mediterranean_monthly"})
    started = client.post(
        "/api/compare",
        json={
            "basin_ids": ["mediterranean_monthly"],
            "models": ["GR2M", "ABCD"],
            "method": "lhs",
            "samples": 12,
            "calibration_fraction": 0.7,
            "unit": "mm",
        },
    )
    assert started.status_code == 200
    job = _poll_job(client, started.json()["job_id"])
    assert job["status"] == "completed", job.get("error")
    board = job["result"]["leaderboard"]
    assert len(board) == 2
    assert all(row["status"] == "ok" for row in board)
    assert set(job["result"]["hydrographs"]["mediterranean_monthly"]["models"]) == {"GR2M", "ABCD"}


def test_sensitivity_morris_and_sobol(client):
    client.post("/api/samples/load", json={"sample_id": "mediterranean_monthly"})
    morris_start = client.post(
        "/api/sensitivity",
        json={
            "basin_id": "mediterranean_monthly",
            "model": "GR2M",
            "method": "morris",
            "warmup": 6,
            "calibration_fraction": 0.7,
            "trajectories": 4,
            "levels": 4,
            "seed": 7,
        },
    )
    assert morris_start.status_code == 200
    morris_job = _poll_job(client, morris_start.json()["job_id"])
    assert morris_job["status"] == "completed", morris_job.get("error")
    assert morris_job["result"]["method"] == "morris"
    assert len(morris_job["result"]["parameters"]) == 2

    sobol_start = client.post(
        "/api/sensitivity",
        json={
            "basin_id": "mediterranean_monthly",
            "model": "GR2M",
            "method": "sobol",
            "warmup": 6,
            "calibration_fraction": 0.7,
            "samples": 16,
            "bootstrap": 40,
            "seed": 7,
        },
    )
    assert sobol_start.status_code == 200
    sobol_job = _poll_job(client, sobol_start.json()["job_id"])
    assert sobol_job["status"] == "completed", sobol_job.get("error")
    assert sobol_job["result"]["method"] == "sobol_jansen"
    assert len(sobol_job["result"]["parameters"]) == 2


def test_water_use_presets_priority_vs_lp(client):
    client.post("/api/samples/load", json={"sample_id": "temperate_daily"})
    presets = client.get("/api/water-use/presets?basin_id=temperate_daily")
    assert presets.status_code == 200
    plist = presets.json()
    assert len(plist) == 3
    conflict = next(p for p in plist if p["id"] == "allocation_conflict")

    base_payload = {
        "basin_id": "temperate_daily",
        "model": "GR4J",
        "environmental_flow": conflict["environmental_flow"],
        "pumping_capacity": conflict["pumping_capacity"],
        "external_recharge": conflict["external_recharge"],
        "baseflow_fraction": conflict["baseflow_fraction"],
        "groundwater_recession": conflict["groundwater_recession"],
        "groundwater_initial": conflict["groundwater_initial"],
        "groundwater_capacity": conflict["groundwater_capacity"],
        "reservoir_capacity": conflict["reservoir_capacity"],
        "reservoir_initial": conflict["reservoir_initial"],
        "reservoir_release": conflict["reservoir_release"],
        "reservoir_evaporation": conflict["reservoir_evaporation"],
        "sectors": conflict["sectors"],
        "max_days": 365,
    }
    res_prio = client.post("/api/water-use/simulate", json={**base_payload, "allocation": "priority"})
    res_lp = client.post("/api/water-use/simulate", json={**base_payload, "allocation": "lp"})
    assert res_prio.status_code == 200
    assert res_lp.status_code == 200
    sp = res_prio.json()["summary"]
    sl = res_lp.json()["summary"]
    assert sp["maximum_daily_balance_error"] < 1e-6
    assert sl["maximum_daily_balance_error"] < 1e-6
    # LP optimal allocation should achieve unmet demand <= greedy priority
    assert sl["unmet_demand"] <= sp["unmet_demand"] + 1e-6

    csv_resp = client.post("/api/water-use/export-csv", json={**base_payload, "allocation": "lp"})
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]


def test_spa_index_served(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "HydroStudio" in resp.text
    assert "/assets/" in resp.text
