import sys
import pandas as pd

if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} <input.xlsx>")
    sys.exit(1)
INPUT = sys.argv[1]

df = pd.read_excel(INPUT, sheet_name="Data")

col = "su test type"

# Report category counts
print("Category counts:")
counts = df[col].value_counts(dropna=False)
print(counts.to_string())

# Check for case-variant duplicates
unique_vals = df[col].dropna().unique()
lower_vals = [str(v).lower() for v in unique_vals]
if len(lower_vals) != len(set(lower_vals)):
    print(f"\nWARNING: case variants detected among: {sorted(unique_vals)}")
else:
    print("\nNo case-variant spelling issues detected.")

# One-hot encode
dummies = pd.get_dummies(df[col], prefix="su_test", drop_first=False)
print(f"\nDummy columns: {list(dummies.columns)}")

df = df.drop(columns=[col])
df = pd.concat([df, dummies.astype(int)], axis=1)

print(f"Shape after encoding: {df.shape}")

with pd.ExcelWriter(INPUT, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
    df.to_excel(writer, sheet_name="Data", index=False)

print("Done.  'su test type' replaced by one-hot dummies in Data sheet.")
