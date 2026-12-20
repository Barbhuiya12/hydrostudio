"""Native Python port of all 124 MARRMoT v2.1.1 flux, smoother, routing, and UH helpers.

Original MATLAB/Octave code: Copyright (C) 2019, 2021 Wouter J.M. Knoben, Luca Trotter.
Licensed under GNU GPL v3. See src/hydrostudio/_vendor/marrmot/LICENSE.
"""
from __future__ import annotations

import math
import numpy as np
from scipy.special import erf, gammainc, gammaincc


def _exp(x: float) -> float:
    if x < -709.78:
        return 0.0
    if x > 709.78:
        return math.inf
    return math.exp(x)


def _matlab_mod(x: float, y: float) -> float:
    if y == 0.0:
        return x
    return x - y * math.floor(x / y)


def _pow(base: float, exponent: float) -> float:
    if base < 0.0 and exponent != int(exponent):
        # Match non-complex real behavior during Newton trial steps
        return 0.0
    if base == 0.0 and exponent < 0.0:
        return math.inf
    if base == 0.0 and exponent == 0.0:
        return 1.0
    try:
        return float(base ** exponent)
    except OverflowError:
        return math.inf


def _normcdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _sign(x: float) -> float:
    if x > 0.0:
        return 1.0
    if x < 0.0:
        return -1.0
    return 0.0


# --- Smoothers & distributions ---

def smoothThreshold_storage_logistic(S: float, Smax: float, r: float = 0.01, e: float = 5.0) -> float:
    Smax = max(float(Smax), 0.0)
    if r * Smax == 0.0:
        return 1.0 / (1.0 + _exp((S - Smax + r * e * Smax) / r))
    return 1.0 / (1.0 + _exp((S - Smax + r * e * Smax) / (r * Smax)))


def smoothThreshold_temperature_logistic(T: float, Tt: float, r: float = 0.01) -> float:
    return 1.0 / (1.0 + _exp((T - Tt) / r))


def deficitBasedDistribution(S1: float, S1max: float, S2: float, S2max: float) -> float:
    """Return first fractional split f1 matching single-output MATLAB call usage."""
    rd1 = (S1 - S1max) / S1max
    rd2 = (S2 - S2max) / S2max
    if rd1 + rd2 != 0.0:
        return rd1 / (rd1 + rd2)
    return S1max / (S1max + S2max)


# --- Routing & Unit Hydrographs ---

def route(flux_in: float, uh: np.ndarray) -> float:
    return float(uh[0, 0] * flux_in + uh[1, 0])


def update_uh(uh: np.ndarray, flux_in: float) -> np.ndarray:
    out = uh.copy()
    out[1, :] = out[0, :] * flux_in + out[1, :]
    if out.shape[1] > 1:
        out[1, :-1] = out[1, 1:]
    out[1, -1] = 0.0
    return out


def uh_1_half(d_base: float, delta_t: float) -> np.ndarray:
    delay = d_base / delta_t
    if delay == 0.0:
        delay = 1.0
    n = int(math.ceil(delay))
    sh = np.zeros(n + 1, dtype=float)
    uh = np.zeros((2, n), dtype=float)
    for t in range(1, n + 1):
        sh[t] = (t / delay) ** 2.5 if t < delay else 1.0
        uh[0, t - 1] = sh[t] - sh[t - 1]
    return uh


def uh_2_full(d_base: float, delta_t: float) -> np.ndarray:
    """Matches exact upstream MARRMoT v2 uh_2_full.m formula."""
    delay = d_base / delta_t
    n = int(math.ceil(delay))
    sh = np.zeros(n + 1, dtype=float)
    uh = np.zeros((2, n), dtype=float)
    for t in range(1, n + 1):
        if t <= delay:
            sh[t] = 0.5 * (t / delay) ** 2.5
        elif t < 2.0 * delay:
            sh[t] = 1.0 - 0.5 * (2.0 - t / delay) ** 2.5
        else:
            sh[t] = 1.0
        uh[0, t - 1] = sh[t] - sh[t - 1]
    return uh


