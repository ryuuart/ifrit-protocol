"""The large pictures that lie behind the clusters, drawn as an engraver draws: a contour, finer lines for what turns inside it,
and strokes across each form that bend as the form does and stop where the light begins.

A drawing is a list of parts from the far to the near, in a square of a hundred, and what is nearer hides what is under it. A
part has its contours, its inner lines, and its shade: two rails, how many strokes go from the first toward the second, how
far they bow, and what share of the way the longest of them goes. Every other stroke is shorter, so that the shade thins out.
A subject that has no drawing of its own here is engraved from its sign: the same outline, a fine line inside it, and the
shade of a rounded thing that the light comes to from the upper left.
"""

from collections.abc import Sequence
from functools import cache
from math import cos, hypot, radians, sin, tau
from typing import NamedTuple

import numpy as np
from sigil import Path, brush, paths, shapes

from .metal import turned

EVERYWHERE = Path.rect(-90, -90, 180, 180)


class Part(NamedTuple):
    contours: list
    lines: Sequence = ()
    shade: Sequence = ()
    open: bool = False  # whether its contours are lines and hide nothing


def rungs(first, second, count, bow=0.0, share=1.0):
    """Strokes from one rail toward another, each bowed to one side of its own direction by ``bow``."""
    first, second = (Path.from_svg(rail) if isinstance(rail, str) else rail for rail in (first, second))
    long, other = first.length(), second.length()
    drawn = []
    for at in range(count):
        along = (at + 0.5) / count
        (x0, y0), (x1, y1) = first.point_at_length(long * along)[:2], second.point_at_length(other * along)[:2]
        part = share * (1 if at % 2 == 0 else 0.62)
        x1, y1 = x0 + (x1 - x0) * part, y0 + (y1 - y0) * part
        apart = hypot(x1 - x0, y1 - y0) or 1
        drawn.append(Path.from_svg(f"M{x0:.2f} {y0:.2f}Q{(x0 + x1) / 2 - (y1 - y0) / apart * bow * part:.2f} "
                                   f"{(y0 + y1) / 2 + (x1 - x0) / apart * bow * part:.2f} {x1:.2f} {y1:.2f}"))
    return drawn


def part(contours, lines="", shade=(), open=False, mirror=False, flip=False, turn=0, x=0.0, y=0.0, scale=1.0):
    """A part from outlines as SVG writes them. ``mirror`` is for one that is the same on both sides of the upright, of which
    the right half is given; its shade stays on the right, where the light does not come. ``flip`` turns all of it left to right."""
    contours = [contours] if isinstance(contours, str) else contours
    made = Part([Path.from_svg(one) for one in contours], [Path.from_svg(lines)] if lines else [],
                [stroke for rails in shade for stroke in rungs(*rails)], open)
    flipped = lambda path: path.transformed((-1, 0, 0, 1, 0, 0))
    if flip:
        made = Part([*map(flipped, made.contours)], [*map(flipped, made.lines)], [*map(flipped, made.shade)], open)
    if mirror:
        whole = made.contours
        if not open:
            whole = [Path.polygon([*points, *[(-px, py) for px, py in points[::-1]]]) for points in
                     ([one.point_at_length(one.length() * at / 160)[:2] for at in range(161)] for one in made.contours)]
        else:
            whole = [*whole, *map(flipped, whole)]
        made = Part(whole, [*made.lines, *map(flipped, made.lines)], made.shade, open)
    if turn or x or y or scale != 1:
        moved = lambda of: [turned(path, turn, scale, x, y) for path in of]
        made = Part(moved(made.contours), moved(made.lines), moved(made.shade), open)
    return made


def ball(x, y, size, holes=0, seed=0):
    """A sphere: its rim, the shade on the side away from the light as strokes about its own axis, and pores that grow
    narrow toward the rim."""
    shade = []
    for at in range(9):
        # Each stroke is a piece of a circle of the sphere seen aslant, the nearest to the rim the longest.
        bulge = 0.96 - at * 0.085
        reach = radians(76 - 6.5 * at)
        points = [(size * bulge * cos(turn), size * sin(turn)) for turn in np.linspace(-reach, reach, 14)]
        shade.append(turned(shapes.curve(points), 47, 1, x, y))
    chance, pores = np.random.default_rng(seed), []
    for at in range(holes):
        turn, off = at * 2.399963 + chance.random() * 0.4, (0.12 + 0.72 * ((at + 0.5) / holes) ** 0.5)
        flat = (1 - off * off) ** 0.5
        pores.append(turned(Path.ellipse(0, 0, size * 0.10 * flat, size * 0.10), turn * 360 / tau, 1,
                            x + size * off * cos(turn), y + size * off * sin(turn)))
    return Part([Path.circle(x, y, size)], pores, shade)


def dots(places, size):
    return Part([], [Path.circle(x, y, size * (0.6 + 0.4 * ((at * 7) % 5) / 4)) for at, (x, y) in enumerate(places)])


