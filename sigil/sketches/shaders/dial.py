"""The sundial: the program with each of its bodies, the numbers and drawings it is told, and pictures taken of it."""

from functools import cache
from math import acos, atan2, copysign, cos, hypot, pi, radians, sin, tan
from pathlib import Path

import numpy as np

import sigil
from sigil import Graphics, Image, io, sketch
from sigil.compositor import Node, shader, solid, stack
from sigil.elements import box

from shaders import facts

SHARED = (Path(__file__).parent / "dial.wgsl").read_text(encoding="utf-8")
SCENE, PLAN, OVERHEAD, DAY, RING, PATCH, SECTION = ((Path(__file__).parent / f"{name}.wgsl").read_text(encoding="utf-8")
                                    for name in ("scene", "plan", "overhead", "day", "ring", "patch", "section"))
NUMERALS = "I II III IIII V VI VII VIII IX X XI XII".split()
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


FOOT, BLADE, RING_OF_NUMERALS = 0.13, 0.0035, 0.2405      # as dial.wgsl has them, in metres
UNIT = 0.0006          # of the sheet of lettering, on the brass
LARGEST, SMALLEST = 0.82, 0.61
BETWEEN = radians(5)     # from the end of one numeral to the beginning of the next
LETTERED = radians(12.5)     # what the latitude takes of the ring, on either side of south


def _round(hour: float, latitude: float) -> float:
    """How far round the plate from north the line of an hour comes to the numerals."""
    turned = pi * (hour - 12) / 12
    east, north = sin(turned) * sin(latitude), cos(turned)
    east, north = east / hypot(east, north), north / hypot(east, north)
    side = copysign(BLADE, east * north) if hour != 12 else 0
    toward = east * side - north * FOOT
    along = (toward ** 2 - side ** 2 - FOOT ** 2 + RING_OF_NUMERALS ** 2) ** 0.5 - toward
    return atan2(side + east * along, north * along - FOOT)


@cache
def engraved(latitude: float) -> dict:
    """What an engraver works out first, for a latitude in degrees: which hours are cut, and how large each numeral can be.

    The hours are cut for as long as the sun is up on the longest day. A numeral is as large as the room to its neighbours lets
    it be. Where that would be too small to read, the one further from noon is left out, and the one as far from it on the other side."""
    height = radians(latitude)
    half = 12 / pi * acos(min(1, max(-1, -tan(height) * tan(radians(23.44)))))
    pen = Graphics(1, 1)
    pen.text_style("Hoefler Text, Didot, serif", 74)
    wide = [pen.text_layout(numeral).width * UNIT / (RING_OF_NUMERALS - 0.015) for numeral in NUMERALS]
    kept = [hour for hour in range(1, 24) if 12 - half <= hour <= 12 + half]
    while True:
        # The latitude stands at the south, and it is as large as it is.
        ends = [(-pi, LETTERED), *((_round(hour, height), wide[(hour - 1) % 12] / 2) for hour in kept), (pi, LETTERED)]
        room = []
        for (left, half_left), (right, half_right) in zip(ends, ends[1:]):
            of_label = LETTERED if LETTERED in (half_left, half_right) else 0
            room.append((right - left - BETWEEN - of_label) / (half_left + half_right - of_label))
        sizes = [min(LARGEST, *pair) for pair in zip(room, room[1:])]
        tightest = min(range(len(room)), key=room.__getitem__)
        if room[tightest] >= SMALLEST:
            break
        gone = max(kept[max(0, tightest - 1):tightest + 1], key=lambda hour: abs(hour - 12))
        kept = [hour for hour in kept if abs(hour - 12) != abs(gone - 12)]
    return dict(hours=(12 - half - 0.01, 12 + half + 0.01),
                numerals=[((hour - 1) % 12, size, _round(hour, height), size * wide[(hour - 1) % 12] / 2) for hour, size in zip(kept, sizes)])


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
        wall=radians(49), looks=looks, **engraved(latitude))
    return shader(program, lettering(latitude, tuple(towns)), sky if isinstance(sky, Image) else table(sky),
                  **{**given, **further})


def dial(body: str = SCENE, **given) -> Node:
    """The dial by one of its bodies: the scene, unless another is named."""
    return told(SHARED + body, **given)
