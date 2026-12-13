"""Fig. 3: APSIM NG runs for the Sehore test field, template v1.0 (6 Dec 2026) and v1.1 (13 Dec 2026), compared with the stand-in model.
Inputs (in the working directory): apsim_v11.json, apsim_v11_poc_daily.csv, apsim_v11_longterm_season.csv, apsim_poc_daily.csv (v1.0),
apsim_checks.json (v1.0), standin_v11.json, cultivar_screening_Sehore_2000_2026.csv"""
from figstyle import *
import json, numpy as np, pandas as pd
from pathlib import Path
DATA = Path(__file__).resolve().parents[1] / 'data' / 'apsim' / 'v1.1'
B = json.load(open('apsim_v11.json')); A0 = json.load(open('apsim_checks.json')); SI = json.load(open('standin_v11.json'))
cs_path = 'cultivar_screening_Sehore_2000_2026.csv'
cs = pd.read_csv(cs_path if Path(cs_path).exists() else DATA / cs_path)
d1 = pd.read_csv('apsim_v11_poc_daily.csv'); d1['date'] = pd.to_datetime(d1['Clock.Today'])
d0 = pd.read_csv('apsim_poc_daily.csv'); d0['date'] = pd.to_datetime(d0['Clock.Today'])
lt = pd.read_csv('apsim_v11_longterm_season.csv')
SC = ['S0', 'S1', 'S2', 'S3', 'S4', 'S5']
GREY = '#8a8a8a'

fig = plt.figure(figsize=(W2, 128 * MM))
gs = fig.add_gridspec(2, 3, left=0.075, right=0.985, top=0.94, bottom=0.095, wspace=0.45, hspace=0.62)

# a cultivar screening
ax = fig.add_subplot(gs[0, 0])
ax.axvspan(115, 125, color='#e3efe8', zorder=0)
ax.text(120, 4.95, 'expected', ha='center', va='top', fontsize=5.3, color='#2d6b4f')
on = cs[cs.mean_DAS_maturity < 175]
ax.errorbar(on.mean_DAS_maturity, on.mean_yield_kg_ha / 1000, yerr=on.sd_yield / 1000, fmt='o', ms=2.6, color=GREY, ecolor='#cfcfcf', elinewidth=0.6, capsize=0, zorder=2)
for nm, col, dx, dy, ha in [('AGP_FAST', PAL[2], 3, 0.32, 'left'), ('Hartog', WARN, 2, -0.62, 'left'), ('Janz', GREY, 2, 0.28, 'left')]:
    r = cs[cs.CultivarSown == nm].iloc[0]
    ax.plot(r.mean_DAS_maturity, r.mean_yield_kg_ha / 1000, 'o', ms=4.2, color=col, zorder=3)
    lab = {'AGP_FAST': 'AGP_FAST (v1.1)', 'Hartog': 'Hartog (v1.0)', 'Janz': 'Janz'}[nm]
    ax.text(r.mean_DAS_maturity + dx, r.mean_yield_kg_ha / 1000 + dy, lab, fontsize=5.6, color=col if nm != 'Janz' else INK2, ha=ha)
dk = cs[cs.CultivarSown == 'Dekan'].iloc[0]
ax.text(173, 0.35, f'Dekan: {dk.mean_DAS_maturity:.0f} d →', fontsize=5.2, color=INK2, ha='right')
ax.set_xlim(112, 175); ax.set_ylim(0, 5.0)
ax.set_xlabel('Days from sowing to maturity'); ax.set_ylabel('Mean grain yield (t ha$^{-1}$)')
ax.text(0.98, 0.98, '14 APSIM library cultivars\n26 seasons, 2000–2026', transform=ax.transAxes, ha='right', va='top', fontsize=5.4, color=INK2)
panel(ax, 'a', x=-0.24, y=1.04)

