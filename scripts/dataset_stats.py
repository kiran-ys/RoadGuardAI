"""Count images and boxes per class in a YOLO dataset and save a bar chart.

Usage: python scripts/dataset_stats.py --data datasets/rdd_yolo/data.yaml
"""
import argparse
from collections import Counter
from pathlib import Path
import yaml

ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True)
ap.add_argument("--out", default="results/dataset_stats.png"); a = ap.parse_args()
cfg = yaml.safe_load(open(a.data)); root = Path(cfg["path"]); names = cfg["names"]
table = {}
for split in ("train", "val"):
    lbl = root / cfg[split].replace("images", "labels")
    files = list(lbl.glob("*.txt")); c = Counter(); empty = 0
    for f in files:
        lines = [l for l in f.read_text().splitlines() if l.strip()]
        empty += not lines
        c.update(int(l.split()[0]) for l in lines)
    table[split] = c
    print(f"\n{split}: {len(files)} images ({empty} with no damage)")
    for i, n in names.items():
        print(f"  {n:20s} {c[i]:6d} boxes")
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    labels = [names[i].replace("_", " ") for i in names]
    plt.figure(figsize=(8, 4))
    plt.barh(labels, [table["train"][i] for i in names], color="#4FA3D9", label="train")
    plt.barh(labels, [table["val"][i] for i in names], left=[table["train"][i] for i in names], color="#F2B233", label="val")
    plt.xlabel("Bounding boxes"); plt.legend(); plt.tight_layout(); plt.savefig(a.out, dpi=150)
    print("\nChart saved to", a.out)
except ImportError:
    pass
