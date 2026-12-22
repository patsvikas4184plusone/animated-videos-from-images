"""Executed by Blender's bundled Python, not the host interpreter."""

import json
import math
import sys
import traceback
from pathlib import Path

import bpy


def linear_animation(strip):
    action = strip.id_data.animation_data.action if strip.id_data.animation_data else None
    if action is None:
        return
    if hasattr(action, "fcurves"):
        curves = action.fcurves
    else:
        curves = []
        for layer in action.layers:
            for animation_strip in layer.strips:
                for slot in action.slots:
                    bag = animation_strip.channelbag(slot)
                    if bag is not None:
                        curves.extend(bag.fcurves)
    for curve in curves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"


def configure(scene, settings, start, end, frame_dir):
    scene.render.resolution_x = settings["width"]
    scene.render.resolution_y = settings["height"]
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = 1
    scene.render.pixel_aspect_y = 1
    scene.render.fps = settings["fps"]
    scene.render.fps_base = 1
    scene.frame_start = start
    scene.frame_end = end
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.filepath = str(frame_dir / "######")
    scene.render.use_file_extension = True
    scene.render.use_overwrite = False


def motion_position(shot, frame):
    motion = shot["motion"]
    points = [(shot["start_frame"], motion["start"])]
    points.extend((key["frame"], key["position"]) for key in motion.get("keyframes", []))
    points.append((shot["end_frame"], motion["end"]))
    for (start, first), (end, last) in zip(points, points[1:]):
        if frame <= end:
            progress = (frame - start) / max(1, end - start)
            return [a + (b - a) * progress for a, b in zip(first, last)]
    return motion["end"]


def image_scene(shot, settings):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.use_sequencer = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    editor = scene.sequence_editor_create()
    strips = editor.strips if hasattr(editor, "strips") else editor.sequences
    poses = [shot["image"]] if shot["mode"] == "still" else list(shot["poses"])
    for path in dict.fromkeys(poses):
        image = bpy.data.images.load(filepath=path, check_existing=True)
        if not all(image.size):
            raise ValueError(f"Cannot decode image: {path}")
    if shot.get("ping_pong"):
        poses += poses[-2:0:-1]
    hold = shot.get("hold_frames", shot["end_frame"] - shot["start_frame"] + 1)
    zoom_start, zoom_end = shot.get("zoom", [1, 1])
    length = max(1, shot["end_frame"] - shot["start_frame"])
    frame = shot["start_frame"]
    index = 0
    while frame <= shot["end_frame"]:
        end = min(frame + hold, shot["end_frame"] + 1)
        strip = strips.new_image(
            name=f"pose-{index:04d}", filepath=poses[index % len(poses)],
            channel=1, frame_start=frame, fit_method="FIT",
        )
        strip.frame_final_duration = end - frame
        base_x, base_y = strip.transform.scale_x, strip.transform.scale_y
        for key_frame in dict.fromkeys((frame, end - 1)):
            progress = (key_frame - shot["start_frame"]) / length
            scale = zoom_start + (zoom_end - zoom_start) * progress
            strip.transform.scale_x = base_x * scale
            strip.transform.scale_y = base_y * scale
            strip.transform.keyframe_insert(data_path="scale_x", frame=key_frame)
            strip.transform.keyframe_insert(data_path="scale_y", frame=key_frame)
        frame = end
        index += 1
    linear_animation(strip)
    return scene


def dust_texture(run_dir):
    import numpy as np

    size = 96
    yy, xx = np.mgrid[:size, :size].astype(np.float32)
    alpha = np.zeros_like(xx)
    for cx, cy, rx, ry in ((38, 48, 22, 10), (57, 48, 18, 8), (49, 57, 15, 11)):
        alpha += np.exp(-2 * (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)) * 0.22
    rgba = np.zeros((size, size, 4), dtype=np.float32)
    rgba[:, :, :3] = [0.38, 0.25, 0.12]
    rgba[:, :, 3] = np.minimum(alpha, 0.4)
    image = bpy.data.images.new("soil-puff", width=size, height=size, alpha=True)
    image.pixels.foreach_set(rgba.ravel())
    target = run_dir / "soil-puff.png"
    image.filepath_raw = str(target)
    image.file_format = "PNG"
    image.save()
    return target


def footfall_contact(shot, settings, frame, aspect, feet, foot):
    x, bottom, height = motion_position(shot, frame)
    fx, fy = foot
    anchor = max(y for _, y in feet)
    contact_x = ((x - 0.5) * settings["width"]
                 + (fx - 0.5) * height * settings["height"] * aspect)
    return contact_x, bottom - height * (anchor - fy), height


