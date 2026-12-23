"""Combine the approved forest opening and an audio-animated tree continuation."""

import argparse
import csv
import hashlib
import json
import math
import shutil
import subprocess
import threading
import time
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT if (ROOT / "inputs").is_dir() else ROOT / "forest-story-project"
PACKAGED = (PROJECT / "inputs").is_dir()
OPENING = (PROJECT / "inputs/opening.mp4" if PACKAGED else
           ROOT / "outputs/poc-script-walking-brothers-forest-widescreen-preview-16/20261222T083138-bd301f0d/video.mp4")
CONTINUATION = (PROJECT / "inputs/continuation" if PACKAGED else
                ROOT / "outputs/forest-brothers-talking-tree-continuation-v2")
ARTWORK = (PROJECT / "inputs/artwork" if PACKAGED else
           Path("/home/azureuser/code/poc/animated-images/forest-image-10-year-widescreen"))
FONT = (PROJECT / "inputs/fonts/DejaVuSans-Bold.ttf" if PACKAGED else
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
FPS = 24
OPENING_FRAMES = 390
CONTINUATION_TRIM = 1.25
SCENE_STARTS = [0, 23.125, 29.625, 35.5, 41.25, 49.5]
FADE = 0.75
RHUBARB = Path("/home/azureuser/code/poc/poc/caricature-to-speech/tools/Rhubarb-Lip-Sync-1.14.0-Linux/rhubarb")
FOREST_PLATE = (PROJECT / "opening-project/assets/images/forest-background.png" if PACKAGED else
                ROOT / "assets/poc-script-walking-brothers-forest-widescreen-preview-16/images/forest-background.png")
GREETING_AUDIO = FOREST_PLATE.parents[1] / "audio/tree-introduction-slow90.wav"
CUE_ROOT = PROJECT / "inputs/visemes" if PACKAGED else None
FACE_BOX = (470, 434, 704, 614)
MOUTH_CENTER = (599, 556)
FROZEN_BIRD_BOX = (1205, 74, 1237, 94)
BREEZE_BOXES = [(190, 70, 480, 250), (1660, 80, 1870, 300)]
IMAGE_SPECS = [
    ("forest-image2-tree1-brothers1-looking-at-tree.png",
     [("VIAAN", (947, 750)), ("YUVAAN", (1092, 840))], (618, 490)),
    ("forest-image1-tree1-talking-leaves-boys-looking.png",
     [("VIAAN", (1054, 556)), ("YUVAAN", (1151, 598))], (523, 237)),
    ("forest-image1-tree1-talking-trunk-boys-looking.png",
     [("VIAAN", (1012, 538)), ("YUVAAN", (1105, 581))], (510, 231)),
    ("forest-image1-tree1-talking-roots-boys-looking.png",
     [("VIAAN", (978, 553)), ("YUVAAN", (1092, 605))], (521, 234)),
]
INSET_CROPS = [
    None,
    (715, 165, 940, 330),
    (668, 365, 865, 535),
    (610, 560, 885, 750),
]
WATER_BOX = (1190, 665, 1300, 775)
INSET_POSITIONS = [None, (630, 210), (700, 405), (560, 665)]


def run(command, log):
    with log.open("w", encoding="utf-8") as file:
        subprocess.run(command, stdout=file, stderr=subprocess.STDOUT, check=True)


def gpu_monitor(stop, samples, errors):
    try:
        while True:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=index,name,memory.used,memory.total",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, check=True,
            )
            for row in csv.reader(result.stdout.splitlines(), skipinitialspace=True):
                samples.append({"time_unix": time.time(), "index": int(row[0]), "name": row[1],
                                "used_mib": int(row[2]), "total_mib": int(row[3])})
            if stop.wait(1):
                break
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        errors.append(str(error))


def prepare_image(source, target, names, mouth):
    image = Image.open(source).convert("RGB")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(FONT), 15)
    for name, point in names:
        draw.text(point, name, font=font, anchor="mm", fill="#fff5d8",
                  stroke_width=1, stroke_fill="#3a2a19")
    width, height = image.size
    scale = max(1920 / width, 1080 / height)
    resized = ImageOps.fit(image, (1920, 1080), method=Image.Resampling.LANCZOS)
    resized.save(target)
    return (round(mouth[0] * scale - (width * scale - 1920) / 2),
            round(mouth[1] * scale - (height * scale - 1080) / 2))


def inset_scene(base, source, crop, target, position):
    inset = Image.open(source).convert("RGB").crop(crop)
    inset = ImageOps.fit(inset, (270, 180), method=Image.Resampling.LANCZOS)
    frame = Image.new("RGBA", (282, 192), (0, 0, 0, 0))
    draw = ImageDraw.Draw(frame)
    draw.rounded_rectangle((0, 0, 281, 191), radius=12, fill=(255, 252, 235, 255))
    frame.paste(inset, (6, 6))
    image = base.convert("RGBA")
    image.alpha_composite(frame, position)
    image.convert("RGB").save(target)


