"""The window: which openings are cut in the stone, and the glass that is leaded into them.

Everything is laid by twelfths of a turn. Lengths are in shares of the rose's radius for the rose, and in metres for the lancets.
"""

from functools import cache
from math import cos, pi, sin, tau

import numpy as np

from sigil import Graphics, Path, paths, render_cpu, shapes
from sigil.io import to_array

from float_planes.light import linear

PETALS = 12
RADIUS, MIDDLE = 3.1, 7.55              # of the rose, in metres: how large it is, and how high its middle lies
LANCETS = (-3.1, -1.55, 0.0, 1.55, 3.1)     # where the five tall lights under it stand
SILL, SPRING, WIDE = 0.95, 2.75, 0.92   # their feet, where their heads begin, and how wide they are

COBALT, RUBY, GOLD, LEAF, PEARL, VIOLET = "#1238d6", "#b80a18", "#dc921a", "#127d46", "#a9bfb6", "#5a1fb0"
DENSITY = 190                           # pixels of the glass to a metre


def about(radius: float, turns: float) -> tuple[float, float]:
    """A place so far from the middle of the rose, and so many twelfths of a turn round from the top."""
    angle = turns * tau / PETALS - pi / 2
    return radius * cos(angle), radius * sin(angle)


def foiled(x: float, y: float, radius: float, foils: int, turned: float = 0.0) -> Path:
    """A round cut of so many smaller rounds, as a quatrefoil is of four."""
    small = radius * (0.56 if foils == 4 else 0.46)
    rounds = [shapes.circle(radius=small, x=x + (radius - small) * cos(turned + k * tau / foils), y=y + (radius - small) * sin(turned + k * tau / foils))
              for k in range(foils)]
    return paths.union(*rounds, shapes.circle(radius=0.62 * radius, x=x, y=y))


def petal(turn: float) -> Path:
    """A drop with its point to the middle: a small round, a large one, and what lies between them."""
    (x0, y0), (x1, y1) = about(0.258, turn), about(0.455, turn)
    small, large = 0.026, 0.088
    angle = turn * tau / PETALS - pi / 2
    side = pi / 2 + np.arcsin((large - small) / 0.197)
    ends = [(x0 + small * cos(angle + side), y0 + small * sin(angle + side)), (x1 + large * cos(angle + side), y1 + large * sin(angle + side)),
            (x1 + large * cos(angle - side), y1 + large * sin(angle - side)), (x0 + small * cos(angle - side), y0 + small * sin(angle - side))]
    return paths.union(shapes.polygon(ends), shapes.circle(radius=small, x=x0, y=y0), shapes.circle(radius=large, x=x1, y=y1))


@cache
def openings() -> dict[str, list[tuple[Path, float, float, float, float]]]:
    """Each kind of opening of the rose: its outline, its middle, how large it is, and how far round it lies in turns of a twelfth."""
    made = {"eye": [(foiled(0, 0, 0.175, PETALS, pi / 12), 0.0, 0.0, 0.175, 0.0)]}
    made["petals"] = [(petal(k), *about(0.455, k), 0.088, float(k)) for k in range(PETALS)]
    made["roundels"] = [(shapes.circle(radius=0.125, x=x, y=y), x, y, 0.125, k + 0.5) for k in range(PETALS) for x, y in [about(0.72, k + 0.5)]]
    made["quatrefoils"] = [(foiled(x, y, 0.05, 4, k * tau / PETALS + pi / 4), x, y, 0.05, float(k)) for k in range(PETALS) for x, y in [about(0.628, k)]]
    made["halves"] = [(paths.intersect(shapes.circle(radius=0.158, x=x, y=y), shapes.circle(radius=0.968)), x, y, 0.158, float(k))
                      for k in range(PETALS) for x, y in [about(0.955, k)]]
    made["eyelets"] = [(shapes.circle(radius=0.038, x=x, y=y), x, y, 0.038, k + 0.5) for k in range(PETALS) for x, y in [about(0.925, k + 0.5)]]
    return made


