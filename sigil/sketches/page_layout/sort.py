"""A sort: one piece of metal type, with the letter on its end the wrong way round. It is what the kit's rooms for bodies are shown with."""

from functools import cache
from math import pi

from sigil import Path, kit, paths, solids
from sigil import text as type_
from sigil.world import group, material, model

SET, DEEP, SHANK, RISE = 1.25, 1.5, 2.0, 0.3        # how wide it is, how deep, how high to the shoulder, and the letter over that
NICK, AT = 0.13, -0.45                              # the round groove across its belly, by which a hand knows which way up it is

LEAD = material("#aeb0b6", metallic=1, roughness=0.6)
WORN = material("#f1f1f0", metallic=1, roughness=0.34)      # the face, rubbed bright by paper


@cache
def drawn(letter: str) -> Path:
    """The letter, the wrong way round, about the middle of the shoulder."""
    path = paths.union(type_.layout(letter, font_family=kit.SANS, font_weight=700, font_size=1000).outline())
    x, y, wide, high = path.bounds()
    size = min(0.8 * SET / wide, 0.74 * DEEP / high)
    return path.transformed((-size, 0, 0, size, size * (x + wide / 2), -size * (y + high / 2)))


@cache
def bodies(letter: str):
    side = paths.subtract(
        Path.rect(-DEEP / 2, -SHANK / 2, DEEP, SHANK),
        paths.union(Path.circle(DEEP / 2, -AT, NICK), Path.rect(-DEEP / 6, SHANK / 2 - 0.12, DEEP / 3, 0.12)))      # the nick, and the groove under the foot
    raised = {"depth": 2 * RISE, "bevel_size": 0.05, "bevel_thickness": RISE, "bevel_segments": 1}
    return (solids.extrude(side, SET, bevel_size=0.012),
            solids.extrude(drawn(letter), **raised, parts="sides"), solids.extrude(drawn(letter), **raised, parts="front"))


def sort(letter: str = "R", **placed):
    """One sort, lying on its belly about the middle of its shank, its letter to the viewer."""
    shank, sides, face = bodies(letter)
    up = {"position": (0, SHANK / 2, 0), "rotation": (-pi / 2, 0, 0)}
    return group(model(shank, rotation=(0, -pi / 2, 0), material=LEAD), model(sides, material=LEAD, **up), model(face, material=WORN, **up),
                 rotation=(pi / 2, 0, 0), **placed)
