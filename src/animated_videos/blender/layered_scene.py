"""Layered 2D reactions, audio-driven mouth motion and eased camera plates."""

import math
import wave
import bpy
import numpy as np


def ease(value):
    value = max(0, min(1, value))
    return value * value * value * (value * (value * 6 - 15) + 10)


def sample(image, x, y):
    height, width = image.shape[:2]
    x, y = np.clip(x, 0, width - 1), np.clip(y, 0, height - 1)
    x0, y0 = x.astype(np.int32), y.astype(np.int32)
    x1, y1 = np.minimum(x0 + 1, width - 1), np.minimum(y0 + 1, height - 1)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    return (image[y0, x0] * (1 - fx) * (1 - fy)
            + image[y0, x1] * fx * (1 - fy)
            + image[y1, x0] * (1 - fx) * fy
            + image[y1, x1] * fx * fy).astype(np.float32)


def load_pixels(path, size=None):
    image = bpy.data.images.load(filepath=path, check_existing=False)
    if not all(image.size):
        raise ValueError(f"Cannot decode scene image: {path}")
    if size:
        if not math.isclose(image.size[0] / image.size[1], size[0] / size[1],
                            rel_tol=0.005):
            raise ValueError(f"Scene background aspect ratio must match the output: {path}")
        image.scale(*size)
    width, height = image.size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    return pixels.reshape(height, width, 4)[::-1].copy()


def speech_levels(speech, fps, end):
    with wave.open(speech["file"], "rb") as stream:
        if stream.getsampwidth() != 2 or stream.getcomptype() != "NONE":
            raise ValueError("Scene speech requires uncompressed 16-bit PCM WAV.")
        rate, channels = stream.getframerate(), stream.getnchannels()
        samples = np.frombuffer(stream.readframes(stream.getnframes()), dtype="<i2")
        samples = samples.astype(np.float32).reshape(-1, channels).mean(axis=1) / 32768
    count = end - speech["start_frame"] + 1
    levels = np.zeros(count, dtype=np.float32)
    for index in range(count):
        first, last = round(index * rate / fps), round((index + 1) * rate / fps)
        chunk = samples[first:last]
        if chunk.size:
            levels[index] = np.sqrt(np.mean(chunk * chunk))
    peak = float(levels.max())
    if peak == 0:
        raise ValueError("Scene speech is silent.")
    return np.minimum(levels / peak * 1.4, 1)


def draw_layer(canvas, pixels, layer, frame):
    height, width = canvas.shape[:2]
    sh, sw = pixels.shape[:2]
    center_x, center_y = layer["center"]
    px, py = layer["pivot"]
    scale = layer["height"] * height / sh
    reaction = layer.get("reaction")
    progress = ease((frame - reaction["start_frame"]) /
                    (reaction["end_frame"] - reaction["start_frame"])) if reaction else 0
    angle = math.radians(reaction["angle_degrees"]) * progress if reaction else 0
    scale_y = 1 + (reaction["scale_y"] - 1) * progress if reaction else 1
    lean_x = reaction.get("lean_x", 0) * progress if reaction else 0
    pivot_x = center_x * width + (px - 0.5) * sw * scale
    pivot_y = center_y * height + (py - 0.5) * sh * scale
    rows, columns = np.nonzero(pixels[:, :, 3] > 0)
    corners = [(x, y) for x in (columns.min() - 1, columns.max() + 1)
               for y in (rows.min() - 1, rows.max() + 1)]
    transformed = []
    for x, y in corners:
        dx, dy = (x - px * sw) * scale, (y - py * sh) * scale * scale_y
        dx -= lean_x * dy
        transformed.append((pivot_x + dx * math.cos(angle) - dy * math.sin(angle),
                            pivot_y + dx * math.sin(angle) + dy * math.cos(angle)))
    left = max(0, math.floor(min(x for x, _ in transformed)))
    right = min(width, math.ceil(max(x for x, _ in transformed)) + 1)
    top = max(0, math.floor(min(y for _, y in transformed)))
    bottom = min(height, math.ceil(max(y for _, y in transformed)) + 1)
    if left >= right or top >= bottom:
        return
    yy, xx = np.mgrid[top:bottom, left:right].astype(np.float32)
    dx, dy = (xx - pivot_x) / scale, (yy - pivot_y) / scale
    rx = dx * math.cos(angle) + dy * math.sin(angle)
    ry = -dx * math.sin(angle) + dy * math.cos(angle)
    sx = rx + lean_x * ry + px * sw
    sy = ry / scale_y + py * sh
    valid = (sx >= 0) & (sx <= sw - 1) & (sy >= 0) & (sy <= sh - 1)
    rgba = sample(pixels, sx, sy)
    alpha = rgba[:, :, 3:4] * valid[:, :, None]
    patch = canvas[top:bottom, left:right, :3]
    patch[:] = patch * (1 - alpha) + rgba[:, :, :3] * alpha


