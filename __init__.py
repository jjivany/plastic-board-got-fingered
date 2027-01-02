"""Plastic Board Got Fingered (PBGF) — Version 6.0 (GPLv3: free as in freedom and beer)."""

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
