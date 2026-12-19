"""Make the shared package importable when running directly from the repository root."""

from pathlib import Path
import sys

shared = str(Path(__file__).resolve().parent / "shared")
if shared not in sys.path:
    sys.path.insert(0, shared)

