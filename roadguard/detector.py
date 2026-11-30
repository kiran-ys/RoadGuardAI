"""YOLO-based road damage detector."""
from dataclasses import dataclass
from pathlib import Path

from .config import CLASS_NAMES, CONF_THRESHOLD, MODEL_PATH


@dataclass
class Detection:
    damage_type: str
    confidence: float
    box: tuple  # (x1, y1, x2, y2) in pixels


class RoadDamageDetector:
    def __init__(self, model_path: str = MODEL_PATH, conf: float = CONF_THRESHOLD):
        if not Path(model_path).exists():
            raise FileNotFoundError(
                f"Model weights not found at {model_path}. Train a model with "
                "scripts/train.py and copy best.pt to weights/best.pt, or set ROADGUARD_MODEL.")
        from ultralytics import YOLO
        self.model = YOLO(model_path)
        self.conf = conf
        # Prefer the names stored in the trained model.
        names = getattr(self.model, "names", None) or {}
        self.names = [names.get(i, CLASS_NAMES[i] if i < len(CLASS_NAMES) else str(i))
                      for i in range(max(len(names), len(CLASS_NAMES)))]

    def detect(self, image) -> list[Detection]:
        """Run detection on a BGR numpy image."""
        result = self.model.predict(image, conf=self.conf, verbose=False)[0]
        dets = []
        for box in result.boxes:
            cls = int(box.cls[0])
            x1, y1, x2, y2 = (float(v) for v in box.xyxy[0])
            dets.append(Detection(self.names[cls], float(box.conf[0]), (x1, y1, x2, y2)))
        return dets
