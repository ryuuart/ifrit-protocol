"""The drawing board: an eye, the sheet before it, and what a draughtsman does there, which is to lay a wash and to rule a line.

Nothing here has a colour. What is laid is how much of each pigment and how many coats of ink, as numbers in four drawings of
one size, and the program that shows the sheet turns those into wet paper.
"""

from contextlib import contextmanager
from math import cos, sin

import numpy as np
from sigil.compositor import shader

from sigil import Graphics, Path

WIDTH, HEIGHT = 1600, 1300

#: Pigments of a wash: the sepia of wood, the pale tint of calf, and the carmine of what is cut, each from 0 to 1.
BARE, WOOD, PALE_WOOD, CARMINE = (0, 0, 0), (0.55, 0, 0), (0.22, 0, 0), (0, 0, 1)
DEEPEST = 64                                                 # floors are counted as far as this, and no wash is darker after


def over(*drawings):
    """Drawings laid over one another, the last on top."""
    if len(drawings) == 1:
        return drawings[0]
    laid = "".join(f"    laid += sample(input{index}, uv) * (1.0 - laid.a);\n" for index in reversed(range(len(drawings))))
    return shader(f"fn shade(uv: vec2<f32>) -> vec4<f32> {{\n    var laid = vec4<f32>(0.0);\n{laid}    return laid;\n}}", *drawings)


def stroked(pen, path, paint, wide):
    """The line round a path, by a pen that then draws no lines again."""
    pen.no_fill()
    pen.stroke(paint)
    pen.stroke_width(wide)
    pen.path(path)
    pen.no_stroke()


def board_edge(x, y, inked=92):
    """How far a place of the sheet is to the right of where ink stops."""
    return x - inked - 0.05 * y - 0.62 * np.maximum(y - 600, 0)


class View:
    """An eye before a sheet. With a ``mirror``, a plane across the row, it sees what the glass there gives back: every place is
    where it stands behind the glass."""

    def __init__(self, eye, yaw, dip, focal, axis, mirror=None):
        self.eye, self.yaw, self.dip, self.focal, self.axis, self.mirror = np.array(eye, float), yaw, dip, focal, axis, mirror
        level = np.array([-sin(yaw), 0, -cos(yaw)])
        self.across = np.array([cos(yaw), 0, -sin(yaw)])
        self.forward = level * cos(dip) - (0, sin(dip), 0)
        self.upward = level * sin(dip) + (0, cos(dip), 0)

    def through(self, mirror):
        return View(self.eye, self.yaw, self.dip, self.focal, self.axis, mirror)

    def stands(self):
        """Where the eye is for what it sees: its own place, or that behind the glass."""
        return self.eye if self.mirror is None else self.eye * (-1, 1, 1) + (2 * self.mirror, 0, 0)

    def seen(self, places):
        """Where places come on the sheet, and how deep they lie."""
        places = np.asarray(places, float)
        if self.mirror is not None:
            places = places * (-1, 1, 1) + (2 * self.mirror, 0, 0)
        away = places - self.eye
        deep = away @ self.forward
        safe = np.where(deep > 0.05, deep, 0.05)
        return np.stack([self.axis[0] + self.focal * (away @ self.across) / safe, self.axis[1] - self.focal * (away @ self.upward) / safe], -1), deep

    def vanishing(self, way):
        """Where all lines that go one way come together."""
        way = np.asarray(way, float)
        return (self.axis[0] + self.focal * (way @ self.across) / (way @ self.forward),
                self.axis[1] - self.focal * (way @ self.upward) / (way @ self.forward))

    def scale(self, place):
        """How many units of the sheet a metre has at a place."""
        return self.focal / max(float(self.seen(place)[1]), 0.3)


