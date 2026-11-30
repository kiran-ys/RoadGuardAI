"""End-to-end test of the whole app with the trained model on REAL road images and a real-frame video.

Checks: upload page, image analysis, video analysis, saving to the database with GPS, repeat-report
detection, dashboard, status update and the JSON API. Saves annotated sample images for the PPT/report.

Usage: python scripts/e2e_test.py [--weights weights/best.pt] [--n 8]
Writes results/e2e_report.txt and results/samples/*.jpg
"""
import argparse, os, re, shutil, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--weights", default="weights/best.pt"); ap.add_argument("--n", type=int, default=8)
ap.add_argument("--images", default="datasets/rdd_yolo/images/val")
a = ap.parse_args()
tmp = Path(tempfile.mkdtemp())
os.environ["ROADGUARD_MODEL"] = str(ROOT / a.weights)
os.environ["ROADGUARD_DB"] = str(tmp / "e2e.db")
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

import cv2  # noqa: E402
import app as A  # noqa: E402

lines, ok_all = [], True


def check(name, ok, detail=""):
    global ok_all
    ok_all &= bool(ok)
    lines.append(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}".rstrip())


c = A.app.test_client()
check("upload page loads", c.get("/").status_code == 200)

# Pick real validation images that contain labelled damage (potholes first, they are clearest)
lbl_dir = Path(a.images.replace("images", "labels"))
cands = []
for lf in sorted(lbl_dir.glob("*.txt")):
    cls = [l.split()[0] for l in lf.read_text().splitlines() if l.strip()]
    if cls:
        cands.append((0 if "3" in cls else 1, lf.stem))
cands.sort()
# Fair mix: half India, half Czech (the model is weaker on Czech roads)
india = [s for _, s in cands if s.startswith("India")]; czech = [s for _, s in cands if s.startswith("Czech")]
picks = india[: (a.n + 1) // 2] + czech[: a.n // 2]
samples = ROOT / "results" / "samples"; shutil.rmtree(samples, ignore_errors=True); samples.mkdir(parents=True)
total_dets, found = 0, 0
for i, stem in enumerate(picks):
    img = Path(a.images) / f"{stem}.jpg"
    lat, lon = 12.9716 + i * 0.01, 77.5946  # spread on the map
    r = c.post("/analyze", data={"file": open(img, "rb"), "lat": str(lat), "lon": str(lon), "road_type": "state_highway"},
               content_type="multipart/form-data")
    m = re.search(rb"(\d+) detections?", r.data)
    n = int(m.group(1)) if m else -1
    total_dets += max(n, 0); found += n > 0
    out = re.search(rb'/uploads/([0-9a-f]+_out\.jpg)', r.data)
    if out:
        shutil.copy(A.UPLOAD_DIR / out.group(1).decode(), samples / f"sample_{i+1}_{stem}.jpg")
    check(f"image {stem}", r.status_code == 200 and n >= 0, f"-> {n} detections")
check("model finds damage on most labelled images", found >= max(1, len(picks) // 2), f"({found}/{len(picks)} images)")

# Repeat report at the same spot should raise recurrence
first = Path(a.images) / f"{picks[0]}.jpg"
c.post("/analyze", data={"file": open(first, "rb"), "lat": "12.9716", "lon": "77.5946"}, content_type="multipart/form-data")
rows = c.get("/api/detections").json
check("repeat report detected", any(r["recurrence"] > 0 for r in rows), f"(max recurrence {max([r['recurrence'] for r in rows] or [0])})")

# Short video made from real frames
vid = tmp / "road.mp4"
frames = [cv2.resize(cv2.imread(str(Path(a.images) / f"{s}.jpg")), (640, 640)) for s in picks]
w = cv2.VideoWriter(str(vid), cv2.VideoWriter_fourcc(*"mp4v"), 10, (640, 640))
for f in frames:
    for _ in range(15):
        w.write(f)
w.release()
r = c.post("/analyze", data={"file": open(vid, "rb"), "lat": "12.95", "lon": "77.60"}, content_type="multipart/form-data")
vm = re.search(rb'/uploads/([0-9a-f]+_out\.(mp4|webm))', r.data)
check("video analysis", r.status_code == 200 and vm is not None, f"({vm.group(2).decode() if vm else 'no output'})")
if vm:
    vout = A.UPLOAD_DIR / vm.group(1).decode(); cap = cv2.VideoCapture(str(vout))
    fourcc = int(cap.get(cv2.CAP_PROP_FOURCC)).to_bytes(4, "little").decode(errors="replace"); cap.release()
    check("video plays in browsers (H.264 or VP8)", fourcc.lower() in ("avc1", "h264", "vp80", "vp8 "), f"(codec {fourcc})")

# Robustness of the web app itself
bad = tmp / "fake.jpg"; bad.write_bytes(b"not an image")
r = c.post("/analyze", data={"file": open(bad, "rb")}, content_type="multipart/form-data")
check("corrupt image gives a friendly error", r.status_code == 200 and b"Could not read" in r.data)
r = c.post("/analyze", data={"file": (open(bad, "rb"), "x.exe")}, content_type="multipart/form-data")
check("wrong file type rejected", r.status_code == 200 and b"Unsupported" in r.data)
check("invalid status rejected", c.post("/status/1", data={"status": "Hacked"}).status_code == 400)
# One upload with several detections must not count itself as repeat reports
multi = [x for x in c.get("/api/detections").json if x["source_file"].endswith(".jpg")]
by_file = {}
for x in multi:
    by_file.setdefault(x["source_file"], set()).add(x["recurrence"])
check("same-photo detections share one recurrence value", all(len(v) == 1 for v in by_file.values()))

d = c.get("/dashboard")
check("dashboard loads", d.status_code == 200 and b"Maintenance queue" in d.data)
rows = c.get("/api/detections").json
check("detections saved with GPS", rows and all(r["latitude"] is not None for r in rows), f"({len(rows)} rows)")
if rows:
    c.post(f"/status/{rows[0]['id']}", data={"status": "Repaired"})
    st = [r["status"] for r in c.get("/api/detections").json if r["id"] == rows[0]["id"]]
    check("status update", st == ["Repaired"])
    sev = {}; band = {}
    for r in rows:
        sev[r["severity"]] = sev.get(r["severity"], 0) + 1; band[r["priority_band"]] = band.get(r["priority_band"], 0) + 1
    lines.append(f"Severity mix: {sev}   Priority bands: {band}")
lines.append(f"Total detections on {len(picks)} real images: {total_dets}")
lines.append(f"Annotated samples saved in results/samples/ ({len(list(samples.glob('*.jpg')))} images)")
lines.insert(0, f"END-TO-END TEST: {'ALL PASSED' if ok_all else 'SOME CHECKS FAILED'}  (model: {a.weights})")
report = ROOT / "results" / "e2e_report.txt"
report.write_text("\n".join(lines) + "\n")
print("\n".join(lines))
for f in A.UPLOAD_DIR.glob("*"):
    if f.is_file() and f.name != ".gitkeep":
        f.unlink()
sys.exit(0 if ok_all else 1)
