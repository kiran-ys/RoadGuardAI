"""SQLite storage for detections and maintenance status."""
import json
import sqlite3
from datetime import datetime

from .config import DB_PATH, RECURRENCE_RADIUS_M
from .geo import haversine_m

SCHEMA = """
CREATE TABLE IF NOT EXISTS detections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    source_file TEXT NOT NULL,
    frame_index INTEGER DEFAULT 0,
    damage_type TEXT NOT NULL,
    confidence REAL NOT NULL,
    x1 REAL, y1 REAL, x2 REAL, y2 REAL,
    severity TEXT NOT NULL,
    area_ratio REAL,
    coverage REAL,
    priority_score REAL NOT NULL,
    priority_band TEXT NOT NULL,
    priority_breakdown TEXT,
    latitude REAL,
    longitude REAL,
    road_type TEXT,
    recurrence INTEGER DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'Pending'
);
"""
STATUSES = ("Pending", "In Progress", "Repaired")


def connect(path=DB_PATH):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def count_nearby(conn, lat, lon, radius_m=RECURRENCE_RADIUS_M) -> int:
    """How many earlier detections lie within radius_m of this point."""
    if lat is None or lon is None:
        return 0
    d = radius_m / 111_000 * 2  # coarse bounding box in degrees, then exact check
    rows = conn.execute(
        "SELECT latitude, longitude FROM detections WHERE latitude BETWEEN ? AND ? "
        "AND longitude BETWEEN ? AND ?", (lat - d, lat + d, lon - d, lon + d)).fetchall()
    return sum(1 for r in rows if haversine_m(lat, lon, r[0], r[1]) <= radius_m)


def insert(conn, rec: dict) -> int:
    rec = dict(rec)
    rec.setdefault("created_at", datetime.now().isoformat(timespec="seconds"))
    if isinstance(rec.get("priority_breakdown"), dict):
        rec["priority_breakdown"] = json.dumps(rec["priority_breakdown"])
    cols = ", ".join(rec)
    cur = conn.execute(f"INSERT INTO detections ({cols}) VALUES ({', '.join('?' * len(rec))})",
                       tuple(rec.values()))
    conn.commit()
    return cur.lastrowid


def all_detections(conn):
    return [dict(r) for r in conn.execute(
        "SELECT * FROM detections ORDER BY priority_score DESC, id DESC")]


def set_status(conn, det_id: int, status: str):
    if status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}")
    conn.execute("UPDATE detections SET status=? WHERE id=?", (status, det_id))
    conn.commit()


def stats(conn) -> dict:
    q = lambda sql: {r[0]: r[1] for r in conn.execute(sql)}
    return {
        "total": conn.execute("SELECT COUNT(*) FROM detections").fetchone()[0],
        "by_type": q("SELECT damage_type, COUNT(*) FROM detections GROUP BY damage_type"),
        "by_severity": q("SELECT severity, COUNT(*) FROM detections GROUP BY severity"),
        "by_status": q("SELECT status, COUNT(*) FROM detections GROUP BY status"),
        "by_band": q("SELECT priority_band, COUNT(*) FROM detections GROUP BY priority_band"),
    }
