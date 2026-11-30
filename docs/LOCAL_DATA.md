# Collecting and labelling local Indian road images (Phase 2)

1. **Capture**: phone camera, GPS/location ON, held ~1–1.5 m above road, angled down.
   Aim for 100–200 photos across sun, shade, evening, wet roads, asphalt and concrete.
2. **Store**: `datasets/local/images/` (keep original files so EXIF GPS is preserved).
3. **Label** with [Roboflow](https://roboflow.com) (free, browser) or LabelImg, export **YOLO format**,
   using exactly these classes in this order:
   `0 longitudinal_crack, 1 transverse_crack, 2 alligator_crack, 3 pothole`
4. Put labels in `datasets/local/labels/` and create `datasets/local/data.yaml`:
   ```yaml
   path: /full/path/to/RoadGuardAI/datasets/local
   train: images
   val: images
   names: {0: longitudinal_crack, 1: transverse_crack, 2: alligator_crack, 3: pothole}
   ```
5. Check: `python scripts/dataset_stats.py --data datasets/local/data.yaml`

This local set is used in Phase 7 to measure how well the public-data model works on our roads.
Split labelling work: each member labels ~30 images; one person reviews all labels for consistency.
