"""Experiment 3: perfect-model hindcast of selective autonomy (1990-2024 seasons).
Decision: the farmer has ONE remaining 60 mm irrigation (water-allocation constraint). On the advisory
date the system must choose its timing. Truth = realised season weather + a hidden 'true' soil
(SoilGrids SH-1 perturbed); the system sees observed weather to the advisory date, climatological
analogs afterwards (leave-one-out), an optional 7-day forecast, nominal soil + PTF uncertainty,
and optionally a noisy root-zone soil-moisture observation."""
from common import *
import pickle, sys, time

ACTS = [('A0', [(0, 60)]), ('A1', [(7, 60)]), ('A2', [(14, 60)]), ('A3', [(21, 60)]), ('A4', [(28, 60)]), ('A5', [(0, 30), (21, 30)])]
ACT_LABEL = {'A0': 'Irrigate now', 'A1': 'Delay 7 d', 'A2': 'Delay 14 d', 'A3': 'Delay 21 d', 'A4': 'Delay 28 d', 'A5': 'Split 30+30 mm'}
YEARS = list(range(1990, 2024))     # seasons 1990-91 ... 2023-24
ADV_DAS = [42, 49, 56, 63, 70, 77, 84, 91]
SENSOR_SD = 0.05
SOIL_SD = 0.03


PHEN_SD = 0.07
STRUCT = dict(p=0.40, root_max=950.0, kcb_mid=1.20, ky=dict(veg=0.25, flower=0.85, yform=0.6, ripen=0.1))
NS = 12


def draw_params(rng, n):
    return dict(phen=np.clip(rng.normal(1, PHEN_SD, n), 0.82, 1.18), sow_frac=rng.uniform(0.3, 0.9, n))


def run_case(y, das, rng):
    start, w = season_window(y)
    isow = (pd.Timestamp(f'{y}-11-15') - start).days
    adv = isow + das
    hist = [h for h in (isow + 21, isow + 42) if h < adv]
    true_soil = soil_ensemble(SOILS['SH-1'], 1, rng, sd=SOIL_SD)
    true_p = draw_params(rng, 1)
    sys_soil = stack_soils([soil_ensemble(SOILS['SH-1'], 1, rng, sd=SOIL_SD) for _ in range(NS)])
    sys_p = draw_params(rng, NS)
    analogs = [a for a in YEARS + [2024] if a != y]
    nW = len(analogs)
    R, E, T = member_weather(y, adv, analogs)
    fc = w.rain.values[adv:adv + 7] * rng.lognormal(0, 0.5, 7) * (rng.random(7) > 0.2)
    R = np.repeat(R, NS, 0); E = np.repeat(E, NS, 0); T = np.repeat(T, NS, 0)
    A = {k: np.tile(v, (nW, 1)) for k, v in sys_soil.items()}
    P = {k: np.tile(v, nW) for k, v in sys_p.items()}
    for k in A: A[k] = np.vstack([A[k], true_soil[k]])
    for k in P: P[k] = np.r_[P[k], true_p[k]]
    R = np.vstack([R, w.rain.values[None]]); E = np.vstack([E, w.et0.values[None]]); T = np.vstack([T, w.tmean.values[None]])
    Rf = R.copy(); Rf[:-1, adv:adv + 7] = fc
    n, TT = R.shape
    sw0 = A['LL'] + 0.5 * (A['DUL'] - A['LL'])
    Vc, Vf, fasw = [], [], None
    for aid, ev in ACTS:
        irr = np.zeros((n, TT))
        for h in hist: irr[:, h] = 60
        for d, a in ev: irr[:, adv + d] += a
        rf = simulate(Rf, E, T, A, isow, irr, sw0.copy(), record=(aid == 'A4'), phen=P['phen'], sow_frac=P['sow_frac'])
        Vf.append(rf['yield_'])
        rc = simulate(R, E, T, A, isow, irr, sw0.copy(), phen=P['phen'], sow_frac=P['sow_frac'])
        Vc.append(rc['yield_'])
        if aid == 'A4':
            fasw = rf['traj']['fasw'][:, adv - 1]
            gdd = rf['traj']['gdd'][:, adv - 1]
    Vc, Vf = np.array(Vc), np.array(Vf)
    # structural-error truth: same weather/soil/params, different model structure (unknown to the system)
    import scimai_model as sm
    saved = {k: (dict(v) if isinstance(v, dict) else v) for k, v in sm.CROP.items()}
    sm.CROP.update(STRUCT)
    Vs = []
    for aid, ev in ACTS:
        irr = np.zeros((1, TT))
        for h in hist: irr[:, h] = 60
        for d, a in ev: irr[:, adv + d] += a
        rs = simulate(R[-1:], E[-1:], T[-1:], {k: v[-1:] for k, v in A.items()}, isow, irr, sw0[-1:].copy(),
                      record=(aid == 'A4'), phen=P['phen'][-1:], sow_frac=P['sow_frac'][-1:])
        Vs.append(rs['yield_'][0])
        if aid == 'A4': fasw_s = rs['traj']['fasw'][0, adv - 1]
    sm.CROP.clear(); sm.CROP.update(saved)
    return dict(truth_struct=np.array(Vs), fasw_true_struct=fasw_s,y=y, das=das, truth=Vc[:, -1], Vclim=Vc[:, :-1], Vfc=Vf[:, :-1], fasw_mem=fasw[:-1], fasw_true=fasw[-1],
                phen_mem=P['phen'][:-1], phen_true=P['phen'][-1], sow_mem=P['sow_frac'][:-1], sow_true=P['sow_frac'][-1],
                rain_next21=w.rain.values[adv:adv + 21].sum(), nW=nW, NS=NS)


if __name__ == '__main__':
    rng = np.random.default_rng(42)
    cases = []
    t0 = time.time()
    for y in YEARS:
        for das in ADV_DAS:
            cases.append(run_case(y, das, rng))
        print(y, round(time.time() - t0), flush=True)
    pickle.dump(cases, open('hindcast.pkl', 'wb'))
