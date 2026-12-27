"""Strokes that are light: a binder's sign in neon on a wall, and a night map whose lines are woven.

On a dark ground light is added to light. A tube is a pale core, its colour and
a wide faint halo, three layers of one line, and where two tubes stand close
their halos lie over one another and are brighter there.
"""

from collections.abc import Callable

from sigil import Graphics, Path, brush, kit, route, shapes
from stroke_atlas.layers import CUT, Band, Line, Marks, lay, woven

WALL, COURSE = "#11131a", "#191c25"
AMBER, ICE, ROSE, MINT, BONE, STRAW = "#ff7a2a", "#59c8ff", "#ff3d5c", "#4fd6a8", "#f0ebde", "#d8ad55"
WIDE, HIGH = 760, 470                       # of the sign, and of the map

HEAD = Path.polygon([(-9, -5), (2, 0), (-9, 5)])
STATION = Path.circle(0, 0, 4.6)
STRAND = Path.from_svg("M-4 3.4C-1 3.4 0 -3.4 4 -3.4C7 -3.4 6 -1 4.4 0.6C1.6 3.4 0 3.4 -4 3.4Z")


def tube(color: str) -> list:
    """Glass with a gas in it."""
    return [Line(1.8, "#fff6ec", cap="round"), Line(5, color, cap="round", glow=1), Line(7, color, cap="round", glow=7),
            Line(12, color, cap="round", glow=26)]


def running(color: str, run: float) -> list:
    """The same with a length of it lit more, that goes round."""
    dash = 60, 260
    return [Line(3, "#ffffff", dash=dash, dash_offset=-run, cap="round", glow=0.8),
            Line(9, color, dash=dash, dash_offset=-run, cap="round", glow=6), *tube(color)]


# The sign: a book that lies open, and a needle that has sewn it.

def leaves(side: int, rise: float) -> Path:
    """The edge of a page from the fold outward."""
    x, y = 300, 300 - rise
    return Path.from_svg(f"M{x} {y}C{x + side * 40} {y - 34} {x + side * 110} {y - 38} {x + side * 190} {y - 16}")


BOOK = [
    *(leaves(side, 0) for side in (-1, 1)), *(leaves(side, 132) for side in (-1, 1)),
    Path.line(300, 168, 300, 300), Path.line(110, 152, 110, 284), Path.line(490, 152, 490, 284),
]


def written(side: int, y: float, short: float = 0) -> Path:
    """A line of writing across a page, which may end ``short`` of its edge."""
    x = 300
    return Path.from_svg(f"M{x + side * 28} {y}C{x + side * 60} {y - 20} {x + side * 110} {y - 26} "
                         f"{x + side * (162 - short)} {y - 18 + short / 9}")


LINES = [*(written(side, y) for side in (-1, 1) for y in (198, 222)), written(-1, 246), written(1, 246, short=34)]
THREAD = Path.from_svg("M300 300C288 344 200 352 190 322C182 296 226 292 240 322C258 362 380 380 470 352C530 333 560 300 590 236")
NEEDLE = Path.from_svg("M590 236L640 104M596 220C588 206 598 180 606 178C614 182 604 210 596 220")
LETTERS = {
    "B": "M0 0V30M0 0H11C20 0 20 14 11 14H0M11 14C23 14 23 30 11 30H0", "I": "M0 0V30", "N": "M0 30V0L18 30V0",
    "D": "M0 0V30M0 0H8C24 0 24 30 8 30H0", "E": "M17 0H0V30H17M0 14.5H14",
    "R": "M0 30V0H11C21 0 21 15 11 15H0M10 15L19 30", "Y": "M0 0L10 15L20 0M10 15V30",
}


def lettered(word: str, x: float, y: float, apart: float) -> list[Path]:
    """A word bent of tubes, one after another."""
    made = []
    for letter in word:
        path = Path.from_svg(LETTERS[letter]).transformed((1.15, 0, 0, 1.15, x, y))
        made.append(path)
        x += path.bounds()[2] + apart
    return made


