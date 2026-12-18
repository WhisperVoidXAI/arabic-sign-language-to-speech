"""Non-blocking text-to-speech: gTTS (cached MP3s) played with pygame, with offline fallback."""

from __future__ import annotations

import hashlib
import logging
import os
import queue
import sys
import threading
from pathlib import Path

logger = logging.getLogger(__name__)


class Speaker:
    """Speaks text on a background thread so the camera loop never freezes."""

    def __init__(self, language: str = "ar", cache_dir: str | Path = "tts_cache") -> None:
        self.language = language
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._queue: queue.Queue[str | None] = queue.Queue()
        self._mixer = self._init_mixer()
        self._thread = threading.Thread(target=self._worker, name="tts", daemon=True)
        self._thread.start()

    @staticmethod
    def _init_mixer():
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        try:
            import pygame

            pygame.mixer.init()
            return pygame
        except Exception as exc:  # no audio device, pygame missing...
            logger.warning("Audio playback unavailable (%s); falling back to system player", exc)
            return None

    def say(self, text: str) -> None:
        self._queue.put(text)

    def close(self) -> None:
        self._queue.put(None)
        self._thread.join(timeout=2)

    def _synthesize(self, text: str) -> Path:
        key = hashlib.sha1(f"{self.language}:{text}".encode()).hexdigest()
        path = self.cache_dir / f"{key}.mp3"
        if not path.exists():
            from gtts import gTTS

            gTTS(text=text, lang=self.language).save(str(path))
        return path

    def _play(self, path: Path) -> None:
        if self._mixer:
            music = self._mixer.mixer.music
            music.load(str(path))
            music.play()
            while music.get_busy():
                self._mixer.time.wait(30)
            music.unload()
        elif sys.platform.startswith("win"):
            os.startfile(path)  # type: ignore[attr-defined]

    def _speak_offline(self, text: str) -> bool:
        try:
            import pyttsx3

            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
            return True
        except Exception:
            return False

    def _worker(self) -> None:
        while (text := self._queue.get()) is not None:
            try:
                self._play(self._synthesize(text))
            except Exception as exc:
                # Usually no internet on first use of a word: try an offline engine if installed.
                if not self._speak_offline(text):
                    logger.warning("Could not speak %r: %s", text, exc)
            finally:
                self._queue.task_done()
