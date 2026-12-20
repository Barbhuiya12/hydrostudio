"""Auto-generated native Python port of all 47 MARRMoT v2.1.1 model structures.

Original MATLAB/Octave code: Copyright (C) 2019, 2021 Wouter J.M. Knoben, Luca Trotter.
Licensed under GNU GPL v3. See src/hydrostudio/_vendor/marrmot/LICENSE.
"""
from __future__ import annotations

import math
import numpy as np

from .base import MARRMoTModel
from .fluxes import *  # noqa: F403
from .fluxes import _exp, _pow, _sign


class m_01_collie1_1p_1s(MARRMoTModel):
    numStores = 1
    numFluxes = 2
    numParams = 1
    parRanges = np.array([[1, 2000]], dtype=float)
    StoreNames = ['S1']
    FluxNames = ['ea', 'qse']
    FluxGroups = {'Ea': [1], 'Q': [2]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        S1max = theta[0]
        delta_t = self.delta_t
        S1 = S[0]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        flux_ea = evap_7(S1, S1max, Ep, delta_t)
        flux_qse = saturation_1(P,S1,S1max)
        dS1 = P - flux_ea  - flux_qse
        dS = np.array([dS1], dtype=float)
        fluxes = np.array([flux_ea, flux_qse], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_02_wetland_4p_1s(MARRMoTModel):
    numStores = 1
    numFluxes = 5
    numParams = 4
    parRanges = np.array([[0, 5], [0, 10], [1, 2000], [0, 1]], dtype=float)
    StoreNames = ['S1']
    FluxNames = ['pe', 'ei', 'ew', 'qwsof', 'qwgw']
    FluxGroups = {'Ea': [2, 3], 'Q': [4, 5]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        dw = theta[0]
        betaw = theta[1]
        swmax = theta[2]
        kw = theta[3]
        delta_t = self.delta_t
        S1 = S[0]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_pe = interception_2(P,dw)
        flux_ei = P - flux_pe
        flux_ew = evap_1(S1,Ep,delta_t)
        flux_qwsof = saturation_2(S1,swmax,betaw,flux_pe)
        flux_qwgw = baseflow_1(kw,S1)
        dS1 = flux_pe - flux_ew - flux_qwsof - flux_qwgw
        dS = np.array([dS1], dtype=float)
        fluxes = np.array([flux_pe, flux_ei, flux_ew, flux_qwsof, flux_qwgw], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_03_collie2_4p_1s(MARRMoTModel):
    numStores = 1
    numFluxes = 4
    numParams = 4
    parRanges = np.array([[1, 2000], [0.05, 0.95], [0, 1], [0.05, 0.95]], dtype=float)
    StoreNames = ['S1']
    FluxNames = ['eb', 'ev', 'qse', 'qss']
    FluxGroups = {'Ea': [1, 2], 'Q': [3, 4]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        S1max = theta[0]
        Sfc = theta[1]
        a = theta[2]
        M = theta[3]
        delta_t = self.delta_t
        S1 = S[0]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_eb = evap_7(S1,S1max,(1-M)*Ep,delta_t)
        flux_ev = evap_3(Sfc,S1,S1max,M*Ep,delta_t)
        flux_qse = saturation_1(P,S1,S1max)
        flux_qss = interflow_8(S1,a,Sfc*S1max)
        dS1 = P - flux_eb - flux_ev - flux_qse - flux_qss
        dS = np.array([dS1], dtype=float)
        fluxes = np.array([flux_eb, flux_ev, flux_qse, flux_qss], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_04_newzealand1_6p_1s(MARRMoTModel):
    numStores = 1
    numFluxes = 5
    numParams = 6
    parRanges = np.array([[1, 2000], [0.05, 0.95], [0.05, 0.95], [0, 1], [1, 5], [0, 1]], dtype=float)
    StoreNames = ['S1']
    FluxNames = ['veg', 'ebs', 'qse', 'qss', 'qbf']
    FluxGroups = {'Ea': [1, 2], 'Q': [3, 4, 5]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        s1max = theta[0]
        sfc = theta[1]
        m = theta[2]
        a = theta[3]
        b = theta[4]
        tcbf = theta[5]
        delta_t = self.delta_t
        S1 = S[0]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_veg = evap_6(m,sfc,S1,s1max,Ep,delta_t)
        flux_ebs = evap_5(m,S1,s1max,Ep,delta_t)
        flux_qse = saturation_1(P,S1,s1max)
        flux_qss = interflow_9(S1,a,sfc*s1max,b,delta_t)
        flux_qbf = baseflow_1(tcbf,S1)
        dS1 = P -flux_veg -flux_ebs -flux_qse -flux_qss -flux_qbf
        dS = np.array([dS1], dtype=float)
        fluxes = np.array([flux_veg, flux_ebs, flux_qse, flux_qss, flux_qbf], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_05_ihacres_7p_1s(MARRMoTModel):
    numStores = 1
    numFluxes = 7
    numParams = 7
    parRanges = np.array([[1, 2000], [1, 2000], [0, 10], [0, 1], [1, 700], [1, 700], [0, 119]], dtype=float)
    StoreNames = ['S1']
    FluxNames = ['Ea', 'u', 'uq', 'us', 'xq', 'xs', 'Qt']
    FluxGroups = {'Ea': [1], 'Q': [7]}

    def init(self) -> None:
        theta = self.theta
        delta_t = self.delta_t
        tau_q = theta[4]
        tau_s = theta[5]
        tau_d = theta[6]
        uh_q = uh_5_half(tau_q,delta_t)
        uh_s = uh_5_half(tau_s,delta_t)
        uh_t = uh_8_delay(tau_d,delta_t)
        self.uhs = [uh_q, uh_s, uh_t]

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        lp = theta[0]
        d = theta[1]
        p = theta[2]
        alpha = theta[3]
        delta_t = self.delta_t
        uhs = self.uhs
        uh_q = uhs[0]
        uh_s = uhs[1]
        uh_t = uhs[2]
        S1 = S[0]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        flux_ea = evap_12(S1,lp,Ep)
        flux_u = saturation_5(S1,d,p,P)
        flux_uq = split_1(alpha,flux_u)
        flux_us = split_1(1-alpha,flux_u)
        flux_xq = route(flux_uq, uh_q)
        flux_xs = route(flux_us, uh_s)
        flux_xt = route(flux_xq + flux_xs, uh_t)
        dS1 = -P + flux_ea + flux_u
        dS = dS1
        fluxes = np.array([flux_ea, flux_u, flux_uq, flux_us, flux_xq, flux_xs, flux_xt], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        uhs = self.uhs
        uh_q = uhs[0]
        uh_s = uhs[1]
        uh_t = uhs[2]
        fluxes = self.fluxes[self.t]
        flux_uq = fluxes[2]
        flux_us = fluxes[3]
        flux_xq = fluxes[4]
        flux_xs = fluxes[5]
        uh_q = update_uh(uh_q, flux_uq)
        uh_s = update_uh(uh_s, flux_us)
        uh_t = update_uh(uh_t, flux_xq + flux_xs)
        self.uhs = [uh_q, uh_s, uh_t]


class m_06_alpine1_4p_2s(MARRMoTModel):
    numStores = 2
    numFluxes = 6
    numParams = 4
    parRanges = np.array([[-3, 5], [0, 20], [1, 2000], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2']
    FluxNames = ['ps', 'pr', 'qn', 'ea', 'qse', 'qss']
    FluxGroups = {'Ea': [4], 'Q': [5, 6]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        tt = theta[0]
        ddf = theta[1]
        Smax = theta[2]
        tc = theta[3]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ps = snowfall_1(P,T,tt)
        flux_pr = rainfall_1(P,T,tt)
        flux_qn = melt_1(ddf,tt,T,S1,delta_t)
        flux_ea = evap_1(S2,Ep,delta_t)
        flux_qse = saturation_1(P+flux_qn,S2,Smax)
        flux_qss = baseflow_1(tc,S2)
        dS1 = flux_ps - flux_qn
        dS2 = flux_pr + flux_qn - flux_ea - flux_qse - flux_qss
        dS = np.array([dS1, dS2], dtype=float)
        fluxes = np.array([flux_ps, flux_pr, flux_qn, flux_ea, flux_qse, flux_qss], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_07_gr4j_4p_2s(MARRMoTModel):
    numStores = 2
    numFluxes = 13
    numParams = 4
    parRanges = np.array([[1, 2000], [-20, 20], [1, 300], [0.5, 15]], dtype=float)
    StoreNames = ['S1', 'S2']
    FluxNames = ['pn', 'en', 'ef', 'ps', 'es', 'perc', 'q9', 'q1', 'fr', 'fq', 'qr', 'qt', 'ex']
    FluxGroups = {'Ea': [3, 5], 'Q': [12], 'Exchange': [-13]}

    def init(self) -> None:
        theta = self.theta
        delta_t = self.delta_t
        x1 = theta[0]
        x3 = theta[2]
        x4 = theta[3]
        self.store_max = [x1, x3]
        uh_q9 = uh_1_half(x4,delta_t)
        uh_q1 = uh_2_full(2*x4,delta_t)
        self.uhs = [uh_q9, uh_q1]

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        x1 = theta[0]
        x2 = theta[1]
        x3 = theta[2]
        x4 = theta[3]
        delta_t = self.delta_t
        uhs = self.uhs
        uh_q9 = uhs[0]
        uh_q1 = uhs[1]
        S1 = S[0]
        S2 = S[1]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_pn = max(P-Ep,0)
        flux_en = max(Ep-P,0)
        flux_ef = P - flux_pn
        flux_ps = saturation_4(S1,x1,flux_pn)
        flux_es = evap_11(S1,x1,flux_en)
        flux_perc = percolation_3(S1,x1)
        flux_q9 = route(.9*(flux_pn - flux_ps + flux_perc), uh_q9)
        flux_q1 = route(.1*(flux_pn - flux_ps + flux_perc), uh_q1)
        flux_fr = recharge_2(3.5,S2,x3,x2)
        flux_fq = flux_fr
        flux_qr = baseflow_3(S2,x3)
        flux_qt = flux_qr + max(flux_q1 + flux_fq,0)
        flux_ex = flux_fr + max(flux_q1 + flux_fq,0) - flux_q1
        dS1 = flux_ps - flux_es - flux_perc
        dS2 = flux_q9 + flux_fr - flux_qr
        dS = np.array([dS1, dS2], dtype=float)
        fluxes = np.array([flux_pn, flux_en, flux_ef, flux_ps, flux_es, flux_perc, flux_q9, flux_q1, flux_fr, flux_fq, flux_qr, flux_qt, flux_ex], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        uhs = self.uhs
        uh_q9 = uhs[0]
        uh_q1 = uhs[1]
        fluxes = self.fluxes[self.t]
        flux_pn = fluxes[0]
        flux_ps = fluxes[3]
        flux_perc = fluxes[5]
        uh_q9 = update_uh(uh_q9, .9*(flux_pn - flux_ps + flux_perc))
        uh_q1 = update_uh(uh_q1, .1*(flux_pn - flux_ps + flux_perc))
        self.uhs = [uh_q9, uh_q1]


class m_08_us1_5p_2s(MARRMoTModel):
    numStores = 2
    numFluxes = 9
    numParams = 5
    parRanges = np.array([[0, 1], [0.05, 0.95], [1, 2000], [0.05, 0.95], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2']
    FluxNames = ['eusei', 'eusveg', 'eusbs', 'esatveg', 'esatbs', 'rg', 'se', 'qse', 'qss']
    FluxGroups = {'Ea': [1, 2, 3, 4, 5], 'Q': [8, 9]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        alpha_ei = theta[0]
        m = theta[1]
        smax = theta[2]
        fc = theta[3]
        alpha_ss = theta[4]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_eusei = interception_3(alpha_ei,P)
        flux_eusveg = evap_8(S1,S2,m,fc*(smax-S2),Ep,delta_t)
        flux_eusbs = evap_9(S1,S2,m,smax,Ep,delta_t)
        flux_esatveg = evap_10(m,S2,smax,Ep,delta_t)
        flux_esatbs = evap_5(m,S2,smax,Ep,delta_t)
        flux_rg = saturation_1(P,S1,fc*(smax-S2))
        flux_se = excess_1(S1,fc*(smax-S2),delta_t)
        flux_qse = saturation_1(flux_rg+flux_se,S2,smax)
        flux_qss = baseflow_1(alpha_ss,S2)
        dS1 = P     - flux_eusei - flux_eusveg  - flux_eusbs  - flux_rg  - flux_se
        dS2 = flux_rg + flux_se    - flux_esatveg - flux_esatbs - flux_qse - flux_qss
        dS = np.array([dS1, dS2], dtype=float)
        fluxes = np.array([flux_eusei, flux_eusveg, flux_eusbs, flux_esatveg, flux_esatbs, flux_rg, flux_se, flux_qse, flux_qss], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_09_susannah1_6p_2s(MARRMoTModel):
    numStores = 2
    numFluxes = 7
    numParams = 6
    parRanges = np.array([[1, 2000], [0.05, 0.95], [0.05, 0.95], [1, 50], [0.2, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2']
    FluxNames = ['Ebs', 'Evg', 'Qse', 'Qss', 'qr', 'Qb', 'qt']
    FluxGroups = {'Ea': [1, 2], 'Q': [7]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        sb = theta[0]
        sfc = theta[1]
        m = theta[2]
        a = theta[3]
        b = theta[4]
        r = theta[5]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ebs = evap_5(m,S1,sb,Ep,delta_t)
        flux_eveg = evap_6(m,sfc,S1,sb,Ep,delta_t)
        flux_qse = saturation_1(P,S1,sb)
        flux_qss = interflow_7(S1,sb,sfc,a,b,delta_t)
        flux_qr = baseflow_1(r,flux_qss)
        flux_qb = baseflow_2(S2,a,b,delta_t)
        flux_qt = flux_qse + (flux_qss-flux_qr) + flux_qb
        dS1 = P - flux_ebs - flux_eveg - flux_qse - flux_qss
        dS2 = flux_qr -  flux_qb
        dS = np.array([dS1, dS2], dtype=float)
        fluxes = np.array([flux_ebs, flux_eveg, flux_qse, flux_qss, flux_qr, flux_qb, flux_qt], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_10_susannah2_6p_2s(MARRMoTModel):
    numStores = 2
    numFluxes = 8
    numParams = 6
    parRanges = np.array([[1, 2000], [0.05, 0.95], [0.05, 0.95], [0, 1], [0, 1], [1, 5]], dtype=float)
    StoreNames = ['S1', 'S2']
    FluxNames = ['eus', 'rg', 'se', 'esat', 'qse', 'qss', 'qr', 'qt']
    FluxGroups = {'Ea': [1, 4], 'Q': [8], 'GWsink': [7]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        sb = theta[0]
        phi = theta[1]
        fc = theta[2]
        r = theta[3]
        c = theta[4]
        d = theta[5]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_eus = evap_7(S1,sb,Ep,delta_t)
        flux_rg = saturation_1(P,S1,(sb-S2)*fc/phi)
        flux_se = excess_1(S1,(sb-S2)*fc/phi,delta_t)
        flux_esat = evap_7(S2,sb,Ep,delta_t)
        flux_qse = saturation_1(flux_rg+flux_se,S2,sb)
        flux_qss = interflow_3((1-r)*c,d,S2,delta_t)
        flux_qr = interflow_3(r*c,d,S2,delta_t)
        flux_qt = flux_qse + flux_qss
        dS1 = P - flux_eus - flux_rg - flux_se
        dS2 = flux_rg + flux_se - flux_esat -  flux_qse - flux_qss - flux_qr
        dS = np.array([dS1, dS2], dtype=float)
        fluxes = np.array([flux_eus, flux_rg, flux_se, flux_esat, flux_qse, flux_qss, flux_qr, flux_qt], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_11_collie3_6p_2s(MARRMoTModel):
    numStores = 2
    numFluxes = 7
    numParams = 6
    parRanges = np.array([[1, 2000], [0.05, 0.95], [0, 1], [0.05, 0.95], [1, 5], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2']
    FluxNames = ['eb', 'ev', 'qse', 'qss', 'qsss', 'qsg', 'qt']
    FluxGroups = {'Ea': [1, 2], 'Q': [7]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        S1max = theta[0]
        Sfc = theta[1]
        a = theta[2]
        M = theta[3]
        b = theta[4]
        lambda_ = theta[5]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_eb = evap_7(S1,S1max,(1-M)*Ep,delta_t)
        flux_ev = evap_3(Sfc,S1,S1max,M*Ep,delta_t)
        flux_qse = saturation_1(P,S1,S1max)
        flux_qss = interflow_9(S1,a,Sfc*S1max,b,delta_t)
        flux_qsss = split_1(lambda_,flux_qss)
        flux_qsg = baseflow_2(S2,1/a,1/b,delta_t)
        flux_qt = flux_qse + (1-lambda_)*flux_qss + flux_qsg
        dS1 = P         - flux_eb - flux_ev - flux_qse - flux_qss
        dS2 = flux_qsss - flux_qsg
        dS = np.array([dS1, dS2], dtype=float)
        fluxes = np.array([flux_eb, flux_ev, flux_qse, flux_qss, flux_qsss, flux_qsg, flux_qt], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_12_alpine2_6p_2s(MARRMoTModel):
    numStores = 2
    numFluxes = 7
    numParams = 6
    parRanges = np.array([[-3, 5], [0, 20], [1, 2000], [0.05, 0.95], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2']
    FluxNames = ['ps', 'pr', 'qn', 'ea', 'qse', 'qin', 'qbf']
    FluxGroups = {'Ea': [4], 'Q': [5, 6, 7]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        tt = theta[0]
        ddf = theta[1]
        Smax = theta[2]
        Cfc = theta[3]
        tcin = theta[4]
        tcbf = theta[5]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ps = snowfall_1(P,T,tt)
        flux_pr = rainfall_1(P,T,tt)
        flux_qn = melt_1(ddf,tt,T,S1,delta_t)
        flux_ea = evap_1(S2,Ep,delta_t)
        flux_qse = saturation_1(P+flux_qn,S2,Smax)
        flux_qin = interflow_8(S2,tcin,Cfc*Smax)
        flux_qbf = baseflow_1(tcbf,S2)
        dS1 = flux_ps - flux_qn
        dS2 = flux_pr + flux_qn - flux_ea - flux_qse - flux_qin - flux_qbf
        dS = np.array([dS1, dS2], dtype=float)
        fluxes = np.array([flux_ps, flux_pr, flux_qn, flux_ea, flux_qse, flux_qin, flux_qbf], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_13_hillslope_7p_2s(MARRMoTModel):
    numStores = 2
    numFluxes = 10
    numParams = 7
    parRanges = np.array([[0, 5], [0, 10], [1, 2000], [0, 1], [1, 120], [0, 4], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2']
    FluxNames = ['pe', 'ei', 'ea', 'qse', 'qses', 'qseg', 'c', 'qhgw', 'qhsrf', 'qt']
    FluxGroups = {'Ea': [2, 3], 'Q': [10]}

    def init(self) -> None:
        theta = self.theta
        delta_t = self.delta_t
        th = theta[4]
        uh = uh_3_half(th,delta_t)
        self.uhs = [uh]

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        dw = theta[0]
        betaw = theta[1]
        swmax = theta[2]
        a = theta[3]
        c = theta[5]
        kh = theta[6]
        delta_t = self.delta_t
        uhs = self.uhs
        uh = uhs[0]
        S1 = S[0]
        S2 = S[1]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_pe = interception_2(P,dw)
        flux_ei = P-flux_pe
        flux_ea = evap_1(S1,Ep,delta_t)
        flux_qse = saturation_2(S1,swmax,betaw,flux_pe)
        flux_qses = split_1(a,flux_qse)
        flux_qseg = split_1(1-a,flux_qse)
        flux_c = capillary_2(c,S2,delta_t)
        flux_qhgw = baseflow_1(kh,S2)
        flux_qhsrf = route(flux_qses, uh)
        flux_qt = flux_qhsrf + flux_qhgw
        dS1 = flux_pe   + flux_c - flux_ea - flux_qse
        dS2 = flux_qseg - flux_c - flux_qhgw
        dS = np.array([dS1, dS2], dtype=float)
        fluxes = np.array([flux_pe, flux_ei, flux_ea, flux_qse, flux_qses, flux_qseg, flux_c, flux_qhgw, flux_qhsrf, flux_qt], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        uhs = self.uhs
        uh = uhs[0]
        fluxes = self.fluxes[self.t]
        flux_qses = fluxes[4]
        uh = update_uh(uh, flux_qses)
        self.uhs = [uh]


class m_14_topmodel_7p_2s(MARRMoTModel):
    numStores = 2
    numFluxes = 6
    numParams = 7
    parRanges = np.array([[1, 2000], [0.05, 0.95], [0, 1], [0.1, 200], [0, 1], [1, 7.5], [0.1, 5]], dtype=float)
    StoreNames = ['S1', 'S2']
    FluxNames = ['qof', 'peff', 'ea', 'qex', 'qv', 'qb']
    FluxGroups = {'Ea': [3], 'Q': [1, 4, 6]}
    StoreSigns = [1, -1]

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        suzmax = theta[0]
        st = theta[1]
        kd = theta[2]
        q0 = theta[3]
        f = theta[4]
        chi = theta[5]
        phi = theta[6]
        mu = 3
        lambda_ = chi*phi+mu
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_qof = saturation_7(chi,phi,3,lambda_,f,S2,P)
        flux_peff = P - flux_qof
        flux_ea = evap_3(st,S1,suzmax,Ep,delta_t)
        flux_qex = saturation_1(flux_peff,S1,suzmax)
        flux_qv = interflow_10(S1,kd,st*suzmax,suzmax-st*suzmax)
        flux_qb = baseflow_4(q0,f,S2)
        dS1 = flux_peff - flux_ea - flux_qex - flux_qv
        dS2 = flux_qb - flux_qv
        dS = np.array([dS1, dS2], dtype=float)
        fluxes = np.array([flux_qof, flux_peff, flux_ea, flux_qex, flux_qv, flux_qb], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_15_plateau_8p_2s(MARRMoTModel):
    numStores = 2
    numFluxes = 9
    numParams = 8
    parRanges = np.array([[0, 200], [0, 5], [1, 2000], [0.05, 0.95], [0, 1], [1, 120], [0, 4], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2']
    FluxNames = ['pe', 'ei', 'pie', 'pi', 'et', 'r', 'c', 'qpgw', 'qpieo']
    FluxGroups = {'Ea': [2, 5], 'Q': [8, 9]}

    def init(self) -> None:
        theta = self.theta
        delta_t = self.delta_t
        tp = theta[5]
        self.store_min = np.zeros(self.numStores, dtype=float)
        self.store_max = np.full(self.numStores, np.inf, dtype=float)
        uh = uh_3_half(tp,delta_t)
        self.uhs = [uh]

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        fmax = theta[0]
        dp = theta[1]
        sumax = theta[2]
        lp = theta[3]
        p = theta[4]
        tp = theta[5]
        c = theta[6]
        kp = theta[7]
        delta_t = self.delta_t
        uhs = self.uhs
        uh = uhs[0]
        S1 = S[0]
        S2 = S[1]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_pe = interception_2(P,dp)
        flux_ei = P - flux_pe
        flux_pi = infiltration_4(flux_pe,fmax)
        flux_pie = flux_pe - flux_pi
        flux_et = evap_4(Ep,p,S1,lp,sumax,delta_t)
        flux_c = capillary_2(c,S2,delta_t)
        flux_r = saturation_1((flux_pi+flux_c),S1,sumax)
        flux_qpgw = baseflow_1(kp,S2)
        flux_qpieo = route(flux_pie, uh)
        dS1 = flux_pi + flux_c - flux_et - flux_r
        dS2 = flux_r - flux_c - flux_qpgw
        dS = np.array([dS1, dS2], dtype=float)
        fluxes = np.array([flux_pe, flux_ei, flux_pie, flux_pi, flux_et, flux_r, flux_c, flux_qpgw, flux_qpieo], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        uhs = self.uhs
        uh = uhs[0]
        fluxes = self.fluxes[self.t]
        flux_pie = fluxes[2]
        uh = update_uh(uh, flux_pie)
        self.uhs = [uh]


class m_16_newzealand2_8p_2s(MARRMoTModel):
    numStores = 2
    numFluxes = 8
    numParams = 8
    parRanges = np.array([[0, 5], [1, 2000], [0.05, 0.95], [0.05, 0.95], [0, 1], [1, 5], [0, 1], [1, 120]], dtype=float)
    StoreNames = ['S1', 'S2']
    FluxNames = ['eint', 'qtf', 'veg', 'ebs', 'qse', 'qss', 'qbf', 'qt']
    FluxGroups = {'Ea': [1, 3, 4], 'Q': [8]}

    def init(self) -> None:
        theta = self.theta
        delta_t = self.delta_t
        s1max = theta[0]
        s2max = theta[1]
        d = theta[7]
        self.store_max = [s1max, s2max]
        uh = uh_4_full(d,delta_t)
        self.uhs = [uh]

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        s1max = theta[0]
        s2max = theta[1]
        sfc = theta[2]
        m = theta[3]
        a = theta[4]
        b = theta[5]
        tcbf = theta[6]
        delta_t = self.delta_t
        uhs = self.uhs
        uh = uhs[0]
        S1 = S[0]
        S2 = S[1]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_eint = evap_1(S1,Ep,delta_t)
        flux_qtf = interception_1(P,S1,s1max)
        flux_veg = evap_6(m,sfc,S2,s2max,Ep,delta_t)
        flux_ebs = evap_5(m,S2,s2max,Ep,delta_t)
        flux_qse = saturation_1(flux_qtf,S2,s2max)
        flux_qss = interflow_9(S2,a,sfc*s2max,b,delta_t)
        flux_qbf = baseflow_1(tcbf,S2)
        flux_qt = route(flux_qse + flux_qss + flux_qbf, uh)
        dS1 = P - flux_eint - flux_qtf
        dS2 = flux_qtf - flux_veg - flux_ebs - flux_qse - flux_qss - flux_qbf
        dS = np.array([dS1, dS2], dtype=float)
        fluxes = np.array([flux_eint, flux_qtf, flux_veg, flux_ebs, flux_qse, flux_qss, flux_qbf, flux_qt], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        uhs = self.uhs
        uh = uhs[0]
        fluxes = self.fluxes[self.t]
        flux_qse = fluxes[4]
        flux_qss = fluxes[5]
        flux_qbf = fluxes[6]
        uh = update_uh(uh, flux_qse + flux_qss + flux_qbf)
        self.uhs = [uh]


class m_17_penman_4p_3s(MARRMoTModel):
    numStores = 3
    numFluxes = 7
    numParams = 4
    parRanges = np.array([[1, 2000], [0, 1], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3']
    FluxNames = ['ea', 'qex', 'u1', 'q12', 'et', 'u2', 'q']
    FluxGroups = {'Ea': [1, 5], 'Q': [7]}
    StoreSigns = [1, -1, 1]

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        smax = theta[0]
        phi = theta[1]
        gam = theta[2]
        k1 = theta[3]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ea = evap_1(S1,Ep,delta_t)
        flux_qex = saturation_1(P,S1,smax)
        flux_u1 = split_1(phi,flux_qex)
        flux_q12 = split_1(1-phi,flux_qex)
        flux_et = evap_16(gam,math.inf,S1,0.01,Ep,delta_t)
        flux_u2 = saturation_9(flux_q12,S2,0.01)
        flux_q = baseflow_1(k1,S3)
        dS1 = P       - flux_ea - flux_qex
        dS2 = flux_et + flux_u2 - flux_q12
        dS3 = flux_u1 + flux_u2 - flux_q
        dS = np.array([dS1, dS2, dS3], dtype=float)
        fluxes = np.array([flux_ea, flux_qex, flux_u1, flux_q12, flux_et, flux_u2, flux_q], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_18_simhyd_7p_3s(MARRMoTModel):
    numStores = 3
    numFluxes = 10
    numParams = 7
    parRanges = np.array([[0, 5], [0, 600], [0, 15], [1, 2000], [0, 1], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3']
    FluxNames = ['Ei', 'EXC', 'INF', 'INT', 'REC', 'Et', 'GWF', 'BAS', 'SRUN', 'Qt']
    FluxGroups = {'Ea': [1, 6], 'Q': [10]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        insc = theta[0]
        coeff = theta[1]
        sq = theta[2]
        smsc = theta[3]
        sub = theta[4]
        crak = theta[5]
        k = theta[6]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        flux_Ei = evap_1(S1,Ep,delta_t)
        flux_EXC = interception_1(P,S1,insc)
        flux_INF = infiltration_1(coeff,sq,S2,smsc,flux_EXC)
        flux_INT = interflow_1(sub,S2,smsc,flux_INF)
        flux_REC = recharge_1(crak,S2,smsc,(flux_INF-flux_INT))
        flux_Et = evap_2(10,S2,smsc,Ep,delta_t)
        flux_GWF = saturation_1((flux_INF-flux_INT-flux_REC),S2,smsc)
        flux_BAS = baseflow_1(k,S3)
        flux_SRUN = flux_EXC - flux_INF
        flux_Qt = flux_SRUN + flux_INT + flux_BAS
        flux_SMF = flux_INF-flux_INT-flux_REC
        dS1 = P        - flux_Ei  - flux_EXC
        dS2 = flux_SMF - flux_Et  - flux_GWF
        dS3 = flux_REC + flux_GWF - flux_BAS
        dS = np.array([dS1, dS2, dS3], dtype=float)
        fluxes = np.array([flux_Ei, flux_EXC, flux_INF, flux_INT, flux_REC, flux_Et, flux_GWF, flux_BAS, flux_SRUN, flux_Qt], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_19_australia_8p_3s(MARRMoTModel):
    numStores = 3
    numFluxes = 8
    numParams = 8
    parRanges = np.array([[1, 2000], [0.05, 0.95], [0.01, 1], [0, 1], [1, 5], [0, 1], [0, 1], [1, 5]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3']
    FluxNames = ['eus', 'rg', 'se', 'esat', 'qse', 'qss', 'qr', 'qbf']
    FluxGroups = {'Ea': [1, 4], 'Q': [5, 6, 8]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        sb = theta[0]
        phi = theta[1]
        fc = theta[2]
        alpha_ss = theta[3]
        beta_ss = theta[4]
        k_deep = theta[5]
        alpha_bf = theta[6]
        beta_bf = theta[7]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_eus = evap_7(S1,sb,Ep,delta_t)
        flux_rg = saturation_1(P,S1,(sb-S2)*fc/phi)
        flux_se = excess_1(S1,(sb-S2)*fc/phi,delta_t)
        flux_esat = evap_7(S2,sb,Ep,delta_t)
        flux_qse = saturation_1(flux_rg+flux_se,S2,sb)
        flux_qss = interflow_3(alpha_ss,beta_ss,S2,delta_t)
        flux_qr = recharge_3(k_deep,S2)
        flux_qbf = interflow_3(alpha_bf,beta_bf,S3,delta_t)
        dS1 = P - flux_eus - flux_rg - flux_se
        dS2 = flux_rg + flux_se - flux_esat - flux_qse - flux_qss - flux_qr
        dS3 = flux_qr - flux_qbf
        dS = np.array([dS1, dS2, dS3], dtype=float)
        fluxes = np.array([flux_eus, flux_rg, flux_se, flux_esat, flux_qse, flux_qss, flux_qr, flux_qbf], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_20_gsfb_8p_3s(MARRMoTModel):
    numStores = 3
    numFluxes = 6
    numParams = 8
    parRanges = np.array([[0, 1], [0.05, 0.95], [1, 2000], [0, 20], [0, 200], [0, 1], [0, 1], [1, 300]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3']
    FluxNames = ['ea', 'qs', 'f', 'qb', 'dp', 'qdr']
    FluxGroups = {'Ea': [1], 'Q': [2, 4]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        c = theta[0]
        ndc = theta[1]
        smax = theta[2]
        emax = theta[3]
        frate = theta[4]
        b = theta[5]
        dpf = theta[6]
        sdrmax = theta[7]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ea = evap_20(emax,ndc,S1,smax,Ep,delta_t)
        flux_qs = saturation_1(P,S1,smax)
        flux_f = interflow_11(frate,ndc*smax,S1,delta_t)
        flux_qb = baseflow_9(b*dpf,sdrmax,S2)
        flux_dp = baseflow_1((1-b)*dpf,S2)
        flux_qdr = recharge_5(c,ndc*smax,S3,S1)
        dS1 = P + flux_qdr - flux_ea - flux_qs - flux_f
        dS2 = flux_f - flux_qb - flux_dp
        dS3 = flux_dp - flux_qdr
        dS = np.array([dS1, dS2, dS3], dtype=float)
        fluxes = np.array([flux_ea, flux_qs, flux_f, flux_qb, flux_dp, flux_qdr], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_21_flexb_9p_3s(MARRMoTModel):
    numStores = 3
    numFluxes = 9
    numParams = 9
    parRanges = np.array([[1, 2000], [0, 10], [0, 1], [0, 20], [0.05, 0.95], [1, 5], [1, 15], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3']
    FluxNames = ['ru', 'eur', 'ps', 'rf', 'rs', 'rfl', 'rsl', 'qf', 'qs']
    FluxGroups = {'Ea': [2], 'Q': [8, 9]}

    def init(self) -> None:
        theta = self.theta
        delta_t = self.delta_t
        nlagf = theta[5]
        nlags = theta[6]
        uh_f = uh_3_half(nlagf,delta_t)
        uh_s = uh_3_half(nlags,delta_t)
        self.uhs = [uh_f, uh_s]

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        s1max = theta[0]
        beta = theta[1]
        d = theta[2]
        percmax = theta[3]
        lp = theta[4]
        kf = theta[7]
        ks = theta[8]
        delta_t = self.delta_t
        uhs = self.uhs
        uh_f = uhs[0]
        uh_s = uhs[1]
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ru = saturation_3(S1,s1max,beta,P)
        flux_eur = evap_3(lp,S1,s1max,Ep,delta_t)
        flux_ps = percolation_2(percmax,S1,s1max,delta_t)
        flux_rf = split_1(1-d,P-flux_ru)
        flux_rs = split_1(d,P-flux_ru)
        flux_rfl = route(flux_rf, uh_f)
        flux_rsl = route(flux_ps + flux_rs, uh_s)
        flux_qf = baseflow_1(kf,S2)
        flux_qs = baseflow_1(ks,S3)
        dS1 = flux_ru - flux_eur - flux_ps
        dS2 = flux_rfl - flux_qf
        dS3 = flux_rsl - flux_qs
        dS = np.array([dS1, dS2, dS3], dtype=float)
        fluxes = np.array([flux_ru, flux_eur, flux_ps, flux_rf, flux_rs, flux_rfl, flux_rsl, flux_qf, flux_qs], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        uhs = self.uhs
        uh_f = uhs[0]
        uh_s = uhs[1]
        fluxes = self.fluxes[self.t]
        flux_ps = fluxes[2]
        flux_rf = fluxes[3]
        flux_rs = fluxes[4]
        uh_f = update_uh(uh_f, flux_rf)
        uh_s = update_uh(uh_s, flux_ps + flux_rs)
        self.uhs = [uh_f, uh_s]


class m_22_vic_10p_3s(MARRMoTModel):
    numStores = 3
    numFluxes = 11
    numParams = 10
    parRanges = np.array([[0.1, 5], [0, 1], [1, 365], [1, 2000], [0.01, 0.99], [0, 10], [0, 1], [0, 10], [0, 1], [1, 5]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3']
    FluxNames = ['ei', 'peff', 'iex', 'qie', 'inf', 'et1', 'qex1', 'pc', 'et2', 'qex2', 'qb']
    FluxGroups = {'Ea': [1, 6, 9], 'Q': [4, 7, 10, 11]}

    def init(self) -> None:
        theta = self.theta
        stot = theta[3]
        fsm = theta[4]
        smmax = fsm*stot
        gwmax = (1-fsm)*stot
        tmax = 365.25
        self.aux_theta = np.array([smmax, gwmax, tmax], dtype=float)

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        ibar = theta[0]
        idelta = theta[1]
        ishift = theta[2]
        b = theta[5]
        k1 = theta[6]
        c1 = theta[7]
        k2 = theta[8]
        c2 = theta[9]
        aux_theta = self.aux_theta
        smmax = aux_theta[0]
        gwmax = aux_theta[1]
        tmax = aux_theta[2]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        aux_imax = phenology_2(ibar,idelta,ishift,self.t + 1,tmax,delta_t)
        flux_ei = evap_7(S1,aux_imax,Ep,delta_t)
        flux_peff = interception_1(P,S1,aux_imax)
        flux_iex = excess_1(S1,aux_imax,delta_t)
        flux_qie = saturation_2(S2,smmax,b,flux_peff+flux_iex)
        flux_inf = effective_1(flux_peff+flux_iex,flux_qie)
        flux_et1 = evap_7(S2,smmax,max(0,Ep-flux_ei),delta_t)
        flux_qex1 = saturation_1(flux_inf,S2,smmax)
        flux_pc = percolation_5(k1,c1,S2,smmax,delta_t)
        flux_et2 = evap_7(S3,gwmax,max(0,Ep-flux_ei-flux_et1),delta_t)
        flux_qex2 = saturation_1(flux_pc,S3,gwmax)
        flux_qb = baseflow_5(k2,c2,S3,gwmax,delta_t)
        dS1 = P - flux_ei - flux_peff - flux_iex
        dS2 = flux_inf - flux_et1 - flux_qex1 - flux_pc
        dS3 = flux_pc  - flux_et2 - flux_qex2 - flux_qb
        dS = np.array([dS1, dS2, dS3], dtype=float)
        fluxes = np.array([flux_ei, flux_peff, flux_iex, flux_qie, flux_inf, flux_et1, flux_qex1, flux_pc, flux_et2, flux_qex2, flux_qb], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_23_lascam_24p_3s(MARRMoTModel):
    numStores = 3
    numFluxes = 16
    numParams = 24
    parRanges = np.array([[0, 200], [0, 5], [1, 2000], [0.01, 0.99], [0.01, 0.99], [0.01, 0.99], [0, 5], [0, 10], [0, 5], [0, 10], [0, 200], [0, 5], [0, 1], [0, 1], [0, 10], [0, 1], [0, 1], [0.01, 200], [0, 1], [0, 10], [0.01, 200], [1, 5], [0, 1], [0, 10]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3']
    FluxNames = ['ei', 'pg', 'qse', 'qie', 'pc', 'qsse', 'qsie', 'fa', 'ef', 'rf', 'ea1', 'ea2', 'qa', 'ra', 'qb', 'eb']
    FluxGroups = {'Ea': [1, 9, 11, 12, 16], 'Q': [3, 4, 13]}

    def init(self) -> None:
        theta = self.theta
        stot = theta[2]
        xa = theta[3]
        xf = theta[4]
        na = theta[5]
        amax = xa*stot
        fmax = xf*(stot-amax)
        bmax = (1-xf)*(stot-amax)
        amin = na*amax
        self.aux_theta = np.array([amax, fmax, bmax, amin], dtype=float)

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        af = theta[0]
        bf = theta[1]
        ac = theta[6]
        bc = theta[7]
        ass = theta[8]
        bss = theta[9]
        c = theta[10]
        ag = theta[11]
        bg = theta[12]
        gf = theta[13]
        df = theta[14]
        td = theta[15]
        ab = theta[16]
        bb = theta[17]
        ga = theta[18]
        da = theta[19]
        aa = theta[20]
        ba = theta[21]
        gb = theta[22]
        db = theta[23]
        aux_theta = self.aux_theta
        amax = aux_theta[0]
        fmax = aux_theta[1]
        bmax = aux_theta[2]
        amin = aux_theta[3]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        tmp_phiss = area_1(ass,bss,S2,amin,amax)
        tmp_phic = area_1(ac,bc,S2,amin,amax)
        tmp_fss = infiltration_5(af,bf,S3,bmax,S1,fmax)
        flux_pg = interception_5(bg,ag,P)
        flux_ei = effective_1(P,flux_pg)
        flux_qse = saturation_11(ac,bc,S2,amin,amax,flux_pg)
        flux_pc = infiltration_4(flux_pg-flux_qse,c)
        flux_qie = effective_1(flux_pg-flux_qse,flux_pc)
        flux_qsse = saturation_12(tmp_phiss,tmp_phic,flux_pc)
        flux_fa = infiltration_4(max(0,flux_pc*min(1,(1-tmp_phiss)/(1-tmp_phic))),tmp_fss)
        flux_qsie = effective_1(flux_pc,flux_fa+flux_qsse)
        flux_ef = evap_19(gf,df,S1,fmax,Ep,delta_t)
        flux_rf = recharge_3(td,S1)
        flux_ea1 = evap_1(S2,tmp_phic*Ep,delta_t)
        flux_ea2 = evap_19(ga,da,S2,amax,Ep,delta_t)
        flux_qa = saturation_11(aa,ba,S2,amin,amax,1)
        flux_ra = recharge_4(tmp_phic,tmp_fss,delta_t)
        flux_qb = baseflow_8(bb,ab,S3,bmax)
        flux_eb = evap_19(gb,db,S3,bmax,Ep,delta_t)
        dS1 = flux_fa - flux_ef - flux_rf
        dS2 = flux_qsse + flux_qsie + flux_qb - flux_ea1 -  flux_ea2  - flux_ra   - flux_qa
        dS3 = flux_rf + flux_ra - flux_eb - flux_qb
        dS = np.array([dS1, dS2, dS3], dtype=float)
        fluxes = np.array([flux_ei, flux_pg, flux_qse, flux_qie, flux_pc, flux_qsse, flux_qsie, flux_fa, flux_ef, flux_rf, flux_ea1, flux_ea2, flux_qa, flux_ra, flux_qb, flux_eb], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_24_mopex1_5p_4s(MARRMoTModel):
    numStores = 4
    numFluxes = 7
    numParams = 5
    parRanges = np.array([[1, 2000], [0, 1], [0, 1], [1, 2000], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4']
    FluxNames = ['et1', 'q1f', 'qw', 'et2', 'q2u', 'qf', 'qs']
    FluxGroups = {'Ea': [1, 4], 'Q': [6, 7]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        s1max = theta[0]
        tw = theta[1]
        tu = theta[2]
        se = theta[3]
        tc = theta[4]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_et1 = evap_7(S1,s1max,Ep,delta_t)
        flux_q1f = saturation_1(P,S1,s1max)
        flux_qw = recharge_3(tw,S1)
        flux_et2 = evap_7(S2,se,Ep,delta_t)
        flux_q2u = baseflow_1(tu,S2)
        flux_qf = baseflow_1(tc,S3)
        flux_qs = baseflow_1(tc,S4)
        dS1 = P - flux_et1 - flux_q1f - flux_qw
        dS2 = flux_qw - flux_et2 - flux_q2u
        dS3 = flux_q1f - flux_qf
        dS4 = flux_q2u - flux_qs
        dS = np.array([dS1, dS2, dS3, dS4], dtype=float)
        fluxes = np.array([flux_et1, flux_q1f, flux_qw, flux_et2, flux_q2u, flux_qf, flux_qs], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_25_tcm_6p_4s(MARRMoTModel):
    numStores = 4
    numFluxes = 11
    numParams = 6
    parRanges = np.array([[0, 1], [1, 2000], [0, 1], [0, 1], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4']
    FluxNames = ['pn', 'en', 'pby', 'pin', 'ea', 'et', 'qex1', 'qex2', 'quz', 'a', 'q']
    FluxGroups = {'Ea': [2, 5, 6], 'Q': [11], 'Abstraction': [10]}
    StoreSigns = [1, -1, 1, 1]

    def init(self) -> None:
        fa = self.theta[4]
        P = self.input_climate[:, 0]
        ca = fa * float(np.mean(P))
        self.aux_theta = np.array([ca], dtype=float)

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        phi = theta[0]
        rc = theta[1]
        gam = theta[2]
        k1 = theta[3]
        k2 = theta[5]
        ca = self.aux_theta[0]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_pn = effective_1(P,Ep)
        flux_en = P - flux_pn
        flux_pby = split_1(phi,flux_pn)
        flux_pin = split_1(1-phi,flux_pn)
        flux_ea = evap_1(S1,Ep,delta_t)
        flux_et = evap_16(gam,math.inf,S1,0.01,Ep,delta_t)
        flux_qex1 = saturation_1(flux_pin,S1,rc)
        flux_qex2 = saturation_9(flux_qex1,S2,0.01)
        flux_quz = baseflow_1(k1,S3)
        flux_a = abstraction_1(ca)
        flux_q = baseflow_6(k2,0,S4,delta_t)
        dS1 = flux_pin  - flux_ea   - flux_qex1
        dS2 = flux_et   + flux_qex2 - flux_qex1
        dS3 = flux_qex2 + flux_pby  - flux_quz
        dS4 = flux_quz  - flux_a    - flux_q
        dS = np.array([dS1, dS2, dS3, dS4], dtype=float)
        fluxes = np.array([flux_pn, flux_en, flux_pby, flux_pin, flux_ea, flux_et, flux_qex1, flux_qex2, flux_quz, flux_a, flux_q], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_26_flexi_10p_4s(MARRMoTModel):
    numStores = 4
    numFluxes = 11
    numParams = 10
    parRanges = np.array([[1, 2000], [0, 10], [0, 1], [0, 20], [0.05, 0.95], [1, 5], [1, 15], [0, 1], [0, 1], [0, 5]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4']
    FluxNames = ['peff', 'ei', 'ru', 'eur', 'ps', 'rf', 'rs', 'rfl', 'rsl', 'qf', 'qs']
    FluxGroups = {'Ea': [2, 4], 'Q': [10, 11]}

    def init(self) -> None:
        theta = self.theta
        delta_t = self.delta_t
        nlagf = theta[5]
        nlags = theta[6]
        uh_f = uh_3_half(nlagf,delta_t)
        uh_s = uh_3_half(nlags,delta_t)
        self.uhs = [uh_f, uh_s]

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        smax = theta[0]
        beta = theta[1]
        d = theta[2]
        percmax = theta[3]
        lp = theta[4]
        kf = theta[7]
        ks = theta[8]
        imax = theta[9]
        delta_t = self.delta_t
        uhs = self.uhs
        uh_f = uhs[0]
        uh_s = uhs[1]
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_peff = interception_1(P,S1,imax)
        flux_ei = evap_1(S1,Ep,delta_t)
        flux_ru = saturation_3(S2,smax,beta,flux_peff)
        flux_eur = evap_3(lp,S2,smax,Ep,delta_t)
        flux_ps = percolation_2(percmax,S2,smax,delta_t)
        flux_rf = split_1(1-d,flux_peff-flux_ru)
        flux_rs = split_1(d,flux_peff-flux_ru)
        flux_rfl = route(flux_rf, uh_f)
        flux_rsl = route(flux_ps + flux_rs, uh_s)
        flux_qf = baseflow_1(kf,S3)
        flux_qs = baseflow_1(ks,S4)
        dS1 = P - flux_peff - flux_ei
        dS2 = flux_ru - flux_eur - flux_ps
        dS3 = flux_rfl - flux_qf
        dS4 = flux_rsl - flux_qs
        dS = np.array([dS1, dS2, dS3, dS4], dtype=float)
        fluxes = np.array([flux_peff, flux_ei, flux_ru, flux_eur, flux_ps, flux_rf, flux_rs, flux_rfl, flux_rsl, flux_qf, flux_qs], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        uhs = self.uhs
        uh_f = uhs[0]
        uh_s = uhs[1]
        fluxes = self.fluxes[self.t]
        flux_ps = fluxes[4]
        flux_rf = fluxes[5]
        flux_rs = fluxes[6]
        uh_f = update_uh(uh_f, flux_rf)
        uh_s = update_uh(uh_s, flux_ps + flux_rs)
        self.uhs = [uh_f, uh_s]


class m_27_tank_12p_4s(MARRMoTModel):
    numStores = 4
    numFluxes = 12
    numParams = 12
    parRanges = np.array([[0, 1], [0, 1], [0, 1], [0, 1], [0, 1], [0, 1], [0, 1], [0, 1], [1, 2000], [0.01, 0.99], [0.01, 0.99], [0.01, 0.99]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4']
    FluxNames = ['y1', 'y2', 'y3', 'y4', 'y5', 'e1', 'e2', 'e3', 'e4', 'f12', 'f23', 'f34']
    FluxGroups = {'Ea': [6, 7, 8, 9], 'Q': [1, 2, 3, 4, 5]}

    def init(self) -> None:
        theta = self.theta
        a1 = theta[3]
        fa = theta[4]
        fb = theta[5]
        fc = theta[6]
        fd = theta[7]
        st = theta[8]
        f2 = theta[9]
        f1 = theta[10]
        f3 = theta[11]
        t2 = f2*st
        t1 = t2+f1*(st-t2)
        t3 = f3*(st-t1)
        t4 = st-t1-t3
        a2 = fa*a1
        b1 = fb*a2
        c1 = fc*b1
        d1 = fd*c1
        self.aux_theta = np.array([t2, t1, t3, t4, a2, b1, c1, d1], dtype=float)

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        a0 = theta[0]
        b0 = theta[1]
        c0 = theta[2]
        a1 = theta[3]
        aux_theta = self.aux_theta
        t2 = aux_theta[0]
        t1 = aux_theta[1]
        t3 = aux_theta[2]
        t4 = aux_theta[3]
        a2 = aux_theta[4]
        b1 = aux_theta[5]
        c1 = aux_theta[6]
        d1 = aux_theta[7]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_y1 = interflow_8(S1,a1,t1)
        flux_y2 = interflow_8(S1,a2,t2)
        flux_y3 = interflow_8(S2,b1,t3)
        flux_y4 = interflow_8(S3,c1,t4)
        flux_y5 = baseflow_1(d1,S4)
        flux_e1 = evap_1(S1,Ep,delta_t)
        flux_e2 = evap_1(S2,max(0,Ep-flux_e1),delta_t)
        flux_e3 = evap_1(S3,max(0,Ep-flux_e1-flux_e2),delta_t)
        flux_e4 = evap_1(S4,max(0,Ep-flux_e1-flux_e2-flux_e3),delta_t)
        flux_f12 = recharge_3(a0,S1)
        flux_f23 = recharge_3(b0,S2)
        flux_f34 = recharge_3(c0,S3)
        dS1 = P        - flux_e1 - flux_f12 - flux_y1 - flux_y2
        dS2 = flux_f12 - flux_e2 - flux_f23 - flux_y3
        dS3 = flux_f23 - flux_e3 - flux_f34 - flux_y4
        dS4 = flux_f34 - flux_e4            - flux_y5
        dS = np.array([dS1, dS2, dS3, dS4], dtype=float)
        fluxes = np.array([flux_y1, flux_y2, flux_y3, flux_y4, flux_y5, flux_e1, flux_e2, flux_e3, flux_e4, flux_f12, flux_f23, flux_f34], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_28_xinanjiang_12p_4s(MARRMoTModel):
    numStores = 4
    numFluxes = 10
    numParams = 12
    parRanges = np.array([[0, 1], [-0.49, 0.49], [0, 10], [1, 2000], [0.01, 0.99], [0.01, 0.99], [0.01, 0.99], [0, 10], [0, 1], [0, 1], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4']
    FluxNames = ['rb', 'pi', 'e', 'r', 'rs', 'ri', 'rg', 'qs', 'qi', 'qg']
    FluxGroups = {'Ea': [3], 'Q': [8, 9, 10]}

    def init(self) -> None:
        theta = self.theta
        stot = theta[3]
        fwmx = theta[4]
        flm = theta[5]
        wmax = fwmx*stot
        smax = (1-fwmx)*stot
        lm = flm*wmax
        self.aux_theta = np.array([wmax, smax, lm], dtype=float)

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        aim = theta[0]
        a = theta[1]
        b = theta[2]
        c = theta[6]
        ex = theta[7]
        ki = theta[8]
        kg = theta[9]
        ci = theta[10]
        cg = theta[11]
        aux_theta = self.aux_theta
        wmax = aux_theta[0]
        smax = aux_theta[1]
        lm = aux_theta[2]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_rb = split_1(aim,P)
        flux_pi = split_1(1-aim,P)
        flux_e = evap_21(lm,c,S1,Ep,delta_t)
        flux_r = saturation_14(a,b,S1,wmax,flux_pi)
        flux_rs = saturation_2(S2,smax,ex,flux_r)
        flux_ri = saturation_2(S2,smax,ex,S2*ki)
        flux_rg = saturation_2(S2,smax,ex,S2*kg)
        flux_qs = flux_rb + flux_rs
        flux_qi = interflow_5(ci,S3)
        flux_qg = baseflow_1(cg,S4)
        dS1 = flux_pi - flux_e  - flux_r
        dS2 = flux_r  - flux_rs - flux_ri - flux_rg
        dS3 = flux_ri - flux_qi
        dS4 = flux_rg - flux_qg
        dS = np.array([dS1, dS2, dS3, dS4], dtype=float)
        fluxes = np.array([flux_rb, flux_pi, flux_e, flux_r, flux_rs, flux_ri, flux_rg, flux_qs, flux_qi, flux_qg], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_29_hymod_5p_5s(MARRMoTModel):
    numStores = 5
    numFluxes = 8
    numParams = 5
    parRanges = np.array([[1, 2000], [0, 10], [0, 1], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5']
    FluxNames = ['ea', 'pe', 'pf', 'ps', 'qf1', 'qf2', 'qf3', 'qs']
    FluxGroups = {'Ea': [1], 'Q': [7, 8]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        smax = theta[0]
        b = theta[1]
        a = theta[2]
        kf = theta[3]
        ks = theta[4]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ea = evap_7(S1,smax,Ep,delta_t)
        flux_pe = saturation_2(S1,smax,b,P)
        flux_pf = split_1(a,flux_pe)
        flux_ps = split_1(1-a,flux_pe)
        flux_qf1 = baseflow_1(kf,S2)
        flux_qf2 = baseflow_1(kf,S3)
        flux_qf3 = baseflow_1(kf,S4)
        flux_qs = baseflow_1(ks,S5)
        dS1 = P - flux_ea - flux_pe
        dS2 = flux_pf - flux_qf1
        dS3 = flux_qf1 - flux_qf2
        dS4 = flux_qf2 - flux_qf3
        dS5 = flux_ps - flux_qs
        dS = np.array([dS1, dS2, dS3, dS4, dS5], dtype=float)
        fluxes = np.array([flux_ea, flux_pe, flux_pf, flux_ps, flux_qf1, flux_qf2, flux_qf3, flux_qs], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_30_mopex2_7p_5s(MARRMoTModel):
    numStores = 5
    numFluxes = 10
    numParams = 7
    parRanges = np.array([[-3, 3], [0, 20], [1, 2000], [0, 1], [0, 1], [1, 2000], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5']
    FluxNames = ['ps', 'pr', 'qn', 'et1', 'q1f', 'qw', 'et2', 'q2u', 'qf', 'qs']
    FluxGroups = {'Ea': [4, 7], 'Q': [9, 10]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        tcrit = theta[0]
        ddf = theta[1]
        s2max = theta[2]
        tw = theta[3]
        tu = theta[4]
        se = theta[5]
        tc = theta[6]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ps = snowfall_1(P,T,tcrit)
        flux_pr = rainfall_1(P,T,tcrit)
        flux_qn = melt_1(ddf,tcrit,T,S1,delta_t)
        flux_et1 = evap_7(S2,s2max,Ep,delta_t)
        flux_q1f = saturation_1(flux_pr+flux_qn,S2,s2max)
        flux_qw = recharge_3(tw,S2)
        flux_et2 = evap_7(S3,se,Ep,delta_t)
        flux_q2u = baseflow_1(tu,S3)
        flux_qf = baseflow_1(tc,S4)
        flux_qs = baseflow_1(tc,S5)
        dS1 = flux_ps - flux_qn
        dS2 = flux_pr + flux_qn - flux_et1 - flux_q1f - flux_qw
        dS3 = flux_qw - flux_et2 - flux_q2u
        dS4 = flux_q1f - flux_qf
        dS5 = flux_q2u - flux_qs
        dS = np.array([dS1, dS2, dS3, dS4, dS5], dtype=float)
        fluxes = np.array([flux_ps, flux_pr, flux_qn, flux_et1, flux_q1f, flux_qw, flux_et2, flux_q2u, flux_qf, flux_qs], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_31_mopex3_8p_5s(MARRMoTModel):
    numStores = 5
    numFluxes = 11
    numParams = 8
    parRanges = np.array([[-3, 3], [0, 20], [1, 2000], [0, 1], [0, 1], [0.05, 0.95], [1, 2000], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5']
    FluxNames = ['ps', 'pr', 'qn', 'et1', 'q1f', 'qw', 'et2', 'q2f', 'q2u', 'qf', 'qs']
    FluxGroups = {'Ea': [4, 7], 'Q': [10, 11]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        tcrit = theta[0]
        ddf = theta[1]
        s2max = theta[2]
        tw = theta[3]
        tu = theta[4]
        se = theta[5]
        s3max = theta[6]
        tc = theta[7]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ps = snowfall_1(P,T,tcrit)
        flux_pr = rainfall_1(P,T,tcrit)
        flux_qn = melt_1(ddf,tcrit,T,S1,delta_t)
        flux_et1 = evap_7(S2,s2max,Ep,delta_t)
        flux_q1f = saturation_1(flux_pr+flux_qn,S2,s2max)
        flux_qw = recharge_3(tw,S2)
        flux_et2 = evap_7(S3,se*s3max,Ep,delta_t)
        flux_q2f = saturation_1(flux_qw,S3,s3max)
        flux_q2u = baseflow_1(tu,S3)
        flux_qf = baseflow_1(tc,S4)
        flux_qs = baseflow_1(tc,S5)
        dS1 = flux_ps - flux_qn
        dS2 = flux_pr + flux_qn - flux_et1 - flux_q1f - flux_qw
        dS3 = flux_qw - flux_et2 - flux_q2f - flux_q2u
        dS4 = flux_q1f + flux_q2f - flux_qf
        dS5 = flux_q2u - flux_qs
        dS = np.array([dS1, dS2, dS3, dS4, dS5], dtype=float)
        fluxes = np.array([flux_ps, flux_pr, flux_qn, flux_et1, flux_q1f, flux_qw, flux_et2, flux_q2f, flux_q2u, flux_qf, flux_qs], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_32_mopex4_10p_5s(MARRMoTModel):
    numStores = 5
    numFluxes = 12
    numParams = 10
    parRanges = np.array([[-3, 3], [0, 20], [1, 2000], [0, 1], [0, 1], [1, 365], [0, 1], [0.05, 0.95], [1, 2000], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5']
    FluxNames = ['ps', 'pr', 'qn', 'et1', 'i', 'q1f', 'qw', 'et2', 'q2f', 'q2u', 'qf', 'qs']
    FluxGroups = {'Ea': [4, 5, 8], 'Q': [11, 12]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        tcrit = theta[0]
        ddf = theta[1]
        s2max = theta[2]
        tw = theta[3]
        i_alpha = theta[4]
        i_s = theta[5]
        tu = theta[6]
        se = theta[7]
        s3max = theta[8]
        tc = theta[9]
        tmax = 365.25
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ps = snowfall_1(P,T,tcrit)
        flux_pr = rainfall_1(P,T,tcrit)
        flux_qn = melt_1(ddf,tcrit,T,S1,delta_t)
        flux_et1 = evap_7(S2,s2max,Ep,delta_t)
        flux_i = interception_4(i_alpha,i_s,self.t + 1,tmax,flux_pr,delta_t)
        flux_q1f = saturation_1(flux_pr+flux_qn,S2,s2max)
        flux_qw = recharge_3(tw,S2)
        flux_et2 = evap_7(S3,se*s3max,Ep,delta_t)
        flux_q2f = saturation_1(flux_qw,S3,s3max)
        flux_q2u = baseflow_1(tu,S3)
        flux_qf = baseflow_1(tc,S4)
        flux_qs = baseflow_1(tc,S5)
        dS1 = flux_ps  - flux_qn
        dS2 = flux_pr  + flux_qn  - flux_et1 - flux_i - flux_q1f - flux_qw
        dS3 = flux_qw  - flux_et2 - flux_q2f - flux_q2u
        dS4 = flux_q1f + flux_q2f - flux_qf
        dS5 = flux_q2u - flux_qs
        dS = np.array([dS1, dS2, dS3, dS4, dS5], dtype=float)
        fluxes = np.array([flux_ps, flux_pr, flux_qn, flux_et1, flux_i, flux_q1f, flux_qw, flux_et2, flux_q2f, flux_q2u, flux_qf, flux_qs], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_33_sacramento_11p_5s(MARRMoTModel):
    numStores = 5
    numFluxes = 20
    numParams = 11
    parRanges = np.array([[0, 1], [1, 2000], [0.005, 0.995], [0.005, 0.995], [0, 1], [0, 7], [0.005, 0.995], [0.005, 0.995], [0, 1], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5']
    FluxNames = ['qdir', 'peff', 'ru', 'euztw', 'twexu', 'qsur', 'qint', 'euzfw', 'pc', 'pctw', 'elztw', 'twexl', 'twexlp', 'twexls', 'pcfwp', 'pcfws', 'rlp', 'rls', 'qbfp', 'qbfs']
    FluxGroups = {'Ea': [4, 8, 11], 'Q': [1, 6, 7, 19, 20]}

    def init(self) -> None:
        theta = self.theta
        smax = theta[1]
        f1 = theta[2]
        f2 = theta[3]
        f3 = theta[6]
        f4 = theta[7]
        klzp = theta[9]
        klzs = theta[10]
        uztwm = f1*smax
        uzfwm = max(0.005/4,f2*(smax-uztwm))
        lztwm = max(0.005/4,f3*(smax-uztwm-uzfwm))
        lzfwpm = max(0.005/4,f4*(smax-uztwm-uzfwm-lztwm))
        lzfwsm = max(0.005/4,(1-f4)*(smax-uztwm-uzfwm-lztwm))
        pbase = lzfwpm*klzp + lzfwsm*klzs
        zperc = min(100000, (lztwm+lzfwsm*(1-klzs))/(lzfwsm*klzs+lzfwpm*klzp) +  (lzfwpm*(1-klzp))/(lzfwsm*klzs+lzfwpm*klzp))
        self.theta_derived = np.array([uztwm, uzfwm, lztwm, lzfwpm, lzfwsm, pbase, zperc], dtype=float)
        self.store_max = [uztwm,uzfwm,lztwm,lzfwpm,lzfwsm]

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        pctim = theta[0]
        kuz = theta[4]
        rexp = theta[5]
        pfree = theta[8]
        klzp = theta[9]
        klzs = theta[10]
        theta_d = self.theta_derived
        uztwm = theta_d[0]
        uzfwm = theta_d[1]
        lztwm = theta_d[2]
        lzfwpm = theta_d[3]
        lzfwsm = theta_d[4]
        pbase = theta_d[5]
        zperc = theta_d[6]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        flux_qdir = split_1(pctim,P)
        flux_peff = split_1(1-pctim,P)
        flux_ru = soilmoisture_1(S1,uztwm,S2,uzfwm)
        flux_euztw = evap_7(S1,uztwm,Ep,delta_t)
        flux_twexu = saturation_1(flux_peff,S1,uztwm)
        flux_qsur = saturation_1(flux_twexu,S2,uzfwm)
        flux_qint = interflow_5(kuz,S2)
        flux_euzfw = evap_1(S2,max(0,Ep-flux_euztw),delta_t)
        flux_pc = percolation_4(pbase,zperc,rexp,max(0,lztwm-S3)+max(0,lzfwpm-S4)+max(0,lzfwsm-S5),lztwm+lzfwpm+lzfwsm,S2,uzfwm,delta_t)
        flux_pctw = split_1(1-pfree,flux_pc)
        flux_elztw = evap_7(S3,lztwm,max(0,Ep-flux_euztw-flux_euzfw),delta_t)
        flux_twexl = saturation_1(flux_pctw,S3,lztwm)
        flux_twexlp = split_1(deficitBasedDistribution(S4,lzfwpm,S5,lzfwsm),flux_twexl)
        flux_twexls = split_1(deficitBasedDistribution(S5,lzfwsm,S4,lzfwpm),flux_twexl)
        flux_pcfwp = split_1(pfree*deficitBasedDistribution(S4,lzfwpm,S5,lzfwsm),flux_pc)
        flux_pcfws = split_1(pfree*deficitBasedDistribution(S5,lzfwsm,S4,lzfwpm),flux_pc)
        flux_rlp = soilmoisture_2(S3,lztwm,S4,lzfwpm,S5,lzfwsm)
        flux_rls = soilmoisture_2(S3,lztwm,S5,lzfwsm,S4,lzfwpm)
        flux_qbfp = baseflow_1(klzp,S4)
        flux_qbfs = baseflow_1(klzs,S5)
        dS1 = flux_peff   + flux_ru    - flux_euztw - flux_twexu
        dS2 = flux_twexu  - flux_euzfw - flux_qsur  - flux_qint  - flux_ru - flux_pc
        dS3 = flux_pctw   + flux_rlp   + flux_rls   - flux_elztw - flux_twexl
        dS4 = flux_twexlp + flux_pcfwp - flux_rlp   - flux_qbfp
        dS5 = flux_twexls + flux_pcfws - flux_rls   - flux_qbfs
        dS = np.array([dS1, dS2, dS3, dS4, dS5], dtype=float)
        fluxes = np.array([flux_qdir, flux_peff, flux_ru, flux_euztw, flux_twexu, flux_qsur, flux_qint, flux_euzfw, flux_pc, flux_pctw, flux_elztw, flux_twexl, flux_twexlp, flux_twexls, flux_pcfwp, flux_pcfws, flux_rlp, flux_rls, flux_qbfp, flux_qbfs], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_34_flexis_12p_5s(MARRMoTModel):
    numStores = 5
    numFluxes = 14
    numParams = 12
    parRanges = np.array([[1, 2000], [0, 10], [0, 1], [0, 20], [0.05, 0.95], [1, 5], [1, 15], [0, 1], [0, 1], [0, 5], [-3, 5], [0, 20]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5']
    FluxNames = ['ps', 'pi', 'm', 'peff', 'ei', 'ru', 'eur', 'rp', 'rf', 'rs', 'rf1', 'rs1', 'qf', 'qs']
    FluxGroups = {'Ea': [5, 7], 'Q': [13, 14]}

    def init(self) -> None:
        theta = self.theta
        delta_t = self.delta_t
        nlagf = theta[5]
        nlags = theta[6]
        uh_f = uh_3_half(nlagf,delta_t)
        uh_s = uh_3_half(nlags,delta_t)
        self.uhs = [uh_f, uh_s]

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        smax = theta[0]
        beta = theta[1]
        d = theta[2]
        percmax = theta[3]
        lp = theta[4]
        nlagf = theta[5]
        nlags = theta[6]
        kf = theta[7]
        ks = theta[8]
        imax = theta[9]
        tt = theta[10]
        ddf = theta[11]
        delta_t = self.delta_t
        uhs = self.uhs
        uh_f = uhs[0]
        uh_s = uhs[1]
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ps = snowfall_1(P,T,tt)
        flux_pi = rainfall_1(P,T,tt)
        flux_m = melt_1(ddf,tt,T,S1,delta_t)
        flux_peff = interception_1( flux_m+flux_pi ,S2,imax)
        flux_ei = evap_1(S2,Ep,delta_t)
        flux_ru = saturation_3(S3,smax,beta,flux_peff)
        flux_eur = evap_3(lp,S3,smax,Ep,delta_t)
        flux_rp = percolation_2(percmax,S3,smax,delta_t)
        flux_rf = split_1(1-d,flux_peff-flux_ru)
        flux_rs = split_1(d,flux_peff-flux_ru)
        flux_rfl = route(flux_rf, uh_f)
        flux_rsl = route(flux_rs + flux_rp, uh_s)
        flux_qf = baseflow_1(kf,S4)
        flux_qs = baseflow_1(ks,S5)
        dS1 = flux_ps  - flux_m
        dS2 = flux_m   + flux_pi  - flux_peff - flux_ei
        dS3 = flux_ru  - flux_eur - flux_rp
        dS4 = flux_rfl - flux_qf
        dS5 = flux_rsl - flux_qs
        dS = np.array([dS1, dS2, dS3, dS4, dS5], dtype=float)
        fluxes = np.array([flux_ps, flux_pi, flux_m, flux_peff, flux_ei, flux_ru, flux_eur, flux_rp, flux_rf, flux_rs, flux_rfl, flux_rsl, flux_qf, flux_qs], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        uhs = self.uhs
        uh_f = uhs[0]
        uh_s = uhs[1]
        fluxes = self.fluxes[self.t]
        flux_rp = fluxes[7]
        flux_rf = fluxes[8]
        flux_rs = fluxes[9]
        uh_f = update_uh(uh_f, flux_rf)
        uh_s = update_uh(uh_s, flux_rs + flux_rp)
        self.uhs = [uh_f, uh_s]


class m_35_mopex5_12p_5s(MARRMoTModel):
    numStores = 5
    numFluxes = 13
    numParams = 12
    parRanges = np.array([[-3, 3], [0, 20], [1, 2000], [0, 1], [0, 1], [1, 365], [-10, 0], [1, 20], [0, 1], [0.05, 0.95], [1, 2000], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5']
    FluxNames = ['epc', 'ps', 'pr', 'qn', 'et1', 'i', 'q1f', 'qw', 'et2', 'q2f', 'q2u', 'qf', 'qs']
    FluxGroups = {'Ea': [5, 6, 9], 'Q': [12, 13]}

    def init(self) -> None:
        self.store_min = np.zeros(self.numStores, dtype=float)
        self.store_max = np.full(self.numStores, np.inf, dtype=float)

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        tcrit = theta[0]
        ddf = theta[1]
        s2max = theta[2]
        tw = theta[3]
        i_alpha = theta[4]
        i_s = theta[5]
        tmin = theta[6]
        trange = theta[7]
        tu = theta[8]
        se = theta[9]
        s3max = theta[10]
        tc = theta[11]
        tmax = 365.25
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_epc = phenology_1(T,tmin,tmin+trange,Ep)
        flux_ps = snowfall_1(P,T,tcrit)
        flux_pr = rainfall_1(P,T,tcrit)
        flux_qn = melt_1(ddf,tcrit,T,S1,delta_t)
        flux_et1 = evap_7(S2,s2max,flux_epc,delta_t)
        flux_i = interception_4(i_alpha,i_s,self.t + 1,tmax,flux_pr,delta_t)
        flux_q1f = saturation_1(flux_pr+flux_qn,S2,s2max)
        flux_qw = recharge_3(tw,S2)
        flux_et2 = evap_7(S3,se*s3max,flux_epc,delta_t)
        flux_q2f = saturation_1(flux_qw,S3,s3max)
        flux_q2u = baseflow_1(tu,S3)
        flux_qf = baseflow_1(tc,S4)
        flux_qs = baseflow_1(tc,S5)
        dS1 = flux_ps - flux_qn
        dS2 = flux_pr + flux_qn - flux_et1 - flux_i - flux_q1f - flux_qw
        dS3 = flux_qw - flux_et2 - flux_q2f - flux_q2u
        dS4 = flux_q1f + flux_q2f - flux_qf
        dS5 = flux_q2u - flux_qs
        dS = np.array([dS1, dS2, dS3, dS4, dS5], dtype=float)
        fluxes = np.array([flux_epc, flux_ps, flux_pr, flux_qn, flux_et1, flux_i, flux_q1f, flux_qw, flux_et2, flux_q2f, flux_q2u, flux_qf, flux_qs], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_36_modhydrolog_15p_5s(MARRMoTModel):
    numStores = 5
    numFluxes = 16
    numParams = 15
    parRanges = np.array([[0, 5], [0, 600], [0, 15], [1, 2000], [0, 1], [0, 1], [0, 20], [0, 50], [0, 1], [0.99, 1], [0, 0.5], [-10, 10], [0, 1], [0, 1], [0, 100]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5']
    FluxNames = ['Ei', 'EXC', 'INF', 'INT', 'REC', 'SMF', 'Et', 'GWF', 'TRAP', 'Ed', 'DINF', 'SEEP', 'FLOW', 'Q', 'RUN', 'SRUN']
    FluxGroups = {'Ea': [1, 7, 10], 'Q': [14], 'GWseepage': [12]}

    def init(self) -> None:
        self.store_min[3] = -math.inf

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        insc = theta[0]
        coeff = theta[1]
        sq = theta[2]
        smsc = theta[3]
        sub = theta[4]
        crak = theta[5]
        em = theta[6]
        dsc = theta[7]
        ads = theta[8]
        md = theta[9]
        vcond = theta[10]
        dlev = theta[11]
        k1 = theta[12]
        k2 = theta[13]
        k3 = theta[14]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_Ei = evap_1(S1,Ep,delta_t)
        flux_EXC = interception_1(P,S1,insc)
        flux_INF = infiltration_1(coeff,sq,S2,smsc,flux_EXC)
        flux_INT = interflow_1(sub,S2,smsc,flux_INF)
        flux_REC = recharge_1(crak,S2,smsc,flux_INF-flux_INT)
        flux_SMF = flux_INF - flux_INT - flux_REC
        flux_Et = evap_2(em,S2,smsc,Ep,delta_t)
        flux_GWF = saturation_1(flux_SMF,S2,smsc)
        flux_RUN = flux_EXC - flux_INF
        flux_TRAP = depression_1(ads,md,S3,dsc,flux_RUN,delta_t)
        flux_Ed = evap_1(S3,ads*Ep,delta_t)
        flux_DINF = ads * infiltration_2(coeff,sq,S2,smsc,flux_SMF,S3,delta_t)
        flux_SEEP = exchange_3(vcond,S4,dlev)
        flux_SRUN = flux_RUN - flux_TRAP
        flux_FLOW = exchange_1(k1,k2,k3,S4,flux_SRUN,delta_t)
        flux_Q = baseflow_1(1,S5)
        dS1 = P          - flux_Ei    - flux_EXC
        dS2 = flux_SMF   + flux_DINF  - flux_Et    - flux_GWF
        dS3 = flux_TRAP  - flux_Ed    - flux_DINF
        dS4 = flux_REC   + flux_GWF   - flux_SEEP  - flux_FLOW
        dS5 = flux_SRUN  + flux_INT   + flux_FLOW  - flux_Q
        dS = np.array([dS1, dS2, dS3, dS4, dS5], dtype=float)
        fluxes = np.array([flux_Ei, flux_EXC, flux_INF, flux_INT, flux_REC, flux_SMF, flux_Et, flux_GWF, flux_TRAP, flux_Ed, flux_DINF, flux_SEEP, flux_FLOW, flux_Q, flux_RUN, flux_SRUN], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_37_hbv_15p_5s(MARRMoTModel):
    numStores = 5
    numFluxes = 13
    numParams = 15
    parRanges = np.array([[-3, 5], [0, 17], [-3, 3], [0, 1], [0, 20], [0, 1], [0, 4], [1, 2000], [0.05, 0.95], [0, 10], [0, 1], [0, 4], [0, 20], [0, 1], [1, 120]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5']
    FluxNames = ['sf', 'refr', 'melt', 'rf', 'in', 'se', 'cf', 'ea', 'r', 'q0', 'perc', 'q1', 'qt']
    FluxGroups = {'Ea': [8], 'Q': [13]}

    def init(self) -> None:
        theta = self.theta
        delta_t = self.delta_t
        maxbas = theta[14]
        uh = uh_4_full(maxbas,delta_t)
        self.uhs = [uh]

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        tt = theta[0]
        tti = theta[1]
        ttm = theta[2]
        cfr = theta[3]
        cfmax = theta[4]
        whc = theta[5]
        cflux = theta[6]
        fc = theta[7]
        lp = theta[8]
        beta = theta[9]
        k0 = theta[10]
        alpha = theta[11]
        perc = theta[12]
        k1 = theta[13]
        maxbas = theta[14]
        delta_t = self.delta_t
        uhs = self.uhs
        uh = uhs[0]
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        t = self.t
        if t == 0:
            S2old = self.S0[1]
        else:
            S2old = self.stores[t - 1, 1]
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_sf = snowfall_2(P,T,tt,tti)
        flux_refr = refreeze_1(cfr,cfmax,ttm,T,S2,delta_t)
        flux_melt = melt_1(cfmax,ttm,T,S1,delta_t)
        flux_rf = rainfall_2(P,T,tt,tti)
        flux_in = infiltration_3(flux_rf+flux_melt,S2,whc*S1)
        flux_se = excess_1(S2old,whc*S1,delta_t)
        flux_cf = capillary_1(cflux,S3,fc,S4,delta_t)
        flux_ea = evap_3(lp,S3,fc,Ep,delta_t)
        flux_r = recharge_2(beta,S3,fc,flux_in+flux_se)
        flux_q0 = interflow_2(k0,S4,alpha,delta_t)
        flux_perc = percolation_1(perc,S4,delta_t)
        flux_q1 = baseflow_1(k1,S5)
        flux_qt = route(flux_q0 + flux_q1, uh)
        dS1 = flux_sf   + flux_refr - flux_melt
        dS2 = flux_rf   + flux_melt - flux_refr - flux_in - flux_se
        dS3 = flux_in   + flux_se   + flux_cf   - flux_ea - flux_r
        dS4 = flux_r    - flux_cf   - flux_q0   - flux_perc
        dS5 = flux_perc - flux_q1
        dS = np.array([dS1, dS2, dS3, dS4, dS5], dtype=float)
        fluxes = np.array([flux_sf, flux_refr, flux_melt, flux_rf, flux_in, flux_se, flux_cf, flux_ea, flux_r, flux_q0, flux_perc, flux_q1, flux_qt], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        uhs = self.uhs
        uh = uhs[0]
        fluxes = self.fluxes[self.t]
        flux_q0 = fluxes[9]
        flux_q1 = fluxes[11]
        uh = update_uh(uh, flux_q0 + flux_q1)
        self.uhs = [uh]


class m_38_tank2_16p_5s(MARRMoTModel):
    numStores = 5
    numFluxes = 14
    numParams = 16
    parRanges = np.array([[0, 1], [0, 1], [0, 1], [0, 1], [0, 1], [0, 1], [0, 1], [0, 1], [1, 2000], [0.01, 0.99], [0.01, 0.99], [0.01, 0.99], [0, 4], [0, 4], [0.01, 0.99], [0.01, 0.99]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5']
    FluxNames = ['t1', 't2', 'y1', 'y2', 'y3', 'y4', 'y5', 'e1', 'e2', 'e3', 'e4', 'f12', 'f23', 'f34']
    FluxGroups = {'Ea': [8, 9, 10, 11], 'Q': [3, 4, 5, 6, 7]}

    def init(self) -> None:
        theta = self.theta
        a1 = theta[3]
        fa = theta[4]
        fb = theta[5]
        fc = theta[6]
        fd = theta[7]
        st = theta[8]
        f2 = theta[9]
        f1 = theta[10]
        f3 = theta[11]
        z1 = theta[14]
        z2 = theta[15]
        sm1 = z1*st
        t2 = sm1+f2*(st-sm1)
        t1 = t2+f1*(st-t2)
        sm2 = z2*(st-t1)
        t3 = f3*(st-t1-sm2)
        t4 = st-t1-sm2-t3
        a2 = fa*a1
        b1 = fb*a2
        c1 = fc*b1
        d1 = fd*c1
        self.aux_theta = np.array([sm1, t2, t1, sm2, t3, t4, a2, b1, c1, d1], dtype=float)

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        a0 = theta[0]
        b0 = theta[1]
        c0 = theta[2]
        a1 = theta[3]
        k1 = theta[12]
        k2 = theta[13]
        aux_theta = self.aux_theta
        sm1 = aux_theta[0]
        t2 = aux_theta[1]
        t1 = aux_theta[2]
        sm2 = aux_theta[3]
        t3 = aux_theta[4]
        t4 = aux_theta[5]
        a2 = aux_theta[6]
        b1 = aux_theta[7]
        c1 = aux_theta[8]
        d1 = aux_theta[9]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_t1 = capillary_3(k1,sm1,S1,S2,delta_t)
        flux_t2 = exchange_2(k2,S1,sm1,S5,sm2)
        flux_y1 = interflow_8(S1,a1,t1)
        flux_y2 = interflow_8(S1,a2,t2)
        flux_y3 = interflow_8(S2,b1,t3)
        flux_y4 = interflow_8(S3,c1,t4)
        flux_y5 = baseflow_1(d1,S4)
        flux_e1 = evap_1(S1,Ep,delta_t)
        flux_e2 = evap_1(S2,max(0,Ep-flux_e1),delta_t)
        flux_e3 = evap_1(S3,max(0,Ep-flux_e1-flux_e2),delta_t)
        flux_e4 = evap_1(S4,max(0,Ep-flux_e1-flux_e2-flux_e3),delta_t)
        flux_f12 = interflow_8(S1,a0,sm1)
        flux_f23 = recharge_3(b0,S2)
        flux_f34 = recharge_3(c0,S3)
        dS1 = P + flux_t1 - flux_t2 - flux_e1 - flux_f12 - flux_y1 - flux_y2
        dS2 = flux_f12 - flux_t1 - flux_e2 - flux_f23 - flux_y3
        dS3 = flux_f23 - flux_e3 - flux_f34 - flux_y4
        dS4 = flux_f34 - flux_e4 - flux_y5
        dS5 = flux_t2
        dS = np.array([dS1, dS2, dS3, dS4, dS5], dtype=float)
        fluxes = np.array([flux_t1, flux_t2, flux_y1, flux_y2, flux_y3, flux_y4, flux_y5, flux_e1, flux_e2, flux_e3, flux_e4, flux_f12, flux_f23, flux_f34], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_39_mcrm_16p_5s(MARRMoTModel):
    numStores = 5
    numFluxes = 12
    numParams = 16
    parRanges = np.array([[0, 5], [0.01, 0.99], [0.01, 0.99], [0, 2], [0, 1], [1, 2000], [0, 1], [1, 5], [0, 20], [0, 1], [1, 120], [1, 300], [0, 1], [1, 5], [0, 1], [1, 5]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5']
    FluxNames = ['ec', 'qt', 'qr', 'er', 'qn', 'qd', 'qp', 'qb', 'uib', 'uob', 'qic', 'qoc']
    FluxGroups = {'Ea': [1, 4], 'Q': [11, 12]}

    def init(self) -> None:
        theta = self.theta
        delta_t = self.delta_t
        cmax = theta[1]
        ct = theta[2]
        tau = theta[10]
        c0 = ct*cmax
        self.aux_theta = np.array([c0], dtype=float)
        self.store_min = np.array([0.0, -1e6, 0.0, 0.0, 0.0], dtype=float)
        self.store_max = np.full(self.numStores, np.inf, dtype=float)
        uh = uh_7_uniform(tau,delta_t)
        self.uhs = [uh]

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        smax = theta[0]
        cmax = theta[1]
        c1 = theta[3]
        ce = theta[4]
        dsurp = theta[5]
        kd = theta[6]
        gamd = theta[7]
        qpmax = theta[8]
        kg = theta[9]
        sbf = theta[11]
        kcr = theta[12]
        gamcr = theta[13]
        kor = theta[14]
        gamor = theta[15]
        c0 = self.aux_theta[0]
        delta_t = self.delta_t
        uhs = self.uhs
        uh = uhs[0]
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ec = evap_1(S1,Ep,delta_t)
        flux_qt = interception_1(P,S1,smax)
        flux_qr = saturation_10(cmax,c0,c1,S2,flux_qt)
        flux_er = evap_17(ce,S2,Ep-flux_ec)
        flux_qn = effective_1(flux_qt,flux_qr)
        flux_qd = interflow_9(S2,kd,dsurp,gamd,delta_t)
        flux_qp = percolation_6(qpmax,dsurp,S2,delta_t)
        flux_qb = baseflow_7(kg,1.5,S3,delta_t)
        flux_uib = route(flux_qr + flux_qd + flux_qb, uh)
        flux_uob = saturation_1(flux_uib,S4,sbf)
        flux_qic = routing_1(kcr,gamcr,3/4,S4,delta_t)
        flux_qoc = routing_1(kor,gamor,3/4,S5,delta_t)
        dS1 = P - flux_ec - flux_qt
        dS2 = flux_qn - flux_er - flux_qd - flux_qp
        dS3 = flux_qp - flux_qb
        dS4 = flux_uib - flux_uob - flux_qic
        dS5 = flux_uob - flux_qoc
        dS = np.array([dS1, dS2, dS3, dS4, dS5], dtype=float)
        fluxes = np.array([flux_ec, flux_qt, flux_qr, flux_er, flux_qn, flux_qd, flux_qp, flux_qb, flux_uib, flux_uob, flux_qic, flux_qoc], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        uhs = self.uhs
        uh = uhs[0]
        fluxes = self.fluxes[self.t]
        flux_qr = fluxes[2]
        flux_qd = fluxes[5]
        flux_qb = fluxes[7]
        uh = update_uh(uh, flux_qr + flux_qd + flux_qb)
        self.uhs = [uh]


class m_40_smar_8p_6s(MARRMoTModel):
    numStores = 6
    numFluxes = 20
    numParams = 8
    parRanges = np.array([[0, 1], [0, 200], [1, 2000], [0, 1], [0, 1], [0, 1], [1, 10], [1, 120]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5', 'S6']
    FluxNames = ['pstar', 'estar', 'evap', 'r1', 'i', 'r2', 'e1', 'e2', 'e3', 'e4', 'e5', 'q1', 'q2', 'q3', 'q4', 'r3', 'rg', 'r3star', 'qr', 'qg']
    FluxGroups = {'Ea': [3, 7, 8, 9, 10, 11], 'Q': [19, 20]}

    def init(self) -> None:
        theta = self.theta
        delta_t = self.delta_t
        n = theta[6]
        nk = theta[7]
        k = nk/n
        uh = uh_6_gamma(n,k,delta_t)
        self.uhs = [uh]

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        h = theta[0]
        y = theta[1]
        smax = theta[2]
        c = theta[3]
        g = theta[4]
        kg = theta[5]
        delta_t = self.delta_t
        uhs = self.uhs
        uh = uhs[0]
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        S6 = S[5]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_pstar = effective_1(P,Ep)
        flux_estar = effective_1(Ep,P)
        flux_evap = min(Ep,P)
        flux_r1 = saturation_6(h,(S1+S2+S3+S4+S5),smax,flux_pstar)
        flux_i = infiltration_4(flux_pstar-flux_r1,y)
        flux_r2 = effective_1(flux_pstar-flux_r1,flux_i)
        flux_e1 = evap_13(c,0,flux_estar,S1,delta_t)
        flux_e2 = evap_14(c,1,flux_estar,S2,S1,0.1,delta_t)
        flux_e3 = evap_14(c,2,flux_estar,S3,S2,0.1,delta_t)
        flux_e4 = evap_14(c,3,flux_estar,S4,S3,0.1,delta_t)
        flux_e5 = evap_14(c,4,flux_estar,S5,S4,0.1,delta_t)
        flux_q1 = saturation_1(flux_i, S1,smax/5)
        flux_q2 = saturation_1(flux_q1,S2,smax/5)
        flux_q3 = saturation_1(flux_q2,S3,smax/5)
        flux_q4 = saturation_1(flux_q3,S4,smax/5)
        flux_r3 = saturation_1(flux_q4,S5,smax/5)
        flux_rg = split_1(g,flux_r3)
        flux_r3star = split_1(1-g,flux_r3)
        flux_qr = route(flux_r1+flux_r2+flux_r3star, uh)
        flux_qg = baseflow_1(kg,S6)
        dS1 = flux_i  - flux_e1 - flux_q1
        dS2 = flux_q1 - flux_e2 - flux_q2
        dS3 = flux_q2 - flux_e3 - flux_q3
        dS4 = flux_q3 - flux_e4 - flux_q4
        dS5 = flux_q4 - flux_e5 - flux_r3
        dS6 = flux_rg - flux_qg
        dS = np.array([dS1, dS2, dS3, dS4, dS5, dS6], dtype=float)
        fluxes = np.array([flux_pstar, flux_estar, flux_evap, flux_r1, flux_i, flux_r2, flux_e1, flux_e2, flux_e3, flux_e4, flux_e5, flux_q1, flux_q2, flux_q3, flux_q4, flux_r3, flux_rg, flux_r3star, flux_qr, flux_qg], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        uhs = self.uhs
        uh = uhs[0]
        fluxes = self.fluxes[self.t]
        flux_r1 = fluxes[3]
        flux_r2 = fluxes[5]
        flux_r3star = fluxes[17]
        uh = update_uh(uh, flux_r1+flux_r2+flux_r3star)
        self.uhs = [uh]


class m_41_nam_10p_6s(MARRMoTModel):
    numStores = 6
    numFluxes = 14
    numParams = 10
    parRanges = np.array([[0, 20], [0, 1], [1, 2000], [0, 0.99], [0.01, 0.99], [0, 1], [0, 0.99], [0, 1], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5', 'S6']
    FluxNames = ['ps', 'pr', 'm', 'eu', 'pn', 'of', 'inf', 'if', 'dl', 'gw', 'el', 'qo', 'qi', 'qb']
    FluxGroups = {'Ea': [4, 11], 'Q': [12, 13, 14]}

    def init(self) -> None:
        theta = self.theta
        stot = theta[2]
        fl = theta[4]
        lstar = fl*stot
        ustar = (1-fl)*stot
        self.aux_theta = np.array([lstar, ustar], dtype=float)

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        cs = theta[0]
        cif = theta[1]
        cl1 = theta[3]
        cof = theta[5]
        cl2 = theta[6]
        k0 = theta[7]
        k1 = theta[8]
        kb = theta[9]
        aux_theta = self.aux_theta
        lstar = aux_theta[0]
        ustar = aux_theta[1]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        S6 = S[5]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ps = snowfall_1(P,T,0)
        flux_pr = rainfall_1(P,T,0)
        flux_m = melt_1(cs,0,T,S1,delta_t)
        flux_eu = evap_1(S2,Ep,delta_t)
        flux_pn = saturation_1(flux_pr+flux_m,S2,ustar)
        flux_of = interflow_6(cof,cl2,flux_pn,S3,lstar)
        flux_inf = flux_pn-flux_of
        flux_if = interflow_6(cif,cl1,S2,S3,lstar)
        flux_dl = split_1(1-S3/lstar,flux_inf)
        flux_gw = split_1(S3/lstar,flux_inf)
        flux_el = evap_15(Ep,S3,lstar,S2,0.01,delta_t)
        flux_qo = interflow_5(k0,S4)
        flux_qi = interflow_5(k1,S5)
        flux_qb = baseflow_1(kb,S6)
        dS1 = flux_ps - flux_m
        dS2 = flux_pr + flux_m - flux_eu - flux_if - flux_pn
        dS3 = flux_dl - flux_el
        dS4 = flux_of - flux_qo
        dS5 = flux_if - flux_qi
        dS6 = flux_gw - flux_qb
        dS = np.array([dS1, dS2, dS3, dS4, dS5, dS6], dtype=float)
        fluxes = np.array([flux_ps, flux_pr, flux_m, flux_eu, flux_pn, flux_of, flux_inf, flux_if, flux_dl, flux_gw, flux_el, flux_qo, flux_qi, flux_qb], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_42_hycymodel_12p_6s(MARRMoTModel):
    numStores = 6
    numFluxes = 18
    numParams = 12
    parRanges = np.array([[0, 1], [0, 5], [0, 1], [0.01, 0.99], [0, 1], [1, 2000], [0.01, 0.99], [1, 2000], [0, 1], [1, 5], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5', 'S6']
    FluxNames = ['rc', 'rg', 'eic', 'qie', 'qis', 'rt', 'eis', 'rs', 'rn', 'esu', 're', 'qin', 'esb', 'qb', 'qh', 'qc', 'ec', 'qt']
    FluxGroups = {'Ea': [3, 7, 10, 13, 17], 'Q': [18]}

    def init(self) -> None:
        theta = self.theta
        imax = theta[1]
        fi2 = theta[3]
        d50 = theta[5]
        fd16 = theta[6]
        i1max = (1-fi2)*imax
        i2max = fi2*imax
        d16 = fd16*d50
        self.aux_theta = np.array([i1max, i2max, d16], dtype=float)

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        c = theta[0]
        imax = theta[1]
        a = theta[2]
        fi2 = theta[3]
        kin = theta[4]
        d50 = theta[5]
        fd16 = theta[6]
        sbc = theta[7]
        kb = theta[8]
        pb = theta[9]
        kh = theta[10]
        kc = theta[11]
        aux_theta = self.aux_theta
        i1max = aux_theta[0]
        i2max = aux_theta[1]
        d16 = aux_theta[2]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        S6 = S[5]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_rc = split_1(c,P)
        flux_rg = split_1(1-c,P)
        flux_eic = evap_1(S1,(1-c)*Ep,delta_t)
        flux_qie = interception_1(flux_rg,S1,i1max)
        flux_qis = split_1(a,flux_qie)
        flux_rt = split_1(1-a,flux_qie)
        flux_eis = evap_1(S2,(1-c)*Ep,delta_t)
        flux_rs = interception_1(flux_qis,S2,i2max)
        flux_rn = flux_rt + flux_rs
        flux_esu = evap_1(S3,(1-c)*Ep,delta_t)
        flux_re = saturation_13(d50,d16,S3,flux_rn)
        flux_qin = recharge_3(kin,S3)
        flux_esb = evap_3(1,S4,sbc,max(0,(1-c)*Ep-flux_esu),delta_t)
        flux_qb = baseflow_7(kb,pb,S4,delta_t)
        flux_qh = interflow_3(kh,5/3,S5,delta_t)
        flux_qc = interflow_3(kc,5/3,S6,delta_t)
        flux_qt = effective_1(flux_qb+flux_qh+flux_qc,c*Ep)
        flux_ec = (flux_qb+flux_qh+flux_qc) - flux_qt
        dS1 = flux_rg  - flux_eic - flux_qie
        dS2 = flux_qis - flux_eis - flux_rs
        dS3 = flux_rn  - flux_re  - flux_esu - flux_qin
        dS4 = flux_qin - flux_esb - flux_qb
        dS5 = flux_re  - flux_qh
        dS6 = flux_rc  - flux_qc
        dS = np.array([dS1, dS2, dS3, dS4, dS5, dS6], dtype=float)
        fluxes = np.array([flux_rc, flux_rg, flux_eic, flux_qie, flux_qis, flux_rt, flux_eis, flux_rs, flux_rn, flux_esu, flux_re, flux_qin, flux_esb, flux_qb, flux_qh, flux_qc, flux_ec, flux_qt], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_43_gsmsocont_12p_6s(MARRMoTModel):
    numStores = 6
    numFluxes = 19
    numParams = 12
    parRanges = np.array([[0, 1], [-3, 5], [0, 20], [-3, 3], [0, 1], [0, 20], [0, 1], [1, 2000], [0, 10], [0, 5], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5', 'S6']
    FluxNames = ['pice', 'pices', 'picer', 'mis', 'pirs', 'piri', 'mii', 'qis', 'qii', 'pni', 'pnis', 'pnir', 'mnis', 'peq', 'peff', 'pinf', 'et', 'qsl', 'qqu']
    FluxGroups = {'Ea': [17], 'Q': [8, 9, 18, 19], 'GlacierMelt': [-7]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        fice = theta[0]
        t0 = theta[1]
        asnow = theta[2]
        tm = theta[3]
        ks = theta[4]
        aice = theta[5]
        ki = theta[6]
        a = theta[7]
        x = theta[8]
        y = theta[9]
        ksl = theta[10]
        beta = theta[11]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        S6 = S[5]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_pice = split_1(fice,P)
        flux_pices = snowfall_1(flux_pice,T,t0)
        flux_picer = rainfall_1(flux_pice,T,t0)
        flux_mis = melt_1(asnow,tm,T,S1,delta_t)
        flux_pirs = saturation_9(flux_picer,S1,0.01)
        flux_piri = effective_1(flux_picer,flux_pirs)
        flux_mii = melt_3(aice,tm,T,math.inf,S1,0.01,delta_t)
        flux_qis = baseflow_1(ks,S2)
        flux_qii = baseflow_1(ki,S3)
        flux_pni = split_1(1-fice,P)
        flux_pnis = snowfall_1(flux_pni,T,t0)
        flux_pnir = rainfall_1(flux_pni,T,t0)
        flux_mnis = melt_1(asnow,tm,T,S4,delta_t)
        flux_peq = flux_pnir + flux_mnis
        flux_peff = infiltration_6(1,y,S5,a,flux_peq)
        flux_pinf = effective_1(flux_peq,flux_peff)
        flux_et = evap_19(1,x,S5,a,Ep,delta_t)
        flux_qsl = baseflow_1(ksl,S5)
        flux_qqu = interflow_3(beta,5/3,S6,delta_t)
        dS1 = flux_pices - flux_mis
        dS2 = flux_pirs  + flux_mis - flux_qis
        dS3 = flux_piri  + flux_mii - flux_qii
        dS4 = flux_pnis  - flux_mnis
        dS5 = flux_pinf  - flux_et - flux_qsl
        dS6 = flux_peff  - flux_qqu
        dS = np.array([dS1, dS2, dS3, dS4, dS5, dS6], dtype=float)
        fluxes = np.array([flux_pice, flux_pices, flux_picer, flux_mis, flux_pirs, flux_piri, flux_mii, flux_qis, flux_qii, flux_pni, flux_pnis, flux_pnir, flux_mnis, flux_peq, flux_peff, flux_pinf, flux_et, flux_qsl, flux_qqu], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_44_echo_16p_6s(MARRMoTModel):
    numStores = 6
    numFluxes = 20
    numParams = 16
    parRanges = np.array([[0, 5], [-3, 5], [-3, 3], [0, 20], [0, 1], [0, 2], [0, 1], [0, 200], [1, 2000], [0.05, 0.95], [0.05, 0.95], [0, 1], [0, 5], [0, 20], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5', 'S6']
    FluxNames = ['ei', 'pn', 'ps', 'pr', 'ms', 'fs', 'gs', 'mw', 'ew', 'eq', 'rh', 'eps', 'et', 'fi', 'rd', 'l', 'lf', 'ls', 'rf', 'rs']
    FluxGroups = {'Ea': [1, 13], 'Q': [11, 15, 19, 20]}

    def init(self) -> None:
        theta = self.theta
        smax = theta[8]
        fsm = theta[9]
        fsw = theta[10]
        sm = fsm*smax
        sw = fsw*sm
        self.aux_theta = np.array([sm, sw], dtype=float)

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        rho = theta[0]
        ts = theta[1]
        tm = theta[2]
        as_ = theta[3]
        af = theta[4]
        gmax = theta[5]
        the = theta[6]
        phi = theta[7]
        smax = theta[8]
        fsm = theta[9]
        fsw = theta[10]
        ksat = theta[11]
        c = theta[12]
        lmax = theta[13]
        kf = theta[14]
        ks = theta[15]
        aux_theta = self.aux_theta
        sm = aux_theta[0]
        sw = aux_theta[1]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        S6 = S[5]
        t = self.t
        if t == 0:
            S3old = self.S0[2]
        else:
            S3old = self.stores[t - 1, 2]
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ei = evap_1(S1,Ep,delta_t)
        flux_pn = interception_1(P,S1,rho)
        flux_ps = snowfall_1(flux_pn,T,ts)
        flux_pr = rainfall_1(flux_pn,T,ts)
        flux_ms = melt_1(as_,tm,T,S2,delta_t)
        flux_fs = refreeze_1(af,as_,tm,T,S3,delta_t)
        flux_gs = melt_2(gmax,S2,delta_t)
        flux_mw = saturation_1(flux_pr+flux_ms,S3,the*S2)
        flux_ew = excess_1(S3old,the*S2,delta_t)
        flux_eq = flux_mw + flux_gs + flux_ew
        flux_fi = infiltration_4(flux_eq,phi)
        flux_rh = effective_1(flux_eq,flux_fi)
        flux_eps = effective_1(Ep,flux_ei)
        flux_et = evap_22(sw,sm,S4,flux_eps,delta_t)
        flux_rd = saturation_1(flux_fi,S4,smax)
        flux_l = recharge_6(ksat,c,S4,delta_t)
        flux_ls = recharge_7(lmax,flux_l)
        flux_lf = effective_1(flux_l,flux_ls)
        flux_rf = baseflow_1(kf,S5)
        flux_rs = baseflow_1(ks,S6)
        dS1 = P       - flux_ei - flux_pn
        dS2 = flux_ps + flux_fs - flux_ms - flux_gs
        dS3 = flux_pr + flux_ms - flux_fs - flux_mw - flux_ew
        dS4 = flux_fi - flux_et - flux_rd - flux_l
        dS5 = flux_lf - flux_rf
        dS6 = flux_ls - flux_rs
        dS = np.array([dS1, dS2, dS3, dS4, dS5, dS6], dtype=float)
        fluxes = np.array([flux_ei, flux_pn, flux_ps, flux_pr, flux_ms, flux_fs, flux_gs, flux_mw, flux_ew, flux_eq, flux_rh, flux_eps, flux_et, flux_fi, flux_rd, flux_l, flux_lf, flux_ls, flux_rf, flux_rs], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_45_prms_18p_7s(MARRMoTModel):
    numStores = 7
    numFluxes = 25
    numParams = 18
    parRanges = np.array([[-3, 5], [0, 20], [0, 1], [0, 1], [0, 5], [0, 50], [0, 1], [0, 1], [0.005, 0.995], [1, 2000], [0, 20], [1, 300], [0, 1], [1, 5], [0, 1], [0, 1], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7']
    FluxNames = ['ps', 'pr', 'pim', 'psm', 'pby', 'pin', 'ptf', 'm', 'mim', 'msm', 'sas', 'sro', 'inf', 'pc', 'excs', 'qres', 'sep', 'gad', 'ras', 'bas', 'snk', 'ein', 'eim', 'ea', 'et']
    FluxGroups = {'Ea': [22, 23, 24, 25], 'Q': [11, 12, 19, 20], 'Sink': [21]}

    def init(self) -> None:
        pass

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        tt = theta[0]
        ddf = theta[1]
        alpha = theta[2]
        beta = theta[3]
        stor = theta[4]
        retip = theta[5]
        fscn = theta[6]
        scx = theta[7]
        scn = fscn*scx
        flz = theta[8]
        stot = theta[9]
        remx = (1-flz)*stot
        smax = flz*stot
        cgw = theta[10]
        resmax = theta[11]
        k1 = theta[12]
        k2 = theta[13]
        k3 = theta[14]
        k4 = theta[15]
        k5 = theta[16]
        k6 = theta[17]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        S6 = S[5]
        S7 = S[6]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ps = snowfall_1(P,T,tt)
        flux_pr = rainfall_1(P,T,tt)
        flux_pim = split_1(1-beta,flux_pr)
        flux_psm = split_1(beta,flux_pr)
        flux_pby = split_1(1-alpha,flux_psm)
        flux_pin = split_1(alpha,flux_psm)
        flux_ptf = interception_1(flux_pin,S2,stor)
        flux_m = melt_1(ddf,tt,T,S1,delta_t)
        flux_mim = split_1(1-beta,flux_m)
        flux_msm = split_1(beta,flux_m)
        flux_sas = saturation_1(flux_pim+flux_mim,S3,retip)
        flux_sro = saturation_8(scn,scx,S4,remx,flux_msm+flux_ptf+flux_pby)
        flux_inf = effective_1(flux_msm+flux_ptf+flux_pby,flux_sro)
        flux_pc = saturation_1(flux_inf,S4,remx)
        flux_excs = saturation_1(flux_pc,S5,smax)
        flux_sep = recharge_7(cgw,flux_excs)
        flux_qres = effective_1(flux_excs,flux_sep)
        flux_gad = recharge_2(k2,S6,resmax,k1)
        flux_ras = interflow_4(k3,k4,S6)
        flux_bas = baseflow_1(k5,S7)
        flux_snk = baseflow_1(k6,S7)
        flux_ein = evap_1(S2,beta*Ep,delta_t)
        flux_eim = evap_1(S3,(1-beta)*Ep,delta_t)
        flux_ea = evap_7(S4,remx,Ep-flux_ein-flux_eim,delta_t)
        flux_et = evap_15(Ep-flux_ein-flux_eim-flux_ea,S5,smax,S4,Ep-flux_ein-flux_eim,delta_t)
        dS1 = flux_ps  - flux_m
        dS2 = flux_pin - flux_ein - flux_ptf
        dS3 = flux_pim + flux_mim - flux_eim - flux_sas
        dS4 = flux_inf - flux_ea  - flux_pc
        dS5 = flux_pc  - flux_et  - flux_excs
        dS6 = flux_qres- flux_gad - flux_ras
        dS7 = flux_sep + flux_gad - flux_bas - flux_snk
        dS = np.array([dS1, dS2, dS3, dS4, dS5, dS6, dS7], dtype=float)
        fluxes = np.array([flux_ps, flux_pr, flux_pim, flux_psm, flux_pby, flux_pin, flux_ptf, flux_m, flux_mim, flux_msm, flux_sas, flux_sro, flux_inf, flux_pc, flux_excs, flux_qres, flux_sep, flux_gad, flux_ras, flux_bas, flux_snk, flux_ein, flux_eim, flux_ea, flux_et], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_46_classic_12p_8s(MARRMoTModel):
    numStores = 8
    numFluxes = 21
    numParams = 12
    parRanges = np.array([[0, 1], [0.01, 0.99], [1, 2000], [0, 1], [0, 1], [0, 1], [0.01, 0.99], [1, 2000], [0, 1], [0, 1], [0, 1], [0, 1]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7', 'S8']
    FluxNames = ['pp', 'ps', 'pi', 'epx', 'ppx', 'epy', 'ppe', 'q', 'psd', 'psi', 'esx', 'psx', 'esy', 'pse', 'psq', 'pss', 'xq', 'xs', 'ei', 'pie', 'u']
    FluxGroups = {'Ea': [4, 6, 11, 13, 19], 'Q': [8, 17, 18, 21]}
    StoreSigns = [1, -1, 1, 1, -1, 1, 1, 1]

    def init(self) -> None:
        theta = self.theta
        fap = theta[0]
        fdp = theta[1]
        dp = theta[2]
        tf = theta[5]
        fds = theta[6]
        ds = theta[7]
        fas = (1-fap)*tf
        fai = 1-fap-fas
        pxm = fdp*dp
        pym = (1-fdp)*dp
        sxm = fds*ds
        sym = (1-fds)*ds
        self.aux_theta = np.array([fas, fai, pxm, pym, sxm, sym], dtype=float)

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        fap = theta[0]
        fdp = theta[1]
        dp = theta[2]
        cq = theta[3]
        d1 = theta[4]
        tf = theta[5]
        fds = theta[6]
        ds = theta[7]
        d2 = theta[8]
        cxq = theta[9]
        cxs = theta[10]
        cu = theta[11]
        aux_theta = self.aux_theta
        fas = aux_theta[0]
        fai = aux_theta[1]
        pxm = aux_theta[2]
        pym = aux_theta[3]
        sxm = aux_theta[4]
        sym = aux_theta[5]
        delta_t = self.delta_t
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        S5 = S[4]
        S6 = S[5]
        S7 = S[6]
        S8 = S[7]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_pp = split_1(fap,P)
        flux_ps = split_1(fas,P)
        flux_pi = split_1(fai,P)
        flux_epx = evap_1(S1,fap*Ep,delta_t)
        flux_ppx = saturation_1(flux_pp,S1,pxm)
        flux_epy = evap_18(1.9,0.6523,pxm,S2+pxm,fap*Ep-flux_epx)
        flux_ppe = saturation_9(flux_ppx,S2,0.01)
        flux_q = baseflow_1(cq,S3)
        flux_psd = split_1(1-d1,flux_ps)
        flux_psi = split_1(d1,flux_ps)
        flux_esx = evap_1(S4,fas*Ep,delta_t)
        flux_psx = saturation_1(flux_psi,S4,sxm)
        flux_esy = evap_18(1.9,0.6523,sxm,S4+sxm,fas*Ep-flux_esx)
        flux_pse = saturation_9(flux_psx,S5,0.01)
        flux_psq = split_1(d2,flux_pse+flux_psd)
        flux_pss = split_1(1-d2,flux_pse+flux_psd)
        flux_xq = baseflow_1(cxq,S6)
        flux_xs = baseflow_1(cxs,S7)
        flux_pie = effective_1(fai*flux_pi,0.5)
        flux_ei = flux_pi - flux_pie
        flux_u = baseflow_1(cu,S8)
        dS1 = flux_pp  - flux_epx - flux_ppx
        dS2 = -(flux_ppx - flux_epy - flux_ppe)
        dS3 = flux_ppe - flux_q
        dS4 = flux_psi - flux_esx - flux_psx
        dS5 = -(flux_psx - flux_esy - flux_pse)
        dS6 = flux_psq - flux_xq
        dS7 = flux_pss - flux_xs
        dS8 = flux_pie - flux_u
        dS = np.array([dS1, dS2, dS3, dS4, dS5, dS6, dS7, dS8], dtype=float)
        fluxes = np.array([flux_pp, flux_ps, flux_pi, flux_epx, flux_ppx, flux_epy, flux_ppe, flux_q, flux_psd, flux_psi, flux_esx, flux_psx, flux_esy, flux_pse, flux_psq, flux_pss, flux_xq, flux_xs, flux_ei, flux_pie, flux_u], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        pass


class m_47_IHM19_16p_4s(MARRMoTModel):
    numStores = 4
    numFluxes = 18
    numParams = 16
    parRanges = np.array([[2, 5], [0.9, 1], [0.4, 0.95], [0.05, 5], [0, 1], [1, 5], [400, 600], [0.3, 0.7], [0, 1000], [0, 15], [0, 1], [1, 5], [300, 500], [0, 1], [1, 5], [0.01, 5]], dtype=float)
    StoreNames = ['S1', 'S2', 'S3', 'S4']
    FluxNames = ['ei', 'pex', 'pexmp', 'pexs1', 'fmp', 'qexmp', 'qmp', 'pqexsl', 'fs1', 'etas1', 'qs1', 'q0', 'q0r', 'qmps1', 'pc', 'qh', 'qs2', 'qgw']
    FluxGroups = {'Ea': [1, 10], 'Q': [13, 16, 17, 18], 'GW': [-18]}

    def init(self) -> None:
        theta = self.theta
        delta_t = self.delta_t
        SIMAX = theta[0]
        SMPMAX = theta[3]
        SS1MAX = theta[6]
        SS2MAX = theta[12]
        D = theta[15]
        self.S0 = 0.8 * np.array([SIMAX, SMPMAX, SS1MAX, SS2MAX], dtype=float)
        uh_q0r = uh_4_full(D,delta_t)
        self.uhs = [uh_q0r]

    def model_fun(self, S: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        theta = self.theta
        SIMAX = theta[0]
        A = theta[1]
        FF = theta[2]
        SMPMAX = theta[3]
        CQMP = theta[4]
        XQMP = theta[5]
        SS1MAX = theta[6]
        FCCS1 = theta[7]
        CFS1 = theta[8]
        XFS1 = theta[9]
        CQS1 = theta[10]
        XQS1 = theta[11]
        SS2MAX = theta[12]
        CQS2 = theta[13]
        XQS2 = theta[14]
        delta_t = self.delta_t
        uhs = self.uhs
        uh_q0r = uhs[0]
        S1 = S[0]
        S2 = S[1]
        S3 = S[2]
        S4 = S[3]
        t = self.t
        climate_in = self.input_climate[t]
        P = climate_in[0]
        Ep = climate_in[1]
        T = climate_in[2]
        flux_ei = evap_1(S1,Ep,delta_t)
        flux_pex = interception_1(P,S1,SIMAX)
        flux_pexmp = split_1(A,flux_pex)
        flux_pexs1 = split_2(A,flux_pex)
        flux_fmp = infiltration_3(flux_pexmp,S2,SMPMAX)
        flux_qexmp = flux_pexmp - flux_fmp
        flux_qmp = interflow_3(CQMP,XQMP,S2,delta_t)
        flux_pqexs1 = flux_pexs1 + flux_qexmp
        flux_fs1 = infiltration_7(CFS1,XFS1,S3,SS1MAX,flux_pqexs1)
        flux_etas1 = evap_23(FF,FCCS1,S3,SS1MAX,Ep,delta_t)
        flux_qs1 = interflow_9(S3,CQS1,FCCS1*SS1MAX,XQS1,delta_t)
        flux_q0 = flux_pqexs1 - flux_fs1
        flux_q0r = route(flux_q0, uh_q0r)
        flux_qmps1 = flux_qmp + flux_qs1
        flux_pc = infiltration_3(flux_qmps1,S4,SS2MAX)
        flux_qh = flux_qmps1 - flux_pc
        flux_qs2 = interflow_3(CQS2,XQS2,S4,delta_t)
        flux_qgw = 0.0195
        dS1 = P - flux_ei - flux_pex
        dS2 = flux_fmp - flux_qmp
        dS3 = flux_fs1 - flux_etas1 - flux_qs1
        dS4 = flux_pc - flux_qs2
        dS = np.array([dS1, dS2, dS3, dS4], dtype=float)
        fluxes = np.array([flux_ei, flux_pex, flux_pexmp, flux_pexs1, flux_fmp, flux_qexmp, flux_qmp, flux_pqexs1, flux_fs1, flux_etas1, flux_qs1, flux_q0, flux_q0r, flux_qmps1, flux_pc, flux_qh, flux_qs2, flux_qgw], dtype=float)
        return dS, fluxes

    def step(self) -> None:
        uhs = self.uhs
        uh_q0r = uhs[0]
        fluxes = self.fluxes[self.t]
        flux_q0 = fluxes[11]
        uh_q0r = update_uh(uh_q0r, flux_q0)
        self.uhs = [uh_q0r]


MODEL_CLASSES: dict[str, type[MARRMoTModel]] = {
    "m_01_collie1_1p_1s": m_01_collie1_1p_1s,
    "m_02_wetland_4p_1s": m_02_wetland_4p_1s,
    "m_03_collie2_4p_1s": m_03_collie2_4p_1s,
    "m_04_newzealand1_6p_1s": m_04_newzealand1_6p_1s,
    "m_05_ihacres_7p_1s": m_05_ihacres_7p_1s,
    "m_06_alpine1_4p_2s": m_06_alpine1_4p_2s,
    "m_07_gr4j_4p_2s": m_07_gr4j_4p_2s,
    "m_08_us1_5p_2s": m_08_us1_5p_2s,
    "m_09_susannah1_6p_2s": m_09_susannah1_6p_2s,
    "m_10_susannah2_6p_2s": m_10_susannah2_6p_2s,
    "m_11_collie3_6p_2s": m_11_collie3_6p_2s,
    "m_12_alpine2_6p_2s": m_12_alpine2_6p_2s,
    "m_13_hillslope_7p_2s": m_13_hillslope_7p_2s,
    "m_14_topmodel_7p_2s": m_14_topmodel_7p_2s,
    "m_15_plateau_8p_2s": m_15_plateau_8p_2s,
    "m_16_newzealand2_8p_2s": m_16_newzealand2_8p_2s,
    "m_17_penman_4p_3s": m_17_penman_4p_3s,
    "m_18_simhyd_7p_3s": m_18_simhyd_7p_3s,
    "m_19_australia_8p_3s": m_19_australia_8p_3s,
    "m_20_gsfb_8p_3s": m_20_gsfb_8p_3s,
    "m_21_flexb_9p_3s": m_21_flexb_9p_3s,
    "m_22_vic_10p_3s": m_22_vic_10p_3s,
    "m_23_lascam_24p_3s": m_23_lascam_24p_3s,
    "m_24_mopex1_5p_4s": m_24_mopex1_5p_4s,
    "m_25_tcm_6p_4s": m_25_tcm_6p_4s,
    "m_26_flexi_10p_4s": m_26_flexi_10p_4s,
    "m_27_tank_12p_4s": m_27_tank_12p_4s,
    "m_28_xinanjiang_12p_4s": m_28_xinanjiang_12p_4s,
    "m_29_hymod_5p_5s": m_29_hymod_5p_5s,
    "m_30_mopex2_7p_5s": m_30_mopex2_7p_5s,
    "m_31_mopex3_8p_5s": m_31_mopex3_8p_5s,
    "m_32_mopex4_10p_5s": m_32_mopex4_10p_5s,
    "m_33_sacramento_11p_5s": m_33_sacramento_11p_5s,
    "m_34_flexis_12p_5s": m_34_flexis_12p_5s,
    "m_35_mopex5_12p_5s": m_35_mopex5_12p_5s,
    "m_36_modhydrolog_15p_5s": m_36_modhydrolog_15p_5s,
    "m_37_hbv_15p_5s": m_37_hbv_15p_5s,
    "m_38_tank2_16p_5s": m_38_tank2_16p_5s,
    "m_39_mcrm_16p_5s": m_39_mcrm_16p_5s,
    "m_40_smar_8p_6s": m_40_smar_8p_6s,
    "m_41_nam_10p_6s": m_41_nam_10p_6s,
    "m_42_hycymodel_12p_6s": m_42_hycymodel_12p_6s,
    "m_43_gsmsocont_12p_6s": m_43_gsmsocont_12p_6s,
    "m_44_echo_16p_6s": m_44_echo_16p_6s,
    "m_45_prms_18p_7s": m_45_prms_18p_7s,
    "m_46_classic_12p_8s": m_46_classic_12p_8s,
    "m_47_IHM19_16p_4s": m_47_IHM19_16p_4s,
}


def get_marrmot_class(class_name: str) -> type[MARRMoTModel]:
    return MODEL_CLASSES[class_name]
