"""Validate story configuration independently of Blender and media files."""

import json
import math
import re
from pathlib import Path


def number(value, label, minimum=0, maximum=None):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < minimum
        or (maximum is not None and value > maximum)
    ):
        raise ValueError(f"{label}: expected a finite number in [{minimum}, {maximum}].")
    return value


def integer(value, label, minimum=1):
    number(value, label, minimum)
    if not isinstance(value, int):
        raise ValueError(f"{label}: expected an integer.")
    return value


def text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: expected a nonempty string.")
    return value


def keys(value, required, optional, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label}: expected an object.")
    missing = set(required) - value.keys()
    unknown = value.keys() - set(required) - set(optional)
    if missing or unknown:
        raise ValueError(f"{label}: missing keys {sorted(missing)}, unknown keys {sorted(unknown)}.")


def asset_path(root, value):
    path = (root / text(value, "asset path")).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Asset path escapes asset_root: {value}")
    return path


def validate_environment(environment, total):
    keys(environment, {"wind", "birds"}, {"breeze_leaves"}, "environment")
    wind = environment["wind"]
    keys(wind, {"amplitude_pixels", "period_seconds", "regions"},
         {"mode", "edge_regions", "all_leaves"}, "environment.wind")
    if wind.get("mode", "canopy") not in ("canopy", "leaf_flutter"):
        raise ValueError("wind mode must be canopy or leaf_flutter.")
    number(wind["amplitude_pixels"], "wind amplitude_pixels", 0, 16)
    number(wind["period_seconds"], "wind period_seconds", 2, 30)
    if type(wind.get("all_leaves", False)) is not bool:
        raise ValueError("wind all_leaves must be boolean.")
    if wind.get("all_leaves"):
        if wind.get("mode") != "leaf_flutter":
            raise ValueError("wind all_leaves requires leaf_flutter mode.")
        if wind["amplitude_pixels"] > 4:
            raise ValueError("All-leaf flutter amplitude must not exceed four pixels.")
    regions = wind["regions"]
    if not isinstance(regions, list) or not regions:
        raise ValueError("wind regions must be a nonempty list of canopy ellipses.")
    for region in regions:
        if not isinstance(region, list) or len(region) != 4:
            raise ValueError("Each wind region must be [center_x, center_y, radius_x, radius_y].")
        for value in region[:2]:
            number(value, "wind region center", 0, 1)
        for value in region[2:]:
            number(value, "wind region radius", 0.01, 0.5)
        if region[1] + region[3] > 0.55:
            raise ValueError("Wind regions must stay in the upper canopy, above 55% image height.")
    edge_regions = wind.get("edge_regions", [])
    if not isinstance(edge_regions, list) or len(edge_regions) > 24:
        raise ValueError("wind edge_regions must be a list of at most 24 leaf ellipses.")
    if edge_regions and wind.get("mode") != "leaf_flutter":
        raise ValueError("wind edge_regions requires leaf_flutter mode.")
    if edge_regions and wind["amplitude_pixels"] > 4:
        raise ValueError("Edge leaf flutter amplitude must not exceed four pixels.")
    for region in edge_regions:
        if not isinstance(region, list) or len(region) != 4:
            raise ValueError("Each edge region must be [center_x, center_y, radius_x, radius_y].")
        cx, cy, rx, ry = region
        number(cx, "edge region center_x", 0, 1)
        number(cy, "edge region center_y", 0, 1)
        number(rx, "edge region radius_x", 0.01, 0.08)
        number(ry, "edge region radius_y", 0.01, 0.08)
        if not (cx + rx <= 0.2 or cx - rx >= 0.8):
            raise ValueError("Edge leaf regions must stay in the outer 20% of the image.")
    birds = environment["birds"]
    if not isinstance(birds, list) or len(birds) > 8:
        raise ValueError("environment birds must be a list of at most eight birds.")
    for bird in birds:
        keys(bird, {"start_frame", "end_frame", "start", "end", "width", "flap_hz", "phase"},
             set(), "bird")
        start = integer(bird["start_frame"], "bird start_frame")
        end = integer(bird["end_frame"], "bird end_frame")
        if start >= end or end > total:
            raise ValueError("Bird frame range must be nonempty and inside the video.")
        for endpoint in ("start", "end"):
            point = bird[endpoint]
            if not isinstance(point, list) or len(point) != 2:
                raise ValueError("Bird positions must be [x, y].")
            for value in point:
                number(value, "bird position", 0, 1)
        number(bird["width"], "bird width", 0.005, 0.05)
        number(bird["flap_hz"], "bird flap_hz", 0.5, 6)
        number(bird["phase"], "bird phase", 0, 2 * math.pi)
    leaves = environment.get("breeze_leaves", [])
    if not isinstance(leaves, list) or len(leaves) > 16:
        raise ValueError("breeze_leaves must be a list of at most sixteen leaves.")
    for leaf in leaves:
        keys(leaf, {"start_frame", "end_frame", "start", "end", "width", "phase"},
             set(), "breeze leaf")
        start = integer(leaf["start_frame"], "leaf start_frame")
        end = integer(leaf["end_frame"], "leaf end_frame")
        if start >= end or end > total:
            raise ValueError("Breeze leaf frame range must be nonempty and inside the video.")
        for endpoint in ("start", "end"):
            point = leaf[endpoint]
            if not isinstance(point, list) or len(point) != 2:
                raise ValueError("Breeze leaf positions must be [x, y].")
            for value in point:
                number(value, "leaf position", 0, 1)
        number(leaf["width"], "leaf width", 0.005, 0.035)
        number(leaf["phase"], "leaf phase", 0, math.tau)


