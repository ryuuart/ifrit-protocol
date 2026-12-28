"""The specimen of the sheet: one leaf of acanthus off another stone, broken through its stalk, and what the kinds of file hold of it."""

from functools import cache

import numpy as np

from mesh_codecs.noise import between, noise, wandering
from mesh_codecs.relief import FINE, FOOT, LEFT, Carving, acanthus, eased, greater, places, softened
from mesh_codecs.skin import Skin, bodies, settled, skin
from mesh_codecs.stone import CELL
from mesh_codecs.weather import blurred, coloring, stain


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
    axes = LEFT + CELL * np.arange(carved()[::2].shape[0]), FOOT + CELL * np.arange(carved()[:, ::2].shape[1]), np.arange(-0.0072, 0.0828, CELL)
    corner = [axis[0] for axis in axes]
    high = (carved() - 0.0003 * wandering(*places(), size=0.024, seed=7)).astype("f4")
    slopes = np.gradient(high, FINE)
    # Its back follows its front, so that it is as thick all over and its tip stands free.
    solid = (carved() > 0.005).astype(float)
    behind = (blurred(np.maximum(carved(), 0) * solid, 0.010) / np.maximum(blurred(solid, 0.010), 0.05)).astype("f4")
    rough = 0.0055 * noise(axes, 0.024, 51) + 0.0024 * noise(axes, 0.008, 52)

    def field(x, y, z, high, along, up, behind, rough):
        """How far outside the leaf a place is, by how high it is there, how steep, how high its back and how rough its break."""
        back = np.maximum(behind - 0.021, 0) + 0.0012 * np.abs(np.sin(260 * (x + 0.7 * y)))
        return greater(greater((z - high) / np.sqrt(1 + along ** 2 + up ** 2), back - z, 0.003), (broken(x) - y + rough + 0.25 * (z - 0.02)) * 0.97, 0.0012)

    def outside(points):
        x, y, z = points.T
        return field(x, y, z, *(between(values, (LEFT, FOOT), FINE, x, y) for values in (high, *slopes, behind)), between(rough, corner, CELL, x, y, z))

    x, y, z = (axis.reshape([-1 if place == at else 1 for at in range(3)]) for place, axis in enumerate(axes))
    lattice = field(x, y, z, *(values[::2, ::2, None] for values in (high, *slopes, behind)), rough)
    made = bodies(skin(np.pad(lattice.astype("f4"), 1, constant_values=1.0), np.array(corner) - CELL, CELL), 0.2)
    return settled(made, outside, CELL).moved((0, -float(broken(0)), 0))


def places_on_drawing(points):
    """Where each point of the leaf is on a drawing laid flat over it from the front, from its top left."""
    across, up = carved().shape
    return np.column_stack([(points[:, 0] - LEFT) / (across * FINE), 1 - (points[:, 1] + float(broken(0)) - FOOT) / (up * FINE)])


@cache
def stained():
    """The leaf's own colour and roughness over its plan: the stain, and the lichen that grew where the rain stands on it."""
    x, y = places()
    color, rough = coloring(np.clip(1.5 * stain(carved(), np.abs(y - broken(0))), 0, 1), x, y)
    # A colony is a round that has grown from one place, thin in its middle and thick at its edge.
    chance = np.random.default_rng(12)
    ragged = 0.0014 * wandering(x, y, size=0.0050, seed=63, octaves=3)
    for tint, count, largest in (((0.66, 0.68, 0.58), 46, 0.0085), ((0.80, 0.60, 0.26), 26, 0.0055)):
        for at_x, at_y, large in zip(chance.uniform(-0.065, 0.065, count), chance.uniform(0.03, 0.24, count), chance.uniform(0.25, 1, count) ** 1.5 * largest):
            from_edge = large - np.hypot(x - at_x, y - at_y) + ragged
            grown = (eased(0, 0.0008, from_edge) * (0.45 + 0.45 * eased(0.0040, 0.0008, from_edge)))[..., None]
            color, rough = color + (np.array(tint) - color) * grown, rough + (0.95 - rough) * grown
    # A side that runs away from the front has one dot for all its depth, so there the drawing goes over to what may be drawn out: plain stone.
    level = blurred(1 / np.sqrt(1 + sum(part ** 2 for part in np.gradient(carved(), FINE))), 0.0012)[..., None]
    side, share = coloring(np.full(x.shape, 0.22), 0, 0, 0)[0], eased(0.40, 0.88, level)
    return side + (color - side) * share, 0.6 + (rough - 0.6) * share


@cache
def colors():
    """The colour of the stone at each point of the leaf, a byte a channel, red, green, blue and whole."""
    x, y, _ = (leaf().points + (0, float(broken(0)), 0)).T
    color = np.column_stack([between(channel, (LEFT, FOOT), FINE, x, y) for channel in np.moveaxis(stained()[0], -1, 0)])
    return np.column_stack([np.round(255 * np.clip(color, 0, 1)), np.full(len(color), 255)]).astype("u1")
