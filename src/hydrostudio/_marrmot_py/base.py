"""Core implicit-Euler solver and base class ported from MARRMoT v2.1.1.

Original MATLAB/Octave source:
  - src/hydrostudio/_vendor/marrmot/MARRMoT_model.m
  - src/hydrostudio/_vendor/marrmot/NewtonRaphson.m
Copyright (C) 2019, 2021 Wouter J.M. Knoben, Luca Trotter (GPL-3.0).
NewtonRaphson modified from Mark Mikofski (BSD).
"""
from __future__ import annotations

import math
from typing import Callable

import numpy as np
from scipy.optimize import least_squares, root


def _jacobian(fun: Callable[[np.ndarray], np.ndarray], x: np.ndarray, nf: int, funx: np.ndarray) -> np.ndarray:
    """Forward finite-difference Jacobian matching MARRMoT NewtonRaphson.m."""
    dx = np.finfo(float).eps ** (1.0 / 3.0)
    nx = len(x)
    J = np.zeros((nf, nx), dtype=float)
    for n in range(nx):
        x_step = x.copy()
        x_step[n] += dx
        dF = fun(x_step) - funx
        J[:, n] = dF / dx
    return J


def newton_raphson(
    fun: Callable[[np.ndarray], np.ndarray],
    x0: np.ndarray,
    *,
    tol_x: float = 1e-12,
    tol_fun: float = 1e-6,
    max_iter: int = 100,
) -> tuple[np.ndarray, np.ndarray, int]:
    """Solve nonlinear system F(x) = 0 with cubic/quadratic backtracking line search."""
    x = np.asarray(x0, dtype=float).reshape(-1).copy()
    alpha = 1e-4
    min_lambda = 0.1
    max_lambda = 0.5
    eps = np.finfo(float).eps

    F = np.asarray(fun(x), dtype=float).reshape(-1)
    nf = len(F)
    J = _jacobian(fun, x, nf, F)
    if not np.all(np.isfinite(J)):
        return x, F, -1

    exitflag = 1
    resnorm = float(np.max(np.abs(F))) if nf else 0.0
    resnorm0 = 100.0 * resnorm
    dx = np.zeros_like(x)
    xold = x.copy()
    fold = float(np.dot(F, F))
    slope = 0.0
    lambda_min = 0.0
    lambda2 = 1.0
    f2 = fold

    n_iter = 0
    lam = 1.0
    while (resnorm > tol_fun or lam < 1.0) and exitflag >= 0 and n_iter <= max_iter:
        if lam == 1.0:
            n_iter += 1
            if resnorm0 > 0.0 and resnorm / resnorm0 > 0.2:
                J = _jacobian(fun, x, nf, F)
                if not np.all(np.isfinite(J)):
                    exitflag = -1
                    break
            # Match MATLAB: if rcond(J) <= eps; pinv else solve
            try:
                cond = np.linalg.cond(J)
                rcond = (1.0 / cond) if np.isfinite(cond) and cond > 0.0 else 0.0
            except np.linalg.LinAlgError:
                rcond = 0.0
            if rcond <= eps:
                dx = np.linalg.pinv(J) @ (-F)
            else:
                try:
                    dx = -np.linalg.solve(J, F)
                except np.linalg.LinAlgError:
                    dx = np.linalg.pinv(J) @ (-F)
            g = F @ J
            slope = float(np.dot(g, dx))
            fold = float(np.dot(F, F))
            xold = x.copy()
            denom = float(np.max(np.abs(dx) / np.maximum(np.abs(xold), 1.0))) if len(dx) else 0.0
            lambda_min = tol_x / denom if denom > 0.0 else math.inf

        if lam < lambda_min:
            exitflag = 2
            break
        if not np.all(np.isfinite(dx)):
            exitflag = -1
            break

        x = xold + dx * lam
        F = np.asarray(fun(x), dtype=float).reshape(-1)
        f = float(np.dot(F, F))

        lam1 = lam
        if not np.isfinite(f):
            lam = max_lambda * lam1
        elif f > fold + alpha * lam * slope:
            if lam == 1.0:
                denom_q = 2.0 * (f - fold - slope)
                lam = (-slope / denom_q) if denom_q != 0.0 else max_lambda * lam1
            else:
                diff_l = lam1 - lambda2
                if diff_l == 0.0:
                    lam = max_lambda * lam1
                else:
                    inv_l1_sq = 1.0 / (lam1 * lam1)
                    inv_l2_sq = 1.0 / (lambda2 * lambda2)
                    c1 = f - fold - lam1 * slope
                    c2 = f2 - fold - lambda2 * slope
                    a = (inv_l1_sq * c1 - inv_l2_sq * c2) / diff_l
                    b = (-lambda2 * inv_l1_sq * c1 + lam1 * inv_l2_sq * c2) / diff_l
                    if a == 0.0:
                        lam = (-slope / (2.0 * b)) if b != 0.0 else max_lambda * lam1
                    else:
                        disc = b * b - 3.0 * a * slope
                        if disc < 0.0:
                            lam = max_lambda * lam1
                        elif b <= 0.0:
                            lam = (-b + math.sqrt(disc)) / (3.0 * a)
                        else:
                            lam = -slope / (b + math.sqrt(disc))
                    lam = min(lam, max_lambda * lam1)
        else:
            lam = 1.0

        if lam < 1.0:
            lambda2 = lam1
            f2 = f
            lam = max(lam, min_lambda * lam1)
            continue

        resnorm0 = resnorm
        resnorm = float(np.max(np.abs(F))) if nf else 0.0

    if n_iter >= max_iter:
        exitflag = 0
    return x, F, exitflag


