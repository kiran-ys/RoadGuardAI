# RoadGuard AI — Live Demo Script (about 6 minutes)

## Before the presentation (night before)
- [ ] `source .venv/bin/activate && pytest -q` → all tests pass
- [ ] `weights/best.pt` is the real trained model
- [ ] `python scripts/seed_demo.py` → fresh `demo.db` with 60 Bengaluru detections
- [ ] Pick 3 test inputs in `demo_inputs/`: one clear pothole photo, one crack photo, one short road video (≤ 15 s)
- [ ] Open the dashboard once on venue Wi-Fi so map tiles are cached
- [ ] Record a backup screen video of the whole demo (QuickTime → New Screen Recording)

## Start the app
```bash
cd ~/RoadGuardAI && source .venv/bin/activate
ROADGUARD_DB=demo.db python app.py
```
Open http://127.0.0.1:5000 in a browser, zoom to 125% so the room can read it.

## Script

| Time | Speaker | Do | Say |
|---|---|---|---|
| 0:00 | Member 1 | Show upload page | "A road inspector uploads a photo or video. Location is read from the photo, or typed in." |
| 0:30 | Member 1 | Upload pothole photo, road type National Highway, Analyze | "YOLO detects the damage and draws a box with the type and confidence." |
| 1:15 | Member 2 | Point at the result table | "Severity is High because the damaged area is large. The priority score is 0–100, and this column shows exactly why: severity, damage type, area, repeat reports and road importance." |
| 2:15 | Member 2 | Upload the same photo again | "A second report at the same spot raises the recurrence factor, so the priority goes up." |
| 2:45 | Member 3 | Upload the short video | "Video works the same way; we store one sample every 15 frames to avoid duplicates." |
| 3:30 | Member 4 | Open Dashboard | "Authorities see every location on the map, colored by severity, with charts of severity and damage type." |
| 4:15 | Member 4 | Scroll to the maintenance queue | "The queue is sorted by priority, so crews fix the most urgent spots first." |
| 4:45 | Member 4 | Change the top item to Repaired | "Status is tracked from Pending to In Progress to Repaired." |
| 5:15 | Member 5 | Show `results/model_comparison.png` and `robustness.png` | "We compared YOLOv8n and YOLO11n, and tested shadows, low light and blur." |
| 5:45 | Member 6 | Back to slides | Conclusion and questions |

## If something goes wrong
- App won't start → play the backup video.
- Map is blank (no internet) → "Map tiles need internet; the table below has the same data."
- No detection on a photo → use the backup pothole photo; explain the confidence threshold (0.25).

## Likely questions
- **Why YOLO?** Single-pass, real-time, small models run on a laptop or phone.
- **How is severity decided?** Damaged area as a share of the image, weighted by how much of the box is actually cracked; thresholds come from the dataset's own size distribution (`scripts/calibrate_severity.py`).
- **Why these priority weights?** They are transparent and editable in `roadguard/config.py`; an engineer can tune them. Severity and damage type carry the most weight because they relate most to safety.
- **Does it work on Indian roads?** That is our local-domain study: we test on our own photos before and after fine-tuning.
- **Limitations?** 2-D images cannot measure pothole depth; GPS from photos can be missing or inaccurate.
