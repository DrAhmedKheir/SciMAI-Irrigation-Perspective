# SciMAI irrigation Perspective: code and data

Code, input data, APSIM Next Generation outputs, results and figures for the Perspective

> Kheir, A. M. S., Ghosh, A., Dhulipala, R. & Nangia, V. *Evidence-governed AI agents for climate-resilient irrigation advice.* (submitted, 2026).

The repository reproduces every number, table and figure in the paper and its Supplementary Information from the files included here. A full run takes about 10 min on a two-core laptop.

**Scope.** This is a research repository. Apart from the APSIM runs, the analyses use a transparent stand-in crop–water model (FAO-56 Penman–Monteith reference evapotranspiration, dual crop coefficients, a seven-layer cascading soil water balance and FAO-33 yield response). The stand-in model is not APSIM. Its results test the evaluation design and the Decision Assurance release rule. They are not field evidence, and nothing here is a validated decision-support system. The SciMAI research scaffold is in a separate repository: https://github.com/DrAhmedKheir/Scientific-Multi-Agent-Intelligence

## Quick start

```bash
git clone https://github.com/DrAhmedKheir/SciMAI-Irrigation-Perspective.git
cd SciMAI-Irrigation-Perspective
python -m pip install -r requirements.txt     # numpy, pandas, scipy, matplotlib
bash run_all.sh                               # writes results/ and figures/
```

On Windows without bash, run the scripts in the order listed in `run_all.sh` from inside `results/`, for example `cd results` then `python ../code/apsim_checks.py`.

Tested with Python 3.13, numpy 2.5, pandas 3.0, scipy 1.18 and matplotlib 3.11. The analyses use fixed random seeds, so a clean run reproduces the files in `results/` exactly.

## Repository layout

```
code/      analysis and figure scripts
data/
  inputs/  weather, soil, management, scenario and acceptance-criteria inputs (with data_status labels)
  apsim/   APSIM NG simulation file, output database, command template and input-preparation scripts
results/   outputs of the analyses (JSON summaries and CSV tables)
figures/   main/ (Figs 1–5: PDF, PNG, TIFF) and supplementary/ (Supplementary Figs 1–4)
```

## What each script does

| Script | Paper item | Output |
|---|---|---|
| `apsim_checks.py` | APSIM template v1.0 (6 Dec 2026): acceptance checks (Supplementary Fig. 1; Supplementary Table 5) | `apsim_checks.json`, `apsim_poc_daily.csv`, `apsim_longterm_*.csv` |
| `apsim_v11_checks.py` | APSIM template v1.1 (13 Dec 2026): independent re-evaluation of the acceptance checks, marginal response to water, long-term strategies, G×S and N (Fig. 3; Supplementary Tables 1–5) | `apsim_v11.json`, `apsim_v11_poc_daily.csv`, `apsim_v11_longterm_season.csv` |
| `standin_v11.py` | Stand-in model on the v1.1 management, for the model comparison (Fig. 3d,e) | `standin_v11.json` |
| `scimai_model.py`, `common.py` | Stand-in crop–water model, inputs, scenarios S0–S5 (Methods) | — |
| `exp1_reference.py` | Reference request: 840-member ensemble, expected regret, EVPI and EVPPI | `exp1_summary.json` |
| `trial.py`, `analyse_trial.py` | Virtual trial of the five-configuration evaluation design, 680 decisions (Fig. 5) | `trial_summary.json`, `trial_decisions.csv` |
| `hindcast.py`, `analyse_hindcast.py` | 272-decision timing hindcast and structural-error experiment | `hindcast_*` |
| `figS.py` | Plausibility of the stand-in model; results by advisory date (Supplementary Figs 2 and 4) | `calib_summary.json` |
| `fig1_2.py`, `fig3_apsim.py`, `fig4.py`, `fig5_trial.py` | Figures 1–5 | `figures/main/` |
| `figS1_apsim_v1_0.py`, `figS3_standin_reference.py`, `figS5_selective_autonomy.py` | Supplementary Figs 1, 3 and 5 | `figures/supplementary/` |
| `figstyle.py` | Shared figure style (Nature sizes, colour-blind-safe palette) | — |

