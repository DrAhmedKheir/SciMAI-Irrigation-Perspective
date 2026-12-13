"""
SciMAI illustrative computational experiment: a transparent daily layered soil-water-balance
crop-water model (FAO-56 Penman-Monteith ET0, dual crop coefficient, cascading tipping-bucket
soil water, FAO-33 stage-wise yield response). It stands in for APSIM Next Generation, which
could not be run in this environment. Vectorised over ensemble members (axis 0).

Inputs: Sehore_Amlaha_NASAPOWER.met (NASA POWER, reanalysis), SH-1..SH-5 SoilGrids profiles.
"""
import numpy as np
import pandas as pd

ELEV = 498.0
LAT = 23.1095

# ------------------------------------------------------------------ weather
def read_met(path):
    rows = []
    with open(path) as f:
        lines = f.readlines()
    start = [i for i, l in enumerate(lines) if l.strip().startswith('year')][0]
    for l in lines[start + 2:]:
        p = l.split()
        if len(p) >= 9:
            rows.append([float(x) for x in p[:9]])
    df = pd.DataFrame(rows, columns=['year', 'day', 'radn', 'maxt', 'mint', 'rain', 'rh', 'vp', 'wind'])
    df['date'] = pd.to_datetime(df.year.astype(int).astype(str), format='%Y') + pd.to_timedelta(df.day - 1, unit='D')
    df = df.set_index('date')
    df['et0'] = et0_pm(df)
    df['tmean'] = (df.maxt + df.mint) / 2
    return df


def et0_pm(df):
    """FAO-56 Penman-Monteith reference ET (mm/d)."""
    tmax, tmin = df.maxt.values, df.mint.values
    t = (tmax + tmin) / 2
    rs = df.radn.values
    u2 = df.wind.values
    ea = df.vp.values / 10.0  # hPa -> kPa
    P = 101.3 * ((293 - 0.0065 * ELEV) / 293) ** 5.26
    gamma = 0.000665 * P
    es = (0.6108 * np.exp(17.27 * tmax / (tmax + 237.3)) + 0.6108 * np.exp(17.27 * tmin / (tmin + 237.3))) / 2
    delta = 4098 * (0.6108 * np.exp(17.27 * t / (t + 237.3))) / (t + 237.3) ** 2
    J = df.day.values
    phi = np.deg2rad(LAT)
    dr = 1 + 0.033 * np.cos(2 * np.pi / 365 * J)
    dec = 0.409 * np.sin(2 * np.pi / 365 * J - 1.39)
    ws = np.arccos(-np.tan(phi) * np.tan(dec))
    Ra = 24 * 60 / np.pi * 0.0820 * dr * (ws * np.sin(phi) * np.sin(dec) + np.cos(phi) * np.cos(dec) * np.sin(ws))
    Rso = (0.75 + 2e-5 * ELEV) * Ra
    Rns = 0.77 * rs
    sigma = 4.903e-9
    Rnl = sigma * ((tmax + 273.16) ** 4 + (tmin + 273.16) ** 4) / 2 * (0.34 - 0.14 * np.sqrt(np.maximum(ea, 0))) * \
        (1.35 * np.minimum(rs / Rso, 1.0) - 0.35)
    Rn = Rns - Rnl
    et0 = (0.408 * delta * Rn + gamma * 900 / (t + 273) * u2 * (es - ea)) / (delta + gamma * (1 + 0.34 * u2))
    return np.maximum(et0, 0.0)


# ------------------------------------------------------------------ soil
def read_soils(path):
    s = pd.read_csv(path)
    soils = {}
    for pid, g in s.groupby('plot_id'):
        g = g.sort_values('layer')
        soils[pid] = dict(thick=g.thickness_mm.values.astype(float), LL=g.LL15.values.astype(float),
                          DUL=g.DUL.values.astype(float), SAT=g.SAT.values.astype(float),
                          AD=g.AirDry.values.astype(float), top=g.top_mm.values.astype(float))
    return soils


# ------------------------------------------------------------------ crop parameters (wheat, generic, NOT calibrated)
CROP = dict(
    tbase=0.0,
    gdd_dev=420.0,     # end of initial stage
    gdd_mid=1000.0,     # full cover
    gdd_flower=1380.0,  # anthesis (approx.)
    gdd_late=1900.0,   # start of late season
    gdd_mat=2350.0,    # physiological maturity
    kcb_ini=0.15, kcb_mid=1.10, kcb_end=0.20,
    root_min=200.0, root_max=1200.0,  # mm
    p=0.55,                       # FAO-56 depletion fraction for wheat
    ky=dict(veg=0.2, flower=0.65, yform=0.55, ripen=0.1),  # Doorenbos & Kassam (FAO-33)-type
    ymax=5500.0,                  # kg/ha water-unlimited attainable (assumption)
)


