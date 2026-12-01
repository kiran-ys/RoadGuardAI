"""Fill the college ML report template with the RoadGuard AI report.

Usage (from docs/report_build):  python build_report.py
Reads unpacked/ (the template, unzipped and run-merged) and writes RoadGuard_AI_ML_Report.docx.
"""
import re, shutil, struct, zipfile
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SRC = HERE / "unpacked"
OUT_DIR = HERE / "out"
OUT = ROOT / "docs" / "RoadGuard_AI_ML_Report.docx"

TITLE = "RoadGuard AI: Severity-Aware Road Damage Detection and Intelligent Maintenance Prioritization Using Deep Learning"
SHORT = "RoadGuard AI"
GUIDE = "C P Sathishkumar"
GUIDE_DES = "Assistant Professor"
STUDENTS = ["Keshava R", "Kiran Kumar D K", "Kiran R", "Kiran Y S", "K R Kotresh"]
SRNS = ["24SUUBECS0929", "24UUBECS0935", "24SUUBECS0940", "24SUUBECS0942", "24SUUBELCS035"]  # as given by the team

# ---------------------------------------------------------------- XML helpers
def run(text, b=False, i=False, sz=None, font=None, color=None):
    rp = ""
    if font: rp += f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>'
    if b: rp += "<w:b/>"
    if i: rp += "<w:i/>"
    if color: rp += f'<w:color w:val="{color}"/>'
    if sz: rp += f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
    rp = f"<w:rPr>{rp}</w:rPr>" if rp else ""
    return f'<w:r>{rp}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'

def rich(text, **kw):
    """**bold** segments inside a sentence."""
    out = []
    for k, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        if part:
            out.append(run(part, b=(k % 2 == 1) or kw.get("b", False), **{a: v for a, v in kw.items() if a != "b"}))
    return "".join(out)

def P(text, jc="both", before=120, after=60, style="10", keep=False, **kw):
    kp = "<w:keepNext/>" if keep else ""
    return (f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{kp}<w:spacing w:before="{before}" w:after="{after}" '
            f'w:line="360" w:lineRule="auto"/><w:ind w:left="165" w:right="135"/><w:jc w:val="{jc}"/></w:pPr>'
            f"{rich(text, **kw)}</w:p>")

def H(text):  # sub-heading (template "heading 4")
    return (f'<w:p><w:pPr><w:pStyle w:val="5"/><w:keepNext/><w:spacing w:before="280" w:after="80"/>'
            f'<w:ind w:left="165"/></w:pPr>{run(text)}</w:p>')

def H2(text):  # minor heading: bold body text
    return P(text, before=200, after=40, keep=True, b=True)

def BUL(text):
    return (f'<w:p><w:pPr><w:pStyle w:val="11"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="10"/></w:numPr>'
            f'<w:spacing w:before="40" w:after="40" w:line="336" w:lineRule="auto"/><w:ind w:left="720" w:hanging="360"/>'
            f'<w:jc w:val="both"/></w:pPr>{rich(text, sz=24)}</w:p>')

def NUM(text):
    return (f'<w:p><w:pPr><w:pStyle w:val="11"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="11"/></w:numPr>'
            f'<w:spacing w:before="40" w:after="40" w:line="336" w:lineRule="auto"/><w:ind w:left="720" w:hanging="360"/>'
            f'<w:jc w:val="both"/></w:pPr>{rich(text, sz=24)}</w:p>')

def CAP(text):
    return (f'<w:p><w:pPr><w:pStyle w:val="10"/><w:spacing w:before="60" w:after="200"/><w:jc w:val="center"/></w:pPr>'
            f"{run(text, i=True, sz=22)}</w:p>")

def CODE(lines):
    out = []
    for k, ln in enumerate(lines):
        out.append(f'<w:p><w:pPr><w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
                   f'<w:ind w:left="284" w:right="135"/></w:pPr>{run(ln if ln else " ", font="Courier New", sz=17)}</w:p>')
    return "".join(out) + P("", before=0, after=60)

TABLE_W = 9300
def TABLE(rows, widths, caption=None, sz=21):
    widths = [round(TABLE_W * w / sum(widths)) for w in widths]
    def cell(t, w, head):
        fill = '<w:shd w:val="clear" w:color="auto" w:fill="D9E2F3"/>' if head else ""
        return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{fill}<w:vAlign w:val="center"/></w:tcPr>'
                f'<w:p><w:pPr><w:pStyle w:val="12"/><w:spacing w:before="40" w:after="40"/><w:ind w:left="80" w:right="80"/></w:pPr>'
                f"{rich(str(t), b=head, sz=sz)}</w:p></w:tc>")
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    trs = []
    for r_i, r in enumerate(rows):
        hdr = '<w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>' if r_i == 0 else '<w:trPr><w:cantSplit/></w:trPr>'
        trs.append(f"<w:tr>{hdr}" + "".join(cell(t, w, r_i == 0) for t, w in zip(r, widths)) + "</w:tr>")
    b = '<w:{0} w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
    borders = "".join(b.format(s) for s in ["top", "left", "bottom", "right", "insideH", "insideV"])
    tbl = (f'<w:tbl><w:tblPr><w:tblW w:w="{TABLE_W}" w:type="dxa"/><w:jc w:val="center"/><w:tblBorders>{borders}</w:tblBorders>'
           f'<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="60" w:type="dxa"/><w:right w:w="60" w:type="dxa"/></w:tblCellMar></w:tblPr>'
           f"<w:tblGrid>{grid}</w:tblGrid>{''.join(trs)}</w:tbl>")
    pre = (f'<w:p><w:pPr><w:pStyle w:val="10"/><w:keepNext/><w:spacing w:before="200" w:after="60"/><w:jc w:val="center"/></w:pPr>'
           f"{run(caption, b=True, sz=22)}</w:p>") if caption else ""
    return pre + tbl + P("", before=0, after=60)

