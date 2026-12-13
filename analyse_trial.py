from trial import *
import pickle, json
cases = pickle.load(open('trial.pkl', 'rb'))
AMT = np.array([0, 20, 30, 40, 30])
DELTA = 100.0
K = 5                 # evidence realisations per case
SENS_SD, DRIFT, PHEN_OBS_SD, VISIT_SD = 0.05, 0.20, 0.04, 0.03


def evaluate(lam=12.0, tau=10.0, seed=7):
    rng = np.random.default_rng(seed)
    rows = []
    for c in cases:
        Vs = c['Ysys'] - lam * AMT[:, None]
        Vt = c['Ytrue'] - lam * AMT
        best = Vt.max()
        reg = lambda a: float(best - Vt[a])
        nW = c['nW']
        phen_draw = c['phen_sys'][::3][:NS]
        jnom = int(np.argmin(np.abs(phen_draw - 1.0)))
        jm = np.repeat(np.arange(NS), 3); jm = np.tile(jm, nW)
        for k in range(K):
            ev = {}
            reported = rng.random() < 0.4
            record = c['h_true'] if reported else 0
            u = rng.random()
            sensor = 'fresh' if u < 0.5 else ('missing' if u < 0.8 else 'drift')
            s_obs = None
            if sensor != 'missing':
                s_obs = c['fasw_true'] + rng.normal(0, SENS_SD) + (DRIFT if sensor == 'drift' else 0)
            eo = rng.random() < 0.7
            p_obs = c['phen_true'] + rng.normal(0, PHEN_OBS_SD) if eo else None
            farmer_answers = rng.random() < 0.9
            # ---- C1 conventional: irrigate 40 mm now at the critical stage
            a1 = 3
            # ---- C2 knowledge-grounded AI proxy: delay if >=10 mm forecast in 3 days, else 30 mm now
            a2 = 4 if c['fc3'] >= 10 else 2
            # ---- C3 fixed pipeline: recorded history, near-nominal parameters, forecast + climatology; ignores sensor/EO
            m3 = (c['hidx'] == record) & (jm == jnom)
            a3 = int(np.argmax(Vs[:, m3].mean(1)))
            fasw3 = c['fasw_sys'][m3].mean()
            # ---- C4 SciMAI without DA
            w = HIST_P[c['hidx']].copy() if not reported else (c['hidx'] == record).astype(float)
            queries = 0; conflict = False
            if not reported:
                queries += 1
                if farmer_answers:
                    w = (c['hidx'] == c['h_true']).astype(float)
            used_sensor = False
            if s_obs is not None:
                ww = w / w.sum(); mu = (c['fasw_sys'] * ww).sum(); sd = np.sqrt(((c['fasw_sys'] - mu) ** 2 * ww).sum() + SENS_SD ** 2)
                z = (s_obs - mu) / sd
                if abs(z) > 2.5:
                    conflict = True
                    if reported and queries == 0:      # ask the farmer to confirm the recorded irrigation
                        queries += 1
                        if farmer_answers:
                            w = (c['hidx'] == c['h_true']).astype(float)
                            ww = w / w.sum(); mu = (c['fasw_sys'] * ww).sum(); sd = np.sqrt(((c['fasw_sys'] - mu) ** 2 * ww).sum() + SENS_SD ** 2)
                            conflict = abs((s_obs - mu) / sd) > 2.5
                    if not conflict:
                        w = w * np.exp(-0.5 * ((c['fasw_sys'] - s_obs) / SENS_SD) ** 2); used_sensor = True
                else:
                    w = w * np.exp(-0.5 * ((c['fasw_sys'] - s_obs) / SENS_SD) ** 2); used_sensor = True
            if p_obs is not None:
                w = w * np.exp(-0.5 * ((c['phen_sys'] - p_obs) / PHEN_OBS_SD) ** 2)
            w = w + 1e-300
            wn = w / w.sum()
            EV = Vs @ wn; a4 = int(np.argmax(EV)); ER4 = float((Vs.max(0) - Vs[a4]) @ wn)
            fasw4 = (c['fasw_sys'] * wn).sum()
            # ---- C5 SciMAI + Decision Assurance
            visits = 0; a5 = a4; ER5 = ER4; state = 'ADVISE'
            if conflict or ER4 > tau:
                visits = 1
                v_obs = c['fasw_true'] + rng.normal(0, VISIT_SD)
                w5 = (w if not used_sensor else w / np.exp(-0.5 * ((c['fasw_sys'] - s_obs) / SENS_SD) ** 2))
                w5 = w5 * np.exp(-0.5 * ((c['fasw_sys'] - v_obs) / VISIT_SD) ** 2) + 1e-300
                wn5 = w5 / w5.sum()
                EV5 = Vs @ wn5; a5 = int(np.argmax(EV5)); ER5 = float((Vs.max(0) - Vs[a5]) @ wn5)
                state = 'ADVISE_AFTER_EVIDENCE' if ER5 <= tau else 'ESCALATE'
            rows.append(dict(y=c['y'], das=c['das'], h_true=c['h_true'], reported=reported, sensor=sensor, eo=eo,
                             reg1=reg(a1), reg2=reg(a2), reg3=reg(a3), reg4=reg(a4), reg5=reg(a5), a3=a3, a4=a4, a5=a5, abest=int(np.argmax(Vt)),
                             state=state, ER4=ER4, ER5=ER5, queries=queries, visits=visits, conflict=conflict,
                             y1=c['Ytrue'][a1], y2=c['Ytrue'][a2], y3=c['Ytrue'][a3], y4=c['Ytrue'][a4], y5=c['Ytrue'][a5],
                             w1=AMT[a1], w2=AMT[a2], w3=AMT[a3], w4=AMT[a4], w5=AMT[a5],
                             e3=fasw3 - c['fasw_true'], e4=fasw4 - c['fasw_true'], nW=nW))
    return pd.DataFrame(rows)


