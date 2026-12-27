"""One log and three saws. What the boards share is the year: a ring is as wide in each, and the pores lie in the pale of it.

A ring is pale where the tree grew fast in spring and dark where it grew slowly after, and goes back to pale at one stroke. Pores are pipes along the
trunk that a spring leaves, so they are drawn on the pale wood and the darker wood is laid over them. Rays are thin sheets that run out from the pith.
A saw meets them on end, on edge or along their length, and each of the three is a drawing of its own.

Every face is given its colours, so that a face in greys can say how high or how rough what is drawn in browns is.
"""

from __future__ import annotations

from typing import NamedTuple

from sigil import Transform
from sigil.compositor import layer, solid, stack
from sigil.fills import grain, rays, rings, stripes, turbulence
from sigil.filters import displacement_map

YEAR = 11.0                                                     # how wide a ring is, in units
GROWN = 0.36, 0.20, 0.18, 0.14, 0.12                            # a year, by its parts: the spring, and four that are each denser than the last
CLEAR = "transparent"


class Wood(NamedTuple):
    """What a face is drawn in: the wood of a spring, the four that follow, a pore, a ray on edge, and a ray along its length."""

    spring: str = "#d6aa72"
    later: tuple[str, ...] = ("#cb9b61", "#be8b52", "#b07d46", "#9c6a3a")
    pore: str = "#4a2b14"
    edge: str = "#6b431f"
    ray: str = "#f0d9ab"


OAK = Wood()


def year(wood: Wood = OAK):
    """A year as runs, clear in its spring, for the pores to be seen through."""
    return [(color, share * YEAR) for color, share in zip((CLEAR, *wood.later), GROWN)]


def uneven(fill, by: float, frequency=0.011, seed: int = 3):
    """Trees do not grow by compasses."""
    return displacement_map(fill, turbulence(type="fractalNoise", base_frequency=frequency, num_octaves=2, seed=seed), scale=by)


def pores(wood: Wood = OAK, frequency=(0.75, 0.035), seed: int = 9):
    """Pipes along the trunk: a noise that is drawn out, and cut at one level."""
    return turbulence((wood.pore, 0.31), (wood.pore + "00", 0.39), type="fractalNoise", base_frequency=frequency, num_octaves=2, seed=seed)


def across(x: float, y: float, wood: Wood = OAK):
    """The end of the log: rings about the pith, rays out of it on their edge, and in each spring the mouths of the pores."""
    return stack(solid(wood.spring), pores(wood, 0.5), uneven(rings(*year(wood), softness=1.6, x=x, y=y), 26),
                 rays((CLEAR, 0.90), (wood.ray + "a0", 0.10), count=96, x=x, y=y))


def flat(x: float, y: float, pull: float = 7.0, wood: Wood = OAK):
    """Sawn beside the pith: a ring is met at so little an angle that it is drawn out into a tongue, and a ray is cut through, to a short tick."""
    tongue = stack(layer(rings(*year(wood), softness=1.6, x=x, y=y / pull), transform=Transform.scale(1, pull)))
    ticks = turbulence((wood.edge + "00", 0.66), (wood.edge + "d0", 0.72), type="fractalNoise", base_frequency=(0.42, 0.055), seed=14)
    return stack(solid(wood.spring), pores(wood), uneven(tongue, 30, (0.012, 0.005), 6), ticks)


def lines(wood: Wood = OAK, *under):
    """The rings alone, cut on the quarter: straight, and as far apart as they grew."""
    return stack(solid(wood.spring), *under, uneven(stripes(*year(wood), softness=1.6, angle="90deg"), 16, (0.012, 0.004)))


#: How long and how high a fleck is, at what level its noise is cut, and how much of the wood it hides.
FLECKS = ((0.017, 0.105), 0.610, "b4"), ((0.032, 0.23), 0.645, "a0"), ((0.050, 0.55), 0.655, "80")


def flecks(wood: Wood = OAK, seed: int = 5):
    """The rays, met along their length by a saw that ran beside them: ribbons of three sizes that lean across the grain and thin away."""
    lay = [turbulence((wood.ray + "00", level), (wood.ray + strength, level + 0.06), type="fractalNoise", base_frequency=frequency, angle="-11deg",
                      seed=seed + at) for at, (frequency, level, strength) in enumerate(FLECKS)]
    return uneven(stack(*lay), 14, (0.03, 0.012), 8)


def quartered(wood: Wood = OAK, pores_seed: int = 9, rays_seed: int = 5):
    """All that a saw on the quarter meets: the rings, the pores in the pale of each, and the rays over both."""
    return stack(lines(wood, pores(wood, seed=pores_seed)), flecks(wood, rays_seed))


GROWTH = {"Year rings": lambda: lines(), "+ pores": lambda: lines(OAK, pores()), "+ rays": lambda: quartered(),
          "+ wear": lambda: grain(quartered(), amount=0.07, size=(1.4, 46))}


def quarter():
    return GROWTH["+ wear"]()