def uh_3_half(d_base: float, delta_t: float) -> np.ndarray:
    delay = d_base / delta_t
    if delay == 0.0:
        delay = 1.0
    n = int(math.ceil(delay))
    ff = 1.0 / (0.5 * delay ** 2)
    uh = np.zeros((2, n), dtype=float)
    for t in range(1, n + 1):
        if t <= delay:
            uh[0, t - 1] = ff * (0.5 * t ** 2 - 0.5 * (t - 1) ** 2)
        else:
            uh[0, t - 1] = ff * (0.5 * delay ** 2 - 0.5 * (t - 1) ** 2)
    return uh


def _tri_integral(a: float, b: float, delay: float) -> float:
    """Exact integral of MARRMoT uh_4_full symmetric triangle on [a, b]."""
    d50 = 0.5 * delay
    ff = 0.5 / (0.5 * d50 ** 2)

    def cdf(x: float) -> float:
        if x <= 0.0:
            return 0.0
        if x <= d50:
            return 0.5 * ff * x * x
        if x <= delay:
            rem = delay - x
            return 1.0 - 0.5 * ff * rem * rem
        return 1.0

    return cdf(b) - cdf(a)


def uh_4_full(d_base: float, delta_t: float) -> np.ndarray:
    delay = d_base / delta_t
    if delay == 0.0:
        delay = 1.0
    n = int(math.ceil(delay))
    ord_ = np.array([_tri_integral(t - 1, t, delay) for t in range(1, n + 1)], dtype=float)
    s = float(np.sum(ord_))
    if s > 0.0:
        ord_ = ord_ + (ord_ / s) * (1.0 - s)
    uh = np.zeros((2, n), dtype=float)
    uh[0, :] = ord_
    return uh


def uh_5_half(d_base: float, delta_t: float) -> np.ndarray:
    delay = d_base / delta_t
    if delay == 0.0:
        delay = 1.0
    n = int(math.ceil(delay))
    stepsize = 7.0 / delay
    limits = list(np.arange(0.0, 7.0 + 1e-12 * stepsize, stepsize))
    # Match MATLAB 0:stepsize:7 exact count
    k = int(math.floor(7.0 / stepsize + 1e-12))
    limits = [i * stepsize for i in range(k + 1)]
    limits.append(7.0)
    ord_ = np.zeros(n, dtype=float)
    for t in range(n):
        a = limits[t]
        b = limits[t + 1]
        ord_[t] = _exp(-a) - _exp(-b)
    ord_[-1] += 1.0 - float(np.sum(ord_))
    uh = np.zeros((2, n), dtype=float)
    uh[0, :] = ord_
    return uh


def uh_6_gamma(n_shape: float, k_scale: float, delta_t: float) -> np.ndarray:
    vals: list[float] = []
    peak = 0.0
    t = 1
    while True:
        a = (t - 1) * delta_t / k_scale
        b = t * delta_t / k_scale
        v = float(gammainc(n_shape, b) - gammainc(n_shape, a))
        vals.append(v)
        if v > peak:
            peak = v
        if v < peak * 0.001:
            break
        t += 1
        if t > 50000:
            break
    ord_ = np.asarray(vals, dtype=float)
    s = float(np.sum(ord_))
    if s > 0.0:
        ord_ = ord_ + (ord_ / s) * (1.0 - s)
    uh = np.zeros((2, len(ord_)), dtype=float)
    uh[0, :] = ord_
    return uh


def uh_7_uniform(d_base: float, delta_t: float) -> np.ndarray:
    delay = d_base / delta_t
    n = int(math.ceil(delay))
    ff = 1.0 / delay
    ord_ = np.zeros(n, dtype=float)
    for t in range(1, n + 1):
        if t < delay:
            ord_[t - 1] = ff
        else:
            ord_[t - 1] = _matlab_mod(delay, t - 1) * ff
    uh = np.zeros((2, n), dtype=float)
    uh[0, :] = ord_
    return uh


def uh_8_delay(t_delay: float, delta_t: float) -> np.ndarray:
    delay = t_delay / delta_t
    ord1 = 1.0 - t_delay + math.floor(t_delay)
    ord2 = t_delay - math.floor(t_delay)
    t_start = int(math.floor(delay))
    uh = np.zeros((2, t_start + 2), dtype=float)
    uh[0, t_start] = ord1
    uh[0, t_start + 1] = ord2
    return uh


