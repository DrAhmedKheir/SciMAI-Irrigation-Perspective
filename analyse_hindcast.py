from hindcast import *
import pickle, json
cases = pickle.load(open('hindcast.pkl', 'rb'))
rng = np.random.default_rng(3)
DELAYS = [0, 7, 14, 21, 28]
DELTA = 100.0   # kg/ha: realised regret above which released advice counts as 'unsupported'


def metrics(V, w=None):
    n = V.shape[1]
    w = np.ones(n) / n if w is None else w / w.sum()
    EV = V @ w
    b = int(np.argmax(EV))
    ER = (V.max(0) - V[b]) @ w
    pb = ((np.argmax(V, 0) == b) * w).sum()
    return b, ER, pb


PHEN_OBS_SD = 0.03


def evppi(V, x, w, nb=8):
    w = w / w.sum()
    qs = np.quantile(x, np.linspace(0, 1, nb + 1)); idx = np.clip(np.searchsorted(qs, x, side='right') - 1, 0, nb - 1)
    base = (V @ w).max(); tot = 0.0
    for b in range(nb):
        m = idx == b
        if w[m].sum() > 0:
            tot += w[m].sum() * ((V[:, m] @ w[m]) / w[m].sum()).max()
    return max(tot - base, 0.0)


rows = []
for c in cases:
    tr = c['truth']; best_true = tr.max()
    reg = lambda a: best_true - tr[a]
    nxt = min([s for s in (63, 84, 105) if s >= c['das']])
    a_cal = int(np.argmin([abs(nxt - c['das'] - d) for d in DELAYS]))
    k = rng.integers(c['Vfc'].shape[1])
    a_det = int(np.argmax(c['Vfc'][:, k]))
    b_clim, ER_clim, pb_clim = metrics(c['Vclim'])
    V = c['Vfc']; n = V.shape[1]; w0 = np.ones(n)
    b_fc, ER_fc, pb_fc = metrics(V)
    # candidate evidence
    obsS = c['fasw_true'] + rng.normal(0, SENSOR_SD)
    obsP = c['phen_true'] + rng.normal(0, PHEN_OBS_SD)
    LS = np.exp(-0.5 * ((c['fasw_mem'] - obsS) / SENSOR_SD) ** 2) + 1e-12
    LP = np.exp(-0.5 * ((c['phen_mem'] - obsP) / PHEN_OBS_SD) ** 2) + 1e-12
    vS = evppi(V, c['fasw_mem'], w0); vP = evppi(V, c['phen_mem'], w0)
    first = 'S' if vS >= vP else 'P'
    w1 = LS if first == 'S' else LP
    b1, ER1, pb1 = metrics(V, w1)
    w2 = LS * LP
    b2, ER2, pb2 = metrics(V, w2)
    bS, ERS, _ = metrics(V, LS); bP, ERP, _ = metrics(V, LP)
    rows.append(dict(y=c['y'], das=c['das'], rain21=c['rain_next21'], stakes=float(tr.max() - tr.min()),
                     reg_now=reg(0), reg_cal=reg(a_cal), reg_det=reg(a_det), reg_clim=reg(b_clim), reg_fc=reg(b_fc),
                     reg_1=reg(b1), reg_2=reg(b2), reg_S=reg(bS), reg_P=reg(bP),
                     ER_clim=ER_clim, ER_fc=ER_fc, ER_1=ER1, ER_2=ER2, ER_S=ERS, ER_P=ERP, pb_fc=pb_fc,
                     evppi_S=vS, evppi_P=vP, first=first, a_fc=b_fc, a_true=int(np.argmax(tr)), ymax=best_true,
                     evpi=float((V.max(0)).mean() - V.mean(1).max())))
df = pd.DataFrame(rows)
df.to_csv('hindcast_cases.csv', index=False)

# ---- policy comparison (all released)
pol = {'Irrigate now (fixed)': 'reg_now', 'Calendar (critical stage)': 'reg_cal', 'Single deterministic run': 'reg_det',
       'Ensemble, climatology': 'reg_clim', 'Ensemble + 7-day forecast': 'reg_fc'}
summary = {}
for k, col in pol.items():
    r = df[col]
    summary[k] = dict(coverage=1.0, mean_regret=float(r.mean()), p90=float(r.quantile(.9)), unsupported=float((r > DELTA).mean()))

# ---- Decision Assurance with active evidence acquisition
def da_policy(tau):
    rel1 = df.ER_fc <= tau                        # release directly
    rel2 = (~rel1) & (df.ER_1 <= tau)             # release after first (highest-VOI) evidence
    rel3 = (~rel1) & (~rel2) & (df.ER_2 <= tau)   # release after second evidence
    esc = ~(rel1 | rel2 | rel3)                    # escalate to expert review
    reg = np.where(rel1, df.reg_fc, np.where(rel2, df.reg_1, np.where(rel3, df.reg_2, np.nan)))
    released = ~esc
    return dict(tau=tau, coverage=float(released.mean()), direct=float(rel1.mean()), after_acq=float((rel2|rel3).mean()), acquisitions_per_case=float((rel2.sum()+2*rel3.sum()+2*esc.sum())/len(df)),
                escalated=float(esc.mean()), mean_regret=float(np.nanmean(reg)), p90=float(np.nanpercentile(reg, 90)),
                unsupported=float((reg > DELTA).sum() / len(df)), unsupported_of_released=float((reg[released] > DELTA).mean()))

def da_noacq(tau):
    rel = df.ER_fc <= tau
    reg = df.reg_fc[rel]
    return dict(tau=tau, coverage=float(rel.mean()), mean_regret=float(reg.mean()) if len(reg) else np.nan,
                unsupported=float((reg > DELTA).sum() / len(df)))

