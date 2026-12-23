"""Package all retained editable forest inputs and build V12 independently."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def copy_tree(source, target):
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=PROJECT / "renders/forest-brothers-self-contained-v12")
    args = parser.parse_args()
    output = args.output.resolve()
    v9 = PROJECT / "renders/forest-brothers-lowered-eyes-v9"
    v10 = PROJECT / "renders/forest-brothers-two-scenes-v10-final"
    required = [
        PROJECT / "inputs", PROJECT / "opening-project", PROJECT / "requirements.txt",
        v9 / "video.mp4", v9 / "manifest.json", v9 / "dialogue.srt",
        v9 / "images/opening-last-frame.png", v9 / "images/approved-final-frame.png",
        v10 / "video.mp4", v10 / "manifest.json", v10 / "dialogue.srt", v10 / "part2.srt",
    ]
    for path in required:
        if not path.exists():
            raise FileNotFoundError(path)
    output.mkdir(parents=True, exist_ok=False)
    copy_tree(PROJECT / "inputs", output / "inputs")
    copy_tree(PROJECT / "opening-project", output / "opening-project")
    (output / "script").mkdir()
    for name in ("create_complete_forest_story.py", "append_two_forest_scenes.py",
                 "correct_face_side.py", "package_v12.py", "rebuild_v12.py",
                 "export_compatible_video.py"):
        shutil.copy2(PROJECT / "script" / name, output / "script" / name)
    shutil.copy2(PROJECT / "requirements.txt", output / "requirements.txt")
    shutil.copy2(PROJECT / "V12-README.txt", output / "README.txt")
    for source, name, files in [
        (v9, "base-story", ["video.mp4", "manifest.json", "dialogue.srt",
                           "images/opening-last-frame.png", "images/approved-final-frame.png"]),
        (v10, "two-scenes", ["video.mp4", "manifest.json", "dialogue.srt", "part2.srt"]),
    ]:
        for relative in files:
            target = output / "sources" / name / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / relative, target)
    # Render using only the copied scripts and package-relative inputs.
    subprocess.run([sys.executable, "-B", str(output / "script/rebuild_v12.py")],
                   cwd=output, check=True)
    subprocess.run([sys.executable, "-B", str(output / "script/export_compatible_video.py")],
                   cwd=output, check=True)
    entries = []
    for path in sorted(output.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            entries.append({"path": path.relative_to(output).as_posix(),
                            "size_bytes": path.stat().st_size, "sha256": digest(path)})
    (output / "package-manifest.json").write_text(json.dumps({
        "version": "V12", "self_contained": True,
        "runtime": "Python with Pillow, FFmpeg including libass, and FFprobe.",
        "external_media_dependencies": [],
        "files": entries,
    }, indent=2) + "\n", encoding="utf-8")
    print(output / "delivery/video.mp4")


if __name__ == "__main__":
    main()
