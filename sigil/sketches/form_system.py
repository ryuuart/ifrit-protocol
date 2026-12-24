"""Letters built from square cells: one large g parting into strips over its grid, and two words set below it.

A letter is rows of cells joined into one outline and then rounded. The
large g is six strips of paper on black, one for each row of its cells.
They slide apart by turns, left and right, and close again, while behind
them the same outline recedes in thirteen fine contours. Under it the word
"vorm" stands over a second, green printing of itself that drifts a few
units out of register, and "gevers" stands in one ink. A doubled grid runs
over everything.

EDIT THESE FIRST
  CELLS: the alphabet, a letter's rows from the top, with a # for each cell.
  ROUNDING: how far from a corner its bend begins, in cells.
  PACE: how fast the strips part and the green ink drifts, in radians a second.
  spread: how far each strip slides, the lower ones further.
"""

from math import sin

from sigil import Path, fills, paths, shapes, sketch
from sigil.elements import box, canvas, rule, text
from sigil.signals import computed, signal

SIZE = WIDTH, HEIGHT = 1000, 1480
PAPER, BLACK, GREEN = "#e9eadd", "#172321", "#c8d745"

CELLS = {
    "v": "#...# #...# #...# #..#. ###..",
    "o": ".###. #...# #...# #...# .###.",
    "r": "..### .#... #.... #.... #....",
    "m": ".##.##. #..#..# #..#..# #..#..# #..#..#",
    "g": ".###. #...# #...# .#### ....# ####.",
    "e": ".###. #...# ##### #.... .####",
    "s": ".#### #.... .###. ....# ####.",
}
ROUNDING = 0.15
JOINT = 0.56  # the side of the square that bridges two cells meeting at a corner
GAP = 0.5  # between two letters, in cells

PACE = 0.65
LETTER, UNIT, STRIPS = (360, 267), 80, 6  # where the large g stands, how large its cells are and how many rows it has

STYLESHEET = [
    rule(":root", font_family="Helvetica Neue, Helvetica, Arial", letter_spacing=0.2, background=PAPER, color=BLACK),
    rule("text, .layer, .placed", position="absolute"),
    rule(".heavy", font_weight=700, letter_spacing="-0.03em"),
    rule(".reversed", color=PAPER),
    rule(".layer", inset=0),
]


# The alphabet.


def letter(name: str) -> Path:
    """One letter in units of its cells. A joint over each diagonal step keeps the stroke whole once it is rounded."""
    rows = CELLS[name].split()
    filled = {(x, y) for y, row in enumerate(rows) for x, cell in enumerate(row) if cell == "#"}
    joints = [Path.rect(x + side - JOINT / 2, y + 1 - JOINT / 2, JOINT, JOINT)
              for x, y in filled for side in (0, 1) if (x + 2 * side - 1, y + 1) in filled]
    return shapes.rounded(paths.unite(*(Path.rect(x, y, 1, 1) for x, y in filled), *joints), ROUNDING)


def word(letters: str, unit: float) -> Path:
    """Letters side by side, their cells ``unit`` across."""
    set_out, along = Path(), 0
    for name in letters:
        set_out.extend(letter(name).transformed((unit, 0, 0, unit, along * unit, 0)))
        along += len(CELLS[name].split()[0]) + GAP
    return set_out


LARGE = letter("g").transformed((UNIT, 0, 0, UNIT, 0, 0))
VORM, GEVERS = word("vorm", 39), word("gevers", 28.5)


# What the sheet is made of.


def line(words: str, x: float, y: float, size: float, classes: str = ""):
    return text(words, left=x, top=y, font_size=size, classes=classes)


def printed(outline: Path, x: float, y: float, ink: str, **declared):
    """An outline filled with one ink, its own origin at ``(x, y)``."""
    return box(left=x, top=y, width=1, height=1, background=ink, border_shape=lambda width, height: outline,
               classes="placed", **declared)


def layer(draw):
    return canvas(draw, classes="layer")