def validate_layered_scene(shot, root):
    start, end = shot["start_frame"], shot["end_frame"]
    if type(shot.get("animate_environment", False)) is not bool:
        raise ValueError("animate_environment must be boolean.")
    asset_path(root, shot.get("background"))
    layers = shot.get("layers")
    if not isinstance(layers, list) or not 1 <= len(layers) <= 12:
        raise ValueError("layered_scene requires one to twelve layers.")
    for layer in layers:
        keys(layer, {"image", "center", "height", "pivot"}, {"reaction", "frame_images"}, "scene layer")
        asset_path(root, layer["image"])
        if "frame_images" in layer:
            frames = layer["frame_images"]
            if not isinstance(frames, list) or len(frames) != end - start + 1:
                raise ValueError("Layer frame_images must contain exactly one PNG per shot frame.")
            for name in frames:
                if asset_path(root, name).suffix.lower() != ".png":
                    raise ValueError("Layer frame_images requires transparent PNG images.")
        number(layer["height"], "layer height", 0.01, 1)
        for field in ("center", "pivot"):
            point = layer[field]
            if not isinstance(point, list) or len(point) != 2:
                raise ValueError(f"layer {field} must be [x, y].")
            for value in point:
                number(value, f"layer {field}", 0, 1)
        if "reaction" in layer:
            reaction = layer["reaction"]
            keys(reaction, {"start_frame", "end_frame", "angle_degrees", "scale_y"},
                 {"lean_x"}, "layer reaction")
            first = integer(reaction["start_frame"], "reaction start_frame")
            last = integer(reaction["end_frame"], "reaction end_frame")
            if not start <= first < last <= end:
                raise ValueError("Reaction frames must increase within the shot.")
            number(reaction["angle_degrees"], "reaction angle_degrees", -15, 15)
            number(reaction["scale_y"], "reaction scale_y", 0.8, 1.2)
            number(reaction.get("lean_x", 0), "reaction lean_x", -0.5, 0.5)
    if start == end:
        raise ValueError("layered_scene requires at least two frames.")
    camera = shot.get("camera")
    keys(camera, {"start", "end"}, set(), "scene camera")
    for point in camera.values():
        if not isinstance(point, list) or len(point) != 3:
            raise ValueError("Camera position must be [center_x, center_y, zoom].")
        cx, cy, zoom = point
        number(zoom, "camera zoom", 1, 1.3)
        for value in (cx, cy):
            number(value, "camera center", 0.5 / zoom, 1 - 0.5 / zoom)
    transition = integer(shot.get("transition_frames", 0), "transition_frames", 0)
    if transition == 1 or transition > end - start + 1 or (transition and start == 1):
        raise ValueError("Transition needs a preceding shot and at least two frames within this shot.")
    if "face_reveal" in shot:
        reveal = shot["face_reveal"]
        keys(reveal, {"image", "region", "start_frame", "end_frame"}, set(), "face reveal")
        asset_path(root, reveal["image"])
        region = reveal["region"]
        if not isinstance(region, list) or len(region) != 4:
            raise ValueError("Face reveal region must be [center_x, center_y, radius_x, radius_y].")
        cx, cy, rx, ry = region
        number(rx, "face reveal radius_x", 0.005, 0.5)
        number(ry, "face reveal radius_y", 0.005, 0.5)
        number(cx, "face reveal center_x", rx, 1 - rx)
        number(cy, "face reveal center_y", ry, 1 - ry)
        first = integer(reveal["start_frame"], "face reveal start_frame")
        last = integer(reveal["end_frame"], "face reveal end_frame")
        if not start <= first < last <= end:
            raise ValueError("Face reveal frames must increase within the shot.")
    if "speech" in shot:
        speech = shot["speech"]
        keys(speech, {"file", "start_frame", "region", "strength_pixels"}, set(), "scene speech")
        path = asset_path(root, speech["file"])
        if path.suffix.lower() != ".wav":
            raise ValueError("Scene speech requires a PCM WAV file.")
        frame = integer(speech["start_frame"], "speech start_frame")
        if not start <= frame <= end:
            raise ValueError("Speech must start within the shot.")
        region = speech["region"]
        if not isinstance(region, list) or len(region) != 4:
            raise ValueError("Speech region must be [center_x, center_y, radius_x, radius_y].")
        for value in region[:2]:
            number(value, "speech region center", 0, 1)
        for value in region[2:]:
            number(value, "speech region radius", 0.005, 0.1)
        number(speech["strength_pixels"], "speech strength_pixels", 0, 8)


