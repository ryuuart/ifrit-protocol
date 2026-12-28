"""The sundial: the program with each of its bodies, the numbers and drawings it is told, and pictures taken of it."""

from functools import cache
from math import radians
from pathlib import Path

import numpy as np

import sigil
from sigil import Graphics, Image, io, sketch
from sigil.compositor import Node, shader, solid, stack
from sigil.elements import box

from shaders import facts

SHARED = (Path(__file__).parent / "dial.wgsl").read_text(encoding="utf-8")
SCENE, PLAN, OVERHEAD, DAY, RING, PATCH = ((Path(__file__).parent / f"{name}.wgsl").read_text(encoding="utf-8")
                                    for name in ("scene", "plan", "overhead", "day", "ring", "patch"))
NUMERALS = "V VI VII VIII IX X XI XII I II III IIII V VI VII".split()
SHEET = 2400, 320      # of the lettering, in units, as dial.wgsl has it


def taken(drawing: Node, width: int, height: int, ratio: float = 2) -> Image:
    """A picture of a composition, made once at so many pixels a unit."""
    @sketch(size=(width, height))
    def alone():
        return box(background=drawing, width=width, height=height)
    return sigil.render(alone, 0, to="device", pixel_ratio=ratio)


def degrees(value: float, sides: str) -> str:
    """An angle in degrees and minutes, with the side it is on: 50.35 is 50° 21′ N."""
    whole, minutes = divmod(round(abs(value) * 60), 60)
    return f"{whole}° {minutes:02d}′ {sides[value < 0]}"


@cache
def lettering(latitude: float, towns: tuple[str, ...]) -> Image:
    """All the words that are cut into the brass, white on black, each in a cell the program knows the place of."""
    pen = Graphics(*SHEET)
    pen.no_stroke()
    pen.fill("white")
    pen.text_align("center")
    pen.text_style("Hoefler Text, Didot, serif", 74)
    for place, numeral in enumerate(NUMERALS):
        pen.text(numeral, 80 + 160 * place, 66)
    pen.text_style("Hoefler Text, Didot, serif", 50)
    pen.text(f"Lat. {degrees(latitude, 'NS')}", 195, 136)
    pen.text_style("Hoefler Text, Didot, serif", 62)
    for place, town in enumerate(towns):
        pen.text(town, 180 + 360 * (place % 5), 220 + 80 * (place // 5))
    return taken(stack(solid("black"), pen), *SHEET, ratio=1)


@cache
def table(name: str) -> Image:
    """One of the tables of colour: sixteen pixels in a row."""
    return io.image(np.linspace(0, 1, 16)[None, :], colors=facts.SKIES[name])


def noon_in(east: float) -> float:
    """What o'clock it is at the dial when it is noon so many degrees east of Greenwich."""
    return 12 - (east - facts.LONGITUDE) / 15


def told(program: str, *, latitude: float = facts.LATITUDE, season: float = facts.SEASON, hour: float = facts.HOUR,
         sun: float = facts.SUN_WIDE, metal: str = facts.BRASS, towns: dict[str, float] | None = None,
         sky: str | Image = "EVENING", looks: int = 2, **further) -> Node:
    """A whole program with all that the dial is told, unless it is told otherwise. Angles are in degrees."""
    towns = towns or {}
    # A name begins further in than its neighbour's, and further still toward six, where a line of the plate is short.
    rows = [(noon, (0.080 if place % 2 else 0.094) - 0.006 * max(0, abs(noon - 12) - 3)) for place, noon in enumerate(map(noon_in, towns.values()))]
    given = dict(
        latitude=radians(latitude), declination=radians(season), hour=hour, sun_size=radians(sun),
        brass=metal, stone=facts.STONE, patina=0.6, grown=1, sun_ink=facts.SUN_INK, towns=rows, exposure=0.75,
        azimuth=radians(56), rise=radians(27), away=1.12, zoom=2.25, shift=(0.30, 0.36), aim=(-0.10, 0.02),
        wall=radians(49), looks=looks)
    return shader(program, lettering(latitude, tuple(towns)), sky if isinstance(sky, Image) else table(sky),
                  **{**given, **further})


def dial(body: str = SCENE, **given) -> Node:
    """The dial by one of its bodies: the scene, unless another is named."""
    return told(SHARED + body, **given)