def grid(pen):
    """Doubled rules every 27 units, the second of each pair fainter: a cell, and the tolerance it is printed to."""
    pen.no_stroke()
    for ink, offset, weight in (("#8b988775", 0, 0.6), ("#8b988730", 3, 0.45)):
        pen.fill(ink)
        for column in range(36):
            pen.rect(28 + 27 * column + offset, 23, weight, 1411)
        for row in range(52):
            pen.rect(23, 28 + 27 * row + offset, 954, weight)


def receding(pen):
    """The large letter's contour again and again, up and to the left, the furthest drawn heaviest."""
    pen.no_fill()
    pen.stroke("#cbd6b970")
    for depth in range(13, 0, -1):
        pen.stroke_weight(1.3 if depth == 13 else 0.75)
        with pen.state():
            pen.translate(LETTER[0] - 12 * depth, LETTER[1] - 4.8 * depth)
            pen.path(LARGE)


def leaders(pen):
    """A line from each row's number to a dot at the contours."""
    pen.no_stroke()
    for row in range(STRIPS):
        pen.fill("#d9e2ca99")
        pen.rect(86, 284 + UNIT * row, 167, 0.65)
        pen.fill(GREEN)
        pen.circle(252, 284 + UNIT * row, 4)


def crosses(pen):
    """Register marks at the corners of the large letter."""
    pen.no_stroke()
    pen.fill(GREEN)
    for x in (351, 770):
        for y in (255, 761):
            pen.rect(x - 7, y, 15, 1)
            pen.rect(x, y - 7, 1, 15)


def spread(row: int) -> float:
    return (15 + 6 * row) * (1 if row % 2 else -1)


def strip(row: int, opening):
    """One row of the large letter's cells, slid aside by its share of the opening."""
    cut = paths.intersect(LARGE, Path.rect(0, UNIT * row, 5 * UNIT, UNIT))
    return printed(cut, *LETTER, GREEN if row == 2 else PAPER, translate_x=computed(lambda: opening() * spread(row)))


@sketch(size=SIZE, capture_at=3.4)
class FormSystem:
    def setup(self):
        self.time = time = signal(0.0)
        opening = computed(lambda: (0.5 + 0.5 * sin(PACE * time() - 1.2)) ** 3)
        register = computed(lambda: 2.5 + 3.5 * sin(PACE * time()))
        return box(
            box(left=22, top=22, width=956, height=794, background=BLACK, classes="placed"),
            line("stedelijk museum\namsterdam", 42, 39, 42, "heavy reversed"),
            line("5 april t/m\n23 juni 1968", 767, 52, 21, "reversed"),
            line("vormgevers", 43, 173, 18, "reversed"),
            line("01 / LETTER IN CONSTRUCTION", 653, 182, 11, "reversed"),
            printed(VORM, 42, 881, BLACK),
            printed(GEVERS, 42, 1135, BLACK),
            line("vorm / gevers", 44, 1358, 15, "heavy"),
            line("een raster wordt een letter\neen letter wordt een beeld", 478, 1355, 16),
            line("AFTER WIM CROUWEL / VORMGEVERS, 1968", 44, 1433, 10),
            line("FORM / SYSTEM", 842, 1433, 10),
            layer(grid),
            layer(receding),
            layer(leaders),
            (line(f"0{row + 1}", 49, 277 + UNIT * row, 10, "reversed") for row in range(STRIPS)),
            line("g", 58, 703, 72, "heavy reversed"),
            line("SIX ROWS\nONE CONTINUOUS CONTOUR", 105, 749, 11, "reversed"),
            line("02 / POSITIVE", 43, 848, 10),
            line("03 / COUNTERFORM", 44, 1100, 10),
            printed(VORM, 45, 884, GREEN, translate_x=register, opacity=0.72, mix_blend_mode="multiply"),
            (strip(row, opening) for row in range(STRIPS)),
            layer(crosses),
            box(classes="layer", background=fills.grain("#808080", amount=0.31, size=1.54, seed=17),
                mix_blend_mode="soft-light", opacity=0.13),
            stylesheet=STYLESHEET,
        )

    def update(self):
        self.time.set(self.context.clock.time)
