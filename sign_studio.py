"""Launcher kept for compatibility: ``python sign_studio.py [--help]``."""

import sys

from sign_speech.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
