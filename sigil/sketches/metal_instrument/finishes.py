"""What a surface looks like is what was done to it last: operations in a list, and the skin each leaves on what it reaches.

A part of the instrument has five surfaces: its face, the edge cut round
its outlines, its walls, the bore of whatever is opened in it and the walls of what is engraved. An
operation is a word. It reaches some of them, those that are there yet, and leaves each another
:class:`Skin`, which is a colour, a roughness, a way it is brushed and the
marks of the tool. So one place in one list changes several words of a
material together.
"""

from __future__ import annotations

from functools import lru_cache
from math import pi
from typing import NamedTuple

from sigil.color import rgba
from sigil.compositor import shader
from sigil.surface import normal
from sigil.world import material, texture

FACE, EDGE, WALL, BORE, CUT = SURFACES = "face", "edge", "wall", "bore", "cut"


class Skin(NamedTuple):
    """What is seen of a metal, in the words a material takes."""

    color: str
    roughness: float
    brush: float = 0.0                          # how far its shine is drawn out, square to the way it was brushed
    marks: str = ""                             # what a tool left, by its name in MARKS
    metallic: float = 1.0


BARE = "#d3d4d5"
SAWN = Skin("#b4b5b6", 0.55, 0.35, "sawn")
MILLED = Skin(BARE, 0.33, 0.35, "milled")
TURNED = Skin("#dadbdc", 0.27, 0.9, "turned")
BORED = Skin("#c4c5c6", 0.38)
CUTTING = Skin("#eff0f1", 0.17)                 # what a diamond leaves

BATHS = {"clear": "#dcdcdb", "black": "#51504e", "red": "#b5231c", "gold": "#d9a441"}


def _dyed(skin: Skin, bath: str) -> Skin:
    """A hard clear skin over the metal, as rough as what it grew on and a little more, with a dye in its pores."""
    dye, under = rgba(BATHS[bath]), rgba(skin.color)
    color = "#" + "".join(f"{round(255 * a * b):02x}" for a, b in zip(dye[:3], under[:3]))
    # A dye scatters some of the light by itself, so what is dyed keeps a form where it has only the dark of a room to mirror.
    return skin._replace(color=color, roughness=min(1, max(skin.roughness + 0.03, 0.2)), metallic={"clear": 1, "black": 0.55}.get(bath, 0.9))


# An operation is what it reaches and what it leaves there. One that opens a surface leaves it where there was none.
OPERATIONS = {
    "saw": ((FACE, WALL), lambda skin: SAWN),
    "square": ((WALL,), lambda skin: MILLED),
    "mill": ((FACE,), lambda skin: MILLED),
    "turn": ((FACE, WALL), lambda skin: TURNED),
    "pocket": ((BORE,), lambda skin: BORED),
    "chamfer": ((EDGE,), lambda skin: CUTTING),
    "engrave": ((CUT,), lambda skin: CUTTING._replace(roughness=0.3)),
    "brush": ((FACE,), lambda skin: skin._replace(roughness=0.2, brush=0.86, marks="brushed", color=BARE)),
    "blast": (None, lambda skin: skin._replace(roughness=0.6, brush=0.0, marks="blasted", color="#c3c4c5")),
    "polish": ((FACE,), lambda skin: Skin("#e6e7e8", 0.05)),
    **{bath: (None, lambda skin, bath=bath: _dyed(skin, bath)) for bath in BATHS},
    "fill": ((), None),                         # paint is no skin of the metal: it lies in the cuts
}


class Done(NamedTuple):
    """A part once a list of operations has been gone through: its skins, and what was done."""

    skins: dict[str, Skin]
    steps: tuple[str, ...]

    def __contains__(self, step: str) -> bool:
        return step in self.steps


def done(steps: str) -> Done:
    """The skins a part has after some operations, each a word, in their order."""
    order, skins = tuple(steps.split()), {}
    for step in order:
        reached, leaves = OPERATIONS[step]
        for name in skins if reached is None else reached:
            skins = {**skins, name: leaves(skins.get(name))}
    skins.setdefault(WALL, skins.get(FACE, BORED))
    skins.setdefault(BORE, skins[WALL])
    return Done(skins, order)


# What a tool leaves, as heights at a place in millimetres. ``size`` is how large the surface is that wears it.

_AT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.size;
    var high = 0.5;
    %s
    return vec4(vec3(clamp(high, 0.0, 1.0)), 1.0);
}
"""
MARKS = {
    # A scratch is long one way and short the other; a few of each width, and none that goes the whole way across.
    "brushed": ("""
    for (var layer = 0.0; layer < 4.0; layer += 1.0) {
        high += (noise(vec2(at.x * (0.03 + 0.03 * layer) + 17.0 * layer, at.y * (1.7 + 2.3 * layer) + 5.0 * layer)) - 0.5) * 0.34;
    }""", 0.02),
    # The arcs of a cutter 34 across that goes along the part, 1.8 for every turn, seen before and behind its middle.
    "milled": ("""
    let row = floor(at.y / 26.0);
    let down = at.y - 26.0 * row - 13.0;
    let bow = sqrt(max(17.0 * 17.0 - down * down, 0.0));
    let front = fract((at.x - bow) / 1.8);
    let behind = fract((at.x + bow) / 1.8);
    high = 0.5 * front + 0.24 * behind + 0.2 * noise(at * vec2(0.3, 0.3)) + 0.06 * step(abs(down), 12.8);""", 0.3),
    # Slanted grooves of the blade, some deeper.
    "sawn": ("""
    let along = at.x + 0.22 * at.y;
    high = 0.35 * abs(fract(along / 0.9) - 0.5) * 2.0 + 0.45 * noise(vec2(along * 1.6, at.y * 0.05)) + 0.2 * noise(at * 3.0);""", 0.16),
    # Craters of a tenth, one over another.
    "blasted": ("high = 0.6 * noise(at * 5.5) + 0.4 * noise(at * 11.0 + 31.0);", 0.045),
    # A line for every turn of the lathe, by how far it is along the profile.
    "turned": ("high = 0.6 * noise(vec2(at.y * 5.0, 0.5)) + 0.4 * noise(vec2(at.y * 11.0, 7.5));", 0.01),
}


@lru_cache(maxsize=256)
def _worn(marks: str, wide: float, high: float, fine: float, deep: float):
    drawn, depth = MARKS[marks]
    return texture(normal(shader(_AT % drawn, size=(wide, high)), depth=deep * depth), wide, high, density=fine)


def worn(skin: Skin, wide: float = 0, high: float = 0, *, fine: float = 5, deep: float = 1, across: bool = False, inside: bool = False):
    """The material of a skin on a surface so many millimetres wide and high.

    A texture covers its surface edge to edge, so the marks are drawn anew at the size of each; ``fine`` is how many places of a
    drawing there are to a millimetre. Without a size there are none. A brush draws a light out across its own way, and
    ``material`` is told which way that is, not which way the brush went: ``across`` has it gone up the texture. ``inside`` is for
    a surface that is seen from within, as the wall of a hole is.
    """
    said = {"double_sided": True} if inside else {}
    if skin.marks and wide and high and fine:
        said["normal_texture"] = _worn(skin.marks, round(wide, 3), round(high, 3), fine, deep)
    if skin.brush:
        said |= {"anisotropy": skin.brush, "anisotropy_rotation": 0 if across or skin.marks == "milled" else pi / 2}
    return material(skin.color, metallic=skin.metallic, roughness=skin.roughness, **said)


def paint(color: str = "#0e0e0f"):
    """Enamel run into a cut and wiped off level: no metal, and matt."""
    return material(color, roughness=0.8, specular=0.3)

