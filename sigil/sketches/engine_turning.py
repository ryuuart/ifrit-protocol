"""AURELIA, a certificate for one unbroken line, with eighteen coupons attached: engine turning as engravers of notes had it.

Every ornament is a line that closes on itself, run by two wheels: the plate goes round, and the
point goes round a small circle of its own while it swings in and out. First
the point cuts, ink on paper, the counters of its loops running up in red.
Then the plate is taken up and laid down again by the rolling press, which
turns all it passes over about: the ground prints solid and the line stands
white. The lettering is engraved into the solid, and the clauses are written.
After that two families of waves behind the title go on slipping past each
other, and a short red length of the line goes round it again.

The figures under a coupon are its own: the loops to a turn of the plate, and
how long its line is at the size it is printed.

EDIT THESE FIRST
  coupon_figures — the settings of the lathe, a line to a coupon.
  head — the oval, and how closely it is wound.
  CUES — when each thing is cut, pressed, lettered and signed.
"""

import math
from dataclasses import dataclass
from math import pi, tau

import numpy as np

from sigil import Graphics, Path, motion, paths, shapes, sketch, text as typesetting, use_time
from sigil.elements import box, canvas, rule, text
from sigil.glyphs import Move
from sigil.signals import computed

WIDTH, HEIGHT = 1920, 1280
SHEET, PAPER = "#f4ecd8", "#e9e6da"
INK, LINE, TINT, RED, VERMILION = "#14342b", "#23604a", "#bccbb7", "#a3321f", "#e0664a"
ROUND_HAND = "'Snell Roundhand', cursive"
GOTHIC = "Copperplate, sans-serif"
MODERN = "'Bodoni 72', Didot, serif"
CLARENDON = "Superclarendon, serif"
INCH = 120                                # of the plate, in units

#: When each thing begins, and how long it takes.
CUES = {
    "tint": (0.0, 1.4), "head": (0.4, 5.4), "ring": (4.6, 1.5), "border": (0.9, 5.6), "corners": (5.0, 1.4),
    "panel": (4.8, 1.6), "press": (6.9, 2.4), "title": (9.3, 1.5), "arch": (10.2, 0.7), "certifies": (10.5, 0.9),
    "amount": (11.2, 0.8), "clauses": (11.8, 2.6), "signed": (14.2, 1.5), "imprint": (15.4, 0.6),
}
STILL = 18

# ------------------------------------------------------------------ the lathe


class Chuck:
    """What holds the plate: a round one, or an oval one, whose ellipses lie at equal distances inside one another."""

    def __init__(self, across: float, down: float | None = None):
        self.down = down or across
        self.over = across - self.down
        self._angles = np.linspace(0, tau, 2049)
        x, y = self._ellipse(self._angles, self.down * 0.86)
        along = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
        self._turns = along / along[-1] * tau

    def _ellipse(self, angle, radius):
        return (self.over + radius) * np.sin(angle), -radius * np.cos(angle)

    def place(self, turn, radius):
        """Where the point stands when the plate has gone so far round, so far from the middle."""
        return np.stack(self._ellipse(np.interp(np.mod(turn, tau), self._turns, self._angles), radius), axis=-1)


def length_of(line) -> float:
    return float(np.hypot(*np.diff(line, axis=0).T).sum())


def coil(chuck, course, tube, lobes, pitch, points=18):
    """A line that goes round a small circle while the middle of that follows a course once round the plate.

    `pitch` is how far the middle goes in one loop. The loops are a whole number to each lobe and one over, so that
    no two lobes are cut quite alike.
    """
    turn = np.linspace(0, tau, 1441)
    loops = lobes * max(1, round(length_of(chuck.place(turn, course(turn))) / pitch / lobes)) + 1
    turn = np.linspace(0, tau, loops * points + 1)
    small = np.stack([np.sin(loops * turn), -np.cos(loops * turn)], -1)
    return chuck.place(turn, course(turn)) + tube * small, (loops, 1)


def band(chuck, low, high, lobes, each, turns, bunch=0.0, points=14):
    """A line that swings between two edges, `each` times to a lobe and once over, in so many turns of the plate."""
    swings = lobes * each + 1
    while math.gcd(swings, turns) > 1:
        swings += 1
    turn = np.linspace(0, tau * turns, swings * points + 1)
    low, high = (edge(turn) if callable(edge) else edge for edge in (low, high))
    swing = np.cos(swings / turns * turn + bunch * np.sin(lobes * turn))
    return chuck.place(turn, low + (high - low) * (1 + swing) / 2), (swings, turns)


