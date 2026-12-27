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
  stroke_atlas/repeating.py: ASKED, how long a repeat was asked to be. corners.py: what is drawn of a frame.
  stroke_atlas/weaving.py: SUBJECTS and RULES. A rule is a function of a crossing.
  stroke_atlas/things.py: what an element says of its own line, each on a thing it is for.
  stroke_atlas/night.py: the sign, and the lines of the map.
"""

from math import atan, cos, degrees, pi, radians, sin, tau

from sigil import Graphics, Path, brush, kit, paths, shapes, sketch, use_time
from sigil.elements import Stroke, box, canvas, rule, text
from sigil.kit import LightPanel
from sigil.plot import dimension, label, plot
from sigil.signals import computed
from sigil.world import camera, cuboid, group, material, parametric, plane
from stroke_atlas import corners, cover, night, repeating, things, weaving
from stroke_atlas.drawings import (BAR, BUD, DOT, HEAD, LEAF, LINK, LOZENGE, TICK, TIE, frame, knot, ring, serpent, spiral, straight,
                                   switchback)
from stroke_atlas.layers import (CUT, INK, RED, Band, Line, Marks, Nib, broad, graded, lands, lay, layered, moved, repeats, shaken,
                                 square, wave, zigzag)
from stroke_atlas.shown import bend_of, code, code_of, counted, fine, folded, headed, laid, specimen

PALE, HAIR, ROSE, ASH = kit.PALETTE.background, kit.PALETTE.rule, kit.PALETTE.rose, kit.PALETTE.ash
SWAY, LOOP = 15, 12                             # how far the light goes to either side of the cover, and the seconds of a round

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
    ("Dashes that dodge", lambda: [Line(2, across=4, dash=(8, 8)), Line(2, across=-4, dash=(8, 8), dash_offset=8)]),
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
    ("Roll of a wave", lambda: [Marks(BUD, 24, clear=4), Line(1.5, across=wave(4, 24, clear=4))]),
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


LINES = [("Straight", straight), ("Bent", serpent), ("Wound", spiral), ("Tighter than it is broad", switchback),
         ("Round a ring", ring), ("On a frame", frame()), ("On a cut frame", frame(corner_radius=22, corner_shape="bevel")),
         ("Over itself", knot)]


# The head: the cover, its corner, and the order it is laid in.

#: Gold is known by its glint, so what it has to mirror is narrow: one tall strip of light, and the dark at either side of it. The
#: strip stands where the cover, turned as it is, mirrors it from the camera. The key rakes, and is out of the cover's mirror.
LIGHTS = {"Glint": LightPanel("-40deg", "2deg", 6, 0.45, 7, "#fff3dc", 850),
          "Key": LightPanel("-80deg", "40deg", 5, 1, 1.4, "#fff6ea", 2600, shadows=True),
          "Rim": LightPanel("-128deg", "32deg", 6, 0.5, 4, "#ffffff", 700),
          "Fill": LightPanel("34deg", "24deg", 6, 4, 3, "#e9eeff", 170)}
TURNED = 20                                     # degrees the cover is turned from the camera, to its left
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
        plane(wide - 2 * eased, high - 2 * eased, position=(0, 0, thick / 2 + 0.002), material=cover.leathered(inside, UNIT, 3.4, deep=0.12)),
        cuboid(wide, high, thick, radius=eased, material=leather),
        cuboid(wide - 0.5, high - 0.6, 2.4, position=(-0.1, 0, -1.3), material=paper),
        cuboid(wide, high, thick, radius=eased, position=(0, 0, -2.6), material=leather),
        cuboid(0.35, high, 2.9, radius=0.15, position=(0.05 - wide / 2, 0, -1.3), material=leather),
        *(edge for window in (CORNER, END) for edge in outlined(window, thick / 2 + 0.02)),
        position=(0, high / 2 + 0.12, 0), rotation=(radians(-3), radians(-TURNED), 0))


def lit(turn) -> dict:
    """The lights turned so far about the cover, and a room round them that is darker than a studio's own, for gold to mirror."""
    return {"panels": LIGHTS, "reach": 11, "turn": turn,
            "environment": kit.studio_surroundings(LIGHTS, turn=turn, ground="#5c5750", ceiling="#0c0c0d", wall="#1d1c1c", diffuse=0.8)}


def standing(turn):
    far, (wide, high) = 64, VIEW
    return kit.studio(book(), cove(), camera((0, 12.4, far), (0.2, 11.2, 0), fov=2 * atan(high / UNIT / 20 / far)),
                      **lit(turn), target=(0, 11, 0), ground="#8d877d", samples=4, width=wide, height=high)