def tilt_boys(base, forest_plate, degrees):
    """Tilt the existing head artwork around the neck; torsos and feet remain fixed."""
    if not degrees:
        return base.copy()
    heads = [
        ([(920, 618), (951, 619), (976, 638), (980, 663), (964, 688),
          (944, 698), (920, 696), (893, 681), (888, 661), (899, 643), (908, 632)],
         (870, 600, 995, 712), (930, 699)),
        ([(1075, 718), (1100, 719), (1126, 740), (1129, 763), (1114, 785),
          (1090, 797), (1062, 794), (1040, 780), (1038, 767), (1048, 748), (1062, 735)],
         (1020, 700, 1145, 810), (1080, 795)),
    ]
    mask = Image.new("L", base.size)
    for polygon, box, pivot in heads:
        region = Image.new("L", base.size)
        ImageDraw.Draw(region).polygon(polygon, fill=255)
        region = region.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(2))
        ImageDraw.Draw(region).rectangle((box[0], pivot[1] - 3, box[2], box[3]), fill=0)
        mask.paste(region.crop(box), box)
    result = Image.composite(forest_plate, base, mask).convert("RGBA")
    for polygon, box, pivot in heads:
        head_mask = Image.new("L", base.size)
        ImageDraw.Draw(head_mask).polygon(polygon, fill=255)
        head = base.crop(box).convert("RGBA")
        head.putalpha(head_mask.crop(box).filter(ImageFilter.GaussianBlur(1)))
        head = head.rotate(degrees, resample=Image.Resampling.BICUBIC,
                           center=(pivot[0] - box[0], pivot[1] - box[1]))
        result.alpha_composite(head, (box[0], box[1]))
    return result.convert("RGB")


def turned_face_patch(patch):
    """Keep v5's gentle shaping, then translate features without stretching the bark."""
    width, height = patch.size
    mesh = []
    for y in range(0, height, 5):
        for x in range(0, width, 5):
            x2, y2 = min(x + 5, width), min(y + 5, height)

            def sx(px, py):
                return px - 11 * math.exp(-2 * (((px - width / 2) / 85) ** 2
                                              + ((py - height / 2) / 70) ** 2))

            def sy(px, py):
                return py - 2 * math.exp(-2 * (((px - width / 2) / 85) ** 2
                                              + ((py - height / 2) / 70) ** 2))

            mesh.append(((x, y, x2, y2), (sx(x, y), sy(x, y), sx(x, y2), sy(x, y2),
                                          sx(x2, y2), sy(x2, y2), sx(x2, y), sy(x2, y))))
    shifted = patch.transform(patch.size, Image.Transform.MESH, mesh, Image.Resampling.BICUBIC)
    mask = Image.new("L", patch.size)
    ImageDraw.Draw(mask).ellipse((22, 12, width - 22, height - 12), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(15))
    result = Image.composite(shifted, patch, mask)
    for cx, cy in ((100, 70), (154, 70)):
        box = (cx - 18, cy - 13, cx + 18, cy + 13)
        eye = result.crop(box)
        mesh = []
        for y in range(0, 26, 2):
            for x in range(0, 36, 2):
                def source(px, py):
                    influence = math.exp(-2 * (((px - 18) / 14) ** 2
                                               + ((py - 13) / 10) ** 2))
                    return px - 3 * influence, py - 1.8 * influence

                mesh.append(((x, y, x + 2, y + 2),
                             (*source(x, y), *source(x, y + 2),
                              *source(x + 2, y + 2), *source(x + 2, y))))
        gaze = eye.transform(eye.size, Image.Transform.MESH, mesh, Image.Resampling.BICUBIC)
        eye_mask = Image.new("L", eye.size)
        ImageDraw.Draw(eye_mask).ellipse((2, 2, 33, 23), fill=255)
        result.paste(gaze, box[:2], eye_mask.filter(ImageFilter.GaussianBlur(2)))
    translated = result.transform(result.size, Image.Transform.AFFINE,
                                  (1, 0, -8, 0, 1, 0), Image.Resampling.BICUBIC)
    feature_mask = Image.new("L", result.size)
    ImageDraw.Draw(feature_mask).ellipse((52, 26, 195, 153), fill=255)
    feature_mask = feature_mask.filter(ImageFilter.GaussianBlur(8))
    result = Image.composite(translated, result, feature_mask)
    for cx, cy in ((108, 70), (162, 70)):
        box = (cx - 18, cy - 13, cx + 18, cy + 13)
        eye = result.crop(box)
        lowered = eye.transform(eye.size, Image.Transform.AFFINE,
                                (1, 0, 0, 0, 1, -5), Image.Resampling.BICUBIC)
        eye_mask = Image.new("L", eye.size)
        ImageDraw.Draw(eye_mask).ellipse((5, 5, 30, 21), fill=255)
        result.paste(lowered, box[:2], eye_mask.filter(ImageFilter.GaussianBlur(2)))
    return result