def wall(pen: Graphics):
    """Courses of brick, seen only by what light falls on them, and the clips that hold the tubes."""
    pen.no_stroke()
    pen.fill(WALL)
    pen.rect(0, 0, pen.width, pen.height)
    pen.fill(COURSE)
    with pen.layer(clip=Path.rect(0, 0, pen.width, pen.height)):
        for course in range(int(pen.height / 22) + 1):
            for brick in range(-1, int(pen.width / 58) + 1):
                pen.rect(brick * 58 + (29 if course % 2 else 0), course * 22, 56, 20, 1.5)


AT = 60, -26


def sign(time) -> tuple[Callable[[Graphics], None], Callable[[Graphics], None]]:
    """The glass that stands still is laid once, and what runs in it in every frame."""
    def still(pen: Graphics):
        wall(pen)
        with pen.state():
            pen.translate(*AT)
            pen.stroke_linejoin("round")
            for path in BOOK:
                lay(pen, path, tube(AMBER))
            for path in LINES:
                lay(pen, path, tube(ICE))
            lay(pen, NEEDLE, tube(BONE))
            for path in lettered("BINDERY", 164, 398, 19):
                lay(pen, path, tube(ROSE))
            pen.no_stroke()
            pen.fill("#05060a")
            for x, y in ((110, 218), (490, 218), (300, 234), (205, 133), (395, 133), (400, 366)):
                pen.rect(x - 4, y - 2.5, 8, 5)

    def lit(pen: Graphics):
        pen.translate(*AT)
        lay(pen, THREAD, running(ROSE, 90 * time()))
    return still, lit


# The map. Its lines are level, upright or at 45 degrees, and each is another stroke.

def line(*points) -> Path:
    return route.through(points, corner_radius=16)


ROUTES = [
    ("Harbour", "a double rail", line((30, 372), (190, 372), (420, 142), (725, 142)), lambda: [Line(3.6, CUT), Line(9, AMBER)]),
    ("Ring", "stations on a cable", shapes.xywh(180, 84, 360, 262, corner_radius=80, corner_shape="bevel"),
     lambda: [Marks(STATION, 50, paint=WALL), Marks(STATION, 50, paint=BONE, outline=1.8), Line(2.4, BONE)]),
    ("Airport", "arrows for the way", line((60, 40), (60, 120), (330, 390), (330, 440)),
     lambda: [Marks(HEAD, at="100%", paint=ICE), Marks(HEAD, 48, paint=ICE), Line(3, ICE)]),
    ("Cable car", "a rope", line((717, 330), (577, 330), (277, 30), (130, 30)),
     lambda: [Marks(STRAND, 5.4, paint=STRAW), Line(9, "#4a3a18")]),
    ("Tram", "a circuit", line((725, 240), (435, 240), (385, 290), (385, 440)), lambda: [Line(1.4, "#d6fff0"), Line(6.5, "#2c9c78")]),
]
STREAM = shapes.curve([(500, 482), (540, 440), (600, 410), (690, 388), (770, 356)])
POND = shapes.blob(7, lobes=7, amplitude=0.14, radius=1).transformed((86, 0, 0, 36, 610, 408))


def night_map(pen: Graphics):
    pen.no_stroke()
    pen.fill("#0c0e13")
    pen.rect(0, 0, pen.width, pen.height)
    pen.stroke("#1a1e27")
    pen.stroke_width(1)
    for across in range(0, int(pen.width), 38):
        pen.line(across + 0.5, 0, across + 0.5, pen.height)
    for down in range(0, int(pen.height), 38):
        pen.line(0, down + 0.5, pen.width, down + 0.5)
    with pen.layer(clip=Path.rect(0, 0, pen.width, pen.height)):
        lay(pen, STREAM, Band((16, 3), "#1d4566"))
    pen.no_stroke()
    pen.fill("#15364a")
    pen.path(POND)
    pen.no_fill()
    pen.stroke(MINT)
    pen.stroke_width(1.2)
    pen.path(brush.hatch(POND, 7, angle="-32deg"))
    woven(pen, [path for _, _, path, _ in ROUTES], *(call() for *_, call in ROUTES), gap=2.5)
    pen.no_stroke()
    pen.text_style(kit.SANS, 12, font_weight=700)
    for (name, *_), (x, y), color in zip(ROUTES, ((34, 398), (436, 72), (74, 60), (622, 316), (640, 228)), (AMBER, BONE, ICE, STRAW, MINT)):
        pen.fill(color)
        pen.text(name, x, y)