def wave(middle, swing, lobes):
    return lambda turn: middle + swing * np.cos(lobes * turn)


@dataclass
class Case:
    """The solid that a figure is cut out of, scalloped to its lobes, and the hairline that follows it."""

    chuck: Chuck
    lobes: int
    radius: float
    scallop: float
    gap: float = 5

    def shape(self, more: float) -> Path:
        turns = np.linspace(0, tau, 361)[:-1]
        shape = Path.polygon(self.chuck.place(turns, np.full(360, self.radius + more)))
        for x, y in self.chuck.place(np.arange(self.lobes) * tau / self.lobes, np.full(self.lobes, self.radius)):
            shape.extend(Path.circle(x, y, self.scallop + more))
        return shape


def cut(pen: Graphics, lines, share: float, paint, weight: float):
    """The first `share` of some lines, as the point cuts them one after another."""
    left = math.ceil(share * sum(map(len, lines)))
    pen.no_fill()
    pen.stroke(paint)
    pen.stroke_width(weight)
    pen.stroke_linejoin("round")
    for line in lines:
        if left > 1:
            pen.path(Path.polygon(line[:left], closed=False))
        left -= len(line)


class Figure:
    """One piece of lathe work: its lines in the order they were cut, the wheels of the first, and its case."""

    def __init__(self, case: Case, weight: float, *cuts):
        self.case, self.weight = case, weight
        self.lines, self.wheels = zip(*cuts)
        self.length = sum(map(length_of, self.lines))

    def cut(self, pen: Graphics, share: float):
        cut(pen, self.lines, share, LINE, self.weight)

    def strike(self, pen: Graphics):
        """The figure as the press gives it: the solid in ink and the line left white."""
        pen.no_stroke()
        for more, paint in ((self.case.gap + 0.9, LINE), (self.case.gap, PAPER), (0, INK)):
            pen.fill(paint)
            pen.path(self.case.shape(more))
        cut(pen, self.lines, 1, PAPER, self.weight)


# ------------------------------------------------------------------ the figures

OVAL = Chuck(505, 246)
ROUND = Chuck(60)


