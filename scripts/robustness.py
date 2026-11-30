"""Robustness study: build shadow / dark / bright / blur variants of a val set, then evaluate.

Usage: python scripts/robustness.py --data datasets/rdd_yolo/data.yaml --weights weights/best.pt
"""
import argparse, csv, shutil
from pathlib import Path
import cv2, numpy as np, yaml
from ultralytics import YOLO


def shadow(img, rng):
    h, w = img.shape[:2]; mask = np.zeros((h, w), np.uint8)
    pts = rng.integers(0, [w, h], size=(4, 2)).astype(np.int32)
    cv2.fillPoly(mask, [cv2.convexHull(pts)], 1)
    out = img.astype(np.float32); out[mask == 1] *= 0.45
    return out.clip(0, 255).astype(np.uint8)


EFFECTS = {
    "original": lambda im, r: im,
    "dark": lambda im, r: cv2.convertScaleAbs(im, alpha=0.5, beta=0),
    "bright": lambda im, r: cv2.convertScaleAbs(im, alpha=1.3, beta=40),
    "shadow": shadow,
    "blur": lambda im, r: cv2.GaussianBlur(im, (9, 9), 0),
}

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True); ap.add_argument("--weights", required=True)
ap.add_argument("--work", default="datasets/robustness"); ap.add_argument("--out", default="results/robustness.csv")
a = ap.parse_args()
cfg = yaml.safe_load(open(a.data)); root = Path(cfg["path"])
src_img, src_lbl = root / cfg["val"], root / cfg["val"].replace("images", "labels")
model, rows, rng = YOLO(a.weights), [], np.random.default_rng(0)
for name, fn in EFFECTS.items():
    d = Path(a.work) / name
    (d / "images/val").mkdir(parents=True, exist_ok=True)
    if (d / "labels/val").exists(): shutil.rmtree(d / "labels/val")
    shutil.copytree(src_lbl, d / "labels/val")
    for p in src_img.glob("*.jpg"):
        cv2.imwrite(str(d / "images/val" / p.name), fn(cv2.imread(str(p)), rng))
    y = d / "data.yaml"
    y.write_text(yaml.safe_dump({"path": str(d.resolve()), "train": "images/val", "val": "images/val", "names": cfg["names"]}))
    m = model.val(data=str(y), verbose=False)
    rows.append({"condition": name, "precision": round(float(m.box.mp), 4), "recall": round(float(m.box.mr), 4),
                 "mAP50": round(float(m.box.map50), 4)})
    print(rows[-1])
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
with open(a.out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
print("Saved", a.out)
