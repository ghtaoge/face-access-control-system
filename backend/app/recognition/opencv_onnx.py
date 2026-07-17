from pathlib import Path
import numpy as np
from app.recognition.interfaces import LivenessResult


class OpenCVLocalEngine:
    def __init__(self, detector_path: Path, embedder_path: Path, liveness_path: Path | None = None):
        try:
            import cv2
        except ImportError as exc:
            raise RuntimeError("install the recognition dependency group") from exc
        for path in (detector_path, embedder_path):
            if not path.is_file():
                raise RuntimeError(f"required local model missing: {path}")
        self.cv2 = cv2
        self.detector = cv2.FaceDetectorYN.create(str(detector_path), "", (320, 320))
        self.embedder = cv2.FaceRecognizerSF.create(str(embedder_path), "")
        self.liveness = (
            cv2.dnn.readNetFromONNX(str(liveness_path)) if liveness_path and liveness_path.is_file() else None
        )

    def detect(self, frame: np.ndarray) -> list[np.ndarray]:
        height, width = frame.shape[:2]
        self.detector.setInputSize((width, height))
        _, faces = self.detector.detect(frame)
        return [] if faces is None else [face for face in faces]

    def embed(self, frame: np.ndarray, face: np.ndarray) -> np.ndarray:
        return self.embedder.feature(self.embedder.alignCrop(frame, face)).flatten().astype(np.float32)

    def check_liveness(self, frame: np.ndarray, face: np.ndarray) -> LivenessResult:
        if self.liveness is None:
            raise RuntimeError("liveness model is required")
        x, y, w, h = [max(0, int(v)) for v in face[:4]]
        crop = frame[y : y + h, x : x + w]
        if crop.size == 0:
            return LivenessResult(False, 0.0)
        blob = self.cv2.dnn.blobFromImage(crop, 1 / 255.0, (80, 80), swapRB=True)
        self.liveness.setInput(blob)
        score = float(self.liveness.forward().reshape(-1)[-1])
        return LivenessResult(score >= 0.5, score)