# images ---------------------------------------------------------------
IMAGES = []  # (rid, target, src)
def img_size(path):
    data = Path(path).read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    i = 2
    while i < len(data):
        if data[i] != 0xFF: i += 1; continue
        m = data[i + 1]
        if m in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9]); return w, h
        i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    raise ValueError(path)

def IMG(path, width_in, caption, alt):
    n = len(IMAGES) + 1
    rid, ext = f"rIdRG{n}", Path(path).suffix.lower().lstrip(".")
    target = f"media/rg_{n}.{ext}"
    IMAGES.append((rid, target, path))
    w, h = img_size(path)
    cx = int(width_in * 914400); cy = int(cx * h / w)
    if cy > int(7.2 * 914400):
        cy = int(7.2 * 914400); cx = int(cy * w / h)
    d = (f'<w:p><w:pPr><w:pStyle w:val="10"/><w:keepNext/><w:spacing w:before="160" w:after="0"/><w:jc w:val="center"/></w:pPr>'
         f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
         f'<wp:docPr id="{900 + n}" name="Picture {900 + n}" descr="{escape(alt)}"/>'
         f'<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
         f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
         f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="{900 + n}" name="rg_{n}.{ext}"/><pic:cNvPicPr/></pic:nvPicPr>'
         f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
         f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
         f"</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>")
    return d + CAP(caption)

PB = '<w:p><w:pPr><w:pStyle w:val="10"/></w:pPr><w:r><w:br w:type="page"/></w:r></w:p>'
R = lambda p: str(ROOT / p)

# ---------------------------------------------------------------- content
ABSTRACT = [
    P("Road surface damage such as potholes and cracks is a major cause of accidents, vehicle damage and rising maintenance costs. "
      "In most Indian cities, roads are still inspected manually, which is slow, subjective and gives no clear order in which damage should be repaired. "
      "Existing deep-learning work mostly stops at detecting damage and does not say how severe it is or what to fix first."),
    P("This mini project presents **RoadGuard AI**, a severity-aware road damage detection and maintenance prioritization system. "
      "Two lightweight object detectors, **YOLOv8n** and **YOLO11n**, were trained with transfer learning on the India and Czech subsets of the public "
      "**RDD2022** dataset (10,535 images, four damage classes: longitudinal crack, transverse crack, alligator crack and pothole). "
      "Each detection is graded Low, Medium or High from its relative area and crack-pixel coverage, using thresholds calibrated on 8,576 real damage boxes. "
      "A transparent priority score from 0 to 100 then combines severity, damage-type risk, damage area, repeat reports within 25 m and road importance."),
    P("YOLOv8n achieved the best result, with **precision 0.405, recall 0.340, F1 0.370 and mAP50 0.337** on 2,107 validation images at about 40 frames per second, "
      "and was selected for the application. Robustness tests show that the model is stable under dark, bright and shadow conditions but loses about half its accuracy "
      "under motion blur, and a domain study shows a gap between Indian (mAP50 0.333) and Czech (0.256) roads."),
    P("The complete system is delivered as a Flask web application with image and video analysis, an SQLite database with GPS and repeat-report tracking, "
      "and an interactive dashboard with a map, charts and a repair queue. The model is exported to ONNX so that the application runs without PyTorch, "
      "and it is deployed free of cost on Render at https://roadguard-ai-isca.onrender.com. Twenty automated end-to-end checks pass on both the local and the live system."),
    P("**Keywords:** road damage detection, YOLOv8, deep learning, severity estimation, maintenance prioritization, RDD2022, ONNX, Flask."),
]

INTRO = [
    H("1.1 Background"),
    P("Roads are the backbone of transport in India. Damage to the road surface, such as potholes and different kinds of cracks, reduces ride quality, "
      "damages vehicles and is a direct cause of accidents, especially for two-wheelers. Small cracks that are not repaired in time grow into potholes, "
      "and the cost of repair rises sharply as damage spreads."),
    P("Today, most road inspection is done manually: engineers or contractors drive along roads and note damage by eye. This is slow and expensive, "
      "depends on the person doing it, and is done only occasionally. Most importantly, it produces a list of problems rather than a decision about which "
      "damage should be repaired first with a limited budget."),
    H("1.2 Role of Machine Learning"),
    P("Deep-learning object detectors can find and classify objects in images in real time. Trained on labelled road images, they can recognise cracks and potholes "
      "in photos taken by phones or dashboard cameras. This turns road inspection into a fast, repeatable and low-cost process that can cover far more roads than a manual survey."),
    P("However, detection alone does not solve the maintenance problem. A hairline crack and a deep pothole are both “damage”, but they need very different responses. "
      "RoadGuard AI therefore adds two further steps after detection: estimating the **visual severity** of each damage and converting it into an explainable **maintenance priority**."),
    H("1.3 About this Project"),
    P("RoadGuard AI is a complete, working system rather than only a trained model. A user uploads a road photo or video with its location and road type. "
      "The system detects four types of damage, grades each one, calculates a priority score with a breakdown of the reasons, stores the result with its GPS location, "
      "and shows everything on a dashboard that road authorities can use to plan repairs."),
    H("1.4 Organisation of the Report"),
    P("Chapter 2 reviews related work. Chapter 3 defines the problem, objectives and methodology. Chapter 4 describes the implementation. "
      "Chapter 5 presents the results, Chapter 6 gives conclusions and future work, Chapter 7 lists the references, and the Appendix contains sample source code."),
]