def head() -> Figure:
    lobes = 48
    return Figure(Case(OVAL, lobes, 221, 24, gap=7), 0.85,
                  coil(OVAL, wave(202, 23, lobes), 17, lobes, 3.1),
                  band(OVAL, wave(136, 3, lobes // 2), wave(166, 5, lobes // 2), lobes // 2, 25, 5, bunch=1.0))


def ripple(slip: float):
    """The two families of waves behind the title, the one slipping past the other."""
    turn = np.linspace(0, tau, 577)
    index = np.arange(22)[:, None]
    radius, swing = 3 + index * 6.0, 1.5 + 0.3 * index
    return np.concatenate([OVAL.place(turn, radius + swing * np.cos(24 * turn + way * (index * 0.4 + slip))) for way in (1, -1)])


def corner_figure() -> Figure:
    chuck = Chuck(56)
    return Figure(Case(chuck, 16, 46, 10.4, gap=4), 0.6, coil(chuck, wave(41.5, 7.5, 16), 5.6, 16, 2.7),
                  band(chuck, 4, wave(27, 2.5, 16), 16, 6, 5, bunch=0.7))


def coupon_figures() -> list[Figure]:
    """Eighteen figures, no two set up alike."""
    c, b, w = (lambda *a, **k: coil(ROUND, *a, **k)), (lambda *a, **k: band(ROUND, *a, **k)), wave
    case = lambda lobes, radius, scallop: Case(ROUND, lobes, radius, scallop, gap=3.6)
    sets = [
        (case(12, 47, 13.5), c(w(38, 15, 12), 7, 12, 2.7), c(w(12, 3, 6), 4.6, 6, 2.4)),
        (case(6, 33, 27), c(w(33, 11, 6), 15, 6, 3.4)),
        (case(18, 50, 9.6), c(w(44, 9, 18), 5.4, 18, 2.6), b(4, w(27, 3, 9), 9, 9, 4)),
        (case(8, 41, 18), c(w(37, 14, 8), 9, 8, 2.8), b(4, 13, 8, 4, 1)),
        (case(24, 53, 7.4), b(w(31, 3, 12), w(56, 2, 24), 24, 9, 5, bunch=0.9), b(3, w(24, 4, 12), 12, 6, 5)),
        (case(9, 41, 18.5), c(w(38, 8, 9), 12, 9, 3.5), c(w(13, 3, 9), 5, 9, 2.4)),
        (case(12, 48, 12.5), b(w(20, 9, 12), w(52, 7, 12), 12, 14, 5), b(2, 12, 12, 3, 1)),
        (case(5, 31, 29), c(w(31, 11, 5), 16, 5, 3.6)),
        (case(14, 48, 12), c(w(35, 17, 14), 6.4, 14, 2.9)),
        (case(16, 49, 10.5), b(34, w(54, 4, 16), 16, 11, 3), c(w(21, 6, 8), 6.5, 8, 2.8)),
        (case(10, 44, 15.5), c(w(41, 8, 10), 9, 10, 2.9), b(5, w(25, 3, 10), 10, 7, 3, bunch=0.8)),
        (case(7, 37, 23), c(w(36, 10, 7), 13, 7, 3.4), c(w(9, 0, 7), 6, 7, 2.2)),
        (case(20, 51, 9), c(w(39, 14, 20), 5, 20, 2.7), b(3, 18, 10, 4, 3)),
        (case(4, 28, 31), c(w(31, 12, 4), 15, 4, 3.4)),
        (case(16, 50, 10.4), c(lambda t: 34 + 17 * np.cos(8 * t) ** 2 * np.cos(16 * t), 7, 16, 2.8), b(3, 16, 8, 5, 3)),
        (case(11, 46, 14.4), c(w(36, 15, 11), 7.6, 11, 2.9), b(4, 12, 11, 3, 1)),
        (case(36, 55, 5.2), b(w(44, 2, 36), w(57, 2, 36), 36, 5, 2), c(w(28, 9, 9), 6.5, 9, 2.8), b(3, 13, 9, 3, 1)),
        (case(6, 36, 24), c(w(42, 5, 6), 10, 6, 2.9), c(w(20, 8, 6), 7, 6, 2.8)),
    ]
    return [Figure(case, 0.56, *cuts) for case, *cuts in sets]


# ------------------------------------------------------------------ the border

LEFT, TOP, PITCH, DEPTH = 50, 48, 78, 92
ACROSS, DOWN = 16, 14                     # how many eyes the plait has along a side
BEND, EDGE = 34, 36                       # how round its corners are, and how far the solid goes to either side
CERTIFICATE = (LEFT, TOP, ACROSS * PITCH + DEPTH, DOWN * PITCH + DEPTH)
EYES = 2 * (ACROSS + DOWN)
CORNERS = [(LEFT + DEPTH / 2 + x * ACROSS * PITCH, TOP + DEPTH / 2 + y * DOWN * PITCH) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))]


class Course:
    """The way round the sheet that the border goes, an eye at every whole number, one of them at each corner."""

    def __init__(self):
        places, corners = [], []
        bend = np.linspace(0, pi / 4, 16)[:, None]
        for (x, y), turn, count in zip(CORNERS, (0, pi / 2, pi, -pi / 2), (ACROSS, DOWN, ACROSS, DOWN)):
            along, inward = np.array([math.cos(turn), math.sin(turn)]), np.array([-math.sin(turn), math.cos(turn)])
            corners.append(sum(map(len, places)))
            leaving = pi / 4 - bend
            places.append((x, y) + inward * BEND * (1 - np.cos(leaving)) + along * BEND * (1 - np.sin(leaving)))
            places.append((x, y) + inward * BEND * (1 - np.cos(bend)) + along * (count * PITCH - BEND * (1 - np.sin(bend))))
        self.places = np.concatenate([*places, places[0][:1]])
        self.along = np.r_[0, np.cumsum(np.hypot(*np.diff(self.places, axis=0).T))]
        self.length = self.along[-1]
        ends = np.append(self.along[corners], self.length)
        self.knots = np.interp(np.arange(EYES + 1), np.cumsum([0, ACROSS, DOWN, ACROSS, DOWN]), ends)

    def at(self, eye, aside=0.0):
        """The place at so many eyes from the first, so far to the outside, and which way the course goes there."""
        distance = np.interp(np.mod(eye, EYES), np.arange(EYES + 1), self.knots)
        near = lambda d: np.stack([np.interp(np.mod(d, self.length), self.along, self.places[:, axis]) for axis in (0, 1)], -1)
        ahead = near(distance + 1.5) - near(distance - 1.5)
        heading = np.arctan2(ahead[..., 1], ahead[..., 0])
        outward = np.stack([np.sin(heading), -np.cos(heading)], -1)
        return near(distance) + outward * np.broadcast_to(aside, heading.shape)[..., None], heading

    def spaced(self, aside, each):
        """Places about so far apart along a line to the outside, a whole number of them from crossing to crossing."""
        out = []
        for eye in range(EYES):
            fine = np.linspace(eye - 0.5, eye + 0.5, 201)
            along = np.r_[0, np.cumsum(np.hypot(*np.diff(self.at(fine, aside)[0], axis=0).T))]
            count = max(1, round(along[-1] / each))
            out.append(np.interp((np.arange(count) + 0.5) * along[-1] / count, along, fine))
        return self.at(np.concatenate(out), aside)[0]


def plait(course: Course):
    """The two strands, each a coil that swings from side to side and crosses the other between every two eyes."""
    loops = EYES * 25
    eye = np.linspace(0, EYES, loops * 16 + 1)
    small = 9.2 * np.stack([np.sin(tau * loops / EYES * eye), -np.cos(tau * loops / EYES * eye)], -1)
    return [course.at(eye, way * 21.5 * np.cos(pi * eye))[0] + small for way in (1, -1)]


def die(paint, weight, *lines) -> Graphics:
    """A small figure cut once and laid down many times."""
    out = Graphics(40, 40)
    cut(out, lines, 1, paint, weight)
    return out


# ------------------------------------------------------------------ the lettering


def swept(outline: Path, far: float) -> Path:
    """All that a shape passes over when it is moved so far down and to the right."""
    out = outline.transformed((1, 0, 0, 1, far, far))
    for part in outline.subpaths():
        points = np.array(part.points(0.05))
        start, end = points, np.roll(points, -1, axis=0)
        sides = np.stack([start, end, end + far, start + far], 1)
        turned = (end - start)[:, 0] - (end - start)[:, 1] < 0
        sides[turned] = sides[turned][:, ::-1]
        out.extend(Path.polygons(sides))
    return out


def shaded(words: str, x: float, y: float, size: float, block: float, spacing=0.0, inline=4.0, trail=3, apart=4.2) -> Graphics:
    """Letters as an engraver of notes cuts them: a white face, a line within it, a solid block and its trailing lines."""
    pen = Graphics(WIDTH, HEIGHT)
    outline = typesetting.layout(words, font_family=CLARENDON, font_size=size, font_weight=900, letter_spacing=spacing).outline()
    left, top, width, height = outline.bounds()
    outline = outline.transformed((1, 0, 0, 1, x - left - width / 2, y - top - height / 2))
    around = paths.offset(outline, 0.8, linejoin="miter")               # what the ink has more than the paper, all along
    pen.no_stroke()
    for index in range(trail, 0, -1):
        pen.fill(INK)
        pen.path(swept(around, block + index * apart))
        pen.fill(PAPER)
        pen.path(swept(outline, block + index * apart - 0.4))
    pen.fill(INK)
    pen.path(swept(around, block))
    pen.fill(PAPER)
    pen.stroke(INK)
    pen.stroke_width(1.3 if inline else 0.9)
    pen.path(outline)
    if inline:
        top = outline.bounds()[1]
        with pen.layer(clip=paths.offset(outline, -inline - 2.2, linejoin="miter")):
            pen.stroke(LINE)
            for share in np.arange(0.34, 1, 2.6 / height):               # the ruling machine, heavier as it comes down
                pen.stroke_width(0.25 + 1.5 * (share - 0.34) ** 1.2)
                pen.line(x - width / 2, top + share * height, x + width / 2, top + share * height)
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(0.8)
        pen.path(paths.offset(outline, -inline, linejoin="miter"))
    return pen


ONES = ("", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
        "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")


def in_words(number: int) -> str:
    if number >= 1000:
        return f"{in_words(number // 1000)} thousand {in_words(number % 1000)}".strip()
    if number >= 100:
        rest = in_words(number % 100)
        return f"{ONES[number // 100]} hundred{' and ' + rest if rest else ''}"
    if number >= 20:
        return TENS[number // 10] + ("-" + ONES[number % 10] if number % 10 else "")
    return ONES[number]


def measure(length: float) -> str:
    inches = round(length / INCH)
    return f"{inches // 12:,} ft. {inches % 12} in."


def paraph(x: float, y: float, loops: int, tall: float, wide: float, slant: float, tails) -> np.ndarray:
    """A name as only its owner reads it, `(x, y, half the width of the line)` at each step.

    The hand runs its loops along, each lower than the one before, then turns back beneath them in one sweep through
    the `tails`. The pen opens as it is drawn down and closes as it goes up.
    """
    turn = np.linspace(0, loops * tau, loops * 60)
    lower = 1 - 0.74 * np.minimum(1, turn / turn[-1] * 1.5) ** 0.8
    rise = tall * lower * (1 + np.cos(turn)) / 2 * (1 + 0.16 * np.sin(1.7 * turn))
    run = np.cumsum(np.gradient(turn) * (0.55 + 0.45 * lower)) * wide / tau + 0.42 * tall * lower * np.sin(turn)
    name = np.stack([x + run + slant * rise, y - 4 - rise], -1)
    sweep = [name[-24], name[-12], name[-1], *((x + across, y + under) for across, under in tails)]
    way = np.concatenate([name[:-24], np.array(shapes.curve(sweep).points(0.02))])
    along = np.r_[0, np.cumsum(np.hypot(*np.diff(way, axis=0).T))]
    at = np.linspace(0, along[-1], int(along[-1] * 1.5))
    way = np.stack([np.interp(at, along, way[:, axis]) for axis in (0, 1)], -1)
    step = np.gradient(way, axis=0)
    down = np.clip((step[:, 1] - 0.35 * step[:, 0]) / np.hypot(*step.T), 0, 1) ** 2
    down = np.convolve(np.pad(down, 8, mode="edge"), np.hanning(17) / np.hanning(17).sum(), "valid")
    return np.c_[way, 0.38 + 1.5 * down]


def write(pen: Graphics, stroke: np.ndarray, share: float):
    """The first `share` of a pen stroke, as wide at each step as the pen was open."""
    stroke = stroke[: int(share * len(stroke))]
    if len(stroke) < 3:
        return
    aside = np.gradient(stroke[:, :2], axis=0)[:, ::-1] * (-1, 1)
    aside *= stroke[:, 2:] / np.hypot(*aside.T)[:, None]
    left, right = stroke[:, :2] + aside, stroke[:, :2] - aside
    pen.no_stroke()
    pen.fill(INK)
    pen.path(Path.polygons(np.stack([left[:-1], left[1:], right[1:], right[:-1]], 1)))


# ------------------------------------------------------------------ the sheet

HEAD = LEFT + CERTIFICATE[2] / 2, 434
COLUMNS, ROWS = 3, 6
SLIP = (1446, TOP - 1, 426, CERTIFICATE[3] + 2)          # the coupons
CELL = SLIP[2] / COLUMNS, SLIP[3] / ROWS
PANEL = (HEAD[0] - 440, 779, 880, 78)
SIGNING = 1094

STYLESHEET = [
    rule(":root", background=SHEET, color=INK, font_family=GOTHIC),
    rule(".certifies", font_family=ROUND_HAND, font_weight=700, font_size=38),
    rule(".clauses", font_family=ROUND_HAND, font_size=27.5, line_height="37px", text_align="center"),
    rule(".office", font_size=12, letter_spacing=1.4),
    rule(".imprint", font_family=ROUND_HAND, font_size=14.5, font_weight=700),
    rule(".centred", position="absolute", translate_x="-50%", white_space="nowrap"),
]


def slip_places():
    return [(SLIP[0] + (index % COLUMNS) * CELL[0], SLIP[1] + (index // COLUMNS) * CELL[1]) for index in range(COLUMNS * ROWS)]


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=STILL, duration=30)
def engine_turning():
    clock = use_time()

    def cue(name: str, easing="linear"):
        begins, takes = CUES[name]
        return computed(lambda: motion.tween(clock(), 0, 1, takes, delay=begins, easing=easing))

    share = {name: cue(name, "sine-in-out" if name in ("head", "border", "press") else "linear") for name in CUES}
    pressed = computed(lambda: 14 + share["press"]() * (WIDTH - 28))           # how far the cylinder has rolled

    headpiece, corner, coupons = head(), corner_figure(), coupon_figures()
    loops = headpiece.wheels[0][0]
    course = Course()
    strands = plait(course)
    eyes, headings = course.at(np.arange(EYES))
    crossings = [course.at(np.arange(EYES) + 0.5, side * 27) for side in (1, -1)]
    pearls = [course.spaced(side * EDGE, 19.5) for side in (1, -1)]
    total = headpiece.length + sum(map(length_of, strands)) + sum(figure.length for figure in coupons) + 4 * corner.length

    eye_lines = [coil(Chuck(12), wave(8, 3, 6), 3.4, 6, 2.8)[0], coil(Chuck(12), wave(1.4, 0, 1), 1.4, 1, 1)[0]]
    pearl_lines = [coil(Chuck(8), wave(3.9, 0, 1), 2.7, 1, 2.2, points=14)[0]]

    def plate(draw_cut, draw_struck, **placed):
        """A canvas that shows a thing as it is cut, and struck in reverse as far as the cylinder has gone."""
        struck = Graphics(WIDTH, HEIGHT)
        draw_struck(struck)

        def draw(pen: Graphics):
            x = pressed()
            if x < WIDTH - 14:
                with pen.state(), pen.layer(clip=Path.rect(x, 0, WIDTH - x, HEIGHT)):
                    draw_cut(pen)
            if x >= WIDTH - 14:
                pen.draw(struck)
            elif x > 14:
                with pen.state(), pen.layer(clip=Path.rect(0, 0, x, HEIGHT)):
                    pen.draw(struck)
        return canvas(draw, position="absolute", inset=0, **placed)

    # the border

    def laid(pen, paint, count):
        """The dies, as far as the strands have gone."""
        pen.instances(die(paint, 0.6, *eye_lines), eyes[:count], rotate=headings[:count])
        for places, turned in crossings:
            pen.instances(die(paint, 0.8, *eye_lines), places[:count], rotate=turned[:count], scale=0.56)
        for places in pearls:
            pen.instances(die(paint, 0.6, *pearl_lines), places[: int(count / EYES * len(places))])

    def cut_border(pen: Graphics):
        going = share["border"]()
        for strand in strands:
            cut(pen, [strand], going, LINE, 0.6)
        laid(pen, LINE, int(going * EYES))
        for x, y in CORNERS:
            with pen.state():
                pen.translate(x, y)
                pen.no_stroke()
                pen.fill(PAPER)
                pen.path(corner.case.shape(corner.case.gap))
                corner.cut(pen, share["corners"]())

    def strike_border(pen: Graphics):
        for more, paint in ((5.2, LINE), (4.4, PAPER), (0, INK)):
            pen.no_fill()
            pen.stroke(paint)
            pen.stroke_width(2 * (EDGE + more))
            pen.stroke_linejoin("round")
            pen.path(Path.polygon(course.places[:-1]))
            pen.no_stroke()
            pen.fill(paint)
            for places in pearls:
                pen.instances(Path.circle(0, 0, 9.4 + more), places)
        for strand in strands:
            cut(pen, [strand], 1, PAPER, 0.6)
        laid(pen, PAPER, EYES)
        for x, y in CORNERS:
            with pen.state():
                pen.translate(x, y)
                corner.strike(pen)
                pen.draw(shaded("1", -1.5, -1, 46, 4, inline=0, trail=2, apart=2.6))

    # the oval, the panel and the coupons

    def cut_head(pen: Graphics):
        pen.translate(*HEAD)
        cut(pen, headpiece.lines[:1], share["head"](), LINE, 0.8)
        cut(pen, headpiece.lines[1:], share["ring"](), LINE, 0.8)
        cut(pen, list(ripple(0)), share["ring"](), LINE, 0.7)

    def strike_head(pen: Graphics):
        pen.translate(*HEAD)
        headpiece.strike(pen)

    def panel_lines():
        x, y, width, height = PANEL
        xs = np.linspace(x + 6, x + width - 6, 700)
        lines = []
        for index in range(13):
            middle = y + 13 + index * (height - 26) / 12
            for way in (1, -1):
                lines.append(np.stack([xs, middle + way * 5.2 * np.sin((xs - HEAD[0]) * tau / 40 + pi / 2 + way * (index - 6) * 0.42)], -1))
        return lines

    waves = panel_lines()

    def cut_panel(pen: Graphics):
        cut(pen, waves, share["panel"](), LINE, 0.7)

    def strike_panel(pen: Graphics):
        x, y, width, height = PANEL
        pen.no_stroke()
        for more, paint in ((9.8, LINE), (9.0, PAPER), (6.6, INK), (2.4, PAPER), (0, INK)):
            pen.fill(paint)
            pen.path(shapes.xywh(x - more, y - more, width + 2 * more, height + 2 * more, corner_radius=13 - more * 0.4, corner_shape="scoop"))
        cut(pen, waves, 1, PAPER, 0.7)

    def at_figure(pen, index):
        x, y = slip_places()[index]
        pen.translate(x + CELL[0] / 2, y + 93)

    def cut_coupons(pen: Graphics):
        time = clock()
        for index, figure in enumerate(coupons):
            going = motion.tween(time, 0, 1, 1.8, delay=0.9 + 0.23 * index)
            if going:
                with pen.state():
                    at_figure(pen, index)
                    figure.cut(pen, going)

    def strike_coupons(pen: Graphics):
        for index, figure in enumerate(coupons):
            with pen.state():
                at_figure(pen, index)
                figure.strike(pen)

    def draw_slip(pen: Graphics):
        """The ruling and the lettering of the coupons, each lettered as its line is done."""
        x0, y0, width, height = SLIP
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(2.2)
        pen.rect(x0, y0, width, height)
        pen.stroke_width(0.7)
        pen.rect(x0 - 4.5, y0 - 4.5, width + 9, height + 9)
        for column in range(1, COLUMNS):
            pen.line(x0 + column * CELL[0], y0, x0 + column * CELL[0], y0 + height)
        for row in range(1, ROWS):
            pen.line(x0, y0 + row * CELL[1], x0 + width, y0 + row * CELL[1])
        pen.no_stroke()
        for index in range(done()):
            figure, (x, y) = coupons[index], slip_places()[index]
            pen.fill(INK)
            pen.text_style(ROUND_HAND, 14, font_weight=700, letter_spacing=0)
            pen.text_align("left")
            pen.text("Aurelia", x + 8, y + 18)
            pen.text_align("center")
            pen.text_style(GOTHIC, 10.5, letter_spacing=0.6, font_weight=400)
            figure_loops, turns = figure.wheels[0]
            pen.text(f"{figure_loops} to {turns}", x + CELL[0] / 2, y + CELL[1] - 23)
            pen.text(measure(figure.length), x + CELL[0] / 2, y + CELL[1] - 10)
            pen.text_align("right")
            pen.fill(RED)
            pen.text_style(MODERN, 17, font_weight=700, letter_spacing=0)
            pen.text(f"{index + 1:02}", x + CELL[0] - 8, y + 19)

    done = computed(lambda: int(motion.clamp((clock() - 2.7) / 0.23 + 1, 0, len(coupons))))

    # what is under it and over it

    def draw_tint(pen: Graphics):
        x, y, width, height = CERTIFICATE
        x, width = x + DEPTH, width - 2 * DEPTH
        reach = share["tint"]()
        xs = np.linspace(x, x + width * max(reach, 0.001), 500)
        rows = np.arange(y + DEPTH + 4, y + height - DEPTH, 5.0)[:, None]
        wavy = rows + 5 * np.sin(xs / 26) * np.sin(rows / 61)
        pen.no_fill()
        pen.stroke(TINT)
        pen.stroke_width(0.6)
        pen.path(Path.polygons(np.stack([np.broadcast_to(xs, wavy.shape), wavy], -1), closed=False))

    def draw_ripple(pen: Graphics):
        """The waves in the solid, which go on for good."""
        if pressed() <= 14:
            return
        pen.no_fill()
        pen.stroke(PAPER)
        pen.stroke_width(0.8)
        with pen.layer(clip=Path.rect(0, 0, pressed(), HEIGHT)):
            pen.translate(*HEAD)
            pen.path(Path.polygons(ripple(max(0, clock() - CUES["title"][0]) * 0.22)))

    thread = headpiece.lines[0] + HEAD

    def draw_thread(pen: Graphics):
        """A few loops of the line in red, on their way round it once more."""
        since = clock() - CUES["imprint"][0]
        if since < 0:
            return
        length = 18 * (loops // 48)
        start = int(since * 18 * 9) % (len(thread) - length)
        pen.no_fill()
        pen.stroke(VERMILION)
        pen.stroke_width(0.85)
        pen.path(Path.polygon(thread[start:start + length], closed=False))

    title = shaded("AURELIA", HEAD[0] - 6, HEAD[1] - 4, 156, 12, spacing=6)
    amount = shaded("ONE LINE WITHOUT A BREAK", HEAD[0] - 2, PANEL[1] + PANEL[3] / 2 - 1, 41, 4.5, spacing=3.2, inline=0, trail=2, apart=2.6)

    def draw_letters(pen: Graphics):
        for drawing, name, left, width in ((title, "title", HEAD[0] - 500, 1000), (amount, "amount", PANEL[0], PANEL[2])):
            with pen.layer(clip=Path.rect(left, 0, width * share[name](), HEIGHT)):
                pen.draw(drawing)
        with pen.layer(opacity=share["arch"]()):
            pen.no_stroke()
            pen.fill(INK)
            arch = Path.polygon(OVAL.place(np.linspace(-1.2, 1.2, 200), np.full(200, 246 + 21.0)) + HEAD, closed=False)
            pen.text_style(GOTHIC, 18, font_weight=700, letter_spacing=2.6)
            pen.text_on_path("INCORPORATED UNDER THE LAWS OF THE CIRCLE", arch, "50%", text_anchor="middle")

    lobes, feet = headpiece.case.lobes, length_of(headpiece.lines[0]) / INCH / 12
    sides = 238, HEAD[0] * 2 - 238

    def draw_numbers(pen: Graphics):
        """The loops as they are cut, stamped to either side, and above them the lobes and the feet of line."""
        going = share["head"]()
        pen.text_align("center")
        serial = typesetting.layout(f"No {int(going * loops):06}", spans=[(1, 2, dict(font_size=17, vertical_align="super"))],
                                    font_family=MODERN, font_size=30, font_weight=700, letter_spacing=2)
        for x, name, number in zip(sides, ("Lobes", "Feet of Line"), (int(going * lobes), int(going * feet))):
            pen.no_stroke()
            pen.fill(INK)
            pen.text_style(GOTHIC, 12, letter_spacing=1.4, font_weight=400)
            pen.text(name, x, 176)
            pen.text("Loops", x, 652)
            pen.text_style(MODERN, 34, font_weight=700, letter_spacing=2)
            pen.text(f"{number}", x, 214)
            pen.fill(RED)
            pen.text(serial, x - serial.width / 2, 684)
            pen.stroke(INK)
            pen.stroke_width(0.7)
            pen.line(x - 30, 184, x + 30, 184)

    west, east = HEAD[0] - 330, HEAD[0] + 330
    names = [
        paraph(west - 104, SIGNING, 6, 46, 26, 0.55, [(196, -26), (236, -34), (214, -2), (90, 8), (-12, 2), (-6, -12), (80, -6), (176, 14), (238, 4)]),
        paraph(east - 112, SIGNING, 7, 38, 23, 0.7, [(200, -8), (244, -30), (222, -46), (196, -20), (214, 10), (120, 16), (10, 6), (30, -4), (150, 6)]),
    ]

    def draw_signing(pen: Graphics):
        going = share["signed"]()
        if not going:
            return
        pen.stroke(INK)
        pen.stroke_width(0.7)
        for x in (west, east):
            pen.line(x - 135, SIGNING, x - 135 + 270 * min(1, 4 * going), SIGNING)
        write(pen, names[0], motion.clamp(2 * going))
        write(pen, names[1], motion.clamp(2 * going - 1))

    def written(name: str, width: float, line_height: float):
        """A hand that writes a line from end to end and goes back to begin the next."""
        def move(piece):
            x, y, *_ = piece.bounds
            begins, takes = CUES[name]
            lines = 4 if name == "clauses" else 1
            going = (clock() - begins) / takes * lines
            return Move(opacity=motion.clamp((going - y // line_height - x / width) * 20))
        return move

    fades = lambda name: dict(opacity=share[name])
    clauses = (f"set going at the Oval above and turned {in_words(loops)} times upon itself in passing once about it, "
               "until it came again upon the Place where it was begun; together with Eighteen others of the same Kind, "
               "no two of them set up alike. The Bearer may at any time put a finger to it here, and follow it home.")
    return box(
        box(position="absolute", left=18, top=18, width=WIDTH - 36, height=HEIGHT - 36, background=PAPER, border_radius=12,
            border="1px solid #d9d2bd"),
        canvas(draw_tint, position="absolute", inset=0),
        plate(cut_border, strike_border),
        plate(cut_head, strike_head),
        plate(cut_panel, strike_panel),
        plate(cut_coupons, strike_coupons),
        canvas(draw_ripple, position="absolute", inset=0),
        canvas(draw_thread, position="absolute", inset=0),
        canvas(draw_letters, position="absolute", inset=0),
        canvas(draw_slip, position="absolute", inset=0),
        canvas(draw_numbers, position="absolute", inset=0),
        canvas(draw_signing, position="absolute", inset=0),
        text("This Certifies that the Bearer is entitled to", classes="certifies centred", left=HEAD[0], top=708,
             move=written("certifies", 640, 60)),
        text(clauses, classes="clauses", position="absolute", left=HEAD[0] - 490, width=980, top=876, move=written("clauses", 980, 37)),
        text("Turner", classes="office centred", left=west, top=SIGNING + 21, **fades("signed")),
        text("Transferrer", classes="office centred", left=east, top=SIGNING + 21, **fades("signed")),
        text("Cut on the Geometrical Lathe, taken up on the Cylinder, and laid down by the Rolling Press.",
             classes="imprint centred", left=HEAD[0], top=1240, **fades("imprint")),
        text(f"In Oval, Border and Coupons, {measure(total)} of Line.", classes="imprint centred", left=SLIP[0] + SLIP[2] / 2, top=1240,
             **fades("imprint")),
        stylesheet=STYLESHEET)
