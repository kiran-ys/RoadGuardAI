"""Builds docs/RoadGuard_AI_Project_Report.pdf. Run: .venv/bin/python docs/build_project_report.py"""
import csv
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "RoadGuard_AI_Project_Report.pdf"
DARK, AMBER, BLUE, MUTED, LIGHT = (colors.HexColor(c) for c in ("#15181D", "#B37400", "#2F6FA3", "#4A4F57", "#F4F1EA"))

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=17, textColor=DARK, spaceBefore=6, spaceAfter=8)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, textColor=AMBER, spaceBefore=10, spaceAfter=4)
BODY = ParagraphStyle("B", parent=ss["BodyText"], fontName="Helvetica", fontSize=10, leading=14.5, textColor=DARK, spaceAfter=5)
BUL = ParagraphStyle("BUL", parent=BODY, leftIndent=12, bulletIndent=2, spaceAfter=2)
CELL = ParagraphStyle("C", parent=BODY, fontSize=8.8, leading=11.5, spaceAfter=0)
CELLB = ParagraphStyle("CB", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
NOTE = ParagraphStyle("N", parent=BODY, fontSize=8.5, textColor=MUTED, leading=11)


def p(t): return Paragraph(t, BODY)
def h1(t): return Paragraph(t, H1)
def h2(t): return Paragraph(t, H2)
def bullets(items): return [Paragraph(i, BUL, bulletText="•") for i in items]


def table(rows, widths, head=True):
    data = [[Paragraph(str(c), CELLB if (head and r == 0) else CELL) for c in row] for r, row in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if head else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9C3B5")),
          ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3.5),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5)]
    if head:
        st += [("BACKGROUND", (0, 0), (-1, 0), DARK)]
    for r in range(1 if head else 0, len(rows)):
        if r % 2 == 0:
            st.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#F7F4EE")))
    t.setStyle(TableStyle(st))
    return t


def footer(c, d):
    c.saveState()
    c.setFillColor(AMBER); c.rect(0, A4[1] - 6, A4[0], 6, stroke=0, fill=1)
    c.setFont("Helvetica", 8); c.setFillColor(MUTED)
    c.drawString(18 * mm, 10 * mm, "RoadGuard AI - Team 8 - Project Report")
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {d.page}")
    c.restoreState()


def training_rows():
    f = ROOT / "runs/train/yolo11n/results.csv"
    if not f.exists():
        return None
    rows = list(csv.DictReader(open(f)))
    return rows


