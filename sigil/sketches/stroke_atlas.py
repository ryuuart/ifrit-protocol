"""An atlas of strokes, each over the words that made it and what it measures: straight, bent, round a ring, on a frame.

Every stroke here is a list of layers laid along one line, the first of them on
top, and there are three kinds of layer: a line, a band and marks. The sheet is
set as a type founder set a specimen of brass rule and borders. A strip runs
the full measure; beside it stand its breadth, the pieces it is made of, and
how many of them fill the length. A founder's border comes out even because its
pieces are cut to fit, and so do these: what repeats is fitted to the line, or
to each side of a frame, and the table says what was asked and what it came to.

In every section one stroke at a time is made again, and then the sheet stands
whole before the next is. The line is there first, a hairline, and the layers
run along it from the undermost up, with a red point where the pen is. A paint
named `CUT` takes away what lies beneath it, as the middle of a double rule is
planed out of the brass, so the ground shows through and may be any.

EDIT THESE FIRST
  RULES, BENT, ROUND, TESTED: the strokes of the first sections, a call each. Its words are its caption.
  frames(), lights(): the strokes that something moves in, given the time.
  stroke_atlas/layers.py: the three kinds of layer, and what swings, dashes and fits them.
  MAKING, RESTING: how many seconds a stroke is made in, and how many the whole sheet then stands.
"""

from collections import Counter
from collections.abc import Callable
from math import cos, pi, radians, sin, tan

from sigil import Graphics, Path, brush, kit, paths, route, shapes, sketch, use_time
from sigil.elements import box, canvas, rule, text
from sigil.signals import computed, untrack
from stroke_atlas.layers import (CUT, GREY, INK, RED, Band, Line, Marks, Nib, breadth, clear_of_corners, dealt, graded,
                                 lay, layered, near_corners, repeats, shaken, sides, square, tightest, wave, zigzag)

HAIR, ROSE = kit.PALETTE.rule, kit.PALETTE.rose
GOLD, BLUE = "#e3a21a", "#2f6fc4"               # two more printing inks, for the strokes that need them
MAKING, RESTING = 1.8, 1.8

# The small drawings that are put down along a line. Each is made round the origin and faces right.

TIE = Path.rect(-0.8, -5, 1.6, 10)
TICK = Path.rect(-0.8, -5.5, 1.6, 11)
BAR = Path.rect(-1.8, -6, 1.8, 12)
DOT = Path.circle(0, 0, 4)
HEAD = Path.polygon([(-9, -5), (2, 0), (-9, 5)])
LOZENGE = Path.polygon([(-3.6, 0), (0, -3.6), (3.6, 0), (0, 3.6)])
LINK = Path.ellipse(0, 0, 7, 5)
LEAF = Path.from_svg("M-5 0Q-1.5 -4.8 5 0Q-1.5 4.8 -5 0Z")
TRIANGLE = Path.polygon([(-3.6, -4), (4.4, 0), (-3.6, 4)])
SQUARE = Path.rect(-6, -6, 12, 12)
SIDE = Path.rect(-4, -0.6, 8, 1.2)
CHEVRON = Path.polygon([(-6, -7), (7, 0), (-6, 7)], closed=False)
STRAND = Path.from_svg("M-4 3.4C-1 3.4 0 -3.4 4 -3.4C7 -3.4 6 -1 4.4 0.6C1.6 3.4 0 3.4 -4 3.4Z")

