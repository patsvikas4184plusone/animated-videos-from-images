"""Local production stages; each invocation retains its own artifacts."""

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .assets import prepare_images, validate_assets
from .audio import mix_audio, validate_audio
from .blender.runner import render_shots
from .config import load_script
from .encoding import encode, verify_video
from .prerequisites import tool_path


def preflight(script, visual_only=False):
    path, root, data = load_script(script)
    tools = {name: tool_path(name) for name in ("blender", "ffmpeg", "ffprobe")}
    validate_assets(root, data, visual_only)
    if not visual_only:
        validate_audio(root, data["audio_tracks"], tools["ffprobe"])
    return path, root, data, tools


def render(script, visual_only=False, output_root=None):
    path, root, data, tools = preflight(script, visual_only)
    destination = Path(output_root).resolve() if output_root else path.parent.parent / "outputs"
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex[:8]
    run_dir = destination / path.stem / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    (run_dir / "frames").mkdir()
    snapshot = run_dir / "script.json"
    snapshot.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    manifest_path = run_dir / "manifest.json"
    manifest = {
        "status": "in_progress", "script": str(path), "asset_root": str(root),
        "visual_only": visual_only, "tools": tools, "configuration": data,
    }

    def save():
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    save()
    try:
        print(f"Rendering Blender shots into {run_dir}", flush=True)
        mapping = prepare_images(root, data, run_dir / "prepared-images", tools["ffmpeg"])
        render_shots(root, data, mapping, run_dir, tools["blender"])
        audio = None
        if not visual_only:
            print("Mixing supplied audio.", flush=True)
            audio = mix_audio(root, data, run_dir, tools["ffmpeg"])
        print("Encoding and checking delivery video.", flush=True)
        target = encode(run_dir, data["output"], tools["ffmpeg"], audio)
        report = verify_video(target, data["output"], tools["ffprobe"], not visual_only)
    except (OSError, ValueError, RuntimeError) as error:
        manifest.update(status="failed", error=str(error))
        save()
        raise
    manifest.update(status="complete", video=str(target), verification=report)
    save()
    return target
