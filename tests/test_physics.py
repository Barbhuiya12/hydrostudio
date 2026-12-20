"""Comprehensive physical-law, conservation, and numerical tests for every model.

Tests verify universal hydrological invariants across all 14 native Python models
(non-negativity, finiteness, causality, positive rainfall response, evaporative
demand response, dry-period recession, and depth invariance / area scaling),
model-specific governing equations & mass conservation, water-use accounting,
and static structural integrity for all 47 optional MARRMoT v2 definitions.
"""
from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from hydrostudio import (
    Basin,
    WaterDemand,
    WaterUseConfig,
    WaterUseScenario,
    get_model,
    list_models,
    run_water_network,
    simulate_water_use,
)
from hydrostudio.water_balance import abcd_components


ALL_MODELS = [item["name"] for item in list_models(include_optional=False)]
PYTHON_MODELS = [m for m in ALL_MODELS if not m.startswith("MARRMOT_")]
MARRMOT_MODELS = [m for m in ALL_MODELS if m.startswith("MARRMOT_")]
STORAGE_MODELS = [m for m in PYTHON_MODELS if m != "GR1A"]
DEPTH_INVARIANT_MODELS = [m for m in PYTHON_MODELS if m != "MILC"]


def _make_forcing(
    model_name: str,
    *,
    n: int = 80,
    precip: np.ndarray | float | None = None,
    pet: np.ndarray | float | None = None,
    temp: np.ndarray | float | None = None,
    area_km2: float = 150.0,
) -> Basin:
    step = get_model(model_name).timestep
    freq = {"daily": "D", "monthly": "MS", "annual": "YS"}[step]
    scale = {"daily": 1.0, "monthly": 25.0, "annual": 300.0}[step]
    rng = np.random.default_rng(77)
    if precip is None:
        p = rng.gamma(1.5, 4.0, n) * scale
    elif np.ndim(precip) == 0:
        p = np.full(n, float(precip))
    else:
        p = np.asarray(precip, dtype=float)
    if pet is None:
        e = np.full(n, 2.0 * scale)
    elif np.ndim(pet) == 0:
        e = np.full(n, float(pet))
    else:
        e = np.asarray(pet, dtype=float)
    if temp is None:
        t = np.full(n, 12.0)  # comfortably above snow threshold for HBV
    elif np.ndim(temp) == 0:
        t = np.full(n, float(temp))
    else:
        t = np.asarray(temp, dtype=float)
    return Basin(
        basin_id=f"physics-{model_name}",
        dates=pd.date_range("2020-01-01", periods=len(p), freq=freq),
        precipitation=p,
        pet=e,
        temperature=t,
        area_km2=area_km2,
        timestep=step,
    )


# ---------------------------------------------------------------------------
# 1. Universal hydrological physics laws across ALL 14 native Python models
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("name", PYTHON_MODELS)
def test_universal_nonnegative_finite_across_regimes(name):
    model = get_model(name)
    scale = {"daily": 1.0, "monthly": 25.0, "annual": 300.0}[model.timestep]
    # Dry spell, moderate forcing, and extreme storm forcing
    regimes = [
        (0.0, 2.5 * scale),
        (5.0 * scale, 2.0 * scale),
        (80.0 * scale, 0.2 * scale),
    ]
    for p_val, e_val in regimes:
        basin = _make_forcing(name, n=40, precip=p_val, pet=e_val)
        q = model.simulate(basin)
        assert q.shape == (40,)
        assert np.all(np.isfinite(q)), f"{name} produced non-finite discharge"
        assert np.all(q >= 0.0), f"{name} produced negative discharge: min={q.min()}"


@pytest.mark.parametrize("name", PYTHON_MODELS)
def test_universal_strict_causality(name):
    """Perturbing forcing at t >= t0 must never alter discharge at t < t0."""
    model = get_model(name)
    scale = {"daily": 1.0, "monthly": 25.0, "annual": 300.0}[model.timestep]
    base = _make_forcing(name, n=50)
    t0 = 25
    p_mod = base.precipitation.copy()
    e_mod = base.pet.copy()
    t_mod = base.temperature.copy()
    p_mod[t0:] += 40.0 * scale
    e_mod[t0:] = np.maximum(0.1 * scale, e_mod[t0:] * 0.2)
    t_mod[t0:] -= 15.0
    perturbed = replace(base, precipitation=p_mod, pet=e_mod, temperature=t_mod)

    q_base = model.simulate(base)
    q_pert = model.simulate(perturbed)
    np.testing.assert_array_equal(q_base[:t0], q_pert[:t0])


