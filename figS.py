from figstyle import *
from common import *
import json
# S1: plausibility of the stand-in model against the package's interim acceptance criteria
strategies = {'Rainfed': [], 'CRI only': [21], 'Limited_3': [21, 63, 105], 'Recommended_6': [21, 42, 63, 84, 105, 120]}
soil = soil_ensemble(SOILS['SH-1'], 1)
Y = {k: [] for k in strategies}; F = []; M = []; ET = {k: [] for k in strategies}
for y in range(1990, 2025):
    start, w = season_window(y); T = len(w)
    isow = (pd.Timestamp(f'{y}-11-15') - start).days
    for k, das in strategies.items():
        irr = np.zeros((1, T))
        for d in das: irr[:, isow + d] = 60
        r = simulate(w.rain.values[None], w.et0.values[None], w.tmean.values[None], soil, isow, irr,
                     soil['LL'] + 0.5 * (soil['DUL'] - soil['LL']), record=(k == 'Rainfed'))
        Y[k].append(r['yield_'][0]); ET[k].append(r['et'][0])
        if k == 'Rainfed':
            g = r['traj']['gdd'][0]; F.append(np.argmax(g >= CROP['gdd_flower']) - isow); M.append(np.argmax(g >= CROP['gdd_mat']) - isow)
res = {k: dict(mean=float(np.mean(v)), sd=float(np.std(v)), min=float(np.min(v)), max=float(np.max(v)), et=float(np.mean(ET[k]))) for k, v in Y.items()}
a = np.array([Y[k] for k in strategies]); res['ordering_all_seasons'] = float(np.mean(np.all(np.diff(a, axis=0) >= 0, axis=0)))
res['flowering_das'] = [int(min(F)), int(np.median(F)), int(max(F))]; res['maturity_das'] = [int(min(M)), int(np.median(M)), int(max(M))]
json.dump(res, open('calib_summary.json', 'w'), indent=1); print(res)
fig, axs = plt.subplots(1, 2, figsize=(W2, 62 * MM), gridspec_kw=dict(width_ratios=[1.6, 1], wspace=0.35))
fig.subplots_adjust(bottom=0.2, left=0.08, right=0.98)
ax = axs[0]
yrs = np.arange(1990, 2025)
for i, k in enumerate(strategies):
    ax.plot(yrs, np.array(Y[k]) / 1000, color=PAL[i], lw=1.1, marker='o', ms=2.2, label=k)
ax.axhspan(3.5, 6.0, color='#eeeeee', zorder=0)
ax.text(1990.3, 5.85, 'interim plausibility band for Recommended_6 (3.5–6.0 t ha$^{-1}$)', fontsize=5.8, color=INK2, va='top')
ax.set_xlabel('Season (sowing year)'); ax.set_ylabel('Grain yield (t ha$^{-1}$)'); ax.set_ylim(0, 6.3)
ax.legend(fontsize=5.8, ncol=4, loc='lower center', bbox_to_anchor=(0.5, -0.02))
panel(ax, 'a', x=-0.1, y=1.03)
ax = axs[1]
ax.bar(range(4), [res[k]['et'] for k in strategies], color=PAL[:4], width=0.6)
ax.set_xticks(range(4)); ax.set_xticklabels(['Rainfed', 'CRI\nonly', 'Limited\n3', 'Recomm.\n6'], fontsize=6)
ax.set_ylabel('Seasonal ET (mm)')
ax.text(0.02, 0.98, f'flowering {res["flowering_das"][1]} DAS (range {res["flowering_das"][0]}–{res["flowering_das"][2]})\nmaturity {res["maturity_das"][1]} DAS (range {res["maturity_das"][0]}–{res["maturity_das"][2]})',
        transform=ax.transAxes, fontsize=5.8, va='top', color=INK2)
ax.set_ylim(0, 500)
panel(ax, 'b', x=-0.25, y=1.03)
save(fig, 'FigS2_model_plausibility')
plt.close(fig)
# S2: by advisory DAS
H = json.load(open('hindcast_summary.json'))['by_das']
das = sorted(int(k) for k in H['stakes'])
fig, axs = plt.subplots(1, 2, figsize=(W2, 60 * MM), gridspec_kw=dict(wspace=0.35))
fig.subplots_adjust(bottom=0.2, left=0.08, right=0.98)
ax = axs[0]
for i, (k, lab) in enumerate([('reg_now', 'irrigate now'), ('reg_cal', 'calendar'), ('reg_det', 'single run'), ('reg_fc', 'ensemble + forecast')]):
    ax.plot(das, [H[k][str(d)] for d in das], color=PAL[i], marker='o', ms=3, lw=1.1, label=lab)
ax.set_xlabel('Advisory date (days after sowing)'); ax.set_ylabel('Mean realised regret (kg ha$^{-1}$)')
ax.legend(fontsize=5.8); panel(ax, 'a', x=-0.15, y=1.03)
ax = axs[1]
for i, (k, lab) in enumerate([('ER_fc', 'expected regret (EVPI)'), ('evppi_P', 'EVPPI phenology'), ('evppi_S', 'EVPPI soil moisture')]):
    ax.plot(das, [H[k][str(d)] for d in das], color=PAL[[0, 4, 2][i]], marker='o', ms=3, lw=1.1, label=lab)
ax.set_xlabel('Advisory date (days after sowing)'); ax.set_ylabel('kg ha$^{-1}$')
ax.legend(fontsize=5.8); panel(ax, 'b', x=-0.15, y=1.03)
save(fig, 'FigS4_by_advisory_date')
