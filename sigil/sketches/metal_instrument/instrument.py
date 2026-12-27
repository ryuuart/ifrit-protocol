"""The instrument, out of the parts: where each thing is on its panel, how it was made, and all of it as bodies.

Millimetres, from the middle of the panel, x to the right and y down as on
a drawing of it. The front of the panel is z = 0.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache
from math import atan, cos, hypot, pi, radians, sin
from typing import Any, NamedTuple

from sigil import Path, paths, shapes
from sigil.world import cuboid, group, model
from . import meter
from .finishes import BORE, EDGE, FACE, WALL, done, worn
from .forms import (
    CUTTER, FINE, block, bored, bottom, countersink, dark, dished, extruded, foot, knurled, paint, plate, reached, round_hole, screw, shade, turned, words,
)


class Making(NamedTuple):
    """How the instrument is made: a list of operations for each part, in their order, and the sizes a tool was set to."""

    body: str = "saw square mill pocket blast black chamfer"
    panel: str = "mill pocket brush clear chamfer engrave fill"
    knob: str = "turn clear chamfer"
    skirt: str = "turn blast black engrave fill"
    chamfer: float = 0.8                        # of the body
    edge: float = 0.4                           # of the panel and of what is opened in it
    gap: float = 0.25                           # round whatever sits in an opening
    pitch: float = 1.0                          # of the knurl
    rounded: bool = False                       # the edges are turned over and not cut
    enamel: str = "#0e0e0f"                     # what the legends of the panel are filled with
    number: str = "mill brush clear chamfer engrave fill"           # the plate that says which one it is


WIDE, HIGH, DEEP = 212.0, 84.0, 46.0
CORNER, LIP, FEET = 6.0, 4.0, 5.0               # the body's radius, how much of it stands round the panel, and how high it stands
PANEL, FLOOR = 3.0, 27.0                        # how thick it is, and how deep the case is hollow behind it
METER = meter.Movement()
WINDOW = (-54.0, -6.0)                          # the middle of each
RANGE, TRIM = (32.5, -2.0, 19.0), (83.0, -18.0, 9.5)
TALL, SKIRT = 14.0, 3.4                         # how far the range knob stands out, and how much wider its skirt is than itself
BUTTONS = {"HOLD": (-26.0, 26.5), "WTD": (-40.0, 26.5)}
LAMPS = {"OVER": (-8.5, -25.5), "SIGNAL": (-8.5, -9.5), "POWER": (-8.5, 6.5)}
CHECK = (-8.5, 25.5)
READOUT = (83.0, 10.5, 26.0, 8.0)
WINDOW_CORNER, READOUT_CORNER = 3.0, 1.5        # a corner inside is as round as the tool that went into it
VENTS = [(83 + 3.5 * (at - 3.5), 23.5) for at in range(8)]
SCREWS = {(x, y): turn for (x, y), turn in zip([(x, y) for y in (-33.2, 33.2) for x in (-97.2, 97.2)], (0.3, 1.0, 0.72, 0.1))}
DETENTS = range(-60, 60, 10)


def detent(value: float) -> float:
    """Which way the range knob points for a value, in radians to the right of straight up."""
    return radians(-165 + 3 * (value + 60))


def toward(x: float, y: float, angle: float, out: float) -> tuple[float, float]:
    return x + out * sin(angle), y - out * cos(angle)


def tick(x: float, y: float, angle: float, inner: float, outer: float, width: float) -> Path:
    """A short cut that points away from a place."""
    drawn = shapes.xywh(-width / 2, -outer, width, outer - inner, corner_radius=width / 2)
    return drawn.transformed((cos(angle), sin(angle), -sin(angle), cos(angle), x, y))


@lru_cache(maxsize=1)
def legends() -> Path:
    """Everything that is cut in the panel: its scales, its words and its name."""
    said = [words("TARNFELD", -90, 27.6, 4.3, anchor="start", weight=700)]
    fine = [words("LM 2  AUDIO LEVEL METER", -90, 33.8, 1.9, anchor="start")]
    x, y, _ = RANGE
    for value in DETENTS:
        angle = detent(value)
        across, down = toward(x, y, angle, 30.6)
        said += [tick(x, y, angle, 23.6, 26.8, 0.5), words(f"+{value}" if value > 0 else f"−{-value}" if value else "0", across, down + 1.35, 2.7)]
        if value < 50:
            said += [tick(x, y, detent(value + part), 23.6, 25.1, 0.32) for part in (2, 4, 6, 8)]
    said.append(words("RANGE dBu", x, 34.2, 2.3))
    x, y, _ = TRIM
    said += [tick(x, y, radians(turn), 12, 14 if turn % 90 == 0 else 13.2, 0.4) for turn in range(-135, 136, 45)]
    fine += [words("−", x - 12.4, y + 12.6, 2.2), words("+", x + 12.4, y + 12.6, 2.2), words("TRIM", x, 2.4, 1.9)]
    for name, (x, y) in {**BUTTONS, **{name: (x, y - 0.8) for name, (x, y) in LAMPS.items()}, "CHECK": CHECK}.items():
        fine.append(words(name, x, y + 8.6, 1.9))
    return paths.union(*(reached(each, tool) for tool, cut in ((CUTTER, said), (FINE, fine)) for each in cut))


def openings(making: Making) -> list[Path]:
    """What goes through the panel."""
    x, y = WINDOW
    rx, ry, rw, rh = READOUT
    return [
        block(METER.wide, METER.high, WINDOW_CORNER, x, y), block(rw, rh, READOUT_CORNER, rx, ry),
        *(round_hole(kx, ky, 3.6 + making.gap) for kx, ky, _ in (RANGE, TRIM)),
        *(round_hole(bx, by, 4 + making.gap) for bx, by in BUTTONS.values()),
        *(round_hole(lx, ly, 3.9 + making.gap) for lx, ly in LAMPS.values()),
        round_hole(*CHECK, 4.6 + making.gap), *(block(1.7, 11, 0.85, vx, vy) for vx, vy in VENTS),
        *(round_hole(sx, sy, 2.95) for sx, sy in SCREWS),
    ]


def at(x: float, y: float, z: float = 0.0) -> dict[str, tuple[float, float, float]]:
    """A place on the panel, in the scene."""
    return {"position": (x, -y, z)}


def knob(radius: float, tall: float, making: Making, *, straight: bool = False, skirt: float = SKIRT):
    """A knob that stands on z = 0: a sloped skirt so much wider, with a pointer close over the scale, a band of knurl, a groove, a chamfer and a spun face, dished."""
    metal, under = done(making.knob), done(making.skirt)
    face, edge = metal.skins[FACE], metal.skins.get(EDGE, metal.skins[FACE])
    foot_, waist = 2.6, radius - 0.9
    band = tall - foot_ - 4.0
    rim = radius - 0.2
    cut = 1.0
    parts = [
        knurled(radius, foot_ + 1.0, band, metal.skins[WALL], pitch=making.pitch, straight=straight),
        turned([(0, foot_), (waist, foot_), (waist, foot_ + 1.0), (0, foot_ + 1.0)], metal.skins[WALL]),
        turned([(0, tall - 3), (waist, tall - 3), (waist, tall - 2.4), (rim, tall - 2.2), (rim, tall - cut)], metal.skins[WALL]),
        turned([(rim, tall - cut), (rim - cut, tall)], edge),
        turned([*dished(rim - cut, tall, 0.045 * radius)], face),
        # The index: a slot milled in the face and filled.
        group(cuboid(0.9, 0.42 * radius, 0.1, position=(0, 0.66 * radius, tall - 0.02 * radius), material=paint("#c8102e"))),
    ]
    outer, low = radius + skirt, 0.9
    parts += [turned([(0, 0.35), (outer, 0.35), (outer, low), (radius - 0.2, foot_), (0, foot_)], under.skins[FACE]),
              cuboid(0.9, hypot(skirt, foot_ - low) - 0.5, 0.08, position=(0, radius + skirt / 2, (low + foot_) / 2),
                     rotation=(-atan((foot_ - low) / (skirt + 0.2)), 0, 0), material=paint("#f3efe4"))]
    return group(*parts)


def spindle(making: Making, long: float):
    """What turns under a knob: a shaft in its bush, the nut that holds the bush to the panel, and the can behind with what is turned in it."""
    metal = done("turn").skins[FACE]
    return group(turned([(0, long), (2.6, long), (3, long - 0.4), (3, -4)], metal), turned([(3.4, 0.2), (3.5, 0.2), (3.5, -PANEL - 1)], metal),
                 turned([(0, -PANEL - 1), (8, -PANEL - 1), (8, -13), (0, -13)], done("turn blast").skins[FACE]))


def button(making: Making):
    metal = done(making.knob)
    face, edge = metal.skins[FACE], metal.skins.get(EDGE, metal.skins[FACE])
    return group(turned([(4, -3), (4, 1.6)], metal.skins[WALL]), turned([(4, 1.6), (3.6, 2.0)], edge), turned(dished(3.6, 2.0, 0.35), face))


def socket(making: Making):
    """A jack: a turned bush with its thread, and the dark of it."""
    metal = done("turn")
    return group(turned([(3.2, -4), (3.2, 0.9), (3.6, 1.3), (4.2, 1.3), (4.6, 0.9), (4.6, -2)], metal.skins[FACE]),
                 bottom(3.25, -3.9))


SOCKETS = {"INPUT": 58.0, "OUTPUT": 28.0}       # on the back, seen from behind


@lru_cache(maxsize=1)
def back_legends() -> Path:
    said = [reached(words(name, x, 18.5, 2.2), FINE) for name, x in SOCKETS.items()]
    return paths.union(*said, reached(words("600 Ω", 43, -16.5, 2.2), FINE))


def serial(making: Making = Making()) -> Any:
    """The plate that says which one it is: thin, bright, held by two rivets, its words cut and filled."""
    made = done(making.number)
    said = [words("TARNFELD", -17, -3.4, 2.6, anchor="start", weight=700), *(reached(words(line, -17, y, 1.7, anchor="start"), FINE) for line, y in (
        ("MODEL LM 2   No 0217", 0.8), ("230 V 50 Hz  4 W", 4.4), ("MADE FOR NO ONE", 8.0)))]
    outline = paths.subtract(block(46, 22, 2), round_hole(-20.4, 0, 0.8), round_hole(20.4, 0, 0.8))
    rivets = [turned([(0, 0.55), (0.7, 0.45), (1.2, 0)], done("turn").skins[FACE], segments=48) for _ in range(2)]
    return group(plate(outline, 0.8, made, edge=0.2, engraved=paths.union(*said), deep=0.15, fine=4),
                 *(group(rivet, position=(x, 0, 0)) for rivet, x in zip(rivets, (-20.4, 20.4))))


def back(making: Making, fine: float):
    """The other side, which closes the case: two sockets, slots for the air, and the plate with its number."""
    made = done(making.body + " engrave fill")
    holes = [round_hole(x, 0, 8.3) for x in SOCKETS.values()] + [block(2.2, 34, 1.1, -8 - 5 * at, 0) for at in range(6)]
    outline = paths.subtract(block(WIDE - 2 * LIP - 2 * making.gap, HIGH - 2 * LIP - 2 * making.gap, CORNER - LIP + 1), *holes)
    shells = [group(turned([(0, -7), (6.4, -7), (6.4, 0.8), (6.9, 1.3), (7.6, 1.3), (8.1, 0.8), (8.1, -2)], done("turn").skins[FACE]),
                    turned([(0, -3), (5.6, -3), (5.6, -2.6), (0, -2.6)], done("turn blast black").skins[FACE]),
                    *(turned([(0, 0.4), (0.7, 0), (0.7, -3)], done("turn gold").skins[FACE], segments=24, position=(2.6 * cos(way), 2.6 * sin(way), 0))
                      for way in (pi / 2, pi * 7 / 6, pi * 11 / 6)), position=(x, 0, 0)) for x in SOCKETS.values()]
    corners = [group(countersink(done("turn").skins[FACE]), screw(done("turn").skins[FACE], turn=0.4 * x + y), position=(x, y, 0.0))
               for x in (-97, 97) for y in (-33, 33)]
    return group(plate(paths.subtract(outline, *(round_hole(x, y, 2.95) for x in (-97, 97) for y in (-33, 33))), 3, made, edge=making.edge,
                       engraved=back_legends(), filled="#d8d5cb", fine=fine, back=True), *shells, *corners,
                 model(extruded(block(180, 60), 0.4, parts="front"), position=(0, 0, -7.2), material=dark()),
                 group(serial(making), position=(-68, 0, 0.8)))


class Assembly(NamedTuple):
    """The instrument as one body, and the parts of it by name, each of which can be drawn out along its axis."""

    body: Any
    parts: dict[str, Any]


def assembled(making: Making = Making(), *, needle=0.0, ranged=0.0, trim=0.4, over=None, page=None, glass: bool = True, fine: float = 5,
              apart: Mapping[str, float] = {}) -> Assembly:
    """The instrument, its feet on y = 0. ``needle`` and ``ranged`` are the angles of the needle and of the range knob, each a number or a
    signal, ``over`` whether the lamp is lit, ``page`` what the readout shows, and ``apart`` how far each part is drawn out toward the viewer."""
    black, silver = done(making.body), done(making.panel)
    outline, recess = block(WIDE, HIGH, CORNER), block(WIDE - 2 * LIP, HIGH - 2 * LIP, CORNER - LIP + 1)
    edge = making.chamfer if EDGE in black.skins else 0
    segments = 6 if making.rounded else 1
    lip = paths.subtract(paths.offset(outline, -edge, linejoin="round") if edge else outline, recess)
    walls, deep = black.skins[WALL], DEEP - 2 * edge
    rims = [] if not edge else [
        group(model(extruded(outline, 2 * edge + 0.02, parts="sides", bevel_size=edge, bevel_segments=segments),
                    position=(0, 0, -edge - 0.01), material=worn(black.skins[EDGE])), position=(0, 0, z), rotation=(0, turn, 0))
        for z, turn in ((0, 0), (-DEEP, pi))]
    shell = group(
        model(extruded(lip, 0.2, parts="front"), position=(0, 0, -0.1), material=worn(black.skins[FACE], WIDE, HIGH, fine=fine)),
        model(extruded(lip, 0.2, parts="back"), position=(0, 0, 0.1 - DEEP), material=worn(black.skins[FACE], WIDE, HIGH, fine=fine)),
        # Hollow from the front to a floor, with a post in each corner for a screw to go into, and from the back.
        bored(recess, FLOOR, black.skins[BORE], fine=2), bored(recess, DEEP - FLOOR - 3, black.skins[BORE], -FLOOR - 3),
        model(extruded(recess, 3), position=(0, 0, -FLOOR - 1.5), material=worn(black.skins[BORE], WIDE, HIGH, fine=2)),
        *(group(model(extruded(paths.subtract(round_hole(0, 0, 4.2), round_hole(0, 0, 1.25)), FLOOR - PANEL, parts=("front", "sides")),
                      position=(0, 0, -(FLOOR + PANEL) / 2), material=worn(black.skins[BORE])), bottom(1.3, -PANEL - 2), **at(*place)) for place in SCREWS),
        model(extruded(outline, deep, parts="sides"), position=(0, 0, -DEEP / 2), material=worn(walls, outline.length(), deep, fine=fine)),
        *rims)
    holes = openings(making)
    front = paths.subtract(block(WIDE - 2 * LIP - 2 * making.gap, HIGH - 2 * LIP - 2 * making.gap, CORNER - LIP + 1 - making.gap), *holes)
    panel = group(plate(front, PANEL, silver, edge=making.edge, rounded=making.rounded, engraved=legends(), filled=making.enamel, fine=fine, back=True),
                  *(group(countersink(silver.skins.get(EDGE, silver.skins[FACE])), **at(*place)) for place in SCREWS))
    # What is behind the openings, black, but where the meter stands.
    x, y = WINDOW
    behind = None if apart else model(extruded(paths.subtract(recess, block(METER.wide - 1, METER.high - 1, 0, x, y)), 0.5, parts="front"),
                                      position=(0, 0, -PANEL - 2.5), material=dark())
    lit = (lambda on, off: on if over else off) if over is None or isinstance(over, bool) else over
    parts = {
        "Glass, card and needle": group(meter.movement(needle, METER, glass=glass), meter.tray(METER), **at(x, y, -0.3)),
        "Panel": panel,
        "Screws": group(*(group(screw(done("turn").skins[FACE], turn=turn, long=9), **at(*place, -0.05)) for place, turn in SCREWS.items())),
        "Range knob": group(group(knob(RANGE[2], TALL, making), rotation=(0, 0, ranged)), **at(*RANGE[:2])),
        "Trim": group(group(knob(TRIM[2], 11, making, straight=True, skirt=1.8), rotation=(0, 0, trim)), **at(*TRIM[:2])),
        "Spindles": group(*(group(spindle(making, tall - 3), **at(kx, ky)) for (kx, ky, _), tall in ((RANGE, TALL), (TRIM, 11)))),
        "Buttons": group(*(group(button(making), **at(*place)) for place in BUTTONS.values())),
        "Lamps": group(*(group(meter.lens(*colors, lights, ring=done("turn").skins[FACE]), **at(*LAMPS[name])) for name, colors, lights in (
            ("OVER", ("#c8102e", "#ff4a2a", "#3a0a0c"), lit), ("SIGNAL", ("#8fb36a", "#e8ffc8", "#3c4034"), lambda on, off: 0.8 * on),
            ("POWER", ("#d8c9a0", "#fff0cc", "#55524a"), lambda on, off: 0.7 * on)))),
        "Socket": group(socket(making), **at(*CHECK)),
        "Readout": group(meter.display(page, READOUT[2] - 0.2, READOUT[3] - 0.2, PANEL - 0.9), **at(*READOUT[:2], -0.9)),
        "Body": group(shell, behind),
        "Back": group(back(making, fine), position=(0, 0, -DEEP), rotation=(0, pi, 0)),
        "Feet": group(*(group(foot(7, FEET), position=(fx, -HIGH / 2 - FEET, fz)) for fx in (-86, 86) for fz in (-10, -DEEP + 10))),
    }
    parts = {name: group(part, position=(0, 0, apart.get(name, 0.0))) for name, part in parts.items() if part}
    under = [] if apart else [group(shade(WIDE - 12, DEEP - 8, 9, 0.6, square=True), position=(0, 0, -DEEP / 2)),
             *(group(shade(14, 14, 2, 0.85), position=(fx, 0.03, fz)) for fx in (-86, 86) for fz in (-10, -DEEP + 10))]
    body = group(group(*parts.values(), position=(0, HIGH / 2 + FEET, 0)), *under)
    return Assembly(body, parts)
