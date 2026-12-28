"""The specimen of the sheet: one leaf of acanthus off another stone, broken through its stalk, and what the kinds of file hold of it."""

from functools import cache

import numpy as np

from mesh_codecs.relief import FINE, FOOT, LEFT, Carving, acanthus, eased, greater, softened
from mesh_codecs.skin import Skin, bodies, skin
from mesh_codecs.stone import CELL, noise
from mesh_codecs.weather import blurred, coloring, flat_places, stain



@cache
def carved():
    """How high the leaf is over its plan, its tip curling forward."""
    carving = Carving()
    acanthus(carving, (0, 0.0), 0, 0.232, 0.080, 0, 0.024, 0.036)
    return softened(carving.height, 2)


def broken(x):
    """How far up the break runs at each place across."""
    return 0.026 + 0.10 * x


@cache
def leaf() -> Skin:
    """The leaf as a closed surface, its break on the ground at nothing and its stalk upright."""
    high = carved()[::2, ::2]
    axes = LEFT + CELL * np.arange(high.shape[0]), FOOT + CELL * np.arange(high.shape[1]), np.arange(-0.0072, 0.0828, CELL)
    x, y, z = (axis.reshape([-1 if place == at else 1 for at in range(3)]) for place, axis in enumerate(axes))
    high = high[..., None] - 0.0005 * noise((axes[0], axes[1], [0.0]), 0.013, 7)
    slope = np.sqrt(1 + sum(part ** 2 for part in np.gradient(high[..., 0], CELL)))[..., None]
    # Its back follows its front, so that it is as thick all over and its tip stands free.
    solid = (carved() > 0.005).astype(float)
    behind = (blurred(np.maximum(carved(), 0) * solid, 0.010) / np.maximum(blurred(solid, 0.010), 0.05))[::2, ::2, None]
    back = np.maximum(behind - 0.021, 0) + 0.0012 * np.abs(np.sin(260 * (x + 0.7 * y)))
    rough = 0.0055 * noise(axes, 0.024, 51) + 0.0024 * noise(axes, 0.008, 52)
    field = greater(greater((z - high) / slope, back - z, 0.003), (broken(x) - y + rough + 0.25 * (z - 0.02)) * 0.97, 0.0012)
    middle = np.array([0, float(broken(0)), 0])
    return bodies(skin(np.pad(field.astype("f4"), 1, constant_values=1.0), np.array([axis[0] for axis in axes]) - CELL - middle, CELL), 0.2)


def places_on_drawing(points):
    """Where each point of the leaf is on a drawing laid flat over it from the front."""
    return flat_places(points + (0, float(broken(0)), 0))


@cache
def stained():
    """The leaf's own colour and roughness over its plan: the stain, and the lichen that grew where the rain stands on it."""
    axes = LEFT + FINE * np.arange(carved().shape[0]), FOOT + FINE * np.arange(carved().shape[1]), [0.0]
    dirt = stain(carved(), np.broadcast_to(np.abs(axes[1] - broken(0)), carved().shape))
    color, rough = coloring(np.clip(1.5 * dirt, 0, 1))
    # A colony is a round that has grown from one place, thin in its middle and thick at its edge.
    chance, ragged = np.random.default_rng(12), 0.0012 * noise(axes, 0.0036, 63)[..., 0]
    x, y = np.meshgrid(*axes[:2], indexing="ij")
    for tint, count, largest in (((0.66, 0.68, 0.58), 46, 0.0085), ((0.80, 0.60, 0.26), 26, 0.0055)):
        for at_x, at_y, large in zip(chance.uniform(-0.065, 0.065, count), chance.uniform(0.03, 0.24, count), chance.uniform(0.25, 1, count) ** 1.5 * largest):
            from_edge = large - np.hypot(x - at_x, y - at_y) + ragged
            grown = (eased(0, 0.0008, from_edge) * (0.45 + 0.45 * eased(0.0040, 0.0008, from_edge)))[..., None]
            color, rough = color + (np.array(tint) - color) * grown, rough + (0.95 - rough) * grown
    return color, rough


@cache
def colors():
    """The colour of the stone at each point of the leaf, a byte a channel, red, green, blue and whole."""
    color, places = stained()[0], places_on_drawing(leaf().points)
    across, up = color.shape[:2]
    column, row = (places[:, 0] * across).astype(int).clip(0, across - 1), ((1 - places[:, 1]) * up).astype(int).clip(0, up - 1)
    return np.column_stack([np.round(255 * np.clip(color[column, row], 0, 1)), np.full(len(places), 255)]).astype("u1")
