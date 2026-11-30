"""Generate a small fake road-damage dataset in YOLO format, fully offline.

It is ONLY for checking that training, evaluation and the app run end to end
before the real RDD2022 data is downloaded. Results on it mean nothing.

Usage: python scripts/make_synthetic.py --out datasets/synthetic --n 120
"""
import argparse, sys
from pathlib import Path
import cv2, numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from roadguard.config import CLASS_NAMES


def road(rng, s):
    base = rng.integers(70, 120)
    img = np.full((s, s, 3), base, np.uint8)
    img = cv2.add(img, rng.integers(0, 35, (s, s, 3), dtype=np.uint8))  # asphalt grain
    cv2.line(img, (s // 2, 0), (s // 2, s), (40, 190, 230), 6)          # lane marking
    return cv2.GaussianBlur(img, (3, 3), 0)


def draw(img, cls, rng, s):
    dark = (25, 25, 25)
    cx, cy = rng.integers(s // 6, 5 * s // 6, 2)
    if cls == 0:   # longitudinal: mostly vertical wavy line
        L = rng.integers(s // 6, s // 2); pts = [(cx + rng.integers(-8, 8), cy + i) for i in range(0, L, 10)]
    elif cls == 1: # transverse: mostly horizontal
        L = rng.integers(s // 6, s // 2); pts = [(cx + i, cy + rng.integers(-8, 8)) for i in range(0, L, 10)]
    if cls in (0, 1):
        cv2.polylines(img, [np.array(pts, np.int32)], False, dark, int(rng.integers(2, 5)))
        xs, ys = zip(*pts); return min(xs) - 4, min(ys) - 4, max(xs) + 4, max(ys) + 4
    if cls == 2:   # alligator: grid of small cells
        w = int(rng.integers(s // 8, s // 4))
        for _ in range(25):
            p = (cx + rng.integers(0, w), cy + rng.integers(0, w))
            cv2.line(img, p, (p[0] + rng.integers(-15, 15), p[1] + rng.integers(-15, 15)), dark, 2)
        return cx - 15, cy - 15, cx + w + 15, cy + w + 15
    r = int(rng.integers(s // 25, s // 8))  # pothole: dark ellipse
    cv2.ellipse(img, (int(cx), int(cy)), (r, int(r * 0.7)), 0, 0, 360, (35, 35, 40), -1)
    return cx - r, cy - int(r * 0.7), cx + r, cy + int(r * 0.7)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="datasets/synthetic")
    ap.add_argument("--n", type=int, default=120); ap.add_argument("--size", type=int, default=640)
    a = ap.parse_args(); rng = np.random.default_rng(0); out = Path(a.out); s = a.size
    for i in range(a.n):
        split = "val" if i % 5 == 0 else "train"
        (out / "images" / split).mkdir(parents=True, exist_ok=True); (out / "labels" / split).mkdir(parents=True, exist_ok=True)
        img, lines = road(rng, s), []
        for _ in range(rng.integers(1, 4)):
            cls = int(rng.integers(0, 4))
            x1, y1, x2, y2 = (float(np.clip(v, 0, s - 1)) for v in draw(img, cls, rng, s))
            lines.append(f"{cls} {(x1+x2)/2/s:.6f} {(y1+y2)/2/s:.6f} {(x2-x1)/s:.6f} {(y2-y1)/s:.6f}")
        cv2.imwrite(str(out / "images" / split / f"syn_{i:04d}.jpg"), img)
        (out / "labels" / split / f"syn_{i:04d}.txt").write_text("\n".join(lines))
    (out / "data.yaml").write_text(f"path: {out.resolve()}\ntrain: images/train\nval: images/val\nnames:\n" +
                                   "".join(f"  {i}: {n}\n" for i, n in enumerate(CLASS_NAMES)))
    print(f"{a.n} synthetic images -> {out/'data.yaml'}")


if __name__ == "__main__":
    main()
