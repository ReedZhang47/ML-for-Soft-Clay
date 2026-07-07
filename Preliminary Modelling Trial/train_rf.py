"""Task 7: RF baseline on data.xlsx and data_no_collinear.xlsx.
Usage: python train_rf.py <original.xlsx> <data.xlsx> [results.txt]
"""
import sys
import os
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import GroupKFold
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

if len(sys.argv) < 3 or len(sys.argv) > 4:
    print(f"Usage: python {sys.argv[0]} <original.xlsx> <data.xlsx> [results.txt]")
    print("  original.xlsx : unfiltered source file with Site ID column (for GroupKFold groups)")
    print("  data.xlsx      : processed data file (data_no_collinear.xlsx expected in same dir)")
    print("  results.txt    : optional output file (default: results.txt in data dir)")
    sys.exit(1)
ORIG = sys.argv[1]
DATA_FILE = sys.argv[2]
BASE = os.path.dirname(DATA_FILE)
OUT_FILE = sys.argv[3] if len(sys.argv) > 3 else os.path.join(BASE, "results.txt")

_log_fh = open(OUT_FILE, "w", encoding="utf-8")
def tee_print(*args, **kwargs):
    print(*args, **kwargs)
    print(*args, **kwargs, file=_log_fh)

#   Recover Site ID groups from original
orig = pd.read_excel(ORIG)
cols_d_to_u = orig.columns[3:21]
mask = orig[cols_d_to_u].notna().all(axis=1)
groups = orig.loc[mask, "Site ID"].values

files = {
    f"{os.path.basename(DATA_FILE)} (with collinear)": DATA_FILE,
    "data_no_collinear.xlsx":     os.path.join(BASE, "data_no_collinear.xlsx"),
}

for label, fname in files.items():
    df = pd.read_excel(fname, sheet_name="Data")

    target_col = "log10_su(mob) (kPa)"
    exclude = ["su(mob) (kPa)", target_col]
    feature_cols = [c for c in df.columns if c not in exclude]

    X = df[feature_cols].values
    y = df[target_col].values

    rf = RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1)
    gkf = GroupKFold(n_splits=5)

    fold_r2, fold_rmse, fold_mae = [], [], []

    tee_print(f"\n{'='*60}")
    tee_print(f"  {label}")
    tee_print(f"  Features: {len(feature_cols)}  |  N: {len(y)}  |  Sites: {len(np.unique(groups))}")
    tee_print(f"{'='*60}")

    for fold, (tr, te) in enumerate(gkf.split(X, y, groups)):
        rf.fit(X[tr], y[tr])
        yp_log = rf.predict(X[te])

        r2 = r2_score(y[te], yp_log)
        fold_r2.append(r2)

        yt_kpa = 10 ** y[te]
        yp_kpa = 10 ** yp_log
        rmse = np.sqrt(mean_squared_error(yt_kpa, yp_kpa))
        mae  = mean_absolute_error(yt_kpa, yp_kpa)
        fold_rmse.append(rmse)
        fold_mae.append(mae)

        tr_sites = np.unique(groups[tr])
        te_sites = np.unique(groups[te])
        tee_print(f"  Fold {fold+1}: test={list(te_sites)}  "
                  f"|  R2={r2:+.4f}  RMSE={rmse:.2f}  MAE={mae:.2f}")

    tee_print(f"  {'-'*50}")
    tee_print(f"  Mean  R2  = {np.mean(fold_r2):+.4f}  \u00b1 {np.std(fold_r2):.4f}")
    tee_print(f"  Mean  RMSE = {np.mean(fold_rmse):.2f}  \u00b1 {np.std(fold_rmse):.2f} kPa")
    tee_print(f"  Mean  MAE  = {np.mean(fold_mae):.2f}  \u00b1 {np.std(fold_mae):.2f} kPa")

    # Feature importance
    rf.fit(X, y)
    idx = np.argsort(rf.feature_importances_)[::-1]
    tee_print(f"\n  Top-10 Feature Importances:")
    for rank, i in enumerate(idx[:10], 1):
        tee_print(f"    {rank:2d}. {feature_cols[i]:30s} {rf.feature_importances_[i]:.4f}")

tee_print(f"\nResults saved to: {OUT_FILE}")
_log_fh.close()
