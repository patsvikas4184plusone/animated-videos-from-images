"""Create a photosynthesis preview with optional offline synthetic voices."""

import argparse
import array
import json
import math
import subprocess
import sys
import textwrap
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "script"))
import create_complete_forest_story as story

ASSETS = Path(__file__).resolve().parent
FPS = 24
SIZE = (960, 540)
SCENES = [
    (4, "Viaan", "Tree, how do you make your own food?", "question"),
    (4, "Tree", "I have a wonderful little kitchen inside my leaves!", "kitchen"),
    (4, "Yuvaan", "A kitchen? But where's your stove?", "stove"),
    (4, "Tree", "Ha ha! I don't need a stove. I use sunlight!", "sun"),
    (4, "Viaan", "Sunlight? Can sunlight make food?", "question"),
    (12, "Tree", "Not by itself! My roots collect water, my leaves take in carbon dioxide "
     "from the air, and a green pigment called chlorophyll captures sunlight.", "ingredients"),
    (3, "Yuvaan", "And then what happens?", "question"),
    (10, "Tree", "With that light energy, I turn water and carbon dioxide into sugar, "
     "my food, and release oxygen into the air!", "result"),
]
SPRITES = {
    "sun": (0, 0, 418, 470),
    "water": (418, 0, 836, 470),
    "in": (836, 0, 1254, 470),
    "out": (1254, 0, 1672, 470),
    "sugar": (0, 470, 418, 940),
    "chlorophyll": (418, 470, 836, 940),
    "stove": (836, 470, 1254, 940),
}
PANEL_X = 335
PANEL_Y = 45
VOICE_PITCH = {"Viaan": 65, "Yuvaan": 85, "Tree": 38}


def overlay(image, sprite, position, size, opacity=1):
    sprite = ImageOps.contain(sprite, size, Image.Resampling.LANCZOS)
    if opacity < 1:
        sprite = sprite.copy()
        sprite.putalpha(sprite.getchannel("A").point(lambda value: round(value * opacity)))
    image.alpha_composite(sprite, position)


def text_box(image, text, font):
    draw = ImageDraw.Draw(image)
    lines = textwrap.wrap(text, width=69)
    heights = len(lines) * 29
    y = 520 - heights
    draw.rounded_rectangle((20, y - 10, 940, y + heights + 10), radius=12, fill=(0, 0, 0, 190))
    for index, line in enumerate(lines):
        draw.text((34, y + index * 29), line, font=font, fill="white",
                  stroke_width=1, stroke_fill="black")