class MARRMoTModel:
    """Native Python superclass mirroring MARRMoT_model.m."""

    numStores: int = 0
    numFluxes: int = 0
    numParams: int = 0
    parRanges: np.ndarray
    JacobPattern: np.ndarray
    StoreNames: list[str]
    FluxNames: list[str]
    FluxGroups: dict[str, list[int]]
    StoreSigns: list[int] | None = None

    def __init__(self) -> None:
        self.theta: np.ndarray | None = None
        self.delta_t: float = 1.0
        self.S0: np.ndarray | None = None
        self.input_climate: np.ndarray | None = None
        self.store_min: np.ndarray = np.zeros(self.numStores, dtype=float)
        self.store_max: np.ndarray = np.full(self.numStores, np.inf, dtype=float)
        self.t: int = 0
        self.stores: np.ndarray | None = None
        self.fluxes: np.ndarray | None = None
        self.uhs: list[np.ndarray] = []
        self.resnorms: np.ndarray | None = None
        self.solvers: np.ndarray | None = None
        self.iters: np.ndarray | None = None
        self.status: int = 0
        self.resnorm_tolerance: float = 0.1
        self.resnorm_maxiter: int = 6

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        raise NotImplementedError

    def step(self) -> None:
        pass

    def _init_all(self) -> None:
        self.store_min = np.zeros(self.numStores, dtype=float)
        self.store_max = np.full(self.numStores, np.inf, dtype=float)
        t_end = self.input_climate.shape[0]
        self.stores = np.zeros((t_end, self.numStores), dtype=float)
        self.fluxes = np.zeros((t_end, self.numFluxes), dtype=float)
        self.resnorms = np.zeros(t_end, dtype=float)
        self.solvers = np.zeros(t_end, dtype=int)
        self.iters = np.zeros(t_end, dtype=int)
        self.uhs = []
        self.init()

    def _ode_approx_ie(self, S: np.ndarray) -> np.ndarray:
        S_vec = np.asarray(S, dtype=float).reshape(-1)
        dS, _ = self.model_fun(S_vec)
        Sold = self.S0 if self.t == 0 else self.stores[self.t - 1]
        return (S_vec - Sold) / self.delta_t - np.asarray(dS, dtype=float)

    def _safe_ode(self, S: np.ndarray) -> np.ndarray:
        try:
            val = self._ode_approx_ie(S)
            if not np.all(np.isfinite(val)):
                return np.full(self.numStores, 1e12, dtype=float)
            return val
        except Exception:
            return np.full(self.numStores, 1e12, dtype=float)

    def _rerun_solver(
        self,
        solver_name: str,
        init_guess: np.ndarray,
        Sold: np.ndarray,
        rng: np.random.Generator,
    ) -> tuple[np.ndarray, np.ndarray, int]:
        max_iter = self.resnorm_maxiter
        resnorm_tol = self.resnorm_tolerance * min(float(np.min(np.abs(Sold))) + 1e-5, 1.0)
        n = self.numStores

        best_x = np.full(n, -1.0, dtype=float)
        best_f = np.full(n, np.inf, dtype=float)
        best_res = math.inf
        best_iter = 1

        it = 1
        while best_res > resnorm_tol:
            if it == 1:
                x0 = init_guess.copy()
            elif it == 2:
                x0 = Sold.copy()
            elif it == 3:
                x0 = np.maximum(-2e4, self.store_min)
            elif it == 4:
                x0 = np.minimum(2e4, self.store_max)
            else:
                x0 = np.maximum(0.0, Sold + rng.standard_normal(n) * Sold / 10.0)

            try:
                if solver_name == "fsolve":
                    sol = root(self._safe_ode, x0, method="hybr", tol=1e-10)
                    cand_x = np.asarray(sol.x, dtype=float).reshape(-1)
                    cand_f = self._safe_ode(cand_x)
                elif solver_name == "lsqnonlin":
                    lb = np.where(np.isfinite(self.store_min), self.store_min, -np.inf)
                    x0_c = np.maximum(x0, lb + np.where(np.isfinite(lb), 0.0, 0.0))
                    # Ensure strict feasibility only if lb > x0
                    x0_c = np.where(x0_c < lb, lb, x0_c)
                    sol = least_squares(
                        self._safe_ode,
                        x0_c,
                        bounds=(lb, np.inf),
                        ftol=1e-12,
                        xtol=1e-12,
                        gtol=1e-12,
                        max_nfev=1000,
                    )
                    cand_x = np.asarray(sol.x, dtype=float).reshape(-1)
                    cand_f = self._safe_ode(cand_x)
                else:
                    raise ValueError(f"Unsupported solver {solver_name!r}")
                cand_res = float(np.dot(cand_f, cand_f))
            except Exception:
                cand_x = x0
                cand_f = np.full(n, np.inf, dtype=float)
                cand_res = math.inf

            if cand_res < best_res:
                best_res = cand_res
                best_x = cand_x
                best_f = cand_f
                best_iter = it

            if it >= max_iter:
                break
            it += 1

        return best_x, best_f, best_iter

    def _solve_stores(self, Sold: np.ndarray, rng: np.random.Generator) -> tuple[np.ndarray, float, int, int]:
        resnorm_tol = self.resnorm_tolerance * min(float(np.min(np.abs(Sold))) + 1e-5, 1.0)
        n = self.numStores
        Snew_v = np.zeros((3, n), dtype=float)
        resnorm_v = np.full(3, np.inf, dtype=float)
        iter_v = np.ones(3, dtype=int)

        try:
            tmp_s, tmp_f, _ = newton_raphson(
                self._ode_approx_ie,
                Sold,
                max_iter=n * 10,
            )
            tmp_res = float(np.dot(tmp_f, tmp_f))
            if not np.isfinite(tmp_res):
                tmp_res = math.inf
        except Exception:
            tmp_s = Sold.copy()
            tmp_res = math.inf
        Snew_v[0] = tmp_s
        resnorm_v[0] = tmp_res

        min_viol_tol = 1e-8

        def is_feasible(s: np.ndarray) -> bool:
            return bool(np.all(np.isfinite(s)) and np.all(s >= self.store_min - min_viol_tol))

        if tmp_res > resnorm_tol or not is_feasible(tmp_s):
            init_guess = tmp_s if np.all(np.isfinite(tmp_s)) else Sold
            tmp_s2, tmp_f2, tmp_it2 = self._rerun_solver("fsolve", init_guess, Sold, rng)
            tmp_res2 = float(np.dot(tmp_f2, tmp_f2))
            Snew_v[1] = tmp_s2
            resnorm_v[1] = tmp_res2 if np.isfinite(tmp_res2) else math.inf
            iter_v[1] = tmp_it2

            if resnorm_v[1] > resnorm_tol or not is_feasible(tmp_s2):
                lb_nudge = np.where(np.isfinite(self.store_min), self.store_min + 1e-9, -np.inf)
                base_guess = tmp_s2 if np.all(np.isfinite(tmp_s2)) else Sold
                init_guess2 = np.maximum(base_guess, lb_nudge)
                tmp_s3, tmp_f3, tmp_it3 = self._rerun_solver("lsqnonlin", init_guess2, Sold, rng)
                tmp_res3 = float(np.dot(tmp_f3, tmp_f3))
                Snew_v[2] = tmp_s3
                resnorm_v[2] = tmp_res3 if np.isfinite(tmp_res3) else math.inf
                iter_v[2] = tmp_it3

        feas_ok = [
            i for i in range(3)
            if np.isfinite(resnorm_v[i]) and is_feasible(Snew_v[i]) and resnorm_v[i] <= resnorm_tol
        ]
        best_idx = min(feas_ok, key=lambda i: resnorm_v[i]) if feas_ok else int(np.argmin(resnorm_v))
        return Snew_v[best_idx], float(resnorm_v[best_idx]), best_idx + 1, int(iter_v[best_idx])

    def run(
        self,
        input_climate: np.ndarray,
        S0: np.ndarray | list[float],
        theta: np.ndarray | list[float],
        delta_t: float = 1.0,
    ) -> None:
        self.delta_t = float(delta_t)
        self.theta = np.asarray(theta, dtype=float).reshape(-1)
        self.S0 = np.asarray(S0, dtype=float).reshape(-1)
        self.input_climate = np.asarray(input_climate, dtype=float)
        if len(self.theta) != self.numParams:
            raise ValueError(f"theta must have {self.numParams} elements")
        if len(self.S0) != self.numStores:
            raise ValueError(f"S0 must have {self.numStores} elements")

        # Deterministic RNG so fallback solves never depend on request history
        rng = np.random.default_rng(0)
        self._init_all()
        t_end = self.input_climate.shape[0]
        for t in range(t_end):
            self.t = t
            Sold = self.S0 if t == 0 else self.stores[t - 1]
            Snew, resnorm, solver_id, iters = self._solve_stores(Sold, rng)
            dS, f = self.model_fun(Snew)
            self.fluxes[t] = np.asarray(f, dtype=float) * self.delta_t
            self.stores[t] = Sold + np.asarray(dS, dtype=float) * self.delta_t
            self.resnorms[t] = resnorm
            self.solvers[t] = solver_id
            self.iters[t] = iters
            self.step()
        self.status = 1

    def get_flux_group(self, name: str) -> np.ndarray:
        indices = self.FluxGroups[name]
        total = np.zeros(self.fluxes.shape[0], dtype=float)
        for signed_idx in indices:
            sign = 1.0 if signed_idx > 0 else -1.0
            total += sign * self.fluxes[:, abs(signed_idx) - 1]
        return total

    def get_streamflow(self) -> np.ndarray:
        return self.get_flux_group("Q")

    def get_actual_evaporation(self) -> np.ndarray:
        if "Ea" not in self.FluxGroups:
            return np.zeros(self.fluxes.shape[0], dtype=float)
        return self.get_flux_group("Ea")

    def water_balance(self) -> float:
        total_p = float(np.sum(self.input_climate[:, 0]))
        out_sum = sum(float(np.sum(self.get_flux_group(k))) for k in self.FluxGroups)
        signs = self.StoreSigns if self.StoreSigns is not None else [1] * self.numStores
        ds = sum(signs[i] * float(self.stores[-1, i] - self.S0[i]) for i in range(self.numStores))
        routed = sum(float(np.sum(uh[1])) for uh in self.uhs)
        return total_p - out_sum - ds - routed

    def stores_dict(self) -> dict[str, np.ndarray]:
        return {name: self.stores[:, i].copy() for i, name in enumerate(self.StoreNames)}
