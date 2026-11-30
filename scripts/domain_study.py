"""Phase 7 research: how well does the model generalise across road domains?

1. Per-country check (works now): splits the validation set by country (India_*, Czech_*)
   and evaluates each part separately, so you can see whether accuracy differs by country.
2. Local study (after your team labels local photos): evaluates on datasets/local,
   optionally fine-tunes briefly on part of it, and evaluates again.

Usage:
  python scripts/domain_study.py --data datasets/rdd_yolo/data.yaml --weights weights/best.pt
  python scripts/domain_study.py --data datasets/rdd_yolo/data.yaml --weights weights/best.pt \
         --local datasets/local/data.yaml --finetune-epochs 10
Writes results/local_domain.csv (read by scripts/plot_results.py).
"""
import argparse, csv, os, shutil
from pathlib import Path
import yaml
from ultralytics import YOLO


DEVICE = None


def val(weights, data):
    m = YOLO(weights).val(data=str(data), verbose=False, plots=False, device=DEVICE)
    p, r = float(m.box.mp), float(m.box.mr)
    return {"precision": round(p, 4), "recall": round(r, 4), "f1": round(2 * p * r / (p + r + 1e-9), 4),
            "mAP50": round(float(m.box.map50), 4)}


def subset(cfg, prefix, work):
    """Link the val images/labels whose names start with prefix into a small dataset."""
    root = Path(cfg["path"]); src_i = root / cfg["val"]; src_l = root / cfg["val"].replace("images", "labels")
    d = work / prefix
    if d.exists():
        shutil.rmtree(d)
    (d / "images/val").mkdir(parents=True); (d / "labels/val").mkdir(parents=True)
    n = 0
    for img in src_i.glob(f"{prefix}_*.jpg"):
        os.symlink(img.resolve(), d / "images/val" / img.name)
        lbl = src_l / (img.stem + ".txt")
        if lbl.exists():
            os.symlink(lbl.resolve(), d / "labels/val" / lbl.name)
        n += 1
    y = d / "data.yaml"
    y.write_text(yaml.safe_dump({"path": str(d.resolve()), "train": "images/val", "val": "images/val", "names": cfg["names"]}))
    return y, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--weights", required=True)
    ap.add_argument("--countries", nargs="+", default=["India", "Czech"])
    ap.add_argument("--local", help="YOLO data.yaml of your labelled local photos")
    ap.add_argument("--finetune-epochs", type=int, default=0); ap.add_argument("--device", default=None)
    ap.add_argument("--out", default="results/local_domain.csv")
    a = ap.parse_args()
    global DEVICE; DEVICE = a.device
    cfg = yaml.safe_load(open(a.data)); work = Path("datasets/domain_subsets"); rows = []
    rows.append({"test_set": "all public val", **val(a.weights, a.data)})
    for c in a.countries:
        y, n = subset(cfg, c, work)
        if n:
            rows.append({"test_set": f"{c} val ({n} images)", **val(a.weights, y)})
    if a.local:
        rows.append({"test_set": "local Indian photos (before fine-tune)", **val(a.weights, a.local)})
        if a.finetune_epochs:
            # Fine-tune on the local set's train split; evaluate on its val split.
            r = YOLO(a.weights).train(data=a.local, epochs=a.finetune_epochs, imgsz=640, lr0=0.001,
                                      project=str(Path("runs/finetune").resolve()), name="local",
                                      exist_ok=True, device=a.device)
            best = Path(r.save_dir) / "weights" / "best.pt"
            rows.append({"test_set": f"local Indian photos (after {a.finetune_epochs}-epoch fine-tune)", **val(best, a.local)})
    for r in rows:
        print(r)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    print("Saved", a.out)


if __name__ == "__main__":
    main()
