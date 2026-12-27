"""Any finish on any outline, and which box a finish is stretched over."""

from math import sin

from sigil import Gradient, Graphics, Path, glyphs, kit, paths, shapes
from sigil.elements import box, canvas, image, paint, row, text
from sigil.text import layout

from finish_on_outline.coats import Laid, its_own, mirrored
from finish_on_outline.edges import deepest, fitted, lettered, pill, silhouette
from finish_on_outline.finishes import (
    INK, NIGHT, STOCK, STONE, bevel, chrome, dressed, enamel, gel, inset, letterpress, neon,
)
from finish_on_outline.kingfisher import SIZE as DRAWN, kingfisher

ROOM = 124, 84                                  # what an outline has in a cell
HELVETICA = {"font_family": "Helvetica Neue"}
SCRIPT = {"font_family": "SignPainter", "font_weight": 600}     # its small letters run into one another, and its capitals do not
JOINED_WORD = "rally"
BIRD = silhouette(kingfisher(), *DRAWN)


def ring(width: float, height: float) -> Path:
    """A flower of eight with a hole through it."""
    middle = {"x": width / 2, "y": height / 2}
    return paths.subtract(shapes.star(8, inner_radius=0.74, radius=height / 2, **middle), shapes.circle(radius=0.2 * height, **middle))


OUTLINES = {
    "Pill": pill(124, 62),
    "Cut plate": shapes.inset(124, 78, corner_radius=(24, 0), corner_shape="bevel"),
    "Thin letter": fitted(lettered("R", size=200, font_weight=200, **HELVETICA), *ROOM),
    "Heavy letter": fitted(lettered("R", size=200, font_weight=800, **HELVETICA), *ROOM),
    "Word": fitted(lettered(JOINED_WORD, size=200, **SCRIPT), 136, 84),
    "Hole": fitted(ring(100, 100), 88, 88),
    "Only drawn": fitted(BIRD, *ROOM),
}
FINISHES = {
    "Folded chrome": (STONE, chrome, "The horizon runs as a wave across the face, and turns with the edge along the rim."),
    "Gel": (STONE, gel, "By its skin, so every stroke is a dome of its own, and has no crease where two edges are as near."),
    "Lit bevel": (STONE, bevel, "The library's own: two shadows cast inward, one pale. It is lit from the top left and mirrors nothing."),
    "Enamel, a keyline": (STONE, enamel, "The bare wall of the cell is the keyline. In a hairline it is most of what there is."),
    "Neon": (NIGHT, neon, "It has one width. Where a stroke is too narrow for two runs of it, it goes down the middle."),
    "Letterpress": (STOCK, letterpress, "Pushed in. The wall by the light is dark, and nothing stands up to cast."),
    "Inset": (STOCK, inset, "The same with no ink: a shade from above and a lit lower lip."),
}


def header(name: str, outline: Path):
    """An outline as it was given: a line, or for the last what was drawn."""
    _, _, width, height = outline.bounds()
    shown = (image(kingfisher(), width=66, height=66 * DRAWN[1] / DRAWN[0]) if name == "Only drawn" else
             box(width=width / 2, height=height / 2, border_shape=outline, paint=paint.stroke(INK, 1)))
    return box(box(shown, height=52, align_items="center", justify_content="center"),
               text(name, classes="label"), text(f"{deepest(outline):.1f} deep", classes="measured_as"), classes="over_column")


def crossing():
    """Each row one list of steps, and each column one outline."""
    rows = [box(text("In units, half the thickest stroke of each. A slope, a round and a shade are shares of it. "
                     "A tube, a pressed wall and a line keep their own width.",
                     classes="caption"), classes="beside_row")]
    rows += [header(*each) for each in OUTLINES.items()]
    for name, (ground, finish, said) in FINISHES.items():
        rows.append(box(text(name, classes="label"), text(f"dressed({finish.__name__}, …)", classes="code", font_size=10.5),
                        text(said, classes="caption"), classes="beside_row"))
        for outline in OUTLINES.values():
            rows.append(kit.well(dressed(finish, outline), background=ground, height=118, padding=0))
    return box(*rows, display="grid", grid_template_columns=f"152px repeat({len(OUTLINES)}, minmax(0px, 1fr))", gap=8)


