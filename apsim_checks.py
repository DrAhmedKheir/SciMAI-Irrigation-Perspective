"""Reads the APSIM Next Generation output database and evaluates the acceptance criteria
(data/inputs/acceptance_criteria.csv). Produces the APSIM evidence used in Fig. 3 and
Supplementary Tables 1-4.

Usage (run from results/):  python ../code/apsim_checks.py [path/to/APSIM_Wheat_SehorEx.db]
Default database: data/apsim/v1.0/APSIM_Wheat_SehorEx.db (template v1.0, 6 Dec 2026)

Outputs: apsim_checks.json, apsim_poc_daily.csv, apsim_longterm_season.csv, apsim_longterm_yield.csv
"""
import sqlite3, sys, json
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
db = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / 'data' / 'apsim' / 'v1.0' / 'APSIM_Wheat_SehorEx.db')
c = sqlite3.connect(f'file:{db}?mode=ro', uri=True)

POC = 'Sehore_Wheat_Irrigation_POC'
LT = 'Sehore_Wheat_IrrigationStrategies_LongTerm'
GXS = 'Sehore_Wheat_Genotype_x_SowingDate'
NIT = 'Sehore_Wheat_Nitrogen_RateTiming'
SOW, DECISION = pd.Timestamp('2025-11-20'), pd.Timestamp('2026-01-20')
TH = np.array([150, 150, 300, 300, 300, 300, 300])          # layer thickness (mm)

d = pd.read_sql('select * from Report_Daily', c); d['date'] = pd.to_datetime(d['Clock.Today'])
s = pd.read_sql('select * from Report_Season', c)
num = lambda df: df.select_dtypes('number')

out = {}
# ---- technical sanity checks (acceptance_criteria.csv, "Sanity") ----
out['nan_daily'] = int(np.isnan(num(d).values).sum())
out['nan_season'] = int(np.isnan(num(s).drop(columns=[x for x in ['Cultivar', 'SowingDate'] if x in num(s)]).values).sum())
out['fasw_range'] = [float(d.FASW_RootZone.min()), float(d.FASW_RootZone.max())]
out['fw_range'] = [float(d.Fw_WaterStress.min()), float(d.Fw_WaterStress.max())]
out['yield_range'] = [float(s.Yield.min()), float(s.Yield.max())]
out['seasonET_range'] = [float(s.SeasonET.min()), float(s.SeasonET.max())]
out['seasonET_below150'] = int((s.SeasonET < 150).sum())
out['n_season_rows'] = len(s)
out['poc_season_rows'] = int((s.Experiment == POC).sum())        # blocking test expects 6 (S0-S5)

# ---- proof-of-concept experiment: S0-S5 for the reference request ----
p = d[d.Experiment == POC].copy()
poc, pre = {}, []
for sid, g in p.groupby('Scenario'):
    g = g.sort_values('date').reset_index(drop=True)
    sw = (g[[f'SW({i})' for i in range(1, 8)]].values * TH).sum(1)
    i0 = g.index[g.date == SOW][0]; sub = g.iloc[i0 + 1:]
    closure = (sub.Rain + sub.Irrigation).sum() - (sub.Runoff + sub.Drainage + sub.Transpiration + sub.SoilEvaporation).sum() - (sw[-1] - sw[i0])
    sc = g[g.ScenarioIrrigation > 0]
    before = g[g.date < DECISION]
    pre.append(num(before).drop(columns=['CheckpointID', 'SimulationID']).values)
    poc[sid] = dict(closure_mm=float(closure),
                    scen_dates=[str(x.date()) for x in sc.date], scen_amt=[float(x) for x in sc.ScenarioIrrigation],
                    fasw_0121=float(g.loc[g.date == DECISION + pd.Timedelta(days=1), 'FASW_RootZone'].iloc[0]),
                    fasw_0120=float(g.loc[g.date == DECISION, 'FASW_RootZone'].iloc[0]),
                    grain_end=float(g.GrainWt.iloc[-1]), biomass_end=float(g.Biomass.iloc[-1]), et_end=float(g.CumulativeET.iloc[-1]),
                    zadok_end=float(g.Zadok.iloc[-1]), das_end=int(g.DAS.iloc[-1]),
                    flower_das=int(g[g.Zadok >= 65].DAS.iloc[0]), zadok87_das=int(g[g.Zadok >= 87].DAS.iloc[0]),
                    meanFw=float(g[g.LAI > 0].Fw_WaterStress.mean()), minFw=float(g.Fw_WaterStress.min()))
