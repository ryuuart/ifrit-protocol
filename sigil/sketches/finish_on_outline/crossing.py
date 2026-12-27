"""Any finish on any outline, and which box a finish is stretched over."""

from functools import partial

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
SCRIPT = {"font_family": "SignPainter", "font_weight": 600}     # the letters of a word run into one another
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
    "Word": fitted(lettered("Comet", size=200, **SCRIPT), 136, 84),
    "Hole": fitted(ring(100, 100), 88, 88),
    "Only drawn": fitted(BIRD, *ROOM),
}
FINISHES = {
    "Folded chrome": (STONE, chrome, "The horizon runs as a wave across the face, and turns with the edge along the rim."),
    "Gel": (STONE, gel, "Every stroke is a dome of its own, dark at its top and light at its foot."),
    "Lit bevel": (STONE, bevel, "The library's own: two shadows cast inward. Soft, and with no line where slopes meet."),
    "Enamel, a keyline": (STONE, enamel, "The bare wall of the cell is the keyline. In a hairline it is most of what there is."),
    "Neon": (NIGHT, neon, "It has one width, so it fills a hairline, and goes round what is wider."),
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
    rows = [box(text("Half the thickest stroke, in units, of each as it stands in its cell. All of a finish is a share of it.",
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
    return row((text(word, font_size=62, line_height=1.1, paint=step, **HEAVY) for word in WORDS), gap=14)


def plated(within, by="word"):
    """The three words in chrome, each an element or every letter one, the room laid over whichever box is asked for."""
    finish = [mirrored(section="chisel", width=3.4, lean=0.85, crown=(0.08, 0.42), fold=0.22, over=within), paint.stroke("#17181a", align="outside")]

    def cast(letters):
        outline = lettered(letters, size=62, letter_spacing=1, **HEAVY)
        return box(width=outline.bounds()[2], height=outline.bounds()[3], flex_shrink=0, border_shape=outline, paint=finish)

    def word(letters):
        return row((cast(letter) for letter in letters), gap=5) if by == "glyph" else cast(letters)
    return row(map(word, WORDS), gap=16)


PASSAGE = "Chrome, enamel\nand resin"


def passage(step):
    return text(PASSAGE, font_size=29, line_height=1.12, letter_spacing="-0.02em", paint=step, **HEAVY)


def begins(runs):
    """Where the paint begins and how far it runs each time, from the left of what is painted: with no runs, on past the cell."""
    def draw(pen: Graphics):
        pen.stroke(INK)
        pen.stroke_width(1)
        high = 5
        if not runs:
            pen.line(0, high, pen.width, high)
            for end, way in ((0, 1), (pen.width, -1)):
                pen.line(end, high, end + 5 * way, high - 4)
                pen.line(end, high, end + 5 * way, high + 4)
            return
        first = (pen.width - sum(runs[-1])) / 2
        for left, width in runs:
            pen.line(first + left, high, first + left + width, high)
            for end in (first + left, first + left + width):
                pen.line(end, high - 4, end, high + 1)
    return canvas(draw, height=10, position="absolute", left=8, right=8, bottom=8)


def runs(widths, gap: float) -> list[tuple[float, float]]:
    """Things side by side, as where each begins and how wide it is."""
    return [(sum(widths[:place]) + gap * place, width) for place, width in enumerate(widths)]


def cell(code, shown, caption, painted):
    return kit.figure(kit.well(shown, begins(painted), background=STONE, height=112, padding=(0, 0, 14), position="relative"),
                      code=code, caption=caption)


def which_box():
    """Four boxes for one paint, a ramp above and the room below, and then two lines of type begun again on each part."""
    set_ = [layout(word, font_size=62, **HEAVY) for word in WORDS]
    in_words = runs([word.width for word in set_], 14)
    in_letters = [(left + piece.bounds.x, piece.bounds.width) for (left, _), word in zip(in_words, set_) for piece in glyphs.split(word)]

    def cast(letters):
        return lettered(letters, size=62, letter_spacing=1, **HEAVY).bounds()[2]

    cast_words = runs(list(map(cast, WORDS)), 16)
    loose = [runs(list(map(cast, word)), 5) for word in WORDS]
    rows = runs([sum(word[-1]) for word in loose], 16)
    cast_letters = [(first + left, width) for (first, _), word in zip(rows, loose) for left, width in word]
    ramps = kit.comparison(
        cell("over(page)", inked(over(page)), "Once across the whole sheet, so a cell has one tint of it.", []),
        cell("over(in_a_row)", inked(over(in_a_row)), "Once across the row they stand in.", [(0, sum(in_words[-1]))]),
        cell("over(itself)", inked(over(itself)), "Begun again on every word.", in_words),
        cell('each("characters")', inked(each("characters")), "Begun again on every letter.", in_letters))
    rooms = kit.comparison(
        cell("mirrored(over=page)", plated(page), "The room laid over the sheet: each word shows one small place in it.", []),
        cell("mirrored(over=in_a_row)", plated(in_a_row), "One bath for the badge: one wave runs through all three.", [(0, sum(cast_words[-1]))]),
        cell("mirrored(over=its_own)", plated(its_own), "Each word polished by itself, and the wave begins again.", cast_words),
        cell("mirrored(over=its_own)", plated(its_own, "glyph"), "Loose letters, each an element and polished alone.", cast_letters))
    passages = kit.comparison(
        *(kit.figure(kit.well(passage(step), background=STONE, height=96), code=code, caption=said) for code, step, said in (
            ("over(itself)", over(itself), "Two lines, painted once."),
            ('each("lines")', each("lines"), "Again on every line."),
            ('each("words")', each("words"), "Again on every word."),
            ('each("characters")', each("characters"), "Again on every letter."))))
    return kit.columns([ramps, rooms, passages], [windows()], spans=(10, 2))


def windows():
    """Three cards that are windows on one fill, and three that each have their own."""
    def cards(step):
        return kit.well(*(box(width=110, height=44, border_radius=5, flex_shrink=0, paint=step) for _ in range(3)), background=STONE, height=190,
                        gap=6, padding=0)

    def in_the_well(placed):
        at = in_a_row(placed)
        return Laid(at.y, 0, at.height, 0)

    def down(within, graphics, placed):
        """The ramp from top to foot of a box."""
        at = within(placed)
        graphics.no_stroke()
        graphics.fill(Gradient.linear(0, at.x, 0, at.x + at.width, [(color, count / 2) for count, color in enumerate(RAMP)]))
        graphics.path(placed.outline)

    return kit.comparison(
        kit.figure(cards(partial(down, in_the_well)), code="over the well", caption="Three windows on one fill."),
        kit.figure(cards(partial(down, lambda placed: Laid(0, 0, placed.place.height, 0))), code="over itself", caption="The same three, each with its own."),
        columns=1, row_gap=16)
