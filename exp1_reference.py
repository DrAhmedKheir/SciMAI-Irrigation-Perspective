"""Experiment 1: the reference GeoAgro-iKrishi request (SEH_FIELD_001 = SH-1, wheat sown 2025-11-20,
60 mm at CRI and tillering, advisory date 2026-01-20) as a mechanistic counterfactual ensemble.
(a) POC action set S0-S5 (BMCoders package; no irrigation after the action)
(b) water-allocation timing decision (one remaining 60 mm irrigation; A0-A5)
Uncertainty: 35 climatological analog seasons x 24 parameter draws (soil PTF, phenology, soil water at sowing)."""
from common import *
from hindcast import ACTS, ACT_LABEL
import json, pickle

rng = np.random.default_rng(20260120)
Y0 = 2025
start, wobs = season_window(Y0)
isow = (pd.Timestamp('2025-11-20') - start).days
adv = (pd.Timestamp('2026-01-20') - start).days
hist = [(pd.Timestamp('2025-12-11') - start).days, (pd.Timestamp('2026-01-01') - start).days]
analogs = list(range(1990, 2025))
NS = 24
plots = ['SH-1', 'SH-2', 'SH-3', 'SH-4', 'SH-5']
SOILSET = stack_soils([soil_ensemble(SOILS[plots[i % 5]], 1, rng, sd=0.03) for i in range(NS)])
PAR = dict(phen=np.clip(rng.normal(1, 0.07, NS), 0.82, 1.18), sow_frac=rng.uniform(0.3, 0.9, NS))
PAWC = np.sum((SOILSET['DUL'] - SOILSET['LL']) * SOILSET['thick'], 1)


def run(actions, soilset=SOILSET, par=PAR, record=False):
    nW = len(analogs); nS = soilset['LL'].shape[0]
    R, E, T = member_weather(Y0, adv, analogs)
    R = np.repeat(R, nS, 0); E = np.repeat(E, nS, 0); T = np.repeat(T, nS, 0)
    A = {k: np.tile(v, (nW, 1)) for k, v in soilset.items()}
    P = {k: np.tile(v, nW) for k, v in par.items()}
    n, TT = R.shape
    sw0 = A['LL'] + 0.5 * (A['DUL'] - A['LL'])
    out = {}
    for aid, ev, cost in actions:
        irr = np.zeros((n, TT))
        for h in hist: irr[:, h] = 60
        for d, a in ev: irr[:, adv + d] += a
        r = simulate(R, E, T, A, isow, irr, sw0.copy(), record=record, phen=P['phen'], sow_frac=P['sow_frac'])
        r['value'] = r['yield_'] - LAMBDA * cost
        out[aid] = r
    return out, nW, nS


def truth_run(actions, phen=1.0, sow_frac=0.6):
    A = soil_ensemble(SOILS['SH-1'], 1)
    out = {}
    for aid, ev, cost in actions:
        irr = np.zeros((1, len(wobs)))
        for h in hist: irr[:, h] = 60
        for d, a in ev: irr[:, adv + d] += a
        r = simulate(wobs.rain.values[None], wobs.et0.values[None], wobs.tmean.values[None], A, isow, irr,
                     A['LL'] + 0.5 * (A['DUL'] - A['LL']), record=True, phen=np.array([phen]), sow_frac=np.array([sow_frac]))
        r['value'] = r['yield_'] - LAMBDA * cost
        out[aid] = r
    return out


def da(V, w=None):
    n = V.shape[1]; w = np.ones(n) / n if w is None else w / w.sum()
    EV = V @ w; b = int(np.argmax(EV))
    return dict(EV=EV, best=b, pbest=np.array([((np.argmax(V, 0) == i) * w).sum() for i in range(V.shape[0])]),
                ER=float((V.max(0) - V[b]) @ w), EVPI=float(V.max(0) @ w - EV.max()))


def evppi(V, x, nb=8):
    qs = np.quantile(x, np.linspace(0, 1, nb + 1)); idx = np.clip(np.searchsorted(qs, x, side='right') - 1, 0, nb - 1)
    base = V.mean(1).max(); tot = 0
    for b in range(nb):
        m = idx == b
        if m.any(): tot += m.mean() * V[:, m].mean(1).max()
    return max(tot - base, 0.0)


