"""Original procedural leaf artwork shared by breeze and footfall effects."""

import math

import numpy as np


def leaf_pixels(size, color=(0.45, 0.28, 0.08)):
    yy, xx = np.mgrid[:size, :size].astype(np.float32)
    x = (xx - size / 2) / (size * 0.43)
    y = (yy - size / 2) / (size * 0.19)
    edge = 1 - np.abs(x) ** 1.5 - y * y
    alpha = np.clip(edge * size / 3, 0, 1)
    shade = 0.85 + 0.15 * np.clip(y, -1, 1)
    rgba = np.empty((size, size, 4), dtype=np.float32)
    rgba[:, :, :3] = np.asarray(color) * shade[:, :, None]
    vein = np.maximum(0, 1 - np.abs(y) * size * 0.12) * (np.abs(x) < 0.9)
    rgba[:, :, :3] *= (1 - 0.28 * vein[:, :, None])
    rgba[:, :, 3] = alpha
    return rgba


def draw_breeze_leaf(image, leaf, frame):
    start, end = leaf["start_frame"], leaf["end_frame"]
    if not start <= frame <= end:
        return
    age = (frame - start) / (end - start)
    height, width = image.shape[:2]
    span = width * leaf["width"]
    phase = age * math.tau * 1.5 + leaf["phase"]
    x, y = [a + (b - a) * age for a, b in zip(leaf["start"], leaf["end"])]
    cx = x * width + math.sin(phase) * span * 0.8
    cy = y * height + math.sin(phase * 0.7) * span * 0.35
    left, right = max(0, int(cx - span)), min(width, int(cx + span) + 1)
    top, bottom = max(0, int(cy - span)), min(height, int(cy + span) + 1)
    if right <= left or bottom <= top:
        return
    yy, xx = np.mgrid[top:bottom, left:right].astype(np.float32)
    angle = 0.5 * math.sin(phase) + leaf["phase"]
    dx, dy = xx - cx, yy - cy
    lx = (dx * math.cos(angle) + dy * math.sin(angle)) / (span * 0.5)
    ly = (-dx * math.sin(angle) + dy * math.cos(angle))
    ly /= span * (0.12 + 0.08 * abs(math.cos(phase * 1.4)))
    edge = 1 - np.abs(lx) ** 1.5 - ly * ly
    fade = min(1, age * 10, (1 - age) * 10)
    alpha = np.clip(edge * span / 2, 0, 1)[:, :, None] * fade * 0.85
    color = np.asarray([0.48, 0.40, 0.12]) * (0.9 + 0.1 * math.cos(phase))
    patch = image[top:bottom, left:right, :3]
    patch[:] = patch * (1 - alpha) + color * alpha