# --- Flux functions ---

def abstraction_1(p1: float) -> float:
    return p1


def area_1(p1: float, p2: float, S: float, Smin: float, Smax: float, r: float = 0.01, e: float = 5.0) -> float:
    return min(1.0, p1 * _pow(max(0.0, S - Smin) / (Smax - Smin), p2)) * (1.0 - smoothThreshold_storage_logistic(S, Smin, r, e))


def baseflow_1(p1: float, S: float) -> float:
    return p1 * S


def baseflow_2(S: float, p1: float, p2: float, dt: float) -> float:
    return min(_pow((1.0 / p1) * max(S, 0.0), 1.0 / p2), max(S, 0.0) / dt)


def baseflow_3(S: float, Smax: float) -> float:
    return (Smax ** -4.0) / 4.0 * (S ** 5.0)


def baseflow_4(p1: float, p2: float, S: float) -> float:
    return p1 * _exp(-1.0 * p2 * S)


def baseflow_5(p1: float, p2: float, S: float, Smax: float, dt: float) -> float:
    return min(S / dt, p1 * _pow(max(S, 0.0) / Smax, p2))


def baseflow_6(p1: float, p2: float, S: float, dt: float) -> float:
    return min(S / dt, p1 * (S ** 2)) * (1.0 - smoothThreshold_storage_logistic(S, p2))


def baseflow_7(p1: float, p2: float, S: float, dt: float) -> float:
    return min(S / dt, p1 * _pow(max(0.0, S), p2))


def baseflow_8(p1: float, p2: float, S: float, Smax: float) -> float:
    return p1 * (_exp(p2 * min(1.0, max(S, 0.0) / Smax)) - 1.0)


def baseflow_9(p1: float, p2: float, S: float) -> float:
    return p1 * max(0.0, S - p2)


def capillary_1(p1: float, S1: float, S1max: float, S2: float, dt: float) -> float:
    return min(p1 * (1.0 - S1 / S1max), S2 / dt)


def capillary_2(p1: float, S: float, dt: float) -> float:
    return min(p1, S / dt)


def capillary_3(p1: float, p2: float, S1: float, S2: float, dt: float) -> float:
    return min(S2 / dt, p1 * (1.0 - S1 / p2) * smoothThreshold_storage_logistic(S1, p2))


def depression_1(p1: float, p2: float, S: float, Smax: float, flux: float, dt: float) -> float:
    denom = max(Smax - S, 0.0)
    if denom == 0.0:
        arg = -math.inf if p2 * S > 0.0 else (math.inf if p2 * S < 0.0 else 0.0)
    else:
        arg = -1.0 * p2 * S / denom
    return min(p1 * _exp(arg) * flux, max((Smax - S) / dt, 0.0))


def effective_1(In1: float, In2: float) -> float:
    return max(In1 - In2, 0.0)


def evap_1(S: float, Ep: float, dt: float) -> float:
    return min(S / dt, Ep)


def evap_2(p1: float, S: float, Smax: float, Ep: float, dt: float) -> float:
    return min(p1 * S / Smax, Ep, S / dt)


def evap_3(p1: float, S: float, Smax: float, Ep: float, dt: float) -> float:
    return min(S / (p1 * Smax) * Ep, Ep, S / dt)


def evap_4(Ep: float, p1: float, S: float, p2: float, Smax: float, dt: float) -> float:
    return min(Ep * max(0.0, p1 * (S - p2 * Smax) / (Smax - p2 * Smax)), S / dt)


def evap_5(p1: float, S: float, Smax: float, Ep: float, dt: float) -> float:
    return max(min((1.0 - p1) * S / Smax * Ep, S / dt), 0.0)


def evap_6(p1: float, p2: float, S: float, Smax: float, Ep: float, dt: float) -> float:
    return min(p1 * Ep, p1 * Ep * S / (p2 * Smax), S / dt)


def evap_7(S: float, Smax: float, Ep: float, dt: float) -> float:
    return min(S / Smax * Ep, S / dt)


