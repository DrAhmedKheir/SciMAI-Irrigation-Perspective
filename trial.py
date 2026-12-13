"""Virtual trial of the five-configuration evaluation design (SFP AoW1 talk, Dec 2026).
Decision near heading: A0 skip, A1 20 mm now, A2 30 mm now, A3 40 mm now, A4 30 mm in 3 days.
Evidence at decision time can be missing, stale or wrong:
  - farmer report of recent irrigation (database holds the recommended schedule unless the farmer reported)
  - root-zone soil-moisture sensor (fresh / stale-missing / drifted)
  - satellite crop condition (phenology estimate; cloud gaps)
  - 3-day rainfall forecast (with error); climatological analogues afterwards
Configurations: C1 conventional scheduling, C2 knowledge-grounded AI (rule proxy), C3 fixed APSIM-type pipeline,
C4 SciMAI without Decision Assurance, C5 full SciMAI with Decision Assurance.
Truth: hidden irrigation history, soil, phenology and initial water; realised weather of each season.
Stand-in water-balance model (not APSIM)."""
from common import *
import pickle, time, sys
ACTS5 = [('A0', 0, 0), ('A1', 0, 20), ('A2', 0, 30), ('A3', 0, 40), ('A4', 3, 30)]
YEARS = list(range(1990, 2024))
ADV = [63, 70, 77, 84]
NS = 6
HIST_P = np.array([0.6, 0.25, 0.15])   # h0 as recorded, h1 extra unrecorded 60 mm 8 d before, h2 last recorded irrigation not done
FOLLOWUP_DAS = 105                      # the rest of the seasonal allocation is applied at milk stage


def hist_events(h, das):
    ev = [d for d in (21, 42, 63) if d < das]
    if h == 1:
        ev = ev + [das - 8]
    elif h == 2 and len(ev) > 0:
        ev = ev[:-1]
    return ev


def run_case(y, das, rng):
    start, w = season_window(y)
    isow = (pd.Timestamp(f'{y}-11-15') - start).days
    adv = isow + das
    # ---------- truth
    h_true = rng.choice(3, p=HIST_P)
    tsoil = soil_ensemble(SOILS['SH-1'], 1, rng, sd=0.03)
    tphen = float(np.clip(rng.normal(1, 0.07), 0.82, 1.18)); tsow = float(rng.uniform(0.3, 0.9))
    # ---------- system ensemble: analogues x param draws x histories
    analogs = [a for a in YEARS + [2024] if a != y]
    nW = len(analogs)
    ssoil = stack_soils([soil_ensemble(SOILS['SH-1'], 1, rng, sd=0.03) for _ in range(NS)])
    sphen = np.clip(rng.normal(1, 0.07, NS), 0.82, 1.18); ssow = rng.uniform(0.3, 0.9, NS)
    R, E, T = member_weather(y, adv, analogs)
    fc = w.rain.values[adv:adv + 3] * rng.lognormal(0, 0.5, 3) * (rng.random(3) > 0.2)
    R[:, adv:adv + 3] = fc
    # members: index = ((w*NS)+j)*3 + h
    nM = nW * NS * 3
    Rm = np.repeat(R, NS * 3, 0); Em = np.repeat(E, NS * 3, 0); Tm = np.repeat(T, NS * 3, 0)
    jidx = np.tile(np.repeat(np.arange(NS), 3), nW); hidx = np.tile(np.arange(3), nW * NS); widx = np.repeat(np.arange(nW), NS * 3)
    A = {k: v[jidx] for k, v in ssoil.items()}
    phen = sphen[jidx]; sow = ssow[jidx]
    # nominal member set for the fixed pipeline: analogues x nominal params x recorded history (h0)
    nom = soil_ensemble(SOILS['SH-1'], nW)
    # truth appended
    Rt, Et, Tt = w.rain.values[None], w.et0.values[None], w.tmean.values[None]
    allR = np.vstack([Rm, R, Rt]); allE = np.vstack([Em, E, Et]); allT = np.vstack([Tm, T, Tt])
    allA = {k: np.vstack([A[k], nom[k], tsoil[k]]) for k in A}
    allphen = np.r_[phen, np.ones(nW), tphen]; allsow = np.r_[sow, np.full(nW, 0.6), tsow]
    allh = np.r_[hidx, np.zeros(nW, int), h_true]
    n, TT = allR.shape
    sw0 = allA['LL'] + 0.5 * (allA['DUL'] - allA['LL'])
    base_irr = np.zeros((n, TT))
    for i_h in range(3):
        m = allh == i_h
        for d in hist_events(i_h, das):
            base_irr[m, isow + d] += 60
    base_irr[:, isow + FOLLOWUP_DAS] += 60
    Y, IRR, ET = [], [], []
    fasw = None; gdd = None
    for aid, delay, amt in ACTS5:
        irr = base_irr.copy(); irr[:, adv + delay] += amt; 
        r = simulate(allR, allE, allT, allA, isow, irr, sw0.copy(), record=(aid == 'A0'), phen=allphen, sow_frac=allsow)
        Y.append(r['yield_']); ET.append(r['et'])
        if aid == 'A0':
            fasw = r['traj']['fasw'][:, adv - 1]
    Y = np.array(Y); ET = np.array(ET)
    sl = slice(0, nM); sn = slice(nM, nM + nW)
    return dict(y=y, das=das, h_true=int(h_true), Ysys=Y[:, sl], Ynom=Y[:, sn], Ytrue=Y[:, -1], ETtrue=ET[:, -1],
                fasw_sys=fasw[sl], fasw_true=fasw[-1], phen_sys=phen, phen_true=tphen, hidx=hidx, widx=widx,
                fc3=float(fc.sum()), rain3_true=float(w.rain.values[adv:adv + 3].sum()), nW=nW)


if __name__ == '__main__':
    rng = np.random.default_rng(2026)
    cases = []; t0 = time.time()
    for y in YEARS:
        for das in ADV:
            cases.append(run_case(y, das, rng))
        print(y, round(time.time() - t0), flush=True)
    pickle.dump(cases, open('trial.pkl', 'wb'))
