from figstyle import *
import pickle, json, numpy as np, pandas as pd
d = pickle.load(open('exp1.pkl', 'rb')); S = json.load(open('exp1_summary.json'))
adv, isow, start = d['adv'], d['isow'], d['start']
dates = pd.date_range(start, periods=349)
t0, t1 = isow - 5, isow + 125
x = dates[t0:t1]
fig = plt.figure(figsize=(W2, 118 * MM))
gs = fig.add_gridspec(2, 3, left=0.065, right=0.985, top=0.94, bottom=0.12, wspace=0.42, hspace=0.62, width_ratios=[1.35, 1, 1])

# a: root-zone FASW, S0 vs S3 ensemble bands + realised
ax = fig.add_subplot(gs[0, 0:2])
for sid, col, lab in [('S0', PAL[1], 'S0 no irrigation'), ('S3', PAL[0], 'S3 40 mm on 20 Jan')]:
    a0 = t0 if sid == 'S3' else adv - 1
    xx = dates[a0:t1]
    tr = d['trajP'][sid][:, a0:t1]
    lo, me, hi = np.percentile(tr, [5, 50, 95], 0)
    q1, q3 = np.percentile(tr, [25, 75], 0)
    ax.fill_between(xx, lo, hi, color=col, alpha=0.12, lw=0)
    ax.fill_between(xx, q1, q3, color=col, alpha=0.22, lw=0)
    ax.plot(xx, me, color=col, lw=1.3, label=f'{lab}')
    ax.plot(xx, d['truthP'][sid][a0:t1], color=col, lw=0.9, ls=(0, (2, 1.2)))
ax.plot([], [], color=INK2, lw=0.9, ls=(0, (2, 1.2)), label='realised 2025–26 season')
ax.axvline(dates[adv], color=INK, lw=0.7)
ax.text(dates[adv], 1.02, ' advisory date 20 Jan 2026', fontsize=6, va='bottom', ha='left', transform=ax.get_xaxis_transform())
for h, lab in zip(d['hist'], ['CRI 60 mm', 'tillering 60 mm']):
    ax.annotate('', xy=(dates[h], 0.97), xytext=(dates[h], 1.05), xycoords=('data', 'axes fraction'),
                arrowprops=dict(arrowstyle='-|>', color=PAL[2], lw=0.8, mutation_scale=6))
    ax.text(dates[h], 1.06, lab, fontsize=5.8, color=INK2, ha='center', transform=ax.get_xaxis_transform())
ax.axhline(0.45, color=INK2, lw=0.5, ls=':')
ax.text(x[-1], 0.46, 'stress onset (FASW = 1 − p)', fontsize=5.8, color=INK2, ha='right', va='bottom')
ax.set_ylabel('Root-zone fraction of\navailable soil water')
ax.set_ylim(0, 1.0)
ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter('%d %b'))
ax.legend(loc='upper right', bbox_to_anchor=(1.0, 0.98), fontsize=5.8, handlelength=2.2, title='line: ensemble median; bands: 50%, 90%', title_fontsize=5.6, alignment='left')
panel(ax, 'a', x=-0.09, y=1.05)

# b: yield distributions per scenario
ax = fig.add_subplot(gs[0, 2])
labs = ['S0', 'S1', 'S2', 'S3', 'S4', 'S5']
ys = [d['outP'][s]['yield_'] / 1000 for s in labs]
bp = ax.boxplot(ys, positions=range(6), widths=0.55, whis=(5, 95), showfliers=False, patch_artist=True,
                medianprops=dict(color=INK, lw=1.0), boxprops=dict(lw=0.6), whiskerprops=dict(lw=0.6), capprops=dict(lw=0.6))
for p, c in zip(bp['boxes'], PAL):
    p.set_facecolor(c); p.set_alpha(0.55); p.set_edgecolor(INK2)
