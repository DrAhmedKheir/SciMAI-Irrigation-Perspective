#!/usr/bin/env python3
"""
compare_apsim_runs.py  -  ICARDA/BMCoders APSIM POC reproducibility check (rule set CMP-1.0)

Usage:
    python compare_apsim_runs.py REFERENCE.db CANDIDATE.db [--tol 1e-6] [--out report_prefix]

Rules (agreed in ICARDA_APSIM_POC_Comparison_Rules.md):
  * Source: the APSIM SQLite databases (unrounded values). CSV files are NOT used.
  * Scope: experiment "Sehore_Wheat_Irrigation_POC" (simulations ...ScenarioS0 to ...ScenarioS5),
    tables Report_Season and Report_Daily (all columns). _Messages must contain no error (MessageType 0).
  * Rows are matched on SimulationName (from _Simulations.Name) + date key
    (Report_Season: HarvestDate; Report_Daily: Clock.Today). SimulationID and CheckpointID are NOT compared,
    because APSIM assigns SimulationID in completion order and it differs between runs.
  * Numeric columns: PASS when abs(candidate - reference) <= tol (absolute, default 1e-6).
    The relative difference is reported for information only.
  * Text / date columns: exact string match.
  * Missing values: both NULL/NaN -> PASS; only one NULL/NaN -> FAIL. +/-Inf must match exactly.
  * Row sets must be identical (no missing or extra rows). Each scenario passes or fails independently;
    the run passes only if all six scenarios and the message check pass.
Exit code: 0 = PASS, 1 = FAIL, 2 = usage/input error.
"""
import argparse, math, sqlite3, sys
import pandas as pd

EXPERIMENT_PREFIX = "Sehore_Wheat_Irrigation_POC"
TABLES = {"Report_Season": "HarvestDate", "Report_Daily": "Clock.Today"}
IGNORE = {"CheckpointID", "SimulationID"}


def load(db, table):
    con = sqlite3.connect(db)
    try:
        df = pd.read_sql(f'SELECT s.Name AS SimulationName, t.* FROM "{table}" t '
                         f'JOIN _Simulations s ON s.ID = t.SimulationID', con)
        msgs = pd.read_sql("SELECT s.Name AS SimulationName, m.MessageType, m.Message FROM _Messages m "
                           "JOIN _Simulations s ON s.ID = m.SimulationID", con)
    finally:
        con.close()
    df = df[df.SimulationName.str.startswith(EXPERIMENT_PREFIX)].copy()
    msgs = msgs[msgs.SimulationName.str.startswith(EXPERIMENT_PREFIX)]
    return df, msgs


def is_missing(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


def compare_values(a, b, tol):
    if is_missing(a) and is_missing(b):
        return True, 0.0
    if is_missing(a) or is_missing(b):
        return False, float("nan")
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        if math.isinf(a) or math.isinf(b):
            return a == b, 0.0 if a == b else float("inf")
        d = abs(float(b) - float(a))
        return d <= tol, d
    return str(a) == str(b), 0.0 if str(a) == str(b) else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reference"); ap.add_argument("candidate")
    ap.add_argument("--tol", type=float, default=1e-6)
    ap.add_argument("--out", default="comparison")
    args = ap.parse_args()

    rows, summary, overall = [], [], True
    for table, datekey in TABLES.items():
        ref, ref_msgs = load(args.reference, table)
        cand, cand_msgs = load(args.candidate, table)
        if ref.empty:
            print(f"ERROR: reference has no {table} rows for {EXPERIMENT_PREFIX}"); sys.exit(2)
        key = ["SimulationName", datekey]
        cols = [c for c in ref.columns if c not in IGNORE and c not in key]
        missing_cols = [c for c in cols if c not in cand.columns]
        m = ref.merge(cand, on=key, how="outer", suffixes=("_ref", "_cand"), indicator=True)
        for sim, g in m.groupby("SimulationName"):
            n_values = n_fail = 0
            max_diff = 0.0
            row_problems = int((g["_merge"] != "both").sum())
            for _, r in g[g["_merge"] == "both"].iterrows():
                for c in cols:
                    if c in missing_cols:
                        continue
                    ok, d = compare_values(r[c + "_ref"], r[c + "_cand"], args.tol)
                    n_values += 1
                    if not math.isnan(d) and not math.isinf(d):
                        max_diff = max(max_diff, d)
                    if not ok:
                        n_fail += 1
                        a, b = r[c + "_ref"], r[c + "_cand"]
                        rel = (abs(b - a) / abs(a)) if isinstance(a, (int, float)) and isinstance(b, (int, float)) and a not in (0, None) and not is_missing(a) and not is_missing(b) else None
                        rows.append({"table": table, "simulation": sim, "date": r[datekey], "column": c,
                                     "reference": a, "candidate": b, "abs_diff": d, "rel_diff": rel})
            errors_ref = int((ref_msgs[ref_msgs.SimulationName == sim].MessageType == 0).sum())
            errors_cand = int((cand_msgs[cand_msgs.SimulationName == sim].MessageType == 0).sum())
            passed = (n_fail == 0 and row_problems == 0 and not missing_cols and errors_cand == 0)
            overall &= passed
            summary.append({"table": table, "simulation": sim, "rows_compared": int((g["_merge"] == "both").sum()),
                            "row_mismatches": row_problems, "values_compared": n_values, "values_failed": n_fail,
                            "max_abs_diff": max_diff, "missing_columns": ";".join(missing_cols),
                            "apsim_errors_candidate": errors_cand, "result": "PASS" if passed else "FAIL"})
    pd.DataFrame(summary).to_csv(args.out + "_summary.csv", index=False)
    pd.DataFrame(rows, columns=["table", "simulation", "date", "column", "reference", "candidate", "abs_diff", "rel_diff"]
                 ).to_csv(args.out + "_differences.csv", index=False)
    print(pd.DataFrame(summary).to_string(index=False))
    print(f"\nTolerance: absolute {args.tol:g}   OVERALL: {'PASS' if overall else 'FAIL'}")
    sys.exit(0 if overall else 1)


if __name__ == "__main__":
    main()
