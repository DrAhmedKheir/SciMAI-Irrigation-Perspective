"""APSIM template v1.1.0-POC (AGP_FAST, 60 mm pre-sowing irrigation, clock to 31 May 2026): reference run of 13 Dec 2026,
APSIM NG 2026.7.8066.0. Independent re-evaluation of the acceptance checks, decision quantities and research experiments.
Usage (run from results/): python ../code/apsim_v11_checks.py [path/to/APSIM_Wheat_SehorEx_v1.1_REFERENCE.db]
Outputs: apsim_v11.json, apsim_v11_poc_daily.csv, apsim_v11_longterm_season.csv"""
import sqlite3, sys, json
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
db = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / 'data' / 'apsim' / 'v1.1' / 'APSIM_Wheat_SehorEx_v1.1_REFERENCE.db')
c = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
POC, LT = 'Sehore_Wheat_Irrigation_POC', 'Sehore_Wheat_IrrigationStrategies_LongTerm'
GXS, NIT = 'Sehore_Wheat_Genotype_x_SowingDate', 'Sehore_Wheat_Nitrogen_RateTiming'
SOW, DEC = pd.Timestamp('2025-11-20'), pd.Timestamp('2026-01-20')
TH = np.array([150, 150, 300, 300, 300, 300, 300])
SC = ['S0', 'S1', 'S2', 'S3', 'S4', 'S5']; AMT = dict(S0=0, S1=20, S2=30, S3=40, S4=30, S5=30)

d = pd.read_sql('select * from Report_Daily', c); d['date'] = pd.to_datetime(d['Clock.Today'])
s = pd.read_sql('select * from Report_Season', c)
msg = pd.read_sql('select MessageType, count(*) n from _Messages group by MessageType', c)
out = {'apsim_build': '2026.7.8066.0', 'template': 'v1.1.0-POC', 'cultivar': 'AGP_FAST'}
out['messages_by_type'] = {int(r.MessageType): int(r.n) for r in msg.itertuples()}   # 0 error, 1 warning, 2 information, 3 diagnostic
out['terminated_normally'] = int(pd.read_sql("select count(*) n from _Messages where Message like 'Simulation terminated normally%'", c).n[0])

# ---- POC ----
p = d[d.Experiment == POC].copy(); ps = s[s.Experiment == POC].set_index('ScenarioId').loc[SC]
out['poc_season_rows'] = len(ps); out['poc_daily_rows'] = len(p)
poc, pre, clos = {}, [], []
for sid in SC:
    g = p[p.ScenarioId == sid].sort_values('date').reset_index(drop=True)
    sw = (g[[f'SW({i})' for i in range(1, 8)]].values * TH).sum(1)
    i0 = g.index[g.date == SOW][0]; iH = g.index[g.date == pd.Timestamp(ps.loc[sid, 'HarvestDate'][:10])][0]
    sub = g.iloc[i0 + 1:iH + 1]
    closure = (sub.Rain + sub.Irrigation).sum() - (sub.Runoff + sub.Drainage + sub.Transpiration + sub.SoilEvaporation).sum() - (sw[iH] - sw[i0])
    clos.append(abs(closure))
    pre.append(g[g.date < DEC].select_dtypes('number').drop(columns=['CheckpointID', 'SimulationID']).values.astype(float))
    cr = g[g.LAI > 0]; post = cr[cr.date > DEC]
    r = ps.loc[sid]
    poc[sid] = dict(amount=AMT[sid], date=str(r.ScenarioIrrigationDate)[:10], yield_=float(r.Yield), biomass=float(r.Biomass),
                    season_et=float(r.SeasonET), wp_et=float(r.WP_ET_kg_m3), harvest=str(r.HarvestDate)[:10], das=int(r.DAS_Harvest),
                    fasw_0121=float(g.loc[g.date == DEC + pd.Timedelta(days=1), 'FASW_RootZone'].iloc[0]),
                    flower_das=int(g[g.Zadok >= 65].DAS.iloc[0]), z87_das=int(g[g.Zadok >= 87].DAS.iloc[0]),
                    fw_post=float(post.Fw_WaterStress.mean()), fn_post=float(post.Fn_NStress.mean()),
                    irr_applied_scenario=float(g.ScenarioIrrigation.sum()), closure_mm=float(closure))