def closer(window: tuple[float, float, float, float], turn, *marks):
    """A part of the cover ten times as large, square on, with its measures laid over it in millimetres.

    It faces the camera, where the cover is turned from it, so the lights are
    turned to stand to its mirror as they do to the cover's.
    """
    left, top, wide, high = window
    size = wide * TENTH, high * TENTH
    far = 300
    return box(
        kit.studio(plane(wide, high, material=cover.leathered(window, TENTH, 1.6)), camera((0, 0, far), fov=2 * atan(high / 2 / far)),
                   **lit(computed(lambda: turn() + radians(2 * TURNED))), samples=4, width=size[0], height=size[1]),
        plot(*marks, origin=(-left * TENTH, -top * TENTH), unit=TENTH, position="absolute", inset=0, color=PALE, font_size=11.5),
        position="relative", width=size[0], height=size[1], overflow="hidden")


def corner_of(turn):
    french, roll, double = cover.FRENCH_AT, cover.ROLL_AT, cover.DOUBLE_AT
    _, long = repeats(cover.roll(INK), cover.ROLLED[0])
    first, piece = roll + cover.ROLL_CLEAR, 1.7 + 0.24
    dark = {"background": "#1c0e0acc", "padding": (2, 5)}
    return closer(CORNER, turn,
                  dimension(None, (5.5, 5.5), (french + 1.4, french + 1.4)),
                  label(f"a mitre, {degrees(pi / 4):.0f}°", 5.9, 5.3, text_align="left", **dark),
                  dimension(None, (french, 20.4), (double, 20.4)),
                  label(f"{double - french:.1f} apart", (french + double) / 2, 20.4, **dark),
                  dimension(None, (first, 17.6), (first + long / 2, 17.6)),
                  label(f"half a repeat, {long / 2:.2f}", first + long / 4, 17.6, **dark),
                  dimension(None, (roll + piece, roll + 0.7), (first, roll + 0.7)),
                  label("the seam", roll + piece - 0.1, roll + 1.5, text_align="left", **dark))


def end_of(turn):
    middle, y = cover.STRAP_AT, 0.5 * cover.HIGH - 7.4
    half = cover.STRAP / 2
    dark = {"background": "#1c0e0acc", "padding": (2, 5)}
    return closer(END, turn,
                  dimension(None, (middle - half, y - 3.7), (middle + half, y - 3.7)),
                  label(f"a strap of {cover.STRAP}", middle, y - 3.0, **dark),
                  label("its two lines stop", middle + 2.1, y - 2.0, text_align="left", **dark))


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
            + sum(moved(side, wave(cover.ROLL_SWING, cover.ROLL_EVERY)).length() for side in cover.ROLLED)) / 1000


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
    (lambda: Marks(LEAF, 18), "arrange.on_path answers the places, and the pen draws at each"),
    (lambda: Line(1.6, RED, across=wave(6, 26)), "paths.displace moves the line, and the pen strokes it"),
    (lambda: [Line(3, CUT), Band((3, 22, 3), ROSE)], "brush.ribbon is the area, and a line is taken out of it"),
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
        return canvas(draw, width=150, height=40)

    half = (len(FILLETS) + 1) // 2
    return kit.comparison(*(kit.table(
        [(kit.tag(start + place + 1, ""), close(call), box(text(name, classes="label"), code(call), gap=2, justify_content="center"),
          box(text(f"{broad(call()):g}"))) for place, (name, call) in enumerate(FILLETS[start:start + half])],
        heads=("", "end on, and laid", "its layers, the first on top", "broad"), left=[1, 2],
        grid_template_columns="26px 154px minmax(0px, 1fr) 44px", stylesheet=rows(60)) for start in (0, half)))


# 3. Any stroke on any line.

CELL = 158, 98                                  # the room each line of the crossing has
NEAR = 6                                        # times as large, for one bend by itself


def one_bend(name: str):
    """The bend of the fourth column by itself, with what the edge of a stroke does at the inside of it."""
    call = dict(STROKES)[name]
    line = switchback(*CELL, turns=1)
    left, top, wide, high = line.bounds()

    def draw(pen: Graphics):
        with pen.layer(clip=Path.rect(0, 0, pen.width, pen.height)):
            pen.translate(pen.width / 2, pen.height - 46)
            pen.scale(NEAR)
            pen.translate(-(left + wide / 2), -(top + high))
            lay(pen, line, call())
            folded(pen, line, call(), width=0.55, edges=True)
    return kit.figure(kit.well(canvas(draw, height=330), padding=0, place="stretch"), fine(bend_of(line, call())), label=name)


def crossing():
    head = [text("", classes="fine")] + [text(name, classes="label") for name, _ in LINES]
    cells = []
    for name, call in STROKES:
        cells.append(box(text(name, classes="label"), code(call), gap=4, justify_content="center"))
        for _, outline in LINES:
            line, stroke = outline(*CELL), call()
            said = counted(outline, *CELL, call)
            if outline is switchback:
                said = bend_of(line, stroke)
            over = folded if outline is switchback else None
            cells.append(box(laid(outline, call, over, height=CELL[1]), fine(said, text_align="center"), gap=1))
    return box(*head, *cells, display="grid", grid_template_columns=f"1fr repeat({len(LINES)}, {CELL[0]}px)", column_gap=12, row_gap=10)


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
        pen.scale(0.68)
        pen.translate(-100, -100)
        with pen.layer(clip=paths.union(*regions)):
            pen.fill(paint) if counted_in == "dots" else pen.no_fill()
            pen.no_stroke() if counted_in == "dots" else pen.stroke(paint)
            pen.stroke_width(1.5)
            for part in parts:
                pen.path(part)
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(2)
        for region in regions:
            pen.path(region)
    return kit.figure(headed(name, f"{len(lines)} {counted_in}"), kit.well(draw, height=150, padding=8), code(call))


