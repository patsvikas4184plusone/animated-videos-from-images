"""Rebuild the face-corrected full video entirely from the V12 package."""

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "delivery")
    args = parser.parse_args()
    subprocess.run([
        sys.executable, "-B", str(ROOT / "script/correct_face_side.py"),
        "--source", str(ROOT / "sources/two-scenes"),
        "--clean-image", str(ROOT / "sources/base-story/images/opening-last-frame.png"),
        "--output", str(args.output.resolve()),
    ], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