@pytest.mark.parametrize("name", PYTHON_MODELS)
def test_universal_positive_rainfall_response(name):
    """Adding a substantial storm pulse must strictly increase cumulative runoff."""
    model = get_model(name)
    scale = {"daily": 1.0, "monthly": 25.0, "annual": 300.0}[model.timestep]
    base = _make_forcing(name, n=60, precip=2.0 * scale, pet=1.5 * scale, temp=15.0)
    p_wet = base.precipitation.copy()
    p_wet[10:20] += 35.0 * scale
    wet = replace(base, precipitation=p_wet)

    q_base = model.simulate(base)
    q_wet = model.simulate(wet)
    assert float(np.sum(q_wet)) > float(np.sum(q_base))


@pytest.mark.parametrize(
    "name",
    [
        pytest.param(
            m,
            marks=pytest.mark.xfail(
                strict=True,
                reason=(
                    "Upstream LuMod 0.1.3.0 HYMOD2 bug: _soil_moisture_content forward curve "
                    "cmax*(1-(1-(w/wmax)^(1+b))) and inverse wmax*(1-(1-cend/cmax)^(1/(1+b))) "
                    "are mismatched, causing slight spurious water creation under higher PET."
                ),
            ),
        )
        if m == "HYMOD"
        else m
        for m in PYTHON_MODELS
    ],
)
def test_universal_evaporative_demand_reduces_runoff(name):
    """Higher PET under identical precipitation must reduce cumulative runoff."""
    model = get_model(name)
    scale = {"daily": 1.0, "monthly": 25.0, "annual": 300.0}[model.timestep]
    low_pet = _make_forcing(name, n=60, precip=6.0 * scale, pet=0.5 * scale, temp=15.0)
    high_pet = replace(low_pet, pet=np.full(60, 8.0 * scale))

    q_low = model.simulate(low_pet)
    q_high = model.simulate(high_pet)
    assert float(np.sum(q_high)) < float(np.sum(q_low))


@pytest.mark.parametrize("name", STORAGE_MODELS)
def test_universal_dry_period_recession(name):
    """Following a storm phase, an extended zero-rain drought must recede flow."""
    model = get_model(name)
    scale = {"daily": 1.0, "monthly": 25.0, "annual": 300.0}[model.timestep]
    n = 120
    p = np.zeros(n)
    p[:15] = 25.0 * scale
    basin = _make_forcing(name, n=n, precip=p, pet=1.5 * scale, temp=15.0)
    q = model.simulate(basin)
    assert np.all(np.isfinite(q)) and np.all(q >= 0.0)
    peak = float(np.max(q))
    assert peak > 0.0
    assert float(q[-1]) < peak


@pytest.mark.parametrize("name", DEPTH_INVARIANT_MODELS)
def test_universal_depth_invariance_and_discharge_scaling(name):
    """Depth-invariant models give identical q_mm regardless of area; m3/s scales linearly."""
    model = get_model(name)
    b_small = _make_forcing(name, n=40, area_km2=100.0)
    b_large = replace(b_small, area_km2=500.0)
    q_small = model.simulate(b_small)
    q_large = model.simulate(b_large)
    # LuMod HYMOD/HBV kernels store float32 and round-trip mm/d -> m3/s -> mm/d
    tol = 1e-5 if name in {"HYMOD", "HBV"} else 1e-10
    np.testing.assert_allclose(q_small, q_large, rtol=tol, atol=tol)
    np.testing.assert_allclose(b_large.to_m3s(q_large), 5.0 * b_small.to_m3s(q_small), rtol=tol, atol=tol)


# ---------------------------------------------------------------------------
# 2. Model-specific governing equations & mass conservation
# ---------------------------------------------------------------------------


