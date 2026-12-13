# Comparison rules for the APSIM POC reproducibility test (CMP-1.0, ICARDA, 13 Dec 2026)

ICARDA confirms the tolerance is **1e-6 = 0.000001**, applied as an **absolute** difference. It is not 1e-5.

| Topic | Rule |
|---|---|
| Source of values | The APSIM SQLite database (`APSIM_Wheat_SehorEx.db`), unrounded. The CSV files are for convenience only: their row order is not fixed and their formatting may round. |
| Scope | Experiment `Sehore_Wheat_Irrigation_POC`, simulations `Sehore_Wheat_Irrigation_POCScenarioS0` … `S5`. |
| Tables compared | `Report_Season` (all columns) **and** `Report_Daily` (all columns). `_Messages`: no errors (MessageType 0) in the candidate run. `_Factors` and `_Simulations` are checked for the same six names and factor levels. |
| Row matching | SimulationName (from `_Simulations.Name`) + date: `HarvestDate` in Report_Season, `Clock.Today` in Report_Daily. **Do not** match on SimulationID or CheckpointID: APSIM numbers simulations in completion order, so the IDs differ between runs. |
| Numeric values | PASS if `ABS(candidate - reference) <= 0.000001`. The relative difference is reported for information only. |
| Rounding | Compare before any rounding. Rounding (output_variable_mapping.csv) is for display only. |
| Text, dates, identifiers | Exact match (for example ScenarioId, ScenarioIrrigationDate, CultivarSown, HistoryDataStatus, WB_Definition, dates). |
| Missing values | Both NULL/NaN = PASS; only one NULL/NaN = FAIL; ±Inf must match exactly. Not-applicable columns stay NULL in both runs. |
| Row sets | Identical (6 Report_Season rows; 6 × 365 = 2,190 Report_Daily rows). Missing or extra rows = FAIL. |
| Decision | Each scenario passes or fails on its own. The run passes only if all six scenarios pass in both tables and there are no errors. |
| File hashes | Hashes of the **input** files must match before a run (INPUT_SHA256.txt). Hashes of **output** files are not used: the .db and CSV bytes change from run to run, even when every value is identical. |
| Cross-platform | Windows (ICARDA) vs Linux Docker (BMCoders): the same rule applies. If any value fails, send `comparison_differences.csv`, and ICARDA and BMCoders review it jointly before any rerun or model change. |
| Out of scope | The research experiments (long-term strategies, genotype × sowing date, N rate) and Report_Monthly/Report_Annual. Compare them only if asked. |

Tool: `compare_apsim_runs.py REFERENCE.db CANDIDATE.db --tol 1e-6`. It writes `comparison_summary.csv` (pass/fail per scenario and table)
and `comparison_differences.csv` (every failing value), and exits with 0 = PASS or 1 = FAIL.
