"""Runtime configuration (defaults + command-line overrides)."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_LABELS = ["مرحبا", "نعم", "لا", "شكراً", "أحبك", "من فضلك", "آسف", "وداعاً"]
MAX_LABELS = 9  # keys 1–9 select a sign in teach mode


@dataclass
class Config:
    labels: list[str] = field(default_factory=lambda: list(DEFAULT_LABELS))
    camera: int | None = None  # None = auto-detect
    model_path: Path = Path("signs.json")
    k: int = 5
    match_threshold: float = 0.60
    stable_frames: int = 8
    samples_per_sign: int = 40
    language: str = "ar"
    fullscreen: bool = True
    panel_width: int = 440
    frame_height: int = 720

    def __post_init__(self) -> None:
        if not 1 <= len(self.labels) <= MAX_LABELS:
            raise ValueError(f"Between 1 and {MAX_LABELS} labels are supported, got {len(self.labels)}")
        if len(set(self.labels)) != len(self.labels):
            raise ValueError("Labels must be unique")


def load_labels(path: str | Path) -> list[str]:
    """Read labels from a JSON list or a text file with one label per line."""
    text = Path(path).read_text(encoding="utf-8")
    if Path(path).suffix == ".json":
        return [str(x) for x in json.loads(text)]
    return [line.strip() for line in text.splitlines() if line.strip()]


def parse_args(argv: list[str] | None = None) -> Config:
    p = argparse.ArgumentParser(prog="sign_studio", description="Recognise hand signs and speak them aloud.")
    p.add_argument("--camera", type=int, help="camera index (default: first camera that works)")
    p.add_argument("--labels", help="JSON list or text file (one label per line) with up to 9 signs")
    p.add_argument("--model", default="signs.json", help="where taught signs are stored (default: signs.json)")
    p.add_argument("--lang", default="ar", help="speech language code for gTTS (default: ar)")
    p.add_argument("--threshold", type=float, default=0.60, help="max match distance; lower = stricter")
    p.add_argument("--stable-frames", type=int, default=8, help="frames a sign must be held before speaking")
    p.add_argument("--samples", type=int, default=40, help="samples recorded per sign when teaching")
    p.add_argument("--windowed", action="store_true", help="start in a window instead of fullscreen")
    a = p.parse_args(argv)
    return Config(
        labels=load_labels(a.labels) if a.labels else list(DEFAULT_LABELS),
        camera=a.camera,
        model_path=Path(a.model),
        language=a.lang,
        match_threshold=a.threshold,
        stable_frames=a.stable_frames,
        samples_per_sign=a.samples,
        fullscreen=not a.windowed,
    )
