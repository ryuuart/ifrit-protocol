"""The stone the sheet is about: the carving given a back and the weather, broken in five by rule, each piece skinned by itself.

Every two pieces that touch are parted by one rough surface, the same for both, so that they fit.
"""

from functools import cache

import numpy as np

from mesh_codecs.noise import between, noise, wandering
from mesh_codecs.relief import FINE, FOOT, LEFT, greater, heights, places
from mesh_codecs.skin import Skin, bodies, settled, skin

CELL = 2 * FINE                         # how far apart the places of the field are
BEHIND, BEFORE = -0.0072, 0.1044        # how far back and how far forward it reaches
#: The piece round each of these places in the plan is what lies nearer to it than to any other.
SEEDS = {"foot": (-0.050, 0.096), "right": (0.180, 0.330), "crown": (-0.030, 0.480), "volute": (0.232, 0.090), "left": (-0.264, 0.306)}
#: How far each stands from where it belongs, so that the breaks are seen.
APART = {"foot": (0, 0, 0), "right": (0.012, 0.009, 0), "crown": (-0.003, 0.016, 0), "volute": (0.013, 0, 0), "left": (-0.020, 0.008, 0)}


class Block:
    """The whole stone as a field that is under 0 inside it, on the lattice it is skinned from and at any place between, and what breaks it."""

    def __init__(self, milled: bool = False) -> None:
        high = heights()
        x, y = places()
        if milled:
            # From the other side, whole, as a mill is given it, and with what a round cutter leaves between two of its passes.
            high = high[::-1] + RIDGE * np.abs(np.sin(np.pi * y / PASS)) - RIDGE / 2
        else:
            high = high - 0.00035 * wandering(x, y, size=0.036, seed=5) - 0.0010 * np.clip(wandering(x, y, size=0.022, seed=6, octaves=3) - 0.45, 0, 1)
        self.high = high.astype("f4")
        self.slopes = [part.astype("f4") for part in np.gradient(self.high, FINE)]
        self.axes = LEFT + CELL * np.arange(high[::2].shape[0]), FOOT + CELL * np.arange(high[:, ::2].shape[1]), np.arange(BEHIND, BEFORE, CELL)
        self.corner = [axis[0] for axis in self.axes]
        self.rough = (0.016 * noise(self.axes, 0.080, 11) + 0.0060 * noise(self.axes, 0.026, 12) + 0.0021 * noise(self.axes, 0.0095, 13)).astype("f4")
        self.spall = np.clip(noise(self.axes, 0.030, 21) - 0.1, 0, 1).astype("f4") * 0.011 + 0.0020

    def field(self, x, y, z, high, slopes):
        """How far outside the stone a place is, where the carving is so high over it and as steep as that."""
        # The back is only roughed out, in furrows of a point driven slantwise.
        back = 0.0016 * np.abs(np.sin(260 * (x + 0.7 * y))) - 0.0008
        return greater((z - high) / np.sqrt(1 + slopes[0] ** 2 + slopes[1] ** 2), back - z, 0.003)

    def outside(self, points):
        """How far outside the whole stone each of some places is, under 0 within it."""
        x, y, z = points.T
        return self.field(x, y, z, *(between(self.high, (LEFT, FOOT), FINE, x, y), [between(slope, (LEFT, FOOT), FINE, x, y) for slope in self.slopes]))

    def parting(self, name: str, x, y, z, rough):
        """How far places are from one piece of the stone, under 0 where they belong to it, by how rough the break is there."""
        names, away = list(SEEDS), None
        for other in names:
            if other == name:
                continue
            one, two = np.array(SEEDS[name]), np.array(SEEDS[other])
            step = (two - one) / np.linalg.norm(two - one)
            middle = (one + two) / 2
            sign = 1 if names.index(name) < names.index(other) else -1
            plane = (x - middle[0]) * step[0] + (y - middle[1]) * step[1] + sign * (rough + 0.10 * (z - 0.03)) + 0.0006
            away = plane if away is None else np.maximum(away, plane)
        return away

    def beyond(self, name: str, points):
        """How far outside one piece of the stone each of some places is, by the same rule as the lattice has it."""
        x, y, z = points.T
        rough, spall = (between(values, self.corner, CELL, x, y, z) for values in (self.rough, self.spall))
        return greater(self.outside(points), self.parting(name, x, y, z, rough), spall)

    def piece(self, name: str) -> Skin:
        """One piece of the stone, its edges flaked here and there along the break."""
        x, y, z = (axis.reshape([-1 if place == at else 1 for at in range(3)]).astype("f4") for place, axis in enumerate(self.axes))
        away = self.parting(name, x, y, z, self.rough)
        near = away < 0.012
        # Only the part of the lattice that holds it is gone over.
        part = tuple(slice(max(int(np.flatnonzero(near.any(tuple(other for other in range(3) if other != axis))).min()) - 2, 0),
                           int(np.flatnonzero(near.any(tuple(other for other in range(3) if other != axis))).max()) + 3) for axis in range(2))
        whole = self.field(x[part[0]], y[:, part[1]], z, self.high[::2, ::2][part][..., None], [slope[::2, ::2][part][..., None] for slope in self.slopes])
        field = np.pad(greater(whole, away[part], self.spall[part]).astype("f4"), 1, constant_values=1.0)
        start = [axis[each.start or 0] - CELL for axis, each in zip(self.axes, (*part, slice(0, None)))]
        # The lattice says what joins what, and is too coarse for a rim: each point then goes the rest of the way by the rule itself.
        return settled(bodies(skin(field, np.array(start), CELL), 0.12), lambda points: self.beyond(name, points), CELL)


PASS, RIDGE = 0.0045, 0.0004            # how far apart the passes of the mill are, and how high the ridge is that it leaves between two


@cache
def whole() -> Block:
    """The stone before it broke."""
    return Block()


@cache
def mill() -> Block:
    """The stone as the mill was given it, mirrored and whole."""
    return Block(milled=True)


@cache
def pieces() -> dict[str, Skin]:
    """The five of them, by name, each where it belongs. The volute at the right was never found, and is cut anew after the one at the left."""
    return {name: (mill() if name == "volute" else whole()).piece(name) for name in SEEDS}


@cache
def nearest_break():
    """For every place of the plan, how far it is from the nearest break at the height of the carving, for what is chipped there."""
    axes = (LEFT + FINE * np.arange(heights().shape[0]), FOOT + FINE * np.arange(heights().shape[1]))
    x, y = np.meshgrid(*axes, indexing="ij")
    away = np.sort([np.hypot(x - at[0], y - at[1]) for at in SEEDS.values()], axis=0)
    rough = 0.016 * noise((*axes, [0.045]), 0.080, 11)[..., 0] + 0.0060 * noise((*axes, [0.045]), 0.026, 12)[..., 0]
    return np.abs((away[1] - away[0]) / 2 + rough)
