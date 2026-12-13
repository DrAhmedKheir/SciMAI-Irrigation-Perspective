from figstyle import *

# ---------------------------------------------------------------- Figure 1: where the evidence fails
fig = plt.figure(figsize=(W2, 98 * MM))
ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off')
ax.text(0.30, 0.955, 'Evidence sources', ha='center', fontsize=7, fontweight='bold', color=INK)
ax.text(0.455, 0.955, 'Where the evidence fails', ha='center', fontsize=7, fontweight='bold', color=WARN)
ax.text(0.885, 0.955, 'Permitted responses', ha='center', fontsize=7, fontweight='bold', color=NAVY)
box(ax, 0.012, 0.40, 0.135, 0.20, 'Farmer decision\nrequest\n\n“Should I irrigate\nmy wheat this week?”',
    fc='#f5f5f5', ec=INK, lw=0.9, fs=6.6, weight='normal')
src = [('Weather forecast', 'forecast error grows with lead\ntime; reanalysis is not a station'),
       ('Soil description', 'coarse global product (SoilGrids);\npedotransfer error \u00b10.04 m\u00b3/m\u00b3'),
       ('Field sensors', 'drift, staleness, missing values;\npoint support at one depth'),
       ('Crop model (APSIM NG)', 'may run outside its calibration\ndomain (generic cultivar)'),
       ('Extension corpus', 'stale, or written for\nanother region or season'),
       ('Farmer context', 'water allocation, cash,\nlabour, machinery')]
ys = [0.80, 0.665, 0.53, 0.395, 0.26, 0.125]
for (s, f), y in zip(src, ys):
    box(ax, 0.215, y, 0.15, 0.085, s, ec=INK2, fs=6.4)
    ax.text(0.385, y + 0.0425, f, fontsize=5.9, color=WARN, va='center', style='italic', linespacing=1.2)
    arrow(ax, 0.147, 0.50, 0.215, y + 0.0425, lw=0.55, ms=5)
    arrow(ax, 0.548, y + 0.0425, 0.600, 0.50, lw=0.45, ms=4, color='#9a9a9a')
box(ax, 0.600, 0.13, 0.185, 0.70, '', fc=PALE, ec=NAVY, lw=0.9)
ax.text(0.6925, 0.785, 'Decision Assurance', ha='center', fontsize=7.2, fontweight='bold', color=NAVY)
items = ['validity and quality control', 'applicability to field,\nseason and horizon', 'spatio-temporal alignment',
         'cross-source consistency', 'decision-relevant\nuncertainty', 'provenance', 'hard constraints',
         'consequence: expected\nharm and regret']
for i, t in enumerate(items):
    ax.text(0.610, 0.725 - i * 0.074, '•  ' + t, fontsize=6.1, va='center', color=INK, linespacing=1.15)
resp = [('Advise', '#e7f0fb'), ('Advise, conditional on\nstated assumptions', '#e7f0fb'),
        ('Acquire more evidence\n(highest value of information)', '#e7f0fb'), ('Escalate to expert review', '#e7f0fb'),
        ('Decline to recommend', '#e7f0fb')]
ry = [0.78, 0.625, 0.47, 0.315, 0.16]
for (r, c), y in zip(resp, ry):
    box(ax, 0.81, y, 0.165, 0.10, r, fc='white', ec=NAVY, fs=6.5, color=NAVY)
    arrow(ax, 0.785, 0.50, 0.81, y + 0.05, color=NAVY, lw=0.6, ms=5)
ax.plot([0.975, 0.99, 0.99, 0.29], [0.52, 0.52, 0.055, 0.055], transform=ax.transAxes, color=NAVY, lw=0.6, ls=(0, (3, 2)))
arrow(ax, 0.29, 0.055, 0.29, 0.118, color=NAVY, lw=0.6, ms=5)
ax.text(0.64, 0.068, 'new evidence re-enters the loop', fontsize=5.9, color=NAVY, style='italic', ha='center')
ax.text(0.5, -0.005, '', fontsize=1)
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
save(fig, 'Fig1_evidence_failure')
plt.close(fig)

# ---------------------------------------------------------------- Figure 2: SciMAI orchestration cycle
fig = plt.figure(figsize=(W2, 105 * MM))
ax = fig.add_axes([0, 0, 1, 1]); ax.axis('off')
# left panel
box(ax, 0.012, 0.05, 0.20, 0.90, '', fc='#f7f7f7', ec=INK2)
ax.text(0.112, 0.915, 'Canonical decision state', ha='center', fontsize=7, fontweight='bold')
st = ['request_id \u2192 farmer, field, season', 'crop, cultivar, stage, horizon', 'management history',
      'constraints: water, labour, cash', 'evidence objects: source, time,\nsupport, unit, QC, uncertainty,\napplicability, version, data_status',
      'candidate actions', 'simulation records: run_id,\nmodel build, input hash', 'assurance record: criteria,\nconflicts, release state']
yy = 0.86
for t in st:
    nl = t.count('\n') + 1
    ax.text(0.024, yy, '\u2022 ' + t, fontsize=5.9, va='top', linespacing=1.25)
    yy -= 0.036 * nl + 0.035
