import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from roadguard.priority import compute_priority
from roadguard.severity import classify_severity
from roadguard.geo import haversine_m
from roadguard import database


def test_severity_levels():
    shape = (1000, 1000)
    assert classify_severity("pothole", (0, 0, 50, 50), shape).level == "Low"       # 0.25%
    assert classify_severity("pothole", (0, 0, 150, 150), shape).level == "Medium"  # 2.25%
    assert classify_severity("pothole", (0, 0, 400, 400), shape).level == "High"    # 16%


def test_priority_order_and_breakdown():
    small = compute_priority("Low", "longitudinal_crack", 0.005)
    big = compute_priority("High", "pothole", 0.12, recurrence=5, road_type="national_highway")
    assert big["score"] > small["score"]
    assert big["score"] == 100.0 and big["band"] == "Urgent"
    assert abs(sum(big["contributions"].values()) - big["score"]) < 0.1


def test_recurrence(tmp_path):
    conn = database.connect(tmp_path / "t.db")
    base = dict(source_file="a.jpg", damage_type="pothole", confidence=0.9, severity="High",
                priority_score=50, priority_band="High", latitude=12.97, longitude=77.59)
    database.insert(conn, base)
    assert database.count_nearby(conn, 12.97005, 77.59) == 1   # ~5 m away
    assert database.count_nearby(conn, 12.98, 77.59) == 0      # ~1 km away
    assert 1000 < haversine_m(12.97, 77.59, 12.98, 77.59) < 1200
