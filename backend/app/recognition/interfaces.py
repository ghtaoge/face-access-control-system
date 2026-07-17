from dataclasses import dataclass
from typing import Protocol
import numpy as np


@dataclass(frozen=True)
class LivenessResult:
    accepted: bool
    score: float


class RecognitionEngine(Protocol):
    def detect(self, frame: np.ndarray) -> list[np.ndarray]: ...
    def embed(self, frame: np.ndarray, face: np.ndarray) -> np.ndarray: ...
    def check_liveness(self, frame: np.ndarray, face: np.ndarray) -> LivenessResult: ...
