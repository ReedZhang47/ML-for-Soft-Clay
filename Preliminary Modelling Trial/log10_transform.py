import sys
import pandas as pd
import numpy as np

if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} <input.xlsx>")
    sys.exit(1)
INPUT = sys.argv[1]

df = pd.read_excel(INPUT, sheet_name="Data")

cols_to_log = ["qt (kPa)", "sv' (kPa)", "sp' (kPa)", "sv (kPa)", "su(mob) (kPa)"]

print(f"Rows before: {len(df)}")

# Check for zero or negative values
mask_bad = pd.Series(False, index=df.index)
for c in cols_to_log:
    bad = df[c] <= 0
    if bad.any():
        for idx in df.index[bad]:
            print(f"  WARNING: row {idx}, col '{c}' = {df.loc[idx, c]} (<=0) -> deleting row")
        mask_bad |= bad

if mask_bad.any():
    df = df[~mask_bad].reset_index(drop=True)
    print(f"Deleted {mask_bad.sum()} row(s).  Remaining: {len(df)}")
else:
    print("No zero or negative values found.")

# Log10 transform
for c in cols_to_log:
    df[f"log10_{c}"] = np.log10(df[c])

print(f"\nRows after: {len(df)}")
print(f"Columns ({len(df.columns)}): {list(df.columns)}")

# Quick sanity check
for c in cols_to_log:
    log_c = f"log10_{c}"
    n_nan = df[log_c].isna().sum()
    n_inf = df[log_c].isin([np.inf, -np.inf]).sum()
    print(f"  {log_c}: min={df[log_c].min():.4f}, max={df[log_c].max():.4f}, NaN={n_nan}, Inf={n_inf}")

with pd.ExcelWriter(INPUT, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
    df.to_excel(writer, sheet_name="Data", index=False)
print(f"\nDone.  Data sheet updated with log10-transformed columns.")
