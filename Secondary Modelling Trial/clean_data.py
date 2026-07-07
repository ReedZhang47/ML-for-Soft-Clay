import pandas as pd
import numpy as np
import sys
import os

# ============================================================
# Configuration
# ============================================================
if len(sys.argv) < 2:
    print(f"Usage: python {sys.argv[0]} <input.xlsx>")
    sys.exit(1)
INPUT_FILE = sys.argv[1]
OUTPUT_FILE = os.path.join(os.path.dirname(INPUT_FILE), "data_cleaned.xlsx")

TARGET = "su(mob) (kPa)"
LEAK_COLS = ["su(mob)/sv'", "su(mob)/sp'"]
LOG10_COLS = ["qt (kPa)", "sv' (kPa)", "sp' (kPa)", "sv (kPa)", "su(mob) (kPa)"]

# --- results.txt tee output ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_FILE = os.path.join(SCRIPT_DIR, "results.txt")

_file_exists = os.path.exists(RESULTS_FILE)
_mode = "a" if _file_exists else "w"

with open(RESULTS_FILE, _mode, encoding="utf-8") as _f:
    if _file_exists:
        _f.write("\n")
    _f.write(f"=== clean_data.py ===\n")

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
df = pd.read_excel(INPUT_FILE)
print(f"Loaded: {df.shape[0]} rows, {df.shape[1]} columns")

# ============================================================
# 2. Drop leak columns
# ============================================================
for col in LEAK_COLS:
    if col in df.columns:
        df.drop(columns=[col], inplace=True)
        print(f"Dropped leak column: {col}")
    else:
        print(f"WARNING: leak column not found: {col}")

# ============================================================
# 3. Log10 transform
# ============================================================
rows_before = len(df)
for col in LOG10_COLS:
    if col not in df.columns:
        print(f"WARNING: column not found, skipping log10: {col}")
        continue

    bad_mask = df[col] <= 0
    if bad_mask.any():
        bad_idxs = df.index[bad_mask].tolist()
        print(f"WARNING: {col} has {bad_mask.sum()} row(s) <= 0 at indices {bad_idxs}, deleting them.")
        df = df[~bad_mask].copy()

    log10_col = f"log10_{col}"
    df[log10_col] = np.log10(df[col])
    print(f"Created {log10_col}")

rows_after = len(df)
print(f"Rows: {rows_before} -> {rows_after} (deleted {rows_before - rows_after})")

# ============================================================
# 4. Reorder columns: target and log10_target last
# ============================================================
log10_target = f"log10_{TARGET}"
all_cols = df.columns.tolist()

for c in [TARGET, log10_target]:
    if c in all_cols:
        all_cols.remove(c)

final_cols = all_cols + [TARGET, log10_target]
df = df[final_cols]

print(f"\nFinal columns ({len(final_cols)}):")
for i, c in enumerate(final_cols):
    print(f"  [{i}] {c}")

# ============================================================
# 5. Save
# ============================================================
df.to_excel(OUTPUT_FILE, index=False)
print(f"\nSaved cleaned data to: {OUTPUT_FILE}")
print(f"Shape: {df.shape}")
