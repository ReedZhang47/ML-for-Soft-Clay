"""Standalone prediction script for su(mob) (kPa).
Requires: rf_model.pkl and rf_model_meta.pkl in the same folder.

Supports:
  - Auto one-hot encoding of 'su test type' text column (VST/DSS/CAUC/UC)
  - Graceful handling of missing data ("Data missing")
  - Graceful handling of unknown test types ("Unknown test type")
"""

import sys
import os
import numpy as np
import pandas as pd
import joblib

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_FILE = os.path.join(SCRIPT_DIR, "rf_model.pkl")
META_FILE = os.path.join(SCRIPT_DIR, "rf_model_meta.pkl")

TEST_TYPE_COL = "su test type"
TYPE_TO_BINARY = {
    "CAUC": "su_test_CAUC",
    "DSS": "su_test_DSS",
    "UC": "su_test_UC",
    "VST": "su_test_VST",
}
BINARY_TYPE_COLS = list(TYPE_TO_BINARY.values())


def predict(excel_path):
    if not os.path.exists(MODEL_FILE):
        raise FileNotFoundError(f"Model not found: {MODEL_FILE}")
    if not os.path.exists(META_FILE):
        raise FileNotFoundError(f"Metadata not found: {META_FILE}")

    rf_model = joblib.load(MODEL_FILE)
    rf_meta = joblib.load(META_FILE)

    feature_cols = rf_meta["feature_cols"]
    leak_cols = rf_meta["leak_cols"]
    log10_cols = rf_meta["log10_cols"]

    df = pd.read_excel(excel_path)
    print(f"Loaded: {df.shape[0]} rows, {df.shape[1]} columns")

    for col in leak_cols:
        if col in df.columns:
            df.drop(columns=[col], inplace=True)
            print(f"  Dropped: {col}")

    has_type_col = TEST_TYPE_COL in df.columns
    has_all_binary = all(c in df.columns for c in BINARY_TYPE_COLS)

    if has_type_col and not has_all_binary:
        for bc in BINARY_TYPE_COLS:
            df[bc] = 0
        for idx, val in df[TEST_TYPE_COL].items():
            if isinstance(val, str):
                mapped = TYPE_TO_BINARY.get(val.strip().upper())
                if mapped:
                    df.at[idx, mapped] = 1
        df.drop(columns=[TEST_TYPE_COL], inplace=True)
        print(f"  One-hot encoded '{TEST_TYPE_COL}' -> {BINARY_TYPE_COLS}")
    elif has_type_col and has_all_binary:
        df.drop(columns=[TEST_TYPE_COL], inplace=True)
        print(f"  Dropped '{TEST_TYPE_COL}' (binary already present)")

    bad_mask = pd.Series(False, index=df.index)
    bad_reason = pd.Series("", index=df.index)

    raw_required = [
        "LL (%)", "PI (%)", "LI", "sv' (kPa)", "sp' (kPa)", "St", "Bq",
        "(qt-sv)/sv'", "(qt-u2)/sv'", "OCR", "w (%)", "qt (kPa)",
        "sv (kPa)", "u2 (kPa)", "su_test_CAUC", "su_test_DSS",
        "su_test_UC", "su_test_VST"
    ]
    check_cols = [c for c in raw_required if c in df.columns]
    if check_cols:
        nan_mask = df[check_cols].isnull().any(axis=1)
        if nan_mask.any():
            bad_mask |= nan_mask
            bad_reason[nan_mask] = "Data missing"
            print(f"  WARNING: {nan_mask.sum()} row(s) missing data -> 'Data missing'")

    if all(c in df.columns for c in BINARY_TYPE_COLS):
        zero_type = (df[BINARY_TYPE_COLS].sum(axis=1) == 0) & ~bad_mask
        if zero_type.any():
            bad_mask |= zero_type
            bad_reason[zero_type] = "Unknown test type"
            print(f"  WARNING: {zero_type.sum()} row(s) unknown test type -> 'Unknown test type'")

    df_valid = df[~bad_mask].copy()

    if len(df_valid) > 0:
        for col in log10_cols:
            if col in df_valid.columns and col != "su(mob) (kPa)":
                bad = df_valid[col] <= 0
                if bad.any():
                    orig_idx = df_valid.index[bad].tolist()
                    print(f"  WARNING: {col} has {bad.sum()} row(s) <= 0 at rows {orig_idx} -> 'Data missing'")
                    bad_mask.loc[orig_idx] = True
                    bad_reason.loc[orig_idx] = "Data missing"
                    df_valid = df_valid[~df_valid.index.isin(orig_idx)].copy()
                if len(df_valid) > 0 and col in df_valid.columns:
                    df_valid[f"log10_{col}"] = np.log10(df_valid[col])
                    print(f"  Created log10_{col}")

    if len(df_valid) > 0:
        missing = set(feature_cols) - set(df_valid.columns)
        if missing:
            raise ValueError(
                f"Missing {len(missing)} required column(s):\n  {missing}\n\n"
                f"Your file must contain these columns (exact names):\n  "
                + "\n  ".join(feature_cols)
            )

    if len(df_valid) > 0:
        X = df_valid[feature_cols].values
        su_log10 = rf_model.predict(X)
        su_kPa = 10 ** su_log10
        print(f"\nPredicted {len(su_kPa)} / {len(df)} valid samples.")
        print(f"  su(mob) range: {su_kPa.min():.2f} ~ {su_kPa.max():.2f} kPa")
        print(f"  su(mob) mean:  {su_kPa.mean():.2f} kPa")
    else:
        su_kPa = np.array([])
        print("\nNo valid samples to predict.")

    df_out = df.copy()
    result = pd.Series(np.nan, index=df_out.index, dtype=object)

    for label in ["Data missing", "Unknown test type"]:
        m = bad_reason == label
        if m.any():
            result[m] = label

    if len(df_valid) > 0:
        result[df_valid.index] = np.round(su_kPa, 2)

    df_out["su(mob)_predicted (kPa)"] = result

    base, ext = os.path.splitext(excel_path)
    out_path = base + "_predicted" + ext
    df_out.to_excel(out_path, index=False)

    summary = []
    if len(df_valid) > 0:
        summary.append(f"predicted: {len(df_valid)}")
    n_missing = (bad_reason == "Data missing").sum()
    if n_missing:
        summary.append(f"Data missing: {n_missing}")
    n_unknown = (bad_reason == "Unknown test type").sum()
    if n_unknown:
        summary.append(f"Unknown test type: {n_unknown}")
    print(f"  Saved to: {out_path} ({', '.join(summary)})")
    return su_kPa


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python predict_new_data.py <your_excel_file.xlsx>")
        print("\nExample: python predict_new_data.py borehole_data.xlsx")
        sys.exit(1)
    predict(sys.argv[1])
