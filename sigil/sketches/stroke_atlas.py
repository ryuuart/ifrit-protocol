"""An atlas of strokes: one bound cover tooled in nothing but strokes, and then each thing that a stroke can do.

A finisher has a brass wheel with lines cut in its edge, a few small tools and
a pot of gold leaf, and covers a book with them. Everything he meets a stroke
meets anywhere. A line is a profile, so it is a list of layers and one of them
may take away. It meets itself at a corner. What repeats has to come out. A bend
may be tighter than the line is broad. And where two lines cross, the lower one
stops, since nothing lies on anything.

The cover stands in a studio at the top, its corner beside it ten times as
large, and under it the six steps it was laid in. Each thing is then taken by
itself: any stroke on any line, any subject under any rule of who goes over.
Every figure on the sheet is worked out from the drawing it stands by.

EDIT THESE FIRST
  STROKES, LINES: the rows and the columns of the crossing. Any stroke lies on any line.
  FILLETS: the rack, a call each. Its words are its caption.
  stroke_atlas/cover.py: the tools of the cover, its straps, and what its leather and its gold are told.
  stroke_atlas/weaving.py: SUBJECTS and RULES. A rule is a function of a crossing.
  stroke_atlas/things.py: what an element says of its own line, each on a thing it is for.
  stroke_atlas/night.py: the sign, and the lines of the map.
"""

from collections.abc import Callable
from math import atan, cos, degrees, pi, radians, sin, tau

from sigil import Graphics, Path, arrange, brush, kit, paths, shapes, sketch, use_time
from sigil.elements import Stroke, box, canvas, rule, text
from sigil.plot import dimension, label, plot
from sigil.signals import computed, untrack
from sigil.world import camera, cuboid, group, material, parametric, plane
from stroke_atlas import cover, night, things, weaving
from stroke_atlas.layers import (CUT, INK, RED, Band, Line, Marks, Nib, breadth, clear_of_corners, fitted, graded, lands, lay,
                                 layered, moved, near_corners, repeats, shaken, sides, square, tightest, wave, woven, zigzag)

PALE, HAIR, ROSE, ASH = kit.PALETTE.background, kit.PALETTE.rule, kit.PALETTE.rose, kit.PALETTE.ash
SWAY, LOOP = 16, 12                             # how far the light goes to either side of the cover, and the seconds of a round


# The small drawings that are put down along a line. Each is made round the origin and faces right.

TIE = Path.rect(-0.8, -5, 1.6, 10)
TICK = Path.rect(-0.8, -5.5, 1.6, 11)
BAR = Path.rect(-1.8, -6, 1.8, 12)
DOT = Path.circle(0, 0, 4)
HEAD = Path.polygon([(-9, -5), (2, 0), (-9, 5)])
LOZENGE = Path.polygon([(-3.6, 0), (0, -3.6), (3.6, 0), (0, 3.6)])
LINK = Path.ellipse(0, 0, 7, 5)
LEAF = Path.from_svg("M-5 0Q-1.5 -4.8 5 0Q-1.5 4.8 -5 0Z")
SQUARE = Path.rect(-6, -6, 12, 12)
SIDE = Path.rect(-4, -0.6, 8, 1.2)
CHEVRON = Path.polygon([(-6, -7), (7, 0), (-6, 7)], closed=False)
BUD = Path.from_svg("M0 0C-1 -4 2 -8 7 -7C6 -3 4 -1 0 0Z")

# workaround: a dash of no length with a round cap is a dot, and the pen leaves some of those out. 0.01 is drawn.
FILLETS = [
    ("A fillet", lambda: Line(2)),
    ("Double", lambda: [Line(4, CUT), Line(8)]),
    ("Triple", lambda: [Line(2.9), Line(8.4, CUT), Line(11.6)]),
    ("French, unevenly spaced", lambda: [Line(1, across=5.4), Line(2.4, across=2), Line(1, across=-5.4)]),
    ("Fanfare: two and one", lambda: [Line(1.4, across=6), Line(1.4, across=2.6), Line(1.4, across=-6)]),
    ("Two doubles", lambda: [Line(2.4, CUT), Line(5.6), Line(10.4, CUT), Line(13.6)]),
    ("Heavy, planed twice", lambda: [Line(3.6, CUT), Line(6.4), Line(13.6, CUT), Line(16.4)]),
    ("Heavies about a hair", lambda: [Line(0.6), Line(9, CUT), Line(15)]),
    ("A heavy in a case", lambda: [Line(4), Line(9, CUT), Line(11)]),
    ("Dotted core", lambda: [Line(1.6, dash=(0.01, 7), cap="round"), Line(10, CUT), Line(14)]),
    ("To one side", lambda: Line(2, across=-7)),
    ("Ink, red, ink", lambda: [Line(2.4, across=5), Line(0.8, RED), Line(2.4, across=-5)]),
    ("Paired dashes", lambda: [Line(5, CUT), Line(9, dash=(9, 7))]),
    ("Dashes that dodge", lambda: [Line(2, across=4, dash=(9, 7)), Line(2, across=-4, dash=(9, 7), dash_offset=8)]),
    ("Four of unlike weight",
     lambda: [Line(1, ASH, across=9), Line(3, across=3), Line(1.6, across=-4), Line(0.8, ASH, across=-8)]),
    ("Pointillé", lambda: Line(2.6, dash=(0.01, 8), cap="round")),
    ("Long, short, short", lambda: Line(1.8, dash=(14, 5, 3, 5, 3, 12))),
    ("From ink to red", lambda: Line(3, graded(INK, RED))),
    ("A railway", lambda: [Marks(TIE, 12), Line(1.6)]),
    ("An arrow at the end", lambda: [Marks(HEAD, at="100%"), Line(1.8)]),
    ("Arrows all along", lambda: [Marks(HEAD, 26), Line(1.4)]),
    ("A dot and a bar for ends", lambda: [Marks(DOT, at=0), Marks(BAR, at="100%"), Line(1.8)]),
]

# The rows of the crossing: each a name and a stroke.
STROKES = [
    ("Double fillet", lambda: [Line(5, CUT), Line(8.6)]),
    ("Pointillé", lambda: Line(2.8, dash=(0.01, 7.5), cap="round")),
    ("Roll of a wave", lambda: [Marks(BUD, 24, clear=4, paint=RED), Line(1.5, across=wave(4, 24))]),
    ("Chain", lambda: Marks(LINK, 11.5, outline=1.4)),
    ("Leaves on a stem", lambda: [Marks(LEAF, 14, clear=1), Line(0.7)]),
    ("Dashes in a case", lambda: [Line(3, RED, dash=(9, 6)), Line(7, CUT), Line(9.6)]),
    ("Taper", lambda: Band((9, 0.8))),
]

