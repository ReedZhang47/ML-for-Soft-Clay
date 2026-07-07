"""
Usage: python run_all.py <original.xlsx>
original.xlsx  : the raw unfiltered table (script 1 filters it -> data.xlsx)
Output:
  data.xlsx              : filtered by step 1, then further processed by steps 2-6
  data_no_collinear.xlsx : version without collinear columns (created by step 6)
  results.txt            : RF training results (created by step 7)
"""
import subprocess
import sys
import os
import time

if len(sys.argv) != 2:
    print(f"Usage: python {sys.argv[0]} <original.xlsx>")
    sys.exit(1)

ORIG = os.path.abspath(sys.argv[1])
BASE = os.path.dirname(ORIG)
DATA = os.path.join(BASE, "data.xlsx")
RESULTS = os.path.join(BASE, "results.txt")

if not os.path.exists(ORIG):
    print(f"ERROR: file not found: {ORIG}")
    sys.exit(1)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PYTHON = sys.executable

print("=" * 60)
print(f"  Original: {ORIG}")
print(f"  Pipeline: {DATA}")
print(f"  Results:  {RESULTS}")
print("=" * 60)

t0_total = time.time()

# Steps 1: filter original -> data.xlsx
# Steps 2-6: each takes data.xlsx as input (overwrite in place)
print(f"\n>>> 1/7  filter_complete_rows  (original -> data.xlsx)")
t0 = time.time()
try:
    subprocess.run([PYTHON, os.path.join(SCRIPT_DIR, "filter_complete_rows.py"), ORIG], check=True)
except subprocess.CalledProcessError as e:
    print(f"\nFATAL: 1/7 failed with exit code {e.returncode}")
    sys.exit(e.returncode)
print(f"<<< 1/7  done ({time.time() - t0:.1f}s)")

# Steps 2-6
SCRIPTS_2_6 = [
    ("2/7  remove_leakage_and_identifiers", "remove_leakage_and_identifiers.py"),
    ("3/7  merge_ll_pi",                    "merge_ll_pi.py"),
    ("4/7  encode_su_test_type",            "encode_su_test_type.py"),
    ("5/7  log10_transform",                "log10_transform.py"),
    ("6/7  organize_table",                 "organize_table.py"),
]
for label, script in SCRIPTS_2_6:
    path = os.path.join(SCRIPT_DIR, script)
    print(f"\n>>> {label}")
    t0 = time.time()
    try:
        subprocess.run([PYTHON, path, DATA], check=True)
    except subprocess.CalledProcessError as e:
        print(f"\nFATAL: {label} failed with exit code {e.returncode}")
        sys.exit(e.returncode)
    print(f"<<< {label}  done ({time.time() - t0:.1f}s)")

# Step 7: train RF, save results to file
label = "7/7  train_rf"
script = "train_rf.py"
path = os.path.join(SCRIPT_DIR, script)
print(f"\n>>> {label}")
t0 = time.time()
try:
    subprocess.run([PYTHON, path, ORIG, DATA, RESULTS], check=True)
except subprocess.CalledProcessError as e:
    print(f"\nFATAL: {label} failed with exit code {e.returncode}")
    sys.exit(e.returncode)
print(f"<<< {label}  done ({time.time() - t0:.1f}s)")

elapsed = time.time() - t0_total
print(f"\n{'='*60}")
print(f"  Pipeline complete ({elapsed:.1f}s total)")
print(f"  Data:    {DATA}")
print(f"  No-coll: {os.path.join(BASE, 'data_no_collinear.xlsx')}")
print(f"  Results: {RESULTS}")
print(f"{'='*60}")