class Board:
    """Drawings of one thing, over one another by the painter's rule, so that what stands before something covers it in each: the
    pigments, the coats (of light and of depth, and in blue the traveller's own colour), the lines, and what of the
    traveller's way can be seen.

    The library draws solids as pixels, by ``sigil.world``, and draws no outline of one as a path; so what is hidden goes here by
    painting from the farthest to the nearest.
    """

    def __init__(self, view, inked=None, ground=True):
        self.view, self.inked = view, inked
        self.sets = []
        self.go_on()
        if ground:                                           # a board without one is clear, to lie over another
            for pen, paint in zip(self.all, ("black", "black", "white", "black"), strict=True):
                pen.clear(paint)
        self.floors, self.paler, self.ways = 0, 0, False     # floors over what is drawn, coats that are left out, whether the way passes behind
        self.chance = np.random.default_rng(5)

    # workaround: the rasteriser counts the columns of all edges of one drawing in numbers that hold a half only up to 2 to the
    # 23rd, and past that shows every second column of pixels twice; so a drawing of more edges is made of several, laid over
    # one another before anything reads them.
    def go_on(self):
        """Goes on in four drawings that are clear, over those there are."""
        self.pigment, self.coat, self.line, self.way = self.all = [Graphics(WIDTH, HEIGHT) for _ in range(4)]
        self.sets.append(self.all)
        for pen in self.all:
            pen.no_stroke()
            pen.stroke_linecap("round")
            pen.stroke_linejoin("round")

    def drawings(self):
        """What was drawn: pigments, coats, lines and way."""
        return [over(*drawings) for drawings in zip(*self.sets, strict=True)]

    @contextmanager
    def glass(self, mirror, pane):
        """What is drawn meanwhile is drawn as a glass shows it: behind it, within its edge, and a coat paler."""
        view, self.view, self.paler = self.view, self.view.through(mirror), 1
        layers = [pen.layer(clip=pane) for pen in self.all]
        for layer in layers:
            layer.__enter__()
        try:
            yield
        finally:
            for layer in reversed(layers):
                layer.__exit__(None, None, None)
            self.view, self.paler = view, 0

    def wash(self, rings, pigment, coats, blue=0.0, covers=True):
        """Lays areas that are given in space by their edges."""
        rings = rings if isinstance(rings, list) else [rings]
        flats = []
        for ring in rings:
            flat, deep = self.view.seen(ring)
            if deep.min() > 0.3:
                flats.append(flat)
        if flats:
            self.lay(Path.polygons(flats), pigment, coats, blue, covers)

    def lay(self, path, pigment, coats, blue=0.0, covers=True):
        """Lays an area of the sheet; where it ``covers``, the lines under it go."""
        self.pigment.fill(pigment)
        self.pigment.path(path)
        self.coat.fill((max(coats - self.paler * (coats > 1), 0) / 10, min(self.floors, DEEPEST) / DEEPEST, blue))
        self.coat.path(path)
        if covers:
            self.line.fill("white")
            self.line.path(path)
            if self.ways:
                self.way.fill("black")
                self.way.path(path)

    def shade(self, dark):
        dark = dark * (0.62 if self.paler else 1.0)
        return (1 - dark,) * 3

    def rule(self, ends, weight, dark=1.0, over=0.0):
        """Straight lines with the ruling pen, given by their ends in space. Where two meet a draughtsman lets them cross by a hair,
        ``over``, so that the corner is sharp. To the left each stops where the pen was lifted, no two at one place."""
        flat, deep = self.view.seen(np.asarray(ends, float).reshape(-1, 2, 3))
        flat = flat[deep.min(1) > 0.3]
        if self.inked is not None and len(flat):
            lift = self.chance.uniform(0, 1, len(flat))**2 * 58
            here = self.past(flat) - lift[:, None]
            flat, here = flat[here.max(1) > 0], here[here.max(1) > 0]
            share = np.clip(here / np.where(np.abs(here - here[:, ::-1]) < 1e-6, 1, here - here[:, ::-1]), 0, 1)
            flat = np.where((here < 0)[..., None], flat + (flat[:, ::-1] - flat) * share[..., None], flat)
        if not len(flat):
            return
        if over:
            way = flat[:, 1] - flat[:, 0]
            way /= np.maximum(np.linalg.norm(way, axis=1), 1e-6)[:, None]
            run = over * self.chance.uniform(0.3, 1.3, (len(flat), 2, 1))
            flat = np.stack([flat[:, 0] - way * run[:, 0], flat[:, 1] + way * run[:, 1]], 1)
        self.line.stroke(self.shade(dark))
        self.line.stroke_width(weight)
        self.line.lines(flat.reshape(-1, 4))
        self.line.no_stroke()

    def past(self, flat):
        """How far places of the sheet are to the right of where ink stops."""
        return board_edge(flat[..., 0], flat[..., 1], self.inked)

    def run(self, places, weight, dark=1.0):
        """A line through places in space, as a curved ruler guides it."""
        self.drawn(self.view.seen(places), weight, dark)

    def drawn(self, seen, weight, dark):
        flat, deep = seen
        if self.inked is not None and len(flat):
            flat = flat[self.past(flat) > 10]
        if deep.min() > 0.3 and len(flat) > 1:
            self.line.no_fill()
            self.line.stroke(self.shade(dark))
            self.line.stroke_width(weight)
            self.line.path(Path.polygon(flat, closed=False))
            self.line.no_stroke()

    def bar(self, places, thick, pigment, coats, weight, dark=1.0):
        """A round bar of a thickness in metres: its two edges, and the wash between them."""
        flat, deep = self.view.seen(places)
        if deep.min() < 0.3:
            return
        if self.inked is not None and (here := self.past(flat)).min() < 0:
            if here.max() <= 0:
                return
            along = np.linspace(0, len(flat) - 1, 60)
            flat = np.column_stack([np.interp(along, np.arange(len(flat)), flat[:, part]) for part in (0, 1)])
            flat = flat[self.past(flat) > self.chance.uniform(0, 30)]
            if len(flat) < 2:
                return
        wide = self.view.focal * thick / deep.mean()
        path = Path.polygon(flat, closed=False)
        strokes = [(self.line, self.shade(dark), wide + weight), (self.pigment, pigment, wide),
                   (self.coat, (coats / 10, min(self.floors, DEEPEST) / DEEPEST, 0), wide)]
        if wide > weight:
            strokes.insert(1, (self.line, "white", wide - weight))
        if self.ways:
            strokes.append((self.way, "black", wide + weight))
        for pen, paint, width in strokes:
            pen.no_fill()
            pen.stroke(paint)
            pen.stroke_width(width)
            pen.path(path)
            pen.no_stroke()
