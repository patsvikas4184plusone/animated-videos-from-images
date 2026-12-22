"""Translate validated shots into a reproducible Blender render plan."""

import copy
import json
from pathlib import Path

from ..config import asset_path
from ..prerequisites import run_logged


def render_shots(root, data, mapping, run_dir, blender):
    shots = []
    for source in data["shots"]:
        shot = copy.deepcopy(source)
        if shot["mode"] == "still":
            shot["image"] = mapping[str(asset_path(root, shot["image"]))]
        elif shot["mode"] in {"pose_sequence", "layered_walk"}:
            shot["poses"] = [mapping[str(asset_path(root, p))] for p in shot["poses"]]
            if shot["mode"] == "layered_walk":
                shot["background"] = mapping[str(asset_path(root, shot["background"]))]
        elif shot["mode"] == "layered_scene":
            shot["background"] = mapping[str(asset_path(root, shot["background"]))]
            if "face_reveal" in shot:
                reveal = shot["face_reveal"]
                reveal["image"] = mapping[str(asset_path(root, reveal["image"]))]
            for layer in shot["layers"]:
                layer["image"] = mapping[str(asset_path(root, layer["image"]))]
                if "frame_images" in layer:
                    layer["frame_images"] = [
                        mapping[str(asset_path(root, name))] for name in layer["frame_images"]]
            if "speech" in shot:
                shot["speech"]["file"] = str(asset_path(root, shot["speech"]["file"]))
        else:
            shot["blend_file"] = str(asset_path(root, shot["blend_file"]))
        shots.append(shot)
    plan = {"output": data["output"], "shots": shots, "run_dir": str(run_dir)}
    if "environment" in data:
        plan["environment"] = data["environment"]
    plan_path = run_dir / "render-plan.json"
    plan_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    script = Path(__file__).with_name("build_scene.py")
    for index, shot in enumerate(shots):
        command = [
            blender, "--background", "--factory-startup", "--threads", "4",
            "--python-exit-code", "1", "--python", str(script),
            "--", str(plan_path), shot["id"],
        ]
        run_logged(command, run_dir / f"blender-{index:03d}.log")
    total = round(data["output"]["duration_seconds"] * data["output"]["fps"])
    missing = [frame for frame in range(1, total + 1)
               if not (run_dir / "frames" / f"{frame:06d}.png").is_file()]
    if missing:
        raise ValueError(f"Blender did not produce all frames; first missing frames: {missing[:10]}")
