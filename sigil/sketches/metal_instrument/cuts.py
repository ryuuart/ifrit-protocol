"""Drawings of what is cut through: the metal hatched, the tool's mark in ink and what is measured in red. Lengths are millimetres."""

from __future__ import annotations

from collections.abc import Sequence
from math import cos, pi, sin

from sigil import Graphics, Path, kit, paths, shapes
from .forms import block, reached, words
from .meter import Movement

INK, RED, ASH, PALE = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, "#f4f2ed"


class Cut:
    """A pen that draws in millimetres, about a middle that is in the middle of its room."""

    def __init__(self, pen: Graphics, high: float, middle: tuple[float, float] = (0, 0)):
        self.pen, self.scale = pen, pen.height / high
        pen.translate(pen.width / 2, pen.height / 2)
        pen.scale(self.scale)
        pen.translate(-middle[0], -middle[1])
        self.middle, self.wide = middle, pen.width / self.scale
        self.high = high

    def hair(self, width: float, color: str = INK):
        """A line so many units of the page wide."""
        self.pen.no_fill()
        self.pen.stroke(color)
        self.pen.stroke_width(width / self.scale)

    def metal(self, area: Path, fill: str = PALE, *, lean: float = 1, apart: float = 5):
        pen, (left, top, wide, high) = self.pen, area.bounds()
        pen.no_stroke()
        pen.fill(fill)
        pen.path(area)
        step = apart / self.scale
        with pen.layer(clip=area):
            self.hair(0.7)
            x = left - high
            while x < left + wide + high:
                pen.line(x, top + (high if lean > 0 else 0), x + high, top + (0 if lean > 0 else high))
                x += step
        self.hair(1.1)
        pen.path(area)

    def solid(self, area: Path, color: str = INK):
        self.pen.no_stroke()
        self.pen.fill(color)
        self.pen.path(area)

    def line(self, *points: Sequence[float], color: str = INK, width: float = 1.1, dash: Sequence[float] = ()):
        self.hair(width, color)
        if dash:
            self.pen.stroke_dasharray([each / self.scale for each in dash])
        self.pen.polygon(points, closed=False)
        if dash:
            self.pen.stroke_dasharray(None)

    def said(self, what: str, x: float, y: float, *, color: str = INK, size: float = 10, weight: int = 500, align: str = "center"):
        self.pen.no_stroke()
        self.pen.fill(color)
        self.pen.text_style(font_family=kit.SANS, font_size=size / self.scale, font_weight=weight)
        self.pen.text_align(align)
        self.pen.text(what, x, y)

    def measured(self, what: str, start: tuple[float, float], end: tuple[float, float], *, off: float = 0, align: str = "center", size: float = 10):
        """A length in red: a line with a tick at each end, and what it comes to beside it."""
        (x0, y0), (x1, y1) = start, end
        tick, level = 3 / self.scale, abs(y1 - y0) < abs(x1 - x0)
        self.line(start, end, color=RED, width=1)
        for x, y in (start, end):
            self.line((x, y - tick) if level else (x - tick, y), (x, y + tick) if level else (x + tick, y), color=RED, width=1)
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        self.said(what, x if level else x + off, y + off if level else y + 3.5 / self.scale, color=RED, size=size, weight=700,
                  align=align if level else "left" if off > 0 else "right")


def edge_cut(width: float, rounded: bool = False):
    """The corner of a plate, cut through, with its edge taken off by so much."""
    def draw(pen: Graphics):
        cut = Cut(pen, 7.4, (1.2, 1.2))
        corner = [(-1.5, 9), (-1.5, width)]
        corner += [(-1.5 + width * (1 - cos(at * pi / 24)), width * (1 - sin(at * pi / 24))) for at in range(1, 12)] if rounded and width else []
        cut.metal(shapes.polygon([*corner, (-1.5 + width, 0), (14, 0), (14, 9)]))
        if width:
            cut.line((-1.5, width), *(corner[2:]), (-1.5 + width, 0), color=RED, width=2.4)
    return draw


def groove(kind: str):
    """What stands in a cut 1.4 wide: nothing, or paint that is level with the face or a little under it."""
    def draw(pen: Graphics):
        cut = Cut(pen, 2.6, (0, 0.5))
        deep = 0.9 if kind != "v" else 0.75
        shape = [(-0.7, 0), (0, 0.75), (0.7, 0)] if kind == "v" else [(-0.7, 0), (-0.7, deep), (0.7, deep), (0.7, 0)]
        cut.metal(shapes.polygon([(-4, 0), *shape, (4, 0), (4, 3), (-4, 3)]))
        level = {"flush": 0.0, "sunk": 0.22}.get(kind)
        if level is not None:
            cut.solid(shapes.polygon([(-0.7, level), (-0.7, deep), (0.7, deep), (0.7, level)]))
        if kind == "empty" or kind == "v":
            for x, way in ((-1.15, 1), (-0.8, 1)):          # light from the upper left, which meets one wall alone
                end = (x + 1.15 * way, 0.32) if kind == "v" else (0.7, 0.75 - 0.35 * (x > -1))
                cut.line((x - 0.35, -0.6), end, color=RED, width=1)
        if kind == "sunk":
            cut.measured("", (0.95, 0), (0.95, 0.22))
            cut.said("0.2", 0.95, -0.12, color=RED, weight=700)
    return draw