# workaround: a dash of no length with a round cap is a dot, and the pen leaves some of those out. 0.01 is drawn.
RULES = [
    lambda: Line(2),
    lambda: [Line(4, CUT), Line(8)],
    lambda: [Line(2.9), Line(8.4, CUT), Line(11.6)],
    lambda: [Line(2.4, CUT), Line(5.6), Line(10.4, CUT), Line(13.6)],
    lambda: [Line(4), Line(9, CUT), Line(11)],
    lambda: [Line(5, CUT), Line(9, RED, dash=(9, 7))],
    lambda: Line(2, BLUE, across=-7),
    lambda: [Line(3.6, CUT), Line(6.4), Line(13.6, CUT), Line(16.4)],
    lambda: [Line(0.6), Line(9, CUT), Line(15)],
    lambda: [Line(1.6, dash=(0.01, 7), cap="round"), Line(10, CUT), Line(14)],
    lambda: [Line(2.4, across=5), Line(0.8, RED), Line(2.4, across=-5)],
    lambda: [Line(2, across=4, dash=(9, 7)), Line(2, across=-4, dash=(9, 7), dash_offset=8)],
    lambda: [Line(1, GREY, across=9), Line(3, across=3), Line(1.6, across=-4), Line(0.8, GREY, across=-8)],
    lambda: [Marks(TIE, 12), Line(1.6)],
    lambda: [Marks(HEAD, at="100%"), Line(1.8)],
    lambda: [Marks(HEAD, 26), Line(1.4)],
    lambda: [Marks(DOT, at=0), Marks(BAR, at="100%"), Line(1.8)],
    lambda: Line(3, graded(RED, GOLD, BLUE)),
    lambda: Line(2.6, dash=(0.01, 8), cap="round"),
    lambda: Line(1.8, dash=(14, 5, 3, 5, 3, 12)),
]

BENT = [
    ("Wave", lambda: Line(1.8, across=wave(4, 18))),
    ("Zigzag", lambda: Line(1.8, across=zigzag(5, 20))),
    ("Battlement", lambda: Line(1.6, across=square(5, 26))),
    ("Two passes of a hand",
     lambda: [Line(1.2, across=shaken(2, 9, seed=7)), Line(1.2, GREY, across=shaken(1.2, 9, seed=41))]),
    ("Double, on a wave", lambda: [Line(3.4, CUT, across=wave(3.5, 30)), Line(6.6, RED, across=wave(3.5, 30))]),
    ("Taper", lambda: Band((9, 0.6))),
    ("A pen held at 38°", lambda: Band(Nib(11, radians(38), thin=0.1))),
    ("A pen held at −15°", lambda: Band(Nib(9, radians(-15), thin=0.22), RED)),
    ("Lozenges, thrown", lambda: Marks(LOZENGE, 15, stray=3.4)),
    ("Ladder", lambda: Marks(TICK, 9, paint=RED)),
    ("Chain", lambda: Marks(LINK, 11, outline=1.4)),
    ("Leaves", lambda: Marks(LEAF, 13)),
]

ROUND = [
    (160, "Paired dashes", lambda: [Line(8.4, CUT), Line(11.6, dash=(10, 8))]),
    (130, "Wave", lambda: Line(1.4, RED, across=wave(4, 26))),
    (100, "Railway", lambda: [Marks(TIE, 13), Line(1.4)]),
    (70, "Arrows", lambda: [Marks(HEAD, 30), Line(1.4, GREY)]),
    (42, "Triple", lambda: [Line(2.8), Line(7.6, CUT), Line(10.4)]),
]


def serpent(width: float, height: float) -> Path:
    """One gentle bend and then a tight one."""
    line = Path()
    line.move_to(6, height * 0.5)
    for shares in ((0.30, 0.5, 0.28, 0.16, 0.50, 0.19), (0.66, 0.21, 0.60, 0.86, 0.78, 0.82),
                   (0.88, 0.79, 0.90, 0.5, 1, 0.5)):
        line.bezier_curve_to(*(share * height if place % 2 else 6 + share * (width - 12)
                               for place, share in enumerate(shares)))
    return line


def spiral(width: float, height: float) -> Path:
    return shapes.spiral(3.2, radius=height / 2 - 8, x=width / 2, y=height / 2)


def hairpin(width: float, height: float) -> Path:
    radius = 22
    return Path.from_svg(f"M4 {height / 2 - radius}H{width - radius - 12}"
                         f"a{radius} {radius} 0 0 1 0 {2 * radius}H4")


TESTED = [
    ("Double, wound", spiral, 170, lambda: [Line(5, CUT), Line(8.2)]),
    ("Railway, wound", spiral, 170, lambda: [Marks(TIE, 11, paint=RED), Line(1.2, RED)]),
    ("Heavies", hairpin, 66, lambda: [Line(0.6), Line(10.6, CUT), Line(15)]),
    ("By hand", hairpin, 66, lambda: Line(1.3, across=shaken(2, 7, seed=3))),
]


# Fields: lines ruled over a shape, and cut to it.