def turn_tree_face(base):
    result = base.copy()
    result.paste(turned_face_patch(base.crop(FACE_BOX)), FACE_BOX[:2])
    return result


def remove_frozen_bird(base, forest_plate):
    result = base.copy()
    patch = forest_plate.crop(FROZEN_BIRD_BOX)
    mask = Image.new("L", patch.size)
    ImageDraw.Draw(mask).rectangle((3, 3, patch.width - 4, patch.height - 4), fill=255)
    result.paste(patch, FROZEN_BIRD_BOX[:2], mask.filter(ImageFilter.GaussianBlur(1)))
    return result


def breeze_frame(patch, mask, seconds, phase):
    width, height = patch.size
    mesh = []
    for y in range(0, height, 10):
        for x in range(0, width, 10):
            x2, y2 = min(x + 10, width), min(y + 10, height)

            def source(px, py):
                dx = 0.8 * (math.sin(seconds * math.tau / 6 + py / 70 + phase)
                            - math.sin(py / 70 + phase))
                dy = 0.35 * (math.sin(seconds * math.tau / 7 + px / 90 + phase)
                             - math.sin(px / 90 + phase))
                return px + dx, py + dy

            mesh.append(((x, y, x2, y2), (*source(x, y), *source(x, y2),
                                          *source(x2, y2), *source(x2, y))))
    frame = patch.transform(patch.size, Image.Transform.MESH, mesh,
                            Image.Resampling.BICUBIC)
    frame.putalpha(mask)
    return frame


def create_breeze_video(path, log, base, box, total_frames, phase, start_seconds=0):
    """Flutter small leaf clusters, keeping trunks, characters and insets fixed."""
    patch = base.crop(box).convert("RGBA")
    width, height = patch.size
    mask = Image.new("L", patch.size)
    ImageDraw.Draw(mask).ellipse((15, 15, width - 15, height - 15), fill=175)
    red, green, blue, _ = patch.split()
    leaf_mask = ImageChops.subtract(ImageChops.lighter(red, green), blue)
    leaf_mask = leaf_mask.point(lambda value: min(255, max(0, (value - 15) * 5)))
    mask = ImageChops.multiply(mask.filter(ImageFilter.GaussianBlur(14)), leaf_mask)
    mask = mask.filter(ImageFilter.GaussianBlur(1))
    command = ["ffmpeg", "-hide_banner", "-nostdin", "-n", "-f", "rawvideo",
               "-pixel_format", "rgba", "-video_size", f"{width}x{height}", "-framerate", str(FPS),
               "-i", "pipe:0", "-an", "-c:v", "qtrle", "-pix_fmt", "argb", str(path)]
    with log.open("w", encoding="utf-8") as file:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=file, stderr=subprocess.STDOUT)
        try:
            for frame in range(total_frames):
                process.stdin.write(breeze_frame(
                    patch, mask, start_seconds + frame / FPS, phase).tobytes())
            process.stdin.close()
        except BaseException:
            process.stdin.close()
            process.wait()
            raise
        if process.wait():
            raise RuntimeError(f"Breeze animation encoding failed; see {log}")