LIT = [
    P("Road damage detection with deep learning has been studied widely in the last few years. The main works that shaped this project are summarised below."),
    H("2.1 Related Work"),
    P("**Maeda et al. (2018)** created one of the first large road damage datasets, with 9,053 smartphone images from Japan labelled with eight damage types, "
      "and showed that a convolutional object detector can run on a smartphone. Their work established road damage detection as an object detection task, but it only detects damage."),
    P("**Arya et al. (2021, 2024)** extended this work to several countries and released the **RDD2022** dataset with images from Japan, India, the Czech Republic, Norway, "
      "the United States and China. They showed that models trained on one country lose accuracy on another, which motivates the domain study in this project. "
      "RDD2022 is the training data used here."),
    P("**Redmon et al. (2016)** introduced YOLO (You Only Look Once), a single-stage detector that predicts boxes and classes in one pass, making real-time detection possible. "
      "The **Ultralytics YOLOv8 (2023)** and **YOLO11 (2024)** models are recent members of this family with anchor-free heads and improved accuracy for small models, "
      "and are the two models compared in this project."),
    P("**Lin et al. (2014)** released the COCO dataset. Models pre-trained on COCO learn general visual features, which allows **transfer learning**: "
      "fine-tuning on a smaller task-specific dataset such as road damage, with far less data and training time."),
    H("2.2 Summary of the Literature"),
    TABLE([["Work", "Method", "Gap addressed by RoadGuard AI"],
           ["Maeda et al., 2018", "CNN detector on 9,053 Japanese smartphone images, 8 damage types", "Detection only; no severity or repair priority"],
           ["Arya et al., 2021", "Multi-country road damage detection and transfer between countries", "Shows the domain gap; no maintenance decision"],
           ["Arya et al., RDD2022, 2024", "Public multi-country dataset with 4 main damage classes", "Dataset only; used as our training data"],
           ["Redmon et al., 2016 (YOLO)", "Single-stage real-time object detection", "General method; adapted to road damage"],
           ["Ultralytics YOLOv8 / YOLO11", "Modern anchor-free YOLO models with nano variants", "Compared in this project for accuracy and speed"]],
          [24, 40, 36], "Table 2.1: Summary of related work"),
    H("2.3 Research Gap"),
    P("Most earlier work either detects damage or grades severity, but rarely combines **detection, severity estimation, an explainable priority score and a geotagged dashboard** "
      "in one deployable system. Few studies also measure how well models trained on public data transfer to Indian roads, or how they behave in difficult lighting and blur. "
      "RoadGuard AI addresses these gaps."),
]

METH = [
    H("3.1 Problem Definition"),
    P("Given a road image or video, together with its location and road type, the problem is to (i) detect and classify road damage into four classes: longitudinal crack, "
      "transverse crack, alligator crack and pothole; (ii) estimate the visual severity of each detection as Low, Medium or High; and (iii) assign a maintenance priority "
      "so that road authorities can decide what to repair first. The solution must be fast enough for video, transparent in its decisions, usable through a simple web interface, "
      "and deployable at no cost."),
    H("3.2 Objectives"),
    NUM("Train and compare lightweight YOLO models (YOLOv8n and YOLO11n) to detect four road damage types."),
    NUM("Estimate damage severity (Low / Medium / High) from measurable image features, with thresholds calibrated on real data."),
    NUM("Compute a transparent 0–100 maintenance priority score with a per-factor explanation."),
    NUM("Store detections with GPS location and repeat-report count in a database."),
    NUM("Present results in a web dashboard with a map, charts and a repair queue."),
    NUM("Study robustness to lighting and blur, and the domain gap between countries."),
    NUM("Test the complete system end to end and deploy it on a free cloud platform."),
    H("3.3 Methodology"),
    P("The work followed nine phases: setup, dataset preparation, model training, severity and priority engine, web application and database, dashboard, "
      "research and evaluation, report and presentation, and deployment. The overall flow of the system is shown below."),
    TABLE([["Step", "Stage", "What happens"],
           ["1", "Upload", "User uploads a road photo or video with latitude, longitude and road type (GPS is also read from photo EXIF)"],
           ["2", "Detect", "YOLOv8n finds damage and returns class, confidence and bounding box"],
           ["3", "Severity", "Area ratio and crack-pixel coverage give Low, Medium or High"],
           ["4", "Priority", "Five weighted factors give a 0–100 score and a band"],
           ["5", "Store", "Result saved in SQLite with location, recurrence and status"],
           ["6", "Visualise", "Annotated output, dashboard map, charts and repair queue"]],
          [8, 16, 76], "Table 3.1: System workflow"),
    H2("Dataset"),
    P("The India and Czech subsets of **RDD2022** were used: 10,535 images with 8,576 labelled boxes. The original Pascal VOC XML labels were converted to YOLO format and mapped to four classes "
      "(D00 longitudinal crack, D10 transverse crack, D20 alligator crack, D40 pothole). The data was split 80/20 into 8,428 training and 2,107 validation images with a fixed random seed."),
    H2("Model training"),
    P("COCO-pretrained YOLOv8n and YOLO11n were fine-tuned (transfer learning) for 30 epochs each with batch size 16 and 640-pixel input on an Apple M4 GPU. "
      "Augmentation (brightness, saturation, horizontal flips and mosaic) was used so that the model generalises to different lighting and road scenes. "
      "Both models were trained with identical data and settings for a fair comparison."),
    H2("Severity estimation"),
    P("For each detection, the **area ratio** (box area divided by image area) is multiplied by (0.5 + crack coverage), where coverage is the fraction of dark crack pixels inside the box found by adaptive thresholding. "
      "Per-class thresholds were set at the 33rd and 66th percentiles of 8,576 real damage boxes, so that Low, Medium and High each cover about a third of real damage."),
    H2("Priority scoring"),
    P("Priority = 100 × (0.35 × severity + 0.25 × damage-type risk + 0.15 × area + 0.15 × recurrence + 0.10 × road importance). "
      "Damage-type risk is 1.0 for potholes, 0.75 for alligator cracks, 0.5 for transverse and 0.4 for longitudinal cracks. Recurrence counts earlier reports within 25 metres (haversine distance, capped at 5). "
      "Road importance ranges from 0.3 (local road) to 1.0 (national highway). Scores of 70 and above are Urgent, 45 and above High, 25 and above Medium, and below that Low."),
    H2("Evaluation"),
    P("Models were evaluated with precision, recall, F1-score, mAP50, mAP50-95 and inference speed (FPS). The confidence threshold was set to 0.20, which maximised F1 on the validation set. "
      "Robustness was tested by re-evaluating on darkened, brightened, shadowed and blurred copies of the validation images, and the domain gap by evaluating India and Czech images separately."),
    H2("Tools and technologies"),
    TABLE([["Area", "Technology"],
           ["Language", "Python 3"],
           ["Deep learning", "Ultralytics YOLO (YOLOv8n, YOLO11n), PyTorch with Apple MPS GPU"],
           ["Serving", "ONNX and ONNX Runtime (no PyTorch needed on the server)"],
           ["Image processing", "OpenCV, NumPy, Pillow"],
           ["Web and database", "Flask, Jinja2 templates, SQLite, Gunicorn"],
           ["Dashboard", "Leaflet (map), Chart.js (charts)"],
           ["Testing", "pytest unit tests, automated end-to-end test with Flask test client"],
           ["Deployment", "GitHub, Render.com free web service"]],
          [28, 72], "Table 3.2: Tools and technologies used"),
]

