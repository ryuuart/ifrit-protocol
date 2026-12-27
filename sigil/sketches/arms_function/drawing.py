"""The working drawing of the lamp, by its own numbers: for the sheet that it lights, for the blueprint, and for the page.

It is drawn in millimetres of the lamp, x out from the post and y up from the socket, with (0, 0) at the mouth of that.
"""

from math import atan2, cos, degrees, hypot, pi, sin

import numpy as np

from arms_function.lamp import HIGH, LOW, bell, hull, neck
from arms_function.linkage import BULB, HOOK, HORN, LENGTH, OUT, POST, SHEET, UP, Pose, section, stretched
from sigil import Graphics, Path, kit, shapes

INK, FAINT, LIVE = "#1b1b18", "#8d897e", "#d8001f"
LONG, HIGH_PIN = 1000 * LENGTH, 1000 * POST


def joints(pose: Pose) -> dict[str, tuple[float, float]]:
    """Where the pins are, in millimetres."""
    elbow = LONG * cos(pose.lower), HIGH_PIN + LONG * sin(pose.lower)
    wrist = elbow[0] + LONG * cos(pose.upper), elbow[1] + LONG * sin(pose.upper)
    return {"foot": (0, 0), "low": (0, HIGH_PIN), "elbow": elbow, "wrist": wrist, "yoke": (wrist[0] + 1000 * OUT, wrist[1] + 1000 * UP)}


