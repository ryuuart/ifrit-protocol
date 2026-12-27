"""One log and three saws. The year rings, the rays and the pores are the same in every board; only the way that the saw met them is another.

A ring is pale where the tree grew fast in spring and dark where it grew slowly after, and goes back to pale at one stroke. Rays run out from the pith.
Pores are pipes along the trunk, in the pale of each ring.
"""

from __future__ import annotations

from sigil import Transform
from sigil.compositor import layer, stack
from sigil.fills import grain, rays, rings, stripes, turbulence
from sigil.filters import displacement_map

YEAR = 11.0                                                     # how wide a ring is, in units
SPRING, SUMMER, RAY, PORE = "#d3a56c", "#a26f3d", "#ecd2a0", "#4a2b14"
GROWN = [(SPRING, 0.34), ("#cb9b61", 0.20), ("#be8b52", 0.18), ("#b07d46", 0.14), (SUMMER, 0.14)]


def year(scale: float = 1.0):
    return [(color, share * YEAR * scale) for color, share in GROWN]


def uneven(fill, by: float, frequency=0.011, seed: int = 3):
    """Trees do not grow by compasses."""
    return displacement_map(fill, turbulence(type="fractalNoise", base_frequency=frequency, num_octaves=2, seed=seed), scale=by)


def across(x: float, y: float):
    """The end of the log: rings about the pith, rays out of it, and pores as dots."""
    pores = turbulence((PORE + "cc", 0.27), ("transparent", 0.32), type="fractalNoise", base_frequency=0.55, num_octaves=1, seed=9)
    return stack(uneven(rings(*year(), softness=1.6, x=x, y=y), 26), rays(("transparent", 0.90), (RAY + "b0", 0.10), count=96, x=x, y=y), pores)


def flat(x: float, y: float, pull: float = 7.0):
    """Sawn beside the pith: the saw meets a ring at so little an angle that it is drawn out into a tongue."""
    tongue = stack(layer(rings(*year(1.25), softness=2.0, x=x, y=y / pull), transform=Transform.scale(1, pull)))
    return stack(uneven(tongue, 30, (0.012, 0.005), 6), pores())


def lines():
    """The rings alone, cut on the quarter: straight, and as far apart as they grew."""
    return uneven(stripes(*year(), softness=1.6, angle="90deg"), 16, (0.012, 0.004))


def pores():
    return layer(turbulence((PORE + "c0", 0.27), ("transparent", 0.33), type="fractalNoise", base_frequency=(0.8, 0.045), num_octaves=2, seed=9))


def flecks(color: str = RAY + "e0", clear: str = "transparent"):
    """The rays, met along their length by a saw that ran beside them: pale ribbons that lean across the grain."""
    return layer(turbulence((clear, 0.585), (color, 0.615), type="fractalNoise", base_frequency=(0.012, 0.095), angle="-13deg", num_octaves=2,
                            seed=5))


GROWTH = {
    "Year rings": lambda: lines(),
    "+ pores": lambda: stack(lines(), pores()),
    "+ rays": lambda: stack(lines(), pores(), flecks()),
    "+ wear": lambda: grain(stack(lines(), pores(), flecks()), amount=0.10, size=(1.4, 46)),
}


def quarter():
    return GROWTH["+ wear"]()
