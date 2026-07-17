from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class IndexedTemplate:
    person_id: str
    template_id: str
    embedding: np.ndarray


@dataclass(frozen=True)
class Match:
    person_id: str
    template_id: str
    similarity: float


class FaceIndex:
    def __init__(self, threshold: float):
        self.threshold = threshold
        self._items: list[IndexedTemplate] = []

    def replace(self, items: list[IndexedTemplate]) -> None:
        self._items = [
            IndexedTemplate(x.person_id, x.template_id, self._normalize(x.embedding)) for x in items
        ]

    def search(self, query: np.ndarray) -> Match | None:
        if not self._items:
            return None
        q = self._normalize(query)
        best = max(self._items, key=lambda x: float(np.dot(q, x.embedding)))
        score = float(np.dot(q, best.embedding))
        return Match(best.person_id, best.template_id, score) if score >= self.threshold else None

    @staticmethod
    def _normalize(value: np.ndarray) -> np.ndarray:
        value = np.asarray(value, dtype=np.float32)
        norm = float(np.linalg.norm(value))
        if norm == 0:
            raise ValueError("embedding cannot be zero")
        return value / norm