# Which box a paint is stretched over. A box is where it begins and how large it is, from the corner of the element painted.

RAMP = ("#111110", "#e4002b", "#f8f2e4")         # clear of the stone it stands on at both ends
WORDS = "GT", "R", "28"
HEAVY = {"font_family": "Avenir Next", "font_weight": 900}


def page(placed) -> Laid:
    root = placed
    while root.parent is not None:
        root = root.parent
    return Laid(-placed.origin[0], -placed.origin[1], *root.place[2:4])


def in_a_row(placed) -> Laid:
    return Laid(-placed.place.x, -placed.place.y, *placed.parent.place[2:4])


def itself(placed) -> Laid:
    return Laid(0, 0, *placed.place[2:4])


def ramp(at: Laid) -> Gradient:
    return Gradient.linear(at.x, 0, at.x + at.width, 0, [(color, count / 2) for count, color in enumerate(RAMP)])


def over(within):
    """The ramp laid over a box, in the letters of a text or in an element's outline."""
    def step(graphics, placed):
        graphics.no_stroke()
        graphics.fill(ramp(within(placed)))
        if placed.text:
            graphics.text_align("left", "top")
            graphics.text(placed.text, 0, 0)
        else:
            graphics.path(placed.outline)
    return step


def each(unit):
    """The ramp begun again on every one of a text's glyphs, words or lines."""
    def step(graphics, placed):
        for piece in glyphs.split(placed.text, unit):
            for glyph in piece.glyphs:
                graphics.glyph(placed.text, glyph, fill=ramp(Laid(piece.bounds.x, 0, piece.bounds.width, 0)))
    return step


def inked(step):
    return row((text(word, font_size=LARGE, line_height=1.1, paint=step, **HEAVY) for word in WORDS), gap=14)


LARGE = 74                                      # the size of the three words
CROWN, FOLD = 0.42, 0.24                         # of the room in the words, down the page


def cast(letters: str, within):
    """A word or a letter in polished metal, the room laid over whichever box is asked for."""
    outline = lettered(letters, size=LARGE, letter_spacing=1, **HEAVY)
    return box(width=outline.bounds()[2], height=outline.bounds()[3], flex_shrink=0, border_shape=outline,
               paint=[mirrored(lean=0, crown=(0.08, CROWN), fold=FOLD, over=within), paint.stroke("#17181a", align="outside")])


def horizon(across: float) -> float:
    """How far down a box the horizon is mirrored, at a place across it, each from -1 to 1: where the sheet leans neither up nor down."""
    low, high = -1.0, 1.0
    for _ in range(12):
        middle = (low + high) / 2
        low, high = (low, middle) if CROWN * middle + FOLD * sin(7.6 * across + 0.9 * middle) > 0 else (middle, high)
    return low


PASSAGE = "Chrome, enamel\nand resin"
SMALL = {"font_size": 21.5, "line_height": 1.12, "letter_spacing": "-0.02em", **HEAVY}


def passage(step):
    return text(PASSAGE, paint=step, **SMALL)


def begins(runs, waves: bool = False, wide: float | None = None):
    """Where the paint begins and how far it runs each time, and over that the horizon: with no runs, on past the cell.

    What is painted stands in the middle and is as ``wide`` as its last run reaches, unless it is said to be wider.
    """
    wave = 20 if waves and runs else 0

    def draw(pen: Graphics):
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(1)
        high = wave + 6
        if not runs:
            pen.line(0, high, pen.width, high)
            for end, way in ((0, 1), (pen.width, -1)):
                pen.line(end, high, end + 5 * way, high - 4)
                pen.line(end, high, end + 5 * way, high + 4)
            return
        first = (pen.width - (wide or sum(runs[-1]))) / 2
        for left, width in runs:
            pen.line(first + left, high, first + left + width, high)
            for end in (first + left, first + left + width):
                pen.line(end, high - 4, end, high + 1)
        pen.stroke_width(1.5)
        for left, width in runs if wave else ():
            places = [(first + left + width * step / 60, wave / 2 * (1 + horizon(step / 30 - 1))) for step in range(61)]
            for start, end in zip(places, places[1:]):
                pen.line(*start, *end)
    return canvas(draw, height=wave + 10, position="absolute", left=8, right=8, bottom=8)