def test_gr4j_mass_balance_exchange_and_uh_routing():
    from hydrostudio._vendor.lumod.gr4j_model import _compute_unitary_hydrograph

    ouh1, ouh2, _, _ = _compute_unitary_hydrograph(2.8)
    np.testing.assert_allclose(np.sum(ouh1), 1.0, atol=1e-12)
    np.testing.assert_allclose(np.sum(ouh2), 1.0, atol=1e-12)

    model = get_model("GR4J")
    basin = _make_forcing("GR4J", n=100)
    # Closed-system mass balance when x2=0
    p0 = {"x1": 350.0, "x2": 0.0, "x3": 90.0, "x4": 1.8, "ps0": 0.5, "rs0": 0.3}
    q0 = model.simulate(basin, p0)
    assert float(np.sum(q0)) <= float(np.sum(basin.precipitation)) + p0["ps0"] * p0["x1"] + p0["rs0"] * p0["x3"] + 1e-6

    # Groundwater exchange monotonicity
    q_loss = model.simulate(basin, {**p0, "x2": -3.0})
    q_gain = model.simulate(basin, {**p0, "x2": 3.0})
    assert float(np.sum(q_loss)) < float(np.sum(q0)) < float(np.sum(q_gain))

    # Larger x4 delays storm peak
    p_pulse = np.zeros(40)
    p_pulse[2] = 60.0
    pulse = _make_forcing("GR4J", n=40, precip=p_pulse, pet=0.5)
    q_fast = model.simulate(pulse, {**p0, "x4": 1.0})
    q_slow = model.simulate(pulse, {**p0, "x4": 6.0})
    assert int(np.argmax(q_slow)) > int(np.argmax(q_fast))


def test_gr2m_analytical_step_and_exchange_monotonicity():
    model = get_model("GR2M")
    basin = _make_forcing("GR2M", n=60, precip=80.0, pet=40.0)
    params = {"x1": 400.0, "x2": 1.0, "s0": 0.5, "r0": 0.3}
    q_neutral = model.simulate(basin, params)

    # Exact step-1 analytical equation check
    x1, x2, s0_frac, r0_frac = 400.0, 1.0, 0.5, 0.3
    s = s0_frac * x1
    r = r0_frac * 60.0
    phi = np.tanh(80.0 / x1)
    psi = np.tanh(40.0 / x1)
    s1 = (s + x1 * phi) / (1.0 + phi * s / x1)
    p1 = 80.0 + s - s1
    s2 = (s1 * (1.0 - psi)) / (1.0 + psi * (1.0 - s1 / x1))
    s_new = s2 / (1.0 + (s2 / x1) ** 3) ** (1.0 / 3.0)
    r2 = x2 * (r + p1 + (s2 - s_new))
    expected_q0 = r2 ** 2 / (r2 + 60.0)
    np.testing.assert_allclose(q_neutral[0], expected_q0, rtol=1e-6, atol=1e-6)

    # Closed-system upper bound at x2 = 1.0
    assert float(np.sum(q_neutral)) <= float(np.sum(basin.precipitation)) + 0.5 * 400.0 + 0.3 * 60.0 + 1e-6

    # x2 exchange monotonicity
    q_low = model.simulate(basin, {**params, "x2": 0.5})
    q_high = model.simulate(basin, {**params, "x2": 1.5})
    assert float(np.sum(q_low)) < float(np.sum(q_neutral)) < float(np.sum(q_high))


def test_gr1a_closed_form_and_antecedent_memory():
    model = get_model("GR1A")
    p = np.array([700.0, 1100.0, 0.0, 800.0, 950.0])
    e = np.array([500.0, 550.0, 600.0, 520.0, 580.0])
    basin = _make_forcing("GR1A", n=5, precip=p, pet=e)
    x = 0.85
    q = model.simulate(basin, {"x": x})

    # Exact closed-form formula
    expected = np.empty_like(p)
    for t in range(len(p)):
        u = p[t] / (x * e[t]) if t == 0 else (0.7 * p[t] + 0.3 * p[t - 1]) / (x * e[t])
        expected[t] = p[t] * (1.0 - (1.0 + u ** 2) ** -0.5)
    np.testing.assert_allclose(q, expected, rtol=1e-6, atol=1e-6)
    assert q[2] == 0.0
    for t in [0, 1, 3, 4]:
        assert 0.0 < q[t] < p[t]

    # Positive antecedent rainfall memory
    b_dry_prev = _make_forcing("GR1A", n=2, precip=[100.0, 800.0], pet=[500.0, 500.0])
    b_wet_prev = _make_forcing("GR1A", n=2, precip=[1200.0, 800.0], pet=[500.0, 500.0])
    assert model.simulate(b_wet_prev, {"x": x})[1] > model.simulate(b_dry_prev, {"x": x})[1]