def on_round(reach, degrees, squash=1.0):
    return reach * sin(radians(degrees)), -reach * cos(radians(degrees)) * squash


def snare():
    """A sprung trap from above, set: two toothed jaws laid open round a pan, on a cross of iron with a spring at each end."""
    jaws, teeth = [], []
    for start in (-84, 96):
        outer = [on_round(41, turn, 0.86) for turn in np.linspace(start, start + 168, 40)]
        inner = [on_round(34, turn, 0.86) for turn in np.linspace(start + 168, start, 40)]
        jaws.append(Path.polygon([*outer, *inner]))
        for at in range(9):
            turn = start + 168 * (at + 0.5) / 9
            teeth.append(Path.polygon([on_round(34.5, turn - 8, 0.86), on_round(23, turn, 0.86), on_round(34.5, turn + 8, 0.86)]))
    ridge = [shapes.curve([on_round(37.5, turn, 0.86) for turn in np.linspace(start + 2, start + 166, 24)]) for start in (-84, 96)]
    halves = [Path.polygon([on_round(33.5, turn, 0.86), on_round(24.5, turn, 0.86)], closed=False)
              for turn in [start + 168 * (at + 0.5) / 9 for start in (-84, 96) for at in range(9)]]
    band = [stroke for start, count in ((60, 34), (186, 22))
            for stroke in rungs(shapes.curve([on_round(41, turn, 0.86) for turn in np.linspace(start, start + 112, 20)]),
                                shapes.curve([on_round(34, turn, 0.86) for turn in np.linspace(start, start + 112, 20)]), count, 0, 0.8)]
    spring = "M33-4C40-14 50-13 50 0S40 14 33 4L36 3C41 9 46 8 46 0S41-9 36-3Z"
    return [part("M-40-5H40V5H-40Z", "M-40 0H40", [("M-34 5H34", "M-34 0H34", 40, 0, 0.8)]),
            part(spring, "", [("M34 5C40 12 49 12 49 1", "M36 3C41 8 46 7 46 0", 9)]), part(spring, "", [("M34 5C40 12 49 12 49 1", "M36 3C41 8 46 7 46 0", 9)], turn=180),
            Part(teeth, halves), Part(jaws, ridge, band),
            part("M-12-1C-12-8 12-8 12-1V2C12 9-12 9-12 2Z", "M-12-1C-12 6 12 6 12-1M-6-2C-4-4 4-4 6-2", [("M-1 7.2C6 7 12 5 12 2", "M-1 4C6 4 12 2 12-1", 9)]),
            part("M-5-3C-6-8-1-11 2-9C7-10 8-4 4-2C1 0-4 0-5-3Z", "M-2-7C0-8 2-7 2-5")]


def sights():
    """A ring sight of brass: two rings, four pointers to the middle, and the slots of its edge."""
    ring = lambda outer, inner: [Path.from_svg("".join(f"M0-{r}A{r} {r} 0 1 1 0 {r}A{r} {r} 0 1 1 0-{r}Z" for r in (outer, inner)))]
    ticks = [Path.line(*on_round(40.5, turn), *on_round(37.8 if turn % 30 else 35.5, turn)) for turn in range(0, 360, 10) if turn % 90]
    around = lambda reach, low, high: shapes.curve([on_round(reach, turn) for turn in np.linspace(low, high, 24)])
    pointer = lambda turn: part("M0-15L-4.2-34L-2.6-47H2.6L4.2-34Z", "M0-47V-15", [("M3.9-46L4.2-34L0-15", "M0-46V-15", 13, 0, 0.9)], turn=turn)
    return [Part(ring(42, 34), [*ticks, Path.circle(0, 0, 36)], rungs(around(42, 70, 218), around(36, 70, 218), 50, 0, 0.95)),
            Part(ring(20, 16.5), [], rungs(around(20, 70, 218), around(16.5, 70, 218), 26)), *map(pointer, (0, 90, 180, 270)),
            part("M0-6L6 0L0 6L-6 0Z", "M0-6V6M-6 0H6", [("M6 0L0 6", "M0 0V0.1", 4)])]