BENT = [
    ("Zigzag", lambda: Line(1.8, across=zigzag(5, 20))),
    ("Battlement", lambda: Line(1.6, across=square(5, 26))),
    ("Double, on a wave", lambda: [Line(3.4, CUT, across=wave(3.5, 30)), Line(6.6, RED, across=wave(3.5, 30))]),
    ("Two passes of a hand",
     lambda: [Line(1.2, across=shaken(2, 9, seed=7)), Line(1.2, ASH, across=shaken(1.2, 9, seed=41))]),
    ("Lozenges, thrown", lambda: Marks(LOZENGE, 15, stray=3.4)),
    ("Ladder", lambda: Marks(TICK, 9, paint=RED)),
    ("Railway", lambda: [Marks(TIE, 13), Line(1.4)]),
    ("Arrows", lambda: [Marks(HEAD, 34), Line(1.4, ASH)]),
    ("Paired dashes", lambda: [Line(6, CUT), Line(9.6, dash=(10, 8))]),
    ("A swell", lambda: Band((1, 11, 1))),
    ("A pen held at 38°", lambda: Band(Nib(11, radians(38), thin=0.1))),
    ("The same pen at −15°", lambda: Band(Nib(11, radians(-15), thin=0.1), RED)),
]


# The columns of the crossing: lines that fit their room.

def straight(width: float, height: float) -> Path:
    return Path.line(8, height / 2, width - 8, height / 2)


def serpent(width: float, height: float) -> Path:
    """One gentle bend and then a tight one."""
    line = Path()
    line.move_to(8, height * 0.5)
    for shares in ((0.30, 0.5, 0.28, 0.16, 0.50, 0.19), (0.66, 0.21, 0.60, 0.86, 0.78, 0.82),
                   (0.88, 0.79, 0.90, 0.5, 1, 0.5)):
        line.bezier_curve_to(*(share * height if place % 2 else 8 + share * (width - 16)
                               for place, share in enumerate(shares)))
    return line


def spiral(width: float, height: float) -> Path:
    return shapes.spiral(2.3, radius=height / 2 - 9, x=width / 2, y=height / 2)


def switchback(width: float, height: float) -> Path:
    """Three turns, each of a radius of three."""
    across, top, foot = (width - 40) / 4, 16, height - 16
    return shapes.rounded(Path.polygon([(20 + across * step, foot if step % 2 else top) for step in range(5)], closed=False), 12)


def ring(width: float, height: float) -> Path:
    return Path.circle(width / 2, height / 2, height / 2 - 10)


def frame(inset: float = 12, **corners) -> Callable[[float, float], Path]:
    return lambda width, height: shapes.xywh(inset, inset, width - 2 * inset, height - 2 * inset, **corners)


def knot(width: float, height: float) -> Path:
    return shapes.trochoid(3, 1, 2.3, radius=height / 2 - 11, x=width / 2, y=height / 2)


LINES = [("Straight", straight), ("Bent", serpent), ("Wound", spiral), ("Tighter than it is broad", switchback),
         ("Round a ring", ring), ("On a frame", frame()), ("On a cut frame", frame(corner_radius=22, corner_shape="bevel")),
         ("Over itself", knot)]


# How a stroke is shown.

def laid(outline: Callable[[float, float], Path], call: Callable, over: Callable | None = None, **declared):
    """A stroke on a line that fits its room, woven where the line crosses itself, and what else is drawn over it."""
    def draw(pen: Graphics):
        path = outline(pen.width, pen.height)
        woven(pen, [path], call()) if outline is knot else lay(pen, path, call())
        if over:
            over(pen, path, call())
    return canvas(draw, **declared)


def code_of(words: str):
    return text(words, classes="code")


def code(call: Callable):
    return code_of(kit.source(call))


def fine(*said, **declared):
    return text(*said, classes="fine", **declared)


def headed(name: str, said: object = ""):
    """A name, and at its far edge what is measured of the thing."""
    return box(text(name, classes="label"), text(said, classes="fine", margin_left="auto"), classes="over")


def specimen(name: str, outline, call, said: object = "", **declared):
    return box(headed(name, said), laid(outline, call, **declared), code(call), classes="specimen")


def counted(outline, width: float, height: float, call) -> str:
    """How many repeats a stroke came to on its line, and how long each of them is, or how long the line is."""
    line = outline(width, height)
    found = repeats(untrack(call), line)
    return f"{found[0]} × {found[1]:.1f}" if found else f"{line.length():.0f} long"


def folded(pen: Graphics, line: Path, stroke):
    """In red, where the inner edge of a stroke turns through itself: every place that bends tighter than the stroke reaches."""
    reach = breadth(stroke) / 2
    edges = [paths.displace(line, side * reach) for side in (-1, 1)]
    pen.no_fill()
    pen.stroke(RED)
    pen.stroke_width(0.8)
    for edge in edges:
        for crossing in paths.crossings(edge, width=1):
            if abs(crossing.second.distance - crossing.first.distance) < 8 * reach:
                pen.circle(*crossing.point, 5)


# The head: the cover, its corner, and the order it is laid in.

UNIT, VIEW = 3.6, (878, 900)                    # the cover's millimetres on the page, and the picture it stands in
TENTH = 36                                      # and ten times that


def cove():
    """The ground and the wall behind the book, one sheet."""
    bend, back, front, up = 14, -34, 60, 70

    def at(u, v):
        across, past = 240 * (u - 0.5), (up + bend * pi / 2 + front - back) * v - up
        if past < 0:
            return across, bend - past, back - bend
        around = min(pi / 2, past / bend)
        return across, bend * (1 - sin(around)), back - bend * cos(around) + max(0, past - bend * pi / 2)
    return parametric(at, width_segments=2, height_segments=120, material=material("#8d877d", roughness=0.8, specular=0.2))


CORNER = 4, 4, 17.25, 17.25                      # the parts shown again ten times as large: from where, how wide and how high
END = 17.4, 0.5 * cover.HIGH - 12, 17.25, 7.4


def outlined(window: tuple[float, float, float, float], z: float) -> list:
    """Four hairs round a part of the cover, to say where it was taken from."""
    left, top, wide, high = (length / 10 for length in window)
    x, y = left + wide / 2 - cover.WIDE / 20, cover.HIGH / 20 - top - high / 2
    pale, hair = material(PALE, unlit=True), 0.035
    return [*(plane(wide, hair, position=(x, y + side * high / 2, z), material=pale) for side in (-1, 1)),
            *(plane(hair, high, position=(x + side * wide / 2, y, z), material=pale) for side in (-1, 1))]


def book():
    """Two boards, a back and the paper between them. Units are centimetres."""
    wide, high, thick = cover.WIDE / 10, cover.HIGH / 10, cover.THICK / 10
    leather, paper = material("#42201a", roughness=0.55), material("#e6dcc4", roughness=0.9)
    eased, inside = 0.1, (1, 1, cover.WIDE - 2, cover.HIGH - 2)
    return group(
        plane(wide - 2 * eased, high - 2 * eased, position=(0, 0, thick / 2 + 0.002), material=cover.leathered(inside, UNIT, 3.4)),
        cuboid(wide, high, thick, radius=eased, material=leather),
        cuboid(wide - 0.5, high - 0.6, 2.4, position=(-0.1, 0, -1.3), material=paper),
        cuboid(wide, high, thick, radius=eased, position=(0, 0, -2.6), material=leather),
        cuboid(0.35, high, 2.9, radius=0.15, position=(0.05 - wide / 2, 0, -1.3), material=leather),
        *(edge for window in (CORNER, END) for edge in outlined(window, thick / 2 + 0.02)),
        position=(0, high / 2 + 0.12, 0), rotation=(radians(-3), radians(-20), 0))


