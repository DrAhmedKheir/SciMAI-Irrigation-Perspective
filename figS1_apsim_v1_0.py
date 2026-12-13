from figstyle import *
import json, numpy as np, pandas as pd
A = json.load(open('apsim_checks.json')); E = json.load(open('exp1_summary.json')); CAL = json.load(open('calib_summary.json'))
d = pd.read_csv('apsim_poc_daily.csv', parse_dates=['date'])
lt = pd.read_csv('apsim_longterm_season.csv', parse_dates=['SowDate', 'HarvestDate'])
p = pd.read_csv('apsim_longterm_yield.csv', index_col=0)
sc = ['S0', 'S1', 'S2', 'S3', 'S4', 'S5']; amt = np.array([0, 20, 30, 40, 30, 30])
fig = plt.figure(figsize=(W2, 125 * MM))
gs = fig.add_gridspec(2, 3, left=0.07, right=0.985, top=0.94, bottom=0.10, wspace=0.48, hspace=0.6, width_ratios=[1.25, 1, 1])
# a FASW daily APSIM
ax = fig.add_subplot(gs[0, 0])
for i, s in enumerate(['S0', 'S1', 'S2', 'S3']):
    g = d[(d.ScenarioId == s) & (d.date >= '2025-11-15')].sort_values('date')
    ax.plot(g.date, g.FASW_RootZone, color=PAL[i], lw=1.0, label={'S0': 'S0 0 mm', 'S1': 'S1 20 mm', 'S2': 'S2 30 mm', 'S3': 'S3 40 mm'}[s])
ax.axvline(pd.Timestamp('2026-01-20'), color=INK, lw=0.6)
ax.text(pd.Timestamp('2026-01-21'), 1.02, 'decision date', fontsize=5.8, transform=ax.get_xaxis_transform(), va='bottom')
ax.axhline(1.05, color=WARN, lw=0.5, ls=':'); ax.text(pd.Timestamp('2025-11-16'), 1.33, 'acceptance\nbound 1.05', fontsize=5.4, color=WARN, ha='left')
ax.set_ylabel('Root-zone FASW (0–90 cm)'); ax.set_ylim(0, 1.6)
ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter('%b'))
ax.legend(fontsize=5.6, loc='upper right', bbox_to_anchor=(1.0, 0.98), ncol=1)
panel(ax, 'a', x=-0.2, y=1.05)
# b grain APSIM vs stand-in
ax = fig.add_subplot(gs[0, 1])
ya = np.array([A['poc'][s]['grain_end'] for s in sc]) / 1000
ys = np.array([E['poc']['truth_yield'][s] for s in sc]) / 1000
x = np.arange(6); w = 0.38
ax.bar(x - w / 2, ya, w, color=PAL[0], label='APSIM NG (Hartog)')
ax.bar(x + w / 2, ys, w, color='#b9b9b9', label='stand-in model')
ax.set_xticks(x); ax.set_xticklabels(['0', '20', '30', '40', '30\n+3 d', '30\n+5 d'], fontsize=6)
ax.set_xlabel('Action on 20 Jan (mm)'); ax.set_ylabel('Grain yield (t ha$^{-1}$)')
ax.set_ylim(0, 4.2); ax.legend(fontsize=5.6, loc='upper left')
mA = (ya[3] - ya[0]) * 1000 / 40; mS = (ys[3] - ys[0]) * 1000 / 40
ax.text(0.98, 0.80, f'response 0→40 mm (kg mm$^{{-1}}$):\nAPSIM {mA:.1f}; stand-in {mS:.1f}', transform=ax.transAxes, ha='right', va='top', fontsize=5.6, color=INK2)
panel(ax, 'b', x=-0.3, y=1.05)
# c value vs water price: optimal action switches
ax = fig.add_subplot(gs[0, 2])
lam = np.linspace(0, 20, 201)
for arr, cl, nm in [(ya * 1000, PAL[0], 'APSIM'), (ys * 1000, '#8a8a8a', 'stand-in')]:
    best = [amt[:4][np.argmax(arr[:4] - l * amt[:4])] for l in lam]
    ax.step(lam, best, where='post', color=cl, lw=1.3, label=nm)