STAR = shapes.star(6, inner_radius=0.52, radius=60, x=64, y=64)
PEBBLE = shapes.blob(7, lobes=4, amplitude=0.16, radius=58, x=64, y=64)
HEXAGON = shapes.regular_polygon(6, radius=61, x=64, y=64)
CUSHION = shapes.superellipse(2, radius=57, x=64, y=64)
DISC = Path.circle(64, 64, 57)
PLATE = shapes.inset(114, 114, corner_radius=20, corner_shape="bevel").transformed((1, 0, 0, 1, 7, 7))


def halftone(region: Path, spacing: float, radii: tuple[float, float]) -> Path:
    """A screen of dots at 45 degrees, larger from the top of a region to its foot."""
    left, top, width, height = region.bounds()
    dots, step = Path(), spacing / 2
    for row in range(int(height / step) + 1):
        for column in range(row % 2, int(width / step) + 1, 2):
            x, y = left + column * step, top + row * step
            if region.contains(x, y):
                dots.extend(Path.circle(x, y, radii[0] + (radii[1] - radii[0]) * row * step / height))
    return dots


# Each is its name, the shape, the paint, what is counted in it, and the call. Dots are filled, and lines are stroked.
FIELDS = [
    ("Hatch", STAR, INK, "lines", lambda: [brush.hatch(STAR, 5, angle="45deg")]),
    ("Crosshatch", PEBBLE, INK, "lines",
     lambda: [brush.hatch(PEBBLE, 7, angle=angle) for angle in ("20deg", "110deg")]),
    ("Rays", HEXAGON, INK, "lines", lambda: [shapes.ticks(72, inner_radius=0.12, radius=61, x=64, y=64)]),
    ("Circles", CUSHION, RED, "lines", lambda: [Path.circle(64, 64, 4.8 * step) for step in range(1, 15)]),
    ("Halftone", DISC, INK, "dots", lambda: [halftone(DISC, 8, (0.6, 2.6))]),
    ("Hatch, turned", PLATE, GREY, "lines", lambda: [brush.hatch(PLATE, 6, angle="-45deg")]),
]


# Frames, whose sides a founder cuts to a whole number of pieces.


def frame(**corners) -> Callable[[float, float], Path]:
    """The outline of a frame that stands ten inside its box."""
    return lambda width, height: shapes.inset(width - 20, height - 20, **corners).transformed((1, 0, 0, 1, 10, 10))


def lintels(width: float, height: float) -> Path:
    """The top and the bottom of a frame, without its sides."""
    return Path.lines([(10, 10, width - 10, 10), (10, height - 10, width - 10, height - 10)])


def frames(time):
    plain = frame()
    return [
        ("Continuous", plain, lambda: Line(1.4)),
        ("Brackets", plain, lambda: Line(2, over=near_corners(26))),
        ("Open corners", plain, lambda: Line(1.4, over=clear_of_corners(22))),
        ("Weighted corners", plain, lambda: [Line(3.4, over=near_corners(24)), Line(1)]),
        ("Eight brackets", frame(corner_radius=20, corner_shape="bevel"), lambda: Line(2, RED, over=near_corners(9))),
        ("Diagonal notches", frame(corner_radius=(16, 0), corner_shape="notch"), lambda: Line(1.6)),
        ("Opposing chamfers", frame(corner_radius=(0, 16), corner_shape="bevel"), lambda: Line(1.6)),
        ("Top and bottom", lintels, lambda: Line(2)),
        ("Lozenge corners", plain,
         lambda: [Marks(SQUARE, at="corners", paint=RED, outline=1.3, bisects=True), Marks(SIDE, 11, clear=13)]),
        ("Triangles", plain, lambda: Marks(TRIANGLE, 15)),
        ("Marching", plain, lambda: Line(1.6, dash=(8, 6), dash_offset=-22 * time())),
        ("Wave, closed", plain, lambda: Line(1.4, across=wave(3.5, 22))),
        ("By hand, twice over", plain,
         lambda: [Line(1.2, across=shaken(2.2, 9, seed=5)), Line(1, GREY, across=shaken(1.1, 9, seed=23))]),
        ("Ink, red, ink", plain, lambda: [Line(1.6, across=3), Line(0.8, RED), Line(1.6, across=-3)]),
        ("Dotted inset", plain, lambda: [Line(1.4, across=-7, dash=(0.01, 5), cap="round"), Line(1.6)]),
        ("Dashes, turned", plain, lambda: [Line(3, CUT), Line(6, dash=(12, 5))]),
    ]


