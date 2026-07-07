"""
KNN (k=5) imputation of the missing St column in data2.xlsx using data1.xlsx as reference.
Vertically merges data1 + imputed data2 and saves as data3.xlsx.
"""

import openpyxl, math, sys, os

if len(sys.argv) < 3:
    print(f"Usage: python {sys.argv[0]} <data1.xlsx> <data2.xlsx>")
    print("  data1.xlsx : reference data with complete St column")
    print("  data2.xlsx : data with missing St to impute")
    sys.exit(1)
DATA1 = sys.argv[1]
DATA2 = sys.argv[2]
DATA3 = os.path.join(os.path.dirname(DATA2), "data3.xlsx")
K     = 5

# Load data1 (reference, complete St)
wb1 = openpyxl.load_workbook(DATA1)
ws1 = wb1.active
headers = [cell.value for cell in ws1[1]]
rows1 = []
for row in ws1.iter_rows(min_row=2, values_only=True):
    rows1.append(list(row))

# Load data2 (missing St)
wb2 = openpyxl.load_workbook(DATA2)
ws2 = wb2.active
rows2 = []
for row in ws2.iter_rows(min_row=2, values_only=True):
    rows2.append(list(row))

# Validate input tables have matching column counts
if not rows2 or len(headers) != len(rows2[0]):
    print("ERROR: data1 and data2 have different column counts. Please use the correct table.")
    sys.exit(1)

st_idx = 6
feature_indices = [i for i in range(len(headers)) if i != st_idx]
nf = len(feature_indices)

# Prepare reference (data1 features + St) and normalize
X_ref = [[r[i] for i in feature_indices] for r in rows1]
y_ref = [r[st_idx] for r in rows1]
n_ref = len(X_ref)

means = [sum(X_ref[i][j] for i in range(n_ref)) / n_ref for j in range(nf)]
stds  = [math.sqrt(sum((X_ref[i][j] - means[j]) ** 2 for i in range(n_ref)) / n_ref) for j in range(nf)]
X_ref_norm = [
    [(X_ref[i][j] - means[j]) / stds[j] if stds[j] > 1e-10 else 0.0 for j in range(nf)]
    for i in range(n_ref)
]

# Impute St for data2 using KNN (distance-weighted)
imputed_count = 0
for row in rows2:
    if row[st_idx] is None:
        query = [
            (row[i] - means[j]) / stds[j] if stds[j] > 1e-10 else 0.0
            for j, i in enumerate(feature_indices)
        ]
        dists = []
        for j in range(n_ref):
            dist = math.sqrt(sum((query[d] - X_ref_norm[j][d]) ** 2 for d in range(nf)))
            dists.append((dist, y_ref[j]))
        dists.sort(key=lambda x: x[0])
        neighbors = dists[:K]

        eps = 1e-6
        ws_list = [1.0 / max(d, eps) for d, _ in neighbors]
        wsum = sum(ws_list)
        imputed_st = sum(w * s for (_, s), w in zip(neighbors, ws_list)) / wsum

        row[st_idx] = imputed_st
        imputed_count += 1

print(f"Imputed {imputed_count} St values in data2 using KNN (k={K})")

# Merge and save
all_rows = rows1 + rows2
print(f"data1: {len(rows1)} rows  +  data2: {len(rows2)} rows  =  merged: {len(all_rows)} rows")

out_wb = openpyxl.Workbook()
out_ws = out_wb.active
out_ws.title = "data3"
out_ws.append(headers)
for row in all_rows:
    out_ws.append(row)
out_wb.save(DATA3)

# Quick stats
imputed_vals = [row[st_idx] for row in rows2]
print(f"\nImputed St stats: min={min(imputed_vals):.4f}  max={max(imputed_vals):.4f}  mean={sum(imputed_vals)/len(imputed_vals):.4f}")
print(f"Reference St stats: min={min(y_ref):.4f}  max={max(y_ref):.4f}  mean={sum(y_ref)/len(y_ref):.4f}")
print(f"\nSaved to {DATA3}")