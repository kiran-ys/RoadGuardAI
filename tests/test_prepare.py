import subprocess, sys
from pathlib import Path

XML = """<annotation><size><width>600</width><height>600</height></size>
<object><name>D40</name><bndbox><xmin>100</xmin><ymin>100</ymin><xmax>200</xmax><ymax>160</ymax></bndbox></object>
<object><name>D44</name><bndbox><xmin>0</xmin><ymin>0</ymin><xmax>10</xmax><ymax>10</ymax></bndbox></object>
</annotation>"""


def test_prepare_rdd(tmp_path):
    base = tmp_path / "src" / "India" / "train"
    (base / "images").mkdir(parents=True); (base / "annotations" / "xmls").mkdir(parents=True)
    for i in range(5):
        (base / "images" / f"India_{i}.jpg").write_bytes(b"x")
        (base / "annotations" / "xmls" / f"India_{i}.xml").write_text(XML)
    (tmp_path / "src" / "India" / "test" / "images").mkdir(parents=True)
    (tmp_path / "src" / "India" / "test" / "images" / "t.jpg").write_bytes(b"x")
    script = Path(__file__).resolve().parent.parent / "scripts" / "prepare_rdd.py"
    out = tmp_path / "out"
    subprocess.run([sys.executable, str(script), "--src", str(tmp_path / "src"), "--out", str(out),
                    "--countries", "India"], check=True)
    labels = list(out.glob("labels/*/*.txt"))
    assert len(labels) == 5 and len(list(out.glob("labels/val/*.txt"))) == 1
    line = labels[0].read_text().strip()
    assert line == "3 0.250000 0.216667 0.166667 0.100000"   # D40 -> pothole; D44 dropped
    assert "3: pothole" in (out / "data.yaml").read_text()
