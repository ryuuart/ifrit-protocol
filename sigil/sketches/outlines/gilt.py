"""A carved and gilded frame as a picture: its relief in millimetres, lit from the upper left, and the painting that it is round."""

from functools import lru_cache
from math import pi

import numpy as np

import sigil
from sigil import Graphics, Image, render_cpu

CORNER, RUN = 12, 12                            # mm: the ornament at a corner, and what is between two of them and may come again
ROPE, BEAD = 3, 1.5                             # mm from one turn of the rope to the next, and from bead to bead. RUN is whole times both
OPENING = 10.2                                  # mm from the outer edge to the picture
SIDE = 2 * CORNER + RUN

GOLD = np.array([(0, "#2a1604"), (0.22, "#6b430f"), (0.45, "#b17d24"), (0.66, "#dcae4a"), (0.85, "#f6e09a"), (1, "#fffbe6")], dtype=object)


def bump(x, middle: float, reach: float):
    """A half round moulding seen from its end."""
    return np.sqrt(np.clip(1 - ((x - middle) / reach) ** 2, 0, 1))


def relief(x, y):
    """How high the frame stands at a place, x and y in mm from its corner, and whether that is the hollow between rope and beads."""
    along = np.where(np.minimum(y, SIDE - y) < np.minimum(x, SIDE - x), x, y)      # of the side that it is on
    x, y = np.minimum(x, SIDE - x), np.minimum(y, SIDE - y)
    deep = np.minimum(x, y)                                     # from the nearest edge
    rope = 1.5 * bump(deep, 1.9, 1.6) * (0.55 + 0.45 * np.abs(np.sin(pi * (along + 0.9 * deep) / ROPE)) ** 0.6)
    cove = 1.1 * np.clip((7.4 - deep) / 3.8, 0, 1) ** 1.6 * (deep > 3.4)
    beads = 0.8 * np.sqrt(np.clip(1 - ((deep - 8.2) / 0.72) ** 2 - ((((along / BEAD) % 1) - 0.5) * BEAD / 0.72) ** 2, 0, 1))
    lip = 0.6 * bump(deep, 9.6, 0.6)
    height = np.maximum.reduce([rope, cove, beads, lip])
    # A shell in the corner, its hinge toward the picture. All of it is inside the corner that is cut.
    across, down = 8.8 - x, 8.8 - y
    away, turn = np.hypot(across, down), np.arctan2(down, across) - pi / 4
    edge = 7.2 + 3.0 * np.clip(np.cos(turn), 0, 1) ** 3 + 0.5 * np.abs(np.cos(5 * turn))
    ribs = 0.5 + 0.5 * np.abs(np.cos(5 * turn)) ** 0.6
    near = np.clip(away / 3, 0, 1)
    shell = 2.6 * np.sqrt(np.clip(1 - (away / edge) ** 2, 0, 1)) * (ribs * near + 1 - near) * np.clip((np.cos(turn) - 0.34) * 6, 0, 1)
    return np.where(shell > 0.15, np.maximum(shell, 0.35 * height), height), (deep > 3.5) & (deep < 7.4) & (shell <= 0.15)


