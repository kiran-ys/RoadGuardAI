"""YOLO-based road damage detector."""
from dataclasses import dataclass
from pathlib import Path

from .config import CLASS_NAMES, CONF_THRESHOLD, MODEL_PATH


@dataclass
class Detection:
    damage_type: str
    confidence: float
    box: tuple  # (x1, y1, x2, y2) in pixels


class OnnxDetector:
    """Light detector for free hosting: needs only onnxruntime + OpenCV (no PyTorch)."""
    def __init__(self, model_path, conf):
        import ast
        import onnxruntime as ort
        self.sess = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
        self.inp = self.sess.get_inputs()[0].name
        meta = self.sess.get_modelmeta().custom_metadata_map
        names = ast.literal_eval(meta["names"]) if "names" in meta else {}
        self.names = [names.get(i, n) for i, n in enumerate(CLASS_NAMES)]
        self.size = int(ast.literal_eval(meta.get("imgsz", "[640, 640]"))[0])
        self.conf = conf

    def detect(self, image, conf=None):
        thr = self.conf if conf is None else conf
        import cv2
        import numpy as np
        h, w = image.shape[:2]; s = self.size
        r = min(s / h, s / w); nh, nw = round(h * r), round(w * r)
        top, left = (s - nh) // 2, (s - nw) // 2
        canvas = np.full((s, s, 3), 114, np.uint8)
        canvas[top:top + nh, left:left + nw] = cv2.resize(image, (nw, nh))
        x = canvas[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255.0
        out = self.sess.run(None, {self.inp: np.ascontiguousarray(x)})[0][0].T  # (N, 4+nc)
        scores = out[:, 4:]; cls = scores.argmax(1); conf = scores.max(1)
        keep = conf >= thr
        out, cls, conf = out[keep], cls[keep], conf[keep]
        cx, cy, bw, bh = out[:, 0], out[:, 1], out[:, 2], out[:, 3]
        boxes = np.stack([(cx - bw / 2 - left) / r, (cy - bh / 2 - top) / r,
                          (cx + bw / 2 - left) / r, (cy + bh / 2 - top) / r], 1)
        boxes[:, [0, 2]] = boxes[:, [0, 2]].clip(0, w); boxes[:, [1, 3]] = boxes[:, [1, 3]].clip(0, h)
        dets = []
        for c in np.unique(cls):  # per-class NMS, like Ultralytics
            idx = np.where(cls == c)[0]
            b = boxes[idx]; xywh = np.c_[b[:, :2], b[:, 2:] - b[:, :2]].tolist()
            for k in np.array(cv2.dnn.NMSBoxes(xywh, conf[idx].tolist(), thr, 0.7)).flatten():
                i = idx[k]
                dets.append(Detection(self.names[int(c)], float(conf[i]), tuple(float(v) for v in boxes[i])))
        return sorted(dets, key=lambda d: -d.confidence)


class RoadDamageDetector:
    def __new__(cls, model_path: str = MODEL_PATH, conf: float = CONF_THRESHOLD):
        if str(model_path).endswith(".onnx") and Path(model_path).exists():
            return OnnxDetector(str(model_path), conf)
        return super().__new__(cls)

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

    def detect(self, image, conf=None) -> list[Detection]:
        """Run detection on a BGR numpy image."""
        result = self.model.predict(image, conf=self.conf if conf is None else conf, verbose=False)[0]
        dets = []
        for box in result.boxes:
            cls = int(box.cls[0])
            x1, y1, x2, y2 = (float(v) for v in box.xyxy[0])
            dets.append(Detection(self.names[cls], float(box.conf[0]), (x1, y1, x2, y2)))
        return dets