IMPL = [
    H("4.1 Project Structure"),
    P("The code is organised as a Python package (roadguard) used by the web application and by separate scripts for data, training and research. All thresholds and weights live in a single configuration file so the system stays transparent and easy to tune."),
    TABLE([["File / folder", "Purpose"],
           ["roadguard/config.py", "All thresholds, weights, class names and settings"],
           ["roadguard/detector.py", "YOLO detector (PyTorch .pt) and light ONNX detector for hosting"],
           ["roadguard/severity.py", "Low / Medium / High from area ratio and crack coverage"],
           ["roadguard/priority.py", "0–100 priority score with per-factor breakdown"],
           ["roadguard/database.py", "SQLite storage, recurrence lookup and statistics"],
           ["roadguard/pipeline.py", "Detect → severity → priority → store → annotate (image and video)"],
           ["app.py, templates/, static/", "Flask web app: upload page, result page, dashboard, JSON API"],
           ["scripts/", "Download, prepare, train, evaluate, robustness, domain study, end-to-end test"],
           ["render.yaml", "Free deployment configuration for Render"]],
          [32, 68], "Table 4.1: Main modules"),
    H("4.2 Data Preparation"),
    P("The official per-country download links of RDD2022 were no longer available, so a downloader was written that reads only the India and Czech parts from the 13 GB archive using HTTP range requests, "
      "with resumable downloads for a slow internet connection. A preparation script converts the XML annotations to YOLO text labels, drops unused classes and creates the train/validation split and data.yaml file."),
    IMG(R("results/dataset_stats.png"), 6.0, "Figure 4.1: Number of labelled boxes per damage class", "Bar chart of damage class counts"),
    H("4.3 Model Training"),
    P("Training was run with a script that trains one or more models in sequence and saves the best weights of each. YOLO11n took about four hours and YOLOv8n about the same on the MacBook Air M4 GPU. "
      "Training ran unattended in the background with automatic follow-up scripts, which evaluated the models, chose the better one by mAP50, ran the robustness and domain studies, "
      "built the charts, ran the end-to-end test and exported the ONNX model."),
    IMG(R("results/yolov8n_results.png"), 6.3, "Figure 4.2: YOLOv8n training curves: losses fall and precision, recall and mAP rise over 30 epochs", "Training loss and metric curves"),
    H("4.4 Web Application"),
    P("The Flask application has three main pages. The **Analyze** page accepts an image or video, latitude and longitude, road type and a detection sensitivity (Normal 20%, High 10%, Very high 5%). "
      "The **Result** page shows the annotated output with a table of each damage, its confidence, severity, area and priority, and a breakdown of why it received that priority. "
      "The **Dashboard** shows totals, a Leaflet map of all geotagged damage, severity and damage-type charts, and a repair queue where each item can be marked Pending, In Progress or Repaired. "
      "A JSON API (/api/detections) exposes the data for other systems."),
    P("For video, detection runs a few times per second and the latest boxes are drawn on the frames in between, so that long videos finish quickly on a CPU. "
      "Detections are stored about once every three seconds to avoid saving the same pothole many times, and the output is written in a format that browsers can play (H.264 MP4 or WebM)."),
    IMG(str(HERE / "dashboard.jpg"), 6.2, "Figure 4.3: Live dashboard with damage map, severity distribution and damage types", "RoadGuard AI dashboard screenshot"),
    H("4.5 Deployment"),
    P("To run on a free server with 512 MB of memory, the trained model was exported to ONNX (12 MB). A small detector class runs the ONNX model with ONNX Runtime and OpenCV, "
      "producing exactly the same boxes as the PyTorch model but without installing PyTorch. The project is hosted on GitHub and deployed on Render using a blueprint file; "
      "every push to the main branch redeploys automatically. The live application is available at https://roadguard-ai-isca.onrender.com."),
    H("4.6 Testing"),
    P("Four unit tests cover severity, priority and recurrence. An automated end-to-end test drives the whole web application with real validation images and a video built from real frames, "
      "and performs 20 checks, including detection on real photos, repeat-report detection, browser-playable video output, rejection of corrupt files and invalid input, dashboard loading, "
      "GPS storage and status updates. All checks pass locally, in a clean install without PyTorch, and against the live server."),
]