if __name__ == '__main__':
    POC = [(s, [(d, a)] if a > 0 else [], a) for s, d, a in SCEN]
    TIM = [(a, ev, 60) for a, ev in ACTS]
    outP, nW, nS = run(POC, record=True)
    outT, _, _ = run(TIM, record=True)
    VP = np.array([outP[s]['value'] for s, _, _ in POC]); VT = np.array([outT[a]['value'] for a, _, _ in TIM])
    mP, mT = da(VP), da(VT)
    # factor vectors per member (member index = w*nS + j)
    widx = np.repeat(np.arange(nW), nS); jidx = np.tile(np.arange(nS), nW)
    fac = dict(weather=widx.astype(float), soil_hydraulic=PAWC[jidx], phenology=PAR['phen'][jidx], initial_water=PAR['sow_frac'][jidx])
    ev_T = {k: evppi(VT, v, nb=(nW if k == 'weather' else 8)) for k, v in fac.items()}
    ev_P = {k: evppi(VP, v, nb=(nW if k == 'weather' else 8)) for k, v in fac.items()}
    trP, trT = truth_run(POC), truth_run(TIM)
    # synthetic sensor (root-zone FASW at advisory date, nominal truth + N(0, 0.05))
    obs = trT['A4']['traj']['fasw'][0, adv - 1] + 0.0
    fm = outT['A4']['traj']['fasw'][:, adv - 1]
    wS = np.exp(-0.5 * ((fm - obs) / 0.05) ** 2)
    mT_S = da(VT, wS)
    wPh = np.exp(-0.5 * ((PAR['phen'][jidx] - 1.0) / 0.03) ** 2)
    mT_P = da(VT, wPh); mT_SP = da(VT, wS * wPh)

    def pct(x): return [float(np.percentile(x, q)) for q in (5, 25, 50, 75, 95)]
    summ = dict(n_members=int(nW * nS),
                poc=dict(best=POC[mP['best']][0], pbest=mP['pbest'].round(3).tolist(), ER=mP['ER'], EVPI=mP['EVPI'], EV=mP['EV'].round(0).tolist(),
                         evppi=ev_P, yield_pct={s: pct(outP[s]['yield_']) for s, _, _ in POC},
                         wp_pct={s: pct(outP[s]['wp']) for s, _, _ in POC}, drain_pct={s: pct(outP[s]['drain']) for s, _, _ in POC},
                         truth_yield={s: float(trP[s]['yield_'][0]) for s, _, _ in POC},
                         truth_value={s: float(trP[s]['value'][0]) for s, _, _ in POC},
                         marginal_kg_per_mm=float((outP['S3']['yield_'] - outP['S0']['yield_']).mean() / 40)),
                timing=dict(best=TIM[mT['best']][0], pbest=mT['pbest'].round(3).tolist(), ER=mT['ER'], EVPI=mT['EVPI'], EV=mT['EV'].round(0).tolist(),
                            evppi=ev_T, after_sensor=dict(best=TIM[mT_S['best']][0], ER=mT_S['ER'], pbest=mT_S['pbest'].round(3).tolist()),
                            after_phen=dict(best=TIM[mT_P['best']][0], ER=mT_P['ER']), after_both=dict(best=TIM[mT_SP['best']][0], ER=mT_SP['ER'], pbest=mT_SP['pbest'].round(3).tolist()),
                            truth_yield={a: float(trT[a]['yield_'][0]) for a, _, _ in TIM},
                            stakes=float(np.mean(VT.max(0) - VT.min(0)))),
                rain_after_60d_2026=float(wobs.rain.values[adv:adv + 60].sum()),
                clim_rain_after_60d=pct(np.array([season_window(a)[1].rain.values[adv:adv + 60].sum() for a in analogs])),
                et0_after_30d_2026=float(wobs.et0.values[adv:adv + 30].mean()),
                fasw_adv=pct(fm), fasw_truth=float(obs),
                pawc_range=[float(PAWC.min()), float(PAWC.max())],
                pawc_nominal_SH=[float(np.sum((SOILS[p]['DUL'] - SOILS[p]['LL']) * SOILS[p]['thick'])) for p in plots])
    print(json.dumps(summ, indent=1)[:5000])
    json.dump(summ, open('exp1_summary.json', 'w'), indent=1)
    pickle.dump(dict(outP={s: {k: outP[s][k] for k in ('yield_', 'value', 'wp', 'drain', 'et')} for s in outP},
                     trajP={s: outP[s]['traj']['fasw'] for s in outP}, ksP={s: outP[s]['traj']['ks'] for s in outP},
                     trajT={a: outT[a]['traj']['fasw'] for a in outT},
                     truthP={s: trP[s]['traj']['fasw'][0] for s in trP}, VP=VP, VT=VT, mP=mP, mT=mT, mT_S=mT_S, mT_SP=mT_SP,
                     adv=adv, isow=isow, start=start, wobs=wobs, hist=hist, ev_T=ev_T, ev_P=ev_P),
                open('exp1.pkl', 'wb'))