def puffballs():
    """Puffballs on a bank, one of them burst and smoking."""
    chance = np.random.default_rng(4)
    smoke = [(16 + 4 * rise + chance.normal(0, 3 + 11 * rise), -22 - 30 * rise) for rise in chance.random(60) ** 0.8]
    smoke = [(x, y) for x, y in smoke if -50 < x < 50 and y > -50]
    neck = lambda x, y, wide: part(f"M{x - wide} {y}C{x - wide * 0.6} {y + 9} {x - wide * 1.1} {y + 15} {x - wide * 1.5} {y + 20}H{x + wide * 1.5}C{x + wide * 1.1} {y + 15} {x + wide * 0.6} {y + 9} {x + wide} {y}Z",
                                   f"M{x - wide * 0.3} {y + 4}V{y + 18}M{x + wide * 0.2} {y + 4}V{y + 19}", [(f"M{x + wide * 0.8} {y + 4}L{x + wide * 1.3} {y + 19}", f"M{x - wide} {y + 4}L{x - wide} {y + 19}", 7, 1.5, 0.45)])
    return [dots(smoke, 0.9), part("M-50 42C-38 34-20 38-4 36C14 33 34 34 50 41", "M-44 45C-30 40-14 43 2 41M12 40C24 38 36 40 46 44", open=True),
            neck(-25, 16, 7), ball(-25, 0, 20, 17, 1), neck(16, 18, 7.5), ball(16, -1, 22, 0, 2),
            # What it burst by: a torn mouth with its lips turned back.
            part("M5-18C2-23 6-26 9-22C10-28 15-29 16-23C19-29 24-27 23-22C28-25 31-21 27-17C24-12 9-12 5-18Z", "M8-18C13-21 21-21 25-17M12-16C15-18 19-18 21-16"),
            Part([], ball(16, -1, 22, 21, 5).lines[7:]), ball(38, 28, 10, 9, 3), ball(-3, 31, 8.5, 8, 6)]


def crossed(turns, *of):
    return [part(*of, turn=turn) for turn in turns]


BONE = ("M-34-5C-35-12-45-15-48-8C-50-3-46 0-44 0C-48 1-51 6-46 11C-41 15-35 11-33 5C-12 3 12 3 33 5C35 11 41 15 46 11C51 6 48 1 44 0"
        "C46 0 50-3 48-8C45-15 35-12 34-5C12-3-12-3-34-5Z",
        "M-44 0C-41 1.5-39 1.5-37 0M44 0C41 1.5 39 1.5 37 0M-31-4.4C-29-1.5-29 1.5-30.5 4.4M31-4.4C29-1.5 29 1.5 30.5 4.4M-43-10C-40-11-38-9-37-7M39-10C41-11 43-10 44-8M-10-0.8L-3 0.4L2-0.6L9 0.6",
        [("M-29 4.4C-12 3 12 3 29 4.4", "M-29-4.4C-12-3 12-3 29-4.4", 30, 1.2, 0.62), ("M-46 10C-42 14-36 11-34 6", "M-44 2C-41 3-38 2-36 1", 8, 1, 0.8),
         ("M35 6C36 11 42 14 46 10", "M37 1C39 2 42 3 45 2", 8, 1, 0.8)])

TOE = ("M12-27C26-22 39-12 43 1C39 8 31 11 25 9C21 1 12-7 3-12Z", "M17-24C13-20 10-15 9-9M23-21C18-17 15-11 14-6M29-17C24-13 21-8 19-2M34-12C29-9 26-4 23 2M39-7C34-4 31 0 26 6M42-2C37 0 33 4 29 9",)
TALON = "M23 9C32 18 36 31 32 48C46 36 50 17 42 1C36-1 27 2 23 9Z", "M27 9C35 18 39 30 36 42M26 5C31 7 37 6 42 3"