RES = [
    H("5.1 Model Comparison"),
    P("Both models were evaluated on the same 2,107 validation images. YOLOv8n gave higher precision, F1-score and mAP at almost the same speed, and was therefore chosen for the application."),
    TABLE([["Model", "Precision", "Recall", "F1", "mAP50", "mAP50-95", "FPS"],
           ["YOLO11n", "0.363", "0.359", "0.361", "0.324", "0.137", "42"],
           ["**YOLOv8n (chosen)**", "**0.405**", "0.340", "**0.370**", "**0.337**", "**0.144**", "40"]],
          [26, 13, 12, 11, 12, 14, 12], "Table 5.1: Model comparison on RDD2022 India + Czech validation set"),
    IMG(R("results/model_comparison.png"), 6.2, "Figure 5.1: Comparison of YOLO11n and YOLOv8n", "Bar chart comparing the two models"),
    P("A mAP50 of 0.337 is in the expected range for nano-sized models trained for 30 epochs on RDD2022, a difficult dataset with thin cracks and varied scenes. "
      "Accuracy was still rising at the last epoch, so longer training would improve it further."),
    H("5.2 Per-class Behaviour"),
    P("The normalised confusion matrix shows that potholes and alligator cracks are recognised best, as they are large and distinctive. Transverse cracks are the hardest class, "
      "because they have the fewest training examples (467 boxes) and are thin. Some damage is missed and counted as background, which lowers recall."),
    IMG(R("results/yolov8n_confusion_matrix_normalized.png"), 5.0, "Figure 5.2: Normalised confusion matrix of YOLOv8n", "Confusion matrix"),
    H("5.3 Robustness"),
    TABLE([["Condition", "Precision", "Recall", "mAP50"],
           ["Original", "0.398", "0.341", "0.336"],
           ["Dark", "0.402", "0.335", "0.325"],
           ["Shadow", "0.375", "0.323", "0.300"],
           ["Bright", "0.374", "0.321", "0.297"],
           ["Motion blur", "0.248", "0.157", "0.155"]],
          [34, 22, 22, 22], "Table 5.2: Robustness of YOLOv8n"),
    P("The model is stable in dark, bright and shadow conditions, losing at most 0.04 mAP50, thanks to the brightness and colour augmentation. Motion blur, however, roughly halves accuracy. "
      "In practice this means cameras should be mounted firmly and blurred frames should be avoided."),
    IMG(R("results/robustness.png"), 6.0, "Figure 5.3: Effect of image conditions on accuracy", "Robustness bar chart"),
    H("5.4 Domain Study"),
    TABLE([["Test set", "Precision", "Recall", "F1", "mAP50"],
           ["All validation (2,107 images)", "0.405", "0.340", "0.370", "0.337"],
           ["India (1,546 images)", "0.300", "0.349", "0.322", "0.333"],
           ["Czech (561 images)", "0.327", "0.286", "0.305", "0.256"]],
          [40, 15, 15, 15, 15], "Table 5.3: Accuracy by country"),
    P("Indian roads score clearly higher than Czech roads, because most of the training images are Indian. This confirms that models need local data to work well in a new region, "
      "and that fine-tuning on local Indian photos is the most useful next step."),
    H("5.5 Sample Output"),
    IMG(R("results/samples/sample_3_India_India_000109.jpg"), 3.6, "Figure 5.4: Detection on an Indian road, with damage type, confidence, severity and priority", "Annotated Indian road image"),
    IMG(R("results/samples/sample_6_Czech_Czech_000296.jpg"), 3.6, "Figure 5.5: Detection on a Czech road", "Annotated Czech road image"),
    H("5.6 System-level Results"),
    BUL("End-to-end test: **20 of 20 checks pass**; damage was found on 8 of 8 labelled sample images."),
    BUL("Live server: a photo is analysed in about 10 seconds and a 9-second video in about one minute on the free plan."),
    BUL("Every priority is explained: the result page lists how much each factor contributed to the score."),
    H("5.7 Discussion"),
    P("The results show that a lightweight detector, combined with simple and transparent severity and priority rules, can turn ordinary road photos into a ranked repair list. "
      "The main weaknesses are moderate recall, sensitivity to blur, a domain gap between countries, and lower confidence on close-up or very small photos, which differ from the dashcam-style "
      "training images; the detection sensitivity option partly addresses the last point."),
]

CONC = [
    H("6.1 Conclusions"),
    P("RoadGuard AI meets its objectives. Two YOLO models were trained and compared, and YOLOv8n was selected with mAP50 0.337 and F1 0.370 at about 40 FPS. "
      "Severity is estimated with thresholds calibrated on real data, and every detection receives an explainable 0–100 priority score. "
      "The system stores geotagged detections, tracks repeat reports, and presents a dashboard and repair queue for road authorities. "
      "It has been tested end to end and is deployed free of cost as a public web application."),
    P("The project also shows that a complete machine learning product can be built with limited resources: training was done on a laptop GPU, data was downloaded selectively over a slow connection, "
      "and hosting uses a free cloud plan through a light ONNX model."),
    H("6.2 Scope for Future Work"),
    BUL("Collect and label local Indian road photos, including close-ups, and fine-tune the model to close the domain gap."),
    BUL("Train for more epochs and try larger models such as YOLOv8s or YOLOv8m for higher accuracy."),
    BUL("Estimate pothole depth using stereo cameras or depth sensors for a more precise severity."),
    BUL("Build a mobile application for live dashcam detection while driving."),
    BUL("Use a cloud database and send automatic alerts to the responsible road department."),
    BUL("Track repairs over time to measure how quickly damage is fixed and where it returns."),
]

