"""End-to-end pipeline: detect -> severity -> priority -> store -> annotate."""
from pathlib import Path

import cv2

from . import database
from .config import DISPLAY_NAMES, VIDEO_DETECT_FPS, VIDEO_MAX_SECONDS
from .priority import compute_priority
from .severity import classify_severity

SEV_COLORS = {"Low": (217, 163, 79), "Medium": (51, 178, 242), "High": (46, 87, 228)}  # BGR


def process_frame(frame, detector, conn, source_file, frame_index=0,
                  lat=None, lon=None, road_type=None, save=True, conf=None, recurrence=None):
    results = []
    for det in detector.detect(frame, conf=conf):
        x1, y1, x2, y2 = (int(v) for v in det.box)
        crop = frame[max(y1, 0):y2, max(x1, 0):x2]
        sev = classify_severity(det.damage_type, det.box, frame.shape, crop)
        if recurrence is None:  # earlier reports at this spot, counted once before this upload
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
        raise ValueError("Could not read this image file. Please upload a valid JPG or PNG photo.")
    recurrence = database.count_nearby(conn, lat, lon) if conn else 0
    frame, results = process_frame(frame, detector, conn, Path(path).name, 0, lat, lon, road_type,
                                   conf=conf, recurrence=recurrence)
    cv2.imwrite(str(out_path), frame)
    return results


def _video_writer(out_path, fps, size):
    """Open a writer in a format browsers can play: H.264 MP4, else WebM (VP8), else MPEG-4."""
    for fourcc, ext in (("avc1", ".mp4"), ("VP80", ".webm"), ("mp4v", ".mp4")):
        p = Path(out_path).with_suffix(ext)
        w = cv2.VideoWriter(str(p), cv2.VideoWriter_fourcc(*fourcc), fps, size)
        if w.isOpened():
            return w, p
        w.release()
    raise RuntimeError("No video encoder available")


def process_video(path, detector, conn, out_path, lat=None, lon=None, road_type=None,
                  detect_fps=VIDEO_DETECT_FPS, store_every_s=3, max_seconds=VIDEO_MAX_SECONDS, conf=None):
    """Annotate a road video. Detection runs about detect_fps times a second (boxes are kept on the
    frames in between) so long videos finish on a slow CPU; detections are stored about once every
    store_every_s seconds to avoid saving the same pothole many times. Returns (results, output_path)."""
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise ValueError("Could not read this video file. Please upload an MP4, MOV, AVI or MKV video.")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    writer, out_path = _video_writer(out_path, fps, (w, h))
    step = max(1, round(fps / detect_fps))
    store_step = max(step, round(fps * store_every_s) // step * step)
    recurrence = database.count_nearby(conn, lat, lon) if conn else 0
    all_results, i, last = [], 0, None
    while i < fps * max_seconds:
        ok, frame = cap.read()
        if not ok:
            break
        if i % step == 0:
            raw = frame.copy()
            frame, res = process_frame(frame, detector, conn, Path(path).name, i, lat, lon, road_type,
                                       save=i % store_step == 0, conf=conf, recurrence=recurrence)
            last = (raw, frame)
            if i % store_step == 0:
                all_results.extend(res)
        elif last is not None:
            # reuse the latest boxes: copy the drawn pixels where the annotated frame differs
            mask = (last[0] != last[1]).any(axis=2)
            frame[mask] = last[1][mask]
        writer.write(frame)
        i += 1
    cap.release()
    writer.release()
    if i == 0:
        raise ValueError("This video has no readable frames.")
    return all_results, out_path