def lancet(x: float, wide: float = WIDE, foot: float = SILL, spring: float = SPRING) -> Path:
    """A tall light with a pointed head, in metres, its feet at y = -foot: a path's y runs down."""
    half = wide / 2
    head = [(x - half + wide * (1 - cos(turn)), -(spring + wide * sin(turn))) for turn in np.linspace(0, pi / 3, 12)]
    return shapes.polygon([(x - half, -foot), *head, *[(2 * x - px, py) for px, py in head[-2::-1]], (x + half, -foot)])


class Glazier:
    """A pen that sets panes: every one a little different in its colour, with lead round it."""

    def __init__(self, pen: Graphics, lead: float, seed: int):
        self.pen, self.lead, self.chance = pen, lead, np.random.default_rng(seed)

    def pane(self, path: Path, color: str, lead: float = 1.0) -> None:
        red, green, blue = (int(color[at:at + 2], 16) / 255 for at in (1, 3, 5))
        light, lean = self.chance.uniform(0.62, 1.12), self.chance.uniform(-0.05, 0.05)
        self.pen.fill(tuple(float(np.clip(each * light + lean, 0, 1)) for each in (red, green + 0.4 * lean, blue)))
        self.pen.stroke("#000000")
        self.pen.stroke_width(self.lead * lead)
        self.pen.path(path)

    def ring(self, x, y, inner, outer, count, colors, turned=0.0) -> None:
        """A ring cut into so many panes, their colours by turns."""
        for k in range(count):
            self.pane(shapes.sector(start=turned + k * tau / count, end=turned + (k + 1) * tau / count, inner_radius=inner / outer, radius=outer, x=x, y=y), colors[k % len(colors)])

    def beads(self, x, y, radius, size, count, color=PEARL, turned=0.0) -> None:
        for k in range(count):
            self.pane(shapes.circle(radius=size, x=x + radius * cos(turned + k * tau / count), y=y + radius * sin(turned + k * tau / count)), color, 0.7)

    def rosette(self, x, y, radius, turned, petals, colors) -> None:
        """A flower of pointed leaves about an eye."""
        for k in range(petals):
            angle = turned + k * tau / petals
            wide = 0.9 * pi / petals
            leaf = [(x + 0.18 * radius * cos(angle), y + 0.18 * radius * sin(angle)), (x + 0.62 * radius * cos(angle - wide), y + 0.62 * radius * sin(angle - wide)),
                    (x + radius * cos(angle), y + radius * sin(angle)), (x + 0.62 * radius * cos(angle + wide), y + 0.62 * radius * sin(angle + wide))]
            self.pane(shapes.polygon(leaf), colors[k % len(colors)], 0.8)
        self.pane(shapes.circle(radius=0.26 * radius, x=x, y=y), colors[-1])

    def border(self, outline: Path, wide: float, long: float, colors) -> None:
        """A band inside an outline, cut into panes of one length."""
        around = outline.length()
        count = max(1, round(around / long / len(colors))) * len(colors)
        self.pen.no_fill()
        self.pen.stroke_linecap("butt")
        self.pen.stroke("#000000")
        self.pen.stroke_width(2 * wide + 2.6 * self.lead)
        self.pen.path(outline)
        for k in range(count):                      # an outline is clipped to itself, so half of each stroke is seen
            start, end = (outline.point_at_length(around * at / count) for at in (k + 0.09, k + 0.91))
            middle = outline.point_at_length(around * (k + 0.5) / count)
            color, light = colors[k % len(colors)], self.chance.uniform(0.55, 1.1)
            self.pen.stroke(tuple(min(1.0, int(color[at:at + 2], 16) / 255 * light) for at in (1, 3, 5)))
            self.pen.stroke_width(2 * wide)
            self.pen.polygon([each[:2] for each in (start, middle, end)], closed=False)

    def diaper(self, box, step, colors) -> None:
        """Lozenges over a whole field, each of two or three panes' colour by its place."""
        left, top, right, foot = box
        for row in range(int((foot - top) / step * 2) + 2):
            for column in range(int((right - left) / step) + 2):
                x, y = left + (column + 0.5 * (row % 2)) * step, top + row * step / 2
                self.pane(shapes.polygon([(x - step / 2, y), (x, y - step / 2), (x + step / 2, y), (x, y + step / 2)]), colors[(row + 2 * column) % len(colors)], 0.7)


