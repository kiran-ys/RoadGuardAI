"""Download RDD2022 country subsets from the official CRDDC bucket and unzip them.

Usage: python scripts/download_rdd.py India Czech Japan
Sizes: India 502 MB, Czech 245 MB, Japan 1.0 GB, United_States 424 MB,
       China_MotorBike 183 MB, China_Drone 153 MB, Norway 9.9 GB.
Source: https://github.com/sekilab/RoadDamageDetector  (images CC BY-SA 4.0; cite Arya et al. 2024)
"""
import sys, urllib.request, zipfile
from pathlib import Path

BASE = "https://bigdatacup.s3.ap-northeast-1.amazonaws.com/2022/CRDDC2022/RDD2022/Country_Specific_Data_CRDDC2022/"
ALLOWED = {"India", "Czech", "Japan", "United_States", "China_MotorBike", "China_Drone", "Norway"}
OUT = Path(__file__).resolve().parent.parent / "datasets" / "RDD2022"


def progress(block, size, total):
    if total > 0:
        print(f"\r  {min(block * size / total, 1):6.1%}", end="", flush=True)


for country in sys.argv[1:] or ["India"]:
    if country not in ALLOWED:
        sys.exit(f"Unknown subset {country}. Choose from {sorted(ALLOWED)}")
    OUT.mkdir(parents=True, exist_ok=True)
    zpath = OUT / f"RDD2022_{country}.zip"
    if not zpath.exists():
        print(f"Downloading {zpath.name}")
        urllib.request.urlretrieve(BASE + zpath.name, zpath, progress); print()
    print(f"Extracting {zpath.name}")
    with zipfile.ZipFile(zpath) as z:
        root = OUT.resolve()
        for m in z.namelist():  # refuse paths that escape the folder
            if not (OUT / m).resolve().is_relative_to(root):
                sys.exit(f"Unsafe path in zip: {m}")
        z.extractall(OUT)
print("Done. Next: python scripts/prepare_rdd.py --src datasets/RDD2022 --out datasets/rdd_yolo --countries", *sys.argv[1:])
