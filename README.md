# RoadGuard AI — Team 8

Severity-aware road damage detection and maintenance prioritization using deep learning (YOLO).

**Live demo:** https://roadguard-ai-isca.onrender.com (free plan: first visit after 15 idle minutes takes ~50 s to wake up)

## Final results (RDD2022 India + Czech, 2,107 validation images, 30 epochs on Apple M4)
| Model | Precision | Recall | F1 | mAP50 | mAP50-95 | FPS |
|---|---|---|---|---|---|---|
| YOLO11n | 0.363 | 0.359 | 0.361 | 0.324 | 0.137 | 42 |
| **YOLOv8n (used in the app)** | **0.405** | 0.340 | **0.370** | **0.337** | **0.144** | 40 |

The app runs YOLOv8n as a 12 MB ONNX model (`weights/best.onnx`) with onnxruntime, so it needs no PyTorch on the server.
`python scripts/e2e_test.py --weights weights/best.onnx` checks the whole app (20 checks, all pass).

**Known limit:** the model learned from dashcam-style road views. Close-up or tiny web photos score lower —
use *Detection sensitivity: High* on the upload page, and fine-tune on local photos (`domain_study.py --local`) to fix it properly.

## Project structure
```
app.py                 Flask web app (upload, results, dashboard)
roadguard/config.py    All thresholds and weights (one place = transparent)
roadguard/detector.py  YOLO detector (PyTorch .pt, or light ONNX .onnx for hosting)
roadguard/severity.py  Low / Medium / High from damage area + pixel coverage
roadguard/priority.py  0–100 priority score with per-factor breakdown
roadguard/database.py  SQLite storage, recurrence lookup, statistics
roadguard/pipeline.py  detect → severity → priority → store → annotate (image & video)
scripts/prepare_rdd.py RDD2022 XML → YOLO format
scripts/train.py       Train one or more YOLO models
scripts/evaluate.py    Precision, recall, F1, mAP, speed → CSV
scripts/robustness.py  Shadow / dark / bright / blur test → CSV
tests/test_core.py     Unit tests for severity, priority, recurrence
```

## Development phases

| Phase | Goal | Files | Done when |
|---|---|---|---|
| 1. Setup | Environment ready | requirements.txt | `pip install` works, tests pass |
| 2. Data | Dataset in YOLO format | scripts/prepare_rdd.py | `data.yaml` created |
| 3. Model | Trained detector | scripts/train.py | `weights/best.pt` exists |
| 4. Severity + Priority | Score each detection | severity.py, priority.py | tests pass, scores look sensible |
| 5. Web app + DB | Upload → annotated result, saved | app.py, pipeline.py, database.py | image & video work in browser |
| 6. Dashboard | Map, charts, status queue | templates/dashboard.html | status updates, map shows points |
| 7. Research | Model comparison, robustness, Indian roads | evaluate.py, robustness.py | CSV results + report tables |

Phases 4–6 can be built and tested before training finishes (use any YOLO weights temporarily).

## How to run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
```

Data: the old per-country links now return 403, so `download_rdd.py` pulls just the chosen countries
out of the official 13 GB figshare zip (resumable; `--list` shows sizes).
```bash
python scripts/download_rdd.py India Czech
python scripts/prepare_rdd.py --src datasets/RDD2022 --out datasets/rdd_yolo --countries India Japan Czech
python scripts/train.py --data datasets/rdd_yolo/data.yaml --models yolov8n.pt yolo11n.pt --epochs 50
scripts/after_training.sh   # evaluates, picks the best model, runs all research + tests, exports ONNX
python scripts/evaluate.py --data datasets/rdd_yolo/data.yaml --weights runs/train/*/weights/best.pt
python scripts/robustness.py --data datasets/rdd_yolo/data.yaml --weights weights/best.pt
python scripts/domain_study.py --data datasets/rdd_yolo/data.yaml --weights weights/best.pt   # India vs Czech (+ --local later)
python scripts/plot_results.py
```

Web app:
```bash
python app.py   # open http://127.0.0.1:5000  (macOS: PORT=5050 python app.py, port 5000 is used by AirPlay)
```

## Deployment (free, Render.com)
`render.yaml` + `requirements-deploy.txt` deploy the app without PyTorch. In Render: **New → Blueprint →** this repo.
Every push to `main` redeploys automatically. Free plan: sleeps when idle; uploaded reports reset on restart
(60 demo reports are re-seeded each start).

## Tuning
Severity thresholds, damage-type risk, priority weights and road-importance values are all in `roadguard/config.py`.
Tip: train on Google Colab (free GPU) if your laptop has no GPU, then download `best.pt`.

## Offline / low-internet work
- Demo dashboard without a model: `python scripts/seed_demo.py` then `ROADGUARD_DB=demo.db python app.py` → /dashboard
  (charts and map controls work offline; map background tiles need internet once, then are cached)
- Train on Colab instead of your own internet: upload `RoadGuard_Colab_Training.ipynb`
- Everything in one go on good internet: `scripts/run_all.sh` (or `scripts/run_all.sh 3` for a quick check)
- Report charts from result CSVs: `python scripts/plot_results.py`; report outline: `docs/REPORT_TEMPLATE.md`

## Offline dry run (no download)
```bash
python scripts/make_synthetic.py                       # 120 fake road images
python scripts/train.py --data datasets/synthetic/data.yaml --models weights/yolo11n.pt --epochs 3 --imgsz 320
python scripts/calibrate_severity.py --data datasets/synthetic/data.yaml
```
Synthetic results only prove the pipeline runs; they are not real accuracy.
After real training, run `calibrate_severity.py` on `datasets/rdd_yolo/data.yaml` to set severity thresholds (Phase 4).
