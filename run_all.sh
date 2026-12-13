#!/usr/bin/env bash
# Reproduces every result and figure in the paper. Run from the repository root: bash run_all.sh
# Runtime: about 10-15 min on a 2-core laptop. Outputs go to results/ and figures/.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$ROOT/results"
cd "$ROOT/results"
PY="${PYTHON:-python3}"
run() { echo ">> $1"; "$PY" "$ROOT/code/$1"; }
run apsim_checks.py            # APSIM template v1.0 database -> acceptance checks (Supplementary Fig. 1)
run apsim_v11_checks.py        # APSIM template v1.1 reference database -> checks, decision quantities (Fig. 3)
run standin_v11.py             # stand-in model on the v1.1 management, for the APSIM comparison (Fig. 3d,e)
run exp1_reference.py          # reference request, 840-member ensemble, EVPI/EVPPI
run hindcast.py                # 272-decision timing hindcast (slow step)
run analyse_hindcast.py
run trial.py                   # virtual trial, 680 decisions (slow step)
run analyse_trial.py
run figS.py                    # Supplementary Figs 1-2 (also writes calib_summary.json)
run fig1_2.py                  # Figs 1-2 (diagrams)
run fig3_apsim.py              # Fig. 3
run fig4.py                    # Fig. 4
run fig5_trial.py              # Fig. 5
run figS5_selective_autonomy.py
run figS3_standin_reference.py
run figS1_apsim_v1_0.py
rm -f "$ROOT"/results/*.pkl
echo "Done. Results in results/, figures in figures/."
