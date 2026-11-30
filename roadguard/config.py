"""Central configuration. Every threshold and weight lives here so the system stays transparent."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
DB_PATH = Path(os.environ.get("ROADGUARD_DB", BASE_DIR / "roadguard.db"))
# Path to trained weights. Falls back to a generic model name so the app can still start.
MODEL_PATH = os.environ.get("ROADGUARD_MODEL", str(BASE_DIR / "weights" / "best.pt"))
# 0.20 maximises F1 on the validation set for the trained YOLO11n (best 0.194)
CONF_THRESHOLD = float(os.environ.get("ROADGUARD_CONF", 0.20))
# Video: how many frames per second get detection, and the longest part processed.
# Lower them on slow servers (the free Render plan uses 1 and 60).
VIDEO_DETECT_FPS = float(os.environ.get("ROADGUARD_VIDEO_FPS", 5))
VIDEO_MAX_SECONDS = int(os.environ.get("ROADGUARD_VIDEO_MAX_S", 120))

# RDD2022 class codes -> readable names (order = YOLO class index)
CLASS_NAMES = ["longitudinal_crack", "transverse_crack", "alligator_crack", "pothole"]
RDD_CODES = {"D00": 0, "D10": 1, "D20": 2, "D40": 3}
DISPLAY_NAMES = {
    "longitudinal_crack": "Longitudinal crack",
    "transverse_crack": "Transverse crack",
    "alligator_crack": "Alligator crack",
    "pothole": "Pothole",
}

# --- Severity: thresholds on the damage-area ratio (box area / image area) ---
# (low_max, medium_max): ratio <= low_max -> Low, <= medium_max -> Medium, else High
# Calibrated on RDD2022 India + Czech (10,535 images, 8,576 boxes): 33rd / 66th percentiles
# per class, from scripts/calibrate_severity.py. Each level covers about a third of real damage.
SEVERITY_THRESHOLDS = {
    "longitudinal_crack": (0.0095, 0.0213),
    "transverse_crack": (0.0072, 0.0143),
    "alligator_crack": (0.055, 0.1273),
    "pothole": (0.0046, 0.0143),
}
SEVERITY_SCORE = {"Low": 1 / 3, "Medium": 2 / 3, "High": 1.0}

# --- Priority engine ---
# How dangerous each damage type is (0..1)
TYPE_RISK = {
    "longitudinal_crack": 0.4,
    "transverse_crack": 0.5,
    "alligator_crack": 0.75,
    "pothole": 1.0,
}
# Weights must sum to 1.0
PRIORITY_WEIGHTS = {
    "severity": 0.35,
    "damage_type": 0.25,
    "area": 0.15,
    "recurrence": 0.15,
    "road_importance": 0.10,
}
ROAD_IMPORTANCE = {"local": 0.3, "district": 0.6, "state_highway": 0.8, "national_highway": 1.0}
AREA_NORM_CAP = 0.10        # area ratio at/above this counts as maximum (1.0)
RECURRENCE_RADIUS_M = 25    # detections within this distance count as the same spot
RECURRENCE_CAP = 5          # this many earlier reports counts as maximum
PRIORITY_BANDS = [(70, "Urgent"), (45, "High"), (25, "Medium"), (0, "Low")]
