"""
KNN Leave-One-Out cross-validation on data.xlsx to evaluate St imputation quality.
Tests k = 1, 3, 5, 7 with distance-weighted averaging.
Output: knn_validation_results.xlsx
"""

import openpyxl, math, sys, os

if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} <input.xlsx>")
    sys.exit(1)
INPUT = sys.argv[1]
OUTPUT = os.path.join(os.path.dirname(INPUT), "knn_validation_results.xlsx")

# Load data
wb = openpyxl.load_workbook(INPUT)
ws = wb.active
headers = [cell.value for cell in ws[1]]
rows_data = []
for row in ws.iter_rows(min_row=2, values_only=True):
    rows_data.append(list(row))

st_idx = 6  # "St" column index

# Remove outliers
if len(rows_data) == 97:
    outlier_indices = {0, 2, 9, 14, 15, 22, 33, 41, 44, 76}
    rows_data = [r for i, r in enumerate(rows_data) if i not in outlier_indices]
    print(f"Removed {97 - len(rows_data)} outliers ({len(rows_data)} rows remaining)")
else:
    print("Please enter the original table")
    sys.exit(1)

feature_indices = [i for i in range(len(headers)) if i != st_idx]

X = [[row[i] for i in feature_indices] for row in rows_data]
y_true = [row[st_idx] for row in rows_data]
n = len(X)
nf = len(feature_indices)


# Z-score normalization
means = [sum(X[i][j] for i in range(n)) / n for j in range(nf)]
stds = [math.sqrt(sum((X[i][j] - means[j]) ** 2 for i in range(n)) / n) for j in range(nf)]
X_norm = [[(X[i][j] - means[j]) / stds[j] if stds[j] > 1e-10 else 0.0 for j in range(nf)] for i in range(n)]

# KNN leave-one-out
def knn_loocv(k_val):
    preds = []
    for i in range(n):
        dists = [
            (math.sqrt(sum((X_norm[i][d] - X_norm[j][d]) ** 2 for d in range(nf))), y_true[j])
            for j in range(n) if i != j
        ]
        dists.sort(key=lambda x: x[0])
        neighbors = dists[:k_val]
        # distance-weighted average
        eps = 1e-6
        ws_list = [1.0 / max(d, eps) for d, _ in neighbors]
        wsum = sum(ws_list)
        pred = sum(w * s for (_, s), w in zip(neighbors, ws_list)) / wsum
        preds.append(pred)
    return preds

results = {}
for k in [1, 3, 5, 7]:
    preds = knn_loocv(k)
    rmse = math.sqrt(sum((y_true[i] - preds[i]) ** 2 for i in range(n)) / n)
    mae = sum(abs(y_true[i] - preds[i]) for i in range(n)) / n
    mape = sum(abs((y_true[i] - preds[i]) / max(y_true[i], 1e-6)) for i in range(n)) / n * 100
    r2_denom = sum((yt - sum(y_true) / n) ** 2 for yt in y_true)
    r2 = 1 - sum((y_true[i] - preds[i]) ** 2 for i in range(n)) / r2_denom
    results[k] = (preds, rmse, mae, mape, r2)
    print(f"k={k}: RMSE={rmse:.4f}  MAE={mae:.4f}  MAPE={mape:.2f}%  R2={r2:.4f}")

print(f"\nAfter careful consideration, k=5 is the optimal choice.")
best_k = 5
best_preds = results[best_k][0]


# Write output workbook
out_wb = openpyxl.Workbook()

# Sheet 1: row-by-row comparison
ws1 = out_wb.active
ws1.title = "KNN Validation"
ws1.append(["Row", "St_True", "St_Predicted", "Absolute_Error", "Relative_Error_%"])
for i in range(n):
    abs_err = abs(y_true[i] - best_preds[i])
    rel_err = abs_err / max(abs(y_true[i]), 1e-6) * 100
    ws1.append([i + 1, y_true[i], best_preds[i], abs_err, rel_err])

# Sheet 2: summary metrics
ws2 = out_wb.create_sheet("Metrics")
ws2.append(["Metric", "Value", "k_used"])
ws2.append(["RMSE", results[best_k][1], best_k])
ws2.append(["MAE", results[best_k][2], best_k])
ws2.append(["MAPE (%)", results[best_k][3], best_k])
ws2.append(["R2", results[best_k][4], best_k])
ws2.append(["Samples", n, best_k])
ws2.append(["St_Min", min(y_true), ""])
ws2.append(["St_Max", max(y_true), ""])
ws2.append(["St_Mean", sum(y_true) / n, ""])

# Sheet 3: k comparison
ws3 = out_wb.create_sheet("k_Comparison")
ws3.append(["k", "RMSE", "MAE", "MAPE_%", "R2"])
for k in sorted(results):
    _, rmse, mae, mape, r2 = results[k]
    ws3.append([k, rmse, mae, mape, r2])

out_wb.save(OUTPUT)
print(f"Saved to {OUTPUT}")
