"""What becomes of a Japanese column at its edges: a house prohibition, a full stop that hangs, and the white between brackets.

Every character stands over a cell one em square, and a heavy line is the
depth the columns are set to. Red is the character a rule is about, and pale
red the room that is left, with how many ems it is.

- ``no_line_start``: a character that may not open a column takes the one
  before it along, and the column it left is that much shorter.
- ``hanging_punctuation``: a full stop stands beyond the depth, made to
  where it has room and let where it has none.
- ``text_spacing_trim``: a closing and an opening bracket share the half em
  of white that each would bring.

Under them one line is set solid and with its characters spaced, over a
ruler of ems, and the line of brackets is measured by four words for its
trim. Nothing moves.

EDIT THESE FIRST
  FACE — the faces tried for the Japanese, in order.
  LARGE, SMALL — the size of the first pair of columns and of the rest, which the depths are multiples of.
  SPACINGS — the ems of room given to every character of the line at the foot, which its column holds up to 0.3.
"""

from math import ceil

from sigil import kit, sketch
from sigil.elements import Tree, canvas, row, rule, text
from sigil.text import layout

FACE = "'Hiragino Mincho ProN', 'Yu Mincho', 'Noto Serif CJK JP', serif"
LARGE, SMALL = 56, 38
SPACINGS = (0, 0.06, 0.12, 0.25)
TRIMS = ("space-all", "normal", "trim-both", "trim-all")
ROW = 54

SENTENCE, STOPPED, BRACKETS = "日本語と組版を学ぶ。", "文字を組む。", "「組版」「余白」「行間」"
SPACED = "文字の間に流れる白い空間"
INK, RED, ROSE, HAIR, GREY = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "rose", "rule", "ash"))
STYLESHEET = [kit.STYLESHEET, rule(".well", padding=(28, 0, 0)), rule(".title.long", font_size=56)]
# A table of lines: each stands in the middle of its row, and fills the height of it.
LINES = [rule(".cell", padding=0, justify_content="center"), rule(".cell.measured", padding=(0, 0, 0, 14)),
         rule(".cell.heads", padding=(0, 0, 5))]


def set_in(words: str, em: float, **declared):
    return layout(words, font_family=FACE, font_size=em, line_height=1.5, lang="ja", **declared)


def left_over(made, em: float, depth: int):
    """The room at the head of each column and at the foot of each but the last: its column, its start and its length, in ems."""
    for column, line in enumerate(made.lines):
        yield column, 0, line.top / em
        if line is not made.lines[-1]:
            yield column, line.bottom / em, depth - line.bottom / em


def between_brackets(made, em: float, depth: int = 0):
    """The white between a closing bracket, whose second half is blank, and the opening one after it, whose first half is."""
    # A character starts at its place in a line across, and its ascent over its place in a column.
    starts = [(glyph.y - made.lines[glyph.line].ascent if made.vertical else glyph.x) / em for glyph in made.glyphs]
    for place, (closing, opening) in enumerate(zip(made.glyphs, made.glyphs[1:])):
        if made.text[closing.character:opening.character + 1] == "」「" and closing.line == opening.line:
            yield closing.line, starts[place] + 0.5, starts[place + 1] - starts[place]


def columns(words: str, em: float, depth: int, red: str = "", room=left_over, **declared):
    """Words in columns over the cells of a depth, those in ``red`` in that colour and the ``room`` that is left filled."""
    made = set_in(words, em, writing_mode="vertical-rl", height=depth * em, **declared)
    edges = [line.left + em / 4 for line in made.lines]

    def draw(pen):
        pen.no_fill()
        pen.stroke(HAIR)
        for left in edges:
            for cell in range(depth):
                pen.rect(left, cell * em, em, em)
        pen.no_stroke()
        pen.text_style(kit.SANS, max(11, em / 4), font_weight=700)
        pen.text_align("center", "middle")
        for column, start, long in room(made, em, depth):
            if long > 0.01:
                pen.fill(ROSE)
                pen.rect(edges[column], start * em, em, long * em)
                pen.fill(RED)
                pen.text(f"{round(long, 2):g}", edges[column] + em / 2, (start + long / 2) * em)
        pen.fill(INK)
        pen.rect(0, depth * em, made.width, 2)
        pen.glyphs(made, [made.rest(glyph)._replace(fill=RED if made.text[glyph.character] in red else None) for glyph in made.glyphs])

    return canvas(draw, width=made.width, height=max(depth * em + 2, made.height))


def across(name: str, made, em: float, longest: int, room):
    """A row of a table: a line across with the ``room`` in it filled, under a tick for every em, and its length in ems."""
    def draw(pen):
        top = (pen.height - em) / 2
        pen.no_stroke()
        pen.fill(ROSE)
        for _, start, long in room(made, em):
            pen.rect(start * em, top, long * em, em)
        pen.fill(HAIR)
        for mark in range(longest + 1):
            pen.rect(mark * em, 0, 1, 5)
        pen.fill(GREY)
        for end in (0, made.width):
            pen.rect(end, 0, 1, pen.height)
        pen.fill(INK)
        pen.glyphs(made, map(made.rest, made.glyphs), 0, top + made.lines[0].ascent - made.baseline)

    return text(name, font_family=kit.MONO, font_size=11), canvas(draw, height=ROW), text(f"{made.width / em:.2f}")