TURNED = [
    ("Out of the corner", frame(),
     lambda: [Marks(CHEVRON, at="corners", paint=RED, outline=1.8, bisects=True), Marks(SIDE, 12, clear=14)]),
    ("On along the side", frame(),
     lambda: [Marks(CHEVRON, at="corners", paint=RED, outline=1.8), Marks(SIDE, 12, clear=14)]),
    ("Eight of them", frame(corner_radius=26, corner_shape="bevel"),
     lambda: [Marks(SQUARE, at="corners", paint=RED, outline=1.3, bisects=True), Marks(SIDE, 12, clear=11)]),
]


# On a dark ground: light that is added, and the lines of a metro map by night.

TEAL, ARC, STRAW, EMBER = "#3f9484", "#4f8fd6", "#c9a24e", "#fd8730"
CURRENT, BONE, STEEL, STREAM, REEDS = "#5cdbf5", "#f0ebde", "#a8adbd", "#2a5474", "#5cb89e"


def lights(time):
    return [
        ("Circuit", lambda: [Line(1.4, "#a9e0d2"), Line(6, TEAL)]),
        ("Filament",
         lambda: [Line(0.9, "#a9c8f2"), Line(2, ARC, glow=0.8), Line(3, "#2c5690", glow=3),
                  Line(4, "#1c3a66", glow=7)]),
        ("Rope", lambda: [Marks(STRAND, 5.4, paint=STRAW), Line(9, "#4a3a18")]),
        ("Pulse", lambda: [Line(2.6, "#fff2e4", dash=(70, 90), dash_offset=-90 * time(), glow=0.6),
                           Line(7, EMBER, dash=(70, 90), dash_offset=-90 * time(), glow=4),
                           Line(2, "#f0b184"), Line(6, "#b4561c", glow=3)]),
    ]


def octilinear(width: float, height: float) -> Path:
    """Level, a true diagonal and level again, its turns rounded."""
    rise = height * 0.5
    low, high, turn = height * 0.75, height * 0.25, width * 0.3
    return route.through([(6, low), (turn, low), (turn + rise, high), (width - 10, high)], corner_radius=12)


ROUTES = [
    ("Double rail", lambda: [Line(4.4, CUT), Line(9.6, EMBER)]),
    ("Chevrons",
     lambda: [Marks(HEAD, at="100%", paint=CURRENT), Marks(HEAD, 64, paint=CURRENT), Line(3.5, CURRENT)]),
    ("Rings on a cable", lambda: [Marks(DOT, 24, paint=BONE, outline=1.4), Line(1.8, STEEL)]),
    ("Stream, mouth to source", lambda: Band((9, 2.2), STREAM)),
]
POND = shapes.blob(7, lobes=7, amplitude=0.16, radius=1)
WETLAND = ("Reeds in a pond", lambda pond: brush.hatch(pond, 7, angle="-32deg"))

# One stroke of all three kinds, and the function of the library that each kind of layer is laid by.
PARTS = [
    (lambda: Marks(LEAF, 26), "arrange.on_path answers the places, and the pen draws at each"),
    (lambda: Line(1.6, RED, across=wave(8, 52)), "paths.displace moves the line, and the pen strokes it"),
    (lambda: Band((3, 30, 3), ROSE), "brush.ribbon is the area, and the pen fills it"),
]


# How a stroke is shown.


def in_turn(time, count: int, first: int = 0) -> list:
    """How much of each of some strokes is made: all of it, but for the one whose turn it is, from the ``first`` on."""
    def share(place: int) -> float:
        turn, now = divmod(time(), MAKING + RESTING)
        return min(1, now / MAKING) if (first + turn) % count == place else 1

    return [computed(lambda place=place: share(place)) for place in range(count)]


def laid(outline: Callable[[float, float], Path], call: Callable, share=lambda: 1, hair: str = HAIR,
         within: Path | None = None, **declared):
    """A stroke on a line that fits its room, or as much of it as has been made, with a red point where the pen is.

    What of it lies outside ``within`` is cut away.
    """
    def draw(pen: Graphics):
        line, stroke, made = outline(pen.width, pen.height), call(), share()
        with pen.layer(clip=within) if within else pen.state():
            if made < 1:
                Line(1, hair).lay(pen, line)
            lay(pen, line, stroke, made)
        if made < 1:
            x, y, _ = line.point_at_length(made * len(layered(stroke)) % 1 * line.length())
            pen.no_stroke()
            pen.fill(RED)
            pen.circle(x, y, 3.5)

    return canvas(draw, **declared)