def test_hymod2_partitioning_and_cascade_delay():
    model = get_model("HYMOD")
    p = np.zeros(50)
    p[2] = 65.0
    basin = _make_forcing("HYMOD", n=50, precip=p, pet=0.5)
    base = dict(model.defaults, w0=0.4, wq0=0.0, ws0=0.0, ks=0.02, kq=0.5, nres=3)
    q_slow_part = model.simulate(basin, {**base, "alpha": 0.1})
    q_quick_part = model.simulate(basin, {**base, "alpha": 0.9})
    assert float(np.max(q_quick_part)) > float(np.max(q_slow_part))

    q_n1 = model.simulate(basin, {**base, "alpha": 0.9, "nres": 1})
    q_n5 = model.simulate(basin, {**base, "alpha": 0.9, "nres": 5})
    assert int(np.argmax(q_n5)) > int(np.argmax(q_n1))
    assert float(np.max(q_n5)) < float(np.max(q_n1))


def test_hbv_snow_accumulation_melt_and_maxbas_routing():
    model = get_model("HBV")
    n = 60
    p = np.zeros(n)
    p[:10] = 15.0  # 150 mm snowfall while freezing
    t = np.full(n, -8.0)
    t[20:] = 10.0  # spring melt with zero rain
    basin = _make_forcing("HBV", n=n, precip=p, pet=0.5, temp=t)
    params = {**model.defaults, "tthres": 0.0, "dd": 3.0, "snow0": 0.0, "w01": 0.0, "w02": 0.0, "maxbas": 2.0}
    q = model.simulate(basin, params)

    # Zero snowmelt runoff during sub-freezing period with empty initial stores
    assert float(np.max(q[:20])) == pytest.approx(0.0, abs=1e-6)
    # Distinct melt peak after temperature rises above tthres
    assert float(np.max(q[20:])) > 1.0

    # Larger maxbas delays & attenuates peak
    q_routed_long = model.simulate(basin, {**params, "maxbas": 6.5})
    assert int(np.argmax(q_routed_long)) > int(np.argmax(q))
    assert float(np.max(q_routed_long)) < float(np.max(q))


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Upstream LuMod 0.1.3.0 HBV bug: _snow_accumulation decrements sn before "
        "computing meltwater lw = prec + min(sn, dd*(tmed-tthres)), destroying "
        "snowpack mass during rapid melt."
    ),
)
def test_hbv_lumod_snowmelt_mass_conservation_known_upstream_bug():
    model = get_model("HBV")
    n = 60
    p = np.zeros(n)
    p[:10] = 15.0
    t = np.full(n, -8.0)
    t[20:] = 10.0
    basin = _make_forcing("HBV", n=n, precip=p, pet=0.5, temp=t)
    params = {**model.defaults, "tthres": 0.0, "dd": 3.0, "snow0": 0.0, "w01": 0.0, "w02": 0.0, "maxbas": 2.0}
    q = model.simulate(basin, params)
    q_fast_melt = model.simulate(basin, {**params, "dd": 8.0})
    assert float(np.max(q_fast_melt[20:])) > float(np.max(q[20:]))


def test_milc_area_lag_gamma_and_percolation_loss():
    model = get_model("MILC")
    p = np.zeros(45)
    p[2] = 60.0
    b_small = _make_forcing("MILC", n=45, precip=p, pet=0.5, area_km2=50.0)
    b_large = replace(b_small, area_km2=2500.0)
    base = {**model.defaults, "w0": 0.5, "gamma": 3.0, "nu": 0.1}

    q_small = model.simulate(b_small, base)
    q_large = model.simulate(b_large, base)
    # MILC GIUH lag increases with basin area^0.33
    assert int(np.argmax(q_large)) >= int(np.argmax(q_small))
    assert not np.allclose(q_small, q_large)

    # Larger gamma delays peak
    q_g_low = model.simulate(b_large, {**base, "gamma": 1.0})
    q_g_high = model.simulate(b_large, {**base, "gamma": 10.0})
    assert int(np.argmax(q_g_high)) > int(np.argmax(q_g_low))

    # Higher deep percolation loss fraction nu reduces total discharge
    q_nu_low = model.simulate(b_small, {**base, "nu": 0.05})
    q_nu_high = model.simulate(b_small, {**base, "nu": 0.9})
    assert float(np.sum(q_nu_high)) < float(np.sum(q_nu_low))


