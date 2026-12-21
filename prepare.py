"""Prepare local POC layers and synthetic preview audio using optional tools."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from animated_videos.preparation import main

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ImportError) as error:
        print(f"Preparation error: {error}", file=sys.stderr)
        raise SystemExit(1)