def _rose(glazier: Glazier) -> None:
    pen, made = glazier.pen, openings()
    for outline, x, y, size, turn in made["eye"]:
        with pen.layer(clip=outline):
            glazier.ring(x, y, 0.115, 0.2, 24, (COBALT, COBALT, RUBY, COBALT))
            glazier.beads(x, y, 0.139, 0.017, 12, RUBY, pi / 12)
            glazier.ring(x, y, 0.096, 0.115, 36, (PEARL, RUBY))
            glazier.ring(x, y, 0.0, 0.096, 12, (COBALT,), pi / 12)
            glazier.rosette(x, y, 0.09, 0, 12, (GOLD, RUBY, PEARL))
    for outline, x, y, size, turn in made["petals"]:
        angle = turn * tau / PETALS - pi / 2
        with pen.layer(clip=outline):
            glazier.diaper((min(x, about(0.24, turn)[0]) - 0.12, min(y, about(0.24, turn)[1]) - 0.12, max(x, about(0.24, turn)[0]) + 0.12, max(y, about(0.24, turn)[1]) + 0.12), 0.036, (COBALT, COBALT, VIOLET, COBALT, COBALT))
            glazier.border(outline, 0.017, 0.030, (RUBY, COBALT) if int(turn) % 2 else (GOLD, RUBY, RUBY))
            glazier.pane(shapes.circle(radius=0.062, x=x, y=y), COBALT if int(turn) % 2 else RUBY)
            glazier.ring(x, y, 0.036, 0.055, 12, (RUBY, COBALT) if int(turn) % 2 else (COBALT, COBALT, LEAF), angle)
            glazier.rosette(x, y, 0.036, angle, 6, (GOLD, PEARL, RUBY))
            for far, small in ((0.340, 0.026), (0.290, 0.015)):
                px, py = about(far, turn)
                glazier.pane(shapes.circle(radius=small, x=px, y=py), RUBY if int(turn) % 2 == 0 else GOLD)
                glazier.pane(shapes.circle(radius=0.5 * small, x=px, y=py), PEARL if far > 0.3 else COBALT)
    for outline, x, y, size, turn in made["roundels"]:
        odd = int(turn) % 2
        angle = turn * tau / PETALS - pi / 2
        with pen.layer(clip=outline):
            glazier.ring(x, y, 0.108, 0.14, 24, (RUBY, COBALT) if odd else (COBALT, VIOLET), angle)
            glazier.beads(x, y, 0.1165, 0.0072, 24, PEARL, angle + pi / 24)
            glazier.ring(x, y, 0.078, 0.108, 16, (COBALT, COBALT, COBALT, RUBY) if odd else (RUBY, RUBY, RUBY, COBALT), angle)
            glazier.ring(x, y, 0.070, 0.078, 24, (GOLD, PEARL), angle)
            glazier.ring(x, y, 0.0, 0.070, 8, (RUBY, COBALT) if odd else (COBALT, COBALT), angle)
            glazier.rosette(x, y, 0.064, angle, 8, (GOLD, LEAF) if odd else (PEARL, RUBY))
            glazier.pane(shapes.circle(radius=0.017, x=x, y=y), COBALT if odd else GOLD)
    for outline, x, y, size, turn in made["quatrefoils"]:
        angle = turn * tau / PETALS
        with pen.layer(clip=outline):
            glazier.ring(x, y, 0.0, 0.07, 8, (COBALT, COBALT, COBALT, VIOLET), angle)
            glazier.beads(x, y, 0.028, 0.0115, 4, GOLD, angle + pi / 4)
            glazier.pane(shapes.circle(radius=0.013, x=x, y=y), RUBY)
    for outline, x, y, size, turn in made["halves"]:
        angle = turn * tau / PETALS - pi / 2
        with pen.layer(clip=outline):
            glazier.ring(x, y, 0.132, 0.165, 32, (COBALT, RUBY), angle)
            glazier.ring(x, y, 0.121, 0.132, 48, (PEARL, GOLD), angle)
            glazier.ring(x, y, 0.074, 0.121, 20, (COBALT, COBALT, VIOLET), angle)
            glazier.beads(x, y, 0.098, 0.014, 10, RUBY, angle + pi / 10)
            glazier.ring(x, y, 0.062, 0.074, 20, (GOLD, LEAF), angle)
            glazier.ring(x, y, 0.0, 0.062, 10, (RUBY, COBALT), angle)
            glazier.pane(shapes.circle(radius=0.024, x=x, y=y), PEARL)
    for outline, x, y, size, turn in made["eyelets"]:
        with pen.layer(clip=outline):
            glazier.ring(x, y, 0.0, 0.05, 6, (RUBY, RUBY, GOLD), turn)
            glazier.pane(shapes.circle(radius=0.014, x=x, y=y), COBALT)