def build():
    s = []
    # ---------- Cover ----------
    s += [Spacer(1, 40 * mm),
          Paragraph("ROADGUARD AI", ParagraphStyle("T", fontName="Helvetica-Bold", fontSize=34, textColor=DARK, alignment=TA_CENTER, leading=40)),
          Spacer(1, 6 * mm),
          Paragraph("A Severity-Aware Road Damage Detection and Intelligent Maintenance Prioritization System Using Deep Learning",
                    ParagraphStyle("ST", fontName="Helvetica", fontSize=14, leading=19, textColor=MUTED, alignment=TA_CENTER)),
          Spacer(1, 14 * mm),
          Paragraph("Machine Learning Mini Project - Team 8", ParagraphStyle("TM", fontName="Helvetica-Bold", fontSize=13, textColor=AMBER, alignment=TA_CENTER)),
          Spacer(1, 4 * mm),
          Paragraph("Keshava R  |  Kiran Kumar D K  |  Kiran R  |  Kiran Y S  |  Kishan Reddy A  |  K R Kotresh (LE)",
                    ParagraphStyle("TN", fontName="Helvetica", fontSize=10.5, textColor=DARK, alignment=TA_CENTER)),
          Spacer(1, 30 * mm),
          Paragraph("Project status report: what we built, technologies, phases, progress, remaining work and expected outcomes.<br/>Status as of 29 November 2026.",
                    ParagraphStyle("TS", fontName="Helvetica", fontSize=10, leading=14, textColor=MUTED, alignment=TA_CENTER)),
          PageBreak()]

    # ---------- 1. Summary ----------
    s += [h1("1. Project in One Page"),
          p("<b>RoadGuard AI</b> is a smart road inspector. A user uploads a photo or video of a road; the system finds "
            "potholes and cracks, rates how bad each one is (Low / Medium / High), gives it a maintenance priority score from "
            "0 to 100 with the reason for that score, saves it with its GPS location, and shows everything on a map dashboard "
            "where road authorities can track repairs."),
          h2("Current stage at a glance"),
          table([["Area", "Status"],
                 ["Software (detection pipeline, severity, priority, database, web app, dashboard)", "Complete and tested"],
                 ["Dataset (RDD2022 India + Czech, 10,535 images)", "Downloaded and converted"],
                 ["Severity limits", "Calibrated on real data"],
                 ["Model training (YOLO11n, then YOLOv8n, 30 epochs each)", "In progress on the MacBook Air M4 (about 7 hours)"],
                 ["Research results (model comparison, robustness, India vs Czech)", "Scripts ready; run after training"],
                 ["Local Indian road photos", "Not started (team task)"],
                 ["Presentation (20 slides), report outline, demo script", "Ready; real results still to add"]],
                [120, 54]),
          Spacer(1, 4),
          p("Overall the project is about <b>75% complete</b>. All code is written; the remaining work is mainly finishing "
            "training, adding the results, collecting local photos and writing up.")]

    # ---------- 2. Problem ----------
    s += [h1("2. The Problem"),
          p("Road damage such as potholes and cracks causes accidents, vehicle damage and higher repair costs when left too long. "
            "In India, most road inspection is still done by people walking or driving the roads."),
          *bullets(["<b>Slow:</b> inspectors must physically survey every stretch of road.",
                    "<b>Costly:</b> labour and vehicle costs grow with the size of the road network.",
                    "<b>Infrequent:</b> large networks cannot be checked often, so damage grows unnoticed.",
                    "<b>No clear priorities:</b> finding damage does not say which spot should be repaired first.",
                    "<b>Poor records:</b> paper reports make it hard to track repeat complaints or repair status."]),
          h1("3. Our Solution"),
          p("RoadGuard AI turns road images into a ranked repair list in five stages:"),
          table([["Stage", "What happens", "How"],
                 ["1. Input", "User uploads a road photo or video, with optional location and road type", "Web upload page; GPS read from photo data"],
                 ["2. Detection", "Finds damage and names its type, with a confidence score", "YOLO deep-learning object detector"],
                 ["3. Severity", "Rates each damage Low, Medium or High", "Damaged area and crack coverage, compared to limits learned from data"],
                 ["4. Priority", "Gives a 0-100 repair priority with its reasons", "Weighted, transparent scoring engine"],
                 ["5. Dashboard", "Map, charts and a repair queue with status tracking", "SQLite database, Leaflet map, Chart.js charts"]],
                [24, 78, 72]),
          KeepTogether([h2("What makes it different from a basic pothole detector"),
          *bullets(["Combines <b>detection, severity, priority and tracking</b> in one workflow.",
                    "Every priority score is <b>explainable</b>: the app shows how much each factor contributed.",
                    "<b>Repeat reports</b> of the same spot (within 25 m) automatically raise its priority.",
                    "Includes a <b>research study</b> on how well models trained on public data work on Indian roads."])])]

    # ---------- 4. Users ----------
    s += [h2("Who uses it"),
          table([["User", "How they use RoadGuard AI"],
                 ["Municipal engineers and road authorities", "Plan repairs from the priority queue and map; track status"],
                 ["Field inspectors", "Upload photos and videos taken on the road"],
                 ["Citizens (future)", "Report potholes from their phones"],
                 ["Researchers and students", "Compare detection models and study road conditions"]],
                [62, 112]),
          PageBreak()]

    # ---------- 5. How it works ----------
    s += [h1("4. How It Works in Detail"),
          h2("4.1 Detection: YOLO"),
          p("YOLO (You Only Look Once) looks at the whole image in one pass and outputs boxes around each damage, its type and a "
            "confidence score. We use small 'nano' models (YOLO11n and YOLOv8n, about 2.6 million parameters) so they run fast "
            "on a laptop. They start from a model pre-trained on everyday photos and are then trained on road damage "
            "(transfer learning)."),
          table([["Class", "RDD2022 code", "Description"],
                 ["Longitudinal crack", "D00", "Crack along the direction of traffic"],
                 ["Transverse crack", "D10", "Crack across the road"],
                 ["Alligator crack", "D20", "Web of connected cracks; sign of structural failure"],
                 ["Pothole", "D40", "Bowl-shaped hole in the surface"]],
                [40, 30, 104]),
          h2("4.2 Severity estimation"),
          *bullets(["<b>Area ratio</b> = damage box area / image area.",
                    "<b>Coverage</b> = share of pixels inside the box that are actually cracked (adaptive thresholding, robust to shadows).",
                    "<b>Effective size</b> = area ratio x (0.5 + coverage), compared with per-class limits.",
                    "Limits were <b>learned from the real dataset</b>: the 33rd and 66th percentile box sizes per class, so each level covers about a third of real damage."]),
          table([["Class", "Low up to", "Medium up to", "High above"],
                 ["Longitudinal crack", "0.95% of image", "2.13%", "2.13%"],
                 ["Transverse crack", "0.72%", "1.43%", "1.43%"],
                 ["Alligator crack", "5.50%", "12.73%", "12.73%"],
                 ["Pothole", "0.46%", "1.43%", "1.43%"]],
                [50, 40, 42, 42]),
          h2("4.3 Priority engine"),
          p("<b>Priority = 100 x (0.35 Severity + 0.25 Damage-type risk + 0.15 Area + 0.15 Recurrence + 0.10 Road importance)</b>"),
          table([["Factor", "Weight", "Values"],
                 ["Severity", "35%", "Low 0.33, Medium 0.67, High 1.0"],
                 ["Damage-type risk", "25%", "Pothole 1.0, Alligator 0.75, Transverse 0.5, Longitudinal 0.4"],
                 ["Area", "15%", "Area ratio scaled, maximum at 10% of the image"],
                 ["Recurrence", "15%", "Earlier reports within 25 m; maximum at 5"],
                 ["Road importance", "10%", "National highway 1.0, State 0.8, District 0.6, Local 0.3, Unknown 0.5"]],
                [40, 20, 114]),
          p("Bands: <b>Urgent</b> 70+, <b>High</b> 45-69, <b>Medium</b> 25-44, <b>Low</b> below 25. All weights live in one "
            "configuration file so engineers can tune them."),
          h2("4.4 Storage and dashboard"),
          p("Each detection is stored in SQLite with its type, confidence, severity, priority and its breakdown, GPS location, "
            "road type, repeat count and status (Pending, In Progress, Repaired). The dashboard shows totals, a map with dots "
            "coloured by severity, severity and damage-type charts, and the repair queue sorted by priority. The map and chart "
            "libraries are bundled with the project, so the dashboard works even without internet (only the map background "
            "needs a connection)."),
          PageBreak()]

    # ---------- 6. Technologies ----------
    s += [h1("5. Technologies Used"),
          table([["Layer", "Technology", "Purpose"],
                 ["Language", "Python 3.14", "All code"],
                 ["Deep learning", "PyTorch 2.x, Ultralytics YOLO (YOLO11n, YOLOv8n)", "Training and running the detector"],
                 ["GPU acceleration", "Apple Metal (MPS) on MacBook Air M4; Google Colab T4 (optional)", "Fast training"],
                 ["Image processing", "OpenCV, NumPy, Pillow", "Reading images and video, crack coverage, drawing boxes, GPS from photos"],
                 ["Web app", "Flask, Jinja templates, HTML/CSS", "Upload page, result page, dashboard"],
                 ["Database", "SQLite", "Storing detections and repair status"],
                 ["Map and charts", "Leaflet + OpenStreetMap, Chart.js", "Dashboard map and charts"],
                 ["Data and results", "pandas, Matplotlib, PyYAML", "Dataset statistics, result tables and charts"],
                 ["Testing", "pytest", "Automatic checks of severity, priority, data conversion"],
                 ["Version control", "Git", "Project history (6 commits so far)"],
                 ["Dataset", "RDD2022 (CC BY-SA 4.0), India + Czech", "Training and evaluation"]],
                [32, 70, 72]),
          h1("6. Dataset"),
          table([["Item", "Value"],
                 ["Source", "RDD2022, released through the CRDDC 2022 challenge (Arya et al., 2024), from figshare"],
                 ["Countries used", "India (7,706 images) and Czech Republic (2,829 images)"],
                 ["Split", "8,428 training / 2,107 validation (80 / 20, fixed seed)"],
                 ["Damage boxes", "Pothole 3,384; Longitudinal 2,543; Alligator 2,182; Transverse 467"],
                 ["Images without damage", "6,240 (help the model learn what normal road looks like)"],
                 ["Note", "Transverse cracks are rare, so the model is expected to be weaker on them"]],
                [40, 134])]
    chart = ROOT / "results/dataset_stats.png"
    if chart.exists():
        s += [Spacer(1, 4), Image(str(chart), width=150 * mm, height=75 * mm),
              Paragraph("Figure 1. Damage boxes per class in the training and validation sets.", NOTE)]
    s.append(PageBreak())

    # ---------- 7. Phases ----------
    s += [h1("7. Development Phases and Progress"),
          table([["Phase", "Goal", "Status", "Details"],
                 ["1. Setup", "Environment ready", "Done", "Virtual environment, one-command setup, 4 automatic tests pass"],
                 ["2. Dataset", "Data in YOLO format", "Mostly done", "RDD2022 India + Czech converted. Local Indian photos still to collect"],
                 ["3. Training", "Trained detector", "In progress", "YOLO11n then YOLOv8n, 30 epochs each, on the M4 GPU"],
                 ["4. Severity + priority", "Score each detection", "Done", "Limits calibrated on 8,576 real damage boxes"],
                 ["5. Web app + database", "Upload to result, saved", "Done", "Tested end to end; final test with trained model pending"],
                 ["6. Dashboard", "Map, charts, repair queue", "Done", "Works offline; 60 sample Bengaluru detections for demos"],
                 ["7. Research", "Comparison, robustness, domain study", "Ready", "Scripts built and tested; run after training"],
                 ["8. Report + presentation", "Final submission", "In progress", "20-slide PPT, report outline, literature review, demo script"]],
                [30, 38, 22, 84]),
          h2("Work completed so far"),
          *bullets(["Detection pipeline for photos and videos, with boxes, labels, severity and priority drawn on the output.",
                    "Severity and priority engines with unit tests.",
                    "SQLite database with repeat-report detection within 25 m.",
                    "Flask web app: upload page, result page with priority breakdown, dashboard, status updates.",
                    "Dataset tools: downloader (pulls only the needed countries from the 13 GB archive, resumable), converter, statistics, severity calibration.",
                    "Research tools: model comparison, robustness under shadow / dark / bright / blur, India-vs-Czech and local-domain study, report charts.",
                    "Offline practice run on synthetic images that checked the whole chain from data to app.",
                    "Google Colab notebook as a faster training option.",
                    "Presentation, report template with literature review, demo script and phase plan."]),
          h2("Training progress (YOLO11n, results after each epoch)")]
    rows = training_rows()
    if rows:
        tr = [["Epoch", "Precision", "Recall", "mAP50", "mAP50-95"]]
        for r in rows:
            g = lambda k: f"{float(r[k]):.3f}"
            tr.append([r["epoch"], g("metrics/precision(B)"), g("metrics/recall(B)"), g("metrics/mAP50(B)"), g("metrics/mAP50-95(B)")])
        s += [table(tr, [24, 36, 36, 36, 36]),
              Paragraph("Early epochs are a warm-up: scores move up and down before climbing steadily. Final results will be "
                        "added when training finishes.", NOTE)]
    else:
        s.append(p("Training results will appear here after the first epoch."))
    s.append(PageBreak())

    # ---------- 8. Remaining ----------
    s += [h1("8. Remaining Work"),
          table([["#", "Task", "Who", "Needs"],
                 ["1", "Finish training both models (about 7 hours total)", "Automatic", "Mac on and charging"],
                 ["2", "Compare the models; save the better one as the app's model", "Claude / model team", "Trained models"],
                 ["3", "Robustness test: shadow, dark, bright, blur", "Claude / model team", "Trained model"],
                 ["4", "India-vs-Czech domain study", "Claude / model team", "Trained model"],
                 ["5", "Report charts and tables", "Claude", "Steps 2-4"],
                 ["6", "Test the app on real Indian road photos and videos", "App team", "Trained model"],
                 ["7", "Collect and label 100-200 local road photos", "Data team", "Phone with GPS, LabelImg or Roboflow"],
                 ["8", "Local fine-tune study (before / after)", "Model team", "Step 7"],
                 ["9", "Screenshots; add real results to PPT and report", "Report team", "Steps 2-6"],
                 ["10", "Confirm 4 literature references; add team roles to slide 2", "Everyone", "-"],
                 ["11", "Optional: free online deployment on Hugging Face Spaces", "Claude + team", "Free account"],
                 ["12", "Rehearse the demo; record a backup video", "Everyone", "Finished app"]],
                [8, 92, 34, 40]),
          h1("9. Expected Outcomes"),
          *bullets(["A <b>working web prototype</b> that accepts road photos or videos and returns detected, classified and scored damage.",
                    "<b>Visual severity</b> (Low / Medium / High) and an <b>explainable 0-100 priority</b> for every detection.",
                    "A <b>geotagged database and dashboard</b> showing where damage is, how severe it is and its repair status.",
                    "A <b>comparison of two lightweight YOLO models</b> on precision, recall, F1, mAP and speed.",
                    "A <b>robustness study</b> showing how shadows, lighting and blur affect detection.",
                    "A <b>domain study</b> on how well public-data models work on Indian roads, and whether local fine-tuning helps.",
                    "Report-ready charts and tables, a 20-slide presentation and a rehearsed live demo."]),
          h1("10. Problems It Solves"),
          table([["Problem today", "How RoadGuard AI helps"],
                 ["Manual inspection is slow", "Analyses a photo in about a second; videos frame by frame"],
                 ["Inspection is costly", "Any phone or dashcam image can be used; no special equipment"],
                 ["Roads are checked rarely", "Frequent, cheap checks become possible"],
                 ["No way to decide what to fix first", "Explainable priority score and a sorted repair queue"],
                 ["Repeat complaints are missed", "Reports within 25 m are linked and raise priority"],
                 ["Poor records and tracking", "Database, map and Pending / In Progress / Repaired status"],
                 ["Models built abroad may not suit Indian roads", "Trained on Indian data and tested on local photos"]],
                [62, 112]),
          h1("11. Limitations and Future Work"),
          *bullets(["Severity is estimated from a 2-D image; pothole <b>depth</b> is not measured.",
                    "GPS from photos can be missing or inaccurate.",
                    "Priority weights are set by the team; they could be tuned with feedback from engineers.",
                    "Future: mobile app for citizen reporting, dashcam integration, depth estimation, alerts to authorities."]),
          h1("12. Conclusion"),
          p("RoadGuard AI moves road inspection beyond simply detecting defects. By combining deep-learning detection with "
            "measurable severity, a transparent priority score and a geotagged dashboard, it helps authorities decide where to "
            "repair first, using data instead of guesswork. The software is complete and tested; once training finishes, the "
            "remaining work is to add the results, test on local Indian roads and present the system.")]

    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm,
                            bottomMargin=18 * mm, title="RoadGuard AI - Project Report", author="Team 8")
    doc.build(s, onFirstPage=lambda c, d: None, onLaterPages=footer)
    print("Saved", OUT)


if __name__ == "__main__":
    build()
