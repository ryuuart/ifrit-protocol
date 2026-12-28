"""The stone the sheet is about: the carving given a back and the weather, broken in five by rule, each piece skinned by itself.

Every two pieces that touch are parted by one rough surface, the same for both, so that they fit.
"""

from functools import cache

import numpy as np

from mesh_codecs.relief import FINE, FOOT, LEFT, greater, heights
from mesh_codecs.skin import Skin, bodies, skin

CELL = 2 * FINE                         # how far apart the places of the field are
BEHIND, BEFORE = -0.0072, 0.1044        # how far back and how far forward it reaches
#: The piece round each of these places in the plan is what lies nearer to it than to any other.
SEEDS = {"foot": (-0.050, 0.096), "right": (0.180, 0.330), "crown": (-0.030, 0.480), "volute": (0.232, 0.090), "left": (-0.264, 0.306)}
#: How far each stands from where it belongs, so that the breaks are seen.
APART = {"foot": (0, 0, 0), "right": (0.012, 0.009, 0), "crown": (-0.003, 0.016, 0), "volute": (0.013, 0, 0), "left": (-0.020, 0.008, 0)}


def noise(axes, size: float, seed: int):
    """Values between -1 and 1 that wander over lengths of ``size``, on the lattice of three axes."""
    chance = np.random.default_rng(seed)
    places = [np.asarray(axis) / size for axis in axes]
    lows = [int(np.floor(place.min())) for place in places]
    counts = [int(np.floor(place.max())) - low + 2 for place, low in zip(places, lows)]
    # The knots are numbered from one corner far away, so that a part of the lattice has the same noise as the whole.
    values = chance.random((64, 64, 64), "f4")[np.ix_(*((low + np.arange(count)) % 64 for low, count in zip(lows, counts)))] * 2 - 1
    for place, low, count in zip(places, lows, counts):
        cell = np.floor(place).astype(int)
        share = place - cell
        share = share * share * (3 - 2 * share)
        weights = np.zeros((len(place), count), "f4")
        row = np.arange(len(place))
        weights[row, cell - low], weights[row, cell - low + 1] = 1 - share, share
        values = np.moveaxis(np.tensordot(weights, values, (1, 0)), 0, -1)      # each axis in turn comes round to its own place
    return values


class Block:
    """The field of the whole stone over some of its lattice, under 0 inside, and what is needed to break it there."""

    def __init__(self, milled: bool = False) -> None:
        high = heights()
        if milled:
            high = high[::-1]                               # from the other side, whole, as a mill is given it
        high = high[::2, ::2]
        self.axes = (LEFT + CELL * np.arange(high.shape[0]), FOOT + CELL * np.arange(high.shape[1]), np.arange(BEHIND, BEFORE, CELL))
        x, y, z = (axis.reshape([-1 if place == at else 1 for at in range(3)]).astype("f4") for place, axis in enumerate(self.axes))
        self.places = x, y, z
        high = high[..., None]
        if milled:
            # What a round cutter leaves between two of its passes.
            high = high + 0.0004 * np.abs(np.sin(np.pi * y / PASS)) - 0.0002
        else:
            high = high - 0.0007 * np.clip(noise((self.axes[0], self.axes[1], [0.0]), 0.040, 5) + 0.2, 0, 1) - 0.0005 * noise((self.axes[0], self.axes[1], [0.0]), 0.013, 6)
        slope = np.sqrt(1 + sum(part ** 2 for part in np.gradient(high[..., 0], CELL)))[..., None]
        # The back is only roughed out, in furrows of a point driven slantwise.
        back = 0.0016 * np.abs(np.sin(260 * (x + 0.7 * y))) - 0.0008
        self.field = greater((z - high) / slope, back - z, 0.003).astype("f4")
        self.rough = (0.016 * noise(self.axes, 0.080, 11) + 0.0060 * noise(self.axes, 0.026, 12) + 0.0021 * noise(self.axes, 0.0095, 13)).astype("f4")
        self.spall = np.clip(noise(self.axes, 0.030, 21) - 0.1, 0, 1).astype("f4") * 0.011 + 0.0020

    def deep(self, points):
        """How far within the whole stone each place is, for places that lie on the lattice's own part of space."""
        corner = [np.clip(np.round((points[:, place] - axis[0]) / CELL).astype(int), 0, len(axis) - 1) for place, axis in enumerate(self.axes)]
        return -self.field[tuple(corner)]

    def parting(self, name: str):
        """How far every place is from one piece of the stone, under 0 where it belongs to it."""
        x, y, z = self.places
        names, away = list(SEEDS), None
        for other in names:
            if other == name:
                continue
            one, two = np.array(SEEDS[name]), np.array(SEEDS[other])
            step = (two - one) / np.linalg.norm(two - one)
            middle = (one + two) / 2
            sign = 1 if names.index(name) < names.index(other) else -1
            plane = (x - middle[0]) * step[0] + (y - middle[1]) * step[1] + sign * (self.rough + 0.10 * (z - 0.03)) + 0.0006
            away = plane if away is None else np.maximum(away, plane)
        return away

    def piece(self, name: str) -> Skin:
        """One piece of the stone, its edges flaked here and there along the break."""
        away = self.parting(name)
        near = away < 0.012
        # Only the part of the lattice that holds it is gone over.
        part = tuple(slice(max(int(np.flatnonzero(near.any(tuple(other for other in range(3) if other != axis))).min()) - 2, 0),
                           int(np.flatnonzero(near.any(tuple(other for other in range(3) if other != axis))).max()) + 3) for axis in range(2))
        field = greater(self.field[part], away[part], self.spall[part])
        field = np.pad(field, 1, constant_values=1.0)
        start = [axis[each.start or 0] - CELL for axis, each in zip(self.axes, (*part, slice(0, None)))]
        return bodies(skin(field, np.array(start), CELL), 0.12)


PASS = 0.0045                           # how far apart the passes of the mill are


@cache
def whole() -> Block:
    """The stone before it broke."""
    return Block()


@cache
def pieces() -> dict[str, Skin]:
    """The five of them, by name, each where it belongs. The volute at the right was never found, and is cut anew after the one at the left."""
    stone, mill = whole(), Block(milled=True)
    return {name: (mill if name == "volute" else stone).piece(name) for name in SEEDS}


@cache
def nearest_break():
    """For every place of the plan, how far it is from the nearest break at the height of the carving, for what is chipped there."""
    axes = (LEFT + FINE * np.arange(heights().shape[0]), FOOT + FINE * np.arange(heights().shape[1]))
    x, y = np.meshgrid(*axes, indexing="ij")
    away = np.sort([np.hypot(x - at[0], y - at[1]) for at in SEEDS.values()], axis=0)
    rough = 0.016 * noise((*axes, [0.045]), 0.080, 11)[..., 0] + 0.0060 * noise((*axes, [0.045]), 0.026, 12)[..., 0]
    return np.abs((away[1] - away[0]) / 2 + rough)
