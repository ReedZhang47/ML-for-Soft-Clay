"""
Random Forest Leave-One-Out cross-validation on data.xlsx to evaluate St imputation.
Also computes feature importance from the full model.
Output: rf_validation_results.xlsx
"""

import openpyxl, math, sys, os
import numpy as np
from sklearn.ensemble import RandomForestRegressor

if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} <input.xlsx>")
    sys.exit(1)
INPUT = sys.argv[1]
OUTPUT = os.path.join(os.path.dirname(INPUT), "rf_validation_results.xlsx")

# Load data
wb = openpyxl.load_workbook(INPUT)
ws = wb.active
headers = [cell.value for cell in ws[1]]
rows_data = []
for row in ws.iter_rows(min_row=2, values_only=True):
    rows_data.append(list(row))

# Remove outliers
if len(rows_data) == 97:
    outlier_indices = {0, 2, 9, 14, 15, 22, 33, 41, 44, 76}
    rows_data = [r for i, r in enumerate(rows_data) if i not in outlier_indices]
    print(f"Removed {97 - len(rows_data)} outliers ({len(rows_data)} rows remaining)")
else:
    print("Please enter the original table")
    sys.exit(1)

st_idx = 6
feature_indices = [i for i in range(len(headers)) if i != st_idx]
feature_names = [headers[i] for i in feature_indices]

X = np.array([[row[i] for i in feature_indices] for row in rows_data])
y_true = np.array([row[st_idx] for row in rows_data])
n = len(X)

# Leave-One-Out CV
N_ESTIMATORS = 100
RANDOM_STATE = 42

y_pred = np.zeros(n)
for i in range(n):
    X_train = np.delete(X, i, axis=0)
    y_train = np.delete(y_true, i)
    X_test = X[i:i + 1]

    rf = RandomForestRegressor(n_estimators=N_ESTIMATORS, random_state=RANDOM_STATE)
    rf.fit(X_train, y_train)
    y_pred[i] = rf.predict(X_test)[0]

# Metrics
rmse = math.sqrt(np.mean((y_true - y_pred) ** 2))
mae  = np.mean(np.abs(y_true - y_pred))
mape = np.mean(np.abs((y_true - y_pred) / np.maximum(np.abs(y_true), 1e-6))) * 100
r2   = 1 - np.sum((y_true - y_pred) ** 2) / np.sum((y_true - np.mean(y_true)) ** 2)

print("=== Random Forest Leave-One-Out Validation ===")
print(f"RMSE: {rmse:.4f}")
print(f"MAE:  {mae:.4f}")
print(f"MAPE: {mape:.2f}%")
print(f"R2:   {r2:.4f}")

# Feature importance (full model)
rf_full = RandomForestRegressor(n_estimators=N_ESTIMATORS, random_state=RANDOM_STATE)
rf_full.fit(X, y_true)
importances = rf_full.feature_importances_
sorted_idx = np.argsort(importances)[::-1]

print("\nTop 10 feature importances:")
for idx in sorted_idx[:10]:
    print(f"  {feature_names[idx]:20s}: {importances[idx]:.4f}")

# Write output workbook
out_wb = openpyxl.Workbook()

ws1 = out_wb.active
ws1.title = "RF Validation"
ws1.append(["Row", "St_True", "St_Predicted", "Absolute_Error", "Relative_Error_%"])
for i in range(n):
    abs_err = abs(float(y_true[i]) - float(y_pred[i]))
    rel_err = abs_err / max(abs(float(y_true[i])), 1e-6) * 100
    ws1.append([i + 1, float(y_true[i]), float(y_pred[i]), abs_err, rel_err])

ws2 = out_wb.create_sheet("RF Metrics")
ws2.append(["Metric", "Value"])
ws2.append(["RMSE", rmse])
ws2.append(["MAE", mae])
ws2.append(["MAPE (%)", mape])
ws2.append(["R2", r2])
ws2.append(["Samples", n])
ws2.append(["St_Min", float(np.min(y_true))])
ws2.append(["St_Max", float(np.max(y_true))])
ws2.append(["St_Mean", float(np.mean(y_true))])
ws2.append(["n_estimators", N_ESTIMATORS])

ws3 = out_wb.create_sheet("Feature Importance")
ws3.append(["Feature", "Importance"])
for idx in sorted_idx:
    ws3.append([feature_names[idx], float(importances[idx])])

out_wb.save(OUTPUT)
print(f"\nSaved to {OUTPUT}")