out['poc'] = poc
out['identical_before_date'] = bool(all(np.allclose(pre[0], x, equal_nan=True) for x in pre[1:]))
fa = [poc[k]['fasw_0121'] for k in ['S0', 'S1', 'S2', 'S3']]
out['monotonic_S0_S3'] = bool(np.all(np.diff(fa) > 0))
out['max_abs_closure_mm'] = float(max(abs(v['closure_mm']) for v in poc.values()))
p.to_csv('apsim_poc_daily.csv', index=False)

# ---- long-term irrigation strategies, 36 seasons ----
lt = s[s.Experiment == LT].copy(); lt['yr'] = pd.to_datetime(lt.SowDate).dt.year
lt.to_csv('apsim_longterm_season.csv', index=False)
py = lt.pivot_table(index='yr', columns='Strategy', values='Yield')
py.to_csv('apsim_longterm_yield.csv')
out['lt_mean'] = {k: round(float(v), 1) for k, v in py.mean().items()}
out['lt_median'] = {k: round(float(v), 1) for k, v in py.median().items()}
out['ordering_frac'] = float(np.mean((py.Rainfed < py.CRI_only) & (py.CRI_only < py.Limited_3) & (py.Limited_3 <= py.Recommended_6)))
fail = (py < 10).all(axis=1)
out['failure_seasons_all_strategies'] = [int(y) for y in py.index[fail]]
out['rec6_lt10'] = int((py.Recommended_6 < 10).sum())
out['rec6_mean_excl_fail'] = float(py.Recommended_6[~fail].mean())
out['das_harvest'] = {k: float(v) for k, v in lt.groupby('Strategy').DAS_Harvest.median().items()}
out['das_harvest_range'] = [int(lt.DAS_Harvest.min()), int(lt.DAS_Harvest.max())]
hd = pd.to_datetime(lt.HarvestDate)
out['harvest_after_may1_frac'] = float(np.mean((hd.dt.month > 5) | ((hd.dt.month == 5) & (hd.dt.day > 1)) | (hd.dt.year > pd.to_datetime(lt.SowDate).dt.year + 1)))

# ---- cultivar x sowing date (means over seasons), nitrogen rate and timing ----
g = s[s.Experiment == GXS].groupby(['Cultivar', 'SowingDate'])
out['gxs'] = [dict(Cultivar=a, SowingDate=b, Y=round(float(x.Yield.mean())), DAS=float(round(x.DAS_Harvest.median())), n=int(len(x))) for (a, b), x in g]
g = s[s.Experiment == NIT].groupby('Nitrogen')
out['nitrogen'] = [dict(Nitrogen=a, Y=round(float(x.Yield.mean()), 1), prot=round(float(x.GrainProtein.mean()), 1), n=int(len(x))) for a, x in g]

# ---- run log ----
m = pd.read_sql('select MessageType, count(*) n from _Messages group by MessageType', c)
out['msg_types'] = m.to_dict('records')
out['terminated_normally'] = int(pd.read_sql("select count(*) n from _Messages where Message like 'Simulation terminated normally%'", c).n[0])

json.dump(out, open('apsim_checks.json', 'w'), indent=1)
print(json.dumps({k: out[k] for k in ['poc_season_rows', 'fasw_range', 'seasonET_below150', 'identical_before_date',
                                      'monotonic_S0_S3', 'max_abs_closure_mm', 'lt_mean', 'ordering_frac',
                                      'failure_seasons_all_strategies', 'terminated_normally']}, indent=1))