def kcb_of(gdd):
    c = CROP
    k = np.where(gdd < c['gdd_dev'], c['kcb_ini'],
        np.where(gdd < c['gdd_mid'], c['kcb_ini'] + (c['kcb_mid'] - c['kcb_ini']) * (gdd - c['gdd_dev']) / (c['gdd_mid'] - c['gdd_dev']),
        np.where(gdd < c['gdd_late'], c['kcb_mid'],
        np.where(gdd < c['gdd_mat'], c['kcb_mid'] + (c['kcb_end'] - c['kcb_mid']) * (gdd - c['gdd_late']) / (c['gdd_mat'] - c['gdd_late']), 0.0))))
    return k


def stage_of(gdd):
    c = CROP
    return np.where(gdd < c['gdd_mid'], 0, np.where(gdd < c['gdd_flower'] + 150, 1, np.where(gdd < c['gdd_late'] + 200, 2, 3)))


# ------------------------------------------------------------------ simulation
class Sim:
    """Ensemble simulation. All state arrays have shape (n, nlayers)."""

    def __init__(self, soil_arrays, sw0):
        # soil_arrays: dict of arrays shape (n, L)
        self.th = soil_arrays['thick']
        self.LL = soil_arrays['LL']; self.DUL = soil_arrays['DUL']; self.SAT = soil_arrays['SAT']
        self.AD = soil_arrays['AD']; self.top = soil_arrays['top']
        self.sw = sw0.copy()  # volumetric
        self.n = sw0.shape[0]

    def rootzone(self, rootdepth):
        bot = self.top + self.th
        frac = np.clip((rootdepth[:, None] - self.top) / self.th, 0, 1)
        return frac

    def fasw(self, rootdepth):
        f = self.rootzone(rootdepth)
        avail = np.sum(f * np.maximum(self.sw - self.LL, 0) * self.th, axis=1)
        cap = np.sum(f * (self.DUL - self.LL) * self.th, axis=1)
        return avail / np.maximum(cap, 1e-6), avail, cap

    def step(self, rain, irr, et0, kcb, rootdepth, crop_on, swcon=0.35):
        n = self.n
        inflow = rain + irr
        # runoff: simple curve-number-like for large events (clay soil)
        runoff = np.where(rain > 25, 0.25 * (rain - 25), 0.0)
        inflow = inflow - runoff
        drain_out = np.zeros(n)
        # infiltrate top-down
        for l in range(self.sw.shape[1]):
            cap_sat = (self.SAT[:, l] - self.sw[:, l]) * self.th[:, l]
            add = np.minimum(inflow, cap_sat)
            self.sw[:, l] += add / self.th[:, l]
            inflow = inflow - add
            # drainage above DUL
            excess = np.maximum(self.sw[:, l] - self.DUL[:, l], 0) * self.th[:, l] * swcon
            self.sw[:, l] -= excess / self.th[:, l]
            inflow = inflow + excess
        drain_out = inflow  # leaves profile bottom
        # transpiration
        frac = self.rootzone(rootdepth)
        fas, avail, cap = self.fasw(rootdepth)
        p = CROP['p']
        ks = np.clip(fas / (1 - p), 0, 1)
        tpot = kcb * et0 * crop_on
        tact = ks * tpot
        # extract proportional to available water in root zone
        aw = frac * np.maximum(self.sw - self.LL, 0) * self.th
        share = aw / np.maximum(aw.sum(axis=1, keepdims=True), 1e-9)
        self.sw -= (share * tact[:, None]) / self.th
        # soil evaporation from layer 1 (cover-reduced, stage-2 limited)
        fc = np.clip((kcb - 0.15) / (1.10 - 0.15), 0, 0.95) * crop_on
        ke = 1.15 - kcb
        es_pot = np.maximum(ke, 0) * et0 * (1 - fc)
        rel = np.clip((self.sw[:, 0] - self.AD[:, 0]) / (self.DUL[:, 0] - self.AD[:, 0]), 0, 1)
        es = es_pot * rel ** 2
        es = np.minimum(es, np.maximum(self.sw[:, 0] - self.AD[:, 0], 0) * self.th[:, 0])
        self.sw[:, 0] -= es / self.th[:, 0]
        return dict(runoff=runoff, drain=drain_out, tpot=tpot, tact=tact, es=es, ks=ks, fasw=fas)