ax.axvspan(mA, mS, color=PALEW, zorder=0)
ax.text((mA + mS) / 2, 44, 'models\ndisagree', ha='center', fontsize=5.6, color=WARN)
ax.set_xlabel('Price of water (kg grain mm$^{-1}$ ha$^{-1}$)'); ax.set_ylabel('Optimal amount on 20 Jan (mm)')
ax.set_ylim(-3, 52); ax.set_yticks([0, 20, 30, 40]); ax.legend(fontsize=5.6, loc='lower left')
panel(ax, 'c', x=-0.3, y=1.05)
# d long-term yields
ax = fig.add_subplot(gs[1, 0])
order = ['Rainfed', 'CRI_only', 'Limited_3', 'Recommended_6']
for i, k in enumerate(order):
    ax.plot(p.index, p[k] / 1000, color=PAL[i], lw=0.9, marker='o', ms=1.8, label=k.replace('_', ' '))
ax.axhspan(3.5, 6.0, color='#eeeeee', zorder=0)
ax.text(1990.5, 3.55, 'plausibility band (Recommended 6)', fontsize=5.4, color=INK2, va='bottom')
for yv in A['failure_seasons_all_strategies']:
    ax.axvline(yv, color=WARN, lw=0.5, ls=':', zorder=0)
ax.set_xlabel('Season (sowing year)'); ax.set_ylabel('APSIM grain yield (t ha$^{-1}$)'); ax.set_ylim(0, 6.2)
ax.legend(fontsize=5.4, ncol=2, loc='upper right', bbox_to_anchor=(1.0, 1.0))
panel(ax, 'd', x=-0.2, y=1.05)
# e phenology
ax = fig.add_subplot(gs[1, 1])
dh = lt[lt.Strategy == 'Recommended_6'].DAS_Harvest.clip(upper=230)
ax.hist(dh, bins=np.arange(100, 235, 5), color=PAL[0], alpha=0.85, label='APSIM harvest (Hartog)')
ax.axvspan(110, 130, color='#e3efe8', zorder=0)
ax.text(120, ax.get_ylim()[1] * 0.92, 'expected\nmaturity', ha='center', fontsize=5.6, va='top')
ax.axvline(CAL['maturity_das'][1], color='#8a8a8a', lw=1.0, ls='--'); ax.text(CAL['maturity_das'][1] - 2, ax.get_ylim()[1] * 0.6, 'stand-in', rotation=90, fontsize=5.4, ha='right', color=INK2)
ax.set_xlabel('Days after sowing to harvest'); ax.set_ylabel('Seasons')
ax.text(0.98, 0.50, f'POC 2025–26: flowering {A["poc"]["S0"]["flower_das"]} DAS\n(expected 60–80); not harvest-ripe\nat clock end ({A["poc"]["S0"]["das_end"]} DAS)', transform=ax.transAxes, ha='right', va='top', fontsize=5.4, color=INK2)
panel(ax, 'e', x=-0.3, y=1.05)
# f acceptance checks
ax = fig.add_subplot(gs[1, 2]); ax.axis('off')
rows = [('30/30 simulations ended normally', 'P'), ('No NaN; water balance closes', 'P'),
        ('Scenario amounts and dates applied', 'P'), ('FASW day after: S0 < S1 < S2 < S3', 'P'),
        ('Report_Season POC rows: 0 of 6\n(harvest after clock end)', 'F'), ('FASW ≤ 1.05 (maximum 1.55)', 'F'),
        ('Rec. 6 yield 3.5–6.0 t ha$^{-1}$ (1.71)', 'F'), ('Ordering in most seasons (67%)', 'W'),
        ('Flowering 60–80, maturity 110–130\nDAS (found 91 and 158)', 'F'), ('Inputs validated (data status)', 'F')]
colmap = {'P': '#d9efe6', 'F': '#f9d9d2', 'W': '#fdf0cf'}; mk = {'P': '✓', 'F': '✗', 'W': '◐'}
ax.text(0.0, 1.03, 'Acceptance checks on the APSIM run', fontsize=6.4, fontweight='bold', transform=ax.transAxes)
y = 0.95
for t, st in rows:
    h = 0.075 if '\n' not in t else 0.115
    ax.add_patch(plt.Rectangle((0, y - h), 0.07, h - 0.01, color=colmap[st], transform=ax.transAxes, clip_on=False))
    ax.text(0.035, y - h / 2 - 0.005, mk[st], fontsize=7, ha='center', va='center', transform=ax.transAxes, fontfamily='DejaVu Sans')
    ax.text(0.09, y - h / 2 - 0.005, t, fontsize=5.4, va='center', transform=ax.transAxes, linespacing=1.15)
    y -= h
ax.text(0.0, y - 0.07, 'technical: rows 1–6; scientific: rows 7–10', fontsize=5.4, color=INK2, transform=ax.transAxes)
panel(ax, 'f', x=-0.05, y=1.05)
save(fig, 'FigS1_apsim_v1_0')