taus = [2, 5, 10, 15, 20, 30, 40, 60, 1e9]
summary['DA_with_acquisition'] = [da_policy(t) for t in taus]
summary['DA_no_acquisition'] = [da_noacq(t) for t in taus]

# ---- risk-coverage curves
def rc_curve(score, regret):
    o = np.argsort(score.values)
    r = regret.values[o]
    cov = np.arange(1, len(r) + 1) / len(r)
    return cov, np.cumsum(r) / np.arange(1, len(r) + 1)
curves = {}
curves['DA ranking (expected regret)'] = rc_curve(df.ER_fc, df.reg_fc)
curves['DA ranking after evidence acquisition'] = rc_curve(df.ER_2, df.reg_2)
curves['Oracle'] = rc_curve(df.reg_fc, df.reg_fc)
rr = []
for i in range(200):
    rr.append(rc_curve(pd.Series(rng.permutation(len(df))), df.reg_fc)[1])
curves['Random abstention'] = (curves['Oracle'][0], np.mean(rr, 0))
pickle.dump(dict(df=df, curves=curves, summary=summary), open('hindcast_analysis.pkl', 'wb'))

# correlation between assurance score and realised regret
from scipy.stats import spearmanr
summary['spearman_ER_vs_regret'] = float(spearmanr(df.ER_fc, df.reg_fc).correlation)
summary['n_cases'] = len(df)
summary['stakes_median'] = float(df.stakes.median()); summary['stakes_p90'] = float(df.stakes.quantile(.9))
summary['mean_ER_fc'] = float(df.ER_fc.mean()); summary['mean_ER_S'] = float(df.ER_S.mean()); summary['mean_ER_P'] = float(df.ER_P.mean()); summary['mean_ER_2'] = float(df.ER_2.mean())
summary['mean_reg_S'] = float(df.reg_S.mean()); summary['mean_reg_P'] = float(df.reg_P.mean()); summary['mean_reg_2'] = float(df.reg_2.mean())
summary['first_choice_S_frac'] = float((df['first'] == 'S').mean())
summary['evppi_S_mean'] = float(df.evppi_S.mean()); summary['evppi_P_mean'] = float(df.evppi_P.mean()); summary['evpi_mean'] = float(df.evpi.mean())
for col in ['reg_S','reg_P','reg_2']:
    summary['unsupported_'+col] = float((df[col] > DELTA).mean())
summary['by_das'] = df.groupby('das')[['stakes', 'reg_now', 'reg_cal', 'reg_det', 'reg_fc', 'ER_fc', 'evppi_S', 'evppi_P']].mean().round(1).to_dict()
json.dump(summary, open('hindcast_summary.json', 'w'), indent=1, default=float)
print(json.dumps({k: v for k, v in summary.items()}, indent=1, default=float)[:6000])

# ================= structural-error experiment (truth from a structurally different model) =================
srows = []
rng2 = np.random.default_rng(11)
for c in cases:
    tr = c['truth_struct']; bt = tr.max()
    V = c['Vfc']; n = V.shape[1]
    b, ER, _ = metrics(V)
    obsS = c['fasw_true_struct'] + rng2.normal(0, SENSOR_SD)
    mu, sd = c['fasw_mem'].mean(), np.sqrt(c['fasw_mem'].var() + SENSOR_SD ** 2)
    z = (obsS - mu) / sd
    LS = np.exp(-0.5 * ((c['fasw_mem'] - obsS) / SENSOR_SD) ** 2) + 1e-12
    ess = LS.sum() ** 2 / (LS ** 2).sum()
    bS, ERS, _ = metrics(V, LS)
    # nominal-model truth realised regret for comparison
    srows.append(dict(y=c['y'], das=c['das'], reg=bt - tr[b], regS=bt - tr[bS], ER=ER, ERS=ERS, z=z, ess=ess,
                      reg_nom=c['truth'].max() - c['truth'][b]))
sd_ = pd.DataFrame(srows)
sd_.to_csv('hindcast_struct.csv', index=False)
S = {}
S['always_release'] = dict(coverage=1.0, mean_regret=float(sd_.reg.mean()), unsupported=float((sd_.reg > DELTA).mean()),
                           p90=float(sd_.reg.quantile(.9)))
for tau in (5, 10):
    rel = sd_.ER <= tau
    S[f'DA_ER_tau{tau}'] = dict(coverage=float(rel.mean()), mean_regret=float(sd_.reg[rel].mean()),
                                unsupported=float(((sd_.reg > DELTA) & rel).mean()))
    for zt in (2.0, 2.5, 3.0):
        cons = (np.abs(sd_.z) <= zt) & (sd_.ess > 20)
        rel2 = cons & (np.minimum(sd_.ER, sd_.ERS) <= tau)
        regx = np.where(sd_.ER <= tau, sd_.reg, sd_.regS)
        S[f'DA_ER_tau{tau}_consistency_z{zt}'] = dict(coverage=float(rel2.mean()), mean_regret=float(regx[rel2].mean()),
                                                     unsupported=float(((regx > DELTA) & rel2).mean()),
                                                     escalated_inconsistent=float((~cons).mean()))
S['mean_abs_z_struct'] = float(sd_.z.abs().mean())
S['frac_inconsistent_z2'] = float((sd_.z.abs() > 2).mean())
S['mean_regret_nominal_truth'] = float(sd_.reg_nom.mean())
S['ER_underestimate_ratio'] = float(sd_.reg.mean() / max(sd_.ER.mean(), 1e-9))
json.dump(S, open('hindcast_struct_summary.json', 'w'), indent=1)
print(json.dumps(S, indent=1))
