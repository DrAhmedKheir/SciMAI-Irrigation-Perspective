from figstyle import *
import json, numpy as np, pandas as pd
D = json.load(open('trial_summary.json')); S = D['lambda_12']
df = pd.read_csv('trial_decisions.csv')
keys = ['C1 Conventional scheduling', 'C2 Knowledge-grounded AI (proxy)', 'C3 Fixed APSIM-type pipeline',
        'C4 SciMAI without Decision Assurance', 'C5 SciMAI with Decision Assurance']
lab = ['C1\nConventional\nscheduling', 'C2\nKnowledge-\ngrounded AI', 'C3\nFixed model\npipeline', 'C4\nSciMAI\nwithout DA', 'C5\nSciMAI\nwith DA']
col = ['#9a9a9a', '#9a9a9a', PAL[1], PAL[0], PAL[2]]
fig = plt.figure(figsize=(W2, 122 * MM))
gs = fig.add_gridspec(2, 3, left=0.085, right=0.985, top=0.94, bottom=0.11, wspace=0.5, hspace=0.75)
# a regret
ax = fig.add_subplot(gs[0, 0:2])
m = [S[k]['mean_regret'] for k in keys]; p9 = [S[k]['p90'] for k in keys]
xs = np.arange(5)
ax.bar(xs, m, 0.55, color=col)
ax.errorbar(xs, m, yerr=[np.zeros(5), np.array(p9) - np.array(m)], fmt='none', ecolor=INK2, lw=0.6, capsize=1.5)
for x, v, k in zip(xs, m, keys):
    ax.text(x + 0.31, v + 3, f'{v:.1f}', fontsize=6, ha='left')
ax.set_xticks(xs); ax.set_xticklabels([l + f'\n{S[k]["water_mm"]:.0f} mm applied' for l, k in zip(lab, keys)], fontsize=6)
ax.set_ylabel('Realized regret in net return\n(kg grain-equivalent ha$^{-1}$)')
ax.set_ylim(0, max(p9) * 1.1)
ax.text(0.99, 0.97, f'{S["n_decisions"]} decisions; bars: mean; whiskers: 90th percentile\nC5 released {S[keys[4]]["coverage"]*100:.0f}% of decisions', transform=ax.transAxes,
        ha='right', va='top', fontsize=5.8, color=INK2)
panel(ax, 'a', x=-0.085, y=1.04)
# b unsupported
ax = fig.add_subplot(gs[0, 2])
u = [S[k]['unsupported_pct_of_all'] for k in keys]
ax.barh(np.arange(5)[::-1], u, color=col, height=0.6)
for i, v in enumerate(u):
    ax.text(v + 0.3, 4 - i, f'{v:.1f}%', va='center', fontsize=6)
ax.set_yticks(np.arange(5)[::-1]); ax.set_yticklabels(['C1 Conventional', 'C2 Knowledge AI', 'C3 Fixed pipeline', 'C4 SciMAI, no DA', 'C5 SciMAI + DA'], fontsize=6)
ax.set_xlabel('Unsupported advice (% of decisions;\nregret > 100 kg ha$^{-1}$)')
ax.set_xlim(0, max(u) * 1.35)
panel(ax, 'b', x=-0.62, y=1.04)
# c coverage-risk
ax = fig.add_subplot(gs[1, 0])
sw = [r for r in D['tau_sweep_lambda12']]
cov = [r['coverage'] * 100 for r in sw]; un = [r['unsupported_pct'] for r in sw]
ax.plot(cov, un, color=PAL[2], marker='o', ms=3, lw=1.1)
for r, x, y in zip(sw, cov, un):
    if r['tau'] in (2, 5, 10, 20):
        ax.text(x, y - 0.9, f'τ={r["tau"]:g}', fontsize=5.4, color=INK2, ha='center')
ax.scatter([100], [S[keys[2]]['unsupported_pct_of_all']], color=PAL[1], s=14, zorder=5)
ax.text(98.5, S[keys[2]]['unsupported_pct_of_all'], 'C3', fontsize=5.8, ha='right', va='center')
ax.scatter([100], [S[keys[3]]['unsupported_pct_of_all']], color=PAL[0], s=14, zorder=5)
ax.text(98.5, S[keys[3]]['unsupported_pct_of_all'] + 0.5, 'C4', fontsize=5.8, ha='right', va='center')
ax.set_xlabel('Coverage (% of decisions released)'); ax.set_ylabel('Unsupported advice (%)')
ax.set_xlim(60, 104); ax.set_ylim(0, 13)
panel(ax, 'c', x=-0.28, y=1.04)
# d regret by true irrigation history
ax = fig.add_subplot(gs[1, 1])
g = df.groupby('h_true')[['reg3', 'reg4', 'reg5']].mean()
share = df.groupby('h_true').size() / len(df) * 100
w_ = 0.26; xs = np.arange(3)
for i, (c_, cl, nm) in enumerate([('reg3', PAL[1], 'C3'), ('reg4', PAL[0], 'C4'), ('reg5', PAL[2], 'C5')]):
    ax.bar(xs + (i - 1) * w_, g[c_].values, w_, color=cl, label=nm)
ax.set_xticks(xs); ax.set_xticklabels([f'as recorded\n({share[0]:.0f}%)', f'extra irrigation\nnot recorded\n({share[1]:.0f}%)', f'recorded but\nnot applied\n({share[2]:.0f}%)'], fontsize=5.8)
ax.set_xlabel('True irrigation history')
ax.set_ylabel('Mean realized regret (kg ha$^{-1}$)')
ax.legend(fontsize=5.8, loc='upper right', ncol=3)
ax.set_ylim(0, g.values.max() * 1.25)
panel(ax, 'd', x=-0.28, y=1.04)
# e sensitivity to water shadow price
ax = fig.add_subplot(gs[1, 2])
lams = ['lambda_8', 'lambda_12', 'lambda_15']; lv = [8, 12, 15]
for k, cl, nm in [(keys[2], PAL[1], 'C3'), (keys[3], PAL[0], 'C4'), (keys[4], PAL[2], 'C5')]:
    ax.plot(lv, [D[l][k]['unsupported_pct_of_all'] for l in lams], color=cl, marker='o', ms=3, lw=1.1)
    ax.text(15.4, D['lambda_15'][k]['unsupported_pct_of_all'], nm, fontsize=5.8, va='center')
ax.set_xticks(lv); ax.set_xlim(7, 17)
ax.set_xlabel('Shadow price of water\n(kg grain mm$^{-1}$ ha$^{-1}$)')
ax.set_ylabel('Unsupported advice (%)')
panel(ax, 'e', x=-0.28, y=1.04)
save(fig, 'Fig5_virtual_trial')