def evap_8(S1: float, S2: float, p1: float, p2: float, Ep: float, dt: float) -> float:
    denom = S1 + S2
    if denom == 0.0:
        return 0.0
    ratio = S1 / denom
    return max(min(ratio * p1 * Ep, ratio * S1 / p2 * p1 * Ep, S1 / dt), 0.0)


def evap_9(S1: float, S2: float, p1: float, Smax: float, Ep: float, dt: float) -> float:
    denom = S1 + S2
    if denom == 0.0:
        return 0.0
    return max(min(S1 / denom * (1.0 - p1) * S1 / (Smax - S2) * Ep, S1 / dt), 0.0)


def evap_10(p1: float, S: float, Smax: float, Ep: float, dt: float) -> float:
    return max(min(p1 * S / Smax * Ep, S / dt), 0.0)


def evap_11(S: float, Smax: float, Ep: float) -> float:
    return max(0.0, (2.0 * S / Smax - (S / Smax) ** 2) * Ep)


def evap_12(S: float, p1: float, Ep: float) -> float:
    return min(1.0, _exp(2.0 * (1.0 - S / p1))) * Ep


def evap_13(p1: float, p2: float, Ep: float, S: float, dt: float) -> float:
    return min(_pow(p1, p2) * Ep, S / dt)


def evap_14(p1: float, p2: float, Ep: float, S1: float, S2: float, S2min: float, dt: float) -> float:
    return min(_pow(p1, p2) * Ep, S1 / dt) * smoothThreshold_storage_logistic(S2, S2min)


def evap_15(Ep: float, S1: float, S1max: float, S2: float, S2min: float, dt: float) -> float:
    return min((S1 / S1max * Ep) * smoothThreshold_storage_logistic(S2, S2min), S1 / dt)


def evap_16(p1: float, S1: float, S2: float, S2min: float, Ep: float, dt: float) -> float:
    return min((p1 * Ep) * smoothThreshold_storage_logistic(S2, S2min), S1 / dt)


def evap_17(p1: float, S: float, Ep: float) -> float:
    return 1.0 / (1.0 + _exp(-1.0 * p1 * S)) * Ep


def evap_18(p1: float, p2: float, p3: float, S: float, Ep: float) -> float:
    return p1 * _exp(-1.0 * p2 * S / p3) * Ep


def evap_19(p1: float, p2: float, S: float, Smax: float, Ep: float, dt: float) -> float:
    return min(S / dt, Ep, p1 * _pow(max(0.0, S / Smax), p2) * Ep)


def evap_20(p1: float, p2: float, S: float, Smax: float, Ep: float, dt: float) -> float:
    return min(p1 * S / (p2 * Smax), Ep, S / dt)


def evap_21(p1: float, p2: float, S: float, Ep: float, dt: float) -> float:
    return min(max(p2, min(S / p1, 1.0)) * Ep, S / dt)


def evap_22(p1: float, p2: float, S: float, Ep: float, dt: float) -> float:
    return min(S / dt, max(0.0, min((S - p1) / (p2 - p1) * Ep, Ep)))


def evap_23(p1: float, p2: float, S: float, Smax: float, Ep: float, dt: float) -> float:
    return min(p1 * Ep + (1.0 - p1) * S / Smax * Ep, p1 * Ep * S / (p2 * Smax) + (1.0 - p1) * S / Smax * Ep, S / dt)


def excess_1(So: float, Smax: float, dt: float) -> float:
    return max((So - Smax) / dt, 0.0)


def exchange_1(p1: float, p2: float, p3: float, S: float, fmax: float, dt: float) -> float:
    return max((p1 * abs(S / dt) + p2 * (1.0 - _exp(-1.0 * p3 * abs(S / dt)))) * _sign(S), -1.0 * fmax)


def exchange_2(p1: float, S1: float, S1max: float, S2: float, S2max: float) -> float:
    return p1 * (S1 / S1max - S2 / S2max)


def exchange_3(p1: float, S: float, p2: float) -> float:
    return p1 * (S - p2)