ENGRAVED = {
    "winged boot": lambda: [
        part("M-8-9C-18-22-32-34-50-40C-47-33-44-28-41-25C-46-24-48-24-51-24C-46-16-40-13-35-12C-39-10-42-9-45-8C-38-2-29 0-22-2C-17-3-12-3-8-1Z",
             "M-41-25C-30-22-19-15-10-7M-35-12C-26-11-17-7-9-4M-46-34C-33-28-20-18-10-9M-22-20C-19-16-19-13-21-10C-19-8-19-5-20-2M-31-27C-28-23-27-19-29-16C-27-13-27-10-28-7M-14-13C-12-10-12-7-13-3",
             [("M-46-32C-33-26-20-16-11-8", "M-41-25C-30-22-19-15-10-7", 22, 0, 1), ("M-40-22C-30-19-19-12-10-6", "M-35-12C-26-11-17-7-9-4", 20, 1, 0.75),
              ("M-34-10C-26-9-17-6-9-3", "M-36-3C-28 0-20-1-9-1", 16, 1, 0.9)]),
        part("M-14-41C-12-26-13-10-11 2C-10 12-15 18-14 28C-14 33-13 36-12 39H0C1 36 3 35 7 36C17 39 31 40 43 39C48 38 49 32 46 28C40 22 28 20 21 13C15 7 13-1 14-11C15-23 16-32 16-42C7-46-6-45-14-41Z",
             "M-14-41C-6-37 9-37 16-42M-12.6-29C-4-25 8-25 15.4-30M-12.4-26C-4-22 8-22 15.2-27M-11 0C-3 5 8 3 14-2M-10.6 4C-3 9 9 7 15 2M-13 33C-6 31 2 31 7 32C19 35 33 35 48 33M15 7C9 13 5 21 7 32M35 24C31 27 30 31 31 35.5M-2-22C-3-14-3-7-2 3M-2 6C-1 14-6 22-5 31M1 4.4V8.4M4 4V8M22 17C21 18 20 19 18 20M26 19C25 20 24 21 22 22",
             [("M15-25C14-16 13-8 13.6-3", "M-12-25C-11-16-12-8-11-3", 15, 3, 0.48), ("M-13 14C-14 20-13 26-13 31", "M5 14C5 20 6 26 6 31", 9, -2, 0.5),
              ("M8 31C20 34 34 34 47 32", "M16 9C24 17 34 20 46 28", 22, 2, 0.62), ("M-12.5 37C-6 36-3 36 0 37", "M-13 33C-6 31.4-3 31.4 2 31.6", 7), ("M9 37C20 39 34 39 46 37", "M9 33C20 35 34 35 47 33", 24)])],
    "wolf": lambda: [
        part("M0-25C5-27 9-28 12-30C17-39 24-46 32-50C35-39 35-28 32-18C36-12 39-6 41 3L35 1C36 7 36 11 36 17L29 14C28 20 26 26 23 31L17 27C14 34 8 41 0 43",
             "M16-29C20-37 25-42 29.5-44C30-36 29.5-28 27-21C24-24 20-27 16-29M5-14C6-4 7 5 10 12C14 18 13 25 8 28M0 15C4 13 8 14 9 17C8 21 5 25 0 26M0 26V31C4 35 9 34 14 30M13 34C9 37 4 38 0 38M0-22V-9M4-24C4-18 3-13 3-9M9-26C9-20 8-16 7-13M13-25C14-21 13-18 12-16M18-22C19-19 19-17 18-15M24-17C27-13 28-9 28-6M30-14C33-8 34-4 34-1M21-1C24 4 24 9 22 14M27-3C30 2 31 7 30 11M16 3C18 8 18 13 17 18M23 17C23 21 22 24 20 27",
             [("M31-18C35-10 37-5 38 0", "M22-15C24-8 25-4 25 2", 9, 1, 0.7), ("M34 4C35 9 34 13 33 15", "M20 2C21 8 21 12 20 15", 7, 1.5, 0.7), ("M28 15C26 21 24 26 21 29", "M14 12C16 17 15 22 13 26", 8, 1.5, 0.8),
              ("M28-41C29-34 29-28 26-22", "M17-30L26-40", 9, 0, 0.9), ("M9 12C5 4 5-4 4-13", "M0 12V-13", 12, 0, 0.7), ("M8 18C6 22 4 24 1 25", "M1 16H7", 5)], mirror=True),
        part("M6-4C10-11 17-14 25-12C22-6 15-3 6-4Z", "M10-5C12-8 15-9 18-9M14-10.4C13-8 14-6 16-5.4C18-7 18.6-9 18-11M5-9C10-15 18-18 26-15", mirror=False), part("M-6-4C-10-11-17-14-25-12C-22-6-15-3-6-4Z",
             "M-10-5C-12-8-15-9-18-9M-14-10.4C-13-8-14-6-16-5.4C-18-7-18.6-9-18-11M-5-9C-10-15-18-18-26-15")],
    "spores": puffballs,
    "jaw": snare,
    "broadhead": lambda: [
        part("M-3 28H3V50H-3Z", "M-1 28V50", [("M3 29V50", "M-3 29V50", 14, 0.6, 0.6)]),
        part(["M3 34C9 35 13 40 14 50H3Z", "M-3 34C-9 35-13 40-14 50H-3Z"], "", [("M3 35V50", "M8 35L14 50", 12), ("M-3 35V50", "M-8 35L-14 50", 12)]),
        part("M0 12H6C6 19 5 25 4.4 30H0", "M0 20C2 20 4 19.6 5.6 19M0 23C2 23 4 22.6 5.4 22M0 26C2 26 4 25.6 5 25", [("M5.8 13L4.4 30", "M0 13V30", 10, 0.6, 0.9)], mirror=True),
        part("M0-50C9-36 20-16 26 7C19 4 12 4 7 9C7 12 6.5 14 6 16H0", "M0-50V12M0-41C6-29 15-12 20 2M7-9C10-6 12-2 13 2C10 2 8 3 7 5C6 0 6-5 7-9Z",
             [("M20.6 1C15-13 6-30 0.4-41", "M0 3V-41", 24, 0, 0.98), ("M25 5C19-15 9-35 1-48", "M20 2C15-12 6-29 0-41", 26)], mirror=True)],
    "bones": lambda: crossed((38, -38), *BONE),
    "sights": sights,
    "claw": lambda: [
        part(*TALON, [("M43 3C49 17 45 35 34 46", "M27 10C35 18 38 31 34 45", 22, -1.5, 0.8)]), part(*TALON, [("M24 9C33 18 37 31 33 46", "M41 3C46 17 43 34 34 46", 22, 1.5, 0.6)], flip=True),
        part(*TOE, [("M42 3C38 8 31 10 26 8", "M41-3C36 0 31 3 24 2", 9), ("M41-3C37-13 26-21 15-26", "M27 2C22-6 14-12 6-16", 15, -1.5, 0.45)]),
        part(*TOE, [("M24 8C20 0 11-8 3-12", "M41-3C37-13 26-21 15-26", 15, -1.5, 0.45)], flip=True),
        part("M-8 9C-13 24-9 40 3 50C2 38 7 24 9 9C5 5-4 5-8 9Z", "M-4 9C-8 24-5 36 1 44M-8 12C-3 15 4 15 9 12", [("M9 11C7 24 2 36 3 48", "M-5 11C-9 24-6 38 1 47", 21, 1.5, 0.75)]),
        part("M-10-22C-10-8-10 4-9 11C-4 15 5 15 10 11C11 4 11-8 10-22Z", "M-10-12C-4-8 5-8 10.6-12M-10-6C-4-2 5-2 10.8-6M-10 0C-4 4 5 4 10.6 0M-9.6 6C-4 10 5 10 10.2 6",
             [("M10.6-14C11-4 11 4 10 11", "M-4-10C-4-2-4 6-4 13", 14, 1.5, 0.7)]),
        part("M-10-50H11C10-41 11-34 16-28C10-13-9-13-15-28C-11-34-9-41-10-50Z", "M-10-45C-4-41 5-41 10.6-45M-10-39.6C-4-35.6 5-35.6 10.6-39.6M-11.6-34C-4-30 6-30 12.6-34M-14.6-28C-6-23 7-23 15.4-28M-11-22C-4-18 6-18 12-22",
             [("M10.8-49C10-41 11-34 15-28", "M-2-49C-2-40-2-34-2-26", 12, 1.5, 0.75), ("M15-27C12-20 7-17 1-17", "M4-28C4-25 3-23 0-21", 9, 1, 0.9)])],
    "noose": lambda: [
        part("M-4-50H4V-20H-4Z", "M-4-45L4-49M-4-40L4-44M-4-35L4-39M-4-30L4-34M-4-25L4-29", [("M4-49V-21", "M-4-45V-17", 7, 0, 0.6)]),
        part("M0-6C22-4 34 10 34 24C34 40 18 50 0 50S-34 40-34 24C-34 10-22-4 0-6ZM0 0C-18 2-27 13-27 24C-27 36-14 44 0 44S27 36 27 24C27 13 18 2 0 0Z",
             "M-15-2L-13 5M-23 3L-19 9M-30 11L-24 15M-34 21L-27 22M-33 32L-26 30M-28 40L-22 35M-19 47L-15 41M-7 50L-5 44M5 50L5 44M17 47L14 41M27 41L21 36M33 33L26 30M34 22L27 22M31 12L25 15M24 4L19 9M14-2L12 5",
             [("M33 13C37 28 28 46 6 50", "M26 15C29 28 22 40 6 44", 34, 0, 0.8)]),
        part("M-7-24H7V-2C4 2-4 2-7-2Z", "M-7-20C-3-17 3-17 7-20M-7-15.6C-3-12.6 3-12.6 7-15.6M-7-11.2C-3-8.2 3-8.2 7-11.2M-7-6.8C-3-3.8 3-3.8 7-6.8", [("M7-23V-2", "M-7-23V-2", 14, 1, 0.5)])],
    "bell jar": lambda: [
        part("M0-50A5 5 0 1 1 0-40A5 5 0 1 1 0-50Z", "", [("M4-48C6-45 5-41 1-40", "M0-46V-42", 5)]),
        part("M0-41C24-39 33-20 33 2V28H-33V2C-33-20-24-39 0-41Z", "M-27 24V3C-27-14-20-30-7-35M-23 6C-23-8-18-20-11-26M-19 14V8", [("M32 26V2C32-18 24-34 6-40", "M10 26V2C10-14 8-26 2-32", 24, 2, 0.4)]),
        part("M0 28C-1 16 1 4 0-10C2-20-4-22-8-18C-3-20-1-16-1-10", "M-1 6C-10 4-14-2-14-8C-6-8-1-2-1 6ZM0 12C10 10 14 4 15-2C6-2 1 4 0 12ZM-1 18C-9 18-13 14-15 9C-7 8-2 12-1 18ZM-12-6C-8-4-4 0-1 6M13 0C8 3 4 7 0 12M-13 10C-9 11-5 14-1 18", [("M15-1C11 6 7 10 1 12", "M1 11C4 6 8 1 14-2", 9)], open=True),
        part("M-42 28H42V34H46V41H-46V34H-42Z", "M-42 34H42M-46 37.4H46", [("M10 33.6H42", "M10 28H42", 18), ("M4 41H46", "M4 34H46", 24, 0, 0.8)])],
    "sundial": lambda: [
        part("M0-28C26-28 44-16 44-3V4C44 17 26 29 0 29S-44 17-44 4V-3C-44-16-26-28 0-28Z", "M-44-3C-44 10-26 22 0 22S44 10 44-3M0-22C21-22 36-13 36-3S21 16 0 16S-36 7-36-3S-21-22 0-22Z"
             "M-36-3H-29M36-3H29M0 16V11M-26 9L-21 6M26 9L21 6M-15 14L-12 10M15 14L12 10M-32 3L-26 1M32 3L26 1M-31-10L-25-8M-22-17L-18-14M0 2L-20-10M0 2L6-15",
             [("M-10 29C20 29 44 18 44 3", "M-10 22.4C20 22.4 44 11 44-3", 40), ("M35 1C31 10 18 16 2 16", "M27 0C24 6 14 10 2 11", 18, 0, 0.7)]),
        part("M-14 29H14L10 38H20V46H-20V38H-10Z", "M-10 38H10M-20 42H20", [("M13 30L10 38", "M-4 30V38", 6, 0, 0.8), ("M0 46H20", "M0 38H20", 12)]),
        part("M-1 4L25-44L8 6Z", "M2 4L22-37M8-13C12-12 14-10 16-9", [("M8 5L24-42", "M-1 4L24-43", 22, 0, 0.8)])],
    "stormcloud": lambda: [
        part("M4 0L-15 25H-3L-12 50L20 17H5L16 0Z", "M-1 6L-9 19H5L-3 36", [("M15 1L6 15L18 18L-10 47", "M4 1L-3 15L3 22L-9 40", 17, 0, 0.7)]),
        part("M-26 5C-49 5-52-22-31-25C-31-46-2-51 8-36C26-45 44-30 37-15C52-10 48 5 34 5C28 9 20 9 14 5C6 10-6 10-12 5C-17 8-22 8-26 5Z",
             "M-31-25C-24-27-17-23-15-17M-18-40C-10-41-4-37-2-31M8-36C4-34 1-30 2-25M37-15C33-20 27-21 22-18M22-34C27-32 30-28 30-24M-42-10C-36-14-29-12-26-7M-14-6C-8-12 2-11 5-4M14-5C19-10 27-9 30-3",
             [("M40-13C49-7 46 4 34 4", "M28-14C34-8 32-2 24-1", 14, 2, 0.95), ("M30 5C24 8 18 7 12 4", "M27-7C22-9 18-8 14-5", 8, 1, 0.7), ("M12 5C4 9-5 9-12 4", "M6-7C0-10-8-9-12-6", 11, 1, 0.7), ("M-14 6C-20 8-26 6-34 3", "M-22-8C-27-12-34-12-38-9", 9, 1, 0.6), ("M36-24C32-36 20-40 11-36", "M26-22C22-28 16-30 10-28", 10, 1.5, 0.8)])],
    "hourglass": lambda: [
        part("M-19-36C-19-16-3-10-3 0S-19 16-19 36H19C19 16 3 10 3 0S19-16 19-36Z", "M-15-19C-6-15 6-15 15-19M-9-13C-4-10 4-10 8-13M-14 35C-9 22 9 22 14 35M0-8V24M-15-32C-15-24-12-18-9-14M-15 32C-15 26-13 20-10 16",
             [("M18.6-35C18-17 4-10 3-1", "M9-35C8-20 2-12 1-1", 15, 1.5, 0.9), ("M3 1C4 10 18 17 18.6 35", "M1 1C2 12 8 20 9 35", 15, 1.5, 0.9), ("M12 33C8 24 3 23 1 23", "M2 33L1 26", 6)]),
        part(["M-31-36H-26V36H-31Z", "M26-36H31V36H26Z"], "M-26-14H-31M-26 14H-31M26-14H31M26 14H31M-26 0H-31M26 0H31", [("M31-35V35", "M26-35V35", 26, 0, 0.8), ("M-26-35V35", "M-31-35V35", 26, 0, 0.6)]),
        part(["M-35-45H35V-36H-35Z", "M-35 36H35V45H-35Z"], "M-35-41.6H35M-35 41.4H35", [("M0-36.4H35", "M0-45H35", 24, 0, 0.6), ("M-8 45H35", "M-8 36H35", 30, 0, 0.7)])],
    "coil": lambda: [
        part(["M-34 36H34V46H-34Z", "M-26 28H26V36H-26Z"], "M-34 40H34", [("M-6 46H34", "M-6 36H34", 24, 0, 0.7), ("M2 36H26", "M2 28H26", 14, 0, 0.8)]),
        part("M-4-30H4V28H-4Z", "", [("M4-29V28", "M-4-29V28", 34, 0, 0.6)]),
        *[part(f"M-22 {y}C-22 {y - 7} 22 {y - 7} 22 {y}V{y + 4}C22 {y + 11}-22 {y + 11}-22 {y + 4}Z", f"M-22 {y}C-22 {y + 7} 22 {y + 7} 22 {y}",
               [(f"M4 {y + 9}C14 {y + 9} 22 {y + 7} 22 {y + 4}", f"M4 {y + 5}C14 {y + 5} 22 {y + 3} 22 {y}", 12)]) for y in (19, 9, -1, -11, -21)],
        ball(0, -39, 10), part("M10-43L22-47L19-38L34-42L30-33L47-37M-10-41L-22-37L-20-45L-36-39L-34-47L-48-41", "", open=True)],
    "crystal": lambda: [
        part("M0-46L20-26L17 26L0 44L-17 26L-20-26Z", "M0-46L-5-22L-4 24L0 44M-20-26L-5-22L20-26M-17 26L-4 24L17 26M8-30L7 14M-12-14L-11 10",
             [("M20-25L17 25", "M-5-21L-4 23", 25, 0, 0.85), ("M19-27L1-45", "M-4-23L0-44", 10, 0, 0.9), ("M16 27L1 43", "M-3 25L0 42", 9)]),
        part("M22 4L36 10L40 34L30 46H18L15 26Z", "M22 4L26 20L24 46M15 26L26 20L40 34", [("M37 12L40 34L31 45", "M23 6L26 20L25 45", 15, 0, 0.9)]),
        part("M-24 0L-14 14L-14 38L-22 46H-34L-38 18Z", "M-24 0L-27 18L-26 46M-38 18L-27 18L-14 14", [("M-16 12L-14 38L-21 45", "M-24 3L-27 20L-25 45", 14, 0, 0.9)])],
    "collar": lambda: [
        part("M0-32C28-32 46-20 46-6V6C46 20 28 32 0 32S-46 20-46 6V-6C-46-20-28-32 0-32ZM0-22C-20-22-34-14-34-6S-20 9 0 9S34 2 34-6S20-22 0-22Z",
             "M-46-6C-46 8-28 20 0 20S46 8 46-6M-34-6C-34-1-31 3-26 6V2C-30-1-31-4-31-7",
             [("M-6 32C24 32 46 21 46 6", "M-6 20.4C24 20.4 46 9 46-5", 48, 0, 0.9), ("M-33-4C-32-14-20-20 0-20", "M-30-3C-28-10-18-14 0-14", 20)]),
        *[part("M-3.4-3L0-10L3.4-3L2 3H-2Z", "M0-10V3", [("M3 -3L2 3", "M0-3V3", 4)], x=x, y=y, turn=turn) for x, y, turn in ((-38, 15, -140), (-26, 23, -155), (-13, 27, -168), (13, 27, 168), (26, 23, 155), (38, 15, 140))],
        part("M-7 14H7V28H-7ZM-3.6 18V24H3.6V18Z", "M-7 21H-3.6M0 21H7", [("M7 15V28", "M3.6 15V28", 9)]), part("M0 28A9 9 0 1 1 0 46A9 9 0 1 1 0 28ZM0 32A5 5 0 1 0 0 42A5 5 0 1 0 0 32Z", "", [("M8 34C9 40 6 45 1 46", "M5 35C5 39 4 41 1 42", 9)])],
    "arrows": lambda: [part("M-2-30H2V34H-2ZM0-50L8-28L0-32L-8-28Z", "M0-46V-33", [("M7-29L0.6-46", "M0-33V-45", 9), ("M2-28V34", "M-2-28V34", 36, 0, 0.7)], turn=turn)
                       for turn in (-40, 40, 0)] + [
        part(["M2 24C9 25 11 30 11 36V50L2 42Z", "M-2 24C-9 25-11 30-11 36V50L-2 42Z"], "", [("M2 26V42", "M9 26L11 49", 11), ("M-2 26V42", "M-9 26L-11 49", 11)], turn=turn) for turn in (-40, 40, 0)] + [
        part("M-9-4L9-8L10 2L-8 7Z", "M-9-1L9-5M-8 3L10-1", [("M9-7L10 2", "M0-6L1 4", 6)])],
    "antlers": lambda: [
        part("M4 30C8 12 26 12 32-2C36-12 34-26 28-40L32-48C40-34 44-14 38 0C46-4 48-12 48-20L50-14C51-2 44 8 34 11C26 17 16 20 12 32Z",
             "M8 30C12 16 26 16 34 4C39-8 38-24 31-42M12 26C14 22 17 19 21 17M36-6C38-14 38-22 36-30",
             [("M12 31C16 20 26 16 34 10C42 6 47 0 49-10", "M6 27C12 13 28 13 34 0C38-3 43-7 47-14", 26, 0, 0.6), ("M37-4C41-16 38-34 32-46", "M33-4C37-16 34-32 29-41", 20, 0, 0.7)], mirror=False),
        part("M-4 30C-8 12-26 12-32-2C-36-12-34-26-28-40L-32-48C-40-34-44-14-38 0C-46-4-48-12-48-20L-50-14C-51-2-44 8-34 11C-26 17-16 20-12 32Z",
             "M-8 30C-12 16-26 16-34 4C-39-8-38-24-31-42M-12 26C-14 22-17 19-21 17M-36-6C-38-14-38-22-36-30",
             [("M-6 27C-12 13-28 13-34 0", "M-12 31C-16 20-26 16-34 10", 20, 0, 0.5), ("M-33-4C-37-16-34-32-29-41", "M-37-4C-41-16-38-34-32-46", 18, 0, 0.5)]),
        part(["M21 11C20 0 16-8 10-18C20-12 26-4 28 6Z", "M-21 11C-20 0-16-8-10-18C-20-12-26-4-28 6Z"], "M14-12C20-5 23 0 24 8M-14-12C-20-5-23 0-24 8", [("M27 5C24-4 19-12 12-17", "M21 9C20 0 16-8 11-17", 14, 0, 0.8), ("M-21 9C-20 0-16-8-11-17", "M-27 5C-24-4-19-12-12-17", 14, 0, 0.6)]),
        part("M-15 32C-12 26 12 26 15 32C14 40 8 47 0 48C-8 47-14 40-15 32Z", "M-9 32C-4 30 4 30 9 32M0 31V44M-6 38C-3 40 3 40 6 38", [("M15 32C14 40 8 46 1 48", "M3 30C4 36 3 41 0 44", 13, 1, 0.9)])],
    "flask": lambda: [
        part("M-7-48H7V-40H-7Z", "M-3-48V-40M2-48V-40", [("M7-47V-40", "M0-47V-40", 6)]),
        part("M-9-40H9V-35H7V-20C25-14 35 1 35 16C35 36 18 46 0 46S-35 36-35 16C-35 1-25-14-7-20V-35H-9Z",
             "M-7-35H7M-30 8C-12 2 12 14 30 8M-30 8C-14 14 12 4 30 8M-28 0C-24-9-16-14-8-16M-24 2C-21-4-16-8-11-10M-4-32V-19M8 22A3 3 0 1 0 8.1 22ZM-6 30A4 4 0 1 0-5.9 30ZM14 14A2 2 0 1 0 14.1 14Z",
             [("M34 12C37 32 20 45 2 45.6", "M18 13C20 26 12 34 2 36", 30, 2.5, 0.95), ("M33 6C30-6 20-16 8-19", "M22 4C19-4 14-10 7-13", 13, 2, 0.8), ("M7-34V-21", "M0-34V-21", 8)])],
    "skull": lambda: [
        part("M0-46C28-46 40-27 37-6C36 6 30 10 26 17L23 28H0", "M4-44C20-42 31-31 33-16M28 12C32 9 34 5 35 1M0-32C-1-26 1-22-1-16M8-39C14-37 19-33 22-29",
             [("M37-10C36-30 24-44 6-46", "M24-14C23-28 16-37 4-40", 24, 2.5, 0.85), ("M36 0C34 8 28 12 25 20", "M27 0C27 6 23 10 20 14", 9, 1, 0.9)], mirror=True),
        part(["M7-4C8-12 24-14 27-6C28 4 20 9 14 8C9 7 6 2 7-4Z", "M-7-4C-8-12-24-14-27-6C-28 4-20 9-14 8C-9 7-6 2-7-4Z"], "M10-3C12-9 21-10 24-5M-10-3C-12-9-21-10-24-5",
             [("M7-3C8-11 24-13 26-6", "M9 4C12 8 21 7 25 0", 13), ("M-26-6C-24-13-8-11-7-3", "M-25 0C-21 7-12 8-9 4", 13)]),
        part("M0 5C3 9 6 14 5 18L0 16L-5 18C-6 14-3 9 0 5Z", "M0 5V16", [("M0 6V16", "M4 12V17", 5)]),
        part("M-22 27H22V34C20 38 16 38 14 36C10 40 6 40 4 38C2 40-2 40-4 38C-6 40-10 40-14 36C-16 38-20 38-22 34Z", "M-14 27V36M-4 27V38M4 27V38M14 27V36M-22 31H22", [("M14 36V28", "M22 34V28", 5), ("M4 37V28", "M9 37V28", 5)])],
}


