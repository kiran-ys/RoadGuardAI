"""Visual severity estimation from measurable image features."""
from dataclasses import dataclass


from .config import SEVERITY_THRESHOLDS


@dataclass
class SeverityResult:
    level: str           # Low / Medium / High
    area_ratio: float    # bounding-box area / image area
    coverage: float      # fraction of pixels inside the box that look like damage (0..1)
    effective_ratio: float


def damage_coverage(crop) -> float:
    """Estimate what fraction of a crop is actual damage (dark, high-contrast pixels).

    Uses adaptive thresholding, which is robust to uneven lighting and shadows.
    Returns 0.5 if OpenCV is unavailable or the crop is empty.
    """
    try:
        import cv2
        import numpy as np
    except ImportError:
        return 0.5
    if crop is None or crop.size == 0 or min(crop.shape[:2]) < 8:
        return 0.5
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    block = max(11, (min(gray.shape[:2]) // 8) | 1)
    mask = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                                 cv2.THRESH_BINARY_INV, block, 7)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return float(np.count_nonzero(mask)) / mask.size


def classify_severity(damage_type: str, box_xyxy, image_shape, crop=None) -> SeverityResult:
    """Severity from box size, weighted by how much of the box is really damaged."""
    h, w = image_shape[:2]
    x1, y1, x2, y2 = box_xyxy
    area_ratio = max(0.0, (x2 - x1) * (y2 - y1)) / float(w * h)
    coverage = damage_coverage(crop) if crop is not None else 0.5
    # Scale area by coverage: 0.5 coverage keeps the ratio unchanged.
    effective = area_ratio * (0.5 + coverage)
    low_max, med_max = SEVERITY_THRESHOLDS.get(damage_type, (0.02, 0.08))
    if effective <= low_max:
        level = "Low"
    elif effective <= med_max:
        level = "Medium"
    else:
        level = "High"
    return SeverityResult(level, round(area_ratio, 5), round(coverage, 4), round(effective, 5))
