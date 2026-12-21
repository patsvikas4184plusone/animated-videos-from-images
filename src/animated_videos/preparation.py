"""Optional offline artwork preparation and explicitly synthetic preview audio."""

import argparse
import json
import subprocess
import tempfile
import wave
from pathlib import Path

from .config import asset_path, load_script
from .prerequisites import run_logged, tool_path


def cutout_layers(root, recipe, model):
    import numpy as np
    import onnxruntime as ort
    from PIL import Image, ImageFilter

    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    session = ort.InferenceSession(str(model), sess_options=options,
                                  providers=["CPUExecutionProvider"])
    crop = recipe["crop"]
    reference = None
    for source_name, target_name in zip(recipe["sources"], recipe["targets"], strict=True):
        source = Image.open(asset_path(root, source_name)).convert("RGB")
        source = source.resize(tuple(recipe["reference_size"]), Image.Resampling.LANCZOS)
        if not (0 <= crop[0] < crop[2] <= source.width
                and 0 <= crop[1] < crop[3] <= source.height):
            raise ValueError(f"Crop exceeds image bounds: {source_name}")
        source = source.crop(crop)
        scaled = np.asarray(source.resize((320, 320), Image.Resampling.LANCZOS),
                            dtype=np.float32) / 255
        scaled = (scaled - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
        tensor = scaled.transpose(2, 0, 1)[None].astype(np.float32)
        mask = session.run(None, {session.get_inputs()[0].name: tensor})[0][0, 0]
        span = float(mask.max() - mask.min())
        if span < 1e-6:
            raise ValueError(f"Segmentation produced an empty/constant mask: {source_name}")
        mask = ((mask - mask.min()) / span * 255).astype(np.uint8)
        alpha = Image.fromarray(mask).resize(source.size, Image.Resampling.LANCZOS)
        alpha = alpha.point(lambda value: max(0, min(255, (value - 40) * 255 // 175)))
        alpha = alpha.filter(ImageFilter.GaussianBlur(0.6))
        layer = source.convert("RGBA")
        layer.putalpha(alpha)
        # Keep the torso identical across phases; only the leg artwork changes.
        if reference is None:
            reference = layer.copy()
        else:
            split = recipe["stable_upper_pixels"]
            values = np.zeros((layer.height, layer.width), dtype=np.uint8)
            values[:split - 10] = 255
            for y in range(split - 10, split + 10):
                values[y] = round(255 * (split + 10 - y) / 20)
            blend = Image.fromarray(values)
            layer = Image.composite(reference, layer, blend)
        target = asset_path(root, target_name)
        target.parent.mkdir(parents=True, exist_ok=True)
        layer.save(target)


def write_wave(path, samples, rate=48000):
    import numpy as np

    if not np.isfinite(samples).all():
        raise ValueError("Synthetic audio contains non-finite samples.")
    peak = float(np.max(np.abs(samples)))
    if peak > 0.95:
        samples = samples * (0.95 / peak)
    with wave.open(str(path), "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(rate)
        stream.writeframes((samples * 32767).astype("<i2").tobytes())


def synthetic_forest(path, duration, seed):
    import numpy as np

    rng = np.random.default_rng(seed)
    rate = 48000
    t = np.arange(round(duration * rate)) / rate
    noise = rng.normal(0, 1, len(t))
    rustle = np.convolve(noise, np.ones(180) / 180, mode="same")
    samples = 0.22 * rustle * (0.8 + 0.2 * np.sin(t * 0.8))
    for start in np.arange(0.3, duration - 0.3, 0.78):
        start += rng.uniform(-0.2, 0.2)
        local = t - start
        envelope = np.exp(-((local - 0.09) / 0.055) ** 2)
        phase = 2 * np.pi * (2200 * local + 1600 * local ** 2)
        samples += 0.045 * envelope * np.sin(phase)
    fade = np.minimum(np.minimum(t / 0.15, (duration - t) / 0.15), 1)
    write_wave(path, samples * np.maximum(fade, 0))


def synthesize(root, recipe, piper, model, work):
    target = asset_path(root, recipe["file"])
    target.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = tool_path("ffmpeg")
    kind = recipe["kind"]
    if kind == "synthetic_forest":
        synthetic_forest(target, recipe["duration_seconds"], recipe.get("seed", 42))
        return
    raw = work / f"{target.stem}-raw.wav"
    result = subprocess.run(
        [str(piper), "--model", str(model), "--length-scale", str(recipe["length_scale"]),
         "--sentence-silence", "0", "--output-file", str(raw)],
        input=recipe["text"], capture_output=True, text=True, check=False,
    )
    if result.returncode:
        raise ValueError(f"Piper failed: {result.stderr}")
    with wave.open(str(raw), "rb") as stream:
        sample_rate = stream.getframerate()
    pitch = recipe["pitch"]
    # Raising playback rate changes pitch; atempo restores the performance's timing.
    voice_filter = f"asetrate={sample_rate}*{pitch},aresample=48000,atempo={1 / pitch}"
    if kind == "piper":
        filters = voice_filter + ",highpass=f=90,lowpass=f=8500,afade=t=in:d=0.03"
        command = [ffmpeg, "-hide_banner", "-nostdin", "-n", "-i", str(raw),
                   "-af", filters, "-ar", "48000", "-ac", "1", str(target)]
    elif kind == "synthetic_giggles":
        duration = recipe["duration_seconds"]
        fade_start = max(0, duration - 0.3)
        filters = (
            f"[0:a]{voice_filter},apad,atrim=duration={duration},"
            f"afade=t=in:d=0.08,afade=t=out:st={fade_start}:d=0.3,asplit=2[a][b];"
            "[a]volume=0.42[a1];"
            "[b]asetrate=48000*0.88,aresample=48000,atempo=1.13636,"
            "adelay=160:all=1,volume=0.34[b1];"
            f"[a1][b1]amix=inputs=2:normalize=0,atrim=duration={duration}[out]"
        )
        command = [ffmpeg, "-hide_banner", "-nostdin", "-n", "-i", str(raw),
                   "-filter_complex", filters, "-map", "[out]", "-ar", "48000",
                   "-ac", "1", str(target)]
    else:
        raise ValueError(f"Unsupported audio preparation kind: {kind}")
    run_logged(command, work / f"{target.stem}.log")
    with wave.open(str(target), "rb") as stream:
        duration = stream.getnframes() / stream.getframerate()
    if duration > recipe["duration_seconds"] + 0.001:
        raise ValueError(f"{target}: generated speech exceeds its slot; adjust length_scale or timing.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", required=True, type=Path)
    parser.add_argument("--segmentation-model", type=Path, required=True)
    parser.add_argument("--piper", type=Path, required=True)
    parser.add_argument("--voice-model", type=Path, required=True)
    args = parser.parse_args(argv)
    _, root, data = load_script(args.script)
    for path in (args.segmentation_model, args.piper, args.voice_model):
        if not path.is_file():
            raise ValueError(f"Required local tool/model is missing: {path}")
    recipe = data.get("preparation")
    if recipe is None:
        raise ValueError("The script must contain a preparation recipe.")
    targets = [asset_path(root, target) for layer in recipe["layers"] for target in layer["targets"]]
    targets += [asset_path(root, audio["file"]) for audio in recipe["audio"]]
    if any(path.exists() for path in targets):
        raise ValueError("Preparation will not overwrite assets. Remove only intended outputs first.")
    for layer in recipe["layers"]:
        cutout_layers(root, layer, args.segmentation_model)
    with tempfile.TemporaryDirectory(prefix="animated-video-prepare-") as work:
        for audio in recipe["audio"]:
            synthesize(root, audio, args.piper, args.voice_model, Path(work))
    report = {
        "segmentation_model": str(args.segmentation_model.resolve()),
        "voice_model": str(args.voice_model.resolve()),
        "audio_notice": "Synthetic preview speech, two layered TTS laughter approximations, and procedural forest ambience. Not recorded children or a natural laughter model.",
        "recipe": recipe,
    }
    (root / "preparation-manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Prepared assets in {root}")


if __name__ == "__main__":
    main()