def standing(turn):
    far, (wide, high) = 64, VIEW
    return kit.studio(book(), cove(), camera((0, 12.4, far), (0.2, 11.2, 0), fov=2 * atan(high / UNIT / 20 / far)),
                      reach=11, target=(0, 11, 0), turn=turn, ground="#8d877d", samples=4, width=wide, height=high)


def closer(window: tuple[float, float, float, float], turn, *marks):
    """A part of the cover ten times as large, square on, with its measures laid over it in millimetres."""
    left, top, wide, high = window
    size = wide * TENTH, high * TENTH
    far = 300
    return box(
        kit.studio(plane(wide, high, material=cover.leathered(window, TENTH, 1.6)), camera((0, 0, far), fov=2 * atan(high / 2 / far)),
                   reach=11, turn=turn, samples=4, width=size[0], height=size[1]),
        plot(*marks, origin=(-left * TENTH, -top * TENTH), unit=TENTH, position="absolute", inset=0, color=PALE, font_size=11.5),
        position="relative", width=size[0], height=size[1], overflow="hidden")


def roll_ends() -> tuple[float, float]:
    """How long the roll's repeat came to be on a long side of the cover, and on a short one."""
    long, short = cover.HIGH - 2 * cover.ROLL_AT, cover.WIDE - 2 * cover.ROLL_AT
    return fitted(long, cover.ROLL_EVERY), fitted(short, cover.ROLL_EVERY)


def corner_of(turn):
    french, roll, double = cover.FRENCH_AT, cover.ROLL_AT, cover.DOUBLE_AT
    _, short = roll_ends()
    return closer(CORNER, turn,
                  dimension(None, (5.5, 5.5), (french + 1.4, french + 1.4)),
                  label(f"a mitre, {degrees(pi / 4):.0f}°", 5.9, 5.3, text_align="left"),
                  dimension(None, (french, 20.2), (double, 20.2)),
                  label(f"{double - french:.1f} apart", double + 1.2, 20.2, text_align="left"),
                  dimension(None, (roll, 10.15), (roll + short / 2, 10.15)),
                  label(f"half a repeat, {short / 2:.2f}", roll + short / 2 + 0.3, 10.15, text_align="left"),
                  label("the seam", roll + 2.0, roll + 0.35, text_align="left"))


def end_of(turn):
    middle, y = cover.STRAP_AT, 0.5 * cover.HIGH - 7.4
    half = cover.STRAP / 2
    return closer(END, turn,
                  dimension(f"a strap of {cover.STRAP}", (middle - half, y - 3.5), (middle + half, y - 3.5), offset=0),
                  label("its two lines stop", middle + 2.1, y - 2.4, text_align="left"))


STEP_NAMES = [("Marked", "The plan, scored through paper."), ("Blind", "The hot fillet alone."), ("Gilt", "Leaf, and the fillet again."),
              ("Strapped", "The lower line stops."), ("Rolled", "Fitted from corner to corner."), ("Finished", "Leaves, dots, letters.")]


def step_of(place: int):
    """The cover as it stands after a step, that step in red."""
    name, said = STEP_NAMES[place]

    def draw(pen: Graphics):
        pen.scale(pen.width / cover.WIDE)
        pen.no_stroke()
        pen.fill("#ffffff")
        pen.rect(0, 0, cover.WIDE, cover.HIGH)
        for each in range(1 if place else 0, place + 1):
            ink = RED if each == place else INK
            with pen.state():
                cover.STEPS[each](pen, cover.Inks(None, ink, ink, "#ffffff"))
    return kit.figure(canvas(draw, aspect_ratio=cover.WIDE / cover.HIGH), index=place + 1, label=name, caption=said)


def gold_line() -> float:
    """How many metres of gold line are on the cover, letters and leaves aside."""
    around = lambda inset: 2 * (cover.WIDE + cover.HIGH - 4 * inset)
    stopped = 4 * len(cover.CROSSINGS) * cover.STRAP
    return (3 * around(cover.FRENCH_AT) + 2 * around(cover.DOUBLE_AT) + 2 * sum(strand.length() for strand in cover.STRANDS) - stopped / 2
            + moved(cover.frame(cover.ROLL_AT), wave(1.25, cover.ROLL_EVERY)).length()) / 1000


# 1, 2. What a stroke is.

PROFILE = [Line(5, CUT), Line(9), Line(15, CUT), Line(18)]


def wheel(pen: Graphics, stroke, across: float, foot: float, unit: float, deep: float, high: float, ink=INK):
    """The edge of a brass wheel, cut through: its lands stand down to the leather, and it is hatched as a section is."""
    outline = [(across - 11 * unit, foot - high)]
    x = -11.0
    outline.append((across + x * unit, foot - deep))
    for start, end, _ in lands(stroke):
        left, right = across + start * unit, across + end * unit
        outline += [(left, foot - deep), (left, foot), (right, foot), (right, foot - deep)]
    outline += [(across + 11 * unit, foot - deep), (across + 11 * unit, foot - high)]
    section = Path.polygon(outline)
    pen.no_stroke()
    pen.fill(PALE)
    pen.path(section)
    pen.no_fill()
    pen.stroke(ink)
    pen.stroke_width(0.7)
    pen.path(brush.hatch(section, 6, angle="-45deg"))
    pen.stroke_width(1.6)
    pen.path(section)


def pressed(pen: Graphics):
    """A brass fillet on leather: only the lands touch, sink and leave their leaf. The groove leaves the grain as it was."""
    unit, across, ground = 17, pen.width / 2, 118
    leather = [(0, ground)]
    for start, end, _ in lands(PROFILE):
        leather += [(across + start * unit - 3, ground), (across + start * unit, ground + 13), (across + end * unit, ground + 13),
                    (across + end * unit + 3, ground)]
    leather += [(pen.width, ground), (pen.width, 190), (0, 190)]
    skin = Path.polygon(leather)
    pen.no_stroke()
    pen.fill(HAIR)
    pen.path(skin)
    pen.no_fill()
    pen.stroke(ASH)
    pen.stroke_width(1)
    pen.stroke_dasharray((2, 5))
    pen.path(brush.hatch(skin, 8, angle="8deg"))
    pen.stroke_dasharray(None)
    wheel(pen, PROFILE, across, ground + 10, unit, 38, 104)
    pen.stroke(RED)
    pen.stroke_width(4)
    pen.stroke_linecap("butt")
    pen.lines([(across + start * unit, ground + 13, across + end * unit, ground + 13) for start, end, _ in lands(PROFILE)])
    pen.no_stroke()
    pen.fill(HAIR)
    pen.rect(across - 10.6 * unit, ground + 21, 21.2 * unit, 18)
    pen.rect(0, 170, 52, 16)
    pen.text_style(kit.SANS, 11.5, font_weight=600)
    pen.text_align("center")
    pen.fill(INK)
    for x, y, said in ((across, 12, "a wheel of brass, cut through"), (across - 6 * unit, ground + 34, "a groove leaves the grain"),):
        pen.text(said, x, y)
    pen.fill(RED)
    pen.text("a land leaves gold", across + 3.4 * unit, ground + 34)
    pen.fill(ASH)
    pen.text_align("left")
    pen.text("leather", 8, 182)


