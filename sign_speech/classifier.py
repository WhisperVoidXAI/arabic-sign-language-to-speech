"""K-nearest-neighbour sign classifier with JSON persistence."""

from __future__ import annotations

import json
import os
import tempfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .features import mirror_vector

FORMAT_VERSION = 2


@dataclass(frozen=True)
class Prediction:
    label: str | None
    confidence: float  # 0..1, 0 when no sign matches

    @property
    def matched(self) -> bool:
        return self.label is not None


NO_MATCH = Prediction(None, 0.0)


class SignBank:
    """Stores labelled samples and predicts with majority vote among the K nearest.

    Each query is compared with both the vector and its mirror image, so either hand works.
    """

    def __init__(self, path: str | Path | None = None, k: int = 5, threshold: float = 0.60) -> None:
        self.path = Path(path) if path else None
        self.k = k
        self.threshold = threshold
        self._X: list[np.ndarray] = []
        self._y: list[str] = []
        if self.path and self.path.exists():
            self.load()

    # ------------------------------------------------------------- data
    def add(self, vec: np.ndarray, label: str) -> None:
        self._X.append(np.asarray(vec, dtype=np.float32))
        self._y.append(label)

    def count(self, label: str) -> int:
        return self._y.count(label)

    def counts(self) -> dict[str, int]:
        return dict(Counter(self._y))

    def remove_label(self, label: str) -> None:
        keep = [i for i, y in enumerate(self._y) if y != label]
        self._X = [self._X[i] for i in keep]
        self._y = [self._y[i] for i in keep]

    def clear(self) -> None:
        self._X.clear()
        self._y.clear()

    def __len__(self) -> int:
        return len(self._y)

    # ------------------------------------------------------- prediction
    def predict(self, vec: np.ndarray) -> Prediction:
        if not self._X:
            return NO_MATCH
        X = np.stack(self._X)
        vec = np.asarray(vec, dtype=np.float32)
        dist = np.minimum(np.linalg.norm(X - vec, axis=1), np.linalg.norm(X - mirror_vector(vec), axis=1))
        idx = np.argsort(dist)[: self.k]
        votes = Counter(self._y[i] for i in idx)
        best, _ = votes.most_common(1)[0]
        best_dist = float(np.mean([dist[i] for i in idx if self._y[i] == best]))
        if best_dist > self.threshold:
            return NO_MATCH
        return Prediction(best, max(0.0, 1.0 - best_dist / self.threshold))

    # ------------------------------------------------------ persistence
    def load(self) -> None:
        assert self.path is not None
        data = json.loads(self.path.read_text(encoding="utf-8"))
        # v1 files (original script) had only "X" and "y"; both formats are accepted.
        self._X = [np.asarray(v, dtype=np.float32) for v in data.get("X", [])]
        self._y = [str(y) for y in data.get("y", [])]
        if len(self._X) != len(self._y):
            raise ValueError(f"Corrupted sign file {self.path}: X and y lengths differ")

    def save(self) -> None:
        """Write atomically so a crash never leaves a half-written file."""
        if self.path is None:
            return
        payload = {"version": FORMAT_VERSION, "X": [v.round(5).tolist() for v in self._X], "y": self._y}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        os.replace(tmp, self.path)
