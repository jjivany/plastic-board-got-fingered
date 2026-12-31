"""Plastic Board Got Fingered — Ultra Special Edition (GPLv3: free as in freedom and beer)."""

import os
import sys

_PKG_DIR = os.path.dirname(os.path.abspath(__file__))
if _PKG_DIR not in sys.path:
    sys.path.insert(0, _PKG_DIR)


def cli_main():
    """Launch Plastic Board Got Fingered from the command line."""
    import asyncio
    from main import main

    asyncio.run(main())


def cli_ultra():
    """Launch Ultra Special Edition (Red-Left / Green-Right Anaglyph 3D)."""
    import asyncio
    from main import main

    asyncio.run(main(ultra_3d=True))
