# HydroStudio

Interactive and reproducible lumped hydrological modeling, calibration, sensitivity analysis, and water-use allocation — packaged with a built-in web app so anyone can run it locally with zero setup.

[![PyPI](https://img.shields.io/pypi/v/hydrostudio.svg)](https://pypi.org/project/hydrostudio/)
[![Python](https://img.shields.io/pypi/pyversions/hydrostudio.svg)](https://pypi.org/project/hydrostudio/)
[![Tests](https://github.com/Barbhuiya12/hydrostudio/actions/workflows/tests.yml/badge.svg)](https://github.com/Barbhuiya12/hydrostudio/actions/workflows/tests.yml)
[![License: GPL-3.0-only](https://img.shields.io/badge/License-GPL--3.0--only-blue.svg)](https://github.com/Barbhuiya12/hydrostudio/blob/main/LICENSE)

## Install and launch the web app

Requires Python 3.11 or later. No Node.js installation is required at runtime — the compiled web UI is bundled directly inside the package.

```bash
python -m pip install hydrostudio
hydrostudio app
```

`hydrostudio app` (or `hydrostudio ui`) starts the local FastAPI workbench and opens it in your browser. Use built-in sample catchments to explore all 61 native Python hydrological models in one click, or upload your own CSV forcing data.

```bash
hydrostudio app --host 127.0.0.1 --port 8000 --no-browser
hydrostudio doctor
```

## What's inside the web app

1. **Data & Catchments**: 1-click built-in sample loaders (daily temperate, daily alpine snow, monthly, and annual), flexible CSV upload with column preview/mapping and unit selector (`mm` / `m3/s`), catchment summary stats, and interactive forcing explorer (rainfall hyetograph, PET, observed discharge, temperature).
2. **Model Explorer & Live Simulator**: Choose any compatible model, adjust parameters with live sliders, and inspect instant hydrographs, Flow Duration Curves, scatter plots, monthly regimes, and live NSE/KGE/RMSE/log-NSE metrics. Export simulations to CSV.
3. **Calibration Studio**: Run Differential Evolution (`de`), Latin Hypercube Search (`lhs`), or multi-start calibration with single or weighted multi-objective losses, warmup and chronological split controls, parameter bounds/locking, live convergence plot, shaded warmup/calibration/validation hydrograph, "Send to Simulator", and one-click ZIP report export.
4. **Model Arena**: Compare multiple models across one or more loaded catchments with a ranked leaderboard, overlaid hydrographs, and CSV export.
5. **Sensitivity Lab**: Interactive Morris screening (`mu*` vs `sigma`) and variance-based Sobol indices (`S1` & `ST` with 95% bootstrap confidence intervals).
6. **Water-Use & Allocation Lab**: Visual sector builder (Domestic, Irrigation, Industrial, and custom sectors) with presets, reservoir/groundwater/environmental flow controls, Priority vs LP allocation toggle, natural vs managed outflow comparison, storage trajectories, sector supply/unmet breakdown, and exact mass-balance verification.

## Models & features

- **61 native Python hydrological models** (14 core + all 47 MARRMoT v2 structures ported to pure Python — zero MATLAB or Octave required).
- **Built-in sample catchments** via `hydrostudio.samples` (`list_samples`, `load_sample`).
- Single-basin, parallel multi-basin, and shared-parameter calibration.
- Differential evolution, Latin hypercube search, and multi-start fitting.
- Chronological calibration/validation with NSE, KGE, RMSE, and log NSE.
- Morris and Sobol global sensitivity analysis.
- Daily surface/groundwater withdrawals, delayed returns, reservoir regulation, and priority/LP allocation.

| Time step | Native Python models (61 total) |
| --- | --- |
| Daily | 11 core (`GR3J`, `GR4J`, `GR5J`, `GR6J`, `HYMOD`, `HYMOD_CLASSIC`, `HBV`, `MILC`, `XAJ`, `XAJ_MZ`, `SMART`) + 47 MARRMoT v2.1.1 structures (`MARRMOT_01`–`MARRMOT_47`) |
| Monthly | `GR2M`, `ABCD` |
| Annual | `GR1A` |

## Python quick start

Explore using built-in sample data right away:

```python
from hydrostudio import load_sample, CalibrationConfig, run_experiment

basin = load_sample("temperate_daily")

study = run_experiment(
    basin,
    "GR4J",
    CalibrationConfig(warmup=365, calibration_fraction=0.7, seed=42),
    sensitivity="morris",
    output="study-greenfield",
)

print(study["fit"].parameters)
print(study["fit"].validation_metrics)
```

Or load your own CSV forcing file (`date, precipitation, pet, qobs`, plus `temperature` for temperature-dependent models like `HBV`):

```python
from hydrostudio import Basin, CalibrationConfig, run_experiment

basin = Basin.from_csv(
    "basin.csv",
    basin_id="A",
    area_km2=1200,
    q_unit="m3/s",
    timestep="daily",
)

study = run_experiment(
    basin,
    "GR4J",
    CalibrationConfig(warmup=365, calibration_fraction=0.7, seed=42),
    sensitivity="morris",
    output="study-A",
)
```

## CLI commands

All scientific CLI commands are preserved alongside the new web app commands:

```bash
hydrostudio app                          # Launch interactive web app (alias: ui)
hydrostudio doctor                       # Check Python dependencies and all 61 native Python models
hydrostudio models                       # List all 61 native Python models (14 core + 47 MARRMoT)
hydrostudio run <csv> --area 1200 ...    # Forward simulation
hydrostudio calibrate <csv> ...          # Single- or multi-start calibration
hydrostudio experiment <csv> ...         # Calibrate + sensitivity + HTML report
hydrostudio batch <manifest.csv> ...     # Multi-basin calibration
hydrostudio compare <manifest.csv> ...   # Multi-basin, multi-model comparison
```

## Development install

```bash
git clone https://github.com/Barbhuiya12/hydrostudio.git
cd hydrostudio
python -m pip install -e ".[dev]"
pytest
```

To rebuild the frontend bundle (source in `frontend/`):

```bash
cd frontend && npm install && npm run build
```

## License and credits

HydroStudio is distributed under [GPL-3.0-only](https://github.com/Barbhuiya12/hydrostudio/blob/main/LICENSE). It incorporates scientific implementations from LuMod, hydromodel, SMARTpy, and MARRMoT with retained licenses and attribution. See [third-party credits](https://github.com/Barbhuiya12/hydrostudio/blob/main/THIRD_PARTY.md) for sources and model citations.