class Draughtsman:
    """A pen at one scale, whose lines are as wide as they are told however large the lamp is drawn."""

    def __init__(self, pen: Graphics, scale: float, ink: str = INK, paper: str | None = None, weight: float = 1.0):
        self.pen, self.scale, self.ink, self.paper, self.weight = pen, scale, ink, paper, weight

    def at(self, x: float, y: float) -> tuple[float, float]:
        return self.scale * x, -self.scale * y

    def line(self, width: float, color=None, dash=()):
        self.pen.no_fill()
        self.pen.stroke(color or self.ink)
        self.pen.stroke_width(width * self.weight)
        self.pen.stroke_dasharray([part * self.weight for part in dash])

    def part(self, outline: Path, place=(0, 0), lean: float = 0.0, width: float = 1.0, fill=None, across: float = 1.0):
        """An outline in millimetres, y down, about a pin and turned by a lean."""
        with self.pen.state():
            self.pen.translate(*self.at(*place))
            self.pen.scale(1, across)
            self.pen.rotate(-lean)
            self.pen.scale(self.scale)
            self.line(width)
            self.pen.stroke_width(width * self.weight / self.scale)
            if fill or self.paper:
                self.pen.fill(fill or self.paper)
            self.pen.path(outline)
        self.pen.no_fill()

    def pin(self, place, radius: float = 5.4):
        self.line(0.9)
        if self.paper:
            self.pen.fill(self.paper)
        self.pen.circle(*self.at(*place), self.scale * radius)
        self.pen.no_fill()

    def words(self, said: str, x: float, y: float, size: float = 10, color=None, align="left", weight=400):
        """Words at a place of the pen's own."""
        self.pen.no_stroke()
        self.pen.fill(color or self.ink)
        self.pen.text_align(align, "alphabetic")
        self.pen.text_style(font_family=kit.SANS, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
        self.pen.text(said, x, y)
        self.pen.no_fill()

    def measured(self, start, end, off: float, said: str, size: float = 10):
        """A length between two places, on a line so far to the left of it."""
        (x, y), (to_x, to_y) = self.at(*start), self.at(*end)
        long, turned = hypot(to_x - x, to_y - y), atan2(to_y - y, to_x - x)
        with self.pen.state():
            self.pen.translate(x, y)
            self.pen.rotate(turned)
            self.line(0.55, FAINT if self.ink == INK else None)
            self.pen.line(0, -off * 0.25, 0, -off - 4)
            self.pen.line(long, -off * 0.25, long, -off - 4)
            self.pen.line(0, -off, long, -off)
            self.pen.no_stroke()
            self.pen.fill(self.ink)
            for at, way in ((0, 1), (long, -1)):
                self.pen.polygon([(at, -off), (at + 8 * way, -off - 1.7), (at + 8 * way, -off + 1.7)])
            self.words(said, long / 2, -off - 4, size, align="center")


def elevation(by: Draughtsman, pose: Pose, end: bool = True, springs: bool = True):
    """The lamp from its side. A shade that is rolled out of the plane is seen as much shorter."""
    pins = joints(pose)
    ear, plate = hull((0, -0.05), (0.002, 0), (0, HORN), LOW.beside, round_=8.5), hull((0, 0), LOW.beside, HIGH.beside, (0, HORN), round_=8.5)
    bar = lambda wide: shapes.xywh(-6, -wide / 2, LONG + 12, wide, corner_radius=wide / 2.2)
    for start, lean, this in ((pins["low"], pose.lower, LOW), (pins["elbow"], pose.upper, HIGH)):
        x, y = this.beside
        by.part(bar(9), (start[0] + 1000 * x, start[1] + 1000 * y), lean)
        by.part(bar(11), start, lean)
    by.part(shapes.xywh(-6, 0, 12, 40), (0, 0))
    by.part(shapes.xywh(-14, -22, 28, 22, corner_radius=2), (0, 0))
    by.part(shapes.xywh(-7, -62, 14, 40), (0, 0))
    by.part(ear, pins["low"], width=1.3)
    by.part(plate, pins["elbow"], width=1.3)
    if springs:
        for start, lean in ((pins["low"], pose.lower), (pins["elbow"], pose.upper)):
            way, long = atan2(HOOK * sin(lean) - HORN, HOOK * cos(lean)), 1000 * float(stretched(lean))
            turns = np.linspace(12, long - 12, 45)
            zigzag = [(0, 0), (12, 0), *((x, 8 * (-1) ** place) for place, x in enumerate(turns)), (long - 12, 0), (long, 0)]
            by.part(Path.polygon(zigzag, False), (start[0], start[1] + 1000 * HORN), way, 0.6, fill="#00000000")
            by.pin((start[0] + 1000 * HOOK * cos(lean), start[1] + 1000 * HOOK * sin(lean)))
            by.pin((start[0], start[1] + 1000 * HORN), 3.4)
    if end:
        fork = hull((0, 0), HIGH.beside, (0.032, UP), (0.044, UP), round_=8, waist=(-30, -13, 23))
        by.part(fork, pins["wrist"], width=1.3)
        by.part(shapes.xywh(1000 * (0.044 - OUT), -5.5, 22, 11), pins["yoke"])
        silhouette = [(1000 * r, -1000 * y) for r, y in bell()]
        top = [(1000 * r, -1000 * y) for r, y in neck()]
        cap = shapes.xywh(-20, -98, 40, 42, corner_radius=(7, 7, 0, 0))
        for outline in (cap, shapes.polygon([*top, *((-x, y) for x, y in top[::-1])]), shapes.polygon([*silhouette, *((-x, y) for x, y in silhouette[::-1])])):
            by.part(outline, pins["yoke"], pose.shade, 1.2, across=cos(pose.spigot))
        by.part(shapes.xywh(-47, -6, 47, 12, corner_radius=2), pins["yoke"], width=1.0)
        by.pin(pins["yoke"], 9)
    for place, more in ((pins["low"], [(0, 0), LOW.beside]), (pins["elbow"], [(0, 0), LOW.beside, HIGH.beside]),
                        (pins["wrist"], [(0, 0), HIGH.beside] if end else [])):
        for x, y in more:
            by.pin((place[0] + 1000 * x, place[1] + 1000 * y))


def reach(by: Draughtsman, width: float = 0.7, color=None, dash=()):
    """All that the pin of the yoke reaches, in outline."""
    with by.pen.state():
        by.pen.scale(1000 * by.scale)
        by.line(width, color, dash)
        by.pen.stroke_width(width * by.weight / (1000 * by.scale))
        by.pen.stroke_dasharray([part * by.weight / (1000 * by.scale) for part in dash])
        by.pen.path(section())


def hatched(pen: Graphics, outline: Path, color: str, gap: float, width: float, turned: float = pi / 4):
    """Lines across what an outline encloses, as a cut face has them."""
    x, y, wide, high = outline.bounds()
    middle, half = (x + wide / 2, y + high / 2), hypot(wide, high) / 2 + gap
    with pen.state(), pen.layer(clip=outline):
        pen.translate(*middle)
        pen.rotate(turned)
        pen.stroke(color)
        pen.stroke_width(width)
        pen.stroke_dasharray([])
        for at in np.arange(-half, half, gap):
            pen.line(at, -half, at, half)


def through_the_elbow(by: Draughtsman):
    """The elbow cut along its pin: bars between plates, washers, a sleeve and two domed nuts."""
    pen, scale = by.pen, by.scale
    steel = [(shapes.xywh(-27, -3.2, 54, 6.4), None)]
    cut_through = [(shapes.xywh(side * 25.2 - 1.3, -26, 2.6, 40), pi / 4) for side in (-1, 1)]
    cut_through += [(shapes.xywh(side * 17.5 - 2.25, -5.5, 4.5, 34), -pi / 4) for side in (-1, 1)]
    cut_through += [(shapes.xywh(side * 11.5 - 2.25, -34, 4.5, 39.5), -pi / 4) for side in (-1, 1)]
    for outline, way in cut_through:
        outline = outline.transformed((scale, 0, 0, scale, 0, 0))
        pen.no_stroke()
        if by.paper:
            pen.fill(by.paper)
            pen.path(outline)
        hatched(pen, outline, by.ink, 3.2, 0.5 * by.weight, way)
        by.line(1.1)
        pen.path(outline)
    for outline, _ in steel:
        by.part(outline, width=1.1)
    for side in (-1, 1):
        by.part(shapes.xywh(side * 27.7 - 0.8, -7.5, 1.6, 15), width=0.9)
        nut = shapes.polygon([(side * x, y) for x, y in ((28.5, -5.4), (31.5, -5.4), (34, -4.2), (35.4, -1.8), (35.4, 1.8), (34, 4.2), (31.5, 5.4), (28.5, 5.4))])
        by.part(nut, width=1.1)
    by.line(0.5, FAINT, (9, 3, 2, 3))
    pen.line(-44 * scale, 0, 44 * scale, 0)


NAMES = ("Post", "Lower arm", "Elbow plate", "Upper arm", "Wrist plate", "Spigot", "Shade")


def turns(pose: Pose, own_post: float | None = None) -> tuple[float, ...]:
    """What each joint is turned by in what holds it, the two plates among them."""
    return own_post if own_post is not None else pose.post, pose.lower, -pose.lower, pose.upper, -pose.upper, pose.spigot, pose.shade


def signed(turned: float, digits: int = 1) -> str:
    return f"{round(degrees(turned), digits) + 0.0:.{digits}f}°".replace("-", "−")


def sheet(pose: Pose, other: Pose | None, own_post: float) -> Graphics:
    """An A1 sheet, a unit to a millimetre: the lamp as it stands now, over all it reaches, and what its joints read."""
    wide, high = (1000 * side for side in SHEET)
    pen = Graphics(wide, high)
    pen.clear("#f4f1e8")
    by = Draughtsman(pen, 0.5, paper="#f4f1e8", weight=1.25)
    by.line(1.3)
    pen.rect(16, 16, wide - 32, high - 32)
    with pen.state():
        pen.translate(118, 486)
        reach(by, 0.7, FAINT, (7, 4))
        by.line(0.5, FAINT, (14, 4, 3, 4))
        pen.line(0, -430, 0, 40)
        pen.line(-70, 0, 430, 0)
        if other:
            thin = Draughtsman(pen, 0.5, ink=FAINT, weight=0.6)
            elevation(thin, other, springs=False)
        pins = joints(pose)
        by.measured(pins["low"], pins["elbow"], 44, "420", 13)
        by.measured(pins["elbow"], pins["wrist"], 48, "420", 13)
        by.measured((0, 0), pins["low"], 40, "110", 11)
        elevation(by, pose)
        x, y = by.at(*pins["yoke"])
        out, down = sin(pose.shade), cos(pose.shade) * cos(pose.spigot)
        by.line(1.0, LIVE, (12, 4, 3, 4))
        pen.line(x + 60 * out, y + 60 * down, x + 215 * out, y + 215 * down)
        for number, (place, across, up) in enumerate(((pins["foot"], 40, 20), (pins["low"], -44, -8), (pins["elbow"], -52, 12), (pins["elbow"], 44, -34),
                                                       (pins["wrist"], -30, 30), (pins["yoke"], 6, -74), (pins["yoke"], 62, 4)), 1):
            at_x, at_y = by.at(*place)
            by.line(0.6)
            pen.line(at_x, at_y, at_x + across, at_y + up)
            pen.fill("#f4f1e8")
            pen.circle(at_x + across, at_y + up, 10)
            by.words(f"{number}", at_x + across, at_y + up + 4.6, 13, align="center", weight=700)
    left = 585
    by.words("SIDE", 36, 48, 15, weight=700)
    by.words("1 : 2", 82, 48, 15)
    by.words("A – A", left, 44, 15, weight=700)
    by.words("the elbow, cut   2 : 1", left + 50, 44, 15)
    with pen.state():
        pen.translate(left + 116, 142)
        through_the_elbow(Draughtsman(pen, 2.4, paper="#f4f1e8", weight=1.1))
    by.line(1)
    pen.line(left, 226, wide - 30, 226)
    for row_, (name, turned) in enumerate(zip(NAMES, turns(pose, own_post))):
        y = 254 + 29 * row_
        live = name in ("Elbow plate", "Wrist plate")
        by.words(f"{row_ + 1}", left, y, 17, weight=700)
        by.words(name, left + 24, y, 17)
        by.words(signed(turned), wide - 32, y, 19, LIVE if live else None, "right", 700)
        by.line(0.5, FAINT)
        pen.line(left, y + 9, wide - 30, y + 9)
    by.line(1.3)
    pen.rect(left, 474, wide - 16 - left, high - 16 - 474)
    pen.line(left, 540, wide - 16, 540)
    by.words("BALANCED ARM LAMP", left + 12, 503, 18.5, weight=700)
    by.words("Two arms of 420 mm between pins", left + 12, 526, 13)
    by.words("Arms that hold arms", left + 12, 564, 13)
    by.words("1", wide - 34, 564, 20, align="right", weight=700)
    return pen


BLUE, WHITE = "#1f3a63", "#c3d2e6"


def blueprint() -> Graphics:
    """The head at its size, half of it cut, as it hangs behind the bench."""
    pen = Graphics(500, 360)
    pen.clear(BLUE)
    by = Draughtsman(pen, 1.45, WHITE, BLUE, 1.1)
    by.line(1.2)
    pen.rect(12, 12, 476, 336)
    pen.translate(190, 172)
    outline = lambda points: shapes.polygon([(side * 1000 * r, -1000 * y) for side, run in ((1, points), (-1, points[::-1])) for r, y in run])
    by.part(shapes.xywh(-20, -98, 40, 42, corner_radius=(7, 7, 0, 0)), width=1.3)
    for part in (neck(), bell()):
        by.part(outline(part), width=1.5)
    for at in np.linspace(-0.85, 0.85, 7):
        by.part(shapes.xywh(-1.6, -50, 3.2, 28, corner_radius=1.6).transformed(lambda x, y, at=at: (x + at * (29 - (y + 50) * -0.12), y)), width=0.8)
    by.part(Path.circle(0, 1000 * BULB, 26), width=0.9)
    by.part(shapes.xywh(-52, -6, 52, 12, corner_radius=2), width=1.3)
    by.pin((0, 0), 9)
    by.line(0.7, None, (12, 4, 3, 4))
    pen.line(0, -158, 0, 160)
    pen.line(-92, 0, 118, 0)
    by.measured((86, 98), (86, -118), 44, "216", 14)
    by.words("HEAD", 200, 126, 15, weight=700)
    by.words("1 : 1", 246, 126, 15)
    by.words("seen from the pin", 200, 146, 12)
    return pen