def code(call: Callable):
    return text(kit.source(call), classes="code")


def headed(name: str, said: object = None):
    """A name, and at its far edge what is measured of the thing."""
    return box(text(name, classes="label"), text(said or "", classes="caption", margin_left="auto"), classes="over")


def specimen(name: str, outline, call, share, said: object = None, **declared):
    """A stroke under its name, over the words that made it."""
    return box(headed(name, said), laid(outline, call, share, **declared), code(call), classes="specimen")


def every_stroke(framed, lit):
    """Each call of the sheet that is a stroke."""
    return [*RULES, *(each[-1] for each in (*BENT, *ROUND, *TESTED, *framed, *TURNED, *lit, *ROUTES))]


def counted(outline, width: float, height: float, call) -> str:
    """How many repeats a stroke came to on its line, and how long each of them is."""
    line = outline(width, height)
    found = repeats(untrack(call), line)
    return f"{found[0]} × {found[1]:.1f}" if found else f"{line.length():.0f} long"


# The sections.


def fan(shares):
    """Twenty rules that meet in one point, each mitred to the wedge it has, as strips of brass are cut to meet."""
    radius, height = 340, 642
    pitch = radians(108) / (len(RULES) - 1)
    wedge = Path.polygon([(0, 20), (radius + 20, 20 - (radius + 20) * tan(pitch / 2)),
                          (radius + 20, 20 + (radius + 20) * tan(pitch / 2))])
    full = [breadth(call()) / pitch for call in RULES]

    def setting(pen: Graphics):
        pen.translate(14, height / 2)
        pen.text_style(kit.SANS, 11, font_weight=600)
        pen.text_align("center", "middle")
        pen.fill(INK)
        for place in range(len(RULES)):
            turn = -radians(54) + place * pitch
            pen.text(f"{place + 1}", (radius + 16) * cos(turn), (radius + 16) * sin(turn))
        pen.no_fill()
        pen.stroke(RED)
        pen.circle(0, 0, 7)
        pen.line(-13, 0, 13, 0)
        pen.line(0, -13, 0, 13)

    def ruled(call, room):
        # In the point a mark at the start of a rule would be cut away, so that rule starts where it has room.
        start = room if any(getattr(layer, "at", None) == 0 for layer in layered(call())) else 0
        return lambda width, across: Path.line(start, across / 2, width - 4, across / 2)

    spokes = [laid(ruled(call, room), call, share, within=wedge, position="absolute", left=14, top=height / 2 - 20,
                   width=radius, height=40, transform_origin="0% 50%",
                   rotate=f"{-54 + place * 108 / (len(RULES) - 1)}deg")
              for place, (call, share, room) in enumerate(zip(RULES, shares, full))]
    drawn = box(spokes, canvas(setting, position="absolute", inset=0), position="relative", flex_shrink=0,
                width=radius + 34, height=height)

    def close(call):
        """A length of the rule, a quarter as large again, with the line it was laid along showing at either end."""
        def draw(pen: Graphics):
            pen.scale(1.25)
            wide, middle = pen.width / 1.25, pen.height / 2.5
            Line(0.6, GREY).lay(pen, Path.lines([(0, middle, 7, middle), (wide - 12, middle, wide - 6, middle)]))
            lay(pen, Path.line(10, middle, wide - 16, middle), call())
        return canvas(draw, width=100, height=28)

    key = kit.table([(kit.tag(place, ""), close(call), code(call), f"{breadth(call()):.1f}", f"{room:.0f}")
                     for place, (call, room) in enumerate(zip(RULES, full), 1)],
                    heads=("", "1.25 times", "its layers, the first on top", "breadth", "all of it from"), left=[1, 2],
                    grid_template_columns="28px 100px 1fr 46px 78px", stylesheet=KEY)
    return box(drawn, key, display="flex", flex_direction="row", gap=12)


