import sys
import os
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import KFold
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

# ============================================================
# Configuration
# ============================================================
if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} <data_cleaned.xlsx>")
    sys.exit(1)
DATA_FILE = sys.argv[1]
OUTPUT_EXCEL = os.path.join(os.path.dirname(DATA_FILE), "rf_tuning_results.xlsx")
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
    _f.write(f"=== rf_tuning.py ===\n")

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
# 1. Load data
# ============================================================
df = pd.read_excel(DATA_FILE)
exclude_cols = [TARGET, TARGET_ORIG]
feature_cols = [c for c in df.columns if c not in exclude_cols]
X = df[feature_cols].values
y_log10 = df[TARGET].values
print(f"Data: {len(y_log10)} samples, {len(feature_cols)} features")

# ============================================================
# 2. Helper: evaluate one parameter combo with 5-fold CV
# ============================================================
def evaluate_params(**kwargs):
    """Run 5-fold CV with given RF params. Returns dict with per-fold and overall metrics."""
    params = {"random_state": RANDOM_STATE, "n_jobs": -1}
    params.update(kwargs)

    rf = RandomForestRegressor(**params)
    kf = KFold(n_splits=N_FOLDS, shuffle=True, random_state=RANDOM_STATE)

    folds_data = []
    all_y_pred_log10 = np.zeros_like(y_log10)

    for fold_idx, (train_idx, test_idx) in enumerate(kf.split(X), start=1):
        X_train, X_test = X[train_idx], X[test_idx]
        y_train, y_test = y_log10[train_idx], y_log10[test_idx]

        rf.fit(X_train, y_train)
        y_pred = rf.predict(X_test)
        all_y_pred_log10[test_idx] = y_pred

        r2 = r2_score(y_test, y_pred)

        y_test_orig = 10 ** y_test
        y_pred_orig = 10 ** y_pred
        rmse = np.sqrt(mean_squared_error(y_test_orig, y_pred_orig))
        mae = mean_absolute_error(y_test_orig, y_pred_orig)

        folds_data.append({
            "fold": fold_idx,
            "r2_log10": round(r2, 4),
            "rmse_kPa": round(rmse, 2),
            "mae_kPa": round(mae, 2),
        })

    r2_overall = r2_score(y_log10, all_y_pred_log10)
    y_orig_all = 10 ** y_log10
    y_pred_orig_all = 10 ** all_y_pred_log10
    rmse_overall = np.sqrt(mean_squared_error(y_orig_all, y_pred_orig_all))
    mae_overall = mean_absolute_error(y_orig_all, y_pred_orig_all)

    overall = {
        "r2_log10": round(r2_overall, 4),
        "rmse_kPa": round(rmse_overall, 2),
        "mae_kPa": round(mae_overall, 2),
    }

    return {"folds": folds_data, "overall": overall}


def write_sheet(ws, sheet_title, param_dict, result):
    """Write one parameter trial result into a worksheet with nice formatting."""
    header_font = Font(bold=True, size=11)
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font_white = Font(bold=True, size=11, color="FFFFFF")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )
    center_align = Alignment(horizontal="center")

    row = 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
    ws.cell(row=row, column=1, value=sheet_title).font = Font(bold=True, size=13)
    row += 2

    ws.cell(row=row, column=1, value="Parameters").font = header_font
    row += 1
    for key, val in param_dict.items():
        ws.cell(row=row, column=1, value=key).font = Font(bold=True)
        ws.cell(row=row, column=2, value=str(val))
        row += 1
    row += 1

    headers = ["Fold", "R2 (log10)", "RMSE (kPa)", "MAE (kPa)"]
    for ci, h in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=ci, value=h)
        cell.font = header_font_white
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
    row += 1

    for fd in result["folds"]:
        vals = [fd["fold"], fd["r2_log10"], fd["rmse_kPa"], fd["mae_kPa"]]
        for ci, v in enumerate(vals, start=1):
            cell = ws.cell(row=row, column=ci, value=v)
            cell.alignment = center_align
            cell.border = thin_border
        row += 1

    overall = result["overall"]
    ov_vals = ["Overall", overall["r2_log10"], overall["rmse_kPa"], overall["mae_kPa"]]
    for ci, v in enumerate(ov_vals, start=1):
        cell = ws.cell(row=row, column=ci, value=v)
        cell.font = Font(bold=True)
        cell.alignment = center_align
        cell.border = thin_border
    row += 2

    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 14
    ws.column_dimensions["D"].width = 14

    return result["overall"]["r2_log10"]


