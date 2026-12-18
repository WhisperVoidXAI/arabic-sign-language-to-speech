"""Turn 21 MediaPipe hand landmarks into a position- and scale-invariant feature vector."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

N_LANDMARKS = 21
WRIST, MIDDLE_MCP = 0, 9


def landmarks_to_vector(landmarks: Sequence[Sequence[float]] | np.ndarray) -> np.ndarray:
    """Translate so the wrist is the origin and scale by the wrist→middle-knuckle distance.

    The same hand shape therefore yields (almost) the same vector wherever the hand is in the
    frame and however far it is from the camera.
    """
    pts = np.asarray(landmarks, dtype=np.float32).reshape(N_LANDMARKS, 3)
    pts = pts - pts[WRIST]
    scale = float(np.linalg.norm(pts[MIDDLE_MCP]))
    pts = pts / (scale + 1e-6)
    return pts.reshape(-1)


def mirror_vector(vec: np.ndarray) -> np.ndarray:
    """Flip the x axis so a sign taught with one hand matches the other hand."""
    pts = np.asarray(vec, dtype=np.float32).reshape(N_LANDMARKS, 3).copy()
    pts[:, 0] *= -1
    return pts.reshape(-1)
