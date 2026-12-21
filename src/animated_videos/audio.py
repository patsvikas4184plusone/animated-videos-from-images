"""Validate supplied performances and mix them at script-defined times."""

import math

from .config import asset_path
from .encoding import probe
from .prerequisites import run_logged


def validate_audio(root, tracks, ffprobe):
    for track in tracks:
        path = asset_path(root, track["file"])
        report = probe(path, ffprobe)
        streams = [stream for stream in report["streams"] if stream["codec_type"] == "audio"]
        if len(streams) != 1:
            raise ValueError(f"{path}: expected exactly one audio stream.")
        duration_value = streams[0].get("duration", report.get("format", {}).get("duration"))
        if duration_value is None:
            raise ValueError(f"{path}: cannot determine audio duration.")
        duration = float(duration_value)
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError(f"{path}: audio is empty.")
        if not track["loop"] and duration > track["duration_seconds"] + 0.001:
            raise ValueError(
                f"{track['id']}: supplied audio is {duration:.3f}s but its slot is "
                f"{track['duration_seconds']}s; edit the audio or script. It will not be clipped."
            )


def mix_audio(root, data, run_dir, ffmpeg):
    duration = data["output"]["duration_seconds"]
    command = [
        ffmpeg, "-hide_banner", "-nostdin", "-n",
        "-f", "lavfi", "-t", str(duration), "-i", "anullsrc=r=48000:cl=stereo",
    ]
    filters = []
    labels = ["[0:a]"]
    for index, track in enumerate(data["audio_tracks"], 1):
        if track["loop"]:
            command += ["-stream_loop", "-1"]
        command += ["-i", str(asset_path(root, track["file"]))]
        # Sample-based delays preserve sub-millisecond positions on the 48 kHz mix.
        delay = round(track["start_seconds"] * 48000)
        label = f"a{index}"
        filters.append(
            f"[{index}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"atrim=duration={track['duration_seconds']},asetpts=PTS-STARTPTS,"
            f"volume={track['gain_db']}dB,adelay={delay}S:all=1[{label}]"
        )
        labels.append(f"[{label}]")
    filters.append(
        "".join(labels) + f"amix=inputs={len(labels)}:duration=first:normalize=0,"
        "alimiter=limit=0.95:level=0:latency=1[out]"
    )
    target = run_dir / "mixed-audio.wav"
    command += [
        "-filter_complex", ";".join(filters), "-map", "[out]", "-t", str(duration),
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(target),
    ]
    run_logged(command, run_dir / "audio.log")
    return target