# ============================================================
# 3. Step 1: n_estimators
# ============================================================
print("\n" + "=" * 60)
print("STEP 1: n_estimators")
print("=" * 60)

wb = Workbook()
wb.remove(wb.active)

step1_results = {}
for n in [100, 200, 300, 500]:
    print(f"  n_estimators={n} ...", end=" ")
    res = evaluate_params(n_estimators=n)
    ws = wb.create_sheet(title=f"n_estimators={n}")
    score = write_sheet(ws, f"n_estimators = {n}", {"n_estimators": n}, res)
    step1_results[n] = score
    print(f"R2={score:.4f}")

best_n_estimators = max(step1_results, key=step1_results.get)
print(f"  => Best: n_estimators={best_n_estimators} (R2={step1_results[best_n_estimators]:.4f})")

# ============================================================
# 4. Step 2: max_depth
# ============================================================
print("\n" + "=" * 60)
print("STEP 2: max_depth")
print("=" * 60)

step2_results = {}
for d in [5, 10, 15, 20, None]:
    label = str(d) if d is not None else "None"
    print(f"  max_depth={label} ...", end=" ")
    res = evaluate_params(n_estimators=best_n_estimators, max_depth=d)
    ws = wb.create_sheet(title=f"max_depth={label}")
    score = write_sheet(ws, f"max_depth = {label}  (n_estimators={best_n_estimators})",
                        {"n_estimators": best_n_estimators, "max_depth": label}, res)
    step2_results[label] = score
    print(f"R2={score:.4f}")

best_max_depth_str = max(step2_results, key=step2_results.get)
best_max_depth = None if best_max_depth_str == "None" else int(best_max_depth_str)
print(f"  => Best: max_depth={best_max_depth_str} (R2={step2_results[best_max_depth_str]:.4f})")

# ============================================================
# 5. Step 3: min_samples_leaf x min_samples_split
# ============================================================
print("\n" + "=" * 60)
print("STEP 3: min_samples_leaf x min_samples_split")
print("=" * 60)

step3_results = {}
for msl in [1, 3, 5, 10]:
    for mss in [2, 5, 10]:
        print(f"  min_samples_leaf={msl}, min_samples_split={mss} ...", end=" ")
        res = evaluate_params(
            n_estimators=best_n_estimators,
            max_depth=best_max_depth,
            min_samples_leaf=msl,
            min_samples_split=mss,
        )
        ws = wb.create_sheet(title=f"leaf={msl}_split={mss}")
        score = write_sheet(ws,
                            f"min_samples_leaf={msl}, min_samples_split={mss}  "
                            f"(n_estimators={best_n_estimators}, max_depth={best_max_depth_str})",
                            {"n_estimators": best_n_estimators, "max_depth": best_max_depth_str,
                             "min_samples_leaf": msl, "min_samples_split": mss},
                            res)
        step3_results[(msl, mss)] = score
        print(f"R2={score:.4f}")

best_leaf, best_split = max(step3_results, key=step3_results.get)
print(f"  => Best: min_samples_leaf={best_leaf}, min_samples_split={best_split} "
      f"(R2={step3_results[(best_leaf, best_split)]:.4f})")

# ============================================================
# 6. Step 4: max_features
# ============================================================
print("\n" + "=" * 60)
print("STEP 4: max_features")
print("=" * 60)

step4_results = {}
for mf in [0.5, 0.7, "sqrt", "log2"]:
    print(f"  max_features={mf} ...", end=" ")
    res = evaluate_params(
        n_estimators=best_n_estimators,
        max_depth=best_max_depth,
        min_samples_leaf=best_leaf,
        min_samples_split=best_split,
        max_features=mf,
    )
    ws = wb.create_sheet(title=f"max_features={mf}")
    score = write_sheet(ws,
                        f"max_features = {mf}  "
                        f"(n_estimators={best_n_estimators}, max_depth={best_max_depth_str}, "
                        f"min_samples_leaf={best_leaf}, min_samples_split={best_split})",
                        {"n_estimators": best_n_estimators, "max_depth": best_max_depth_str,
                         "min_samples_leaf": best_leaf, "min_samples_split": best_split,
                         "max_features": str(mf)},
                        res)
    step4_results[mf] = score
    print(f"R2={score:.4f}")