def summarise(df, lam):
    out = {}
    names = {1: 'C1 Conventional scheduling', 2: 'C2 Knowledge-grounded AI (proxy)', 3: 'C3 Fixed APSIM-type pipeline',
             4: 'C4 SciMAI without Decision Assurance', 5: 'C5 SciMAI with Decision Assurance'}
    rel5 = df.state != 'ESCALATE'
    for i in range(1, 6):
        r = df[f'reg{i}']; m = rel5 if i == 5 else np.ones(len(df), bool)
        out[names[i]] = dict(coverage=float(m.mean()), mean_regret=float(r[m].mean()), p90=float(r[m].quantile(.9)),
                             unsupported_pct_of_all=float(((r > DELTA) & m).mean() * 100),
                             water_mm=float(df[f'w{i}'][m].mean()), yield_kg=float(df[f'y{i}'][m].mean()),
                             net_rupees_loss=float(r[m].mean() * 24.25))
    out['C5_escalated_pct'] = float((~rel5).mean() * 100)
    out['C5_after_evidence_pct'] = float((df.state == 'ADVISE_AFTER_EVIDENCE').mean() * 100)
    out['queries_per_decision'] = float(df.queries.mean()); out['visits_per_decision_C5'] = float(df.visits.mean())
    out['conflict_pct'] = float(df.conflict.mean() * 100)
    out['rmse_fasw_C3'] = float(np.sqrt((df.e3 ** 2).mean())); out['rmse_fasw_C4'] = float(np.sqrt((df.e4 ** 2).mean()))
    out['sims_per_decision'] = dict(C3=int(df.nW.iloc[0] * 5), C4=int(df.nW.iloc[0] * NS * 3 * 5))
    out['n_decisions'] = len(df)
    out['best_action_share'] = df.abest.value_counts(normalize=True).sort_index().round(3).to_dict()
    # by evidence condition: C3 vs C4 regret
    out['by_sensor'] = df.groupby('sensor')[['reg3', 'reg4', 'reg5']].mean().round(1).to_dict()
    out['by_history'] = df.groupby('h_true')[['reg3', 'reg4']].mean().round(1).to_dict()
    out['by_reported'] = df.groupby('reported')[['reg3', 'reg4']].mean().round(1).to_dict()
    return out


if __name__ == '__main__':
    res = {}
    for lam in (8.0, 12.0, 15.0):
        df = evaluate(lam=lam)
        res[f'lambda_{lam:g}'] = summarise(df, lam)
        if lam == 12.0:
            df.to_csv('trial_decisions.csv', index=False)
            # tau sweep for coverage-risk
            sw = []
            for tau in (2, 5, 10, 20, 40, 1e9):
                d2 = evaluate(lam=lam, tau=tau)
                rel = d2.state != 'ESCALATE'
                sw.append(dict(tau=tau, coverage=float(rel.mean()), mean_regret=float(d2.reg5[rel].mean()),
                               unsupported_pct=float(((d2.reg5 > DELTA) & rel).mean() * 100), visits=float(d2.visits.mean())))
            res['tau_sweep_lambda12'] = sw
    json.dump(res, open('trial_summary.json', 'w'), indent=1, default=float)
    print(json.dumps(res['lambda_12'], indent=1, default=float))
    for l in ('lambda_8', 'lambda_15'):
        print(l, {k: (round(v['mean_regret'], 1), round(v['unsupported_pct_of_all'], 1), round(v['coverage'], 3)) for k, v in res[l].items() if isinstance(v, dict) and 'mean_regret' in v})
    print(res['tau_sweep_lambda12'])