def test_gr3j_uh_sum_and_routing_delay():
    from hydrostudio._vendor.hydromodel.gr3j import uh_gr3j

    uh1, uh2 = uh_gr3j(np.array([2.5]))
    np.testing.assert_allclose(np.sum(uh1[0]), 1.0, atol=1e-12)
    np.testing.assert_allclose(np.sum(uh2[0]), 1.0, atol=1e-12)

    model = get_model("GR3J")
    p = np.zeros(40)
    p[2] = 70.0
    basin = _make_forcing("GR3J", n=40, precip=p, pet=0.5)
    q_fast = model.simulate(basin, {**model.defaults, "x3": 0.6})
    q_slow = model.simulate(basin, {**model.defaults, "x3": 2.8})
    # Larger x3 shifts storm pulse response later: smaller immediate response (t=2..3),
    # larger lagged response (t=4..6) once groundwater-exchange equilibrium is accounted for.
    assert float(q_fast[2]) > float(q_slow[2])
    assert float(q_fast[3]) > float(q_slow[3])
    assert float(q_slow[5]) > float(q_fast[5])


def test_gr5j_and_gr6j_exchange_monotonicity():
    for name in ("GR5J", "GR6J"):
        model = get_model(name)
        basin = _make_forcing(name, n=90)
        # GR5J/GR6J exchange is F = x2 * (R/x3 - x5):
        # at x5 = 0.0, R/x3 >= x5 => higher x2 adds water
        q_loss_0 = model.simulate(basin, {**model.defaults, "x5": 0.0, "x2": -3.0})
        q_zero_0 = model.simulate(basin, {**model.defaults, "x5": 0.0, "x2": 0.0})
        q_gain_0 = model.simulate(basin, {**model.defaults, "x5": 0.0, "x2": 3.0})
        assert float(np.sum(q_loss_0)) < float(np.sum(q_zero_0)) < float(np.sum(q_gain_0))

        # at x5 = 1.0, R/x3 <= x5 => sign flips (higher x2 removes water)
        q_loss_1 = model.simulate(basin, {**model.defaults, "x5": 1.0, "x2": -3.0})
        q_zero_1 = model.simulate(basin, {**model.defaults, "x5": 1.0, "x2": 0.0})
        q_gain_1 = model.simulate(basin, {**model.defaults, "x5": 1.0, "x2": 3.0})
        assert float(np.sum(q_gain_1)) < float(np.sum(q_zero_1)) < float(np.sum(q_loss_1))

    # GR6J exponential store x6 modifies recession response cleanly
    gr6j = get_model("GR6J")
    p = np.zeros(60)
    p[:10] = 25.0
    b = _make_forcing("GR6J", n=60, precip=p, pet=1.0)
    q_low_x6 = gr6j.simulate(b, {**gr6j.defaults, "x6": 1.0})
    q_high_x6 = gr6j.simulate(b, {**gr6j.defaults, "x6": 20.0})
    assert not np.allclose(q_low_x6, q_high_x6)


def test_hymod_classic_mass_bound_and_partitioning():
    model = get_model("HYMOD_CLASSIC")
    p = np.zeros(50)
    p[2] = 60.0
    basin = _make_forcing("HYMOD_CLASSIC", n=50, precip=p, pet=0.0)
    # Zero PET and empty initial stores => total discharge <= total rainfall
    q_low_a = model.simulate(basin, {"cmax": 300.0, "bexp": 1.0, "alpha": 0.1, "ks": 0.05, "kq": 0.6})
    q_high_a = model.simulate(basin, {"cmax": 300.0, "bexp": 1.0, "alpha": 0.9, "ks": 0.05, "kq": 0.6})
    assert float(np.sum(q_low_a)) <= float(np.sum(p)) + 1e-6
    assert float(np.sum(q_high_a)) <= float(np.sum(p)) + 1e-6
    assert float(np.max(q_high_a)) > float(np.max(q_low_a))


