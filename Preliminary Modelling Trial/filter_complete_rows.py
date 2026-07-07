import sys
import os
import pandas as pd

if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} <original.xlsx>")
    sys.exit(1)
INPUT = sys.argv[1]
OUTPUT = os.path.join(os.path.dirname(INPUT), "data.xlsx")

df = pd.read_excel(INPUT)

# Columns D to U in Excel = columns at 0-based index 3 through 20 (inclusive)
cols_d_to_u = df.columns[3:21]
print(f"Columns D-U ({len(cols_d_to_u)} cols): {list(cols_d_to_u)}")

before = len(df)
df = df.dropna(subset=cols_d_to_u)
after = len(df)

print(f"Rows before: {before}")
print(f"Rows after:  {after}")
print(f"Removed:     {before - after}")

df.to_excel(OUTPUT, index=False, sheet_name="Data")
print(f"\nFiltered data ({after} rows) written to: {OUTPUT}")