def render_scene(shot, settings, run_dir, environment=None):
    if environment:
        from forest_motion import draw_bird, warp_canopy
        from leaf_effects import draw_breeze_leaf

    width, height = settings["width"], settings["height"]
    base = load_pixels(shot["background"], (width, height))
    layers = [(layer, load_pixels(layer["image"])) for layer in shot["layers"]]
    for layer, pixels in layers:
        if pixels[:, :, 3].max() <= 0 or pixels[:, :, 3].min() >= 0.99:
            raise ValueError(f"Scene layer must be a nonempty RGBA cutout: {layer['image']}")
    yy, xx = np.mgrid[:height, :width].astype(np.float32)
    reveal = shot.get("face_reveal")
    if reveal:
        face = load_pixels(reveal["image"], (width, height))
        cx, cy, rx, ry = reveal["region"]
        radius = np.sqrt(((xx / width - cx) / rx) ** 2 + ((yy / height - cy) / ry) ** 2)
        feather = np.clip((1 - radius) / 0.3, 0, 1)
        face_mask = (feather * feather * (3 - 2 * feather))[:, :, None]
    speech = shot.get("speech")
    levels = speech_levels(speech, settings["fps"], shot["end_frame"]) if speech else None
    if speech:
        cx, cy, rx, ry = speech["region"]
        left, right = max(0, int((cx - rx) * width)), min(width, math.ceil((cx + rx) * width))
        top, bottom = max(0, int((cy - ry) * height)), min(height, math.ceil((cy + ry) * height))
        mouth_x, mouth_y = xx[top:bottom, left:right], yy[top:bottom, left:right]
        mouth_mask = np.maximum(0, 1 - ((mouth_x / width - cx) / rx) ** 2
                                - ((mouth_y / height - cy) / ry) ** 2) ** 2
        displacement = (mouth_y - cy * height) / (ry * height)
    previous = None
    transition = shot.get("transition_frames", 0)
    if transition:
        previous = load_pixels(str(run_dir / "frames" / f"{shot['start_frame'] - 1:06d}.png"))
    image = bpy.data.images.new("layered-scene", width=width, height=height, alpha=True)
    image.colorspace_settings.name = "sRGB"
    image.file_format = "PNG"
    destination = run_dir / shot["id"]
    destination.mkdir()
    paths = []
    for frame in range(shot["start_frame"], shot["end_frame"] + 1):
        pixels = base.copy()
        if reveal:
            opacity = ease((frame - reveal["start_frame"]) /
                           (reveal["end_frame"] - reveal["start_frame"]))
            alpha = face_mask * opacity
            pixels[:] = base * (1 - alpha) + face * alpha
        if environment:
            pixels = warp_canopy(pixels, environment["wind"],
                                 (frame - 1) / settings["fps"], width)
        if speech and frame >= speech["start_frame"]:
            level = levels[frame - speech["start_frame"]]
            # Expand the existing smile vertically; corners and surrounding bark stay fixed.
            sy = mouth_y - displacement * mouth_mask * speech["strength_pixels"] * level
            pixels[top:bottom, left:right] = sample(pixels, mouth_x, sy)
        if environment:
            for bird in environment["birds"]:
                draw_bird(pixels, bird, frame, settings["fps"])
            for leaf in environment.get("breeze_leaves", []):
                draw_breeze_leaf(pixels, leaf, frame)
        for layer, source in layers:
            if "frame_images" in layer:
                source = load_pixels(layer["frame_images"][frame - shot["start_frame"]])
                if source[:, :, 3].max() <= 0 or source[:, :, 3].min() >= 0.99:
                    raise ValueError("Animated scene layer must be a nonempty RGBA cutout.")
            draw_layer(pixels, source, layer, frame)
        progress = ease((frame - shot["start_frame"]) /
                        (shot["end_frame"] - shot["start_frame"]))
        camera = shot["camera"]
        cx, cy, zoom = [a + (b - a) * progress
                        for a, b in zip(camera["start"], camera["end"])]
        pixels = sample(pixels, (xx - width / 2) / zoom + cx * width,
                        (yy - height / 2) / zoom + cy * height)
        if previous is not None and frame < shot["start_frame"] + transition:
            opacity = ease((frame - shot["start_frame"]) / (transition - 1))
            pixels = previous * (1 - opacity) + pixels * opacity
        image.pixels.foreach_set(np.ascontiguousarray(pixels[::-1]).ravel())
        target = destination / f"{frame:06d}.png"
        image.filepath_raw = str(target)
        image.save()
        paths.append(str(target))
    bpy.data.images.remove(image)
    return paths
