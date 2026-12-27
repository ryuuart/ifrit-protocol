"""An enamelled house number, all of it said by how far away an edge is.

Glass is fused on iron in two coats. It lies thick in the field and thin where it rolls over the rim, so the iron shows dark through it there. The blue
was wiped off along a stencil. Where a screw has chipped it to the iron, rust starts, and dies away as it gets farther from the hole.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import cache
from math import exp

from sigil import Path, Transform, kit
from sigil.color import with_alpha
from sigil.compositor import solid, stack
from sigil.fills import distance, turbulence
from sigil.masks import mask
from sigil.paths import union
from sigil.text import layout

WIDE, HIGH = 660, 400
BLUE, EDGE, WHITE, CHIP, IRON = "#17469e", "#0b2560", "#f6f3e9", "#cfcabb", "#2e2b29"
WALL = "#d5cdbc"
PLATE = Path.rounded_rect(50, 40, WIDE - 100, HIGH - 80, 26)
HOLES = [(82, 200), (WIDE - 82, 200)]


@cache
def figures(said: str = "28") -> Path:
    """The number, as the outline of what it fills, in the middle of the plate."""
    drawn = union(layout(said, font_family=kit.SANS, font_weight=700, font_size=258, letter_spacing=-6).outline())
    x, y, wide, high = drawn.bounds()
    return drawn.transformed(Transform.translate(WIDE / 2 - x - wide / 2, HIGH / 2 - y - high / 2))


def fading(color, reach: float, strength: float = 1.0):
    """Stops for a colour that is strongest at an edge and falls off with no end that is seen."""
    return [(with_alpha(color, strength * exp(-4.5 * share / 8) * (1 - share / 8)), share / 8 * reach) for share in range(9)]


FIELD = [(BLUE, -34), ("#1a4aa6", -24), ("#174296", -15), (EDGE, -12), (WHITE, -12), (WHITE, -5), (CHIP, -2.4), (IRON, -0.8), (IRON, 0),
         ("transparent", 0)]
NUMBER = [(WHITE, -5), ("#ece8dc", -1.0), (EDGE, -0.2), (with_alpha(EDGE, 0.55), 1.2), (with_alpha(EDGE, 0), 7)]
RUST = [("#1a1210", -1), ("#4a1d0c", 1), ("#8a3a12", 5), (with_alpha("#b4601f", 0.75), 13), (with_alpha("#c98a4a", 0.35), 26),
        (with_alpha("#c98a4a", 0), 44)]


def holes() -> Path:
    return union(*(Path.circle(x, y, 6) for x, y in HOLES))


def sign(wall: bool = True):
    """The plate on its wall: one list of stops for each outline, and a noise that the rust is broken by."""
    rust = distance(holes(), *RUST)
    eaten = turbulence(("black", 0.40), ("white", 0.54), type="fractalNoise", base_frequency=(0.075, 0.03), num_octaves=5, seed=6)
    behind = [solid(WALL), distance(PLATE, *fading("#1b140c", 30, 0.55), x=3, y=9)] if wall else [solid(IRON)]
    return stack(
        *behind, distance(PLATE, *FIELD), distance(figures(), *NUMBER),
        mask(rust, stack(eaten, distance(holes(), ("white", 0), ("white", 3), (with_alpha("white", 0), 12)),
                  distance(PLATE, ("transparent", -7), ("black", 0))), mode="luminance", size=(WIDE, HIGH)))


EDGES: dict[str, Callable[[], Path]] = {"rim": lambda: PLATE, "figures": figures, "hole": holes}


def nearest(x: float, y: float) -> tuple[str, float, float, float]:
    """The edge of the sign nearest to a place: whose it is, where, and how far it is, less than nothing inside."""
    found = {name: edge().nearest(x, y) for name, edge in EDGES.items()}
    name = min(found, key=lambda each: found[each][3])
    near_x, near_y, _, gap = found[name]
    return name, near_x, near_y, -gap if EDGES[name]().contains(x, y) else gap
