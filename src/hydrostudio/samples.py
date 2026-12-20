"""Built-in deterministic sample catchments spanning daily, monthly, and annual timesteps.

These synthetic catchments are generated with seeded NumPy forcing generators and
native HydroStudio model kernels so users can immediately explore all 14 Python
models (including temperature-dependent HBV) without downloading external data.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from .data import Basin
from .models import get_model


_SAMPLE_CATALOG: tuple[dict, ...] = (
    {
        "id": "temperate_daily",
        "name": "Greenfield Temperate Basin (Daily)",
        "description": (
            "6-year daily humid-temperate catchment with clustered rainfall storms, "
            "seasonal evapotranspiration, and mild temperatures. Ideal for GR4J, "
            "GR5J, GR6J, HYMOD, MILC, XAJ, and SMART."
        ),
        "timestep": "daily",
        "area_km2": 420.0,
        "latitude": 45.2,
        "has_temperature": True,
        "n_steps": 2191,
        "date_start": "2018-01-01",
        "date_end": "2023-12-31",
        "recommended_models": ["GR4J", "GR5J", "GR6J", "HYMOD", "MILC", "XAJ", "SMART"],
        "recommended_warmup": 365,
    },
    {
        "id": "alpine_snow_daily",
        "name": "Silverpeak Alpine Basin (Daily, Snow)",
        "description": (
            "6-year daily snow-influenced alpine catchment with sub-freezing winters "
            "and pronounced spring snowmelt peaks. Designed for temperature-index "
            "models like HBV alongside standard daily models."
        ),
        "timestep": "daily",
        "area_km2": 285.0,
        "latitude": 46.8,
        "has_temperature": True,
        "n_steps": 2191,
        "date_start": "2018-01-01",
        "date_end": "2023-12-31",
        "recommended_models": ["HBV", "GR4J", "HYMOD"],
        "recommended_warmup": 365,
    },
    {
        "id": "mediterranean_monthly",
        "name": "Solana Valley Basin (Monthly)",
        "description": (
            "15-year monthly Mediterranean water-balance record featuring wet winters "
            "and dry summers. Compatible with monthly models GR2M and ABCD."
        ),
        "timestep": "monthly",
        "area_km2": 850.0,
        "latitude": 38.5,
        "has_temperature": True,
        "n_steps": 180,
        "date_start": "2009-01-01",
        "date_end": "2023-12-01",
        "recommended_models": ["GR2M", "ABCD"],
        "recommended_warmup": 12,
    },
    {
        "id": "continental_annual",
        "name": "Riverbend Continental Basin (Annual)",
        "description": (
            "40-year annual water-balance series with multi-year dry and wet cycles "
            "and strictly positive annual PET. Compatible with annual model GR1A."
        ),
        "timestep": "annual",
        "area_km2": 2400.0,
        "latitude": 49.0,
        "has_temperature": True,
        "n_steps": 40,
        "date_start": "1984-01-01",
        "date_end": "2023-01-01",
        "recommended_models": ["GR1A"],
        "recommended_warmup": 3,
    },
)

_SAMPLE_INDEX = {item["id"]: item for item in _SAMPLE_CATALOG}
_CACHE: dict[str, Basin] = {}


def _build_temperate_daily() -> Basin:
    rng = np.random.default_rng(1042)
    dates = pd.date_range("2018-01-01", "2023-12-31", freq="D")
    n = len(dates)
    doy = dates.day_of_year.to_numpy(dtype=float)

    # Clustered storm occurrence via simple two-state Markov chain
    wet = np.zeros(n, dtype=bool)
    season_wet = 0.36 + 0.14 * np.cos(2 * np.pi * (doy - 15) / 365.25)
    for i in range(1, n):
        p_wet = min(0.75, season_wet[i] + (0.28 if wet[i - 1] else -0.10))
        wet[i] = rng.random() < max(0.08, p_wet)
    rain = np.where(wet, rng.gamma(shape=1.35, scale=7.2, size=n), 0.0)
    # Occasional convective peak events
    extreme = rng.random(n) < 0.015
    rain = np.where(extreme, rain + rng.uniform(18.0, 42.0, size=n), rain)

    # Mild seasonal PET (0.4 - 5.2 mm/day) and temperature (2 - 22 C)
    pet = np.clip(
        2.7 - 2.1 * np.cos(2 * np.pi * (doy - 15) / 365.25) + rng.normal(0.0, 0.25, size=n),
        0.4,
        5.8,
    )
    temperature = (
        12.0
        - 9.2 * np.cos(2 * np.pi * (doy - 20) / 365.25)
        + rng.normal(0.0, 1.8, size=n)
    )

    prelim = Basin(
        basin_id="temperate_daily",
        dates=dates,
        precipitation=rain,
        pet=pet,
        temperature=temperature,
        area_km2=420.0,
        latitude=45.2,
        timestep="daily",
    )
    q_true = get_model("GR4J").simulate(
        prelim, {"x1": 460.0, "x2": -0.35, "x3": 95.0, "x4": 2.1, "ps0": 0.55, "rs0": 0.35}
    )
    noise = rng.normal(0.0, 0.05 * np.maximum(q_true, 0.2))
    qobs = np.maximum(0.01, q_true + noise)
    return replace(prelim, qobs=qobs)


def _build_alpine_snow_daily() -> Basin:
    rng = np.random.default_rng(2084)
    dates = pd.date_range("2018-01-01", "2023-12-31", freq="D")
    n = len(dates)
    doy = dates.day_of_year.to_numpy(dtype=float)

    # Cold alpine temperature (-9 C winter to +16 C summer)
    temperature = (
        3.5
        - 12.2 * np.cos(2 * np.pi * (doy - 22) / 365.25)
        + rng.normal(0.0, 2.2, size=n)
    )
    wet = rng.random(n) < (0.44 + 0.10 * np.sin(2 * np.pi * doy / 365.25))
    precip = np.where(wet, rng.gamma(shape=1.4, scale=6.8, size=n), 0.0)
    # Winter storm enhancement
    winter_boost = np.where(temperature < 0.0, 1.18, 1.0)
    precip = precip * winter_boost

    pet = np.clip(
        1.9 - 1.75 * np.cos(2 * np.pi * (doy - 20) / 365.25) + rng.normal(0.0, 0.18, size=n),
        0.15,
        4.6,
    )

    prelim = Basin(
        basin_id="alpine_snow_daily",
        dates=dates,
        precipitation=precip,
        pet=pet,
        temperature=temperature,
        area_km2=285.0,
        latitude=46.8,
        timestep="daily",
    )
    q_true = get_model("HBV").simulate(
        prelim,
        {
            "maxbas": 2.4,
            "tthres": 0.5,
            "dd": 3.2,
            "fc": 260.0,
            "beta": 2.2,
            "pwp": 0.65,
            "k0": 0.25,
            "k1": 0.09,
            "k2": 0.015,
            "kp": 0.04,
            "lthres": 35.0,
            "snow0": 25.0,
            "s0": 0.5,
            "w01": 8.0,
            "w02": 12.0,
        },
    )
    noise = rng.normal(0.0, 0.05 * np.maximum(q_true, 0.15))
    qobs = np.maximum(0.01, q_true + noise)
    return replace(prelim, qobs=qobs)


def _build_mediterranean_monthly() -> Basin:
    rng = np.random.default_rng(3141)
    dates = pd.date_range("2009-01-01", "2023-12-01", freq="MS")
    n = len(dates)
    month = dates.month.to_numpy(dtype=float)

    # Wet winters (Nov-Feb), dry summers (Jun-Sep)
    mean_p = 80.0 + 62.0 * np.cos(2 * np.pi * (month - 1.0) / 12.0)
    precip = np.clip(rng.gamma(shape=3.2, scale=mean_p / 3.2), 5.0, 210.0)
    pet = np.clip(
        102.0 - 74.0 * np.cos(2 * np.pi * (month - 1.0) / 12.0) + rng.normal(0.0, 6.5, size=n),
        25.0,
        190.0,
    )
    temperature = (
        16.8
        - 9.4 * np.cos(2 * np.pi * (month - 1.0) / 12.0)
        + rng.normal(0.0, 1.1, size=n)
    )

    prelim = Basin(
        basin_id="mediterranean_monthly",
        dates=dates,
        precipitation=precip,
        pet=pet,
        temperature=temperature,
        area_km2=850.0,
        latitude=38.5,
        timestep="monthly",
    )
    q_true = get_model("GR2M").simulate(
        prelim, {"x1": 420.0, "x2": 0.88, "s0": 0.5, "r0": 0.35}
    )
    noise = rng.normal(0.0, 0.04 * np.maximum(q_true, 0.5))
    qobs = np.maximum(0.05, q_true + noise)
    return replace(prelim, qobs=qobs)


def _build_continental_annual() -> Basin:
    rng = np.random.default_rng(4242)
    dates = pd.date_range("1984-01-01", "2023-01-01", freq="YS")
    n = len(dates)
    idx = np.arange(n, dtype=float)

    # Multi-year wet/dry oscillation
    precip = np.clip(
        835.0 + 130.0 * np.sin(2 * np.pi * idx / 11.0) + rng.normal(0.0, 95.0, size=n),
        520.0,
        1220.0,
    )
    # GR1A requires strictly positive annual PET
    pet = np.clip(
        595.0 - 40.0 * np.sin(2 * np.pi * idx / 11.0) + rng.normal(0.0, 28.0, size=n),
        470.0,
        740.0,
    )
    temperature = 9.0 + 0.8 * np.sin(2 * np.pi * idx / 13.0) + rng.normal(0.0, 0.65, size=n)

    prelim = Basin(
        basin_id="continental_annual",
        dates=dates,
        precipitation=precip,
        pet=pet,
        temperature=temperature,
        area_km2=2400.0,
        latitude=49.0,
        timestep="annual",
    )
    q_true = get_model("GR1A").simulate(prelim, {"x": 0.82})
    noise = rng.normal(0.0, 0.04 * np.maximum(q_true, 5.0))
    qobs = np.maximum(1.0, q_true + noise)
    return replace(prelim, qobs=qobs)


_BUILDERS = {
    "temperate_daily": _build_temperate_daily,
    "alpine_snow_daily": _build_alpine_snow_daily,
    "mediterranean_monthly": _build_mediterranean_monthly,
    "continental_annual": _build_continental_annual,
}


def list_samples() -> list[dict]:
    """Return metadata for all built-in sample catchments."""
    return [
        {**item, "recommended_models": list(item["recommended_models"])}
        for item in _SAMPLE_CATALOG
    ]


def load_sample(sample_id: str) -> Basin:
    """Load a built-in sample catchment by ID as an immutable Basin."""
    if sample_id not in _BUILDERS:
        available = ", ".join(sorted(_BUILDERS))
        raise ValueError(f"Unknown sample {sample_id!r}. Available: {available}")
    if sample_id not in _CACHE:
        _CACHE[sample_id] = _BUILDERS[sample_id]()
    return _CACHE[sample_id]
