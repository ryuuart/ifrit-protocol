"""What time did to the marble, as one drawing for its whole skin: found from how high the carving is and how deep a wall lies, not painted.

Water runs down from whatever stands forward and dries in whatever lies back, so one drawing of that reaches both the colour of
the stone and how rough it is. What flaked off when it broke is clean.
"""

from functools import cache

import numpy as np

from sigil import io
from sigil.world import material, texture

from mesh_codecs.charts import BEHIND, CHARTS, GAP, HIGH, SHEET, WIDE
from mesh_codecs.noise import between, wandering
from mesh_codecs.relief import FINE, FOOT, LEFT, eased, heights, places
from mesh_codecs.stone import nearest_break

DOT = 0.0005                            # how large a dot of the drawing is on the stone


def blurred(values, by: float):
    """An array with every value spread over so many metres."""
    grown = np.pad(values, 60, mode="edge")
    waves = [np.fft.fftfreq(count) for count in grown.shape]
    fall = [np.exp(-2 * (np.pi * wave * by / FINE) ** 2) for wave in waves]
    return np.fft.ifft2(np.fft.fft2(grown) * fall[0][:, None] * fall[1][None, :]).real[60:-60, 60:-60]


def stain(high, from_break):
    """How much dirt there is at every place of a carving, from 0 to 1, by how high it is and how far off it broke."""
    solid = (high > 0.01).astype(float)
    high = np.maximum(high, 0)
    x, y = places()
    # How high the stone is round each place, of what of it is stone.
    round_it, far_round = (blurred(high * solid, by) / np.maximum(blurred(solid, by), 0.05) for by in (0.0045, 0.018))
    hollow = eased(0.0002, 0.0060, round_it - high) + 0.8 * eased(0.0, 0.014, far_round - high)
    # What is above drips: each place has some of what the one over it had, more in some streaks than in others.
    streaks = eased(-0.10, 0.75, wandering(x, y / 8, size=0.011, seed=31, octaves=3))
    ledge = eased(0.10, 0.9, np.gradient(blurred(high, 0.0025), FINE, axis=1))        # where the stone stands forward above a place
    run, held = np.zeros_like(high), np.zeros(high.shape[0])
    for row in range(high.shape[1] - 1, -1, -1):
        held = np.maximum(held * 0.982, ledge[:, row])
        run[:, row] = held
    patches = np.clip(0.5 + 0.5 * wandering(x, y, size=0.075, seed=33), 0, 1)
    dirt = (0.95 * hollow + 0.42 * run * streaks) * (0.45 + 0.75 * patches) + 0.12 * patches
    return np.clip(dirt, 0, 1) * eased(0.0015, 0.0080, from_break)


def walled(x, y, z):
    """How much dirt there is on a wall, by how deep it lies."""
    return 0.06 + 0.62 * eased(0.050, 0.020, z) * np.clip(0.60 + 0.25 * wandering(x, y, z, size=0.05, seed=35), 0, 1)


CLEAN, WARM, DARK, FRESH = (np.array(color) / 255 for color in ((244, 239, 229), (199, 166, 121), (96, 79, 61), (250, 248, 243)))


def coloring(dirt, x, y, z=0.0, bedded: float = 1.0):
    """The colour of the stone at some places under so much dirt, and how rough it is: warmer and duller where it lies, dark at its thickest."""
    dirt = np.clip(dirt + 0.10 * dirt * wandering(x, y, z, size=0.0022, seed=43, octaves=2), 0, 1)[..., None]
    # The bed the block was cut from runs through it in faint grey, a little aslant, and the grain is that of coarse salt.
    bed = wandering(0.16 * x + 0.05 * y, y, 0.4 * z, size=0.030, seed=41)[..., None]
    salt = wandering(x, y, z, size=0.0026, seed=42, octaves=2)[..., None]
    color = CLEAN * (1 - 0.10 * bedded * eased(0.15, 0.9, bed) - 0.022 * salt)
    color = color + (WARM - color) * eased(0.0, 0.62, dirt) * 0.85
    return color + (DARK - color) * eased(0.55, 1.0, dirt) * 0.8, 0.50 + 0.38 * dirt


def drawn(values):
    """Values by x and by y upward as a drawing to wear, the top row first."""
    values = np.broadcast_to(values, (*values.shape[:2], 3))
    return texture(io.image(np.ascontiguousarray(np.clip(values, 0, 1).transpose(1, 0, 2)[::-1]).astype("f4")), *values.shape[:2])


def _sheet():
    """The colour and the roughness of the whole skin of the stone, field by field, by x and by y upward."""
    across, up = (round(side / DOT) for side in SHEET)
    color, rough = np.full((across, up, 3), CLEAN), np.full((across, up, 1), 0.5)
    # Where the front turns away into a wall it is as dirty as the wall is at that depth, so that the two meet unseen.
    high = heights()
    level = blurred(1 / np.sqrt(1 + sum(part ** 2 for part in np.gradient(high, FINE))), 0.0012)
    from_front = stain(high, nearest_break())
    from_wall = walled(*places(), high) * eased(0.0015, 0.0080, nearest_break())
    from_front = (from_wall + (from_front - from_wall) * eased(0.55, 0.93, level)).astype("f4")
    for name, field in CHARTS.items():
        part = tuple(slice(max(round((start - GAP / 2) / DOT), 0), round((start + size + GAP / 2) / DOT)) for start, size in zip(field.corner, field.size))
        first, second = np.meshgrid(*((np.arange(*each.indices(whole)[:2]) + 0.5) * DOT - start for each, whole, start in zip(part, (across, up), field.corner)), indexing="ij")
        x, y, z = {"front": (first, second, 0), "back": (first * WIDE / field.size[0], second * HIGH / field.size[1], 0), "left": (0, second, first), "right": (WIDE, second, first),
                   "up": (first, HIGH, second), "down": (first, 0, second), "broken": (first, second, 0)}[name]
        x, y, z = x + LEFT, y + FOOT, z - BEHIND
        if name == "front":
            dirt = between(from_front, (LEFT, FOOT), FINE, x, y)
        elif name == "broken":
            # What the break laid bare is clean, and glitters.
            salt = wandering(x, y, size=0.0030, seed=44, octaves=3)[..., None]
            color[part], rough[part] = FRESH * (1 - 0.045 * np.abs(salt)), 0.62
            continue
        else:
            dirt = walled(x, y, z) + (0.30 if name == "back" else 0)
        color[part], rough[part] = coloring(dirt, x, y, z, name == "front")
    return color, rough


@cache
def marble():
    """The stuff of the stone: one drawing of its stain reaches both its colour and its roughness."""
    color, rough = _sheet()
    return material(color_texture=drawn(color), roughness=1, roughness_texture=drawn(rough), specular=0.5)