def cut_by_cut():
    """The same fillet as it is made, from the last layer of the list to the first."""
    def stood(count):
        stroke = PROFILE[-count:]

        def draw(pen: Graphics):
            wheel(pen, stroke, 66, pen.height - 3, 5.4, 11, 30)
            lay(pen, Path.line(150, pen.height / 2, pen.width, pen.height / 2), stroke)
        return canvas(draw, height=38)
    words = ["Line(5, CUT)", "Line(9)", "Line(15, CUT)", "Line(18)"]
    said = ["the brass", "planed out", "one line left in", "and that planed"]
    return kit.table([(kit.tag(4 - count + 1, ""), box(code_of(words[-count])), box(text(said[count - 1], classes="caption")), stood(count),
                       box(text(f"{sum(end - start for start, end, _ in lands(PROFILE[-count:])):g}"))) for count in (1, 2, 3, 4)],
                     heads=("", "in the list", "", "its edge, and its line", "gold"), left=[1, 2, 3],
                     grid_template_columns="26px 108px 112px 1fr 40px", stylesheet=rows(44))


PARTS = [
    (lambda: Marks(LEAF, 26), "arrange.on_path answers the places, and the pen draws at each"),
    (lambda: Line(1.6, RED, across=wave(8, 52)), "paths.displace moves the line, and the pen strokes it"),
    (lambda: [Line(3, CUT), Band((3, 30, 3), ROSE)], "brush.ribbon is the area, and a line is taken out of it"),
]


LARGER = 1.75                                   # than told, on the rack


def one_after_another(time):
    """The three kinds in one stroke, the undermost laid first and each along the line, and then left to stand."""
    stroke = [layer for call, _ in PARTS for layer in layered(call())]
    made = computed(lambda: min(1, (time() + 4) % 9 / 5))
    return lambda pen: lay(pen, serpent(pen.width, pen.height), stroke, made())


def rack():
    """Every fillet, seen end on and as the line it leaves, over its call."""
    def close(call):
        def draw(pen: Graphics):
            pen.scale(LARGER)
            stroke, wide, middle = call(), pen.width / LARGER, pen.height / LARGER / 2
            pen.no_stroke()
            pen.fill(ASH)
            edge = [(0, middle - 11), (3, middle - 11)]
            for start, end, _ in lands(stroke):
                edge += [(3, middle + start), (9, middle + start), (9, middle + end), (3, middle + end)]
            pen.polygon([*edge, (3, middle + 11), (0, middle + 11)])
            lay(pen, Path.line(18, middle, wide - 6, middle), stroke)
        return canvas(draw, width=164, height=40)

    half = (len(FILLETS) + 1) // 2
    return kit.comparison(*(kit.table(
        [(kit.tag(start + place + 1, ""), close(call), box(text(name, classes="label"), code(call), gap=2, justify_content="center"),
          box(text(f"{breadth(call()):g}"))) for place, (name, call) in enumerate(FILLETS[start:start + half])],
        heads=("", "end on, and laid", "its layers, the first on top", "broad"), left=[1, 2],
        grid_template_columns="26px 168px minmax(0px, 1fr) 30px", stylesheet=rows(70)) for start in (0, half)))


# 3. Any stroke on any line.

def crossing():
    size = 158, 104
    head = [text("", classes="fine")] + [text(name, classes="label") for name, _ in LINES]
    cells = []
    for name, call in STROKES:
        cells.append(box(text(name, classes="label"), code(call), gap=4, justify_content="center"))
        for _, outline in LINES:
            line, stroke = outline(*size), call()
            said = counted(outline, *size, call)
            if outline is switchback:
                said = f"bends {tightest(line):.0f}, reaches {breadth(stroke) / 2:.0f}"
            over = folded if outline is switchback else None
            cells.append(box(laid(outline, call, over, height=size[1]), fine(said, text_align="center"), gap=1))
    return box(*head, *cells, display="grid", grid_template_columns=f"1fr repeat({len(LINES)}, {size[0]}px)", column_gap=12, row_gap=10)


# 4. Making it come out.

ASKED = 24