def create_nature_video(path, log, base, total_frames, start_seconds=0):
    """Animate only the waterfall patch and small birds above the distant mountains."""
    water = base.crop(WATER_BOX).convert("RGBA")
    width, height = water.size
    mask = Image.new("L", (width, height))
    draw = ImageDraw.Draw(mask)
    draw.ellipse((9, 8, width - 9, height - 8), fill=130)
    mask = mask.filter(ImageFilter.GaussianBlur(12))
    # Only small overlays are sent to the encoder rather than full-size frames.
    canvas_size = (650, 800)
    command = ["ffmpeg", "-hide_banner", "-nostdin", "-n", "-f", "rawvideo",
               "-pixel_format", "rgba", "-video_size", "650x800", "-framerate", str(FPS),
               "-i", "pipe:0", "-an", "-c:v", "qtrle", "-pix_fmt", "argb", str(path)]
    with log.open("w", encoding="utf-8") as file:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=file, stderr=subprocess.STDOUT)
        try:
            for frame in range(total_frames):
                seconds = start_seconds + frame / FPS
                canvas = Image.new("RGBA", canvas_size)
                mesh = []
                for y in range(0, height, 5):
                    for x in range(0, width, 5):
                        x2, y2 = min(x + 5, width), min(y + 5, height)

                        def sy(px, py):
                            return py + 2.8 * (math.sin(seconds * 3.2 - py * 0.12 + px * 0.035)
                                               - math.sin(-py * 0.12 + px * 0.035))

                        mesh.append(((x, y, x2, y2), (x, sy(x, y), x, sy(x, y2),
                                                      x2, sy(x2, y2), x2, sy(x2, y))))
                ripple = water.transform((width, height), Image.Transform.MESH, mesh,
                                         Image.Resampling.BICUBIC)
                ripple.putalpha(mask)
                canvas.alpha_composite(ripple, (90, 665))
                draw = ImageDraw.Draw(canvas)
                for offset, speed, height_offset in ((0, 27, 0), (150, 23, 23), (300, 30, -12)):
                    x = (seconds * speed + offset) % 760 - 55
                    y = 155 + height_offset + 8 * math.sin(seconds * 0.8 + offset)
                    wing = 7 * math.sin(seconds * 7 + offset)
                    color = (27, 36, 36, round(190 * min(max(seconds - OPENING_FRAMES / FPS, 0), 1)))
                    draw.line([(x - 13, y + wing), (x - 6, y - 2), (x, y),
                               (x + 6, y - 2), (x + 13, y + wing)], fill=color, width=2)
                elapsed = seconds - OPENING_FRAMES / FPS
                if elapsed >= 0:
                    x = 120 + elapsed * 27
                    y = 83 + 8 * math.sin(elapsed * 0.8)
                    wing = 5 * math.sin(elapsed * 7)
                    draw.line([(x - 9, y + wing), (x - 4, y - 2), (x, y),
                               (x + 4, y - 2), (x + 9, y + wing)],
                              fill=(27, 36, 36, 230), width=2)
                process.stdin.write(canvas.tobytes())
            process.stdin.close()
        except BaseException:
            process.stdin.close()
            process.wait()
            raise
        if process.wait():
            raise RuntimeError(f"Nature animation encoding failed; see {log}")


def mouth_variants(image, center, intensity=0.65):
    """Create distinct feathered mouth shapes for Rhubarb's viseme cues."""
    width, height = 180, 110
    left, top = center[0] - width // 2, center[1] - height // 2
    patch = image.crop((left, top, left + width, top + height))
    mask = Image.new("L", (width, height))
    draw = ImageDraw.Draw(mask)
    draw.ellipse((25, 20, width - 25, height - 20), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(10))
    variants = {"X": Image.new("RGBA", (width, height))}
    shapes = {"A": (-0.62, 0.0), "B": (-0.32, 0.04), "C": (0.25, 0.0),
              "D": (1.05, 0.0), "E": (0.68, -0.18), "F": (0.25, -0.35),
              "G": (-0.2, 0.0), "H": (0.5, 0.0)}
    for shape, (strength, width_change) in shapes.items():
        strength *= intensity
        width_change *= intensity
        mesh = []
        # A smooth local vertical stretch keeps the bark outside the mouth fixed.
        for y in range(0, height, 5):
            for x in range(0, width, 5):
                x2, y2 = min(x + 5, width), min(y + 5, height)

                def source_y(px, py):
                    dx = (px - width / 2) / 55
                    dy = (py - height / 2) / 30
                    influence = math.exp(-1.5 * (dx * dx + dy * dy))
                    return height / 2 + (py - height / 2) / (1 + strength * 1.4 * influence)

                def source_x(px, py):
                    influence = math.exp(-1.5 * (((px - width / 2) / 55) ** 2
                                                 + ((py - height / 2) / 30) ** 2))
                    return width / 2 + (px - width / 2) / (1 + width_change * influence)

                mesh.append(((x, y, x2, y2),
                             (source_x(x, y), source_y(x, y), source_x(x, y2), source_y(x, y2),
                              source_x(x2, y2), source_y(x2, y2), source_x(x2, y), source_y(x2, y))))
        warped = patch.transform((width, height), Image.Transform.MESH, mesh,
                                 Image.Resampling.BICUBIC).convert("RGBA")
        warped.putalpha(mask)
        variants[shape] = warped
    return variants, (left, top)