def synthesize_dialogue(output):
    audio_dir = output / "audio"
    audio_dir.mkdir()
    timeline = []
    with wave.open(str(output / "dialogue.wav"), "wb") as combined:
        combined.setnchannels(1)
        combined.setsampwidth(2)
        combined.setframerate(22050)
        for index, (_, speaker, dialogue, scene) in enumerate(SCENES):
            audio = audio_dir / f"{index:02d}-{speaker.lower()}.wav"
            subprocess.run([
                "espeak-ng", "-v", "en-us", "-s", "145", "-p", str(VOICE_PITCH[speaker]),
                "-w", str(audio), dialogue,
            ], check=True)
            with wave.open(str(audio), "rb") as voice:
                if (voice.getnchannels(), voice.getsampwidth(), voice.getframerate()) != (1, 2, 22050):
                    raise ValueError(f"Unexpected audio format: {audio}")
                samples = voice.readframes(voice.getnframes())
            duration = len(samples) / 2 / 22050
            frames = math.ceil((duration + 0.4) * FPS)
            combined.writeframes(samples)
            combined.writeframes(b"\0\0" * (round(frames * 22050 / FPS) - len(samples) // 2))
            timeline.append({"speaker": speaker, "dialogue": dialogue, "scene": scene,
                             "duration": duration, "frames": frames,
                             "audio": audio.relative_to(output).as_posix(),
                             "samples": samples})
    return timeline


def existing_timeline():
    source = ASSETS / "preview-voiced"
    timeline = json.loads((source / "timeline.json").read_text(encoding="utf-8"))
    for entry in timeline:
        with wave.open(str(source / entry["audio"]), "rb") as voice:
            if (voice.getnchannels(), voice.getsampwidth(), voice.getframerate()) != (1, 2, 22050):
                raise ValueError(f"Unexpected audio format: {entry['audio']}")
            entry["samples"] = voice.readframes(voice.getnframes())
    return timeline


def mouth_shape(samples, frame):
    start = round(frame * 22050 / FPS) * 2
    end = round((frame + 1) * 22050 / FPS) * 2
    chunk = samples[start:end]
    if not chunk:
        return "X"
    values = array.array("h")
    values.frombytes(chunk)
    level = math.sqrt(sum(value * value for value in values) / len(values))
    if level < 250:
        return "X"
    if level < 900:
        return "B"
    return "C" if level < 2300 else "D"


def make_preview(output, silent=False):
    output.mkdir(parents=True, exist_ok=False)
    timeline = existing_timeline() if silent else synthesize_dialogue(output)
    sprite_sheet = Image.open(ASSETS / "overlay-sprites.png").convert("RGBA")
    sprites = {name: sprite_sheet.crop(box) for name, box in SPRITES.items()}
    for name, sprite in sprites.items():
        sprite.save(output / f"{name}.png")

    frame_path = output / "base-frame.png"
    subprocess.run([
        "ffmpeg", "-v", "error", "-nostdin", "-sseof", "-0.15", "-i",
        str(PROJECT / "videos/video-compatible.mp4"), "-frames:v", "1",
        str(frame_path),
    ], check=True)
    base = Image.open(frame_path).convert("RGB")
    plate = Image.open(story.FOREST_PLATE).convert("RGB")
    poses = {
        angle: story.tilt_boys(base, plate, angle).resize(SIZE, Image.Resampling.LANCZOS).convert("RGBA")
        for angle in (-12, -9, -6, -3, 0)
    }
    mouths, mouth_position = story.mouth_variants(base, story.MOUTH_CENTER)
    mouths = {name: im.resize((90, 55), Image.Resampling.LANCZOS)
              for name, im in mouths.items()}
    mouth_position = tuple(value // 2 for value in mouth_position)
    font = ImageFont.truetype(str(story.FONT), 21)
    label_font = ImageFont.truetype(str(story.FONT), 18)
    crops = {
        "kitchen": ("leaf-kitchen.png", (280, 180, 1250, 863)),
        "water": ("water-from-roots.png", (150, 545, 1080, 935)),
        "oxygen": ("gift-to-the-air.png", (880, 50, 1620, 570)),
    }
    insets = {}
    for name, (filename, bounds) in crops.items():
        with Image.open(ASSETS / filename) as source:
            content = ImageOps.fit(source.convert("RGBA").crop(bounds), (318, 224),
                                   method=Image.Resampling.LANCZOS)
        panel = Image.new("RGBA", (324, 230), (255, 252, 235, 255))
        panel.alpha_composite(content, (3, 3))
        insets[name] = panel
        panel.save(output / f"inset-{name}.png")
    command = [
        "ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo",
        "-pixel_format", "rgb24", "-video_size", "960x540", "-framerate", str(FPS),
        "-i", "pipe:0", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-preset", "medium", "-crf", "18", "-movflags", "+faststart",
        str(output / "visual-only.mp4"),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    try:
        for entry in timeline:
            speaker, dialogue, scene = entry["speaker"], entry["dialogue"], entry["scene"]
            duration = entry["duration"]
            for frame in range(entry["frames"]):
                seconds = frame / FPS
                phase = (math.sin(seconds * 3) + 1) / 2
                looking_at_inset = scene in ("kitchen", "sun", "ingredients", "result", "stove")
                angle = -3 * min(4, int(seconds * 4)) if looking_at_inset else 0
                image = poses[angle].copy()
                if speaker == "Tree":
                    shape = mouth_shape(entry["samples"], frame)
                    image.alpha_composite(mouths[shape], mouth_position)
                if scene == "stove":
                    overlay(image, sprites["stove"], (PANEL_X + 40, PANEL_Y), (240, 230), .9)
                elif scene in ("kitchen", "sun", "ingredients", "result"):
                    if scene == "ingredients":
                        diagram = "water" if seconds < duration / 3 else "kitchen"
                    elif scene == "result":
                        diagram = "kitchen" if seconds < duration * .7 else "oxygen"
                    else:
                        diagram = "kitchen"
                    panel = insets[diagram].copy()
                    if scene == "sun":
                        overlay(panel, sprites["sun"], (104, 35), (45, 40), .12 + phase * .08)
                    if scene == "ingredients":
                        if seconds < duration / 3:
                            overlay(panel, sprites["water"], (135, 120 - int(phase * 8)), (40, 45), .35)
                        elif seconds < duration * 2 / 3:
                            overlay(panel, sprites["in"], (70 + int(phase * 5), 82), (38, 38), .3)
                        else:
                            overlay(panel, sprites["chlorophyll"], (152, 100), (48, 48), .15 + phase * .1)
                            draw = ImageDraw.Draw(panel)
                            draw.rounded_rectangle((84, 196, 240, 224), radius=5, fill=(19, 78, 35, 230))
                            draw.text((90, 200), "CHLOROPHYLL", font=label_font, fill="white",
                                      stroke_width=1, stroke_fill="#174b20")
                    if scene == "result":
                        if seconds < duration * .7:
                            overlay(panel, sprites["sugar"], (150, 130 + int(phase * 6)), (35, 35), .3)
                        else:
                            overlay(panel, sprites["out"], (195 + int(phase * 5), 110), (38, 38), .3)
                    image.alpha_composite(panel, (PANEL_X, PANEL_Y))
                text_box(image, f"{speaker}: {dialogue}", font)
                process.stdin.write(image.convert("RGB").tobytes())
    finally:
        process.stdin.close()
        status = process.wait()
    if status:
        raise RuntimeError(f"FFmpeg exited with status {status}")
    if not silent:
        subprocess.run([
            "ffmpeg", "-v", "error", "-nostdin", "-n",
            "-i", str(output / "visual-only.mp4"), "-i", str(output / "dialogue.wav"),
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
            "-b:a", "160k", "-movflags", "+faststart", str(output / "voiced-preview.mp4"),
        ], check=True)
    (output / "timeline.json").write_text(json.dumps([
        {key: value for key, value in entry.items()
         if key != "samples" and (not silent or key != "audio")} for entry in timeline
    ], indent=2) + "\n", encoding="utf-8")
    print(output / ("visual-only.mp4" if silent else "voiced-preview.mp4"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="New directory for the voiced preview and extracted sprites")
    parser.add_argument("--silent", action="store_true",
                        help="Render without audio using the retained dialogue timing")
    args = parser.parse_args()
    make_preview(args.output.resolve(), args.silent)


if __name__ == "__main__":
    main()
