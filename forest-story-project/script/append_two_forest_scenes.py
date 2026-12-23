"""Append two inset lessons to V9 without replacing or re-rendering its video frames."""

import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

import create_complete_forest_story as story


PROJECT = Path(__file__).resolve().parents[1]
SOURCE = PROJECT / "renders/forest-brothers-lowered-eyes-v9"
INPUTS = PROJECT / "inputs/part2"
ARTWORK = Path("/home/azureuser/code/poc/animated-images/forest-image-10-year-widescreen/"
               "assets-for-video-creation-part2")
MODEL = Path("/home/azureuser/code/poc/poc/caricature-to-speech/models/piper/"
             "en_US-lessac-medium.onnx")
SCENES = [
    {
        "title": "Sunlight and leaves",
        "image": "sunlight-and-leaves-diagram-concept.png",
        "text": "Let us start with sunlight! My leaves capture light energy. "
                "Think of them as tiny kitchens powered by the sun. "
                "Sunlight is not my food. Its energy helps my leaves make sugar.",
        "position": [650, 190],
    },
    {
        "title": "Water from roots",
        "image": "water-from-roots-diagram-concept.png",
        "text": "Next comes water! My roots absorb water from the soil. "
                "Tiny pathways carry it up my trunk and branches to my leaves. "
                "Now we have sunlight and water. Next, we will discover "
                "what else my leaf kitchen needs!",
        "position": [520, 650],
    },
]


def probe(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def subtitle_lines(scenes):
    """Estimate sentence slots inside each measured speech recording."""
    lines = []
    for scene in scenes:
        sentences = re.findall(r"[^.!?]+[.!?]?", scene["text"])
        sentences = [sentence.strip() for sentence in sentences if sentence.strip()]
        total = sum(len(sentence) for sentence in sentences)
        start = scene["start"]
        for sentence in sentences:
            duration = scene["duration"] * len(sentence) / total
            lines.append({"speaker": scene["speaker"], "text": sentence,
                          "start": start, "duration": duration})
            start += duration
    return lines


def write_subtitles(path, lines):
    path.write_text("\n".join(
        f"{index + 1}\n{story.srt_time(line['start'])} --> "
        f"{story.srt_time(line['start'] + line['duration'])}\n"
        f"{line['speaker']}: {line['text']}\n"
        for index, line in enumerate(lines)), encoding="utf-8")


def head_angle(seconds, scenes):
    leaf_start = scenes[0]["scene_start"] + .35
    roots_start = scenes[1]["scene_start"] + .35
    if seconds < leaf_start:
        return 12
    if seconds < roots_start:
        return round(12 * (1 - min((seconds - leaf_start) / .75, 1)))
    return round(32 * min((seconds - roots_start) / .75, 1))


def make_head_reactions(path, log, base, forest, scenes, frames):
    box = (870, 600, 1146, 810)
    poses = {degrees: story.tilt_boys(base, forest, degrees).crop(box).tobytes()
             for degrees in range(33)}
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo",
               "-pixel_format", "rgb24", "-video_size", "276x210", "-framerate", "24",
               "-i", "pipe:0", "-an", "-c:v", "libx264", "-crf", "0", str(path)]
    with log.open("w") as file:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=file, stderr=file)
        try:
            for frame in range(frames):
                seconds = frame / story.FPS
                degrees = head_angle(seconds, scenes)
                process.stdin.write(poses[degrees])
        finally:
            process.stdin.close()
            status = process.wait()
        if status:
            raise RuntimeError(f"Head reaction render failed: {log}")