def lettering(sizes: Sequence[float] = (6, 4, 3, 2), tool: float = 0.3, said: str = "0.775 V"):
    """Words in several sizes as one tool leaves them, in ink, over what it cannot enter, in red. Answers the drawing and the shares lost."""
    drawings, lost, x = [], [], 1.0
    for size in sizes:
        whole = paths.union(words(said, x, 7.6, size, anchor="start"))
        left = reached(whole, tool)
        lost.append(1 - _area(left) / _area(whole))
        drawings.append((whole, left, x, size))
        x += whole.bounds()[2] + 5

    def draw(pen: Graphics):
        cut = Cut(pen, 13, (x / 2 - 2.0, 6))
        for (whole, left, start, size), share in zip(drawings, lost):
            cut.solid(whole, RED)
            cut.solid(left)
            cut.said(f"{size} high, {share:.0%} lost", start, 10.6, color=ASH, size=11, align="left")
    return draw, lost


def _area(path: Path) -> float:
    """What a path encloses, by its own outline as straight lines."""
    total = 0.0
    for part in path.subpaths():
        long = part.length()
        places = [part.point_at_length(long * at / 240)[:2] for at in range(240)]
        total += sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(places, places[1:] + places[:1])) / 2
    return abs(total)


def meter_cut(meter: Movement, slant: float):
    """Card, needle and glass, cut across the way the needle points, and the two ways an eye looks past it."""
    def draw(pen: Graphics):
        cut = Cut(pen, 17, (0, 3.6))
        half = 14.0
        glass, card, blade = 0.0, meter.glass, meter.glass - meter.needle
        cut.solid(block(2 * half, 0.7, 0, 0, glass), "#c3cbc9")
        cut.hair(0.8)
        cut.pen.path(block(2 * half, 0.7, 0, 0, glass))
        cut.metal(shapes.xywh(-half, card, 2 * half, 0.9), apart=4)
        cut.solid(block(3, 0.9, 0, -4, card + 0.45), "#aab0b3")
        cut.solid(shapes.polygon([(-0.16, blade - 0.55), (0.16, blade - 0.55), (0.16, blade), (-0.16, blade)]))
        across = meter.needle * sin(slant) / cos(slant)
        rise = blade + 5.4
        cut.line((0, card), (0, -4.6), color=ASH, width=1, dash=(3, 3))
        cut.line((-across, card), (rise * sin(slant) / cos(slant), -5.4 + 0.0), color=RED, width=1.3)
        cut.solid(shapes.circle(x=-across, y=card, radius=0.28), RED)
        cut.measured(f"{across:.1f}", (-across, card + 2.0), (0, card + 2.0), off=1.5)
        cut.measured(f"{meter.needle:g}", (9, blade), (9, card), off=0.7)
        cut.measured(f"{meter.glass:g}", (12.6, glass), (12.6, card), off=0.7)
        cut.said("glass", -half + 0.2, -0.9, color=ASH, align="left")
        cut.said("card", -half + 0.2, card - 0.5, color=ASH, align="left")
        cut.said("needle", -0.8, blade - 0.6, color=ASH, align="right")
        cut.said("eye, square", -0.5, -3.7, color=ASH, align="right")
        cut.said(f"eye, {slant * 180 / pi:.0f}° aside", 7.4, -3.7, color=RED, align="left")
    return draw


def gap_cut(gap: float):
    """A button in its hole. What light finds its way down the gap is drawn as far as it comes, at 45 degrees."""
    def draw(pen: Graphics):
        cut = Cut(pen, 7, (0.6, 1.7))
        cut.metal(shapes.polygon([(-12, 0), (-gap, 0), (-gap, 9), (-12, 9)]))
        cut.metal(shapes.polygon([(0, -1.6), (0.4, -2), (12, -2), (12, 9), (0, 9)]), lean=-1)
        cut.solid(block(gap, 9 - min(gap, 6), 0, -gap / 2, (9 + min(gap, 6)) / 2))
        cut.line((-gap - 1.7, -1.7), (0, 0 + gap), color=RED, width=1)
    return draw


def screw_cut(proud: float):
    """A head in its cone."""
    def draw(pen: Graphics):
        cut = Cut(pen, 6.4, (0, 0.9))
        cut.metal(shapes.polygon([(-9, 0), (-2.95, 0), (-1.6, 1.35), (-1.6, 5), (-9, 5)]))
        cut.metal(shapes.polygon([(9, 0), (2.95, 0), (1.6, 1.35), (1.6, 5), (9, 5)]))
        up = -proud * 1.6
        head = [(-2.75, up), (-1.3, up), (-1.3, up + 1.1), (1.3, up + 1.1), (1.3, up), (2.75, up), (2.75, up + 0.12), (1.45, up + 1.5), (1.45, 5), (-1.45, 5),
                (-1.45, up + 1.5), (-2.75, up + 0.12)]
        cut.metal(shapes.polygon(head), lean=-1, apart=4)
        if proud:
            cut.line((-9, 0), (9, 0), color=RED, width=1, dash=(3, 3))
    return draw


def pocket_corner(tool: float):
    """A pocket's corner from above, the tool in it, and in red what it leaves of the corner that was drawn."""
    def draw(pen: Graphics):
        cut = Cut(pen, 15, (0, 0))
        wanted = shapes.xywh(-6, -5, 40, 40)
        got = shapes.xywh(-6, -5, 40, 40, corner_radius=(tool, 0, 0, 0))
        cut.metal(paths.subtract(shapes.xywh(-40, -20, 80, 60), wanted))
        cut.solid(paths.subtract(wanted, got), RED)
        cut.line(*[(-6 + tool + tool * cos(at * pi / 24), -5 + tool + tool * sin(at * pi / 24)) for at in range(49)], width=1)
        cut.line((-6 + tool - 0.4, -5 + tool), (-6 + tool + 0.4, -5 + tool), width=1)
        cut.line((-6 + tool, -5 + tool - 0.4), (-6 + tool, -5 + tool + 0.4), width=1)
    return draw