# b crop development v1.0 vs v1.1, S0
ax = fig.add_subplot(gs[0, 1])
for dd, col, lab in [(d0, WARN, 'v1.0, Hartog'), (d1, PAL[2], 'v1.1, AGP_FAST')]:
    g = dd[(dd.ScenarioId == 'S0') & (dd.date >= '2025-11-15')].sort_values('date')
    if dd is d1:
        g = g[g.date < pd.Timestamp(B['poc']['S0']['harvest'])]
    ax.plot(g.date, g.Zadok, color=col, lw=1.1, label=lab)
    if dd is d1:
        ax.plot([g.date.iloc[-1]], [g.Zadok.iloc[-1]], marker='v', ms=4.5, color=PAL[2])
        ax.annotate('v1.1 harvest\n26 Mar (126 DAS)', xy=(g.date.iloc[-1], g.Zadok.iloc[-1] - 2), xytext=(pd.Timestamp('2026-03-06'), 40), fontsize=5.3, color=PAL[2], ha='left', arrowprops=dict(arrowstyle='-', color=PAL[2], lw=0.5))
ax.axvline(pd.Timestamp('2026-04-30'), color=WARN, lw=0.6, ls=':')
ax.text(pd.Timestamp('2026-04-28'), 4, 'v1.0 clock end\n30 Apr: Zadok\n89.9, no harvest,\nno season report', fontsize=5.2, color=WARN, ha='right')
ax.axhline(65, color=GRID, lw=0.6, zorder=0); ax.text(pd.Timestamp('2025-11-17'), 66, 'anthesis', fontsize=5.2, color=INK2, va='bottom')
ax.set_ylim(0, 112); ax.set_ylabel('Zadoks stage (S0)')
ax.set_xlim(pd.Timestamp('2025-11-15'), pd.Timestamp('2026-05-08'))
ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter('%b'))
ax.legend(fontsize=5.5, loc='upper left', bbox_to_anchor=(0.0, 1.0))
panel(ax, 'b', x=-0.24, y=1.04)

# c FASW v1.1
ax = fig.add_subplot(gs[0, 2])
lab = {'S0': 'S0 none', 'S1': 'S1 20 mm', 'S2': 'S2 30 mm', 'S3': 'S3 40 mm', 'S4': 'S4 30 mm +3 d', 'S5': 'S5 30 mm +5 d'}
for i, s in enumerate(SC):
    g = d1[(d1.ScenarioId == s) & (d1.date >= '2026-01-05') & (d1.date <= '2026-03-26')].sort_values('date')
    ax.plot(g.date, g.FASW_RootZone, color=PAL[i], lw=0.9 if s in ('S4', 'S5') else 1.1, ls='--' if s in ('S4', 'S5') else '-', label=lab[s])
ax.axvline(pd.Timestamp('2026-01-20'), color=INK, lw=0.6)
ax.text(pd.Timestamp('2026-01-21'), 1.01, 'decision', fontsize=5.5, transform=ax.get_xaxis_transform(), va='bottom')
ax.set_ylabel('Root-zone FASW (0–90 cm)'); ax.set_ylim(0, 1.05)
ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter('%d %b'))
ax.set_xticks(pd.to_datetime(['2026-01-10', '2026-02-01', '2026-02-22', '2026-03-15']))
ax.legend(fontsize=5.0, loc='upper right', ncol=1, handlelength=1.8)
panel(ax, 'c', x=-0.24, y=1.04)

# d yield gain vs amount
ax = fig.add_subplot(gs[1, 0])
amt = np.array([0, 20, 30, 40])
ya = np.array([B['poc'][s]['yield_'] for s in SC[:4]])
st = {k: np.array([SI[f'pal_{k}_{s}'] for s in SC[:4]]) for k in ['0.3', '0.6', '0.9']}
ax.fill_between(amt, st['0.3'] - st['0.3'][0], st['0.9'] - st['0.9'][0], color='#e4e4e4', lw=0)
ax.plot(amt, st['0.6'] - st['0.6'][0], color=GREY, lw=1.2, marker='s', ms=2.8, label='stand-in model')
ax.plot(amt, ya - ya[0], color=PAL[0], lw=1.2, marker='o', ms=3, label='APSIM v1.1')
ax.set_xlabel('Irrigation on 20 Jan (mm)'); ax.set_ylabel('Yield gain over no irrigation (kg ha$^{-1}$)')
ax.set_xticks(amt); ax.set_ylim(-20, 800)
ax.legend(fontsize=5.6, loc='upper left')
ax.text(40, 150, f'APSIM: {B["avg_response_0_40"]:.1f} kg mm$^{{-1}}$', fontsize=5.6, color=PAL[0], ha='right')
mS = (st['0.6'][3] - st['0.6'][0]) / 40
ax.text(39, 520, f'stand-in: {mS:.1f} kg mm$^{{-1}}$', fontsize=5.6, color=INK2, ha='right')
panel(ax, 'd', x=-0.24, y=1.04)

