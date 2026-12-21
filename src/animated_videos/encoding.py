"""Encode and verify delivery media using FFmpeg/FFprobe."""

import json
import math
import subprocess
from fractions import Fraction

from .prerequisites import run_logged


def probe(path, ffprobe, count_frames=False):
    command = [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json"]
    if count_frames:
        command.append("-count_frames")
    result = subprocess.run(command + [str(path)], capture_output=True, text=True, check=False)
    if result.returncode:
        raise ValueError(f"Cannot inspect {path}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def encode(run_dir, settings, ffmpeg, audio_path=None):
    target = run_dir / ("visual-preview.mp4" if audio_path is None else "video.mp4")
    command = [
        ffmpeg, "-hide_banner", "-nostdin", "-n",
        "-framerate", str(settings["fps"]), "-start_number", "1",
        "-i", str(run_dir / "frames" / "%06d.png"),
    ]
    if audio_path is not None:
        command += ["-i", str(audio_path)]
    command += ["-map", "0:v:0"]
    if audio_path is not None:
        command += ["-map", "1:a:0", "-c:a", "aac", "-b:a", "192k"]
    command += [
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(settings["fps"]),
        "-t", str(settings["duration_seconds"]), "-movflags", "+faststart", str(target),
    ]
    run_logged(command, run_dir / "encode.log")
    return target


def verify_video(path, settings, ffprobe, expect_audio):
    report = probe(path, ffprobe, count_frames=True)
    videos = [s for s in report["streams"] if s["codec_type"] == "video"]
    audios = [s for s in report["streams"] if s["codec_type"] == "audio"]
    if len(videos) != 1 or len(audios) != int(expect_audio):
        raise ValueError("Output has an unexpected number of video/audio streams.")
    video = videos[0]
    expected_frames = round(settings["duration_seconds"] * settings["fps"])
    if (
        video["width"] != settings["width"]
        or video["height"] != settings["height"]
        or Fraction(video["avg_frame_rate"]) != settings["fps"]
        or int(video.get("nb_read_frames", 0)) != expected_frames
        or video["codec_name"] != "h264"
    ):
        raise ValueError("Output dimensions, frame count, frame rate or codec do not match the script.")
    if not math.isclose(float(report["format"]["duration"]), settings["duration_seconds"],
                        abs_tol=1 / settings["fps"], rel_tol=0):
        raise ValueError("Output duration does not match the script.")
    if expect_audio:
        audio = audios[0]
        if (
            audio["codec_name"] != "aac"
            or audio["channels"] != 2
            or int(audio["sample_rate"]) != 48000
            or not math.isclose(float(audio["duration"]), settings["duration_seconds"],
                                abs_tol=1 / settings["fps"], rel_tol=0)
        ):
            raise ValueError("Output audio must be full-duration stereo AAC at 48 kHz.")
    return report