def soil_ensemble(soil, n, rng=None, sd=0.0):
    """Replicate a soil profile n times with optional perturbation of LL15/DUL (pedotransfer uncertainty)."""
    L = len(soil['thick'])
    out = {k: np.tile(np.asarray(v, float), (n, 1)) for k, v in soil.items()}
    if sd > 0 and rng is not None:
        dLL = rng.normal(0, sd, (n, 1)) + rng.normal(0, sd / 2, (n, L))
        dDUL = rng.normal(0, sd, (n, 1)) + rng.normal(0, sd / 2, (n, L))
        out['LL'] = np.clip(out['LL'] + dLL, 0.12, 0.38)
        out['DUL'] = np.clip(out['DUL'] + dDUL, out['LL'] + 0.06, out['SAT'] - 0.02)
        out['AD'] = np.minimum(out['AD'], out['LL'])
    return out


def simulate(rain, et0, tmean, soilA, isow, irr, sw_init, horizon_end=None, record=False, phen=None, sow_frac=None):
    """
    rain, et0, tmean, irr: arrays (n, T). Index isow = sowing day. Before isow: bare fallow (spin-up).
    sw_init: (n, L) volumetric at index 0.
    """
    n, T = rain.shape
    sim = Sim(soilA, sw_init)
    gdd = np.zeros(n)
    sums = {k: np.zeros(n) for k in ['tpot_s', 'tact_s']}
    stage_t = np.zeros((n, 4)); stage_tp = np.zeros((n, 4))
    tot = {k: np.zeros(n) for k in ['drain', 'runoff', 'es', 'tact', 'irr', 'rain']}
    mature = np.zeros(n, bool)
    rec = {k: [] for k in ['fasw', 'ks', 'gdd', 'sw_root', 'tact']} if record else None
    sw_at_sow = None
    for t in range(T):
        crop_on = (t >= isow) & (~mature)
        crop_on_f = crop_on.astype(float) if np.ndim(crop_on) else np.full(n, float(crop_on))
        if t >= isow:
            dtt = np.maximum(tmean[:, t] - CROP['tbase'], 0) * crop_on_f
            gdd = gdd + (dtt / phen if phen is not None else dtt)
        kcb = kcb_of(gdd) * crop_on_f
        rd = np.where(crop_on_f > 0, CROP['root_min'] + (CROP['root_max'] - CROP['root_min']) * np.clip(gdd / CROP['gdd_mid'], 0, 1), 300.0)
        if t == isow:
            if sow_frac is not None:
                prof = np.ones(sim.sw.shape[1]); prof[0] = 0.6; prof[1] = 0.8
                f = np.clip(sow_frac[:, None] * prof[None, :], 0, 1)
                sim.sw = sim.LL + f * (sim.DUL - sim.LL)
            sw_at_sow = sim.sw.copy()
        out = sim.step(rain[:, t], irr[:, t], et0[:, t], kcb, rd, crop_on_f)
        if t >= isow:
            st = stage_of(gdd)
            for s in range(4):
                m = (st == s) & (crop_on_f > 0)
                stage_t[:, s] += np.where(m, out['tact'], 0)
                stage_tp[:, s] += np.where(m, out['tpot'], 0)
            for k in ['drain', 'runoff', 'es', 'tact']:
                tot[k] += np.where(crop_on_f > 0, out[k], 0)
            tot['irr'] += np.where(crop_on_f > 0, irr[:, t], 0)
            tot['rain'] += np.where(crop_on_f > 0, rain[:, t], 0)
            mature = mature | (gdd >= CROP['gdd_mat'])
        if record:
            rec['fasw'].append(out['fasw']); rec['ks'].append(out['ks']); rec['gdd'].append(gdd.copy())
            rec['tact'].append(out['tact'])
    ky = CROP['ky']; kys = np.array([ky['veg'], ky['flower'], ky['yform'], ky['ripen']])
    ratio = np.where(stage_tp > 0, stage_t / np.maximum(stage_tp, 1e-9), 1.0)
    rel = np.prod(np.clip(1 - kys[None, :] * (1 - ratio), 0, 1), axis=1)
    yld = CROP['ymax'] * rel
    et = tot['tact'] + tot['es']
    res = dict(yield_=yld, et=et, drain=tot['drain'], runoff=tot['runoff'], irr=tot['irr'], rain=tot['rain'],
               wp=yld / np.maximum(10 * et, 1e-6), mature=mature, gdd=gdd, stage_ratio=ratio)
    if record:
        res['traj'] = {k: np.array(v).T for k, v in rec.items() if v}
    return res