REFS = [
    "H. Maeda, Y. Sekimoto, T. Seto, T. Kashiyama and H. Omata, “Road Damage Detection and Classification Using Deep Neural Networks with Smartphone Images,” Computer-Aided Civil and Infrastructure Engineering, vol. 33, no. 12, pp. 1127–1141, 2018.",
    "D. Arya, H. Maeda, S. K. Ghosh, D. Toshniwal, A. Mraz, T. Kashiyama and Y. Sekimoto, “Deep learning-based road damage detection and classification for multiple countries,” Automation in Construction, vol. 132, 103935, 2021.",
    "D. Arya, H. Maeda, S. K. Ghosh, D. Toshniwal and Y. Sekimoto, “RDD2022: A multi-national image dataset for automatic road damage detection,” Geoscience Data Journal, 2024.",
    "J. Redmon, S. Divvala, R. Girshick and A. Farhadi, “You Only Look Once: Unified, Real-Time Object Detection,” in Proc. IEEE Conference on Computer Vision and Pattern Recognition (CVPR), pp. 779–788, 2016.",
    "T.-Y. Lin et al., “Microsoft COCO: Common Objects in Context,” in Proc. European Conference on Computer Vision (ECCV), pp. 740–755, 2014.",
    "G. Jocher, A. Chaurasia and J. Qiu, “Ultralytics YOLOv8,” software, version 8.0.0, 2023. Available: https://github.com/ultralytics/ultralytics",
    "G. Jocher and J. Qiu, “Ultralytics YOLO11,” software, version 11.0.0, 2024. Available: https://github.com/ultralytics/ultralytics",
    "ONNX Runtime developers, “ONNX Runtime,” 2021. Available: https://onnxruntime.ai",
    "Flask documentation, Pallets Projects. Available: https://flask.palletsprojects.com",
    "RoadGuard AI source code, Team 8, 2026. Available: https://github.com/kiran-ys/RoadGuardAI",
]

def code_from(path, start, end):
    lines = Path(ROOT / path).read_text().splitlines()[start - 1:end]
    return lines

def find_line(path, needle):
    for k, ln in enumerate(Path(ROOT / path).read_text().splitlines(), 1):
        if needle in ln:
            return k
    raise ValueError(needle)

def block(path, start_needle, n):
    s = find_line(path, start_needle)
    return code_from(path, s, s + n - 1)

APPX = [
    P("The complete source code is available at https://github.com/kiran-ys/RoadGuardAI. Selected parts are listed below."),
    H("A.1 Severity Estimation (roadguard/severity.py)"),
    CODE(Path(ROOT / "roadguard/severity.py").read_text().splitlines()),
    H("A.2 Priority Score (roadguard/priority.py)"),
    CODE(Path(ROOT / "roadguard/priority.py").read_text().splitlines()),
    H("A.3 Detection Pipeline for One Frame (roadguard/pipeline.py)"),
    CODE(block("roadguard/pipeline.py", "def process_frame(", 31)),
    H("A.4 Model Training (scripts/train.py)"),
    CODE(Path(ROOT / "scripts/train.py").read_text().splitlines()),
]

# ---------------------------------------------------------------- page estimate
TOTAL_PAGES = 26          # what Word for the Web reported for this layout
PAGE_IN = 9.2             # usable text height per page (A4, template margins)

