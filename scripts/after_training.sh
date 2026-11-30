#!/usr/bin/env bash
# Run once both models have finished training. Does Phase 7 + updates the app model and report.
# Usage: scripts/after_training.sh
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
DATA=datasets/rdd_yolo/data.yaml
W11=runs/train/yolo11n/weights/best.pt
W8=runs/train/yolov8n/weights/best.pt
WEIGHTS=""; for w in $W11 $W8; do [ -f "$w" ] && WEIGHTS="$WEIGHTS $w"; done
[ -z "$WEIGHTS" ] && { echo "No trained models found yet."; exit 1; }

echo "== 1. Model comparison =="
$PY scripts/evaluate.py --data $DATA --weights $WEIGHTS

echo "== 2. Pick the better model (higher mAP50) for the app =="
BEST=$($PY - <<'PY'
import csv
rows = list(csv.DictReader(open("results/model_comparison.csv")))
best = max(rows, key=lambda r: float(r["mAP50"]))
print(f"runs/train/{best['model']}/weights/best.pt")
PY
)
mkdir -p weights && cp "$BEST" weights/best.pt
echo "Using $BEST as weights/best.pt"

echo "== 3. Robustness test =="
$PY scripts/robustness.py --data $DATA --weights weights/best.pt

echo "== 4. India vs Czech domain study =="
$PY scripts/domain_study.py --data $DATA --weights weights/best.pt

echo "== 5. Charts, tables, training curves =="
$PY scripts/plot_results.py
for m in yolo11n yolov8n; do
  for f in results.png confusion_matrix_normalized.png; do
    [ -f runs/train/$m/$f ] && cp runs/train/$m/$f results/${m}_$f
  done
done

echo "== 6. Rebuild project report PDF =="
$PY docs/build_project_report.py

echo "== 7. End-to-end app test on real photos and video =="
$PY scripts/e2e_test.py --weights weights/best.pt || echo "E2E TEST HAD FAILURES (see results/e2e_report.txt)"

echo "== 8. Build deployment folder =="
deploy/build_space.sh

echo "== 9. Export a light ONNX model for free hosting (no PyTorch needed on the server) =="
$PY -c "from ultralytics import YOLO; YOLO('weights/best.pt').export(format='onnx', imgsz=640, simplify=True, device='cpu')" \
  && ls -lh weights/best.onnx || echo "ONNX EXPORT FAILED"
echo "Online publishing: Hugging Face now needs a paid plan for server apps; choose a host in the morning."

echo "All done. Results in results/, app model in weights/best.pt"
