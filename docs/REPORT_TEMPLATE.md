# RoadGuard AI: A Severity-Aware Road Damage Detection and Intelligent Maintenance Prioritization System Using Deep Learning

Machine Learning Mini Project — Team 8
Keshava R · Kiran Kumar D K · Kiran R · Kiran Y S · Kishan Reddy A · K R Kotresh (LE)

> Items in [brackets] are filled in after training. Charts come from `results/` (run `scripts/plot_results.py`).

## Abstract
(Use the approved abstract.)

## 1. Introduction
Road deterioration — potholes, longitudinal, transverse and alligator cracks — affects safety, ride quality and maintenance cost. Manual inspection is slow, costly and infrequent, and it does not say which damage to repair first. RoadGuard AI detects damage from images or video, rates its visual severity, and converts it into a maintenance priority.

### 1.1 Objectives
1. Detect and classify four road-damage types with a lightweight YOLO model.
2. Estimate visual severity (Low / Medium / High) from measurable image features.
3. Compute a transparent maintenance priority score.
4. Geotag and store detections; present them on a dashboard.
5. Compare lightweight models and study robustness and generalization to Indian roads.

## 2. Literature Survey
> Entries marked † were found by web search; open each link and confirm the exact title and authors before submitting.

| # | Work | Method | Limitation addressed by RoadGuard AI |
|---|---|---|---|
| 1 | Maeda et al., 2018, Computer-Aided Civil and Infrastructure Engineering 33(12) | CNN object detector on 9,053 smartphone road images from Japan; 8 damage types; ran on a smartphone | Detection only; no severity or repair priority |
| 2 | Arya et al., RDD2022, Geoscience Data Journal, 2024 | Multi-country road damage dataset (Japan, India, Czech, Norway, USA, China) | Dataset only; our training data |
| 3 | † "YOLOv8-Based Visual Detection of Road Hazards: Potholes, Sewer Covers, and Manholes", arXiv:2311.00073 (Pune, India) | Compares YOLOv8 with YOLOv5 and YOLOv7 | Detection only; no maintenance ranking |
| 4 | † arXiv:2406.07674 | YOLOv5 and YOLOv8 for crack classification on RDD2022 | No severity estimation or dashboard |
| 5 | † Innovative Infrastructure Solutions, 2024 (Springer, s41062-024-01370-3) | Image processing to quantify distress severity, ranked with AHP | Hand-crafted features; RoadGuard AI uses deep-learning detection |
| 6 | † Ullah, Amir, Henry (Taylor & Francis chapter) | ResNet50 classifies alligator cracks and raveling with High/Medium/Low severity | Classification of whole images; no localisation, GPS or priority |

**Gap:** earlier work either detects damage or grades severity, but rarely combines detection, severity, an explainable priority score and a geotagged dashboard in one system, or tests how well public-data models transfer to Indian roads.

## 3. Dataset
- **Source:** RDD2022 (CC BY-SA 4.0) — India and Czech subsets.
- **Classes:** D00 → longitudinal crack, D10 → transverse crack, D20 → alligator crack, D40 → pothole.
- **Split:** 80% train / 20% validation (fixed seed 42).
- **Statistics:** [insert `results/dataset_stats.png` and counts]
- **Local set:** [N] Indian road photos captured and labelled by the team.

## 4. Methodology
### 4.1 System workflow
Input (image/video) → YOLO detection → severity estimation → priority engine → geotagged database → dashboard.

### 4.2 Detection
Lightweight YOLO models (YOLOv8n, YOLO11n), 640 px input, [E] epochs, augmentation for brightness/saturation to improve robustness.

### 4.3 Severity estimation
- Area ratio = box area / image area.
- Coverage = fraction of box pixels identified as damage by adaptive thresholding (robust to uneven lighting).
- Effective ratio = area ratio × (0.5 + coverage), compared to per-class thresholds (`roadguard/config.py`).

### 4.4 Priority engine
Priority (0–100) = 100 × (0.35·Severity + 0.25·TypeRisk + 0.15·Area + 0.15·Recurrence + 0.10·RoadImportance)
Bands: Urgent ≥ 70, High ≥ 45, Medium ≥ 25, Low < 25. Every score is shown with its factor breakdown.
Recurrence = earlier detections within 25 m (haversine distance).

### 4.5 Implementation
Python, PyTorch, Ultralytics YOLO, OpenCV, Flask, SQLite, Leaflet, Chart.js.

## 5. Results
### 5.1 Model comparison
[insert `results/tables.md` model table and `results/model_comparison.png`, `results/model_speed.png`]

### 5.2 Robustness
[insert robustness table and `results/robustness.png`]

### 5.3 Local-domain study
| Model | mAP50 on public val | mAP50 on Indian local set | After local fine-tuning |
|---|---|---|---|
| [best] | [ ] | [ ] | [ ] |

### 5.4 System screenshots
[Upload page] [Result page with boxes and priority breakdown] [Dashboard map and charts]

## 6. Discussion
[Which model was better and why; which damage types were hardest; effect of shadows/lighting; size of domain gap.]

## 7. Limitations and Future Work
- Severity is visual (2-D); depth of potholes is not measured.
- Thresholds and weights are hand-set; could be calibrated with engineer feedback.
- Future: mobile app for citizen reporting, dashcam integration, depth estimation.

## 8. Conclusion
RoadGuard AI moves beyond simple defect detection toward scalable, explainable, data-driven road maintenance intelligence.

## References
1. H. Maeda, Y. Sekimoto, T. Seto, T. Kashiyama, H. Omata, "Road Damage Detection and Classification Using Deep Neural Networks with Smartphone Images," Computer-Aided Civil and Infrastructure Engineering, vol. 33, no. 12, pp. 1127–1141, 2018. doi:10.1111/mice.12387
2. D. Arya et al., "RDD2022: A multi-national image dataset for automatic road damage detection," Geoscience Data Journal, 2024.
3. † "YOLOv8-Based Visual Detection of Road Hazards: Potholes, Sewer Covers, and Manholes," arXiv:2311.00073, 2023.
4. † arXiv:2406.07674 (YOLOv5/YOLOv8 crack classification on RDD2022), 2024.
5. † Innovative Infrastructure Solutions, Springer, 2024, doi:10.1007/s41062-024-01370-3.
6. † Ullah, Amir, Henry, "Automated classification and severity assessment of alligator cracks and raveling in asphalt pavement using ResNet50," Taylor & Francis (CRC Press) chapter, doi:10.1201/9781003595120-199.
7. Ultralytics YOLO documentation, https://docs.ultralytics.com