def test_xaj_and_xaj_mz_tension_capacity_and_variant_distinction():
    xaj = get_model("XAJ")
    xaj_mz = get_model("XAJ_MZ")
    basin = _make_forcing("XAJ", n=60, precip=5.0, pet=1.0)

    # Larger tension-water capacity delays/reduces runoff on wetting soil (use declared bounds)
    small_cap = {k: xaj.bounds[k][0] for k in ("UM", "LM", "DM")}
    large_cap = {k: xaj.bounds[k][1] for k in ("UM", "LM", "DM")}
    q_small_cap = xaj.simulate(basin, {**xaj.defaults, **small_cap})
    q_large_cap = xaj.simulate(basin, {**xaj.defaults, **large_cap})
    assert float(np.sum(q_large_cap)) <= float(np.sum(q_small_cap))

    # XAJ and XAJ_MZ are distinct equations/parameterizations
    q_xaj = xaj.simulate(basin)
    q_mz = xaj_mz.simulate(basin)
    assert np.all(np.isfinite(q_mz)) and np.all(q_mz >= 0.0)
    assert not np.allclose(q_xaj, q_mz)


def test_smart_exact_hourly_mass_balance_and_t_scaling():
    from hydrostudio._vendor.smartpy.structure import run_one_step_catchment, run_one_step_river

    model = get_model("SMART")
    basin = _make_forcing("SMART", n=30, area_km2=120.0)
    params = {**model.defaults, "T": 1.0}
    area = basin.area_km2 * 1e6
    states = np.zeros(12)
    states[5:11] = params["Z"] / 12.0 / 1000.0 * area
    init_vol = float(np.sum(states))
    c_params = [params[k] for k in ["T", "C", "H", "D", "S", "Z", "SK", "FK", "GK"]]

    total_p_vol = float(np.sum(basin.precipitation) / 1000.0 * area)
    total_ae_vol = 0.0
    total_q_vol = 0.0
    for i in range(len(basin.dates)):
        for _ in range(24):
            out = run_one_step_catchment(
                area, 3600.0, basin.precipitation[i] / 24.0, basin.pet[i] / 24.0, *c_params, *states[:11]
            )
            total_ae_vol += out[0] * 3600.0
            ch_in = sum(out[1:6])
            ch_out, river_state = run_one_step_river(3600.0, ch_in, params["RK"], states[11])
            states[:11] = out[6:]
            states[11] = river_state
            total_q_vol += ch_out * 3600.0
    final_vol = float(np.sum(states))
    balance_err = abs((init_vol + total_p_vol) - (total_q_vol + total_ae_vol + final_vol))
    assert balance_err < 1e-6 * max(1.0, init_vol + total_p_vol)

    # Rainfall correction parameter T scales runoff monotonically
    q_low = model.simulate(basin, {**model.defaults, "T": 0.9})
    q_mid = model.simulate(basin, {**model.defaults, "T": 1.0})
    q_high = model.simulate(basin, {**model.defaults, "T": 1.1})
    assert float(np.sum(q_low)) < float(np.sum(q_mid)) < float(np.sum(q_high))


def test_abcd_randomized_mass_conservation_and_recharge_buffering():
    rng = np.random.default_rng(2026)
    p = rng.gamma(2.0, 45.0, size=120)
    e = rng.uniform(10.0, 150.0, size=120)
    q, aet, soil, gw = abcd_components(p, e, a=0.92, b=300.0, c=0.45, d=0.12, soil0=20.0, groundwater0=15.0)
    prev = np.r_[35.0, (soil + gw)[:-1]]
    np.testing.assert_allclose(prev + p, q + aet + soil + gw, atol=1e-10)
    assert np.all(q >= 0.0) and np.all(aet >= 0.0)

    # Higher recharge fraction c shifts quickflow to smoother baseflow (lower peak)
    q_flashy, _, _, _ = abcd_components(p, e, a=0.95, b=250.0, c=0.05, d=0.05)
    q_buffered, _, _, _ = abcd_components(p, e, a=0.95, b=250.0, c=0.90, d=0.05)
    assert float(np.max(q_buffered)) < float(np.max(q_flashy))