@cache
def signed(name, sign):
    """A sign engraved: its outline, a fine line inside that, what is cut into it, and strokes on the side away from the light."""
    contours, cuts = sign(name)
    lines, shade = [*cuts], []
    for body in contours:
        lines.append(paths.offset(body, -1.7))
        for away, apart in ((3.6, 1.7), (9, 3.0)):
            shadow = paths.subtract(body, body.transformed((1, 0, 0, 1, -away, -away * 1.1)), fill_rule="evenodd")
            shade.append(brush.hatch(shadow, apart, angle="-38deg", fill_rule="evenodd"))
    return [(Part(contours, lines, shade), None)]


@cache
def hidden_by(name):
    """For each part of a drawing, all that no nearer part hides."""
    parts, seen, clips = ENGRAVED[name](), EVERYWHERE, []
    for one in reversed(parts):
        clips.append(seen)
        if not one.open:
            for contour in one.contours:
                seen = paths.subtract(seen, contour, fill_rule=("nonzero", "evenodd"))
    return list(zip(parts, reversed(clips)))


def drawing_of(name, sign):
    """The parts of the picture of a subject, each with what of it is seen. ``sign`` gives the outlines and the cuts of a
    subject that has no drawing of its own."""
    if name in ENGRAVED:
        return hidden_by(name)
    return signed(name, sign)
