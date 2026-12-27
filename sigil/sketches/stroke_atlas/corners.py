"""The corner by itself: what of the way round an outline is drawn, what stands in its corners, and what counts as one."""

from math import degrees

from sigil import Graphics, Path, kit, paths, shapes
from sigil.elements import box, canvas, text
from stroke_atlas.drawings import CHEVRON, LOZENGE, SIDE, SQUARE, frame
from stroke_atlas.layers import RED, Line, Marks, clear_of_corners, lay, layered, near_corners, sides
from stroke_atlas.shown import code, code_of, fine, laid

ASH, HAIR, ROSE = kit.PALETTE.ash, kit.PALETTE.rule, kit.PALETTE.rose



def on_sides(*which: int):
    """Some of an outline's sides alone, each by its number from the first corner on."""
    return lambda line: [sides(line)[side] for side in which]


PIECE = LOZENGE.transformed((1.9, 0, 0, 1.9, 0, 0))
WAYS = [
    ("All the way round", lambda: Line(1.8)),
    ("At the turns", lambda: Line(1.8, RED, over=near_corners(24))),
    ("Between them", lambda: Line(1.8, over=clear_of_corners(24))),
    ("On two of its sides", lambda: Line(1.8, over=on_sides(0, 2))),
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
    # A line of code may break after `over=`, since the name of a stretch is as long as the column is wide.
    size = 133, 104
    return kit.figure(laid(frame(), call, width=size[0], height=size[1]), unrolled(frame()(*size), call), code_of(kit.source(call).replace("over=", "over=\u200b")), label=name)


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
    return kit.figure(kit.well(canvas(draw, height=140), padding=0, place="stretch"), code(call), label=name)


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
