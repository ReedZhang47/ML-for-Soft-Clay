import sys
import pandas as pd
import numpy as np
from openpyxl import load_workbook
from openpyxl.styles import Font

if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} <input.xlsx>")
    sys.exit(1)
INPUT = sys.argv[1]

df = pd.read_excel(INPUT, sheet_name="Data")

# Drop leftover columns from previous pipeline steps
extra_cols = [c for c in df.columns if c.startswith("Unnamed")
              or c in ["Statistic", "LL (%).1", "PI (%).1"]]
df = df.drop(columns=extra_cols, errors="ignore")

ll = df["LL (%)"]
pi = df["PI (%)"]

# Means and standard deviations
mean_ll, std_ll = ll.mean(), ll.std(ddof=1)
mean_pi, std_pi = pi.mean(), pi.std(ddof=1)

# Standardised linear combinations  
z_ll = (ll - mean_ll) / std_ll
z_pi = (pi - mean_pi) / std_pi

df["PC1"] = (z_ll + z_pi) / np.sqrt(2)
df["PC2"] = (z_ll - z_pi) / np.sqrt(2)

# Variance explained  
var_pc1 = df["PC1"].var(ddof=1)
var_pc2 = df["PC2"].var(ddof=1)
total_var = var_pc1 + var_pc2
explained_pc1 = var_pc1 / total_var * 100
explained_pc2 = var_pc2 / total_var * 100

print(f"LL(%):  mean = {mean_ll:.4f},  std = {std_ll:.4f}")
print(f"PI(%):  mean = {mean_pi:.4f},  std = {std_pi:.4f}")
print(f"PC1 variance: {var_pc1:.4f}  ({explained_pc1:.2f}%)")
print(f"PC2 variance: {var_pc2:.4f}  ({explained_pc2:.2f}%)")
print(f"Total:        {total_var:.4f}")

# Write: clean data in "Data", summary stats in "PC_Summary"  
with pd.ExcelWriter(INPUT, engine="openpyxl") as writer:
    df.to_excel(writer, sheet_name="Data", index=False)

wb = load_workbook(INPUT)

# Remove old summary sheet if present
if "PC_Summary" in wb.sheetnames:
    del wb["PC_Summary"]

ws = wb.create_sheet("PC_Summary")
bold = Font(bold=True)

headers = ["Statistic", "LL (%)", "PI (%)", "PC1", "PC2"]
for c, h in enumerate(headers, 1):
    ws.cell(row=1, column=c, value=h).font = bold

ws.cell(row=2, column=1, value="Mean").font = bold
ws.cell(row=2, column=2, value=round(mean_ll, 4))
ws.cell(row=2, column=3, value=round(mean_pi, 4))
ws.cell(row=2, column=4, value=round(df["PC1"].mean(), 4))
ws.cell(row=2, column=5, value=round(df["PC2"].mean(), 4))

ws.cell(row=3, column=1, value="Std").font = bold
ws.cell(row=3, column=2, value=round(std_ll, 4))
ws.cell(row=3, column=3, value=round(std_pi, 4))
ws.cell(row=3, column=4, value=round(df["PC1"].std(ddof=1), 4))
ws.cell(row=3, column=5, value=round(df["PC2"].std(ddof=1), 4))

ws.cell(row=5, column=1, value="Variance").font = bold
ws.cell(row=5, column=4, value=round(var_pc1, 4))
ws.cell(row=5, column=5, value=round(var_pc2, 4))

ws.cell(row=6, column=1, value="Explained (%)").font = bold
ws.cell(row=6, column=4, value=round(explained_pc1, 2))
ws.cell(row=6, column=5, value=round(explained_pc2, 2))

ws.cell(row=7, column=1, value="Total Variance").font = bold
ws.cell(row=7, column=4, value=round(total_var, 4))

for c in range(1, 6):
    ws.column_dimensions[chr(64 + c)].width = 16

wb.save(INPUT)
print("\nExcel saved.  'Data' = clean feature table;  'PC_Summary' = statistics.")
