import sys
import pandas as pd
import os

if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} <input.xlsx>")
    sys.exit(1)
DATA = sys.argv[1]

df = pd.read_excel(DATA, sheet_name="Data")

#   Replace LL + PI with PC1
df = df.drop(columns=["LL (%)", "PI (%)", "PC2"], errors="ignore")

#   Reorder 
target_cols = ["su(mob) (kPa)", "log10_su(mob) (kPa)"]
feature_cols = [c for c in df.columns if c not in target_cols]
df = df[feature_cols + target_cols]

print("Column order:")
for i, c in enumerate(df.columns, 1):
    tag = "  <-- target" if c in target_cols else ""
    print(f"  {i:2d}. {c}{tag}")

#   Save main version  
with pd.ExcelWriter(DATA, engine="openpyxl", mode="a", if_sheet_exists="replace") as w:
    df.to_excel(w, sheet_name="Data", index=False)
print(f"\nSaved: {DATA}  ({df.shape[0]} rows x {df.shape[1]} cols)")

#   Also save version without exact linear-combination columns  
collinear = ["OCR", "(qt-sv)/sv'", "(qt-u2)/sv'"]
df_nc = df.drop(columns=[c for c in collinear if c in df.columns], errors="ignore")

NOCOLL = os.path.join(os.path.dirname(DATA), "data_no_collinear.xlsx")
with pd.ExcelWriter(NOCOLL, engine="openpyxl") as w:
    df_nc.to_excel(w, sheet_name="Data", index=False)
print(f"Saved: {NOCOLL}  ({df_nc.shape[0]} rows x {df_nc.shape[1]} cols)")
print(f"  Removed: {collinear}")