## APSIM Next Generation runs

All runs used APSIM Next Generation 2026.7.8066.0. The template has four experiments: the irrigation scenarios S0–S5 for the reference request, six irrigation strategies over 36 seasons (1990–2025), cultivar × sowing date, and nitrogen rate and timing.

| Folder | Template | What it contains |
|---|---|---|
| `data/apsim/v1.0/` | v1.0, 6 Dec 2026, generic cultivar Hartog | `.apsimx`, complete output database, input-preparation scripts |
| `data/apsim/v1.1/` | **v1.1.0-POC, 13 Dec 2026 (current)**: cultivar AGP_FAST, 60 mm pre-sowing irrigation, clock to 31 May 2026 | `.apsimx` (SHA-256 `983B42C0…D4743F6A`), reference output database, full-precision POC results, change log, 14-cultivar screening, input hashes, v1.1 input tables |
| `data/apsim/v1.1/reproducibility/` | | Runtime instructions (Docker image `apsiminitiative/apsimng:8066`, pinned by digest), comparison rules CMP-1.0, `compare_apsim_runs.py`, ICARDA run-1 vs run-2 self-check (125,058 values, maximum difference 0), acceptance checks |

v1.0 ran without errors but the crop had not matured when the simulation clock ended, so the seasonal report for S0–S5 was empty, and long-term yields failed the plausibility band. v1.1 corrects the cultivar (best of 14 APSIM library cultivars screened at Sehore over 26 seasons), adds the customary pre-sowing irrigation and extends the clock. v1.1 passes all 14 acceptance checks. See `data/apsim/v1.1/CHANGE_LOG_v1.0_to_v1.1.md`.

To rerun APSIM: install build 2026.7.8066.0 (Windows installer from https://registration.apsim.info, or `docker pull apsiminitiative/apsimng:8066`), put the `.apsimx` file and `data/inputs/Sehore_Amlaha_NASAPOWER.met` in one local folder, verify the hashes in `INPUT_SHA256.txt`, and run `Models.exe APSIM_Wheat_SehorEx.apsimx --csv`. Compare your database with the reference with `python data/apsim/v1.1/reproducibility/compare_apsim_runs.py data/apsim/v1.1/APSIM_Wheat_SehorEx_v1.1_REFERENCE.db <your>.db --tol 1e-6`. Compare values, not output-file hashes: the database bytes change between runs whose values are identical.

Open issues still in v1.1 (reported in the paper): the cultivar is a generic library cultivar, not a calibrated Indian variety; the initial soil mineral nitrogen is a placeholder, and the yield response to nitrogen (3.8 t/ha at 120 kg N/ha, 5.3 t/ha at 180) indicates that nitrogen supply limits the simulated response to water; the rainfed strategy (no pre-sowing irrigation) fails to establish in 12 of 36 seasons and in four seasons completes its cycle only after the following monsoon.

## Data status

Every input carries a `data_status` label (`data/inputs/data_status_register.csv`). Soil profiles are estimated from SoilGrids, not measured in the field. The cultivar is a generic, uncalibrated APSIM library cultivar (AGP_FAST in v1.1), and initial soil water and nitrogen are placeholders. The observation, sensor and remote-sensing files are synthetic examples of the data formats. No input has been approved for farmer-facing advice.

## Licence and citation

Code: MIT (`LICENSE`). Data and results: CC BY 4.0 (`data/LICENSE-DATA.md`); NASA POWER and ISRIC SoilGrids keep their own attribution requirements. Please cite the paper and this repository (`CITATION.cff`).

Contact: Ahmed M. S. Kheir, ICARDA (a.kheir@cgiar.org).
