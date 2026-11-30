"""End-to-end pipeline: detect -> severity -> priority -> store -> annotate."""
from pathlib import Path

import cv2

from . import database
from .config import DISPLAY_NAMES
from .priority import compute_priority
from .severity import classify_severity

SEV_COLORS = {"Low": (217, 163, 79), "Medium": (51, 178, 242), "High": (46, 87, 228)}  # BGR


def process_frame(frame, detector, conn, source_file, frame_index=0,
                  lat=None, lon=None, road_type=None, save=True, conf=None):
    results = []
    for det in detector.detect(frame, conf=conf):
        x1, y1, x2, y2 = (int(v) for v in det.box)
        crop = frame[max(y1, 0):y2, max(x1, 0):x2]
        sev = classify_severity(det.damage_type, det.box, frame.shape, crop)
        recurrence = database.count_nearby(conn, lat, lon) if conn else 0
        pri = compute_priority(sev.level, det.damage_type, sev.area_ratio, recurrence, road_type)
        rec = {
            "source_file": source_file, "frame_index": frame_index,
            "damage_type": det.damage_type, "confidence": round(det.confidence, 4),
            "x1": x1, "y1": y1, "x2": x2, "y2": y2,
            "severity": sev.level, "area_ratio": sev.area_ratio, "coverage": sev.coverage,
            "priority_score": pri["score"], "priority_band": pri["band"],
            "priority_breakdown": pri, "latitude": lat, "longitude": lon,
            "road_type": road_type, "recurrence": recurrence,
        }
        if save and conn:
            rec["id"] = database.insert(conn, rec)
        results.append(rec)
        color = SEV_COLORS[sev.level]
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
        label = f"{DISPLAY_NAMES.get(det.damage_type, det.damage_type)} {det.confidence:.2f} | {sev.level} | P{pri['score']:.0f}"
        cv2.putText(frame, label, (x1, max(y1 - 8, 20)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    return frame, results


def process_image(path, detector, conn, out_path, lat=None, lon=None, road_type=None, conf=None):
    frame = cv2.imread(str(path))
    if frame is None:
        raise ValueError("Could not read image")
    frame, results = process_frame(frame, detector, conn, Path(path).name, 0, lat, lon, road_type, conf=conf)
    cv2.imwrite(str(out_path), frame)
    return results


def process_video(path, detector, conn, out_path, lat=None, lon=None, road_type=None,
                  sample_every=15, conf=None):
    """Annotate every frame; store detections only on sampled frames to avoid duplicates."""
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    writer = cv2.VideoWriter(str(out_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    all_results, i = [], 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        store = i % sample_every == 0
        frame, res = process_frame(frame, detector, conn, Path(path).name, i, lat, lon,
                                   road_type, save=store, conf=conf)
        if store:
            all_results.extend(res)
        writer.write(frame)
        i += 1
    cap.release()
    writer.release()
    return all_results
