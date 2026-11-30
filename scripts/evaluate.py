"""Compare trained models: precision, recall, F1, mAP@0.5, mAP@0.5:0.95 and inference speed.

Usage: python scripts/evaluate.py --data datasets/rdd_yolo/data.yaml --weights runs/train/*/weights/best.pt
For the local-domain study, point --data at a YAML for your local Indian test images.
"""
import argparse, csv
from pathlib import Path
from ultralytics import YOLO

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True); ap.add_argument("--weights", nargs="+", required=True)
ap.add_argument("--split", default="val"); ap.add_argument("--out", default="results/model_comparison.csv")
a = ap.parse_args()
rows = []
for w in a.weights:
    m = YOLO(w).val(data=a.data, split=a.split, verbose=False)
    p, r = float(m.box.mp), float(m.box.mr)
    rows.append({"model": Path(w).parent.parent.name, "precision": round(p, 4), "recall": round(r, 4),
                 "f1": round(2 * p * r / (p + r + 1e-9), 4), "mAP50": round(float(m.box.map50), 4),
                 "mAP50_95": round(float(m.box.map), 4),
                 "inference_ms": round(m.speed["inference"], 2),
                 "fps": round(1000 / max(m.speed["inference"], 1e-6), 1)})
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
with open(a.out, "w", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=rows[0].keys()); wr.writeheader(); wr.writerows(rows)
for r in rows: print(r)
print("Saved", a.out)
