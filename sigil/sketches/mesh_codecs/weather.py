"""What time did to the marble, as drawings laid flat over the carving from the front: found from how high the carving is, not painted.

Water runs down from whatever stands forward and dries in whatever lies back, so one drawing of that reaches both the colour of
the stone and how rough it is. What flaked off when it broke is clean.
"""

from functools import cache

import numpy as np

from sigil import io
from sigil.world import material, texture

from mesh_codecs.relief import FINE, FOOT, LEFT, eased, heights
from mesh_codecs.stone import nearest_break, noise


def blurred(values, by: float):
    """An array with every value spread over so many metres."""
    grown = np.pad(values, 60, mode="edge")
    waves = [np.fft.fftfreq(count) for count in grown.shape]
    fall = [np.exp(-2 * (np.pi * wave * by / FINE) ** 2) for wave in waves]
    return np.fft.ifft2(np.fft.fft2(grown) * fall[0][:, None] * fall[1][None, :]).real[60:-60, 60:-60]


def flat_places(points):
    """Where on such a drawing each point of the stone is, from its top left."""
    across, up = heights().shape
    return np.column_stack([(points[:, 0] - LEFT) / (across * FINE), 1 - (points[:, 1] - FOOT) / (up * FINE)])


def stain(high, from_break):
    """How much dirt there is at every place of a carving, from 0 to 1, by how high it is and how far off it broke."""
    solid = (high > 0.01).astype(float)
    high = np.maximum(high, 0)
    axes = LEFT + FINE * np.arange(high.shape[0]), FOOT + FINE * np.arange(high.shape[1]), [0.0]
    # How high the stone is round each place, of what of it is stone.
    round_it, far_round = (blurred(high * solid, by) / np.maximum(blurred(solid, by), 0.05) for by in (0.0045, 0.018))
    hollow = eased(0.0002, 0.0060, round_it - high) + 0.8 * eased(0.0, 0.014, far_round - high)
    # What is above drips: each place has some of what the one over it had, more in some streaks than in others.
    streaks = eased(-0.10, 0.75, noise((axes[0], axes[1] / 9, [0.0]), 0.006, 31)[..., 0] + 0.6 * noise((axes[0], axes[1] / 5, [0.0]), 0.021, 32)[..., 0])
    ledge = eased(0.10, 0.9, np.gradient(blurred(high, 0.0025), FINE, axis=1))        # where the stone stands forward above a place
    run, held = np.zeros_like(high), np.zeros(high.shape[0])
    for row in range(high.shape[1] - 1, -1, -1):
        held = np.maximum(held * 0.982, ledge[:, row])
        run[:, row] = held
    patches = 0.5 + 0.5 * noise(axes, 0.085, 33)[..., 0] + 0.25 * noise(axes, 0.021, 34)[..., 0]
    dirt = (0.95 * hollow + 0.42 * run * streaks) * (0.45 + 0.75 * patches) + 0.12 * patches
    return np.clip(dirt, 0, 1) * eased(0.0015, 0.0080, from_break)


def coloring(dirt):
    """The colour of the stone under so much dirt, and how rough it is: warmer and duller where it lies, dark at its thickest."""
    dirt = dirt[..., None]
    axes = LEFT + FINE * np.arange(dirt.shape[0]), FOOT + FINE * np.arange(dirt.shape[1])
    # The bed the block was cut from runs through it in faint grey, a little aslant.
    bed = noise((axes[0] * 0.16, axes[1], [0.0]), 0.022, 41) + 0.5 * noise((axes[0] * 0.3, axes[1], [0.0]), 0.008, 42)
    clean, warm, dark = (np.array(color) / 255 for color in ((244, 239, 229), (199, 166, 121), (96, 79, 61)))
    color = clean * (1 - 0.09 * eased(0.25, 1.0, bed))
    color = color + (warm - clean) * eased(0.0, 0.62, dirt) * 0.85
    return color + (dark - color) * eased(0.55, 1.0, dirt) * 0.8, 0.50 + 0.38 * dirt


def drawn(values):
    """Values by x and by y upward as a drawing to wear, the top row first."""
    values = np.broadcast_to(values, (*values.shape[:2], 3))
    return texture(io.image(np.ascontiguousarray(np.clip(values, 0, 1).transpose(1, 0, 2)[::-1]).astype("f4")), *values.shape[:2])


@cache
def marble():
    """The stuff of the stone: one drawing of its stain reaches both its colour and its roughness."""
    color, rough = coloring(stain(heights(), nearest_break()))
    return material(color_texture=drawn(color), roughness=1, roughness_texture=drawn(rough), specular=0.5)


def spread(on_texture, values, across: int, up: int):
    """Numbers given at points as rows of a drawing, each where its point is on a texture, and between them what is nearest about."""
    values = np.asarray(values, float).reshape(len(on_texture), -1)
    column, row = ((on_texture[:, place] * size).astype(int).clip(0, size - 1) for place, size in ((0, across), (1, up)))
    cell, count = row * across + column, up * across
    weight = np.bincount(cell, minlength=count).astype(float)
    total = np.stack([np.bincount(cell, values[:, part], count) for part in range(values.shape[1])], axis=1)
    weight, total = weight.reshape(up, across), total.reshape(up, across, -1)
    for _ in range(24):                                     # what has none takes it of its neighbours
        empty = weight == 0
        if not empty.any():
            break
        near = sum(np.roll(weight, way, axis) for axis in (0, 1) for way in (-1, 1))
        sums = sum(np.roll(total, way, axis) for axis in (0, 1) for way in (-1, 1))
        weight, total = np.where(empty, near, weight), np.where(empty[..., None], sums, total)
    return total / np.maximum(weight, 1e-9)[..., None]


def laid(on_texture, values, across: int, up: int):
    """The same as a drawing to wear."""
    picture = spread(on_texture, values, across, up)
    if picture.shape[2] == 1:
        picture = np.repeat(picture, 3, axis=2)
    return texture(io.image(np.ascontiguousarray(np.clip(picture, 0, 1)).astype("f4")), across, up)
