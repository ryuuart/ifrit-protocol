"""The wind of the harbour: one function of a place and a time, that everything on the quay and over the roofs is blown by.

It is air that moves and no push. What it does to a thing goes by how much
faster it is than the thing, ``hold * (air - velocity)``, so that a thing
goes no faster than the air and ``hold`` says only how soon it is taken
along. ``wind()`` is a push, which goes by the place alone, and is read
here for the eddies.
"""

import numpy as np

from sigil import physics
from sigil.motion import noise
from sigil.physics import Array, Force

METRE = 80.0                    # units of the page to a metre, on the quay
FAR = 9.0                       # and as far off as the roofs are
GRAVITY = 9.81 * METRE
BREEZE = 4.6                    # metres a second, from the sea
GUSTS, PACE = 0.13, 6.5         # how many gusts to a metre, and how fast they go by
EDDIES = physics.wind(1.5, frequency=0.38, seed=3)


def breeze(across: Array, time: float) -> Array:
    """How fast the air goes at each place along the quay, in metres a second: the breeze, with the gusts that come in with it."""
    return BREEZE * (1 + 0.85 * np.clip(1.7 * noise((across - PACE * time) * GUSTS, seed="gust") + 0.1, -0.75, 1.2))


def air(places: Array, time: float) -> Array:
    """Which way the air goes at each place, in metres and metres a second: the breeze, and eddies that drift along with it."""
    moving = EDDIES(places - (5.0 * time, 0), places)
    moving[:, 0] += breeze(places[:, 0], time)
    return moving


def blown(body: physics.Points, hold: float, metre: float = METRE) -> tuple[Force, Force]:
    """The wind on a body: the drag of the air on it, and that same air going by."""
    return physics.drag(hold), lambda places, speeds: hold * metre * air(places / metre, body.time)


def smooth(low: float, high: float, value: object) -> np.ndarray:
    share = np.clip((np.asarray(value, dtype=float) - low) / (high - low), 0, 1)
    return share * share * (3 - 2 * share)


