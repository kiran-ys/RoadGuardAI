"""Convert RDD2022 (Pascal VOC XML) to YOLO format.

Usage: python scripts/prepare_rdd.py --src datasets/RDD2022 --out datasets/rdd_yolo --countries India Japan
Finds each country folder under <src> and pairs every .xml label with the .jpg of the same name
(test folders are skipped, they have no labels).
Only D00, D10, D20, D40 are kept (see roadguard/config.py).
"""
import argparse, random, shutil, sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from roadguard.config import CLASS_NAMES, RDD_CODES


def find_country_dir(src: Path, country: str):
    """Locate e.g. India/ or RDD2022_India/ anywhere under src."""
    for d in [src / country, *src.rglob(country), *src.rglob(f"*_{country}")]:
        if d.is_dir():
            return d
    return None


def convert(xml_path):
    root = ET.parse(xml_path).getroot()
    w = float(root.find("size/width").text); h = float(root.find("size/height").text)
    lines = []
    for obj in root.iter("object"):
        code = obj.find("name").text.strip()
        if code not in RDD_CODES:
            continue
        b = obj.find("bndbox")
        x1, y1, x2, y2 = (float(b.find(k).text) for k in ("xmin", "ymin", "xmax", "ymax"))
        lines.append(f"{RDD_CODES[code]} {(x1+x2)/2/w:.6f} {(y1+y2)/2/h:.6f} {(x2-x1)/w:.6f} {(y2-y1)/h:.6f}")
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--countries", nargs="+", default=["India"])
    ap.add_argument("--val", type=float, default=0.2); ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    out = Path(a.out); pairs = []
    for c in a.countries:
        cdir = find_country_dir(Path(a.src), c)
        if cdir is None:
            print(f"WARNING: no folder for {c} under {a.src}, skipped"); continue
        # Index every training image by file stem (layouts differ between zips)
        imgs = {p.stem: p for p in cdir.rglob("*.jpg") if "test" not in p.parts}
        n = 0
        for xml in cdir.rglob("*.xml"):
            if "test" in xml.parts or xml.stem not in imgs:
                continue
            pairs.append((imgs[xml.stem], xml, c)); n += 1
        print(f"{c}: {n} labelled images")
    random.Random(a.seed).shuffle(pairs)
    n_val = int(len(pairs) * a.val)
    for i, (img, xml, c) in enumerate(pairs):
        split = "val" if i < n_val else "train"
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)
        name = f"{c}_{img.stem}"
        shutil.copy(img, out / "images" / split / f"{name}.jpg")
        (out / "labels" / split / f"{name}.txt").write_text("\n".join(convert(xml)))
    yaml = out / "data.yaml"
    yaml.write_text(f"path: {out.resolve()}\ntrain: images/train\nval: images/val\nnames:\n" +
                    "".join(f"  {i}: {n}\n" for i, n in enumerate(CLASS_NAMES)))
    print(f"{len(pairs)} images ({n_val} val). Dataset config: {yaml}")


if __name__ == "__main__":
    main()
