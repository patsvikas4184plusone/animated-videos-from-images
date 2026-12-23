"""Export the corrected-face master with widely supported H.264 High video."""

import argparse
import json
import subprocess
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]


def probe(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)["streams"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=PROJECT / "delivery/video.mp4")
    parser.add_argument("--output", type=Path,
                        default=PROJECT / "delivery/video-compatible.mp4")
    args = parser.parse_args()
    source = args.source.resolve()
    output = args.output.resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    if output.exists():
        raise FileExistsError(output)
    original = next(stream for stream in probe(source) if stream["codec_type"] == "video")
    subprocess.run([
        "ffmpeg", "-hide_banner", "-nostdin", "-n", "-i", str(source),
        "-map", "0:v:0", "-map", "0:a:0", "-c:v", "libx264",
        "-profile:v", "high", "-level:v", "4.0", "-pix_fmt", "yuv420p",
        "-preset", "medium", "-crf", "18", "-c:a", "copy",
        "-movflags", "+faststart", str(output),
    ], check=True)
    streams = probe(output)
    video = next(stream for stream in streams if stream["codec_type"] == "video")
    audio = next(stream for stream in streams if stream["codec_type"] == "audio")
    if (video["profile"] != "High" or video["pix_fmt"] != "yuv420p"
            or video["codec_name"] != "h264" or audio["codec_name"] != "aac"
            or video["nb_frames"] != original["nb_frames"]
            or video["width"] != original["width"] or video["height"] != original["height"]
            or video["r_frame_rate"] != original["r_frame_rate"]):
        raise ValueError("Compatible export verification failed")


if __name__ == "__main__":
    main()