def rings(shares):
    """The same line at five curvatures, and what closing on itself makes of each."""
    side = 372

    def ring(radius):
        return lambda width, height: Path.circle(side / 2, side / 2, radius)

    def leaders(pen: Graphics):
        """The middle they share, and out of each ring a line to the edge of the section, its name at the end of it."""
        pen.text_style(kit.SANS, 12)
        pen.text_align("right", "bottom")
        for place, (radius, name, _) in enumerate(ROUND):
            turn = 1.2 - 0.2 * place
            x, y = side / 2 + radius * cos(turn), side / 2 - radius * sin(turn)
            pen.stroke(GREY)
            pen.stroke_width(0.8)
            pen.line(x, y, pen.width, y)
            pen.fill(INK)
            pen.text(name, pen.width, y - 3)
        pen.no_stroke()
        pen.fill(RED)
        pen.circle(side / 2, side / 2, 3)

    rows = []
    for radius, name, call in ROUND:
        found, wide = repeats(call(), Path.circle(0, 0, radius)), breadth(call())
        edges = (f"{2 * pi * (radius + edge):,.0f}" for edge in (-wide / 2, wide / 2))
        rows.append((box(text(name), code(call), gap=3), radius, *edges,
                     *((found[0], f"{found[1]:.2f}") if found else ("", ""))))
    return [
        box([laid(ring(radius), call, share, position="absolute", left=0, top=0, width=side, height=side)
             for (radius, _, call), share in zip(ROUND, shares)],
            canvas(leaders, position="absolute", inset=0), position="relative", height=side),
        kit.table(rows, heads=("", "radius", "inside", "outside", "repeats", "of"),
                  grid_template_columns="1fr 40px 42px 46px 46px 46px"),
    ]


def tested(shares):
    """Two spirals side by side, and two hairpins one over the other."""
    wound, wound_too, *pins = [
        specimen(name, outline, call, share, height=height,
                 said=f"bends {tightest(outline(200, height)):.0f}, reaches {breadth(call()) / 2:.0f}")
        for (name, outline, height, call), share in zip(TESTED, shares)]
    return kit.comparison(wound, wound_too, box(pins, gap=14))


def fields(shares):
    """A line ruled over and over, each cut to the shape."""
    def field(name, region, paint, counted, call, share):
        lines, filled = [line for path in call() for line in path.subpaths()], counted == "dots"

        def draw(pen: Graphics):
            made = Path()
            for line in lines[:round(share() * len(lines))]:
                made.extend(line)
            with pen.layer(clip=region):
                pen.fill(paint) if filled else pen.no_fill()
                pen.no_stroke() if filled else pen.stroke(paint)
                pen.stroke_width(0.9)
                pen.path(made)
            pen.no_fill()
            pen.stroke(INK)
            pen.stroke_width(1.2)
            pen.path(region)

        return kit.figure(headed(name, f"{len(lines)} {counted}"), canvas(draw, width=128, height=128), code(call))
    return kit.comparison([field(*stated, share) for stated, share in zip(FIELDS, shares)], columns=6)


def bordered(name, outline, call, share):
    """A border with its two pieces standing in it, twice as large, over how many of each it takes."""
    corner, side = call()

    def pieces(pen: Graphics):
        line = outline(pen.width, pen.height)
        counts = len(sides(line)), len(dealt(line, side.every, side.clear))
        pen.text_style(kit.SANS, 11)
        pen.text_align("center")
        for x, layer, said in ((-70, corner, f"{counts[0]} corner pieces"), (70, side, f"{counts[1]} side pieces")):
            with pen.state():
                pen.translate(pen.width / 2 + x, pen.height / 2 + 28)
                pen.fill(GREY)
                pen.text(said, 0, 0)
                pen.translate(0, -36)
                pen.scale(2)
                pen.no_fill() if layer.outline else pen.fill(layer.paint)
                pen.stroke(layer.paint) if layer.outline else pen.no_stroke()
                pen.stroke_width(layer.outline or 0)
                pen.path(layer.mark)

    return kit.figure(box(laid(outline, call, share, height=148), canvas(pieces, position="absolute", inset=0),
                          position="relative"), code(call), label=name)


KEY = [
    rule(".cell", padding_top=0, padding_bottom=0, height=30.9, justify_content="center"),
    rule(".measured", line_height=2.4),
    rule(".heads", height=22, line_height=1.2),
]