def after_each(made, em: float):
    """The room after every character of a line across, which is what its advance has over an em."""
    for glyph in made.glyphs:
        yield 0, glyph.x / em + 1, glyph.advance / em - 1


def ruler(em: float, longest: int, step: int):
    def draw(pen):
        pen.no_stroke()
        pen.text_style(kit.SANS, 11)
        pen.fill(GREY)
        for mark in range(0, longest + 1, step):
            pen.text_align("center" if mark else "left", "top")
            pen.text(f"{mark}", mark * em, 0)

    return canvas(draw, height=14)


def pair(*settings, height: float):
    return kit.comparison(kit.figure(kit.well(shown, height=height, place="start center"), label=label, code=code, caption=caption)
                          for label, shown, code, caption in settings)


def lines(words: str, em: float, step: int, room, settings):
    """A table of one line set several ways, each by its name, under a ruler of ems numbered every ``step``."""
    made = {name: set_in(words, em, **declared) for name, declared in settings.items()}
    longest = ceil(max(line.width for line in made.values()) / em - 0.001)
    return kit.table([across(name, line, em, longest, room) for name, line in made.items()],
                     heads=("stated", ruler(em, longest, step), "ems"), grid_template_columns="76px 1fr auto", stylesheet=LINES)


@sketch(size=(1200, 1312), capture_at=0.05)
class CjkRules:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.tree.render(self.page())

    def page(self):
        held = {name: [(line.bottom - line.top) / LARGE for line in set_in(
            SENTENCE, LARGE, writing_mode="vertical-rl", height=4 * LARGE, **declared).lines] for name, declared in {
                "unstated": {}, '"組"': dict(no_line_start="組"), '"組学"': dict(no_line_start="組学")}.items()}
        ruled = held['"組"']
        counted = ("No", "One", "Two", "Three", "Four", "Five", "Six")
        return kit.stage(
            kit.columns(
                kit.section("A character that may not open a column", pair(
                    ("As it falls", columns(SENTENCE, LARGE, 4, red="組"), "unstated", "組 opens the second column."),
                    ("With the rule", columns(SENTENCE, LARGE, 4, red="組", no_line_start="組"), 'no_line_start="組"',
                     "と goes along with it, and 組 stands second."), height=4 * LARGE + 58),
                    index=1, note="Four characters deep, read from the right.", code='writing_mode="vertical-rl"'),
                kit.section("What the rule costs", row(
                    kit.numeral(f"{4 - ruled[0]:g}", "em", caption="left at the foot, where と was",
                                flex_grow=1, flex_basis=0),
                    kit.figure(columns(SENTENCE, 28, 4, red="組学", no_line_start="組学"), code='"組学"'),
                    gap=20, align_items="flex-end"),
                    kit.table([(name, *(f"{count:g}" for count in counts)) for name, counts in held.items()],
                              heads=("Characters in the column", "first", "second", "third"), marked=1),
                    kit.listing("layout(words, height=4 * em,", '       writing_mode="vertical-rl",', '       no_line_start="組")',
                                marked="no_line_start", font_size=12.5)),
                spans=(8, 4)),
            kit.columns(
                kit.section("A full stop past the edge", pair(
                    ("Room for six", columns(STOPPED, SMALL, 6, red="。", text_align="end"), "unstated", "The stop fills the last cell."),
                    ("Made to hang", columns(STOPPED, SMALL, 6, red="。", text_align="end", hanging_punctuation="force-end"),
                     '"force-end"', "The letters reach the edge."),
                    ("Room for five", columns(STOPPED, SMALL, 5, red="。"), "unstated", "む is carried over with the stop."),
                    ("Let hang", columns(STOPPED, SMALL, 5, red="。", hanging_punctuation="allow-end"),
                     '"allow-end"', "Nothing is carried over."), height=7 * SMALL + 44),
                    index=2, note="No stop may open a column.", code="hanging_punctuation=…"),
                kit.section("White between brackets", pair(
                    ("Whole", columns(BRACKETS, SMALL, 6, red="「」", room=between_brackets, text_spacing_trim="space-all"), '"space-all"',
                     "Each brings half an em."),
                    ("Shared", columns(BRACKETS, SMALL, 6, red="「」", room=between_brackets), '"normal"', "The two share one half."),
                    height=7 * SMALL + 44),
                    index=3, code="text_spacing_trim=…"),
                spans=(8, 4)),
            kit.columns(
                kit.section(f"One line, {counted[len(SPACINGS)].lower()} spacings", lines(SPACED, 38, 1, after_each, {
                    f'"{spacing}em"': dict(letter_spacing=f"{spacing}em") for spacing in SPACINGS}),
                    index=4, note="Every character is followed by the room stated.", code="letter_spacing=…"),
                kit.section("The brackets in one line", lines(BRACKETS, 18, 2, between_brackets, {
                    f'"{trim}"': dict(text_spacing_trim=trim) for trim in TRIMS}),
                    code="text_spacing_trim=…"),
                spans=(8, 4)),
            title="At the edge of a Japanese line",
            subtitle="Red is the character a rule is about, and pale red the room that is left, in ems.",
            footer="Strict line breaking comes first: no_line_start adds to what it forbids. hanging_punctuation and "
                   "text_spacing_trim change the room round marks.")

    def draw(self):
        return self.tree
