"""Check local inputs and rasterize SVG artwork without losing overlays."""

from .config import asset_path
from .prerequisites import run_logged


def visual_sources(root, data):
    for shot in data["shots"]:
        if shot["mode"] == "still":
            yield asset_path(root, shot["image"])
        elif shot["mode"] in {"pose_sequence", "layered_walk"}:
            if shot["mode"] == "layered_walk":
                yield asset_path(root, shot["background"])
            for pose in shot["poses"]:
                yield asset_path(root, pose)
        else:
            yield asset_path(root, shot["blend_file"])


def validate_assets(root, data, visual_only=False):
    paths = list(visual_sources(root, data))
    if not visual_only:
        paths += [asset_path(root, track["file"]) for track in data["audio_tracks"]]
    missing = sorted({str(path) for path in paths if not path.is_file()})
    if missing:
        raise ValueError("Required asset files are missing:\n  " + "\n  ".join(missing))
    for shot in data["shots"]:
        if shot["mode"] == "blender_scene":
            if asset_path(root, shot["blend_file"]).suffix.lower() != ".blend":
                raise ValueError("blender_scene requires a .blend file.")
            continue
        names = [shot["image"]] if shot["mode"] == "still" else shot["poses"]
        for name in names:
            path = asset_path(root, name)
            if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".svg"}:
                raise ValueError(f"Unsupported image format: {path}")
        if shot["mode"] == "layered_walk":
            if any(asset_path(root, name).suffix.lower() != ".png" for name in shot["poses"]):
                raise ValueError("layered_walk requires transparent PNG poses.")


def prepare_images(root, data, destination, ffmpeg):
    destination.mkdir()
    mapping = {}
    for index, path in enumerate(dict.fromkeys(visual_sources(root, data))):
        if path.suffix.lower() == ".svg":
            target = destination / f"{index:03d}-{path.stem}.png"
            run_logged(
                [ffmpeg, "-hide_banner", "-nostdin", "-n", "-i", str(path),
                 "-frames:v", "1", "-update", "1", str(target)],
                destination / f"{index:03d}-rasterize.log",
            )
            mapping[str(path)] = str(target)
        else:
            mapping[str(path)] = str(path)
    return mapping