ax.scatter(range(6), [S['poc']['truth_yield'][s] / 1000 for s in labs], marker='D', s=12, color=INK, zorder=5, label='realised 2025–26')
ax.set_xticks(range(6)); ax.set_xticklabels(['0', '20', '30', '40', '30\n+3 d', '30\n+5 d'], fontsize=6)
ax.set_xlabel('Action on 20 Jan (mm)')
ax.set_ylabel('Grain yield (t ha$^{-1}$)')
ax.legend(loc='upper left', fontsize=5.8, handletextpad=0.2)
ax.text(0.98, 0.03, f'S3 best in {S["poc"]["pbest"][3]*100:.0f}% of\n{S["n_members"]} members', transform=ax.transAxes,
        ha='right', fontsize=5.8, color=INK2)
panel(ax, 'b', x=-0.30, y=1.05)

# c: timing decision expected yield + P(best)
labT = ['Now', '+7 d', '+14 d', '+21 d', '+28 d', 'Split\n30+30']
ax = fig.add_subplot(gs[1, 0])
VT = d['VT']
ev = VT.mean(1); lo, hi = np.percentile(VT - VT.max(0), [10, 90], 1)
reg = (VT.max(0) - VT)
mreg = reg.mean(1)
ax.bar(range(6), mreg, color=PAL[0], width=0.6)
ax.errorbar(range(6), mreg, yerr=[np.zeros(6), np.percentile(reg, 90, 1) - mreg], fmt='none', ecolor=INK2, lw=0.6, capsize=1.5)
ax.set_xticks(range(6)); ax.set_xticklabels(labT, fontsize=6)
ax.set_ylabel('Expected regret (kg ha$^{-1}$)')
ax.set_xlabel('Timing of the last 60 mm irrigation')
ax.text(0.03, 0.95, 'bars: mean; whiskers: 90th percentile', transform=ax.transAxes, fontsize=5.8, color=INK2, va='top')
panel(ax, 'c', x=-0.2, y=1.05)

ax = fig.add_subplot(gs[1, 1])
pb0 = np.array(S['timing']['pbest']); pb1 = np.array(S['timing']['after_both']['pbest'])
w = 0.38
ax.bar(np.arange(6) - w / 2, pb0, w, color=PAL[0], label='current evidence')
ax.bar(np.arange(6) + w / 2, pb1, w, color=PAL[1], label='+ soil-moisture and\n   phenology observations')
ax.set_xticks(range(6)); ax.set_xticklabels(labT, fontsize=6)
ax.set_ylabel('Probability action is best')
ax.set_xlabel('Timing of the last 60 mm irrigation')
ax.legend(loc='upper right', fontsize=5.8)
ax.set_ylim(0, 0.8)
panel(ax, 'd', x=-0.2, y=1.05)

# e: EVPPI by evidence type
ax = fig.add_subplot(gs[1, 2])
ev = S['timing']['evppi']
names = {'phenology': 'Crop phenology', 'soil_hydraulic': 'Soil hydraulic\nproperties', 'weather': 'Weather after\nadvisory date',
         'initial_water': 'Soil water\nat sowing'}
order = sorted(ev, key=lambda k: ev[k])
ax.barh(range(4), [ev[k] for k in order], color=PAL[2], height=0.6)
ax.set_yticks(range(4)); ax.set_yticklabels([names[k] for k in order], fontsize=6)
for i, k in enumerate(order):
    ax.text(ev[k] + 0.1, i, f'{ev[k]:.1f}', va='center', fontsize=6)
ax.set_xlabel('Expected value of partial perfect\ninformation (kg ha$^{-1}$)')
ax.set_xlim(0, max(ev.values()) * 1.3)
ax.text(0.98, 0.02, f'total EVPI {S["timing"]["EVPI"]:.1f}', transform=ax.transAxes, ha='right', fontsize=5.8, color=INK2)
panel(ax, 'e', x=-0.55, y=1.05)
save(fig, 'FigS3_standin_reference')
