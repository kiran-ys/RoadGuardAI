"""Fill a demo database with realistic sample detections around Bengaluru so the dashboard can be shown
before the model is trained. Uses the real severity/priority engine.

Usage: python scripts/seed_demo.py              (writes demo.db)
       ROADGUARD_DB=demo.db python app.py       (open /dashboard)
"""
import random, sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from roadguard import database
from roadguard.config import CLASS_NAMES, SEVERITY_THRESHOLDS
from roadguard.priority import compute_priority

# Approximate points on well-known Bengaluru roads (lat, lon, road type)
ROADS = [
    ("Outer Ring Road", 12.9352, 77.6950, "state_highway"),
    ("Hosur Road", 12.8950, 77.6380, "national_highway"),
    ("Bannerghatta Road", 12.8890, 77.5970, "state_highway"),
    ("Tumkur Road", 13.0400, 77.5150, "national_highway"),
    ("Jayanagar 4th Block", 12.9250, 77.5830, "local"),
    ("Whitefield Main Road", 12.9700, 77.7500, "district"),
    ("Mysore Road", 12.9460, 77.5300, "national_highway"),
    ("Koramangala 80 Ft Rd", 12.9350, 77.6250, "local"),
]
WEIGHTS = [0.3, 0.25, 0.2, 0.25]  # class frequency


def main(n=60, path="demo.db", seed=7):
    rng = random.Random(seed)
    Path(path).unlink(missing_ok=True)
    conn = database.connect(path)
    now = datetime.now()
    for i in range(n):
        name, lat, lon, road = rng.choice(ROADS)
        lat += rng.uniform(-0.004, 0.004); lon += rng.uniform(-0.004, 0.004)
        if rng.random() < 0.2:  # some repeat reports at the same spot
            lat, lon = round(lat, 4), round(lon, 4)
        dtype = rng.choices(CLASS_NAMES, WEIGHTS)[0]
        low, med = SEVERITY_THRESHOLDS[dtype]
        area = rng.choice([rng.uniform(0.002, low), rng.uniform(low, med), rng.uniform(med, med * 2.5)])
        sev = "Low" if area <= low else "Medium" if area <= med else "High"
        rec = database.count_nearby(conn, lat, lon)
        pri = compute_priority(sev, dtype, area, rec, road)
        database.insert(conn, {
            "created_at": (now - timedelta(days=rng.randint(0, 30), minutes=rng.randint(0, 1440))).isoformat(timespec="seconds"),
            "source_file": f"demo_{name.replace(' ', '_')}_{i}.jpg", "damage_type": dtype,
            "confidence": round(rng.uniform(0.45, 0.95), 3), "severity": sev, "area_ratio": round(area, 5),
            "coverage": round(rng.uniform(0.2, 0.7), 3), "priority_score": pri["score"],
            "priority_band": pri["band"], "priority_breakdown": pri, "latitude": lat, "longitude": lon,
            "road_type": road, "recurrence": rec,
            "status": rng.choices(["Pending", "In Progress", "Repaired"], [0.6, 0.2, 0.2])[0]})
    print(f"{n} demo detections written to {path}")
    print(database.stats(conn))


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--path", default="demo.db"); ap.add_argument("--n", type=int, default=60)
    a = ap.parse_args()
    main(a.n, a.path)
