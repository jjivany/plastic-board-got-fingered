"""Plastic Board Got Fingered — Ultra Special Edition (Stereoscopic Red-Left / Green-Right 3D)."""

import asyncio
import os
import sys

_GAME_DIR = os.path.dirname(os.path.abspath(__file__))
if _GAME_DIR not in sys.path:
    sys.path.insert(0, _GAME_DIR)

from main import main


if __name__ == "__main__":
    os.environ["PBGF_ULTRA_3D"] = "1"
    asyncio.run(main(ultra_3d=True))