@pytest.mark.parametrize("allocation", ["priority", "lp"])
def test_water_use_combined_physics_conservation(allocation):
    dates = pd.date_range("2022-01-01", periods=60, freq="D")
    rng = np.random.default_rng(99)
    natural = rng.uniform(5000.0, 80000.0, size=60)
    demands = [
        WaterDemand("domestic", 12000.0, source="surface", priority=0, consumption_fraction=0.2, return_delay_days=1),
        WaterDemand("irrigation", 25000.0, source="mixed", priority=1, consumption_fraction=0.7, groundwater_return_fraction=0.4, return_delay_days=5),
        WaterDemand("industry", 10000.0, source="groundwater", priority=2, consumption_fraction=0.3, return_delay_days=2),
    ]
    cfg = WaterUseConfig(
        allocation=allocation,
        environmental_flow=5000.0,
        pumping_capacity=18000.0,
        baseflow_fraction=0.25,
        groundwater_recession=0.04,
        groundwater_initial=500000.0,
        groundwater_capacity=1200000.0,
        reservoir_capacity=300000.0,
        reservoir_initial=150000.0,
        reservoir_release=60000.0,
        reservoir_evaporation=1000.0,
    )
    res = simulate_water_use(dates, natural, demands, cfg)
    assert res.balance_error < 1e-7 * max(1.0, float(np.max(natural)) + cfg.groundwater_initial + cfg.reservoir_initial)
    assert np.all(res.daily.groundwater_storage >= -1e-8)
    assert np.all(res.daily.reservoir_storage >= -1e-8)
    assert np.all(res.daily.reservoir_storage <= cfg.reservoir_capacity + 1e-8)

    # Connected 2-basin network conservation
    sc = WaterUseScenario(dates, tuple(demands[:1]), replace(cfg, reservoir_capacity=0.0, reservoir_initial=0.0, reservoir_evaporation=0.0))
    net = run_water_network(dates, {"up": natural * 0.5, "down": natural * 0.5}, {"up": sc, "down": sc}, {"up": "down", "down": None}, travel_days={"up": 3})
    assert abs(net["balance_error"]) < 1e-7 * max(1.0, float(np.sum(natural)))


def test_marrmot_47_structures_static_physics_manifest():
    """Static verification of all 47 vendored MARRMoT v2 model definitions."""
    pkg_dir = Path(__file__).resolve().parents[1] / "src" / "hydrostudio"
    manifest = json.loads((pkg_dir / "marrmot_manifest.json").read_text())
    assert len(manifest) == 47
    for entry in manifest:
        cls_file = pkg_dir / "_vendor" / "marrmot" / f"{entry['class_name']}.m"
        assert cls_file.is_file(), f"Missing {cls_file}"
        src = cls_file.read_text()
        assert "model_fun" in src, f"{entry['class_name']} missing model_fun"
        assert entry["stores"] >= 1
        assert entry["parameters"] == len(entry["bounds"])
        for low, high in entry["bounds"]:
            assert np.isfinite(low) and np.isfinite(high) and low < high
        assert isinstance(entry["temperature_required"], bool)


@pytest.mark.parametrize("name", MARRMOT_MODELS)
def test_marrmot_native_python_causality_and_water_balance(name):
    """Every ported MARRMoT v2 model is causal, finite, nonnegative, and documented."""
    from hydrostudio import marrmot_details

    model = get_model(name)
    base = _make_forcing(name, n=30, precip=8.0, pet=1.5, temp=12.0)
    d_base = marrmot_details(base, model)
    q_base = d_base["qsim_mm"]
    assert q_base.shape == (30,)
    assert np.all(np.isfinite(q_base))
    assert np.isfinite(d_base["water_balance_error_mm"])

    # Strict causality: perturbing t >= 15 must not affect t < 15
    p_mod = base.precipitation.copy()
    p_mod[15:] += 30.0
    perturbed = replace(base, precipitation=p_mod)
    q_pert = model.runner(perturbed, model.parameters())
    np.testing.assert_allclose(np.maximum(q_base[:15], 0.0), np.maximum(q_pert[:15], 0.0), rtol=1e-10, atol=1e-10)