def prepare(inputs, artwork, model, rhubarb):
    """Package local preview speech, alignment and isolated teaching diagrams."""
    for path in [model, Path(str(model) + ".json"), rhubarb,
                 *(artwork / scene["image"] for scene in SCENES)]:
        if not path.is_file():
            raise FileNotFoundError(path)
    inputs.mkdir(parents=True, exist_ok=False)
    for name in ("audio", "visemes", "images", "logs"):
        (inputs / name).mkdir()
    lines = []
    start = 0
    for index, scene in enumerate(SCENES):
        transcript = inputs / "visemes" / f"{index:02}.txt"
        transcript.write_text(scene["text"], encoding="utf-8")
        raw = inputs / "audio" / f"{index:02}-raw.wav"
        story.run([sys.executable, "-m", "piper", "-m", str(model),
                   "--length-scale", "1.1", "-i", str(transcript), "-f", str(raw)],
                  inputs / "logs" / f"speech-{index}.log")
        audio = inputs / "audio" / f"{index:02}-tree.wav"
        story.run(["ffmpeg", "-v", "error", "-nostdin", "-n", "-i", str(raw),
                   "-af", "aresample=48000", "-ac", "2", str(audio)],
                  inputs / "logs" / f"audio-{index}.log")
        duration = float(probe(audio)["format"]["duration"])
        frames = math.ceil((duration + 2.5) * story.FPS)
        line = {"speaker": "Tree", "text": scene["text"], "start": start + 1,
                "duration": duration, "file": str(audio.resolve())}
        alignment_dir = inputs / "visemes" / f"scene-{index}"
        alignment_dir.mkdir()
        story.speech_cues([line], rhubarb, alignment_dir)
        cue_path = alignment_dir / "00.json"
        alignment = json.loads(cue_path.read_text())
        alignment["source_audio_sha256"] = digest(audio)
        (inputs / "visemes" / f"{index:02}-cues.json").write_text(
            json.dumps(alignment, indent=2) + "\n", encoding="utf-8")
        with Image.open(artwork / scene["image"]) as source:
            width, height = source.size
            if index == 0:
                crop = source.crop((round(width * .60), round(height * .035),
                                    round(width * .88), round(height * .565)))
                diagram = ImageOps.fit(crop.convert("RGBA"), (330, 330),
                                       method=Image.Resampling.LANCZOS)
                mask = Image.new("L", diagram.size)
                ImageDraw.Draw(mask).ellipse((3, 3, 326, 326), fill=255)
                diagram.putalpha(mask.filter(ImageFilter.GaussianBlur(1)))
            else:
                crop = source.crop((round(width * .10), round(height * .565),
                                    round(width * .65), round(height * .99)))
                diagram = ImageOps.contain(crop.convert("RGBA"), (360, 210),
                                           method=Image.Resampling.LANCZOS)
            framed = Image.new("RGBA", (diagram.width + 12, diagram.height + 12))
            ImageDraw.Draw(framed).rounded_rectangle(
                (0, 0, framed.width - 1, framed.height - 1), radius=12,
                fill=(255, 252, 235, 255))
            framed.alpha_composite(diagram, (6, 6))
            framed.save(inputs / "images" / f"{index:02}.png")
        lines.append({**scene, **line, "file": f"audio/{audio.name}",
                      "frames": frames, "scene_start": start,
                      "audio_sha256": digest(audio)})
        start += frames / story.FPS
    (inputs / "manifest.json").write_text(json.dumps({
        "fps": story.FPS, "frames": round(start * story.FPS), "scenes": lines,
        "voice_notice": "Local Piper lessac synthetic preview; same model family as V9. "
                        "Historic continuation pitch settings are not retained; voice "
                        "timbre needs listening approval.",
    }, indent=2) + "\n", encoding="utf-8")


