from figstyle import *
import pickle, json, numpy as np, pandas as pd
A = pickle.load(open('hindcast_analysis.pkl', 'rb')); df = A['df']; cur = A['curves']
H = json.load(open('hindcast_summary.json')); SS = json.load(open('hindcast_struct_summary.json'))
st = pd.read_csv('hindcast_struct.csv')
fig = plt.figure(figsize=(W2, 120 * MM))
gs = fig.add_gridspec(2, 3, left=0.075, right=0.985, top=0.94, bottom=0.12, wspace=0.55, hspace=0.62)
# a: realised regret by policy
pols = [('Irrigate now\n(fixed rule)', 'reg_now'), ('Calendar\n(critical stage)', 'reg_cal'), ('Single\ndeterministic run', 'reg_det'),
        ('Ensemble\n(climatology)', 'reg_clim'), ('Ensemble +\n7-day forecast', 'reg_fc')]
ax = fig.add_subplot(gs[0, 0:2])
mean = [df[c].mean() for _, c in pols]; p90 = [df[c].quantile(.9) for _, c in pols]
uns = [(df[c] > 100).mean() * 100 for _, c in pols]
xs = np.arange(len(pols))
ax.bar(xs, mean, 0.55, color=PAL[0])
ax.errorbar(xs, mean, yerr=[np.zeros(len(xs)), np.array(p90) - np.array(mean)], fmt='none', ecolor=INK2, lw=0.6, capsize=1.5)
for x, m, u in zip(xs, mean, uns):
    ax.text(x + 0.30, m + 3, f'{m:.1f}', ha='left', fontsize=6)
ax.set_xticks(xs); ax.set_xticklabels([p for p, _ in pols], fontsize=6)
ax.set_ylabel('Realised regret (kg ha$^{-1}$)')
ax.text(0.99, 0.97, 'bars: mean; whiskers: 90th percentile\n272 decisions, 34 seasons × 8 advisory dates', transform=ax.transAxes,
        ha='right', va='top', fontsize=5.8, color=INK2)
panel(ax, 'a', x=-0.075, y=1.04)
ax2 = fig.add_subplot(gs[0, 2])
lab2 = ['Fixed', 'Calendar', 'Single run', 'Ens. clim.', 'Ens. + fc', 'DA τ = 10', 'DA τ = 5']
da10 = [r for r in H['DA_with_acquisition'] if r['tau'] == 10][0]; da5 = [r for r in H['DA_with_acquisition'] if r['tau'] == 5][0]
vals = uns + [da10['unsupported'] * 100, da5['unsupported'] * 100]
cols = [PAL[0]] * 5 + [PAL[2]] * 2
ax2.barh(range(7)[::-1], vals, color=cols, height=0.6)
for i, v in enumerate(vals):
    ax2.text(v + 0.4, 6 - i, f'{v:.1f}%', va='center', fontsize=6)
ax2.set_yticks(range(7)[::-1]); ax2.set_yticklabels(lab2, fontsize=6)
ax2.set_xlabel('Unsupported advice (% of decisions\nreleased with regret > 100 kg ha$^{-1}$)')
ax2.set_xlim(0, max(vals) * 1.3)
panel(ax2, 'b', x=-0.42, y=1.04)
# c: risk-coverage
ax = fig.add_subplot(gs[1, 0])
sty = {'Random abstention': (INK2, (0, (3, 2)), 'random abstention'), 'DA ranking (expected regret)': (PAL[0], '-', 'rank by expected regret'),
       'DA ranking after evidence acquisition': (PAL[2], '-', 'after acquiring evidence'), 'Oracle': (INK, ':', 'oracle')}
for k, (c, ls, lab) in sty.items():
    cov, r = cur[k]
    ax.plot(cov * 100, r, color=c, ls=ls, lw=1.1, label=lab)
ax.set_xlabel('Coverage (% of decisions released)')
ax.set_ylabel('Mean realised regret of\nreleased advice (kg ha$^{-1}$)')
ax.legend(fontsize=5.6, loc='center left', bbox_to_anchor=(0.0, 0.5))
ax.set_xlim(0, 100); ax.set_ylim(0, None)
panel(ax, 'c', x=-0.3, y=1.04)
# d: DA outcome composition vs tau
ax = fig.add_subplot(gs[1, 1])
rows = [r for r in H['DA_with_acquisition'] if r['tau'] < 100]
tl = [f'{r["tau"]:g}' for r in rows]
d1 = np.array([r['direct'] for r in rows]) * 100; d2 = np.array([r['after_acq'] for r in rows]) * 100; d3 = np.array([r['escalated'] for r in rows]) * 100
xs = np.arange(len(rows))
ax.bar(xs, d1, 0.62, color=PAL[0], label='advise directly', edgecolor='white', lw=0.6)
ax.bar(xs, d2, 0.62, bottom=d1, color=PAL[2], label='advise after acquiring evidence', edgecolor='white', lw=0.6)
ax.bar(xs, d3, 0.62, bottom=d1 + d2, color=PAL[1], label='escalate to expert', edgecolor='white', lw=0.6)
ax.set_xticks(xs); ax.set_xticklabels(tl)
ax.set_xlabel('Assurance threshold τ on expected\nregret (kg ha$^{-1}$)')
ax.set_ylabel('Decisions (%)'); ax.set_ylim(0, 142)
ax.set_yticks([0, 25, 50, 75, 100])
ax.legend(fontsize=5.6, loc='upper center', ncol=1, bbox_to_anchor=(0.5, 1.03))
panel(ax, 'd', x=-0.3, y=1.04)
# e: structural error
ax = fig.add_subplot(gs[1, 2])
labs = ['always\nrelease', 'DA\nτ = 10', 'DA\nτ = 5']
nom = [H['Ensemble + 7-day forecast']['unsupported'] * 100, da10['unsupported'] * 100, da5['unsupported'] * 100]
stv = [SS['always_release']['unsupported'] * 100, SS['DA_ER_tau10']['unsupported'] * 100, SS['DA_ER_tau5']['unsupported'] * 100]
w = 0.36; xs = np.arange(3)
ax.bar(xs - w / 2, nom, w, color=PAL[0], label='truth = same model')
ax.bar(xs + w / 2, stv, w, color=PAL[1], label='truth = structurally\ndifferent model')
for x, v in zip(xs + w / 2, stv):
    ax.text(x, v + 0.08, f'{v:.1f}', ha='center', fontsize=5.8)
for x, v in zip(xs - w / 2, nom):
    ax.text(x, v + 0.08, f'{v:.1f}', ha='center', fontsize=5.8)
ax.set_xticks(xs); ax.set_xticklabels(labs, fontsize=6)
ax.set_ylabel('Unsupported advice (%)')
ax.legend(fontsize=5.6, loc='upper right')
ax.set_ylim(0, max(stv) * 1.6)
panel(ax, 'e', x=-0.3, y=1.04)
save(fig, 'FigS5_selective_autonomy')