best_max_features = max(step4_results, key=step4_results.get)
print(f"  => Best: max_features={best_max_features} (R2={step4_results[best_max_features]:.4f})")

# ============================================================
# 7. Summary sheet
# ============================================================
print("\n" + "=" * 60)
print("FINAL SUMMARY")
print("=" * 60)

best_params = {
    "n_estimators": best_n_estimators,
    "max_depth": best_max_depth,
    "min_samples_leaf": best_leaf,
    "min_samples_split": best_split,
    "max_features": best_max_features,
}

ws = wb.create_sheet(title="SUMMARY")
ws.sheet_properties.tabColor = "4472C4"

row = 1
ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=3)
ws.cell(row=row, column=1, value="Random Forest Hyperparameter Tuning - Summary").font = Font(bold=True, size=14, color="1F4E79")
row += 2

ws.cell(row=row, column=1, value="Best Hyperparameters").font = Font(bold=True, size=12)
row += 1
for key, val in best_params.items():
    ws.cell(row=row, column=1, value=key).font = Font(bold=True)
    ws.cell(row=row, column=2, value=str(val))
    row += 1
row += 1

steps = [
    ("Step 1: n_estimators", step1_results, best_n_estimators),
    ("Step 2: max_depth", step2_results, best_max_depth_str),
    ("Step 3: min_samples_leaf x min_samples_split", step3_results, f"leaf={best_leaf}, split={best_split}"),
    ("Step 4: max_features", step4_results, best_max_features),
]

for step_name, results_dict, best_val in steps:
    ws.cell(row=row, column=1, value=step_name).font = Font(bold=True, size=11, color="2E75B6")
    row += 1
    header_fill = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
    for ci, h in enumerate(["Value", "R2 (log10)"], start=1):
        cell = ws.cell(row=row, column=ci, value=h)
        cell.font = Font(bold=True)
        cell.fill = header_fill
    row += 1

    if "Step 3" in step_name and False:
        pass
    elif step_name.startswith("Step 3"):
        for (msl, mss), score in sorted(results_dict.items(), key=lambda x: -x[1]):
            val_str = f"leaf={msl}, split={mss}"
            ws.cell(row=row, column=1, value=val_str)
            ws.cell(row=row, column=2, value=score)
            if (msl, mss) == (best_leaf, best_split):
                for ci in [1, 2]:
                    ws.cell(row=row, column=ci).font = Font(bold=True, color="C00000")
            row += 1
    else:
        for val, score in sorted(results_dict.items(), key=lambda x: -x[1]):
            ws.cell(row=row, column=1, value=str(val))
            ws.cell(row=row, column=2, value=score)
            if str(val) == str(best_val):
                for ci in [1, 2]:
                    ws.cell(row=row, column=ci).font = Font(bold=True, color="C00000")
            row += 1
    row += 1

print("  Running final evaluation with best params ...", end=" ")
final_res = evaluate_params(**best_params)
print(f"R2={final_res['overall']['r2_log10']:.4f}, "
      f"RMSE={final_res['overall']['rmse_kPa']:.2f} kPa, "
      f"MAE={final_res['overall']['mae_kPa']:.2f} kPa")

ws.column_dimensions["A"].width = 35
ws.column_dimensions["B"].width = 20
wb.move_sheet("SUMMARY", offset=-len(wb.sheetnames) + 1)
wb.save(OUTPUT_EXCEL)

print(f"\nSaved tuning results to: {OUTPUT_EXCEL}")
print(f"Total sheets: {len(wb.sheetnames)}")

print(f"\nBest Parameters:")
for k, v in best_params.items():
    print(f"  {k} = {v}")
print(f"\nFinal CV Metrics (best params):")
print(f"  R2 (log10) = {final_res['overall']['r2_log10']:.4f}")
print(f"  RMSE       = {final_res['overall']['rmse_kPa']:.2f} kPa")
print(f"  MAE        = {final_res['overall']['mae_kPa']:.2f} kPa")
