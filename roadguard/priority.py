"""Transparent maintenance priority engine: every score comes with its breakdown."""
from .config import (AREA_NORM_CAP, PRIORITY_BANDS, PRIORITY_WEIGHTS, RECURRENCE_CAP,
                     ROAD_IMPORTANCE, SEVERITY_SCORE, TYPE_RISK)


def priority_band(score: float) -> str:
    for threshold, label in PRIORITY_BANDS:
        if score >= threshold:
            return label
    return "Low"


def compute_priority(severity: str, damage_type: str, area_ratio: float,
                     recurrence: int = 0, road_type: str | None = None) -> dict:
    """Return a 0-100 priority score, its band, and each factor's contribution."""
    factors = {
        "severity": SEVERITY_SCORE.get(severity, 1 / 3),
        "damage_type": TYPE_RISK.get(damage_type, 0.5),
        "area": min(area_ratio / AREA_NORM_CAP, 1.0),
        "recurrence": min(recurrence / RECURRENCE_CAP, 1.0),
        # unknown road -> neutral 0.5 so it neither boosts nor punishes
        "road_importance": ROAD_IMPORTANCE.get(road_type or "", 0.5),
    }
    contributions = {k: round(100 * PRIORITY_WEIGHTS[k] * v, 2) for k, v in factors.items()}
    score = round(sum(contributions.values()), 1)
    return {"score": score, "band": priority_band(score),
            "factors": {k: round(v, 3) for k, v in factors.items()},
            "contributions": contributions}