def speech_cues(lines, executable, output, cached=None):
    result = []
    for index, line in enumerate(lines):
        if line["speaker"] != "Tree":
            continue
        transcript = output / f"{index:02d}.txt"
        target = output / f"{index:02d}.json"
        transcript.write_text(line["text"], encoding="utf-8")
        if cached is not None:
            source = cached / target.name
            alignment = json.loads(source.read_text(encoding="utf-8"))
            digest = hashlib.sha256(Path(line["file"]).read_bytes()).hexdigest()
            if (alignment.get("source_audio_sha256") != digest
                    or (cached / transcript.name).read_text(encoding="utf-8") != line["text"]):
                raise ValueError(f"Cached lip-sync does not match the audio/transcript: {source}")
            shutil.copy2(source, target)
        else:
            subprocess.run([str(executable), "-q", "--threads", "2", "-f", "json",
                            "-d", str(transcript), "-o", str(target), line["file"]], check=True)
        cues = json.loads(target.read_text(encoding="utf-8"))["mouthCues"]
        if not cues or not any(cue["value"] != "X" for cue in cues):
            raise ValueError(f"Lip-sync produced no speech cues for {line['file']}")
        result.append((line["start"], line["duration"], cues))
    return result


def speech_shape(timestamp, cues):
    for start, duration, entries in cues:
        if start <= timestamp < start + duration:
            relative = timestamp - start
            return next((cue["value"] for cue in entries
                         if cue["start"] <= relative < cue["end"]), "X")
    return "X"


def make_opening_face_video(path, log, opening, base, cues):
    """Keep the original reveal, with the same face direction as the continuation."""
    left, top, right, bottom = FACE_BOX
    size = (right - left, bottom - top)
    variants, position = mouth_variants(base, MOUTH_CENTER, intensity=0.95)
    resting = base.crop(FACE_BOX).convert("RGBA")
    poses = {}
    for shape, mouth in variants.items():
        pose = resting.copy()
        pose.alpha_composite(mouth, (position[0] - left, position[1] - top))
        poses[shape] = pose.convert("RGB").tobytes()
    decoder_command = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(opening),
                       "-vf", f"crop={size[0]}:{size[1]}:{left}:{top}",
                       "-frames:v", str(OPENING_FRAMES), "-f", "rawvideo",
                       "-pix_fmt", "rgb24", "pipe:1"]
    encoder_command = ["ffmpeg", "-hide_banner", "-nostdin", "-n", "-f", "rawvideo",
                       "-pixel_format", "rgb24", "-video_size", f"{size[0]}x{size[1]}",
                       "-framerate", str(FPS), "-i", "pipe:0", "-an",
                       "-c:v", "qtrle", str(path)]
    with log.open("w", encoding="utf-8") as file:
        decoder = subprocess.Popen(decoder_command, stdout=subprocess.PIPE, stderr=file)
        encoder = subprocess.Popen(encoder_command, stdin=subprocess.PIPE, stdout=file, stderr=file)
        try:
            for frame in range(OPENING_FRAMES):
                pixels = decoder.stdout.read(size[0] * size[1] * 3)
                if len(pixels) != size[0] * size[1] * 3:
                    raise ValueError(f"Incomplete opening frame {frame}; see {log}")
                timestamp = (frame + 0.5) / FPS
                if timestamp >= 12:
                    pixels = poses[speech_shape(timestamp, cues)]
                elif timestamp >= 279 / FPS:
                    pixels = turned_face_patch(Image.frombytes("RGB", size, pixels)).tobytes()
                encoder.stdin.write(pixels)
        finally:
            decoder.stdout.close()
            encoder.stdin.close()
            decoder_status, encoder_status = decoder.wait(), encoder.wait()
        if decoder_status or encoder_status:
            raise RuntimeError(f"Opening face encoding failed; see {log}")


def make_mouth_video(path, log, variants, scene_start, scene_frames, cues):
    command = ["ffmpeg", "-hide_banner", "-nostdin", "-n", "-f", "rawvideo",
               "-pixel_format", "rgba", "-video_size", "180x110", "-framerate", str(FPS),
               "-i", "pipe:0", "-an", "-c:v", "qtrle", "-pix_fmt", "argb", str(path)]
    with log.open("w", encoding="utf-8") as file:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=file, stderr=subprocess.STDOUT)
        try:
            poses = {name: image.tobytes() for name, image in variants.items()}
            for frame in range(scene_frames):
                timestamp = scene_start + CONTINUATION_TRIM + (frame + .5) / FPS
                shape = speech_shape(timestamp, cues)
                process.stdin.write(poses[shape])
            process.stdin.close()
        except BaseException:
            process.stdin.close()
            process.wait()
            raise
        if process.wait():
            raise RuntimeError(f"Mouth video encoding failed; see {log}")