def footfall_dust(strips, shot, settings, poses, sole_anchors, texture):
    # Each puff stays at the contact location, rather than following the walkers.
    for step, frame in enumerate(range(shot["start_frame"], shot["end_frame"] + 1,
                                       shot["hold_frames"] * 2)):
        pose = poses[(step * 2) % len(poses)]
        image = bpy.data.images.load(filepath=pose, check_existing=True)
        aspect = image.size[0] / image.size[1]
        feet = sole_anchors[pose]
        for brother, foot in enumerate(feet):
            contact_x, contact_y, height = footfall_contact(
                shot, settings, frame, aspect, feet, foot)
            if not 0.05 < contact_y < 0.99:
                continue
            start = frame + brother * 3
            end = min(start + 10, shot["end_frame"] + 1)
            if end - start < 3:
                continue
            strip = strips.new_image(
                name=f"soil-footfall-{step}-{brother}", filepath=str(texture),
                channel=6 + brother, frame_start=start, fit_method="FIT",
            )
            strip.frame_final_duration = end - start
            strip.blend_type = "ALPHA_OVER"
            for key in range(start, end):
                age = (key - start) / (end - start - 1)
                size = height * settings["height"] * (0.055 + age * 0.045)
                strip.transform.scale_x = size / 96
                strip.transform.scale_y = size / 96 * 0.65
                strip.transform.offset_x = contact_x + (age * 2 - 1) * brother
                strip.transform.offset_y = (
                    (0.5 - contact_y) * settings["height"] + age * size * 0.10
                )
                strip.blend_alpha = 0.7 * math.sin(math.pi * age) * (1 - age * 0.5)
                for field in ("scale_x", "scale_y", "offset_x", "offset_y"):
                    strip.transform.keyframe_insert(data_path=field, frame=key)
                strip.keyframe_insert(data_path="blend_alpha", frame=key)


def footfall_leaves(strips, shot, settings, poses, sole_anchors, run_dir):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from leaf_effects import leaf_pixels

    image = bpy.data.images.new("dry-leaf", width=64, height=64, alpha=True)
    image.colorspace_settings.name = "sRGB"
    image.pixels.foreach_set(leaf_pixels(64).ravel())
    texture = run_dir / "dry-leaf.png"
    image.filepath_raw = str(texture)
    image.file_format = "PNG"
    image.save()
    cadence = shot["hold_frames"] * 2
    for step, frame in enumerate(range(shot["start_frame"], shot["end_frame"] + 1, cadence)):
        pose = poses[(step * 2) % len(poses)]
        source = bpy.data.images.load(filepath=pose, check_existing=True)
        aspect = source.size[0] / source.size[1]
        feet = sole_anchors[pose]
        for brother, foot in enumerate(feet):
            start = frame + brother * 3
            if start > shot["end_frame"]:
                continue
            end = min(start + min(16, cadence), shot["end_frame"] + 1)
            if end - start < 4:
                continue
            contact_x, contact_y, height = footfall_contact(
                shot, settings, start, aspect, feet, foot)
            if not 0.05 < contact_y < 0.985:
                continue
            for particle in range(3):
                strip = strips.new_image(
                    name=f"leaf-footfall-{step}-{brother}-{particle}", filepath=str(texture),
                    channel=8 + brother * 3 + particle, frame_start=start, fit_method="FIT",
                )
                strip.frame_final_duration = end - start
                strip.blend_type = "ALPHA_OVER"
                direction = -1 if (particle + step + brother) % 2 else 1
                size = height * settings["height"] * (0.019 + particle * 0.004)
                distance = height * settings["height"] * (0.018 + particle * 0.01)
                for key in range(start, end):
                    age = (key - start) / (end - start - 1)
                    drift = 1 - (1 - age) ** 2
                    strip.transform.scale_x = size / 64
                    strip.transform.scale_y = size / 64 * (0.6 + 0.3 * math.cos(age * math.tau))
                    strip.transform.rotation = direction * (0.4 + age * 2.4 + particle)
                    strip.transform.offset_x = contact_x + direction * (size * 0.4 + drift * distance)
                    strip.transform.offset_y = (
                        (0.5 - contact_y) * settings["height"]
                        + math.sin(math.pi * age) * height * settings["height"] * 0.012
                        - particle
                    )
                    strip.blend_alpha = min(1, age * 5, (1 - age) * 5) * 0.85
                    for field in ("scale_x", "scale_y", "rotation", "offset_x", "offset_y"):
                        strip.transform.keyframe_insert(data_path=field, frame=key)
                    strip.keyframe_insert(data_path="blend_alpha", frame=key)


