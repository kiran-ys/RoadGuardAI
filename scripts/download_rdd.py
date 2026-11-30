"""Download only the RDD2022 countries you need from the official 13 GB figshare zip.

The per-country links on the old CRDDC bucket now return 403 Forbidden, so this script
reads the big zip over HTTP range requests and extracts just the chosen countries' TRAIN
folders (test folders have no labels). Only those bytes are downloaded.

Usage:
  python scripts/download_rdd.py --list                 # sizes per country (~few MB of data)
  python scripts/download_rdd.py India Czech            # download + extract
  python scripts/download_rdd.py India --max-images 300 # small sample for a quick test

Source: https://figshare.com/articles/dataset/21431547 (images CC BY-SA 4.0; cite Arya et al. 2024)
"""
import argparse, io, sys, time, urllib.request, zipfile
from collections import defaultdict
from pathlib import Path

URL = "https://ndownloader.figshare.com/files/38030910"
OUT = Path(__file__).resolve().parent.parent / "datasets"


class HTTPRangeFile(io.RawIOBase):
    """Read-only, seekable view of a remote file using HTTP Range requests."""

    def __init__(self, url, base=0, size=None):
        self.url, self.pos, self.base = url, 0, base
        if size is None:
            with self._get(0, 0) as r:
                size = int(r.headers["Content-Range"].split("/")[-1])
        self.size = size

    def _get(self, start, end):
        req = urllib.request.Request(self.url, headers={
            "Range": f"bytes={start + self.base}-{end + self.base}", "User-Agent": "roadguard-dataset-fetch"})
        return urllib.request.urlopen(req, timeout=120)

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos

    def seek(self, off, whence=0):
        self.pos = {0: off, 1: self.pos + off, 2: self.size + off}[whence]
        return self.pos

    def readinto(self, b):
        if self.pos >= self.size:
            return 0
        end = min(self.pos + len(b), self.size) - 1
        for attempt in range(8):  # slow or flaky links: retry the whole request
            try:
                with self._get(self.pos, end) as r:
                    if r.status != 206:
                        raise IOError(f"server sent HTTP {r.status} instead of a partial file")
                    data = r.read()
                if len(data) != end - self.pos + 1:
                    raise IOError("short read")
                break
            except Exception as e:
                if attempt == 7:
                    raise
                print(f"\n  network hiccup ({type(e).__name__}), retrying...", flush=True)
                time.sleep(3 * (attempt + 1))
        b[:len(data)] = data
        self.pos += len(data)
        return len(data)


def open_zip():
    return zipfile.ZipFile(io.BufferedReader(HTTPRangeFile(URL), buffer_size=4 << 20))


def open_country(outer, country):
    """The big zip stores each country as an uncompressed inner zip: open it in place."""
    info = outer.getinfo(f"RDD2022/{country}.zip")
    if info.compress_type != zipfile.ZIP_STORED:
        sys.exit("Inner zip is compressed; download the full file instead.")
    raw = HTTPRangeFile(URL)
    raw.seek(info.header_offset)
    hdr = raw.read(30)
    start = info.header_offset + 30 + int.from_bytes(hdr[26:28], "little") + int.from_bytes(hdr[28:30], "little")
    return zipfile.ZipFile(io.BufferedReader(HTTPRangeFile(URL, start, info.file_size), buffer_size=2 << 20))


def fetch_country_zip(outer, country, dest):
    """Stream one country's inner zip to disk in one resumable request, then verify it."""
    info = outer.getinfo(f"RDD2022/{country}.zip")
    raw = HTTPRangeFile(URL)
    raw.seek(info.header_offset)
    hdr = raw.read(30)
    start = info.header_offset + 30 + int.from_bytes(hdr[26:28], "little") + int.from_bytes(hdr[28:30], "little")
    total = info.file_size
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(20):
        have = dest.stat().st_size if dest.exists() else 0
        if have >= total:
            break
        try:
            r = HTTPRangeFile(URL, start, total)._get(have, total - 1)
            if r.status != 206:
                raise IOError(f"HTTP {r.status}")
            with r, open(dest, "ab") as f:
                while chunk := r.read(1 << 20):
                    f.write(chunk); have += len(chunk)
                    print(f"\r  {country}: {have/1e6:6.0f} / {total/1e6:.0f} MB", end="", flush=True)
        except Exception as e:
            print(f"\n  connection dropped ({type(e).__name__}), resuming...", flush=True)
            time.sleep(min(5 * (attempt + 1), 30))
    print()
    if dest.stat().st_size != total or zipfile.ZipFile(dest).testzip() is not None:
        sys.exit(f"{dest.name} is incomplete or damaged; delete it and run again.")


def countries(outer):
    return sorted(Path(i.filename).stem for i in outer.infolist() if i.filename.endswith(".zip"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("countries", nargs="*")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--max-images", type=int, default=0,
                    help="only fetch this many images per country, file by file (0 = whole country, fastest)")
    a = ap.parse_args()
    outer = open_zip()
    if a.list or not a.countries:
        print(f"{'country':18s} {'train images':>12s} {'full size':>10s}")
        for c in countries(outer):
            z = open_country(outer, c)
            n = sum(1 for i in z.infolist() if "/train/" in i.filename and i.filename.endswith(".jpg"))
            print(f"{c:18s} {n:12d} {outer.getinfo(f'RDD2022/{c}.zip').file_size/1e6:8.0f} MB")
        return
    root = (OUT / "RDD2022").resolve()
    for c in a.countries:
        if c not in countries(outer):
            sys.exit(f"No country called {c}. Choose from {countries(outer)}")
        if not a.max_images:
            zpath = OUT / "RDD2022" / f"{c}.zip"
            fetch_country_zip(outer, c, zpath)
            print(f"  extracting {zpath.name}")
            with zipfile.ZipFile(zpath) as z:
                for i in z.infolist():
                    if not (root / i.filename).resolve().is_relative_to(root):
                        sys.exit(f"Unsafe path in zip: {i.filename}")
                z.extractall(root)
            continue
        z = open_country(outer, c)
        infos = [i for i in z.infolist() if not i.is_dir()]
        imgs = sorted((i for i in infos if "/train/images/" in i.filename and i.filename.endswith(".jpg")),
                      key=lambda i: i.filename)
        if a.max_images:
            imgs = imgs[:a.max_images]
        stems = {Path(i.filename).stem for i in imgs}
        xmls = [i for i in infos if "/train/annotations/xmls/" in i.filename and Path(i.filename).stem in stems]
        todo = sorted(imgs + xmls, key=lambda i: i.header_offset)  # in file order = fewer requests
        total = sum(i.compress_size for i in todo)
        print(f"{c}: {len(imgs)} images, {total/1e6:.0f} MB to download")
        done = 0
        for k, i in enumerate(todo, 1):
            name = i.filename if i.filename.startswith(c + "/") else f"{c}/{i.filename.split('/', 1)[-1]}"
            dest = (root / name).resolve()
            if not dest.is_relative_to(root):
                sys.exit(f"Unsafe path in zip: {i.filename}")
            if not (dest.exists() and dest.stat().st_size == i.file_size):
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(i))
            done += i.compress_size
            if k % 50 == 0 or k == len(todo):
                print(f"\r  {done/1e6:6.0f} / {total/1e6:.0f} MB", end="", flush=True)
        print()
    print("Done. Next: python scripts/prepare_rdd.py --src datasets/RDD2022 --out datasets/rdd_yolo --countries",
          *a.countries)


if __name__ == "__main__":
    main()
