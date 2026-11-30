#!/usr/bin/env bash
# Phases 2, 3 and 7 in one go, for a laptop with good internet.
# Usage: scripts/run_all.sh [epochs]      (default 50; use 3 for a quick check)
set -e
cd "$(dirname "$0")/.."
EPOCHS=${1:-50}
PY=.venv/bin/python
$PY scripts/download_rdd.py India Czech
$PY scripts/prepare_rdd.py --src datasets/RDD2022 --out datasets/rdd_yolo --countries India Czech
$PY scripts/dataset_stats.py --data datasets/rdd_yolo/data.yaml
$PY scripts/train.py --data datasets/rdd_yolo/data.yaml --models yolov8n.pt yolo11n.pt --epochs "$EPOCHS"
$PY scripts/evaluate.py --data datasets/rdd_yolo/data.yaml --weights runs/train/yolov8n/weights/best.pt runs/train/yolo11n/weights/best.pt
mkdir -p weights && cp runs/train/yolo11n/weights/best.pt weights/best.pt
$PY scripts/robustness.py --data datasets/rdd_yolo/data.yaml --weights weights/best.pt
$PY scripts/plot_results.py
echo "All done. Start the app with: .venv/bin/python app.py"