SHEET = [
    kit.STYLESHEET,
    rule(".title", font_size=84),
    rule(".over", display="flex", flex_direction="row", align_items="baseline"),
    rule(".specimen", gap=6, min_width=0),
    rule(".code", font_size=10.5),
    rule(".night", background="#14171c", color="#dfe3ea", padding=18, gap=18),
]


def night(shares, lit):
    """What shows on a dark ground alone: light laid over light, and a map's lines in the colours it has by night."""
    wetland, ruled = WETLAND

    def reeds(pen: Graphics):
        pond = POND.transformed((90, 0, 0, 30, 92, pen.height / 2))
        pen.no_stroke()
        pen.fill("#1c3a3a")
        pen.path(pond)
        pen.no_fill()
        pen.stroke(REEDS)
        pen.stroke_width(1.1)
        pen.path(ruled(pond))

    def dark(name, outline, call, share):
        return specimen(name, outline, call, share, height=72, hair="#3a404b")

    pond = box(text(wetland, classes="label"), canvas(reeds, height=72),
               code(ruled), classes="specimen")
    return box(
        kit.comparison([dark(name, serpent, call, share) for (name, call), share in zip(lit, shares)]),
        kit.comparison([dark(name, octilinear, call, share)
                        for (name, call), share in zip(ROUTES, shares[len(lit):])], pond),
        classes="night", stylesheet=[rule(".code, .caption", color="#8f97a6")])


@sketch(size=(1600, 3085), pixel_ratio=2, capture_at=6.0)
def stroke_atlas():
    time = use_time()
    framed, lit = frames(time), lights(time)
    kinds = Counter(type(layer).__name__ for call in every_stroke(framed, lit) for layer in layered(untrack(call)))

    def turns(strokes, first=0):
        return in_turn(time, len(strokes), first)

    whole, = in_turn(time, 1)
    return kit.stage(
        kit.columns(
            kit.section("The fan", fan(turns(RULES, 7)), index=1,
                        note="Straight, at twenty slopes, all from one point. Each is mitred to its wedge of the fan."),
            kit.section(
                "A stroke is a list of layers",
                laid(serpent, lambda: [call() for call, _ in PARTS], whole, height=124),
                [kit.figure(laid(serpent, call, height=60), box(code(call), text(said, classes="caption"), gap=2),
                            margin_bottom=8) for call, said in PARTS],
                kit.numeral(len(every_stroke(framed, lit)), caption="strokes on this sheet",
                            aside=kit.table(sorted(kinds.items()), heads=("laid by", "layers"))),
                note="Three kinds. The first lies on top."),
            spans=(8, 4)),
        kit.columns(
            kit.section("The serpent", kit.comparison(
                [specimen(name, serpent, call, share, counted(serpent, 318, 96, call), height=96)
                 for (name, call), share in zip(BENT, turns(BENT, 4))], columns=3, row_gap=20),
                index=2, note="One gentle bend and one tight one. How many repeats, and how long each came to be."),
            kit.section("The rings", *rings(turns(ROUND)), index=3, note="A ring closes on whole repeats alone."),
            spans=(8, 4)),
        kit.columns(
            kit.section("The test", tested(turns(TESTED)),
                        index=4, note="Where a bend is as tight as a stroke is broad."),
            kit.section("The fields", fields(turns(FIELDS)), index=5, note="A line repeated, and cut to a shape."),
            spans=(5, 7)),
        kit.section("The frames", kit.comparison(
            [specimen(name, outline, call, share, counted(outline, 170, 112, call), height=112)
             for (name, outline, call), share in zip(framed, turns(framed, 8))], columns=8, row_gap=18),
            index=6, note="A side takes a whole number of repeats, so every corner comes out alike."),
        kit.section("The corner, and which way it faces", kit.comparison(
            [bordered(*stated, share) for stated, share in zip(TURNED, turns(TURNED))]),
            index=7, note="The first two are the same pieces: one word turns the corner."),
        kit.section("By night", night(turns([*lit, *ROUTES], 2), lit), index=8,
                    note="Light that is added to light, and one route of a metro map drawn four ways, past a pond."),
        title="The stroke atlas", footer="Edit a call, and its caption, its breadth and its count follow.",
        subtitle="Lines, borders and corners, set as a founder set his specimen of rules: each at full measure, "
                 "over its layers and its numbers.",
        stylesheet=SHEET)