def side_of(long, way: str):
    """One side of a cover, its two corners turned down, with a roll laid along it one way."""
    def draw(pen: Graphics):
        length, down = long(), 30
        left, right, top = 1, 1 + length, 18
        pen.no_fill()
        pen.stroke(HAIR)
        pen.stroke_width(1)
        pen.path(Path.polygon([(left, top + down), (left, top), (right, top), (right, top + down)], closed=False))
        piece = 14 if way == "corner" else 0
        step = ASKED if way == "asked" else fitted(length - 2 * piece, ASKED)
        count = int(length // ASKED) + 1 if way == "asked" else round((length - 2 * piece) / step)
        for place in range(count):
            start = left + piece + place * step
            over_it = start + step > right + 0.5
            # A layer keeps no placement of its own, so what is moved inside one is put back by the state round it.
            with pen.state(), pen.layer(clip=Path.rect(left - 1, 0, length + (30 if way == "asked" else 2), top + down)):
                pen.translate(start, top)
                pen.scale(step / ASKED, 1)
                lay(pen, Path.line(0, 0, ASKED, 0), [
                    Line(1.4, RED if over_it else INK, across=wave(4, ASKED)),
                    Marks(BUD.transformed((0.8, 0, 0, -0.8, 6, 0)), at=0, paint=RED if over_it else INK),
                    Marks(BUD.transformed((0.8, 0, 0, 0.8, 18, 0)), at=0, paint=RED if over_it else INK)])
        if piece:
            pen.no_fill()
            pen.stroke(INK)
            pen.stroke_width(1.5)
            for x in (left, right):
                pen.path(Path.polygon([(x - 9, top), (x, top - 9), (x + 9, top), (x, top + 9)]))
            pen.no_stroke()
            pen.fill(INK)
            pen.circle(left, top, 3)
            pen.circle(right, top, 3)
    return canvas(draw, height=48, overflow="visible")


RING = 47


def round_a_ring(way: str):
    """A roll that has to meet itself: as it was cut, and stretched."""
    def draw(pen: Graphics):
        line = Path.circle(0, 0, RING)
        pen.translate(pen.width / 2, pen.height / 2)
        if way == "fitted":
            lay(pen, line, [Marks(BUD, ASKED, paint=INK), Line(1.5, across=wave(4, ASKED))])
            return
        whole = line.length()
        cut = paths.displace(line, lambda distance: 4 * sin(tau * distance / ASKED), step=1)
        Line(1.5).lay(pen, cut)
        for distance in range(0, int(whole), ASKED):
            with pen.state():
                pen.apply(arrange.on_path(line, distance).transform)
                pen.no_stroke()
                pen.fill(RED if distance + ASKED > whole else INK)
                pen.path(BUD)
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(1.5)
        pen.circle(RING, 0, 13)
    return kit.well(draw, height=136)


def came_out():
    """A table of what was asked and what it came to, for each thing on the sheet that repeats."""
    long, short = cover.HIGH - 2 * cover.ROLL_AT, cover.WIDE - 2 * cover.ROLL_AT
    braided = weaving.braid_frame()
    braid_sides = [end - start for start, end in sides(braided)]
    rows = [("The cover's roll, a long side", cover.ROLL_EVERY, long), ("The same, a short side", cover.ROLL_EVERY, short),
            ("The rings above, a wave", ASKED, tau * RING), ("Dots round such a ring", 7.5, tau * RING), ("Links down a frame", 11.5, 80),
            ("The braid below, one side", weaving.BRAID_EVERY, braid_sides[0]), ("One side, one repeat", 24, 15)]
    return kit.table([(name, f"{asked:g}", f"{side:.1f}", max(1, round(side / asked)), f"{fitted(side, asked):.2f}",
                       f"{fitted(side, asked) / asked - 1:+.1%}") for name, asked, side in rows],
                     heads=("", "asked", "length", "whole", "came to", "stretched"), marked=len(rows) - 1,
                     grid_template_columns="1fr 48px 56px 48px 58px 66px")


def coming_out(time):
    long = computed(lambda: 400 + 170 * sin(tau * time() / 14 - 0.9))
    stretch = lambda length: 100 * (fitted(length, ASKED) / ASKED - 1)
    return [
        kit.numeral(computed(lambda: f"{long():.0f}"), "long", minor=True,
                    caption=f"A side of a cover, and a roll that repeats every {ASKED}."),
        *(kit.figure(side_of(long, way), caption=said, gap=2) for way, said in (
            ("asked", computed(lambda: f"As it was cut. {long() % ASKED:.0f} of the last repeat lie on the side, "
                                       "and the rest hangs over.")),
            ("fitted", computed(lambda: f"Stretched. {round(long() / ASKED)} of {fitted(long(), ASKED):.2f} each, "
                                        "and both corners are alike.")),
            ("corner", computed(lambda: f"Stopped short of a piece in each corner: {round((long() - 28) / ASKED)} "
                                        f"of {fitted(long() - 28, ASKED):.2f}.")))),
        kit.figure(kit.chart(stretch, x=(24, 580), y=(-34, 52), at=long, marked=True,
                             x_ticks=[24, 120, 240, 360, 480, 580], y_ticks=(-25, 0, 25, 50), y_tick_format="+d", height=150),
                   label="How far a repeat is stretched, in per cent, by how long the side is",
                   caption="Worst half way between two whole numbers, and less with every repeat there is to share it."),
        kit.comparison(
            kit.figure(round_a_ring("asked"), caption=f"Round a ring of {RING}, as it was cut: the last meets the first half way."),
            kit.figure(round_a_ring("fitted"),
                       caption=f"{round(tau * RING / ASKED)} of {fitted(tau * RING, ASKED):.2f}. No one can say where it starts.")),
        came_out(),
    ]


# 5. The corner by itself.

PIECE = LOZENGE.transformed((1.9, 0, 0, 1.9, 0, 0))
WAYS = [
    ("All the way round", lambda: Line(1.8)),
    ("At the turns", lambda: Line(1.8, RED, over=near_corners(24))),
    ("Between them", lambda: Line(1.8, over=clear_of_corners(24))),
    ("Thickened, with a rule", lambda: [Line(5, RED, over=near_corners(24)), Line(1.6), Line(0.8, across=-8)]),
    ("A piece of its own", lambda: [Marks(PIECE, at="corners", paint=RED), Marks(SIDE, 11, clear=13)]),
]


def unrolled(outline: Path, call):
    """The way round laid out straight from the first corner, and what of it the layer that keeps to its own stretches draws."""
    whole = outline.length()
    layer = next((each for each in layered(call()) if getattr(each, "over", None) or getattr(each, "at", None)), layered(call())[0])
    runs = layer.over(outline) if getattr(layer, "over", None) else \
        [(corner.distance - 7, corner.distance + 7) for corner in paths.corners(outline)] if isinstance(layer, Marks) else [(0, whole)]

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(HAIR)
        pen.rect(0, 0, pen.width, 6)
        pen.fill(layer.paint)
        for start, end in runs:
            for again in (0, whole):
                a, b = max(0, start + again), min(whole, end + again)
                if a < b:
                    pen.rect(pen.width * a / whole, 0, pen.width * (b - a) / whole, 6)
    drawn = sum(end - start for start, end in runs)
    return box(canvas(draw, height=6), fine(f"{drawn:.0f} of {whole:.0f}, {drawn / whole:.0%}"), gap=3)


def one_way(name: str, call):
    size = 160, 112
    return kit.figure(laid(frame(), call, height=size[1]), unrolled(frame()(*size), call), code(call), label=name)


TURNED = [
    ("Out of the corner", lambda width, height: Path.polygon([(48, 30), (width + 90, 30), (width + 90, height + 90), (48, height + 90)]),
     lambda: [Marks(CHEVRON, at="corners", paint=RED, outline=1.8, bisects=True), Marks(SIDE, 12, clear=14)]),
    ("On along the side", lambda width, height: Path.polygon([(48, 30), (width + 90, 30), (width + 90, height + 90), (48, height + 90)]),
     lambda: [Marks(CHEVRON, at="corners", paint=RED, outline=1.8), Marks(SIDE, 12, clear=14)]),
    ("Two to a corner that is cut",
     lambda width, height: shapes.xywh(38, 18, width + 90, height + 90, corner_radius=32, corner_shape="bevel"),
     lambda: [Marks(SQUARE, at="corners", paint=RED, outline=1.3, bisects=True), Marks(SIDE, 12, clear=11)]),
]


def turned(name: str, outline, call):
    """One corner of a frame, twice as large, which goes on past its room."""
    def draw(pen: Graphics):
        with pen.layer(clip=Path.rect(0, 0, pen.width, pen.height)):
            pen.scale(2)
            lay(pen, outline(pen.width / 2, pen.height / 2), call())
    return kit.figure(kit.well(canvas(draw, height=164), padding=0, place="stretch"), code(call), label=name)


LEAST = 30
OUTLINES = [
    ("16 sides", lambda x, y, size: shapes.regular_polygon(16, radius=size, x=x, y=y)),
    ("10 sides", lambda x, y, size: shapes.regular_polygon(10, radius=size, x=x, y=y)),
    ("6 sides", lambda x, y, size: shapes.regular_polygon(6, radius=size, x=x, y=y)),
    ("4 sides", lambda x, y, size: shapes.xywh(x - size, y - size, 2 * size, 2 * size)),
    ("Rounded", lambda x, y, size: shapes.xywh(x - size, y - size, 2 * size, 2 * size, corner_radius=22)),
    ("A hairpin", lambda x, y, size: Path.from_svg(f"M{x - size} {y - 17}H{x + size - 17}a17 17 0 0 1 0 34H{x - size}")),
    ("A circle", lambda x, y, size: Path.circle(x, y, size)),
]


def what_counts(name: str, outline):
    line = outline(56, 50, 42)
    found, all_of_them = paths.corners(line), paths.corners(line, threshold_angle=0)
    turn = "in a curve" if name in ("Rounded", "A circle", "A hairpin") else f"turns {degrees(abs(all_of_them[0].turn)):.3g}°"

    def draw(pen: Graphics):
        Line(1, ASH).lay(pen, line)
        if found:
            lay(pen, line, Line(3.6, RED, over=near_corners(8)))
    return box(canvas(draw, height=100), text(name, classes="label"),
               fine(f"{turn}, {len(found) or 'no'} corner{'s' * (len(found) != 1)}"), gap=2)


REACHES = 3, 8, 18, 28, 58
PLAQUE = shapes.xywh(7, 7, 134, 134, corner_radius=12, corner_shape="bevel")


def share(reach: float) -> float:
    """How much of the way round the plaque is within reach of a corner."""
    return sum(end - start for start, end in paths.around_corners(PLAQUE, reach)) / PLAQUE.length()


def reached(reach: float):
    def draw(pen: Graphics):
        pen.scale(pen.width / 148)
        Line(1, HAIR).lay(pen, PLAQUE)
        lay(pen, PLAQUE, Line(4, over=near_corners(reach)))
    return box(canvas(draw, aspect_ratio=1), text(f"{reach}", classes="label"), fine(f"{share(reach):.0%}"), gap=2)


def corners():
    first, second, third, *_ = paths.corners(PLAQUE)
    cut, side = second.distance - first.distance, third.distance - second.distance
    return [
        kit.comparison(one_way(*way) for way in WAYS),
        kit.section("The piece in it, and which way it faces", kit.comparison(turned(*each) for each in TURNED), minor=True,
                    note="Half of the turn past the way in, or all of it. One word tells the first from the second."),
        kit.section("What counts as a corner", kit.comparison([what_counts(*each) for each in OUTLINES], gap=10),
                    box(box(position="absolute", left=f"{100 * LEAST / 90:.3f}%", right=0, top=-6, height=6, background=ROSE),
                        kit.timeline([(angle / 90, name) for angle, name in (
                            (0, "0°"), (22.5, "22.5°"), (LEAST, f"over {LEAST}°"), (36, "36°"), (45, "45°"), (60, "60°"), (90, "90°"))],
                                     at=LEAST / 90),
                        position="relative", margin_top=8), minor=True,
                    note="A turn of more than 30° at a point, or one curve between two straight lines. A hairpin of two curves is none."),
        kit.section("How far it reaches", box(
            kit.chart(share, x=(0, 70), y=(0, 1), y_ticks=(0, 0.5, 1), y_tick_format=".0%", height=132, flex_grow=1, at=18, marked=True,
                      x_ticks={cut / 2: f"{cut / 2:.1f}", 18: "18", side / 2: f"{side / 2:.1f}"}),
            *(box(reached(reach), width=88, flex_shrink=0) for reach in REACHES), flex_direction="row", gap=14, align_items="flex-start"),
            minor=True, note=f"At {cut / 2:.1f} the two stretches over a cut meet, and at {side / 2:.1f} those along a side."),
    ]


# 6. Who goes over whom.

def straps(strands, breadth_over: float, how, marks: bool = True, ringed=None, axis: bool = False, unit: float = 1):
    """Straps woven by a rule, with a red dot wherever a strand goes over or under twice running."""
    crossed = paths.crossings(*strands, width=breadth_over, rule=how)
    broken = weaving.breaks(strands, crossed)

    def draw(pen: Graphics):
        pen.translate((pen.width - unit * weaving.WIDE) / 2, (pen.height - unit * weaving.HIGH) / 2)
        pen.scale(unit)
        if axis:
            Line(0.8, ASH, dash=(5, 3, 1, 3)).lay(pen, Path.line(weaving.X, -6, weaving.X, weaving.HIGH + 6))
        pen.stroke_linejoin("miter")
        paths.weave(pen, strands, [(PALE, breadth_over - 3), (INK, breadth_over)], rule=how)
        pen.no_stroke()
        pen.fill(RED)
        for x, y in broken if marks else ():
            pen.circle(x, y, 2.7)
        if ringed is not None:
            pen.no_fill()
            pen.stroke(RED)
            pen.stroke_width(1.5)
            pen.circle(*crossed[ringed].point, breadth_over)
    return draw, len(crossed), len(broken)


def told(count: int, broken: int) -> str:
    return f"{count} crossings, {broken or 'no'} break{'s' * (broken != 1)}"


def rules():
    cells = [text("", classes="fine")] + [box(text(name, classes="label"), fine(said), gap=2) for name, said, _ in weaving.RULES]
    for subject in weaving.SUBJECTS:
        count = len(subject.strands)
        cells.append(box(text(subject.name, classes="label"), fine(f"{count} strand{'s' * (count > 1)}, {subject.said}"), gap=2, justify_content="center"))
        for name, _, make in weaving.RULES:
            how = make(subject.strands)
            if how is None:
                cells.append(box(fine("A line has no pair with itself, so this rule cannot be said of it.", text_align="center"),
                                 classes="well", padding=30, height=weaving.HIGH + 8))
                continue
            draw, count, broken = straps(subject.strands, subject.breadth, how, ringed=weaving.PINNED if "but for one" in name else None,
                                         axis="own" in name)
            cells.append(box(kit.well(draw, height=weaving.HIGH + 8), fine(told(count, broken)), gap=3))
    return box(*cells, display="grid", grid_template_columns="112px repeat(5, minmax(0px, 1fr))", column_gap=10, row_gap=12)


def has_to_break():
    """Three weaves at one size: one that alternates, one that cannot, and one that is made not to."""
    x, y = weaving.X, weaving.Y
    star = Path.polygon([weaving.around(80, 2 * point / 7, y + 4) for point in range(7)])
    corners_of = [weaving.around(84, share, y + 22) for share in (0, 1 / 3, 2 / 3)]
    triangle = [Path.line(ax - 0.12 * (bx - ax), ay - 0.12 * (by - ay), bx + 0.12 * (bx - ax), by + 0.12 * (by - ay))
                for (ax, ay), (bx, by) in zip(corners_of, corners_of[1:] + corners_of[:1])]
    loose = Path.line(x - 8, y + 34, x + 78, y - 22)
    mirrored = weaving.RULES[-1][2]([])
    panel = [shapes.xywh(x - 52, 28, 104, weaving.HIGH - 56), Path.polygon([(x, 4), (x + 78, y), (x, weaving.HIGH - 4), (x - 78, y)])]
    for strands, how, name, said, axis in (
            ([star], paths.alternate, "It need not",
             "A closed line on a flat ground always comes out, however odd the number of its crossings. "
             "So do seven chords, and three rings.", False),
            ([*triangle, loose], paths.alternate, "It must, for a loose end",
             "Three straps alternate. A fourth that ends inside the cell they close goes out through one side only, "
             "and has nothing to answer it.", False),
            (panel, mirrored, "It must, for a mirror",
             "A cover whose left is to mirror its right. A strap that comes to the upright through the middle "
             "meets itself there, over and over again.", True)):
        draw, count, broken = straps(strands, 11, how, axis=axis, unit=1.6)
        yield kit.figure(headed(name, told(count, broken)), kit.well(draw, height=300), caption=said)


WOVEN = [
    ("Two lines, and the ground between", lambda: [Line(9, CUT), Line(12)]),
    ("Dashes in a case, in step", lambda: [Line(4, RED, dash=(9, 6)), Line(9, CUT), Line(12)]),
    ("Fanfare: two and one", lambda: [Line(1.3, across=6), Line(1.3, across=3), Line(1.3, across=-6)]),
    ("A chain", lambda: Marks(LINK, 11, outline=1.4)),
    ("Leaves on a stem that swings", lambda: [Marks(LEAF, 16, clear=1, paint=RED), Line(1.4, across=wave(2.6, 16))]),
]


def any_woven():
    subject = [shapes.trochoid(5, 2, 4.4, radius=88, x=weaving.X, y=weaving.Y + 4)]
    for name, call in WOVEN:
        def draw(pen: Graphics, call=call):
            pen.translate((pen.width - weaving.WIDE) / 2, 7)
            woven(pen, subject, call(), gap=1.5)
        yield kit.figure(kit.well(draw, height=196), code(call), label=name)
    for out, name in ((22, "A point well clear of the frame"), (9, "A point too near it")):
        x, y = weaving.X, weaving.Y
        point = 52 + out
        panel = [shapes.xywh(x - 52, y - 52, 104, 104),
                 Path.polygon([(x, y - point), (x + point, y), (x, y + point), (x - point, y)])]
        draw, *_ = straps(panel, 14, paths.alternate)
        yield kit.figure(kit.well(draw, height=196), fine(
            "Every crossing lies two straps from the nearest corner, and is clean." if out > 20 else
            "Its two crossings lie less than a strap from the point, and what is on top is cut short. Leave room."), label=name)


# 7. Filled with lines.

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


def placed(shape: Path, x: float = 100, y: float = 100, size: float = 88) -> Path:
    return shape.transformed((size, 0, 0, size, x, y))


LEAF_TOOL = cover.leaf_tool(150)[0].transformed((1, 0, 0, 1, 100, 164))
ACORN = Path.from_svg("M0 1C-0.62 0.62 -0.72 0.1 -0.6 -0.16H0.6C0.72 0.1 0.62 0.62 0 1Z").transformed((90, 0, 0, 90, 100, 96))
CUP = Path.from_svg("M-0.74 -0.16C-0.72 -0.72 -0.3 -0.8 0 -0.82C0.3 -0.8 0.72 -0.72 0.74 -0.16Z").transformed((90, 0, 0, 90, 100, 90))
ROSETTE = placed(shapes.rounded(shapes.star(12, inner_radius=0.84), 0.1))
CARTOUCHE = shapes.xywh(8, 34, 184, 132, corner_radius=34, corner_shape="scoop")
PEARL = Path.circle(100, 100, 86)
DIAMOND = shapes.rounded(Path.polygon([(100, 6), (194, 100), (100, 194), (6, 100)]), 14)

FIELDS = [
    ("An azured leaf", [LEAF_TOOL], "lines", INK, lambda: [brush.hatch(LEAF_TOOL, 6, angle="90deg")]),
    ("An acorn, its cup crossed", [ACORN, CUP], "lines", INK,
     lambda: [brush.hatch(ACORN, 7, angle="0deg"), *(brush.hatch(CUP, 7, angle=angle) for angle in ("45deg", "-45deg"))]),
    ("A rosette of rays", [ROSETTE], "lines", INK, lambda: [shapes.ticks(96, inner_radius=0.2, radius=100, x=100, y=100)]),
    ("A cartouche, its edge again", [CARTOUCHE], "lines", RED, lambda: [paths.offset(CARTOUCHE, -7.5 * step) for step in range(1, 9)]),
    ("A pearl, by dots alone", [PEARL], "dots", INK, lambda: [halftone(PEARL, 10, (0.6, 3.6))]),
    ("A lozenge, hatched two ways", [DIAMOND], "lines", ASH,
     lambda: [brush.hatch(paths.intersect(DIAMOND, half), 6, angle=angle) for half, angle in (
         (Path.rect(0, 0, 100, 200), "-45deg"), (Path.rect(100, 0, 100, 200), "45deg"))]),
]


def filled(name, regions, counted_in, paint, call):
    parts = call()
    lines = [each for path in parts for each in path.subpaths()]

    def draw(pen: Graphics):
        pen.translate(pen.width / 2, pen.height / 2)
        pen.scale(1.2)
        pen.translate(-100, -100)
        with pen.layer(clip=paths.union(*regions)):
            pen.fill(paint) if counted_in == "dots" else pen.no_fill()
            pen.no_stroke() if counted_in == "dots" else pen.stroke(paint)
            pen.stroke_width(1.3)
            for part in parts:
                pen.path(part)
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(2)
        for region in regions:
            pen.path(region)
    return kit.figure(headed(name, f"{len(lines)} {counted_in}"), kit.well(draw, height=270, padding=12), code(call))


# 8. An element's own line.

def close_up(align: str, lies: str):
    """The corner of a box with a stroke of 28 on it, and in red the outline it lies on."""
    corner = {"position": "absolute", "left": 62, "top": 58, "width": 400, "height": 400, "border_radius": 40}
    return kit.figure(
        kit.well(box(stroke=INK, stroke_width=28, stroke_align=align, **corner), box(stroke=RED, stroke_width=1.5, **corner),
                 kit.numeral(lies, minor=True, position="absolute", right=14, bottom=10), height=196, position="relative"),
        label=align.capitalize(), code=f'stroke_align="{align}"')


def told_line(call) -> str:
    # A line may break after the name of a gradient, which is longer than the column with what follows it.
    return " ".join(kit.source(call).split()).removeprefix("dict(").removesuffix(")").replace("gradient(", "gradient(\u200b")


def thing(name, form, call, marked):
    return kit.figure(
        kit.well(form(call()), height=112),
        kit.listing(told_line(call), marked=marked, white_space="pre-wrap", font_size=9.5, line_height=1.3), label=name)


def scanned(along):
    """A ring that draws itself, with the share it has come to in it and a dot where its pen stands."""
    reading = computed(lambda: f"{along():.0%}")
    call = lambda: dict(stroke=computed(lambda: [Stroke(RED, 6, end=along()), Stroke(HAIR, 6)]))
    ring_of = things.upload(call(), reading)
    pen_at = computed(lambda: 35 * sin(tau * along())), computed(lambda: -35 * cos(tau * along()))
    dot = box(position="absolute", left="50%", top="50%", width=12, height=12, margin=(-6, 0, 0, -6), border_radius=6, background=INK,
              translate_x=pen_at[0], translate_y=pen_at[1])
    return kit.figure(kit.well(box(ring_of, dot, position="relative"), height=112),
                      kit.listing(told_line(call), marked="end", white_space="pre-wrap", font_size=9.5, line_height=1.3),
                      label="A scan on its way")


def own_line(time):
    along = computed(lambda: (time() / 6) % 1)
    tail = computed(lambda: (time() / 5) % 1)
    head, marched = computed(lambda: tail() + 0.25), computed(lambda: -18 * time())
    return [
        kit.comparison(close_up("inside", "28 in"), close_up("center", "14 and 14"), close_up("outside", "28 out")),
        kit.comparison([*(thing(*each) for each in things.STILL), scanned(along),
                        *(thing(*each) for each in things.moving(tail, head, marched))],
                       columns=5, row_gap=18, column_gap=14, padding_top=8),
    ]


# 9. By night.

def by_night(time):
    still, lit = night.sign(time)
    calls = [("A tube: its core, its colour, its halo", " ".join(kit.source(night.tube).split("return ")[1].split()))]
    routes = [(name, said, kit.source(call)) for name, said, _, call in night.ROUTES]
    return box(
        box(box(canvas(still, position="absolute", inset=0), canvas(lit, position="absolute", inset=0), position="relative",
                width=night.WIDE, height=night.HIGH, flex_shrink=0),
            canvas(night.night_map, width=night.WIDE, height=night.HIGH, flex_shrink=0), flex_direction="row"),
        box(*(box(text(name, classes="label"), text(call, classes="code"), gap=4, flex="1.6 1 0") for name, call in calls),
            *(box(text(f"{name}: {said}", classes="label"), text(call, classes="code"), gap=4, flex="1 1 0")
              for name, said, call in routes),
            box(text("The pond: reeds", classes="label"), text('brush.hatch(POND, 7, angle="-32deg")', classes="code"),
                text("The stream, from its mouth up", classes="label", margin_top=4),
                text("Band((16, 3))", classes="code"), gap=4, flex="1 1 0"),
            flex_direction="row", gap=18, padding=(14, 18, 18)),
        classes="night dark")


def rows(height: float) -> list:
    """What makes every row of a table so high, and sets what is in it at its middle."""
    return [rule(".cell", padding_top=0, padding_bottom=0, height=height, justify_content="center"),
            rule(".cell.heads", height=22, padding_top=0, line_height=1.2)]


SHEET = [
    kit.STYLESHEET,
    rule(".title", font_size=84),
    rule(".over", display="flex", flex_direction="row", align_items="baseline"),
    rule(".specimen", gap=5, min_width=0),
    rule(".code", font_size=9.5),
    rule(".label", font_size=12),
    rule(".fine", font_size=10.5, line_height=1.25, color=ASH, font_variant_numeric="tabular-nums"),
    rule(".night", background="#07080c"),
]


@sketch(size=(1600, 8010), pixel_ratio=2, capture_at=2.4)
def stroke_atlas():
    time = use_time()
    turn = computed(lambda: radians(SWAY * sin(tau * time() / LOOP)))
    broken = weaving.breaks(cover.STRANDS, cover.CROSSINGS)
    long, short = roll_ends()
    crossed = len(cover.CROSSINGS)
    return kit.stage(
        kit.columns(
            kit.section("One cover, tooled in nothing but strokes", standing(turn),
                        note="Three causes are drawn, once. Of them come the colour, the metal, the shine and the depth."),
            kit.section("Its corner, ten times as large", corner_of(turn), end_of(turn),
                        note="In millimetres. Where each was taken from is outlined on the cover."),
            spans=(7, 5)),
        kit.columns(
            kit.section("The order it was laid in", kit.comparison(step_of(place) for place in range(6)),
                        note="In red, what each step adds. No line is laid on another: where a strap goes under, its two lines stop."),
            kit.section("What was laid", kit.numeral(crossed, caption="crossings on the cover"),
                        kit.table([("Straps", len(cover.STRANDS)), ("Line ends stopped, four to a crossing", 4 * crossed),
                                   ("Straps over or under twice running", len(broken)),
                                   ("Repeats of the roll, a long side", round((cover.HIGH - 2 * cover.ROLL_AT) / long)),
                                   ("A short side", round((cover.WIDE - 2 * cover.ROLL_AT) / short)),
                                   ("Dots", len(cover.SEEDS)), ("Gold line, in metres", f"{gold_line():.1f}")])),
            spans=(9, 3)),
        kit.columns(
            kit.section("What a stroke is", canvas(pressed, height=192), cut_by_cut(),
                        canvas(one_after_another(time), height=112),
                        [kit.figure(laid(serpent, call, height=52), box(code(call), text(said, classes="caption"), gap=2))
                         for call, said in PARTS],
                        index=1, note="A list of layers, the first on top. One kind takes away."),
            kit.section("A rack of fillets", rack(), index=2,
                        note="A profile, seen end on, and the line it leaves. Drawn larger than told."),
            spans=(5, 7)),
        kit.section("Any stroke on any line", crossing(),
                    kit.comparison([specimen(name, serpent, call, counted(serpent, 236, 76, call), height=76) for name, call in BENT],
                                   columns=6, row_gap=16, padding_top=10),
                    index=3, note="Each row is one call, and each column one line. Under each, how many repeats and "
                                  "how long each came to be. A red ring is where the inner edge folds through itself."),
        kit.columns(
            kit.section("Making it come out", *coming_out(time), index=4, note="A side is never a whole number of repeats."),
            kit.section("The corner by itself", *corners(), index=5, note="One mitred frame, and what of its way round is drawn."),
            spans=(5, 7)),
        kit.columns(
            kit.section("Who goes over whom", rules(), index=6,
                        note="Each subject under each rule. A red dot: over twice running, or under twice."),
            kit.section("Where the turns have to break", *has_to_break(), note="And where they need not."),
            spans=(9, 3)),
        kit.section("Any stroke, woven", kit.comparison(any_woven(), gap=14), minor=True,
                    note="paths.weave takes paints and widths. The first five are woven by hand from paths.crossings, "
                         "each strand laid again in step."),
        kit.columns(
            kit.section("Filled with lines", kit.comparison([filled(*each) for each in FIELDS], columns=2, row_gap=18), index=7,
                        note="Six small tools, each a line said over and over and cut to a shape."),
            kit.section("An element's own line", *own_line(time), index=8,
                        note="A border takes room inside, an outline takes none, and a stroke lies on the edge."),
            spans=(5, 7)),
        kit.section("By night", by_night(time), index=9,
                    note="Strokes that are light are added to one another. On the map, any stroke woven with any other."),
        title="The stroke atlas", footer="Edit a call, and its caption, its breadth and its count follow.",
        subtitle="One cover, tooled in nothing but strokes, and then each thing a stroke can do.",
        stylesheet=SHEET)
