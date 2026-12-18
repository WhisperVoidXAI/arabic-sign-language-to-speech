"""Entry point: ``python -m sign_speech`` (or ``python sign_studio.py``)."""

from __future__ import annotations

import logging
import sys

from .config import parse_args


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
    cfg = parse_args(argv)
    from .app import run  # imported late so --help works without OpenCV/MediaPipe installed

    try:
        run(cfg)
    except RuntimeError as exc:
        logging.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
