"""Paths united, cut, offset, and woven over and under where they cross.

The first row is a star and a circle under each operation, what they were
drawn faintly behind what is kept. The second moves an edge: one outline
at even distances in and out, a star's corners opened by each join, the
same star by the other fill rule, and letters of square cells united into
one outline and grown. The last row is woven: a knot that crosses itself,
three rings that link, a star of seven sides, and three waves laid along
one outline, each strand over and under in turn. Nothing moves.

EDIT THESE FIRST
  BODY, CUTTER — the two shapes of the first row.
  STEP — how far apart the outlines of the first offset are.
  BAND, EDGED — how wide the woven bands are, and with their dark edges.
  WAVES, SWING — how often the plaited strands swing on their way round, and how far.
"""

from math import cos, sin, tau

from sigil import Path, kit, paths, sketch
from sigil.elements import Tree, box, canvas, grid, text
from sigil.shapes import circle, inset, polygon, star

PALETTE = kit.PALETTE
WIDTH, HEIGHT, TALL = 268, 168, 264

BODY = star(5, inner_radius=0.44, radius=74, x=118, y=88)
CUTTER = circle(radius=46, x=162, y=104)
STEP, BAND, EDGED = 12, 15, 23
WAVES, SWING = 10, 12

CELLS = ["###.#.###.#.#..", "#...#.#...#.#..", "###.#.#.#.#.#..", "..#.#.#.#.#.#..", "###.#.###.#.###"]


# The first two rows.


def operation(kept: Path):
    def draw(pen):
        pen.no_stroke()
        pen.fill(PALETTE.figure)
        pen.path(kept)
        pen.no_fill()
        pen.stroke(PALETTE.ash + "90")
        pen.path(BODY)
        pen.path(CUTTER)
    return draw


def rings(pen):
    """One outline at even steps, the one it was made from drawn heavier."""
    outline = inset(100, 72, corner_radius=26, corner_shape=(-1, 1)).transformed((1, 0, 0, 1, 84, 52))
    pen.no_fill()
    for step in range(-2, 4):
        pen.stroke(PALETTE.warm if step == 0 else PALETTE.cool)
        pen.stroke_width(3 if step == 0 else 1.4)
        pen.path(paths.offset(outline, step * STEP, linejoin="round"))


def joins(pen):
    """The same corners opened three ways."""
    pen.no_stroke()
    for x, join in ((54, "miter"), (145, "round"), (222, "bevel")):
        shape = star(5, inner_radius=0.5, radius=24, x=x, y=88)
        pen.fill(PALETTE.rose + "70")
        pen.path(paths.offset(shape, 11, linejoin=join, miterlimit=8))
        pen.fill(PALETTE.figure)
        pen.path(shape)


def ruled(pen):
    """A star drawn in one line, moved inward by each rule."""
    pen.no_stroke()
    for x, rule in ((72, "nonzero"), (196, "evenodd")):
        points = [(x + 60 * sin(turn * tau * 2 / 5), 90 - 60 * cos(turn * tau * 2 / 5)) for turn in range(5)]
        pen.fill(PALETTE.cool)
        pen.path(paths.offset(polygon(points), -3, fill_rule=rule))


def letters(pen):
    """Square cells made one outline, and that outline grown behind them."""
    cells = [Path.rect(29 + 14 * column, 55 + 14 * line, 14, 14)
             for line, marks in enumerate(CELLS) for column, mark in enumerate(marks) if mark == "#"]
    word = paths.union(*cells)
    pen.no_stroke()
    pen.fill(PALETTE.sky + "60")
    pen.path(paths.offset(word, 6, linejoin="round"))
    pen.fill(PALETTE.figure)
    pen.path(word)


# The last row.


def woven(*strands: Path, colors, band: float = BAND, edged: float = EDGED):
    """Each strand as a band of its colour between dark edges."""
    return lambda pen: paths.weave(pen, strands, [[(PALETTE.cell, edged), (color, band)] for color in colors])


def knot(x: float, y: float, size: float) -> Path:
    """A trefoil, as the curves through points of it."""
    count = 24

    def place(step):
        turn = step * tau / count
        return x + size * (sin(turn) + 2 * sin(2 * turn)), y - size * (cos(turn) - 2 * cos(2 * turn))

    made = Path()
    made.move_to(*place(0))
    for step in range(count):
        before, here, there, after = (place(step + offset) for offset in (-1, 0, 1, 2))
        made.bezier_curve_to(*(h + (t - b) / 6 for b, h, t in zip(before, here, there)),
                             *(t - (a - h) / 6 for h, t, a in zip(here, there, after)), *there)
    made.close()
    return made


def heptagram(x: float, y: float, radius: float) -> Path:
    return polygon([(x + radius * sin(turn * tau * 2 / 7), y - radius * cos(turn * tau * 2 / 7)) for turn in range(7)])


def plait(outline: Path) -> list[Path]:
    """Three waves along an outline, each a third of a wave behind the one before."""
    wave = WAVES * tau / outline.length()
    return [paths.displace(outline, lambda distance: SWING * sin(distance * wave + strand * tau / 3)) for strand in range(3)]


THIRDS = [(134 + 40 * sin(turn * tau / 3), 140 - 40 * cos(turn * tau / 3)) for turn in range(3)]

FIRST = [
    ("paths.union(star, circle)", operation(paths.union(BODY, CUTTER))),
    ("paths.intersect(star, circle)", operation(paths.intersect(BODY, CUTTER))),
    ("paths.subtract(star, circle)", operation(paths.subtract(BODY, CUTTER))),
    ("paths.exclude(star, circle)", operation(paths.exclude(BODY, CUTTER))),
    (f"paths.offset(outline, {STEP} * step)", rings),
    ('linejoin="miter" · "round" · "bevel"', joins),
    ('fill_rule="nonzero" · "evenodd"', ruled),
    ("paths.offset(paths.union(*cells), 6)", letters),
]

LAST = [
    ("paths.weave(pen, [knot], strokes)", woven(knot(134, 120, 37), colors=[PALETTE.warm])),
    ("paths.weave(pen, rings, strokes)",
     woven(*(circle(radius=62, x=x, y=y) for x, y in THIRDS), colors=[PALETTE.cool, PALETTE.rose, PALETTE.sky])),
    ("paths.weave(pen, [heptagram], strokes)", woven(heptagram(134, 134, 112), colors=[PALETTE.figure])),
    ("paths.displace(outline, wave)",
     woven(*plait(inset(196, 196, corner_radius=52).transformed((1, 0, 0, 1, 36, 34))),
           colors=[PALETTE.warm, PALETTE.rose, PALETTE.figure], band=8, edged=13)),
]


def cell(label: str, draw, width: float, height: float):
    return box(canvas(draw, width=width, height=height),
               text(label, font_size=11, color=PALETTE.ash, font_family=kit.MONO, text_align="center"),
               padding=(0, 0, 12), align_items="center", background=PALETTE.cell, border_radius=8)


@sketch(size=(1180, 800))
class PathOperations:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=24, gap=14, background=PALETTE.background,
                         color=PALETTE.foreground, font_family=kit.SANS)
        self.tree.render([
            text("Paths out of paths", font_size=18, font_weight=600),
            grid([cell(label, draw, WIDTH, HEIGHT) for label, draw in FIRST],
                 grid_template_columns="repeat(4, 1fr)", gap=12),
            grid([cell(label, draw, WIDTH, TALL) for label, draw in LAST],
                 grid_template_columns="repeat(4, 1fr)", gap=12),
        ])

    def draw(self):
        return self.tree