@lru_cache
def frame(pixels: int, turned: bool = False, tint: str | None = None) -> Image:
    """The frame at so many pixels to a millimetre. ``turned`` is one corner and the edge after it, lit as they are, put round four times."""
    fine = max(1, round(16 / pixels))
    size = SIDE * pixels * fine
    at = (np.arange(size) + 0.5) / (pixels * fine)
    x, y = np.meshgrid(at, at)
    height, hollow = relief(x, y)
    slope_y, slope_x = np.gradient(height, at, at)
    facing = np.stack([-slope_x, -slope_y, np.ones_like(height)], -1) / np.sqrt(1 + slope_x ** 2 + slope_y ** 2)[..., None]
    light = np.array([-0.52, -0.62, 0.58]) / np.linalg.norm([0.52, 0.62, 0.58])
    half = (light + (0, 0, 1)) / np.linalg.norm(light + (0, 0, 1))
    lit = 0.16 + 0.62 * np.clip(facing @ light, 0, 1) + 0.16 * facing[..., 2] ** 2 + 0.5 * np.clip(facing @ half, 0, 1) ** 26
    lit = np.clip(lit - 0.10 * np.exp(-height * 2.4), 0, 1)
    colors = np.array([sigil.color.rgba(name)[:3] for name in GOLD[:, 1]])
    picture = np.stack([np.interp(lit, GOLD[:, 0].astype(float), colors[:, channel]) for channel in range(3)], -1)
    if tint:                                    # painted wood in the hollow, between the gilded rope and the beads
        wood = np.array(sigil.color.rgba(tint)[:3])
        picture = np.where(hollow[..., None], wood * (0.35 + lit[..., None]), picture)
    solid = np.minimum(np.minimum(x, SIDE - x), np.minimum(y, SIDE - y)) < OPENING
    whole = np.concatenate([picture * solid[..., None], solid[..., None]], -1)
    whole = whole.reshape(size // fine, fine, size // fine, fine, 4).mean((1, 3))
    whole[..., :3] /= np.maximum(whole[..., 3:], 1e-6)
    if turned:
        cut, far = CORNER * pixels, (CORNER + RUN) * pixels
        piece = whole[:cut, :far].copy()
        for quarter, (line, column) in enumerate(((0, 0), (0, far), (far, len(whole) - far), (cut, 0))):
            laid = np.rot90(piece, -quarter)
            whole[line:line + laid.shape[0], column:column + laid.shape[1]] = laid
    return Image.from_rgba8(len(whole), len(whole), (np.clip(whole, 0, 1) * 255).round().astype(np.uint8))


@lru_cache
def seascape(width: int, height: int, seed: int = 4) -> Image:
    """A boat going home at evening, in short strokes of a flat brush."""
    chance, drawing = np.random.default_rng(seed), Graphics(width, height)
    horizon = 0.56 * height
    sky = np.array([sigil.color.rgba(name)[:3] for name in ("#5f7f95", "#a9b6b0", "#e9cf9d", "#efb173")])
    sea = np.array([sigil.color.rgba(name)[:3] for name in ("#c79a6d", "#54767c", "#23454f", "#142c35")])
    drawing.clear("#6f8388")
    drawing.no_fill()

    def strokes(count: int, tones, top: float, bottom: float, long: float, lean: float):
        for x, share, off in zip(chance.uniform(-0.05, 1.05, count) * width, np.sort(chance.random(count)), chance.normal(0, 0.035, count)):
            y = top + share * (bottom - top)
            tone = [np.interp(share + chance.normal(0, 0.05), np.linspace(0, 1, len(tones)), tones[:, channel]) + off for channel in range(3)]
            drawing.stroke(tuple(np.clip(tone, 0, 1)))
            drawing.stroke_width(chance.uniform(0.010, 0.024) * height * (0.5 + share if tones is sea else 1))
            reach, rise = long * width * chance.uniform(0.5, 1.4), lean * height * chance.normal()
            drawing.bezier(x - reach, y, x - reach / 3, y - rise, x + reach / 3, y - rise, x + reach, y + rise / 3)
    strokes(900, sky, -4, horizon, 0.05, 0.02)
    strokes(700, sea, horizon, height + 4, 0.045, 0.012)
    drawing.no_stroke()
    drawing.fill("#fff2cf")
    drawing.circle(0.30 * width, horizon - 0.07 * height, 0.030 * height)
    for step in range(16):                      # the sun on the water, wider and more broken as it comes nearer
        drawing.rect((0.30 + chance.normal(0, 0.012 + 0.002 * step)) * width - (2 + step) * width / 260, horizon + (step + 0.5) * 0.024 * height,
                     (4 + 2 * step) * width / 260, 0.008 * height)
    x, y, unit = 0.63 * width, horizon + 0.10 * height, height / 100
    drawing.fill("#33231c")
    drawing.polygon([(x - 17 * unit, y - 4 * unit), (x + 16 * unit, y - 5 * unit), (x + 11 * unit, y + 3 * unit), (x - 12 * unit, y + 3 * unit)])
    drawing.rect(x - 1 * unit, y - 47 * unit, 1 * unit, 44 * unit)
    drawing.fill("#8d3b22")
    drawing.polygon([(x - 2 * unit, y - 46 * unit), (x - 2 * unit, y - 8 * unit), (x - 20 * unit, y - 9 * unit)])
    drawing.fill("#a9502c")
    drawing.polygon([(x + 0.6 * unit, y - 43 * unit), (x + 18 * unit, y - 10 * unit), (x + 0.6 * unit, y - 8 * unit)])
    drawing.fill("#1a2a2e99")
    drawing.polygon([(x - 13 * unit, y + 3.4 * unit), (x + 12 * unit, y + 3.4 * unit), (x + 5 * unit, y + 15 * unit), (x - 8 * unit, y + 13 * unit)])
    return render_cpu(drawing.finish(), width, height)
