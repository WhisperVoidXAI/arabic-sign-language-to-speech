"""Side panel rendered with Pillow so Arabic text is shaped and right-to-left."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "C:/Windows/Fonts/tahoma.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSerif.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
]

BG, HEADER, CARD = (13, 13, 23), (124, 92, 255), (22, 22, 38)
TEXT_DIM, TEXT_DARK = (150, 150, 170), (12, 12, 20)
GREEN, AMBER, GREY, TRACK = (124, 240, 180), (250, 210, 120), (120, 120, 140), (30, 30, 48)


def shape_arabic(text: str) -> str:
    """Join Arabic letters and reorder for left-to-right drawing (no-op if libs are missing)."""
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display

        return get_display(arabic_reshaper.reshape(str(text)))
    except ImportError:
        return str(text)


def find_font() -> str | None:
    return next((p for p in FONT_CANDIDATES if Path(p).exists()), None)


@dataclass
class PanelState:
    mode: str  # "recognize" | "select" | "teach"
    labels: list[str]
    counts: dict[str, int] = field(default_factory=dict)
    word: str | None = None
    confidence: float = 0.0
    teach_label: str | None = None
    teach_progress: int = 0
    teach_target: int = 40
    hand_visible: bool = False


class Panel:
    def __init__(self, width: int, height: int) -> None:
        self.w, self.h = width, height
        path = find_font()

        def font(size):
            return ImageFont.truetype(path, size) if path else ImageFont.load_default()

        self.big, self.mid, self.small, self.tiny = font(54), font(30), font(24), font(20)

    def render(self, s: PanelState) -> np.ndarray:
        """Return the panel as a BGR image ready for OpenCV."""
        img = Image.new("RGB", (self.w, self.h), BG)
        d = ImageDraw.Draw(img)
        W = self.w

        def rtext(y, text, font, fill, pad=24):
            shaped = shape_arabic(text)
            d.text((W - pad - d.textlength(shaped, font=font), y), shaped, font=font, fill=fill)

        def bar(y, frac, color, height=16):
            d.rectangle([24, y, W - 24, y + height], fill=TRACK)
            d.rectangle([24, y, 24 + int((W - 48) * max(0.0, min(1.0, frac))), y + height], fill=color)

        d.rectangle([0, 0, W, 70], fill=HEADER)
        rtext(16, "لغة الإشارة ← صوت", self.mid, TEXT_DARK)

        y = 95
        if s.mode == "recognize":
            status = "الوضع: التعرّف" + ("" if s.hand_visible else "  ·  لا توجد يد")
            rtext(y, status, self.small, TEXT_DIM)
            y += 46
            d.rectangle([20, y, W - 20, y + 90], fill=CARD, outline=HEADER, width=2)
            word = shape_arabic(s.word or "—")
            d.text(
                ((W - d.textlength(word, font=self.big)) / 2, y + 16),
                word,
                font=self.big,
                fill=GREEN if s.word else (90, 90, 110),
            )
            y += 110
            bar(y, s.confidence, GREEN)
            y += 40
        elif s.mode == "select":
            rtext(y, "اختر رقم الإشارة لتعليمها:", self.small, AMBER)
            y += 50
        elif s.mode == "teach":
            rtext(y, f"علّم: {s.teach_label}", self.mid, AMBER)
            y += 50
            bar(y, s.teach_progress / max(1, s.teach_target), AMBER, height=22)
            d.text((W / 2 - 24, y + 1), f"{s.teach_progress}/{s.teach_target}", font=self.small, fill=TEXT_DARK)
            y += 50
            rtext(y, "اثبت على الإشارة وحرّك يدك قليلًا", self.tiny, TEXT_DIM)
            y += 40

        y = max(y, 300)
        rtext(y, "الإشارات:", self.small, TEXT_DIM)
        y += 40
        for i, label in enumerate(s.labels, 1):
            taught = s.counts.get(label, 0) > 0
            rtext(y, f"{i}.  {label}", self.small, GREEN if taught else GREY)
            # Status dot drawn as a shape: not every system font has a ✓ glyph.
            box = [28, y + 9, 42, y + 23]
            if taught:
                d.ellipse(box, fill=GREEN)
            else:
                d.ellipse(box, outline=GREY, width=2)
            y += 34

        yb = self.h - 70
        d.line([20, yb - 12, W - 20, yb - 12], fill=(40, 40, 60), width=1)
        rtext(yb, "T علّم  C مسح  S حفظ  F ملء الشاشة  Q خروج", self.tiny, TEXT_DIM)

        return np.asarray(img)[:, :, ::-1].copy()  # RGB → BGR