def _lancets(glazier: Glazier) -> None:
    pen = glazier.pen
    for place, x in enumerate(LANCETS):
        outline, odd = lancet(x), place % 2
        with pen.layer(clip=outline):
            glazier.diaper((x - WIDE / 2 - 0.1, -SPRING - WIDE, x + WIDE / 2 + 0.1, -SILL + 0.1), 0.116, (COBALT, COBALT, RUBY, COBALT) if odd else (RUBY, COBALT, COBALT, RUBY, COBALT))
            glazier.border(outline, 0.092, 0.115, (COBALT, COBALT, RUBY) if odd else (RUBY, COBALT))
            glazier.border(paths.offset(outline, -0.104), 0.016, 0.05, (PEARL, GOLD) if odd else (GOLD, PEARL))
            for step, y in enumerate((-1.32, -1.92, -2.52, -3.06)):
                size = 0.25 if step < 3 else 0.17
                turned = pi / 8
                glazier.ring(x, y, 0.80 * size, size, 20, (GOLD, RUBY) if odd else (GOLD, LEAF))
                glazier.ring(x, y, 0.44 * size, 0.80 * size, 16, (RUBY, RUBY, COBALT) if (step + place) % 2 else (COBALT, COBALT, COBALT, VIOLET), turned)
                glazier.ring(x, y, 0.0, 0.44 * size, 8, (COBALT, RUBY), turned)
                glazier.rosette(x, y, 0.60 * size, 0, 8, (GOLD, RUBY, PEARL) if (step + place) % 2 == 0 else (PEARL, GOLD, LEAF))
            for y in (-1.62, -2.22, -2.80):         # iron bars that carry the weight of the glass
                pen.stroke("#000000")
                pen.stroke_width(0.03)
                pen.line(x - WIDE / 2, y, x + WIDE / 2, y)


FIELD = (4.0, 0.5, 11.0)                # half the width of the sheet of glass, and the heights of its foot and its head


@cache
def window() -> np.ndarray:
    """How much of each colour the glass lets through at every place of the wall, from 0 to 1, in plain light; stone and lead let nothing."""
    half, foot, head = FIELD
    wide, high = int(2 * half * DENSITY), int((head - foot) * DENSITY)
    pen = Graphics(wide, high)
    pen.clear("#000000")
    pen.scale(DENSITY)
    pen.translate(half, head)
    pen.stroke_linejoin("round")
    with pen.state():
        pen.translate(0, -MIDDLE)
        pen.scale(RADIUS)
        _rose(Glazier(pen, 0.0062, 3))
    _lancets(Glazier(pen, 0.017, 8))
    return linear(to_array(render_cpu(pen.finish(), wide, high))[..., :3] / 255).astype(np.float32)