def layered_walk_scene(shot, settings, background_frames=None):
    background = {"mode": "still", "image": shot["background"],
                  "start_frame": shot["start_frame"], "end_frame": shot["end_frame"]}
    if background_frames:
        background.update(mode="pose_sequence", poses=background_frames, hold_frames=1)
    scene = image_scene(background, settings)
    editor = scene.sequence_editor
    strips = editor.strips if hasattr(editor, "strips") else editor.sequences
    poses = shot["poses"]
    shadow_image = bpy.data.images.new("contact-shadow", width=256, height=128, alpha=True)
    pixels = []
    for y in range(128):
        for x in range(256):
            alpha = 0.28 * math.exp(-(((x - 128) / 90) ** 2 + ((y - 64) / 19) ** 2))
            pixels.extend((0.12, 0.085, 0.035, alpha))
    shadow_image.pixels = pixels
    shadow_path = Path(scene.render.filepath).parent.parent / "contact-shadow.png"
    shadow_image.filepath_raw = str(shadow_path)
    shadow_image.file_format = "PNG"
    shadow_image.save()
    shadow = strips.new_image(
        name="contact-shadow", filepath=str(shadow_path), channel=2,
        frame_start=shot["start_frame"], fit_method="FIT",
    )
    shadow.blend_type = "ALPHA_OVER"
    if shot.get("ground_feet"):
        shadow.channel = 5
        shadow.blend_alpha = 0
    shadow.frame_final_duration = shot["end_frame"] - shot["start_frame"] + 1
    for key_frame in range(shot["start_frame"], shot["end_frame"] + 1):
        x, bottom, height = motion_position(shot, key_frame)
        shadow.transform.scale_x = height * settings["height"] * 0.58 / 256
        shadow.transform.scale_y = height * settings["height"] * 0.58 / 256
        shadow.transform.offset_x = (x - 0.5) * settings["width"]
        shadow.transform.offset_y = (0.5 - bottom + height * 0.055) * settings["height"]
        for field in ("scale_x", "scale_y", "offset_x", "offset_y"):
            shadow.transform.keyframe_insert(data_path=field, frame=key_frame)
    sole_anchors = {}
    for path in dict.fromkeys(poses):
        image = bpy.data.images.load(filepath=path, check_existing=True)
        if not all(image.size) or image.channels != 4:
            raise ValueError(f"Walking layer requires an RGBA image: {path}")
        alpha = image.pixels[3::4]
        if min(alpha) >= 0.99 or max(alpha) <= 0.01:
            raise ValueError(f"Walking layer requires a nonempty transparent cutout: {path}")
        if shot.get("ground_feet"):
            width, height = image.size
            feet = []
            for left, right in ((0, width // 2), (width // 2, width)):
                for y in range(height):
                    xs = [x for x in range(left, right) if alpha[y * width + x] > 0.7]
                    if xs:
                        feet.append((sum(xs) / len(xs) / width, 1 - y / height))
                        break
                else:
                    raise ValueError(f"Cannot locate a supporting sole in {path}")
            sole_anchors[path] = feet
    frame = shot["start_frame"]
    index = 0
    while frame <= shot["end_frame"]:
        end = min(frame + shot["hold_frames"], shot["end_frame"] + 1)
        strip = strips.new_image(
            name=f"walking-layer-{index:04d}", filepath=poses[index % len(poses)],
            channel=3, frame_start=frame, fit_method="FIT",
        )
        strip.blend_type = "ALPHA_OVER"
        strip.frame_final_duration = end - frame
        base_x, base_y = strip.transform.scale_x, strip.transform.scale_y
        image_height = strip.elements[0].orig_height
        source_path = poses[index % len(poses)]
        anchor = max(y for _, y in sole_anchors[source_path]) if shot.get("ground_feet") else 1
        # Position is the bottom-center in normalized, top-left image coordinates.
        for key_frame in range(frame, end):
            center_x, bottom_y, height = motion_position(shot, key_frame)
            scale = height * settings["height"] / (image_height * base_y)
            strip.transform.scale_x = base_x * scale
            strip.transform.scale_y = base_y * scale
            strip.transform.offset_x = (center_x - 0.5) * settings["width"]
            strip.transform.offset_y = (
                0.5 - bottom_y + height * (anchor - 0.5)
            ) * settings["height"]
            for field in ("scale_x", "scale_y", "offset_x", "offset_y"):
                strip.transform.keyframe_insert(data_path=field, frame=key_frame)
        if shot.get("ground_feet"):
            # Contact shadows use each detected sole rather than the canvas center.
            shadow.blend_alpha = 0
            for foot_index, (foot_x, foot_y) in enumerate(sole_anchors[source_path]):
                contact = strips.new_image(
                    name=f"sole-shadow-{index}-{foot_index}", filepath=str(shadow_path),
                    channel=2, frame_start=frame, fit_method="FIT",
                )
                # Blender channels cannot overlap; use separate channels for the two soles.
                contact.channel = 2 + foot_index
                strip.channel = 4
                contact.blend_type = "ALPHA_OVER"
                contact.frame_final_duration = end - frame
                source_width = strip.elements[0].orig_width
                for key_frame in range(frame, end):
                    x, bottom, h = motion_position(shot, key_frame)
                    contact.transform.scale_x = h * settings["height"] * 0.22 / 256
                    contact.transform.scale_y = h * settings["height"] * 0.10 / 256
                    contact.transform.offset_x = (
                        (x - 0.5) * settings["width"]
                        + (foot_x - 0.5) * h * settings["height"] * source_width / image_height
                    )
                    contact.transform.offset_y = (
                        0.5 - bottom + h * (anchor - foot_y)
                    ) * settings["height"]
                    contact.blend_alpha = 0.9 if foot_y == anchor else 0.35
                    for field in ("scale_x", "scale_y", "offset_x", "offset_y"):
                        contact.transform.keyframe_insert(data_path=field, frame=key_frame)
        frame = end
        index += 1
    if shot.get("footstep_dust"):
        texture = dust_texture(Path(scene.render.filepath).parent.parent)
        footfall_dust(strips, shot, settings, poses, sole_anchors, texture)
    if shot.get("footstep_leaves"):
        footfall_leaves(strips, shot, settings, poses, sole_anchors,
                        Path(scene.render.filepath).parent.parent)
    linear_animation(strip)
    return scene


def main():
    plan_file, shot_id = sys.argv[sys.argv.index("--") + 1:]
    plan = json.loads(Path(plan_file).read_text(encoding="utf-8"))
    shot = next(s for s in plan["shots"] if s["id"] == shot_id)
    settings = plan["output"]
    run_dir = Path(plan["run_dir"])
    if shot["mode"] == "blender_scene":
        bpy.ops.wm.open_mainfile(filepath=shot["blend_file"])
        scene = bpy.context.scene
        if scene.camera is None and not (
            scene.render.use_sequencer and scene.sequence_editor is not None
        ):
            raise ValueError("Prepared Blender scene must have a camera or a configured sequencer.")
        if scene.render.fps / scene.render.fps_base != settings["fps"]:
            raise ValueError("Prepared Blender scene FPS must match the script; retime it explicitly.")
        start = shot.get("source_start_frame", 1)
        end = start + shot["end_frame"] - shot["start_frame"]
        if start < scene.frame_start or end > scene.frame_end:
            raise ValueError("Prepared Blender scene does not cover the requested source frames.")
    else:
        start, end = shot["start_frame"], shot["end_frame"]
        configure(bpy.context.scene, settings, start, end, run_dir / "frames")
        background_frames = None
        if shot["mode"] == "layered_scene":
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from layered_scene import render_scene

            environment = plan.get("environment") if shot.get("animate_environment") else None
            paths = render_scene(shot, settings, run_dir, environment)
            background_frames = paths
        elif "environment" in plan:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from forest_motion import render_backgrounds

            source = shot["background"] if shot["mode"] == "layered_walk" else shot["image"]
            background_frames = render_backgrounds(source, settings, shot,
                                                    plan["environment"], run_dir)
        if shot["mode"] == "layered_walk":
            scene = layered_walk_scene(shot, settings, background_frames)
        elif background_frames:
            animated = dict(shot, mode="pose_sequence", poses=background_frames, hold_frames=1)
            scene = image_scene(animated, settings)
        else:
            scene = image_scene(shot, settings)
    configure(scene, settings, start, end, run_dir / "frames")
    scene.frame_set(start)
    bpy.ops.wm.save_as_mainfile(filepath=str(run_dir / f"shot-{shot['start_frame']:06d}.blend"))
    if shot["mode"] == "blender_scene":
        # Render to timeline-numbered filenames without retiming rig animation.
        for source_frame in range(start, end + 1):
            scene.frame_set(source_frame)
            target_frame = shot["start_frame"] + source_frame - start
            scene.render.filepath = str(run_dir / "frames" / f"{target_frame:06d}.png")
            bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError):
        # Blender's --python-exit-code can exit before Python buffers are flushed.
        traceback.print_exc()
        sys.stderr.flush()
        raise