def srt_time(seconds):
    millis = round(seconds * 1000)
    hours, millis = divmod(millis, 3600000)
    minutes, millis = divmod(millis, 60000)
    seconds, millis = divmod(millis, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--opening", type=Path, default=OPENING)
    parser.add_argument("--continuation", type=Path, default=CONTINUATION)
    parser.add_argument("--artwork", type=Path, default=ARTWORK)
    parser.add_argument("--rhubarb", type=Path, default=RHUBARB)
    parser.add_argument("--realign", action="store_true",
                        help="Regenerate cached lip-sync with --rhubarb after editing dialogue.")
    parser.add_argument("--output", type=Path,
                        default=(PROJECT / "renders/forest-brothers-lowered-eyes-v9" if PACKAGED else
                                 ROOT / "outputs/forest-brothers-complete-story"))
    args = parser.parse_args()
    continuation_audio = args.continuation / "mix.m4a"
    if not continuation_audio.is_file():
        continuation_audio = args.continuation / "video.mp4"
    cue_root = None if args.realign else CUE_ROOT
    paths = [args.opening, continuation_audio, args.continuation / "manifest.json",
             FONT, FOREST_PLATE, GREETING_AUDIO]
    if cue_root is None:
        paths.append(args.rhubarb)
    paths.extend(args.artwork / spec[0] for spec in IMAGE_SPECS)
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
    for command in ("ffmpeg", "ffprobe"):
        if not shutil.which(command):
            raise FileNotFoundError(command)
    data = json.loads((args.continuation / "manifest.json").read_text())
    for line in data["dialogue"]:
        audio = Path(line["file"])
        line["file"] = str(audio if audio.is_absolute() else args.continuation.resolve() / audio)
        if not Path(line["file"]).is_file():
            raise FileNotFoundError(line["file"])
    if data["fps"] != FPS:
        raise ValueError("Continuation must be 24 fps.")
    continuation_frames = data["frames"] - round(CONTINUATION_TRIM * FPS)
    continuation_duration = continuation_frames / FPS
    if continuation_duration <= SCENE_STARTS[-1]:
        raise ValueError("Continuation does not cover all shots.")
    total_frames = OPENING_FRAMES + continuation_frames
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    for name in ("images", "mouth", "logs", "visemes"):
        (output / name).mkdir()
    samples, errors = [], []
    stop = threading.Event()
    thread = threading.Thread(target=gpu_monitor, args=(stop, samples, errors))
    thread.start()
    try:
        final_frame = output / "images" / "opening-last-frame.png"
        run(["ffmpeg", "-hide_banner", "-nostdin", "-n", "-i", str(args.opening),
             "-vf", f"select=eq(n\\,{OPENING_FRAMES - 1})", "-vsync", "0",
             "-frames:v", "1", str(final_frame)], output / "logs" / "extract-opening.log")
        prepare_image(final_frame, output / "images" / "approved-final-frame.png",
                      [("VIAAN", (914, 785)), ("YUVAAN", (1066, 860))], (0, 0))
        forest_plate = Image.open(FOREST_PLATE).convert("RGB")
        original_base = Image.open(output / "images" / "approved-final-frame.png").convert("RGB")
        if forest_plate.size != original_base.size:
            raise ValueError("Forest plate must match the opening frame dimensions.")
        original_base = remove_frozen_bird(original_base, forest_plate)
        base = turn_tree_face(original_base)
        base.save(output / "images" / "approved-final-frame.png")
        image_paths, centers, source_sizes = [], [], []
        for index, (filename, _, _) in enumerate(IMAGE_SPECS):
            source = args.artwork / filename
            with Image.open(source) as source_image:
                source_sizes.append(source_image.size)
            target = output / "images" / f"scene-{index}.png"
            if INSET_CROPS[index] is None:
                base.save(target)
            else:
                reacted = tilt_boys(base, forest_plate, (0, 0, 9, 32)[index])
                inset_scene(reacted, source, INSET_CROPS[index], target, INSET_POSITIONS[index])
            centers.append(MOUTH_CENTER)
            image_paths.append(target)
        all_insets = output / "images" / "scene-4.png"
        image = Image.open(image_paths[3]).convert("RGB")
        for index in (1, 2):
            inset_scene(image, args.artwork / IMAGE_SPECS[index][0],
                        INSET_CROPS[index], all_insets, INSET_POSITIONS[index])
            image = Image.open(all_insets).convert("RGB")
        no_insets = output / "images" / "scene-5.png"
        base.save(no_insets)
        image_paths.extend([all_insets, no_insets])
        centers.extend([MOUTH_CENTER, MOUTH_CENTER])
        cues = speech_cues(data["dialogue"], args.rhubarb, output / "visemes",
                           cue_root / "continuation" if cue_root else None)
        greeting = {"speaker": "Tree", "start": 12, "duration": 3.7473333333333336,
                    "text": "Hello, little friends! I'm your forest friend, the tree.",
                    "file": str(GREETING_AUDIO)}
        greeting_cues = speech_cues([greeting], args.rhubarb, output / "visemes",
                                    cue_root / "greeting" if cue_root else None)
        make_opening_face_video(output / "mouth" / "opening-face.mov",
                                output / "logs" / "opening-face.log", args.opening,
                                base, greeting_cues)
        starts = [round(start * FPS) for start in SCENE_STARTS]
        scene_frames = [
            starts[index + 1] - starts[index] + round(FADE * FPS)
            if index < len(starts) - 1 else continuation_frames - starts[index]
            for index in range(len(starts))
        ]
        overlay_positions = []
        for index, (image_path, center, frames) in enumerate(zip(image_paths, centers, scene_frames, strict=True)):
            variants, pos = mouth_variants(Image.open(image_path).convert("RGB"), center)
            overlay_positions.append(pos)
            make_mouth_video(output / "mouth" / f"scene-{index}.mov",
                             output / "logs" / f"mouth-{index}.log",
                             variants, SCENE_STARTS[index], frames, cues)
        create_nature_video(output / "mouth" / "nature.mov",
                            output / "logs" / "nature.log", original_base, total_frames)
        for index, box in enumerate(BREEZE_BOXES):
            create_breeze_video(output / "mouth" / f"breeze-{index}.mov",
                                output / "logs" / f"breeze-{index}.log",
                                original_base, box, total_frames, index * 1.7)

        subtitles = [
            {"speaker": "Yuvaan", "text": "Anna, who gives food to the trees in the forest?",
             "start": 6, "duration": 3.2175833333333332},
            {"speaker": "Tree", "text": "Hello, little friends! I'm your forest friend, the tree.",
             "start": 12, "duration": 3.7473333333333336},
        ]
        subtitles.extend({**line, "start": line["start"] + OPENING_FRAMES / FPS - CONTINUATION_TRIM}
                         for line in data["dialogue"])
        for line in subtitles:
            line["text"] = line["text"].replace(
                "Leaves, trunk and roots!", "Leaves, trunk, and roots!")
        subtitle_path = output / "dialogue.srt"
        subtitle_path.write_text("\n".join(
            f"{index}\n{srt_time(line['start'])} --> {srt_time(line['start'] + line['duration'])}\n"
            f"{line['speaker']}: {line['text']}\n"
            for index, line in enumerate(subtitles, 1)
        ), encoding="utf-8")

        command = ["ffmpeg", "-hide_banner", "-nostdin", "-n", "-filter_complex_threads", "2",
                   "-i", str(args.opening),
                   "-loop", "1", "-framerate", str(FPS), "-t", "2",
                   "-i", str(output / "images" / "approved-final-frame.png")]
        for image, frames in zip(image_paths, scene_frames, strict=True):
            command += ["-loop", "1", "-framerate", str(FPS), "-t", str(frames / FPS), "-i", str(image)]
        scene_count = len(image_paths)
        for index in range(scene_count):
            command += ["-i", str(output / "mouth" / f"scene-{index}.mov")]
        audio_input = 2 + scene_count * 2
        nature_input = audio_input + 1
        face_input = audio_input + 2
        command += ["-i", str(continuation_audio)]
        command += ["-i", str(output / "mouth" / "nature.mov")]
        command += ["-i", str(output / "mouth" / "opening-face.mov")]
        for index in range(len(BREEZE_BOXES)):
            command += ["-i", str(output / "mouth" / f"breeze-{index}.mov")]
        # Names follow the backs after the entrance; they remain hidden until visible.
        progress = "clip((t-6)/5,0,1)"
        elder_x, elder_y = f"934-20*{progress}", f"850-65*{progress}"
        young_x, young_y = f"1116-50*{progress}", f"930-70*{progress}"
        common = f"fontfile='{FONT}':fontcolor=0xfff5d8:fontsize=16:borderw=1:bordercolor=0x3a2a19"
        filters = [
            f"[0:v]trim=end_frame={OPENING_FRAMES},setpts=PTS-STARTPTS[opening-original]",
            f"[opening-original][{face_input}:v]overlay={FACE_BOX[0]}:{FACE_BOX[1]}:"
            "shortest=1,"
            f"drawtext={common}:text=VIAAN:x='{elder_x}-text_w/2':y='{elder_y}-text_h/2':"
            "enable='gte(t,5.5)',"
            f"drawtext={common}:text=YUVAAN:x='{young_x}-text_w/2':y='{young_y}-text_h/2':"
            "enable='gte(t,5.5)',settb=AVTB,setpts=PTS-STARTPTS[opening]",
            "[1:v]format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[hold]",
        ]
        for index, (x, y) in enumerate(overlay_positions):
            filters.append(f"[{index + 2}:v][{index + 2 + scene_count}:v]overlay={x}:{y}:"
                           f"shortest=1:format=auto,format=yuv420p,settb=AVTB,"
                           f"setpts=PTS-STARTPTS[scene{index}]")
        current = "[hold]"
        for index, start in enumerate(SCENE_STARTS):
            label = f"[xf{index}]"
            filters.append(f"{current}[scene{index}]xfade=transition=fade:duration={FADE}:"
                           f"offset={start}{label}")
            current = label
        filters.append(f"[opening]{current}concat=n=2:v=1:a=0[whole-base]")
        filters.append(f"[whole-base][{nature_input}:v]overlay=1100:0:shortest=1:format=auto,"
                       "format=yuv420p[nature]")
        current = "[nature]"
        for index, (left, top, _, _) in enumerate(BREEZE_BOXES):
            label = "[whole]" if index == len(BREEZE_BOXES) - 1 else f"[breeze{index}]"
            filters.append(f"{current}[{face_input + 1 + index}:v]overlay={left}:{top}:"
                           f"shortest=1:format=auto,format=yuv420p{label}")
            current = label
        escaped = str(subtitle_path).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
        filters.append(f"[whole]subtitles='{escaped}':force_style='FontName=DejaVu Sans,"
                       f"FontSize=17,Outline=1,Shadow=1,Alignment=2,MarginV=20':"
                       f"fontsdir='{FONT.parent}'[video]")
        filters.append(f"[0:a]atrim=end={OPENING_FRAMES / FPS},aresample=48000,"
                       "aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a0]")
        filters.append(f"[{audio_input}:a]atrim=start={CONTINUATION_TRIM},aresample=48000,"
                       "aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a1]")
        filters.append("[a0][a1]concat=n=2:v=0:a=1[audio]")
        command += ["-filter_complex", ";".join(filters), "-map", "[video]", "-map", "[audio]",
                    "-frames:v", str(total_frames), "-c:v", "libx264", "-preset", "medium",
                    "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(output / "video.mp4")]
        run(command, output / "logs" / "render.log")
        result = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_streams",
                                 "-show_format", "-of", "json", str(output / "video.mp4")],
                                capture_output=True, text=True, check=True)
        probe = json.loads(result.stdout)
        video = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
        audio = next(stream for stream in probe["streams"] if stream["codec_type"] == "audio")
        if (int(video["nb_read_frames"]) != total_frames or video["width"] != 1920
                or video["height"] != 1080 or audio["sample_rate"] != "48000"
                or abs(float(audio["duration"]) - total_frames / FPS) > 0.05):
            raise ValueError("Output duration, frames, resolution or audio verification failed.")
        (output / "manifest.json").write_text(json.dumps({
            "status": "complete", "opening": str(args.opening),
            "continuation_audio": str(continuation_audio),
            "fps": FPS, "frames": total_frames, "duration_seconds": total_frames / FPS,
            "artwork": [str(args.artwork / spec[0]) for spec in IMAGE_SPECS],
            "source_image_sizes": source_sizes, "scene_start_seconds": SCENE_STARTS,
            "tree_mouth_centers": centers, "subtitles": subtitles,
            "continuity": "Approved final frame remains the background throughout the continuation; insets are cropped from supplied images.",
            "nature_animation": "Procedural localized waterfall motion throughout and distant animated bird silhouettes in the continuation.",
            "lip_sync": "Rhubarb speech recognition mouth cues drive stylized tree-mouth deformations; not a neural talking-face model.",
            "revision": {"greeting_viseme_intensity": 0.95, "continuation_viseme_intensity": 0.65,
                         "roots_head_tilt_degrees": 32,
                         "all_insets_start_seconds": OPENING_FRAMES / FPS + SCENE_STARTS[4],
                         "insets_remove_seconds": OPENING_FRAMES / FPS + SCENE_STARTS[5],
                         "face_direction": "Restored v5 shaping; feathered rigid face translation 8 pixels screen right and eye translation 5 pixels down (2 pixels lower than v8), without extra trunk warping.",
                         "breeze": {"regions": BREEZE_BOXES, "horizontal_amplitude_pixels": 0.8,
                                    "vertical_amplitude_pixels": 0.35},
                         "frozen_bird": "Replaced with a moving bird after the opening."},
            "voice_notice": "Synthetic preview voices.",
            "probe": probe,
        }, indent=2) + "\n", encoding="utf-8")
    finally:
        stop.set()
        thread.join()
        (output / "gpu-memory.json").write_text(json.dumps({
            "notice": "Device-wide samples include other processes and baseline, not just this render.",
            "samples": samples, "errors": errors,
            "peak_used_mib": max((sample["used_mib"] for sample in samples), default=None),
        }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
