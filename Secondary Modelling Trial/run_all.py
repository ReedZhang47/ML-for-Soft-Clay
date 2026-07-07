"""
Usage: python run_all.py <data.xlsx>
data.xlsx  : the input data file (97 rows, 23 columns)
Output:
  data_cleaned.xlsx       : cleaned data (step 1)
  rf_tuning_results.xlsx  : hyperparameter tuning results (step 3)
  rf_model.pkl            : trained RF model (step 4)
  rf_model_meta.pkl       : model metadata (step 4)
"""

import subprocess
import sys
import os
import time

if len(sys.argv) != 2:
    print(f"Usage: python {sys.argv[0]} <data.xlsx>")
    sys.exit(1)

DATA = os.path.abspath(sys.argv[1])
BASE = os.path.dirname(DATA)
CLEANED = os.path.join(BASE, "data_cleaned.xlsx")

if not os.path.exists(DATA):
    print(f"ERROR: file not found: {DATA}")
    sys.exit(1)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PYTHON = sys.executable

print("=" * 60)
print(f"  Input:        {DATA}")
print(f"  Cleaned:      {CLEANED}")
print(f"  Model dir:    {BASE}")
print("=" * 60)

t0_total = time.time()

# Step 1: clean data
label = "1/4  clean_data"
script = "clean_data.py"
print(f"\n>>> {label}")
t0 = time.time()
try:
    subprocess.run([PYTHON, os.path.join(SCRIPT_DIR, script), DATA], check=True)
except subprocess.CalledProcessError as e:
    print(f"\nFATAL: {label} failed with exit code {e.returncode}")
    sys.exit(e.returncode)
print(f"<<< {label}  done ({time.time() - t0:.1f}s)")

# Step 2: RF baseline
label = "2/4  rf_baseline"
script = "rf_baseline.py"
print(f"\n>>> {label}")
t0 = time.time()
try:
    subprocess.run([PYTHON, os.path.join(SCRIPT_DIR, script), CLEANED], check=True)
except subprocess.CalledProcessError as e:
    print(f"\nFATAL: {label} failed with exit code {e.returncode}")
    sys.exit(e.returncode)
print(f"<<< {label}  done ({time.time() - t0:.1f}s)")

# Step 3: RF tuning
label = "3/4  rf_tuning"
script = "rf_tuning.py"
print(f"\n>>> {label}")
t0 = time.time()
try:
    subprocess.run([PYTHON, os.path.join(SCRIPT_DIR, script), CLEANED], check=True)
except subprocess.CalledProcessError as e:
    print(f"\nFATAL: {label} failed with exit code {e.returncode}")
    sys.exit(e.returncode)
print(f"<<< {label}  done ({time.time() - t0:.1f}s)")

# Step 4: train and save model
label = "4/4  train_and_save_model"
script = "train_and_save_model.py"
print(f"\n>>> {label}")
t0 = time.time()
try:
    subprocess.run([PYTHON, os.path.join(SCRIPT_DIR, script), CLEANED], check=True)
except subprocess.CalledProcessError as e:
    print(f"\nFATAL: {label} failed with exit code {e.returncode}")
    sys.exit(e.returncode)
print(f"<<< {label}  done ({time.time() - t0:.1f}s)")

elapsed = time.time() - t0_total
print(f"\n{'='*60}")
print(f"  Pipeline complete ({elapsed:.1f}s total)")
print(f"  Cleaned data:  {CLEANED}")
print(f"  Tuning report: {os.path.join(BASE, 'rf_tuning_results.xlsx')}")
print(f"  Model:         {os.path.join(BASE, 'rf_model.pkl')}")
print(f"  Model meta:    {os.path.join(BASE, 'rf_model_meta.pkl')}")
print(f"{'='*60}")