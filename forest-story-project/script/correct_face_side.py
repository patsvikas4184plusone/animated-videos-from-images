"""Restore natural screen-left cheek bark without changing the rest of V10."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

import create_complete_forest_story as story


PROJECT = Path(__file__).resolve().parents[1]
BOX = (478, 440, 558, 618)


def correction_mask():
    mask = Image.new("L", (BOX[2] - BOX[0], BOX[3] - BOX[1]))
    ImageDraw.Draw(mask).polygon(
        [(9, 12), (49, 12), (62, 34), (62, 65), (59, 80),
         (67, 100), (61, 130), (53, 161), (9, 166)], fill=255)
    return mask.filter(ImageFilter.GaussianBlur(4))


def sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path,
                        default=PROJECT / "renders/forest-brothers-two-scenes-v10-final")
    parser.add_argument("--output", type=Path,
                        default=PROJECT / "renders/forest-brothers-face-side-v11")
    parser.add_argument("--clean-image", type=Path,
                        default=PROJECT / "renders/forest-brothers-lowered-eyes-v9/"
                        "images/opening-last-frame.png")
    args = parser.parse_args()
    source = args.source.resolve()
    output = args.output.resolve()
    original = source / "video.mp4"
    clean_image = args.clean_image.resolve()
    opening = PROJECT / "inputs/opening.mp4"
    for path in (original, clean_image, opening, source / "manifest.json"):
        if not path.is_file():
            raise FileNotFoundError(path)
    source_hash = sha256(original)
    metadata = json.loads((source / "manifest.json").read_text())
    frames = metadata["frames"]
    output.mkdir(parents=True, exist_ok=False)
    (output / "logs").mkdir()
    mask = correction_mask()
    mask.save(output / "correction-mask.png")
    clean = Image.open(clean_image).convert("RGBA").crop(BOX)
    clean.putalpha(mask)
    clean.save(output / "natural-cheek.png")
    width, height = mask.size
    # Original opening carries the exact gradual face reveal; do not reveal early.
    with (output / "logs/patch.log").open("w") as log:
        decoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-nostdin", "-i", str(opening),
             "-vf", f"crop={width}:{height}:{BOX[0]}:{BOX[1]}",
             "-frames:v", str(story.OPENING_FRAMES), "-f", "rawvideo",
             "-pix_fmt", "rgb24", "pipe:1"], stdout=subprocess.PIPE, stderr=log)
        encoder = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo",
             "-pixel_format", "rgba", "-video_size", f"{width}x{height}",
             "-framerate", str(story.FPS), "-i", "pipe:0",
             "-an", "-c:v", "qtrle", "-pix_fmt", "argb", str(output / "cheek.mov")],
            stdin=subprocess.PIPE, stdout=log, stderr=log)
        try:
            for frame in range(frames):
                if frame < story.OPENING_FRAMES:
                    pixels = decoder.stdout.read(width * height * 3)
                    if len(pixels) != width * height * 3:
                        raise ValueError(f"Incomplete original opening frame {frame}")
                    patch = Image.frombytes("RGB", mask.size, pixels).convert("RGBA")
                    patch.putalpha(mask if frame >= 278 else Image.new("L", mask.size))
                else:
                    patch = clean
                encoder.stdin.write(patch.tobytes())
        finally:
            decoder.stdout.close()
            encoder.stdin.close()
            decoder_status = decoder.wait()
            encoder_status = encoder.wait()
        if decoder_status or encoder_status:
            raise RuntimeError(f"Face correction failed; see {output / 'logs/patch.log'}")
    # Lossless encoding keeps decoded pixels outside the local overlay unchanged.
    story.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-n", "-filter_complex_threads", "2",
         "-i", str(original), "-i", str(output / "cheek.mov"),
         "-filter_complex",
         f"[0:v][1:v]overlay={BOX[0]}:{BOX[1]}:shortest=1:format=yuv420[video]",
         "-map", "[video]", "-map", "0:a", "-frames:v", str(frames),
         "-c:v", "libx264", "-preset", "medium", "-crf", "0", "-pix_fmt", "yuv420p",
         "-c:a", "copy", "-movflags", "+faststart", str(output / "video.mp4")],
        output / "logs/render.log")
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format",
         "-of", "json", str(output / "video.mp4")],
        capture_output=True, text=True, check=True)
    probe = json.loads(result.stdout)
    video = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
    if (int(video["nb_read_frames"]) != frames or video["width"] != 1920
            or video["height"] != 1080 or video["r_frame_rate"] != "24/1"):
        raise ValueError("Corrected video frame verification failed")
    if sha256(original) != source_hash:
        raise ValueError("Source video was modified")
    for name in ("dialogue.srt", "part2.srt"):
        path = source / name
        if path.is_file():
            (output / name).write_bytes(path.read_bytes())
    (output / "manifest.json").write_text(json.dumps({
        **metadata, "source": str(original), "source_sha256": source_hash,
        "correction": "Original natural screen-left cheek restored with a localized "
                      "feathered mask. Original reveal timing retained; eyes and mouth "
                      "excluded. Audio stream copied, all other video pixels preserved.",
        "correction_box": BOX, "probe": probe,
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
