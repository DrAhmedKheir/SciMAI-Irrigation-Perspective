from figstyle import *
import json
S = json.load(open('exp1_summary.json'))
T = S['timing']
PASS, PART, FAIL, NA = '#d9efe6', '#fdf0cf', '#f9d9d2', '#eeeeee'
MARK = {PASS: '✓', PART: '◐', FAIL: '✗', NA: '–'}
B = json.load(open('apsim_v11.json'))
cols = ['Package v1.0\n(6 Dec 2026)', 'Package v1.1\n(13 Dec 2026, current)', '+ measured soil (water, mineral N),\nsensor and phenology observations',
        '+ calibrated local cultivar,\nvalidated soil water and yield']
f5, f95 = S['fasw_adv'][0], S['fasw_adv'][4]
rows = [
    ('Validity', [(PART, '30/30 runs end normally; POC\nseason report empty (crop not\nharvested by clock end)'),
                  (PASS, '14/14 acceptance checks;\n6/6 season rows; two runs\nidentical on 125,058 values'), (PASS, 'sensor QC flag PASS'), (PASS, 'unchanged')]),
    ('Applicability', [(FAIL, 'implausible: yield 1.71 vs\n3.5–6.0 t ha$^{-1}$; harvest 158 DAS;\ngeneric cultivar Hartog'),
                       (PART, 'maturity 126 DAS, yield 3.7 t ha$^{-1}$;\ncultivar generic, soil estimated,\ninitial soil N a placeholder'),
                       (PART, 'cultivar still generic,\nnot calibrated'), (PASS, 'within calibrated domain')]),
    ('Spatio-temporal\nalignment', [(PART, 'reanalysis grid cell vs\n1.03 ha field'), (PART, 'unchanged'), (PASS, 'point sensor at 15 and\n30 cm; field mean via model'), (PASS, 'unchanged')]),
    ('Consistency', [(NA, 'not evaluable: IoT and EO\nstreams are synthetic'), (NA, 'not evaluable'),
                     (PASS, f'sensor FASW {S["fasw_truth"]:.2f} inside\nensemble 5–95% ({f5:.2f}–{f95:.2f})'), (PASS, 'unchanged')]),
    ('Decision-relevant\nuncertainty', [(PART, 'S3 first in both models;\nbest amount model-dependent\nat water prices 9.7–16.6'),
                                        (FAIL, f'models disagree on irrigating:\n{B["avg_response_0_40"]:.1f} vs 16.6 kg mm$^{{-1}}$; at 12 kg mm$^{{-1}}$\nAPSIM: none, stand-in: 40 mm'),
                                        (PASS, f'P(best) {T["after_both"]["pbest"][0]:.2f}; expected\nregret {T["after_both"]["ER"]:.1f} kg ha$^{{-1}}$ (< τ = 10);\nmodels re-compared with soil N'),
                                        (PASS, 'as left, plus structural\nerror bounded by validation')]),
    ('Provenance', [(PART, 'data_status on all inputs;\nno input hashes or run record'), (PASS, 'input SHA-256, pinned runtime\nimage, run manifest, CMP-1.0'), (PASS, 'complete'), (PASS, 'complete')]),
    ('Consequence', [(PART, '20–40 mm of a limited allocation;\nirreversible once applied'), (PART, 'as left'), (PART, 'moderate'), (PART, 'moderate')]),
]
release = [('ABSTAIN', 'configuration fails\nplausibility; reason recorded'), ('REQUEST EVIDENCE', 'soil mineral N and soil\nwater; advice stays blocked'),
           ('ISSUE WITH CONDITIONS', 'after expert approval\nof cultivar settings'), ('ISSUE ADVICE', 'within the validated\ndomain')]
REL = {'ABSTAIN': '#7a1f12', 'REQUEST EVIDENCE': '#a3361b', 'ISSUE WITH CONDITIONS': '#8a6100', 'ISSUE ADVICE': '#00664f'}

fig = plt.figure(figsize=(W2, 112 * MM))
ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off')
x0, wl, wc = 0.01, 0.12, 0.2175
ytop, rh, hh = 0.905, 0.092, 0.075
for j, c in enumerate(cols):
    xc = x0 + wl + j * wc
    ax.text(xc + wc / 2, ytop + 0.012, c, ha='center', va='bottom', fontsize=6.4, fontweight='bold', linespacing=1.2)
    if j > 1:
        ax.text(xc + wc / 2, ytop + 0.075, 'projected', ha='center', fontsize=5.6, color=INK2, style='italic')
    else:
        ax.text(xc + wc / 2, ytop + 0.075, 'observed', ha='center', fontsize=5.6, color=INK2, style='italic')
for i, (name, cells) in enumerate(rows):
    y = ytop - (i + 1) * rh
    ax.text(x0 + 0.005, y + rh / 2, name, va='center', fontsize=6.4, fontweight='bold', linespacing=1.15)
    for j, (fc, t) in enumerate(cells):
        xc = x0 + wl + j * wc
        box(ax, xc + 0.004, y + 0.004, wc - 0.008, rh - 0.008, '', fc=fc, ec='white', lw=0.5, r=0.006)
        ax.text(xc + 0.014, y + rh / 2, MARK[fc], fontsize=8, va='center', ha='center', color=INK, fontfamily='DejaVu Sans')
        ax.text(xc + 0.028, y + rh / 2, t, fontsize=5.6, va='center', ha='left', linespacing=1.15)
y = ytop - (len(rows) + 1) * rh - 0.03
ax.text(x0 + 0.005, y + rh / 2, 'Release state', va='center', fontsize=6.6, fontweight='bold', color=NAVY)
for j, (st, why) in enumerate(release):
    xc = x0 + wl + j * wc
    box(ax, xc + 0.004, y + 0.004, wc - 0.008, rh - 0.008 + 0.01, '', fc='white', ec=REL[st], lw=1.0, r=0.008)
    ax.text(xc + wc / 2, y + rh * 0.68, st, ha='center', va='center', fontsize=6.6, fontweight='bold', color=REL[st])
    ax.text(xc + wc / 2, y + rh * 0.30, why, ha='center', va='center', fontsize=5.6, color=INK, linespacing=1.15)
    if j < 3:
        arrow(ax, xc + wc - 0.006, y + rh / 2, xc + wc + 0.008, y + rh / 2, color=INK2, lw=0.6, ms=5)
lx = x0 + 0.005
for k, (fc, lab) in enumerate([(PASS, 'meets criterion'), (PART, 'partly met / conditional'), (FAIL, 'fails criterion'), (NA, 'not evaluable')]):
    box(ax, lx + k * 0.17, 0.012, 0.018, 0.028, '', fc=fc, ec='white', r=0.004)
    ax.text(lx + k * 0.17 + 0.009, 0.026, MARK[fc], fontsize=6.5, ha='center', va='center', fontfamily='DejaVu Sans')
    ax.text(lx + k * 0.17 + 0.024, 0.026, lab, fontsize=5.9, va='center')
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
save(fig, 'Fig4_decision_assurance')