def render(source, inputs, output):
    original = source / "video.mp4"
    required = [original, source / "manifest.json", source / "dialogue.srt",
                source / "images/approved-final-frame.png",
                source / "images/opening-last-frame.png", inputs / "manifest.json",
                PROJECT / "opening-project/assets/audio/forest-ambience.wav",
                story.FOREST_PLATE, story.FONT]
    for path in required:
        if not path.is_file():
            raise FileNotFoundError(path)
    data = json.loads((inputs / "manifest.json").read_text())
    if data["fps"] != story.FPS or len(data["scenes"]) != 2:
        raise ValueError("Expected exactly two scenes at 24 fps.")
    original_data = json.loads((source / "manifest.json").read_text())
    original_frames = original_data["frames"]
    offset = original_frames / story.FPS
    frames = data["frames"]
    duration = frames / story.FPS
    original_hash = digest(original)
    output.mkdir(parents=True, exist_ok=False)
    for name in ("logs", "images", "mouth", "visemes"):
        (output / name).mkdir()
    base = Image.open(source / "images/approved-final-frame.png").convert("RGB")
    forest = Image.open(story.FOREST_PLATE).convert("RGB")
    nature_base = story.remove_frozen_bird(
        Image.open(source / "images/opening-last-frame.png").convert("RGB"), forest)
    # Include V9's last-frame nature/breeze pixels during the short seam blend.
    story.run(["ffmpeg", "-v", "error", "-nostdin", "-n", "-i", str(original),
               "-vf", f"select=eq(n\\,{original_frames - 1})", "-frames:v", "1",
               str(output / "images/seam.png")], output / "logs/seam.log")
    base.save(output / "images/base.png")
    cues = []
    for index, scene in enumerate(data["scenes"]):
        audio = inputs / scene["file"]
        transcript = inputs / "visemes" / f"{index:02}.txt"
        if transcript.read_text(encoding="utf-8").strip() != scene["text"]:
            raise ValueError(f"Transcript changed without realignment: {transcript}")
        if digest(audio) != scene["audio_sha256"]:
            raise ValueError(f"Speech audio changed without realignment: {audio}")
        alignment = json.loads((inputs / "visemes" / f"{index:02}-cues.json").read_text())
        if alignment["source_audio_sha256"] != digest(audio):
            raise ValueError(f"Lip-sync does not match {audio}")
        cues.append((scene["start"], scene["duration"], alignment["mouthCues"]))
    variants, mouth_position = story.mouth_variants(base, story.MOUTH_CENTER)
    # The existing helper adds CONTINUATION_TRIM; cancel it for this local timeline.
    story.make_mouth_video(output / "mouth/speech.mov", output / "logs/mouth.log",
                           variants, -story.CONTINUATION_TRIM, frames, cues)
    make_head_reactions(output / "mouth/heads.mp4", output / "logs/heads.log",
                        base, forest, data["scenes"], frames)
    story.create_nature_video(output / "mouth/nature.mov", output / "logs/nature.log",
                              nature_base, frames, start_seconds=offset)
    for index, box in enumerate(story.BREEZE_BOXES):
        story.create_breeze_video(output / "mouth" / f"breeze-{index}.mov",
                                  output / "logs" / f"breeze-{index}.log",
                                  nature_base, box, frames, index * 1.7,
                                  start_seconds=offset)
    local_lines = subtitle_lines(data["scenes"])
    write_subtitles(output / "part2.srt", local_lines)
    all_lines = original_data["subtitles"] + [
        {**line, "start": line["start"] + offset} for line in local_lines]
    write_subtitles(output / "dialogue.srt", all_lines)
    command = ["ffmpeg", "-hide_banner", "-nostdin", "-n",
               "-filter_complex_threads", "2", "-loop", "1", "-framerate", "24",
               "-i", str(output / "images/base.png"),
               "-i", str(output / "mouth/speech.mov"),
               "-i", str(output / "mouth/nature.mov")]
    for index in range(2):
        command += ["-i", str(output / "mouth" / f"breeze-{index}.mov")]
    for index in range(2):
        command += ["-loop", "1", "-framerate", "24", "-i",
                    str(inputs / "images" / f"{index:02}.png")]
    command += ["-loop", "1", "-framerate", "24", "-i", str(output / "images/seam.png"),
                "-i", str(output / "mouth/heads.mp4")]
    filters = [f"[0:v][1:v]overlay={mouth_position[0]}:{mouth_position[1]}:"
               "shortest=1[face]",
               "[face][8:v]overlay=870:600:shortest=1[heads]",
               "[heads][2:v]overlay=1100:0:shortest=1[nature]"]
    current = "nature"
    for index, box in enumerate(story.BREEZE_BOXES):
        label = f"breeze{index}"
        filters.append(f"[{current}][{index + 3}:v]overlay={box[0]}:{box[1]}:"
                       f"shortest=1[{label}]")
        current = label
    for index, scene in enumerate(data["scenes"]):
        start = scene["scene_start"]
        end = start + scene["frames"] / story.FPS
        filters.append(f"[{index + 5}:v]format=rgba,"
                       f"fade=t=in:st={start}:d=0.75:alpha=1,"
                       f"fade=t=out:st={end - .75}:d=0.75:alpha=1[diagram{index}]")
        x, y = scene["position"]
        label = f"lesson{index}"
        filters.append(f"[{current}][diagram{index}]overlay={x}:{y}:"
                       f"enable='gte(t,{start})*lt(t,{end})'[{label}]")
        current = label
    filters += ["[7:v]format=rgba,fade=t=out:st=0:d=0.25:alpha=1[seam]",
                f"[{current}][seam]overlay=0:0:enable='lt(t,0.25)'[joined]",
                f"[joined]subtitles='{output / 'part2.srt'}':"
                "force_style='FontName=DejaVu Sans,FontSize=17,Outline=1,Shadow=1,"
                f"Alignment=2,MarginV=20':fontsdir='{story.FONT.parent}'[video]"]
    command += ["-filter_complex", ";".join(filters), "-map", "[video]", "-an",
                "-frames:v", str(frames), "-c:v", "libx264", "-preset", "medium",
                "-crf", "18", "-pix_fmt", "yuv420p", str(output / "part2.mp4")]
    story.run(command, output / "logs/part2.log")

    # Loop an existing ambience-only recording, not a section containing dialogue.
    ambience = PROJECT / "opening-project/assets/audio/forest-ambience.wav"
    command = ["ffmpeg", "-v", "error", "-nostdin", "-n",
               "-stream_loop", "-1", "-i", str(ambience)]
    audio_filters = ["[0:a]aresample=48000,aformat=channel_layouts=stereo,"
                     f"atrim=start={offset}:duration={duration},asetpts=PTS-STARTPTS,"
                     "volume=-8dB[ambience]"]
    for index, scene in enumerate(data["scenes"]):
        command += ["-i", str(inputs / scene["file"])]
        delay = round(scene["start"] * 1000)
        audio_filters.append(f"[{index + 1}:a]volume=-2dB,"
                             f"adelay={delay}|{delay}[voice{index}]")
    audio_filters.append("[ambience][voice0][voice1]amix=inputs=3:duration=first:"
                         "normalize=0[audio]")
    command += ["-filter_complex", ";".join(audio_filters), "-map", "[audio]",
                "-t", str(duration), "-c:a", "pcm_s16le", str(output / "part2.wav")]
    story.run(command, output / "logs/mix.log")
    concat = output / "concat.txt"
    # Avoid quoting arbitrary paths in the concat format.
    shutil.copy2(original, output / "original.mp4")
    concat.write_text("file 'original.mp4'\nfile 'part2.mp4'\n", encoding="utf-8")
    command = ["ffmpeg", "-hide_banner", "-nostdin", "-n", "-copyts", "-f", "concat",
               "-safe", "1", "-i", str(concat), "-i", str(original),
               "-i", str(output / "part2.wav"), "-filter_complex",
               f"[1:a]aresample=48000,aformat=channel_layouts=stereo,"
               f"apad,atrim=duration={offset},asetpts=PTS-STARTPTS[a0];"
               "[2:a]asetpts=PTS-STARTPTS[a1];[a0][a1]concat=n=2:v=0:a=1[audio]",
               "-map", "0:v", "-map", "[audio]", "-c:v", "copy",
               "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
               "-movflags", "+faststart", str(output / "video.mp4")]
    story.run(command, output / "logs/full-video.log")
    result = probe(output / "video.mp4")
    video = next(stream for stream in result["streams"] if stream["codec_type"] == "video")
    audio = next(stream for stream in result["streams"] if stream["codec_type"] == "audio")
    expected_frames = original_frames + frames
    if (int(video["nb_frames"]) != expected_frames or video["width"] != 1920
            or video["height"] != 1080 or video["r_frame_rate"] != "24/1"
            or abs(float(audio["duration"]) - expected_frames / story.FPS) > .05):
        raise ValueError("Full-video verification failed.")
    if digest(original) != original_hash:
        raise ValueError("Original video was unexpectedly modified.")
    (output / "manifest.json").write_text(json.dumps({
        "status": "complete", "source": str(original), "source_sha256": original_hash,
        "source_frames": original_frames, "fps": story.FPS, "frames": expected_frames,
        "duration_seconds": expected_frames / story.FPS,
        "scenes": [{**scene, "scene_start": scene["scene_start"] + offset,
                    "start": scene["start"] + offset} for scene in data["scenes"]],
        "continuity": "V9 video packets copied unchanged; same fixed base, face, boys, "
                      "names and subtitle style. Nature and breeze use global time.",
        "subtitles": all_lines,
        "subtitle_timing": "New sentence slots estimated proportionally within measured WAVs.",
        "voice_notice": data["voice_notice"], "probe": result,
    }, indent=2) + "\n", encoding="utf-8")
    (output / "original.mp4").unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--inputs", type=Path, default=INPUTS)
    parser.add_argument("--output", type=Path,
                        default=PROJECT / "renders/forest-brothers-two-scenes-v10-final")
    parser.add_argument("--prepare", action="store_true",
                        help="Create new packaged diagrams and local preview speech.")
    parser.add_argument("--artwork", type=Path, default=ARTWORK)
    parser.add_argument("--model", type=Path, default=MODEL)
    parser.add_argument("--rhubarb", type=Path, default=story.RHUBARB)
    args = parser.parse_args()
    for executable in ("ffmpeg", "ffprobe"):
        if not shutil.which(executable):
            raise FileNotFoundError(executable)
    if args.output.exists():
        raise FileExistsError(args.output)
    if args.prepare:
        prepare(args.inputs.resolve(), args.artwork, args.model, args.rhubarb)
    render(args.source.resolve(), args.inputs.resolve(), args.output.resolve())


if __name__ == "__main__":
    main()
