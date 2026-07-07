import sys
import numpy as np
import pandas as pd
import joblib
import os
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

# ============================================================
# Configuration
# ============================================================
if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} <data_cleaned.xlsx>")
    sys.exit(1)
DATA_FILE = sys.argv[1]
MODEL_DIR = os.path.dirname(os.path.abspath(DATA_FILE))
MODEL_FILE = os.path.join(MODEL_DIR, "rf_model.pkl")
META_FILE = os.path.join(MODEL_DIR, "rf_model_meta.pkl")

TARGET = "log10_su(mob) (kPa)"
TARGET_ORIG = "su(mob) (kPa)"
LEAK_COLS = ["su(mob)/sv'", "su(mob)/sp'"]
LOG10_COLS = ["qt (kPa)", "sv' (kPa)", "sp' (kPa)", "sv (kPa)", "su(mob) (kPa)"]
RANDOM_STATE = 42

# --- results.txt tee output ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_FILE = os.path.join(SCRIPT_DIR, "results.txt")

_file_exists = os.path.exists(RESULTS_FILE)
_mode = "a" if _file_exists else "w"

with open(RESULTS_FILE, _mode, encoding="utf-8") as _f:
    if _file_exists:
        _f.write("\n")
    _f.write(f"=== train_and_save_model.py ===\n")

class _Tee:
    def __init__(self, *files):
        self.files = files
    def write(self, obj):
        for f in self.files:
            f.write(obj)
    def flush(self):
        for f in self.files:
            f.flush()

_orig_stdout = sys.stdout
_log_fh = open(RESULTS_FILE, "a", encoding="utf-8")
sys.stdout = _Tee(_orig_stdout, _log_fh)
# --- end results.txt setup ---

# Best hyperparameters from tuning
BEST_PARAMS = {
    "n_estimators": 200,
    "max_depth": 15,
    "min_samples_leaf": 3,
    "min_samples_split": 2,
    "max_features": 0.5,
    "random_state": RANDOM_STATE,
    "n_jobs": -1,
}

# ============================================================
# 1. Load training data & prepare
# ============================================================
df = pd.read_excel(DATA_FILE)
exclude_cols = [TARGET, TARGET_ORIG]
feature_cols = [c for c in df.columns if c not in exclude_cols]
X = df[feature_cols].values
y = df[TARGET].values

print(f"Training on {len(y)} samples, {len(feature_cols)} features")

# ============================================================
# 2. Train final model on ALL data
# ============================================================
rf = RandomForestRegressor(**BEST_PARAMS)
rf.fit(X, y)
print("Model trained.")

# ============================================================
# 3. Save model & metadata
# ============================================================
joblib.dump(rf, MODEL_FILE)
print(f"Model saved to: {MODEL_FILE}")

meta = {
    "feature_cols": feature_cols,
    "leak_cols": LEAK_COLS,
    "log10_cols": LOG10_COLS,
    "best_params": BEST_PARAMS,
}
joblib.dump(meta, META_FILE)
print(f"Metadata saved to: {META_FILE}")

# ============================================================
# 4. Feature importance
# ============================================================
importances = rf.feature_importances_
sorted_idx = np.argsort(importances)[::-1]
print(f"\nFeature Importance (descending):")
for rank, idx in enumerate(sorted_idx, start=1):
    bar = "#" * int(importances[idx] * 100)
    print(f"  {rank:2d}. {feature_cols[idx]:25s}  {importances[idx]:.4f}  {bar}")

# ============================================================
# 5. predict_new() -- reusable prediction function
# ============================================================
def predict_new(excel_path, output_path=None):
    """
    Predict su(mob) (kPa) for new geotechnical data.

    Parameters
    ----------
    excel_path : str
        Path to the new .xlsx file containing the same feature columns
        as the training data (without su(mob) columns).
    output_path : str, optional
        If provided, saves a copy of the input with predictions appended.

    Returns
    -------
    su_pred : np.ndarray
        Predicted su(mob) values in kPa (original scale).
    """
    rf_model = joblib.load(MODEL_FILE)
    rf_meta = joblib.load(META_FILE)

    feat_cols = rf_meta["feature_cols"]
    leak_cols = rf_meta["leak_cols"]
    log10_cols = rf_meta["log10_cols"]

    df_new = pd.read_excel(excel_path)
    print(f"Loaded new data: {df_new.shape[0]} rows, {df_new.shape[1]} columns")

    for col in leak_cols:
        if col in df_new.columns:
            df_new.drop(columns=[col], inplace=True)
            print(f"  Dropped leak column: {col}")

    for col in log10_cols:
        if col in df_new.columns:
            if col == "su(mob) (kPa)":
                continue
            bad_mask = df_new[col] <= 0
            if bad_mask.any():
                bad_idxs = df_new.index[bad_mask].tolist()
                print(f"  WARNING: {col} has {bad_mask.sum()} row(s) <= 0 at indices {bad_idxs}, deleting them.")
                df_new = df_new[~bad_mask].copy()
            log10_col = f"log10_{col}"
            df_new[log10_col] = np.log10(df_new[col])
            print(f"  Created {log10_col}")

    missing = set(feat_cols) - set(df_new.columns)
    if missing:
        raise ValueError(f"Missing feature columns in new data: {missing}")

    X_new = df_new[feat_cols].values
    y_pred_log10 = rf_model.predict(X_new)
    y_pred_orig = 10 ** y_pred_log10

    print(f"Predicted su(mob) for {len(y_pred_orig)} samples")
    print(f"  Range: {y_pred_orig.min():.2f} ~ {y_pred_orig.max():.2f} kPa")
    print(f"  Mean:  {y_pred_orig.mean():.2f} kPa")

    if output_path is not None:
        df_out = df_new.copy()
        df_out["su(mob)_predicted (kPa)"] = y_pred_orig
        df_out.to_excel(output_path, index=False)
        print(f"Saved predictions to: {output_path}")

    return y_pred_orig


# ============================================================
# 6. Sanity check: predict on training data
# ============================================================
print(f"\n{'='*60}")
print("Sanity check: predicting on training data")
print(f"{'='*60}")
su_pred = predict_new(DATA_FILE)

y_orig_true = df[TARGET_ORIG].values
r2 = r2_score(y_orig_true, su_pred)
rmse = np.sqrt(mean_squared_error(y_orig_true, su_pred))
mae = mean_absolute_error(y_orig_true, su_pred)
print(f"\nTraining data self-prediction (optimistic -- model has seen this data):")
print(f"  R2    = {r2:.4f}")
print(f"  RMSE  = {rmse:.2f} kPa")
print(f"  MAE   = {mae:.2f} kPa")

print(f"\n{'='*60}")
print("Done. Model is ready for new data.")
print(f"Usage: su_predictions = predict_new('path/to/new_data.xlsx', output_path='results.xlsx')")
print(f"{'='*60}")