# orchestrator frame
box(ax, 0.235, 0.20, 0.53, 0.75, '', fc='white', ec=NAVY, lw=1.0, r=0.02)
ax.text(0.50, 0.905, 'Master Scientific Orchestrator (agentic core)', ha='center', fontsize=7.4, fontweight='bold', color=NAVY)
ax.text(0.50, 0.865, 'goal \u00b7 state \u00b7 permitted actions \u00b7 decision policy \u00b7 feedback \u00b7 failure conditions',
        ha='center', fontsize=5.9, color=INK2)
bw, bh = 0.145, 0.115
top = [('01 Define\nfield, crop stage, horizon,\nwater, costs', 0.255), ('02 Diagnose\nmissing, outdated or\nconflicting evidence', 0.425), ('03 Acquire\nnext observation with the\nhighest value of information', 0.595)]
bot = [('05 Assure\nrelease rule set\nby domain experts', 0.255), ('04 Simulate\nAPSIM ensembles of each\noption from the same state', 0.595)]
yt, yb = 0.66, 0.38
for t, x in top:
    box(ax, x, yt, bw, bh, t, ec=NAVY, fs=5.9)
for t, x in bot:
    da_ = t.startswith('05')
    box(ax, x, yb, bw, bh, t, fc=PALE if da_ else 'white', ec=NAVY, fs=5.9, color=NAVY if da_ else INK)
for i in range(2):
    arrow(ax, top[i][1] + bw, yt + bh / 2, top[i + 1][1], yt + bh / 2, color=NAVY, lw=0.8, ms=6)
arrow(ax, 0.595 + bw / 2, yt, 0.595 + bw / 2, yb + bh, color=NAVY, lw=0.8, ms=6)
arrow(ax, 0.595, yb + bh / 2, 0.255 + bw, yb + bh / 2, color=NAVY, lw=0.8, ms=6)
# repeat loop: Assure -> Diagnose (dashed)
ax.plot([0.255 + bw * 0.75, 0.255 + bw * 0.75, 0.425 + bw / 2], [yb + bh, 0.61, 0.61], transform=ax.transAxes, color=WARN, lw=0.7, ls=(0, (3, 2)))
arrow(ax, 0.425 + bw / 2, 0.61, 0.425 + bw / 2, yt, color=WARN, lw=0.7, ms=5)
ax.text(0.525, 0.545, 'Steps 02\u201305 repeat while observations and simulations\ndisagree or the release rule is not met: acquire evidence,\nrerun the model, reapply the rule.',
        fontsize=5.2, color=WARN, style='italic', ha='center', va='center', linespacing=1.25)
ax.text(0.50, 0.30, 'Release rule: quality and applicability of evidence and model \u00b7 agreement between observations and\nsimulation \u00b7 uncertainty in the simulated outcome \u00b7 cost and reversibility of a wrong decision',
        fontsize=5.7, color=NAVY, ha='center', linespacing=1.25)
ax.text(0.50, 0.235, 'The orchestrator is the agentic component: it chooses which evidence to acquire\nand changes its next step on the basis of what it finds.',
        fontsize=5.7, color=INK2, ha='center')
# right panels
box(ax, 0.785, 0.53, 0.203, 0.42, '', fc='#f7f7f7', ec=INK2)
ax.text(0.8865, 0.915, 'Scientific services (not agents)', ha='center', fontsize=6.5, fontweight='bold')
sv = ['Weather, reanalysis, forecasts', 'Earth observation', 'Soil databases', 'IoT soil moisture', 'APSIM Next Generation',
      'Curated knowledge (RAG)', 'Economics, pest risk']
for i, t in enumerate(sv):
    ax.text(0.797, 0.87 - i * 0.047, '\u25a1 ' + t, fontsize=5.9, va='center')
box(ax, 0.785, 0.05, 0.203, 0.45, '', fc=PALEW, ec=WARN)
ax.text(0.8865, 0.465, 'Humans inside the policy', ha='center', fontsize=6.5, fontweight='bold', color=WARN)
hm = ['Farmer: constraints and\nobservations change the\nfeasible action set',
      'Expert: approve, modify, reject,\nrequest information, abstain',
      'Feedback stored as structured\nevidence; versioned updates,\nno unrestricted self-modification']
yy = 0.43
for t in hm:
    ax.text(0.795, yy, t, fontsize=5.8, va='top', linespacing=1.22)
    yy -= 0.036 * (t.count('\n') + 1) + 0.03
arrow(ax, 0.785, 0.74, 0.765, 0.74, color=INK2, lw=0.6, ms=5, style='<|-|>')
arrow(ax, 0.785, 0.30, 0.765, 0.30, color=WARN, lw=0.6, ms=5, style='<|-|>')
arrow(ax, 0.212, 0.55, 0.235, 0.55, color=INK2, lw=0.6, ms=5, style='<|-|>')
# responses
resp = ['ISSUE\nADVICE', 'ISSUE WITH\nCONDITIONS', 'REQUEST\nEVIDENCE', 'REFER TO\nEXPERT', 'ABSTAIN,\nRECORD REASON']
for i, r in enumerate(resp):
    box(ax, 0.245 + i * 0.104, 0.05, 0.098, 0.085, r, fc='white', ec=NAVY, fs=5.2, color=NAVY, weight='bold')
ax.text(0.50, 0.155, 'governed release states', fontsize=5.8, color=NAVY, ha='center', style='italic')
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
save(fig, 'Fig2_orchestrator')
plt.close(fig)