def infiltration_1(p1: float, p2: float, S: float, Smax: float, fin: float) -> float:
    return min(p1 * _exp((-1.0 * p2 * S) / Smax), fin)


def infiltration_2(p1: float, p2: float, S1: float, S1max: float, flux: float, S2: float, dt: float) -> float:
    return max(min((p1 * _exp(-1.0 * p2 * S1 / S1max)) - flux, S2 / dt), 0.0)


def infiltration_3(In: float, S: float, Smax: float, r: float = 0.01, e: float = 5.0) -> float:
    return In * (1.0 - smoothThreshold_storage_logistic(S, Smax, r, e))


def infiltration_4(fluxIn: float, p1: float) -> float:
    return min(fluxIn, p1)


def infiltration_5(p1: float, p2: float, S1: float, S1max: float, S2: float, S2max: float) -> float:
    return max(0.0, min(1e9, p1 * (1.0 - S1 / S1max) * _pow(max(0.0, S2 / S2max), -1.0 * p2)))


def infiltration_6(p1: float, p2: float, S: float, Smax: float, fin: float) -> float:
    return min(fin, p1 * _pow(max(0.0, S / Smax), p2) * fin)


def infiltration_7(p1: float, p2: float, S: float, Smax: float, In: float, r: float = 0.01, e: float = 5.0) -> float:
    pre_smoother = min(p1 * _exp((-1.0 * p2 * S) / Smax), In)
    return pre_smoother * (1.0 - smoothThreshold_storage_logistic(S, Smax, r, e))


def infiltration_8(S: float, Smax: float, fin: float) -> float:
    return (1.0 if S < Smax else 0.0) * fin


def interception_1(In: float, S: float, Smax: float, r: float = 0.01, e: float = 5.0) -> float:
    return In * (1.0 - smoothThreshold_storage_logistic(S, Smax, r, e))


def interception_2(In: float, p1: float) -> float:
    return max(In - p1, 0.0)


def interception_3(p1: float, In: float) -> float:
    return p1 * In


def interception_4(p1: float, p2: float, t: float, tmax: float, In: float, dt: float) -> float:
    return max(0.0, p1 + (1.0 - p1) * math.cos(2.0 * math.pi * (t * dt - p2) / tmax)) * In


def interception_5(p1: float, p2: float, In: float) -> float:
    return max(p1 * In - p2, 0.0)


def interflow_1(p1: float, S: float, Smax: float, flux: float) -> float:
    return p1 * S / Smax * flux


def interflow_2(p1: float, S: float, p2: float, dt: float) -> float:
    return min(p1 * _pow(max(S, 0.0), 1.0 + p2), max(S / dt, 0.0))


def interflow_3(p1: float, p2: float, S: float, dt: float) -> float:
    return min(p1 * _pow(max(S, 0.0), p2), max(S / dt, 0.0))


def interflow_4(p1: float, p2: float, S: float) -> float:
    return min(max(S, 0.0), p1 * max(S, 0.0) + p2 * (max(S, 0.0) ** 2))


def interflow_5(p1: float, S: float) -> float:
    return p1 * S


def interflow_6(p1: float, p2: float, S1: float, S2: float, S2max: float) -> float:
    return p1 * S1 * (min(1.0, S2 / S2max) - p2) / (1.0 - p2) * (1.0 - smoothThreshold_storage_logistic(S2 / S2max, p2))


def interflow_7(S: float, Smax: float, p1: float, p2: float, p3: float, dt: float) -> float:
    return min(max(0.0, (S - p1 * Smax) / dt), _pow(max(0.0, S - p1 * Smax) / p2, 1.0 / p3))


def interflow_8(S: float, p1: float, p2: float) -> float:
    return max(0.0, p1 * (S - p2))


def interflow_9(S: float, p1: float, p2: float, p3: float, dt: float) -> float:
    return min(max((S - p2) / dt, 0.0), _pow(p1 * max(S - p2, 0.0), p3))


def interflow_10(S: float, p1: float, p2: float, p3: float) -> float:
    return p1 * max(0.0, S - p2) / p3


