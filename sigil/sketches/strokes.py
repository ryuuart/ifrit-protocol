"""Borders, outlines and strokes: every line an element draws round itself, each under the call that made it.

One outline is seen close at the top, with a line inside it, on it and outside
it. The first two rows are CSS: a border in each style, then sides that differ
in width, colour and style, and outlines, which take no room. The rest are
strokes in SVG's words: where a line lies on the outline, its caps, joins
and dashes, its corners alone, the part of the way round it is drawn, several on one element,
and strokes round a shape. On the last row the dashes march and the lines
draw themselves.

EDIT THESE FIRST
  STILL — the calls, shown as they are written, each with the word it is there for.
  moving() — the calls that change with the time, given it in seconds.
"""

from sigil import Path, kit, sketch
from sigil.elements import Stroke, Tree, box, grid, linear_gradient, text

INK, RED, GREY = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.cool
STAR = Path.polygon([(50, 0), (61, 35), (98, 35), (68, 57), (79, 91), (50, 70), (21, 91), (32, 57), (2, 35), (39, 35)])

STILL = {
    ("A border in each style", "It lies inside the box and takes room there."): [
        ("solid", lambda: box(border="4px solid", border_radius=12)),
        ("dashed", lambda: box(border=(4, "dashed", INK), border_radius=12)),
        ("dotted", lambda: box(border=(4, "dotted", INK))),
        ("double", lambda: box(border=(6, "double", INK), border_radius=12)),
        ("border_bottom", lambda: box(border_bottom=(1, "solid", INK))),
    ],
    ("Side by side, and outlines", "Each side may say its own. An outline takes no room, and lies where its offset puts it."): [
        ("border_color", lambda: box(border_width=8, border_color=(INK, RED, INK, GREY))),
        (("border_width", "2", "14"), lambda: box(border_width=(2, 14), border_color=(RED, INK), border_radius=24)),
        ("border_style", lambda: box(border=(4, "solid", INK), border_style="solid dashed dotted double", border_radius=6)),
        ("outline", lambda: box(border=(1, "solid", INK), outline=(2, "dashed", RED), outline_offset=4)),
        ("outline_offset", lambda: box(outline=(3, "solid", RED), outline_offset=-10, border_radius=16)),
    ],
    ("A stroke, and where it lies", "It is laid on the outline, over what the box holds, and takes no room."): [
        ("stroke_align", lambda: box(stroke=INK, stroke_width=8, stroke_align="inside", border_radius=10)),
        ("stroke_width", lambda: box(stroke=INK, stroke_width=8, border_radius=10)),
        ("stroke_align", lambda: box(stroke=INK, stroke_width=8, stroke_align="outside", border_radius=10)),
        ("linear_gradient", lambda: box(stroke=linear_gradient("to right", RED, INK), stroke_width=8, stroke_linejoin="round")),
        ("stroke_corners",
         lambda: box(border=(1, "solid", GREY), stroke=RED, stroke_corners=10, stroke_width=4, border_radius=10)),
    ],
    ("Dashes, corners, several at once", "A list of strokes is laid down in order, and a share of the way round is a line too."): [
        ("stroke_dasharray", lambda: box(stroke=INK, stroke_width=5, stroke_dasharray=(10, 6))),
        ("stroke_linecap", lambda: box(stroke=INK, stroke_width=5, stroke_dasharray="0 10", stroke_linecap="round")),
        ("stroke_corners", lambda: box(stroke=INK, stroke_width=3, stroke_corners=16)),
        ("align", lambda: box(stroke=[Stroke(INK, 1), Stroke(GREY, 3, align="outside"), Stroke(RED, 7, align="inside")])),
        (("start", "end"),
         lambda: box(stroke=[Stroke(INK, 2, end=0.25), Stroke(RED, 6, start=0.5, end=0.75)], stroke_linecap="square")),
    ],
    ("Round a shape", "All of them follow the outline, whatever shape it is given."): [
        ("border", lambda: box(border_shape=STAR, border=(4, "solid", INK))),
        ("stroke_linejoin",
         lambda: box(border_shape=STAR, stroke=INK, stroke_width=6, stroke_align="outside", stroke_linejoin="round")),
        ("outline", lambda: box(border_shape=STAR, outline=(2, "solid", RED), outline_offset=4, stroke=INK)),
        ("stroke_dasharray",
         lambda: box(border_shape=STAR, stroke=INK, stroke_width=3, stroke_dasharray=(1, 6), stroke_linecap="round")),
        (("stroke_start", "stroke_end"),
         lambda: box(border_shape=STAR, stroke=INK, stroke_width=4, stroke_start=0.1, stroke_end=0.7)),
    ],
}


def moving(seconds: float) -> list:
    along = seconds / 4.0
    return [
        ("stroke_dashoffset",
         lambda: box(stroke=RED, stroke_width=2, stroke_dasharray=(8, 6), stroke_dashoffset=-20 * seconds)),
        ("stroke_end", lambda: box(stroke=RED, stroke_width=3, stroke_end=along % 1, border_radius=16)),
        ("stroke_start", lambda: box(stroke=RED, stroke_width=3, stroke_start=along, stroke_end=along + 0.25)),
        ("end", lambda: box(border_shape=STAR, stroke=[Stroke(RED, 3, end=along % 1), Stroke(GREY, 1)])),
        ("border_shape", lambda: box(border_shape=Path.circle(0, 0, 1), stroke=RED, stroke_width=3, stroke_start=along,
                                     stroke_end=along + 0.5, stroke_linecap="round")),
    ]


def row_of(heading: str, note: str, calls: list):
    return kit.section(heading, kit.comparison(
        kit.figure(kit.well(call(), height=96, padding=(14, 62), place="stretch"),
                   kit.listing(kit.source(call), marked=marked, white_space="pre-wrap", font_size=11, line_height=1.25))
        for marked, call in calls), note=note)


def close(align: str):
    """The corner of a box with a stroke of 28 on it, and in red the outline it lies on."""
    corner = {"position": "absolute", "left": 90, "top": 74, "width": 400, "height": 400, "border_radius": 44}
    return kit.figure(
        kit.well(box(stroke=INK, stroke_width=28, stroke_align=align, **corner), box(stroke=RED, stroke_width=1.5, **corner),
                 text("28", classes="number minor", position="absolute", right=16, bottom=12),
                 height=220, position="relative"),
        label=align.capitalize(), code=f'stroke_align="{align}"')


@sketch(size=(1480, 1710), capture_at=2.6)
class Strokes:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=kit.STYLESHEET)

    def draw(self):
        seconds = self.context.clock.time
        along = seconds / 4 % 1
        self.tree.render(kit.stage(
            kit.columns(
                kit.section("Where a line lies on an outline", kit.comparison(map(close, ("inside", "center", "outside"))),
                            note="The red line is the outline. A stroke of 28 lies in it, across it or round it."),
                kit.section("How far round it is drawn", kit.numeral(f"{along:.2f}", caption="of the way, once in four seconds"),
                            kit.timeline([(part / 4, f"{part / 4:g}") for part in range(5)], at=along, margin=(8, 8, 0)),
                            code="stroke_end=along % 1", gap=28),
                spans=(8, 4)),
            [row_of(*said, calls) for said, calls in STILL.items()],
            row_of("Moving", "Each is described anew in every frame, from the time.", moving(seconds)),
            title="Borders, outlines and strokes", footer="A border and an outline are CSS's, a stroke is SVG's",
            subtitle="Every line an element draws round itself, over the call that made it. In red, the word it is there for.",
        ))
        return self.tree
