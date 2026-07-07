import sys
import pandas as pd

if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} <input.xlsx>")
    sys.exit(1)
INPUT = sys.argv[1]

df = pd.read_excel(INPUT)

drop_cols = [
    "su(mob)/sv'",   # leakage: derived from target
    "su(mob)/sp'",   # leakage: derived from target
    "Site ID",        # identifier
    "Country",        # identifier
    "City/location",  # identifier
]

existing = [c for c in drop_cols if c in df.columns]
missing  = [c for c in drop_cols if c not in df.columns]
if missing:
    print(f"WARNING: not found: {missing}")

before = df.shape[1]
df = df.drop(columns=existing, errors="ignore")
after = df.shape[1]

print(f"Columns before: {before}")
print(f"Columns after:  {after}")
print(f"Dropped: {existing}")
print(f"Remaining: {list(df.columns)}")

with pd.ExcelWriter(INPUT, engine="openpyxl") as writer:
    df.to_excel(writer, index=False, sheet_name="Data")
print(f"Written to: {INPUT}")
