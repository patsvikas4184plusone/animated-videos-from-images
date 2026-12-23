"""Build a new full video with consistent insets and timed head reactions."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

import append_two_forest_scenes as extension


PROJECT = Path(__file__).resolve().parents[1]
PACKAGE = PROJECT / "renders/forest-brothers-self-contained-v12"
OUTPUT = PROJECT / "renders/forest-brothers-consistent-insets-v13"


def rectangular_inset(source, crop, output):
    with Image.open(source) as image:
        content = ImageOps.fit(image.convert("RGB").crop(crop), (270, 180),
                               method=Image.Resampling.LANCZOS)
    frame = Image.new("RGBA", (282, 192))
    ImageDraw.Draw(frame).rounded_rectangle((0, 0, 281, 191), radius=12,
                                           fill=(255, 252, 235, 255))
    frame.paste(content, (6, 6))
    frame.save(output)


def main():
    global OUTPUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    OUTPUT = parser.parse_args().output.resolve()
    OUTPUT.mkdir(parents=True, exist_ok=False)
    inputs = OUTPUT / "inputs"
    shutil.copytree(PACKAGE / "inputs/part2", inputs)
    # Fill the rectangle with the leaf interior, not the circular inset's surround.
    rectangular_inset(inputs / "images/00.png", (82, 91, 220, 236),
                      inputs / "images/00.png")
    with Image.open(inputs / "images/01.png") as roots:
        width, height = roots.size
    rectangular_inset(inputs / "images/01.png", (6, 6, width - 6, height - 6),
                      inputs / "images/01.png")
    data = json.loads((inputs / "manifest.json").read_text())
    data["scenes"][0]["scene_start"] = .5
    data["scenes"][0]["frames"] -= 12
    data["scenes"][1]["position"] = [520, 800]
    (inputs / "manifest.json").write_text(json.dumps(data, indent=2) + "\n")
    source = OUTPUT / "base-story"
    subprocess.run([sys.executable, str(PROJECT / "script/create_complete_forest_story.py"),
                    "--output", str(source)], check=True)
    extension.render(source, inputs, OUTPUT / "two-scenes")
    subprocess.run([sys.executable, str(PROJECT / "script/correct_face_side.py"),
                    "--source", str(OUTPUT / "two-scenes"),
                    "--clean-image", str(source / "images/opening-last-frame.png"),
                    "--output", str(OUTPUT / "corrected")], check=True)
    subprocess.run([sys.executable, str(PROJECT / "script/export_compatible_video.py"),
                    "--source", str(OUTPUT / "corrected/video.mp4"),
                    "--output", str(OUTPUT / "video.mp4")], check=True)
    shutil.copy2(OUTPUT / "corrected/dialogue.srt", OUTPUT / "dialogue.srt")
    metadata = json.loads((OUTPUT / "corrected/manifest.json").read_text())
    metadata.update({
        "version": "V13", "inset_size": [282, 192],
        "leaf_appearance_seconds": 69.125, "roots_position": [520, 800],
        "head_reaction_delay_seconds": .35,
        "encoding": "H.264 High, yuv420p, CRF 18; copied AAC audio",
    })
    (OUTPUT / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(OUTPUT / "video.mp4")


if __name__ == "__main__":
    main()