def _lines(text, sz_half, width_in):
    cpl = max(10, width_in * 72 / (sz_half / 2 * 0.47))
    return max(1, -(-len(text) // int(cpl)))

def height(xml):
    h = 0.0
    for m in re.finditer(r"<w:tbl>.*?</w:tbl>|<w:p>.*?</w:p>", xml, re.S):
        blk = m.group(0)
        if blk.startswith("<w:tbl>"):
            for tr in re.findall(r"<w:tr>.*?</w:tr>", blk, re.S):
                best = 1
                for tc in re.findall(r"<w:tc>.*?</w:tc>", tr, re.S):
                    w = int(re.search(r'w:tcW w:w="(\d+)"', tc).group(1)) / 1440 - 0.15
                    t = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", tc))
                    best = max(best, _lines(t, 21, w))
                h += best * 0.2 + 0.08
            continue
        cy = re.search(r'<wp:extent cx="\d+" cy="(\d+)"', blk)
        if cy:
            h += int(cy.group(1)) / 914400 + 0.15; continue
        t = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", blk))
        szm = re.search(r'<w:sz w:val="(\d+)"', blk); sz = int(szm.group(1)) if szm else 24
        ln = re.search(r'w:line="(\d+)"', blk); mult = int(ln.group(1)) / 240 if ln else 1.15
        sp = sum(int(v) for v in re.findall(r'w:(?:before|after)="(\d+)"', blk)) / 1440
        if 'w:val="5"' in blk[:120]:
            h += 0.5; continue
        h += _lines(t, sz, 6.2) * sz / 2 * mult / 72 + sp
    return h

def page_starts(chapters, front_pages, total):
    import math
    hs = [height(c) for c in chapters]
    raw = [max(1, math.ceil(x / PAGE_IN)) for x in hs]
    # calibrate against Word's real page count: spread the difference over the longest chapters
    diff = (total - front_pages) - sum(raw)
    order = sorted(range(len(hs)), key=lambda k: -(hs[k] / PAGE_IN - raw[k] + (1 if diff > 0 else 0)))
    for k in order[:abs(diff)]:
        raw[k] = max(1, raw[k] + (1 if diff > 0 else -1))
    starts, p = [], front_pages + 1
    for r in raw:
        starts.append(p); p += r
    return starts

# ---------------------------------------------------------------- assemble
def main():
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    shutil.copytree(SRC, OUT_DIR)
    doc_p = OUT_DIR / "word" / "document.xml"
    x = doc_p.read_text(encoding="utf8")
    spans = [(m.start(), m.end()) for m in re.finditer(r"<w:p[ >].*?</w:p>", x, re.S)]
    texts = ["".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", x[a:b])) for a, b in spans]
    assert len(spans) == 219, len(spans)
    assert texts[129] == "INTRODUCTION" and texts[184] == "Appendix / Annexure", (texts[129], texts[184])

    edits = {}  # paragraph index -> new xml (for single paragraphs)
    ranges = []  # (first, last, xml) replace whole range

    def para(i):
        a, b = spans[i]; return x[a:b]

    # cover title (para 3): centred title
    edits[3] = (f'<w:p><w:pPr><w:spacing w:before="120" w:after="120"/><w:ind w:left="400" w:right="400"/><w:jc w:val="center"/></w:pPr>'
                f'{run("“" + TITLE + "”", b=True, sz=30, color="2E5395", font="Calibri Light")}</w:p>')
    # student tables: name and SRN cells
    for base in (14, 78):
        for k, name in enumerate(STUDENTS):
            for off, txt in ((1, name), (2, SRNS[k])):
                i = base + 3 * k + off
                p = para(i)
                rpr = '<w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="28"/></w:rPr>'
                edits[i] = p.replace("</w:p>", f'<w:r>{rpr}<w:t xml:space="preserve">{escape(txt)}</w:t></w:r></w:p>')
    # academic year: course 24BECSE503 is a 5th-semester course in 2026-27 (matches the certificate)
    p = para(36)
    assert "<w:t>2025-26</w:t>" in p and "<w:t>4]</w:t>" in p
    edits[36] = p.replace("<w:t>2025-26</w:t>", "<w:t>2026-27</w:t>").replace("<w:t>4]</w:t>", "<w:t>5]</w:t>")
    # guide line (para 32)
    edits[32] = (f'<w:p><w:pPr><w:spacing w:before="1"/><w:jc w:val="center"/></w:pPr>'
                 f'{run("GUIDE: " + GUIDE + ", " + GUIDE_DES, font="Calibri", sz=28)}</w:p>')
    # certificate (para 52)
    p = para(52).replace("TITLE NAME", escape(TITLE))
    who = ", ".join(f"{s} ({r})" for s, r in zip(STUDENTS, SRNS))
    p = p.replace("_______(SRN), _______(SRN), _______(SRN), _______(SRN), _______(SRN) bonafide student", escape(who) + " bonafide students")
    assert "_______" not in p
    edits[52] = p
    # signature names (para 58)
    p = para(58)
    ppr = re.search(r"<w:pPr>.*?</w:pPr>", p, re.S).group(0)
    rp = '<w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/></w:rPr>'
    edits[58] = (f'<w:p>{ppr}<w:r>{rp}<w:t xml:space="preserve">{escape(GUIDE)}</w:t></w:r>'
                 f'<w:r>{rp}<w:tab/><w:t xml:space="preserve">Name of the Director</w:t></w:r></w:p>')
    # acknowledgement guide (para 63)
    p = para(63)
    assert "GUIDE NAME)" in p
    edits[63] = p.replace("GUIDE NAME)", escape(f"{GUIDE}, {GUIDE_DES}, Dept. of CSE)"))
    # ---- details from the team's other SNPSU report (director, department, full acknowledgement)
    DIRECTOR = "Dr B K Raghavendra"
    p = para(37)
    assert "COMPUTER SCIENCE AND TECHNOLOGY" in p
    edits[37] = p.replace("COMPUTER SCIENCE AND TECHNOLOGY", "COMPUTER SCIENCE AND ENGINEERING")
    ppr58 = re.search(r"<w:pPr>.*?</w:pPr>", para(58), re.S).group(0)
    rp = '<w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/></w:rPr>'
    line = lambda a, b, pp: (f'<w:p>{pp}<w:r>{rp}<w:t xml:space="preserve">{escape(a)}</w:t></w:r>'
                             f'<w:r>{rp}<w:tab/><w:t xml:space="preserve">{escape(b)}</w:t></w:r></w:p>')
    edits[58] = line(GUIDE, DIRECTOR, ppr58) + line(GUIDE_DES, "Director", ppr58.replace('w:before="215"', 'w:before="0"'))
    ack_ppr = re.search(r"<w:pPr>.*?</w:pPr>", para(64), re.S).group(0)
    ack = lambda t: f"<w:p>{ack_ppr}{rich(t)}</w:p>"
    edits[62] = ack("We express our sincere gratitude to Sapthagiri NPS University and the Department of Computer Science & Engineering for giving us the opportunity to carry out this mini project. "
                    "We extend our deepest respects to **Shri G. Dayananda**, Honorable Chancellor, and **Shri G. D. Manoj**, Honorable Pro-Chancellor, for their vision and constant encouragement.")
    edits[63] = ack("We thank **Dr. Jayanthi V**, Vice Chancellor, **Dr. H. RamaKrishna**, Registrar, and **Dr. N. C. Mahendra Babu**, Dean, for their support and for fostering an excellent academic environment. "
                    f"We are grateful to **{DIRECTOR}**, Director, Department of Computer Science & Engineering, for providing the required facilities and continuous motivation.")
    edits[64] = ack(f"We convey our special thanks to our project guide, **{GUIDE}**, {GUIDE_DES}, Department of Computer Science & Engineering, for the valuable guidance, timely suggestions and constant supervision that made this project possible. "
                    "Finally, we thank our parents, friends and classmates for their encouragement and support.")
    p = para(48)
    assert "<w:t>COMPUTER SCIENCE</w:t>" in p
    edits[48] = p.replace("<w:t>COMPUTER SCIENCE</w:t>", "<w:t>COMPUTER SCIENCE AND</w:t>")
    edits[52] = re.sub(r"(<w:t>Science</w:t></w:r>)(.*?)(<w:t>Engineering</w:t>)", r"\1\2<w:t>&amp; Engineering</w:t>", edits[52], count=1, flags=re.S)
    assert "&amp; Engineering" in edits[52]
    # implementation heading title
    p = para(168)
    edits[168] = re.sub(r"&quot;TITLE&quot;|“TITLE”|\"TITLE\"", escape(SHORT.upper()), p) if "TITLE" in p else p
    edits[168] = edits[168].replace("TITLE", escape(SHORT.upper()))

    J = "".join
    ranges += [
        (95, 95, J(ABSTRACT)),              # abstract body (after heading 94, before page break 96)
        (130, 130, J(INTRO)),               # intro body, keep page break 131
        (133, 133, J(LIT) + PB),            # lit review, replace page-break para with content + break
        (135, 167, J(METH) + PB),           # methodology replaces template placeholders
        (169, 169, J(IMPL) + PB),
        (171, 171, J(RES) + PB),
        (173, 180, J(CONC) + PB),
        (182, 183, J(P(f"[{k}] {r}", jc="left", before=60, after=60) for k, r in enumerate(REFS, 1)) + PB),
        (185, 218, J(APPX)),
    ]
    # ---- contents: bookmarks on chapter headings + PAGEREF fields (Word updates them; cached = estimate)
    heads = [129, 132, 134, 168, 170, 172, 181, 184]
    chapters = [J(INTRO), J(LIT), J(METH), J(IMPL), J(RES), J(CONC), J(P(r) for r in REFS), J(APPX)]
    starts = page_starts(chapters, front_pages=5, total=TOTAL_PAGES)
    for k, i in enumerate(heads):
        p = edits.get(i, para(i))
        p = re.sub(r"(</w:pPr>)", rf'\1<w:bookmarkStart w:id="{60 + k}" w:name="_RGch{k + 1}"/>', p, count=1)
        edits[i] = p.replace("</w:p>", f'<w:bookmarkEnd w:id="{60 + k}"/></w:p>')
        cell = 104 + 3 * k + 2
        rp = '<w:rPr><w:sz w:val="24"/></w:rPr>'
        fld = (f'<w:r>{rp}<w:fldChar w:fldCharType="begin"/></w:r><w:r>{rp}<w:instrText xml:space="preserve"> PAGEREF _RGch{k + 1} \\h </w:instrText></w:r>'
               f'<w:r>{rp}<w:fldChar w:fldCharType="separate"/></w:r><w:r>{rp}<w:t>{starts[k]}</w:t></w:r><w:r>{rp}<w:fldChar w:fldCharType="end"/></w:r>')
        cp = para(cell).replace('<w:ind w:left="18"/>', '').replace("<w:pPr>", '<w:pPr>', 1)
        cp = re.sub(r"(<w:rPr>|</w:pPr>)", r'<w:jc w:val="center"/>\1', cp, count=1) if "<w:jc " not in cp else cp
        edits[cell] = cp.replace("</w:p>", fld + "</w:p>")
    print("Contents page estimate:", dict(zip(["Intro", "Lit", "Method", "Impl", "Results", "Concl", "Refs", "Appx"], starts)))

    covered = {i for a, b, _ in ranges for i in range(a, b + 1)}
    assert not covered & set(edits), covered & set(edits)

    out, pos = [], 0
    order = sorted([(i, i, v) for i, v in edits.items()] + ranges)
    for a, b, new in order:
        out.append(x[pos:spans[a][0]]); out.append(new); pos = spans[b][1]
    out.append(x[pos:])
    x = "".join(out)
    if "xmlns:wp=" not in x[:3000]:
        x = x.replace("<w:document ", '<w:document xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" ', 1)
    doc_p.write_text(x, encoding="utf8")

    st_p = OUT_DIR / "word" / "settings.xml"
    st = st_p.read_text(encoding="utf8")
    if "w:updateFields" not in st:
        m = re.search(r"<w:(?:hdrShapeDefaults|footnotePr|endnotePr|compat)[ >/]", st)
        st = st[:m.start()] + '<w:updateFields w:val="true"/>' + st[m.start():]
    st_p.write_text(st, encoding="utf8")

    # bullets (numId 10) and numbered list (numId 11)
    num_p = OUT_DIR / "word" / "numbering.xml"
    n = num_p.read_text(encoding="utf8")
    abs_b = ('<w:abstractNum w:abstractNumId="90"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/>'
             '<w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr>'
             '<w:rPr><w:rFonts w:ascii="Symbol" w:hAnsi="Symbol" w:hint="default"/></w:rPr></w:lvl></w:abstractNum>')
    abs_n = ('<w:abstractNum w:abstractNumId="91"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/>'
             '<w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>')
    abs_b = abs_b.replace('w:val="•"', 'w:val=""')
    first_num = n.index("<w:num ")
    n = n[:first_num] + abs_b + abs_n + n[first_num:]
    n = n.replace("</w:numbering>", '<w:num w:numId="10"><w:abstractNumId w:val="90"/></w:num><w:num w:numId="11"><w:abstractNumId w:val="91"/></w:num></w:numbering>')
    num_p.write_text(n, encoding="utf8")

    # images: media, relationships, content types
    rels_p = OUT_DIR / "word" / "_rels" / "document.xml.rels"
    rels = rels_p.read_text(encoding="utf8")
    for rid, target, src in IMAGES:
        shutil.copy(src, OUT_DIR / "word" / target)
        rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{target}"/></Relationships>')
    rels_p.write_text(rels, encoding="utf8")
    ct_p = OUT_DIR / "[Content_Types].xml"
    ct = ct_p.read_text(encoding="utf8")
    for ext, mime in (("png", "image/png"), ("jpg", "image/jpeg"), ("jpeg", "image/jpeg")):
        if f'Extension="{ext}"' not in ct:
            ct = ct.replace("</Types>", f'<Default Extension="{ext}" ContentType="{mime}"/></Types>')
    ct_p.write_text(ct, encoding="utf8")

    # zip (no folder entries)
    if OUT.exists():
        OUT.unlink()
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(OUT_DIR.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(OUT_DIR).as_posix())
    print("Wrote", OUT, f"({len(IMAGES)} images)")


if __name__ == "__main__":
    main()