def runs(widths, gap: float) -> list[tuple[float, float]]:
    """Things side by side, as where each begins and how wide it is."""
    return [(sum(widths[:place]) + gap * place, width) for place, width in enumerate(widths)]


def cell(code, shown, caption, painted, height=120, waves=False, wide=None):
    return kit.figure(kit.well(shown, begins(painted, waves, wide), background=STONE, height=height, padding=(0, 0, 40 if waves else 14), position="relative"),
                      code=code, caption=caption)


def which_box():
    """Four boxes for one paint, a ramp above and the room below, and then two lines of type begun again on each part."""
    set_ = [layout(word, font_size=LARGE, **HEAVY) for word in WORDS]
    in_words = runs([word.width for word in set_], 14)
    in_letters = [(left + piece.bounds.x, piece.bounds.width) for (left, _), word in zip(in_words, set_) for piece in glyphs.split(word)]

    def wide(letters):
        return lettered(letters, size=LARGE, letter_spacing=1, **HEAVY).bounds()[2]

    cast_words = runs(list(map(wide, WORDS)), 14)
    loose = [runs(list(map(wide, word)), 4) for word in WORDS]
    places = runs([sum(word[-1]) for word in loose], 14)
    cast_letters = [(first + left, width) for (first, _), word in zip(places, loose) for left, width in word]

    def words(within):
        return row((cast(word, within) for word in WORDS), gap=14)

    ramps = kit.comparison(
        cell("over(page)", inked(over(page)), "Once across the whole sheet, so a cell has one tint of it.", []),
        cell("over(in_a_row)", inked(over(in_a_row)), "Once across the row they stand in.", [(0, sum(in_words[-1]))]),
        cell("over(itself)", inked(over(itself)), "Begun again on every word.", in_words),
        cell('each("characters")', inked(each("characters")), "Begun again on every letter.", in_letters))
    rooms = kit.comparison(
        cell('cast("GT", page)', words(page),
             "The room laid over the sheet: a letter shows one small place in it, and the wave is too long to be seen.", [], 156, True),
        cell('cast("GT", in_a_row)', words(in_a_row),
             "One bath for the badge. The line under it is the horizon, one wave through all three.", [(0, sum(cast_words[-1]))], 156, True),
        cell('cast("GT", its_own)', words(its_own), "Each word polished by itself, and the wave begins again.", cast_words, 156, True),
        cell('cast("G", its_own)', row((row((cast(letter, its_own) for letter in word), gap=4) for word in WORDS), gap=14),
             "Loose letters, each polished alone, with a wave for each.", cast_letters, 156, True))
    line = layout(PASSAGE, **SMALL)

    def last(unit):
        """Where the paint runs along the last line of the passage."""
        if unit is None:
            return [(0, line.width)]
        pieces = [piece.bounds for piece in glyphs.split(line, unit)]
        low = max(piece.y for piece in pieces)
        return [(piece.x, piece.width) for piece in pieces if piece.y > low - 4 and piece.width > 0]

    passages = kit.comparison(
        *(cell(code, passage(step), said, last(unit), 124, wide=line.width) for code, step, said, unit in (
            ("over(itself)", over(itself), "Two lines, painted once.", None),
            ('each("lines")', each("lines"), "Again on every line. The marks are those of the last.", "lines"),
            ('each("words")', each("words"), "Again on every word.", "words"),
            ('each("characters")', each("characters"), "Again on every letter.", "characters"))),
        *windows())
    return box(ramps, rooms, passages, gap=22)


def down(within):
    """The ramp from the top of a box to its foot, in an element's outline."""
    def step(graphics, placed):
        at = within(placed)
        graphics.no_stroke()
        graphics.fill(Gradient.linear(0, at.y, 0, at.y + at.height, [(color, count / 2) for count, color in enumerate(RAMP)]))
        graphics.path(placed.outline)
    return step


def windows():
    """Three cards that are windows on one fill, and three that each have their own."""
    def cards(step):
        return kit.well(*(box(width=110, height=30, border_radius=5, flex_shrink=0, paint=step) for _ in range(3)), background=STONE, height=124,
                        gap=5, padding=0)

    return (kit.figure(cards(down(in_a_row)), code="down(in_a_row)", caption="Three windows on one fill."),
            kit.figure(cards(down(itself)), code="down(itself)", caption="The same three, each with its own."))
