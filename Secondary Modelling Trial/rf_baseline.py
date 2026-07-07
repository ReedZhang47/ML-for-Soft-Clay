import sys
import os
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import KFold
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

# ============================================================
# Configuration
# ============================================================
if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} <data_cleaned.xlsx>")
    sys.exit(1)
DATA_FILE = sys.argv[1]
TARGET = "log10_su(mob) (kPa)"
TARGET_ORIG = "su(mob) (kPa)"
N_FOLDS = 5
RANDOM_STATE = 42

# --- results.txt tee output ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_FILE = os.path.join(SCRIPT_DIR, "results.txt")

_file_exists = os.path.exists(RESULTS_FILE)
_mode = "a" if _file_exists else "w"

with open(RESULTS_FILE, _mode, encoding="utf-8") as _f:
    if _file_exists:
        _f.write("\n")
    _f.write(f"=== rf_baseline.py ===\n")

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

# ============================================================
# 1. Load data & split X / y
# ============================================================
df = pd.read_excel(DATA_FILE)
exclude_cols = [TARGET, TARGET_ORIG]
feature_cols = [c for c in df.columns if c not in exclude_cols]
X = df[feature_cols].values
y_log10 = df[TARGET].values
print(f"Features: {len(feature_cols)}  |  Samples: {len(y_log10)}")

# ============================================================
# 2. Random Forest with default hyperparameters
# ============================================================
rf = RandomForestRegressor(random_state=RANDOM_STATE, n_jobs=-1)
print(f"\nRandomForestRegressor defaults:")
print(f"  n_estimators={rf.n_estimators}, max_depth={rf.max_depth}")
print(f"  min_samples_split={rf.min_samples_split}, min_samples_leaf={rf.min_samples_leaf}")
print(f"  max_features={rf.max_features}, bootstrap={rf.bootstrap}")

# ============================================================
# 3. 5-fold CV - manual loop for per-fold metrics
# ============================================================
kf = KFold(n_splits=N_FOLDS, shuffle=True, random_state=RANDOM_STATE)

fold_r2_log10 = []
all_y_pred_log10 = np.zeros_like(y_log10)

print(f"\n{'='*60}")
print(f"Per-fold R2 (log10 scale)")
print(f"{'='*60}")

for fold_idx, (train_idx, test_idx) in enumerate(kf.split(X), start=1):
    X_train, X_test = X[train_idx], X[test_idx]
    y_train, y_test = y_log10[train_idx], y_log10[test_idx]

    rf.fit(X_train, y_train)
    y_pred = rf.predict(X_test)
    all_y_pred_log10[test_idx] = y_pred

    r2 = r2_score(y_test, y_pred)
    fold_r2_log10.append(r2)
    print(f"  Fold {fold_idx}: R2 = {r2:.4f}")

r2_overall_log10 = r2_score(y_log10, all_y_pred_log10)
print(f"  {'-'*40}")
print(f"  Overall R2 (log10) = {r2_overall_log10:.4f}")

# ============================================================
# 4. Back-transform to original scale (kPa) & compute RMSE/MAE
# ============================================================
y_orig = 10 ** y_log10
y_pred_orig = 10 ** all_y_pred_log10

rmse_orig = np.sqrt(mean_squared_error(y_orig, y_pred_orig))
mae_orig = mean_absolute_error(y_orig, y_pred_orig)

print(f"\n{'='*60}")
print(f"Original scale metrics (kPa) - back-transformed from log10")
print(f"{'='*60}")

kf2 = KFold(n_splits=N_FOLDS, shuffle=True, random_state=RANDOM_STATE)
for fold_idx, (train_idx, test_idx) in enumerate(kf2.split(X), start=1):
    y_test_orig = 10 ** y_log10[test_idx]
    y_pred_fold = 10 ** all_y_pred_log10[test_idx]
    rmse_fold = np.sqrt(mean_squared_error(y_test_orig, y_pred_fold))
    mae_fold = mean_absolute_error(y_test_orig, y_pred_fold)
    print(f"  Fold {fold_idx}: RMSE = {rmse_fold:6.2f} kPa  |  MAE = {mae_fold:6.2f} kPa")

print(f"  {'-'*40}")
print(f"  Overall RMSE = {rmse_orig:.2f} kPa")
print(f"  Overall MAE  = {mae_orig:.2f} kPa")

# ============================================================
# 5. Feature importance (fit on full data)
# ============================================================
rf.fit(X, y_log10)
importances = rf.feature_importances_
sorted_idx = np.argsort(importances)[::-1]

print(f"\n{'='*60}")
print(f"Feature Importance (descending)")
print(f"{'='*60}")
for rank, idx in enumerate(sorted_idx, start=1):
    bar = "#" * int(importances[idx] * 100)
    print(f"  {rank:2d}. {feature_cols[idx]:25s}  {importances[idx]:.4f}  {bar}")
