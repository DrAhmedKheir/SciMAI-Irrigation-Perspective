"""Stand-in model run on the APSIM v1.1 management (60 mm palewa on 15 Nov 2025, sowing 20 Nov, 60 mm at CRI and tillering),
observed 2025-26 weather, plot SH-1, for S0-S5. Like-for-like comparison with the APSIM v1.1 reference run."""
from common import *
import json
start, wobs = season_window(2025)
isow = (pd.Timestamp('2025-11-20') - start).days; adv = (pd.Timestamp('2026-01-20') - start).days
pal = (pd.Timestamp('2025-11-15') - start).days
hist = [(pd.Timestamp('2025-12-11') - start).days, (pd.Timestamp('2026-01-01') - start).days]
EV = {'S0': [], 'S1': [(0, 20)], 'S2': [(0, 30)], 'S3': [(0, 40)], 'S4': [(3, 30)], 'S5': [(5, 30)]}
A = soil_ensemble(SOILS['SH-1'], 1)
out = {}
for palewa in [False, True]:
    for sow_frac in [0.3, 0.6, 0.9]:
        for k, ev in EV.items():
            irr = np.zeros((1, len(wobs)))
            for h in hist: irr[:, h] = 60
            if palewa: irr[:, pal] = 60
            for d, a in ev: irr[:, adv + d] += a
            r = simulate(wobs.rain.values[None], wobs.et0.values[None], wobs.tmean.values[None], A, isow, irr,
                         A['LL'] + 0.5 * (A['DUL'] - A['LL']), record=False, phen=np.array([1.0]), sow_frac=np.array([sow_frac]))
            out[f'{"pal" if palewa else "nopal"}_{sow_frac}_{k}'] = float(r['yield_'][0])
json.dump(out, open('standin_v11.json', 'w'), indent=1)
for key in ['nopal_0.6', 'pal_0.3', 'pal_0.6', 'pal_0.9']:
    y = [out[f'{key}_{k}'] for k in EV]; print(key, [round(v) for v in y], 'S3-S0 per mm', round((y[3]-y[0])/40, 2), 'S1-S0', round((y[1]-y[0])/20,2))