def load_script(path):
    path = Path(path).resolve()
    data = json.loads(path.read_text(encoding="utf-8"))
    keys(data, {"schema_version", "title", "output", "shots", "audio_tracks"},
         {"asset_root", "notes", "preparation", "environment"}, "script")
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise ValueError("schema_version must be 1.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", path.stem):
        raise ValueError("Script filename must contain only letters, digits, hyphens or underscores.")
    text(data["title"], "title")
    if "notes" in data:
        text(data["notes"], "notes")
    root = (path.parent / text(
        data.get("asset_root", f"../assets/{path.stem}"), "asset_root"
    )).resolve()
    output = data["output"]
    keys(output, {"duration_seconds", "fps", "width", "height"}, set(), "output")
    fps = integer(output["fps"], "fps")
    if fps > 120:
        raise ValueError("fps must not exceed 120.")
    for axis in ("width", "height"):
        size = integer(output[axis], axis, 2)
        if size % 2:
            raise ValueError(f"{axis} must be even for H.264.")
    duration = number(output["duration_seconds"], "duration_seconds", 0.001)
    if not math.isclose(duration * fps, round(duration * fps), abs_tol=1e-8, rel_tol=0):
        raise ValueError("duration_seconds must resolve to a whole number of frames.")
    total = round(duration * fps)
    shots = data["shots"]
    if not isinstance(shots, list) or not shots:
        raise ValueError("shots must be a nonempty list.")
    ids = set()
    next_frame = 1
    for shot in shots:
        keys(shot, {"id", "mode", "start_frame", "end_frame"},
             {"image", "poses", "hold_frames", "ping_pong", "zoom", "description",
              "blend_file", "source_start_frame", "background", "motion", "ground_feet",
              "footstep_dust", "footstep_leaves", "layers", "camera", "speech",
              "transition_frames", "face_reveal", "animate_environment"}, "shot")
        name = text(shot["id"], "shot.id")
        if name in ids:
            raise ValueError(f"Duplicate shot ID: {name}")
        ids.add(name)
        start = integer(shot["start_frame"], f"{name}.start_frame")
        end = integer(shot["end_frame"], f"{name}.end_frame")
        if start != next_frame or end < start or end > total:
            raise ValueError(f"{name}: shots must cover frames 1-{total} without gaps or overlaps.")
        next_frame = end + 1
        mode = shot["mode"]
        allowed = {
            "still": {"image", "zoom"},
            "pose_sequence": {"poses", "hold_frames", "ping_pong", "zoom"},
            "blender_scene": {"blend_file", "source_start_frame"},
            "layered_walk": {"background", "poses", "hold_frames", "motion", "ground_feet",
                             "footstep_dust", "footstep_leaves"},
            "layered_scene": {"background", "layers", "camera", "speech", "transition_frames",
                              "face_reveal", "animate_environment"},
        }
        if not isinstance(mode, str) or mode not in allowed:
            raise ValueError(f"{name}: unsupported animation mode {mode!r}.")
        extras = shot.keys() - {"id", "mode", "start_frame", "end_frame", "description"}
        if extras - allowed[mode]:
            raise ValueError(f"{name}: fields do not apply to {mode}: {sorted(extras - allowed[mode])}")
        if "description" in shot:
            text(shot["description"], f"{name}.description")
        if mode == "still":
            asset_path(root, shot.get("image"))
        elif mode in {"pose_sequence", "layered_walk"}:
            poses = shot.get("poses")
            if not isinstance(poses, list) or len(poses) < 2:
                raise ValueError(f"{name}: at least two explicitly ordered poses are required.")
            for pose in poses:
                asset_path(root, pose)
            integer(shot.get("hold_frames"), f"{name}.hold_frames")
            if type(shot.get("ping_pong", False)) is not bool:
                raise ValueError(f"{name}.ping_pong must be boolean.")
            if mode == "layered_walk":
                if type(shot.get("ground_feet", False)) is not bool:
                    raise ValueError(f"{name}.ground_feet must be boolean.")
                if type(shot.get("footstep_dust", False)) is not bool:
                    raise ValueError(f"{name}.footstep_dust must be boolean.")
                if shot.get("footstep_dust") and not shot.get("ground_feet"):
                    raise ValueError("footstep_dust requires ground_feet.")
                if type(shot.get("footstep_leaves", False)) is not bool:
                    raise ValueError(f"{name}.footstep_leaves must be boolean.")
                if shot.get("footstep_leaves") and not shot.get("ground_feet"):
                    raise ValueError("footstep_leaves requires ground_feet.")
                asset_path(root, shot.get("background"))
                motion = shot.get("motion")
                keys(motion, {"start", "end"}, {"keyframes"}, f"{name}.motion")
                points = [motion["start"], motion["end"]]
                keyframes = motion.get("keyframes", [])
                if not isinstance(keyframes, list):
                    raise ValueError(f"{name}.motion.keyframes must be a list.")
                previous = start
                for keyframe in keyframes:
                    keys(keyframe, {"frame", "position"}, set(), f"{name}.motion keyframe")
                    frame = integer(keyframe["frame"], "motion keyframe frame")
                    if not previous < frame < end:
                        raise ValueError(f"{name}: motion keyframes must increase strictly inside the shot.")
                    previous = frame
                    points.append(keyframe["position"])
                for point in points:
                    if not isinstance(point, list) or len(point) != 3:
                        raise ValueError(f"{name}.motion position must be [center_x, bottom_y, height].")
                    for coordinate in point[:2]:
                        number(coordinate, f"{name}.motion position", -2, 3)
                    number(point[2], f"{name}.motion height", 0.01, 1)
        elif mode == "layered_scene":
            validate_layered_scene(shot, root)
        else:
            asset_path(root, shot.get("blend_file"))
            integer(shot.get("source_start_frame", 1), f"{name}.source_start_frame")
        if mode != "blender_scene":
            zoom = shot.get("zoom", [1, 1])
            if not isinstance(zoom, list) or len(zoom) != 2:
                raise ValueError(f"{name}.zoom must be [start_scale, end_scale].")
            for value in zoom:
                number(value, f"{name}.zoom", 1, 2)
    if next_frame != total + 1:
        raise ValueError(f"Shots must end at frame {total}.")
    if any(shot.get("animate_environment") for shot in shots) and "environment" not in data:
        raise ValueError("animate_environment requires a script environment.")
    if "environment" in data:
        validate_environment(data["environment"], total)
        if any(shot["mode"] not in {"still", "layered_walk", "layered_scene"} for shot in shots):
            raise ValueError("environment supports still, layered_walk and layered_scene shots only.")
    tracks = data["audio_tracks"]
    if not isinstance(tracks, list) or not tracks:
        raise ValueError("audio_tracks must be a nonempty list; use --visual-only to preview without files.")
    ids = set()
    for track in tracks:
        keys(track, {"id", "file", "start_seconds", "duration_seconds", "gain_db", "loop"},
             {"text", "delivery"}, "audio track")
        name = text(track["id"], "audio.id")
        if name in ids:
            raise ValueError(f"Duplicate audio ID: {name}")
        ids.add(name)
        asset_path(root, track["file"])
        start = number(track["start_seconds"], f"{name}.start_seconds")
        length = number(track["duration_seconds"], f"{name}.duration_seconds", 0.001)
        if start + length > duration + 1e-8:
            raise ValueError(f"{name}: audio slot extends past the video.")
        number(track["gain_db"], f"{name}.gain_db", -96, 12)
        if type(track["loop"]) is not bool:
            raise ValueError(f"{name}.loop must be boolean.")
        for field in ("text", "delivery"):
            if field in track:
                text(track[field], f"{name}.{field}")
        if "text" in track and track["loop"]:
            raise ValueError(f"{name}: dialogue cannot loop.")
    for shot in shots:
        if shot["mode"] == "layered_scene" and "speech" in shot:
            speech = shot["speech"]
            matching = [track for track in tracks if track["file"] == speech["file"]
                        and math.isclose(track["start_seconds"] * fps + 1,
                                         speech["start_frame"], abs_tol=1e-8)]
            if len(matching) != 1 or matching[0]["loop"]:
                raise ValueError("Scene speech must match one non-looped audio track and its start frame.")
            if (matching[0]["start_seconds"] + matching[0]["duration_seconds"]) * fps > shot["end_frame"]:
                raise ValueError("Scene speech audio slot must end within its shot.")
    if "preparation" in data:
        recipe = data["preparation"]
        keys(recipe, {"layers", "audio"}, set(), "preparation")
        for field in ("layers", "audio"):
            if not isinstance(recipe[field], list):
                raise ValueError(f"preparation.{field} must be a list.")
        for layer in recipe["layers"]:
            keys(layer, {"sources", "targets", "crop", "stable_upper_pixels", "reference_size"},
                 set(), "layer")
            sources, targets = layer["sources"], layer["targets"]
            if (not isinstance(sources, list) or not isinstance(targets, list)
                    or not sources or len(sources) != len(targets)):
                raise ValueError("Layer sources and targets must be nonempty equal-length lists.")
            for value in sources + targets:
                asset_path(root, value)
            crop = layer["crop"]
            size = layer["reference_size"]
            if not isinstance(size, list) or len(size) != 2:
                raise ValueError("reference_size must be [width, height].")
            for value in size:
                integer(value, "reference_size")
            if not isinstance(crop, list) or len(crop) != 4:
                raise ValueError("Layer crop must be [left, top, right, bottom].")
            for value in crop:
                integer(value, "crop coordinate", 0)
            if crop[2] <= crop[0] or crop[3] <= crop[1]:
                raise ValueError("Layer crop must have positive dimensions.")
            if crop[2] > size[0] or crop[3] > size[1]:
                raise ValueError("Layer crop exceeds reference_size.")
            split = integer(layer["stable_upper_pixels"], "stable_upper_pixels", 10)
            if split + 10 > crop[3] - crop[1]:
                raise ValueError("stable_upper_pixels is outside the layer crop.")
        for audio in recipe["audio"]:
            keys(audio, {"file", "kind", "duration_seconds"},
                 {"seed", "text", "length_scale", "pitch"}, "audio preparation")
            asset_path(root, audio["file"])
            kind = audio["kind"]
            if not isinstance(kind, str) or kind not in {"synthetic_forest", "piper", "synthetic_giggles"}:
                raise ValueError(f"Unsupported audio preparation kind: {kind}")
            number(audio["duration_seconds"], "prepared audio duration", 0.001)
            if kind == "synthetic_forest":
                integer(audio.get("seed", 42), "audio seed", 0)
            else:
                text(audio.get("text"), "prepared speech text")
                number(audio.get("length_scale"), "length_scale", 0.5, 2)
                number(audio.get("pitch"), "pitch", 0.75, 1.5)
    return path, root, data
