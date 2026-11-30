"""RoadGuard AI web app. Run: python app.py  then open http://127.0.0.1:5000"""
import uuid
from pathlib import Path

from flask import Flask, jsonify, redirect, render_template, request, send_from_directory, url_for

from roadguard import database
from roadguard.config import CONF_THRESHOLD, DISPLAY_NAMES, ROAD_IMPORTANCE, UPLOAD_DIR
from roadguard.geo import exif_gps

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
VIDEO_EXT = {".mp4", ".avi", ".mov", ".mkv"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024
UPLOAD_DIR.mkdir(exist_ok=True)
_detector = None
# Upload-page sensitivity -> confidence threshold. Close-ups and small web images score lower
# than the dashcam-style training photos, so "high" helps there (with more false alarms).
SENSITIVITY = {"normal": CONF_THRESHOLD, "high": 0.10, "very_high": 0.05}


def get_detector():
    global _detector
    if _detector is None:
        from roadguard.detector import RoadDamageDetector
        _detector = RoadDamageDetector()
    return _detector


def _float(v):
    try:
        return float(v) if v not in (None, "") else None
    except ValueError:
        return None


@app.context_processor
def inject():
    return {"display": DISPLAY_NAMES, "road_types": list(ROAD_IMPORTANCE)}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    f = request.files.get("file")
    if not f or not f.filename:
        return render_template("index.html", error="Please choose an image or video.")
    ext = Path(f.filename).suffix.lower()
    if ext not in IMAGE_EXT | VIDEO_EXT:
        return render_template("index.html", error=f"Unsupported file type: {ext}")
    uid = uuid.uuid4().hex[:10]
    src = UPLOAD_DIR / f"{uid}{ext}"
    f.save(src)
    lat, lon = _float(request.form.get("lat")), _float(request.form.get("lon"))
    if lat is None and ext in IMAGE_EXT and (gps := exif_gps(src)):
        lat, lon = gps
    road_type = request.form.get("road_type") or None
    conf = SENSITIVITY.get(request.form.get("sensitivity", "normal"), CONF_THRESHOLD)
    try:
        detector = get_detector()
    except Exception as e:  # missing weights / ultralytics
        return render_template("index.html", error=str(e))

    from roadguard import pipeline
    conn = database.connect()
    try:
        if ext in IMAGE_EXT:
            out = UPLOAD_DIR / f"{uid}_out.jpg"
            results = pipeline.process_image(src, detector, conn, out, lat, lon, road_type, conf=conf)
            kind = "image"
        else:
            results, out = pipeline.process_video(src, detector, conn, UPLOAD_DIR / f"{uid}_out.mp4",
                                                  lat, lon, road_type, conf=conf)
            kind = "video"
    except ValueError as e:  # unreadable / corrupt file
        src.unlink(missing_ok=True)
        return render_template("index.html", error=str(e))
    finally:
        conn.close()
    results.sort(key=lambda r: -r["priority_score"])
    return render_template("result.html", results=results, output=out.name, kind=kind,
                           lat=lat, lon=lon, conf=conf)


@app.route("/uploads/<path:name>")
def uploads(name):
    return send_from_directory(UPLOAD_DIR, name)


@app.route("/dashboard")
def dashboard():
    conn = database.connect()
    rows, s = database.all_detections(conn), database.stats(conn)
    conn.close()
    return render_template("dashboard.html", rows=rows, stats=s, statuses=database.STATUSES)


@app.route("/status/<int:det_id>", methods=["POST"])
def status(det_id):
    conn = database.connect()
    try:
        database.set_status(conn, det_id, request.form.get("status", ""))
    except ValueError:
        return "Invalid status", 400
    finally:
        conn.close()
    return redirect(url_for("dashboard"))


@app.route("/api/detections")
def api_detections():
    conn = database.connect()
    rows = database.all_detections(conn)
    conn.close()
    return jsonify(rows)


if __name__ == "__main__":
    import os
    app.run(debug=True, port=int(os.environ.get("PORT", 5000)))
