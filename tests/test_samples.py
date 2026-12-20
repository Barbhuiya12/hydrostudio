"""Tests for built-in HydroStudio sample catchments."""
import numpy as np
import pytest

from hydrostudio import get_model, list_models, list_samples, load_sample


EXPECTED_SAMPLE_IDS = {
    "temperate_daily",
    "alpine_snow_daily",
    "mediterranean_monthly",
    "continental_annual",
}


def test_list_samples_metadata():
    catalog = list_samples()
    assert len(catalog) == 4
    assert {item["id"] for item in catalog} == EXPECTED_SAMPLE_IDS
    for item in catalog:
        assert item["area_km2"] > 0
        assert item["n_steps"] >= 20
        assert item["timestep"] in {"daily", "monthly", "annual"}
        assert len(item["recommended_models"]) >= 1
        assert item["recommended_warmup"] >= 0
    # Mutating returned metadata must not corrupt catalog
    catalog[0]["recommended_models"].append("FAKE")
    assert "FAKE" not in list_samples()[0]["recommended_models"]


def test_load_all_samples_and_reject_unknown():
    for sample_id in EXPECTED_SAMPLE_IDS:
        basin = load_sample(sample_id)
        assert basin.basin_id == sample_id
        assert basin.qobs is not None
        assert basin.temperature is not None
        assert np.all(np.isfinite(basin.precipitation))
        assert np.all(np.isfinite(basin.pet))
        assert np.all(np.isfinite(basin.qobs))
        assert np.all(basin.qobs >= 0)
    with pytest.raises(ValueError, match="Unknown sample"):
        load_sample("does_not_exist")


def test_all_python_models_run_on_builtin_samples():
    samples_by_step = {
        "daily": load_sample("alpine_snow_daily"),
        "monthly": load_sample("mediterranean_monthly"),
        "annual": load_sample("continental_annual"),
    }
    python_models = list_models(include_optional=False)
    assert len(python_models) == 14
    for info in python_models:
        model = get_model(info["name"])
        basin = samples_by_step[model.timestep]
        qsim = model.simulate(basin)
        assert qsim.shape == basin.precipitation.shape
        assert np.all(np.isfinite(qsim))
        assert np.all(qsim >= 0)
