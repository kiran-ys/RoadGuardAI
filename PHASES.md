# RoadGuard AI — Development Phases

Status key: ✅ done · 🔲 to do

## Phase 1 — Setup (Week 1) ✅
- 🔲 Every member clones the project and runs `pip install -r requirements.txt`
- ✅ Folder structure, config file, unit tests
- **Done when:** `pytest` shows 3 passed on every laptop

## Phase 2 — Dataset (Week 1–2) — RDD2022 ✅, local photos pending
- ✅ Download RDD2022 India + Czech (10,535 images)
- ✅ Converted to YOLO format (8,428 train / 2,107 val)
- ✅ Class counts: pothole 3,384 · longitudinal 2,543 · alligator 2,182 · transverse 467 boxes
- 🔲 Capture 100–200 local road photos with phone GPS on, label them (Roboflow or LabelImg)
- **Done when:** `datasets/rdd_yolo/data.yaml` exists and a local test set is labelled

## Phase 3 — Model training (Week 2–4)
- 🔲 Quick test: train `yolo11n.pt` for 5 epochs to confirm everything runs
- 🔲 Full training on Google Colab GPU: `yolov8n` and `yolo11n`, 50+ epochs
- 🔲 Copy the best `best.pt` to `weights/best.pt`
- **Done when:** the model draws correct boxes on new road photos

## Phase 4 — Severity & priority engine (Week 3) ✅
- ✅ Severity from damage area + crack coverage (`roadguard/severity.py`)
- ✅ Priority score 0–100 with explanation (`roadguard/priority.py`)
- ✅ Thresholds calibrated on real data (33rd/66th percentiles per class)
- **Done when:** Low/Medium/High labels match what the team sees by eye

## Phase 5 — Web app & database (Week 4) ✅
- ✅ Upload image/video → annotated result (`app.py`, `roadguard/pipeline.py`)
- ✅ SQLite storage with GPS and repeat-report count (`roadguard/database.py`)
- 🔲 Test with the trained model on real road videos
- **Done when:** a road video upload gives correct annotated output

## Phase 6 — Dashboard (Week 5) ✅ (demo data: scripts/seed_demo.py)
- ✅ Map, severity/type charts, maintenance queue, status updates
- ✅ Sample geotagged data (`scripts/seed_demo.py`); works offline
- **Done when:** a full demo runs: upload → result → dashboard → mark Repaired

## Phase 7 — Research & evaluation (Week 5–6)
- 🔲 Model comparison: `scripts/evaluate.py` → precision, recall, F1, mAP, FPS
- 🔲 Robustness: `scripts/robustness.py` → shadow, dark, bright, blur
- 🔲 Local-domain study: test on Indian photos → fine-tune briefly → test again
- **Done when:** three results tables are ready for the report

## Phase 8 — Report & presentation (Week 6–7) — template: docs/REPORT_TEMPLATE.md
- 🔲 Add screenshots and results tables to the PPT
- 🔲 Write the report: intro, literature, method, results, conclusion
- 🔲 Rehearse the live demo; keep a backup video of it

## Suggested split (6 members)
| Area | Phases | Members |
|---|---|---|
| Data & labelling | 2 | 2 members |
| Model training & evaluation | 3, 7 | 2 members |
| Severity/priority tuning + web app | 4, 5 | 1 member |
| Dashboard, report & PPT | 6, 8 | 1 member |