# e optimal amount vs price of water
ax = fig.add_subplot(gs[1, 1])
lam = np.linspace(0, 22, 441)
for arr, cl, nm in [(ya, PAL[0], 'APSIM v1.1'), (st['0.6'], GREY, 'stand-in')]:
    best = [amt[np.argmax(arr - l * amt)] for l in lam]
    ax.step(lam, best, where='post', color=cl, lw=1.3, label=nm)
lo = B['breakeven_irrigate_any']; hi = (st['0.6'][3] - st['0.6'][0]) / 40
ax.axvspan(lo, hi, color=PALEW, zorder=0)
ax.text((lo + hi) / 2, 45, 'models disagree on\nwhether to irrigate', ha='center', fontsize=5.5, color=WARN)
ax.axvline(12, color=INK2, lw=0.6, ls=':'); ax.text(12.3, 24, 'price used in\nvirtual trial', fontsize=5.2, color=INK2)
ax.set_xlabel('Price of water (kg grain mm$^{-1}$ ha$^{-1}$)'); ax.set_ylabel('Optimal amount on 20 Jan (mm)')
ax.set_ylim(-3, 56); ax.set_yticks([0, 20, 30, 40]); ax.set_xlim(0, 22)
ax.text(17.0, 41.5, 'stand-in', fontsize=5.6, color=INK2, va='bottom')
ax.text(17.0, 1.5, 'APSIM v1.1', fontsize=5.6, color=PAL[0], va='bottom')
panel(ax, 'e', x=-0.24, y=1.04)

# f long-term strategies
ax = fig.add_subplot(gs[1, 2])
names = {'Rainfed': 'Rainfed', 'CRI_only': 'CRI only', 'Limited_3': '3 irrigations', 'Recommended_6': '6 irrigations\n(calendar)',
         'Auto_FASW70': 'sensor, 70%', 'Auto_FASW50': 'sensor, 50%'}
pos = {'Rainfed': (12, 1.45, 'left'), 'CRI_only': (118, 2.55, 'center'), 'Limited_3': (238, 2.75, 'center'), 'Recommended_6': (455, 2.85, 'right'),
       'Auto_FASW70': (318, 4.95, 'left'), 'Auto_FASW50': (266, 4.95, 'right')}
for i, k in enumerate(['Rainfed', 'CRI_only', 'Limited_3', 'Recommended_6', 'Auto_FASW70', 'Auto_FASW50']):
    r = B['lt'][k]; w = r['irr_incrop'] + r['presow']
    col = PAL[i]
    ax.errorbar(w, r['mean'] / 1000, yerr=r['sd'] / 1000, fmt='o', ms=3.4, color=col, ecolor=col, elinewidth=0.6, alpha=0.95)
    x_, y_, ha_ = pos[k]
    ax.text(x_, y_, names[k], fontsize=5.3, ha=ha_, va='center', color=INK)
ax.set_xlabel('Irrigation incl. pre-sowing (mm)'); ax.set_ylabel('Grain yield, mean ± s.d. (t ha$^{-1}$)')
ax.set_xlim(-20, 460); ax.set_ylim(0, 6.4)
ax.text(0.02, 0.99, f'36 seasons, 1990–2025. Sensor-triggered (50%):\n≥ calendar yield in {B["fasw50_ge_rec6_frac"]*100:.0f}% of seasons with\n'
        f'{B["fasw50_water_saving_frac"]*100:.0f}% less in-crop water', transform=ax.transAxes, fontsize=5.2, color=INK2, va='top')
panel(ax, 'f', x=-0.24, y=1.04)
save(fig, 'Fig3_apsim_runs')