def interflow_11(p1: float, p2: float, S: float, dt: float, r: float = 0.01, e: float = 5.0) -> float:
    return min(p1, (S - p2) / dt) * (1.0 - smoothThreshold_storage_logistic(S, p2, r, e))


def interflow_12(p1: float, p2: float, p3: float, S: float, Smax: float, dt: float) -> float:
    return (1.0 if S > (p2 * Smax) else 0.0) * min(p1 * _pow(max(S - p2 * Smax, 0.0), p3), max(S / dt, 0.0))


def melt_1(p1: float, p2: float, T: float, S: float, dt: float) -> float:
    return max(min(p1 * (T - p2), S / dt), 0.0)


def melt_2(p1: float, S: float, dt: float) -> float:
    return min(p1, S / dt)


def melt_3(p1: float, p2: float, T: float, S1: float, S2: float, St: float, dt: float, r: float = 0.01, e: float = 5.0) -> float:
    return min(max(p1 * (T - p2), 0.0), S1 / dt) * smoothThreshold_storage_logistic(S2, St, r, e)


def percolation_1(p1: float, S: float, dt: float) -> float:
    return min(p1, S / dt)


def percolation_2(p1: float, S: float, Smax: float, dt: float) -> float:
    return min(S / dt, p1 * S / Smax)


def percolation_3(S: float, Smax: float) -> float:
    return (Smax ** -4.0) / 4.0 * ((4.0 / 9.0) ** 4.0) * (S ** 5.0)


def percolation_4(p1: float, p2: float, p3: float, p4: float, p5: float, S: float, Smax: float, dt: float) -> float:
    return max(0.0, min(S / dt, max(0.0, S / Smax) * (p1 * (1.0 + p2 * _pow(p4 / p5, 1.0 + p3)))))


def percolation_5(p1: float, p2: float, S: float, Smax: float, dt: float) -> float:
    return min(S / dt, p1 * _pow(max(S, 0.0) / Smax, p2))


def percolation_6(p1: float, p2: float, S: float, dt: float) -> float:
    return min(max(0.0, S) / dt, p1 * min(1.0, max(0.0, S) / p2))


def phenology_1(T: float, p1: float, p2: float, Ep: float) -> float:
    return min(1.0, max(0.0, (T - p1) / (p2 - p1))) * Ep


def phenology_2(p1: float, p2: float, p3: float, t: float, tmax: float, dt: float) -> float:
    return p1 * (1.0 + p2 * math.sin(2.0 * math.pi * (t * dt - p3) / tmax))


def rainfall_1(In: float, T: float, p1: float, r: float = 0.01) -> float:
    return In * (1.0 - smoothThreshold_temperature_logistic(T, p1, r))


def rainfall_2(In: float, T: float, p1: float, p2: float) -> float:
    return min(In, max(0.0, In * (T - (p1 - 0.5 * p2)) / p2))


def recharge_1(p1: float, S: float, Smax: float, flux: float) -> float:
    return p1 * S / Smax * flux


def recharge_2(p1: float, S: float, Smax: float, flux: float) -> float:
    return flux * _pow(max(S, 0.0) / Smax, p1)


def recharge_3(p1: float, S: float) -> float:
    return p1 * S


def recharge_4(p1: float, S: float, dt: float) -> float:
    return min(p1, S / dt)


def recharge_5(p1: float, p2: float, S1: float, S2: float) -> float:
    return p1 * S1 * (1.0 - min(1.0, S2 / p2))


def recharge_6(p1: float, p2: float, S: float, dt: float) -> float:
    return min(max(S / dt, 0.0), p1 * _pow(max(S, 0.0), p2))


def recharge_7(p1: float, fin: float) -> float:
    return min(p1, fin)


def recharge_8(p1: float, S: float, Smax: float, p2: float, dt: float) -> float:
    return min(p2 * _pow(max(S, 0.0) / Smax, p1), max(S / dt, 0.0))


def refreeze_1(p1: float, p2: float, p3: float, T: float, S: float, dt: float) -> float:
    return max(min(p1 * p2 * (p3 - T), S / dt), 0.0)


def routing_1(p1: float, p2: float, p3: float, S: float, dt: float) -> float:
    return min(S / dt, p1 * _pow(max(S, 0.0), p2), p3 * S / dt)


