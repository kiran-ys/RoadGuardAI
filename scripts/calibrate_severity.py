"""Phase 4: data-driven severity thresholds.

Reads YOLO labels, computes each box's area ratio per class, and suggests Low/Medium/High
cut-offs at the 33rd and 66th percentiles, so each level covers about a third of real damage.
Compare with SEVERITY_THRESHOLDS in roadguard/config.py and copy the values you agree with.

Usage: python scripts/calibrate_severity.py --data datasets/rdd_yolo/data.yaml
"""
import argparse, sys
from pathlib import Path
import numpy as np, yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from roadguard.config import SEVERITY_THRESHOLDS

ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True)
ap.add_argument("--low", type=float, default=33); ap.add_argument("--high", type=float, default=66)
a = ap.parse_args()
cfg = yaml.safe_load(open(a.data)); root = Path(cfg["path"]); names = cfg["names"]
areas = {i: [] for i in names}
for split in ("train", "val"):
    for f in (root / cfg[split].replace("images", "labels")).glob("*.txt"):
        for line in f.read_text().split("\n"):
            p = line.split()
            if len(p) == 5:
                areas[int(p[0])].append(float(p[3]) * float(p[4]))
print(f"{'class':20s} {'boxes':>6s} {'p33':>8s} {'p66':>8s}   current config")
suggest = {}
for i, n in names.items():
    v = np.array(areas[i])
    if len(v) < 10:
        print(f"{n:20s} {len(v):6d}   too few boxes"); continue
    lo, hi = np.percentile(v, a.low), np.percentile(v, a.high)
    suggest[n] = (round(float(lo), 4), round(float(hi), 4))
    print(f"{n:20s} {len(v):6d} {lo:8.4f} {hi:8.4f}   {SEVERITY_THRESHOLDS.get(n)}")
print("\nSuggested for roadguard/config.py:\nSEVERITY_THRESHOLDS = {")
for n, t in suggest.items():
    print(f'    "{n}": {t},')
print("}")
