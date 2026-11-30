"""Train one or more lightweight YOLO models for comparison.

Usage: python scripts/train.py --data datasets/rdd_yolo/data.yaml --models yolov8n.pt yolo11n.pt --epochs 50
"""
import argparse
from pathlib import Path
from ultralytics import YOLO

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True)
ap.add_argument("--models", nargs="+", default=["yolov8n.pt", "yolo11n.pt"])
ap.add_argument("--epochs", type=int, default=50); ap.add_argument("--imgsz", type=int, default=640)
ap.add_argument("--batch", type=int, default=16); ap.add_argument("--device", default=None)
a = ap.parse_args()
for m in a.models:
    name = Path(m).stem
    YOLO(m).train(data=a.data, epochs=a.epochs, imgsz=a.imgsz, batch=a.batch, device=a.device,
                  project=str(Path("runs/train").resolve()), name=name, exist_ok=True,
                  # augmentation for lighting/shadow robustness
                  hsv_v=0.5, hsv_s=0.6, degrees=0, fliplr=0.5, mosaic=1.0)
    print(f"Done: runs/train/{name}/weights/best.pt")