def saturation_1(In: float, S: float, Smax: float, r: float = 0.01, e: float = 5.0) -> float:
    return In * (1.0 - smoothThreshold_storage_logistic(S, Smax, r, e))


def saturation_2(S: float, Smax: float, p1: float, In: float) -> float:
    return (1.0 - _pow(min(1.0, max(0.0, 1.0 - S / Smax)), p1)) * In


def saturation_3(S: float, Smax: float, p1: float, In: float) -> float:
    return (1.0 - (1.0 / (1.0 + _exp((S / Smax + 0.5) / p1)))) * In


def saturation_4(S: float, Smax: float, In: float) -> float:
    return max(0.0, (1.0 - (S / Smax) ** 2) * In)


def saturation_5(S: float, p1: float, p2: float, In: float) -> float:
    return (1.0 - min(1.0, _pow(max(S, 0.0) / p1, p2))) * In


def saturation_6(p1: float, S: float, Smax: float, In: float) -> float:
    return p1 * S / Smax * In


def saturation_7(p1: float, p2: float, p3: float, p4: float, p5: float, S: float, In: float) -> float:
    lower = max(p5 * max(S, 0.0) + p4 - p3, 0.0) / p1
    return float(gammaincc(p2, lower)) * In


def saturation_8(p1: float, p2: float, S: float, Smax: float, In: float) -> float:
    return (p1 + (p2 - p1) * S / Smax) * In


def saturation_9(In: float, S: float, St: float, r: float = 0.01, e: float = 5.0) -> float:
    return In * smoothThreshold_storage_logistic(S, St, r, e)


def saturation_10(p1: float, p2: float, p3: float, S: float, In: float) -> float:
    return min(p1, p2 + p2 * _exp(p3 * S)) * In


def saturation_11(p1: float, p2: float, S: float, Smin: float, Smax: float, In: float, r: float = 0.01, e: float = 5.0) -> float:
    return In * min(1.0, p1 * _pow(max(0.0, S - Smin) / (Smax - Smin), p2)) * (1.0 - smoothThreshold_storage_logistic(S, Smin, r, e))


def saturation_12(p1: float, p2: float, In: float) -> float:
    return max(0.0, (p1 - p2) / (1.0 - p2)) * In


def saturation_13(p1: float, p2: float, S: float, In: float) -> float:
    s_pos = max(0.0, S)
    if s_pos == 0.0:
        return 0.0
    z = math.log10(s_pos / p1) / math.log10(p1 / p2)
    return In * _normcdf(z)


def saturation_14(p1: float, p2: float, S: float, Smax: float, In: float) -> float:
    frac = S / Smax
    if frac <= 0.5 - p1:
        coef = _pow(0.5 - p1, 1.0 - p2) * _pow(max(0.0, frac), p2)
    else:
        coef = 1.0 - _pow(0.5 + p1, 1.0 - p2) * _pow(max(0.0, 1.0 - frac), p2)
    return coef * In


def snowfall_1(In: float, T: float, p1: float, r: float = 0.01) -> float:
    return In * smoothThreshold_temperature_logistic(T, p1, r)


def snowfall_2(In: float, T: float, p1: float, p2: float) -> float:
    return min(In, max(0.0, In * (p1 + 0.5 * p2 - T) / p2))


def soilmoisture_1(S1: float, S1max: float, S2: float, S2max: float) -> float:
    return ((S2 * S1max - S1 * S2max) / (S1max + S2max)) * smoothThreshold_storage_logistic(S1 / S1max, S2 / S2max)


def soilmoisture_2(S1: float, S1max: float, S2: float, S2max: float, S3: float, S3max: float) -> float:
    denom = (S2max + S3max) * (S1max + S2max + S3max)
    return (S2 * (S1 * (S2max + S3max) + S1max * (S2 + S3)) / denom) * smoothThreshold_storage_logistic(S1 / S1max, (S2 + S3) / (S2max + S3max))


def split_1(p1: float, In: float) -> float:
    return p1 * In


def split_2(p1: float, In: float) -> float:
    return (1.0 - p1) * In
