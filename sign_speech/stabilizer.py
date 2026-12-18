"""Decide *when* to speak: only after a sign is held steady, and only once per gesture."""

from __future__ import annotations


class SpeechStabilizer:
    def __init__(self, stable_frames: int = 8) -> None:
        self.stable_frames = stable_frames
        self._current: str | None = None
        self._count = 0
        self._last_spoken: str | None = None

    def update(self, label: str | None) -> str | None:
        """Feed one frame's prediction; returns the word to speak, or ``None``."""
        if label is None:
            self._current, self._count, self._last_spoken = None, 0, None
            return None
        if label == self._current:
            self._count += 1
        else:
            self._current, self._count = label, 1
        if self._count == self.stable_frames and label != self._last_spoken:
            self._last_spoken = label
            return label
        return None

    def reset(self) -> None:
        self._current, self._count, self._last_spoken = None, 0, None