out['poc'] = poc
out['max_abs_closure_mm'] = float(max(clos))
out['identical_before_decision'] = bool(all(np.allclose(pre[0], x, equal_nan=True) for x in pre[1:]))
out['fasw_range'] = [float(p.FASW_RootZone.min()), float(p.FASW_RootZone.max())]
out['fw_range'] = [float(p.Fw_WaterStress.min()), float(p.Fw_WaterStress.max())]
fa = [poc[k]['fasw_0121'] for k in ['S0', 'S1', 'S2', 'S3']]; out['fasw_monotonic_S0_S3'] = bool(np.all(np.diff(fa) > 0))
y = {k: poc[k]['yield_'] for k in SC}
inc = {'S1-S0': (y['S1'] - y['S0']) / 20, 'S2-S1': (y['S2'] - y['S1']) / 10, 'S3-S2': (y['S3'] - y['S2']) / 10}
out['marginal_kg_per_mm'] = inc; out['avg_response_0_40'] = (y['S3'] - y['S0']) / 40
out['timing_spread_30mm'] = max(y['S2'], y['S4'], y['S5']) - min(y['S2'], y['S4'], y['S5'])
out['breakeven_irrigate_any'] = max(inc.values())          # above this water price APSIM prefers S0
p.to_csv('apsim_v11_poc_daily.csv', index=False)

# ---- long-term strategies ----
lt = s[s.Experiment == LT].copy(); lt['yr'] = pd.to_datetime(lt.SowDate).dt.year
lt.to_csv('apsim_v11_longterm_season.csv', index=False)
py = lt.pivot_table(index='yr', columns='Strategy', values='Yield')
pi = lt.pivot_table(index='yr', columns='Strategy', values='InCropIrrigation')
pp = lt.pivot_table(index='yr', columns='Strategy', values='PreSowingIrrigation')
out['lt'] = {k: dict(mean=float(py[k].mean()), sd=float(py[k].std()), irr_incrop=float(pi[k].mean()), presow=float(pp[k].mean()),
                     das_median=float(lt[lt.Strategy == k].DAS_Harvest.median()), das_max=int(lt[lt.Strategy == k].DAS_Harvest.max()))
             for k in py.columns}
out['fasw50_ge_rec6_frac'] = float((py.Auto_FASW50 >= py.Recommended_6).mean())
out['fasw50_minus_rec6_mean'] = float((py.Auto_FASW50 - py.Recommended_6).mean())
out['fasw50_water_saving_frac'] = float(1 - pi.Auto_FASW50.mean() / pi.Recommended_6.mean())
out['ordering_frac'] = float(np.mean((py.Rainfed < py.CRI_only) & (py.CRI_only < py.Limited_3) & (py.Limited_3 <= py.Recommended_6)))
irr = py.drop(columns='Rainfed')
out['irrigated_min_yield'] = float(irr.min().min())
out['rainfed_fail_lt500'] = int((py.Rainfed < 500).sum())
rf = lt[lt.Strategy == 'Rainfed'].set_index('yr')
out['rainfed_out_of_season'] = [int(k) for k in rf.index[rf.DAS_Harvest > 180]]
out['rainfed_above_all_irrigated'] = [int(k) for k in py.index[py.Rainfed > irr.max(axis=1)]]
out['season_et_below150'] = {k: int(v) for k, v in lt[lt.SeasonET < 150].Strategy.value_counts().items()}

# ---- G x S and N ----
g = s[s.Experiment == GXS].groupby(['Cultivar', 'SowingDate'])
out['gxs'] = [dict(Cultivar=a, SowingDate=b, Y=float(x.Yield.mean()), DAS=float(x.DAS_Harvest.mean()), n=int(len(x))) for (a, b), x in g]
g = s[s.Experiment == NIT].groupby('Nitrogen')
out['nitrogen'] = [dict(Nitrogen=a, Y=float(x.Yield.mean()), prot=float(x.GrainProtein.mean()), n=int(len(x))) for a, x in g]
json.dump(out, open('apsim_v11.json', 'w'), indent=1)
print(json.dumps({k: out[k] for k in ['poc_season_rows', 'poc_daily_rows', 'max_abs_closure_mm', 'identical_before_decision', 'fasw_monotonic_S0_S3',
                                      'marginal_kg_per_mm', 'avg_response_0_40', 'timing_spread_30mm', 'fasw50_ge_rec6_frac', 'fasw50_water_saving_frac',
                                      'ordering_frac', 'rainfed_fail_lt500', 'rainfed_out_of_season', 'rainfed_above_all_irrigated', 'season_et_below150',
                                      'messages_by_type', 'terminated_normally']}, indent=1))