# 8. An element's own line.

def close_up(align: str, lies: str):
    """The corner of a box with a stroke of 28 on it, and in red the outline it lies on."""
    corner = {"position": "absolute", "left": 46, "top": 46, "width": 400, "height": 400, "border_radius": 40}
    return kit.figure(
        kit.well(box(stroke=INK, stroke_width=28, stroke_align=align, **corner), box(stroke=RED, stroke_width=1.5, **corner),
                 kit.numeral(lies, minor=True, position="absolute", right=12, bottom=8), height=144, position="relative"),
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
    return kit.columns(
        box(close_up("inside", "28 in"), close_up("center", "14 and 14"), close_up("outside", "28 out"), gap=18),
        kit.comparison([*(thing(*each) for each in things.STILL), scanned(along),
                        *(thing(*each) for each in things.moving(tail, head, marched))],
                       columns=7, row_gap=18, column_gap=12), spans=(2, 10))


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


@sketch(size=(1600, 7710), pixel_ratio=2, capture_at=2.4)
def stroke_atlas():
    time = use_time()
    turn = computed(lambda: radians(SWAY * sin(tau * (time() - 2.7) / LOOP)))
    broken = weaving.breaks(cover.STRANDS, cover.CROSSINGS)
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
                                   *((f"Repeats of the roll, a {side} side", repeats(cover.roll(INK), cover.ROLLED[place])[0])
                                     for place, side in ((1, "long"), (0, "short"))),
                                   ("Dots", len(cover.SEEDS)), ("Gold line, in metres", f"{gold_line():.1f}")])),
            spans=(9, 3)),
        kit.columns(
            kit.section("What a stroke is", canvas(pressed, height=192), cut_by_cut(),
                        canvas(one_after_another(time), height=112),
                        kit.comparison(kit.figure(laid(serpent, call, height=56), box(code(call), text(said, classes="caption"), gap=2))
                                       for call, said in PARTS),
                        index=1, note="A list of layers, the first on top. One kind takes away."),
            kit.section("A rack of fillets", rack(), index=2,
                        note="A profile, seen end on, and the line it leaves. Drawn larger than told."),
            spans=(5, 7)),
        kit.section("Any stroke on any line", crossing(),
                    kit.columns(
                        kit.comparison([specimen(name, serpent, call, counted(serpent, 208, 76, call), width=208, height=76)
                                        for name, call in BENT], columns=4, row_gap=16),
                        kit.section("The bend by itself", kit.comparison(map(one_bend, ("Double fillet", "Chain", "Roll of a wave"))),
                                    minor=True, note=f"{NEAR} times as large. Red is the edge of the stroke, heavy where it has "
                                                     "turned through itself."),
                        spans=(7, 5), padding_top=10),
                    index=3, note="Each row is one call, and each column one line. Under each, how many repeats and "
                                  "how long each came to be. Red in the fourth is where the inner edge folds through itself."),
        kit.columns(
            kit.section("Making it come out", *repeating.coming_out(time), index=4, note="A side is seldom a whole number of repeats."),
            kit.section("The corner by itself", *corners.corners(), index=5, note="One mitred frame, and what of its way round is drawn."),
            spans=(5, 7)),
        kit.columns(
            kit.section("Who goes over whom", weaving.rules(), index=6,
                        note="Each subject under each rule. A red dot: over twice running, or under twice."),
            kit.section("Where the turns have to break", *weaving.has_to_break(), note="And where they need not."),
            spans=(9, 3)),
        kit.section("Any stroke, woven", kit.comparison(weaving.any_woven(), gap=14), minor=True,
                    note="paths.weave takes paints and widths. The first five are woven by hand from paths.crossings, "
                         "and what goes under is taken away."),
        kit.section("Filled with lines", kit.comparison(filled(*each) for each in FIELDS), index=7,
                    note="Six small tools, each a line said over and over and cut to a shape."),
        kit.section("An element's own line", own_line(time), index=8,
                    note="A border takes room inside, an outline takes none, and a stroke lies on the edge."),
        kit.section("By night", by_night(time), index=9,
                    note="Strokes that are light are added to one another. On the map, any stroke woven with any other."),
        title="The stroke atlas", footer="Edit a call, and its caption, its breadth and its count follow.",
        subtitle="One cover, tooled in nothing but strokes, and then each thing a stroke can do.",
        stylesheet=SHEET)
