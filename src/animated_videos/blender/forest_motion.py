"""Subtle, local canopy deformation and distant bird silhouettes in Blender."""

import math

import bpy
import numpy as np

from leaf_effects import draw_breeze_leaf


def warp_canopy(source, wind, seconds, output_width):
    height, width = source.shape[:2]
    yy, xx = np.mgrid[:height, :width].astype(np.float32)
    nx, ny = xx / width, yy / height
    dx = np.zeros_like(xx)
    dy = np.zeros_like(xx)
    amplitude = wind["amplitude_pixels"] * width / output_width
    angle = seconds * 2 * math.pi / wind["period_seconds"]
    leaf_mask = None
    if wind.get("mode") == "leaf_flutter":
        red, green, blue = source[:, :, 0], source[:, :, 1], source[:, :, 2]
        # Restrict motion to leaf-colored pixels, not adjacent bark or open sky.
        leaf_mask = np.clip((green - blue * 1.25) * 12, 0, 1)
        leaf_mask *= np.clip((green - red * 0.85) * 14, 0, 1)
    regions = wind["regions"] + wind.get("edge_regions", [])
    if wind.get("all_leaves"):
        # A continuous field avoids gaps between regions without stacking their amplitudes.
        phase = angle + nx * 24 + ny * 17
        dx = amplitude * leaf_mask * (np.sin(phase) + 0.18 * np.sin(angle * 2 + ny * 32))
        dy = amplitude * 0.3 * leaf_mask * np.sin(phase * 0.85)
        regions = []
    for index, (cx, cy, rx, ry) in enumerate(regions):
        radius = ((nx - cx) / rx) ** 2 + ((ny - cy) / ry) ** 2
        mask = np.maximum(0, 1 - radius) ** 2
        if leaf_mask is not None:
            mask *= leaf_mask
        phase = angle + index * 1.7
        # Feather to zero at each region boundary; trunks and ground remain fixed.
        dx += amplitude * mask * (math.sin(phase) + 0.18 * np.sin(angle * 2 + ny * 32))
        dy += amplitude * 0.3 * mask * math.sin(phase * 0.85)
    sx = np.clip(xx + dx, 0, width - 1)
    sy = np.clip(yy + dy, 0, height - 1)
    x0, y0 = sx.astype(np.int32), sy.astype(np.int32)
    x1, y1 = np.minimum(x0 + 1, width - 1), np.minimum(y0 + 1, height - 1)
    fx, fy = (sx - x0)[..., None], (sy - y0)[..., None]
    return (
        source[y0, x0] * (1 - fx) * (1 - fy)
        + source[y0, x1] * fx * (1 - fy)
        + source[y1, x0] * (1 - fx) * fy
        + source[y1, x1] * fx * fy
    ).astype(np.float32)


def draw_bird(image, bird, frame, fps):
    start, end = bird["start_frame"], bird["end_frame"]
    if not start <= frame <= end:
        return
    progress = (frame - start) / (end - start)
    x, y = [a + (b - a) * progress for a, b in zip(bird["start"], bird["end"])]
    height, width = image.shape[:2]
    span = width * bird["width"]
    phase = (frame - 1) / fps * bird["flap_hz"] * 2 * math.pi + bird["phase"]
    center_x = x * width
    center_y = y * height + span * 0.04 * math.sin(phase)
    wing = math.sin(phase) * 0.26
    segments = [
        ((-0.05, 0), (-0.25, -0.07 + wing * 0.4), 0.065),
        ((-0.25, -0.07 + wing * 0.4), (-0.5, wing), 0.045),
        ((0.05, 0), (0.25, -0.07 + wing * 0.4), 0.065),
        ((0.25, -0.07 + wing * 0.4), (0.5, wing), 0.045),
        ((0, -0.05), (0, 0.12), 0.075),
    ]
    left, right = max(0, int(center_x - span)), min(width, int(center_x + span) + 1)
    top, bottom = max(0, int(center_y - span)), min(height, int(center_y + span) + 1)
    if right <= left or bottom <= top:
        return
    yy, xx = np.mgrid[top:bottom, left:right].astype(np.float32)
    alpha = np.zeros_like(xx)
    for (ax, ay), (bx, by), thickness in segments:
        ax, ay = center_x + ax * span, center_y + ay * span
        bx, by = center_x + bx * span, center_y + by * span
        vx, vy = bx - ax, by - ay
        factor = np.clip(((xx - ax) * vx + (yy - ay) * vy) / (vx * vx + vy * vy), 0, 1)
        distance = np.sqrt((xx - ax - factor * vx) ** 2 + (yy - ay - factor * vy) ** 2)
        alpha = np.maximum(alpha, np.clip(span * thickness + 0.5 - distance, 0, 1))
    fade_frames = min(12, (end - start) / 4)
    fade = min(1, (frame - start) / fade_frames, (end - frame) / fade_frames)
    alpha = (alpha * fade * 0.85)[..., None]
    patch = image[top:bottom, left:right, :3]
    patch[:] = patch * (1 - alpha) + np.array([0.12, 0.15, 0.14]) * alpha


def render_backgrounds(path, settings, shot, environment, run_dir):
    source_image = bpy.data.images.load(filepath=path, check_existing=False)
    width, height = source_image.size
    scale = min(settings["width"] / width, settings["height"] / height)
    width, height = max(1, round(width * scale)), max(1, round(height * scale))
    source_image.scale(width, height)
    source = np.empty(width * height * 4, dtype=np.float32)
    source_image.pixels.foreach_get(source)
    source = source.reshape(height, width, 4)[::-1].copy()
    bpy.data.images.remove(source_image)
    image = bpy.data.images.new("animated-forest", width=width, height=height, alpha=True)
    image.colorspace_settings.name = "sRGB"
    image.file_format = "PNG"
    destination = run_dir / "forest"
    destination.mkdir(exist_ok=True)
    paths = []
    for frame in range(shot["start_frame"], shot["end_frame"] + 1):
        pixels = warp_canopy(source, environment["wind"], (frame - 1) / settings["fps"],
                             settings["width"])
        for bird in environment["birds"]:
            draw_bird(pixels, bird, frame, settings["fps"])
        for leaf in environment.get("breeze_leaves", []):
            draw_breeze_leaf(pixels, leaf, frame)
        image.pixels.foreach_set(np.ascontiguousarray(pixels[::-1]).ravel())
        target = destination / f"{frame:06d}.png"
        image.filepath_raw = str(target)
        image.save()
        paths.append(str(target))
    bpy.data.images.remove(image)
    return paths
