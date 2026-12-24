"""One passage set eight times in one measure: four ways its lines may break, and four a justified line may fill.

Every specimen is the same words in the same type, and the only thing that
differs between two columns is the declaration named above them. The tint
behind a passage is its measure, so its edge is read against that.

- ``text-wrap``: ``auto`` and ``stable`` fill each line in turn, ``pretty``
  weighs the whole paragraph at once, and ``balance`` evens the lines
  without adding one.
- ``text-justify``: ``auto`` and ``inter-word`` open the gaps between the
  words, ``inter-character`` every letter and gap alike, and ``none``
  leaves the lines at their start.

Nothing moves.

EDIT THESE FIRST
  MEASURE — the width every passage is set in; narrow it and the breaks part further.
  PASSAGE — the words every specimen sets.
"""

from sigil import glyphs, kit, sketch
from sigil.elements import Tree, canvas, rule, text
from sigil.text import layout

MEASURE = 200
PASSAGE = (
    "A line breaker decides where every line ends. Filled in turn, each line takes all it can hold; weighed "
    "together, the paragraph gives a little from one line to spare the next a ragged end."
)

PAPER, INK, TINT = "#f6f4ef", "#1d1b19", "rgb(199 77 51 / 8%)"
TYPE = dict(font_family="'Iowan Old Style', Palatino, Georgia, 'Times New Roman', serif", font_size=14,
            letter_spacing=0.2, line_height=1.365)

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(".stage", padding=(44, 48, 28)),
    rule(".content", gap=44),
    rule(".comparison", grid_auto_columns=MEASURE + 20),
    rule(".code", color=kit.PALETTE.foreground),
    rule(".well", background=PAPER, padding=10),
    rule(".passage", color=INK, background=TINT, width=MEASURE, **TYPE),
]


def passage(text_wrap="wrap", text_align="start"):
    return text(PASSAGE, text_wrap=text_wrap, text_align=text_align, classes="passage")


def spread():
    """The passage justified by its letters: each stands on from the one before by an equal share of its line's slack."""
    setting = layout(PASSAGE, width=MEASURE, text_wrap="pretty", **TYPE)
    *full, last = glyphs.split(setting, "lines")
    placed = [setting.rest(glyph) for glyph in last.glyphs]
    for line in full:
        first, end = line.glyphs[0], line.glyphs[-1]
        share = (MEASURE - end.x - end.advance) / (end.character - first.character)
        placed += [setting.rest(glyph._replace(x=glyph.x + share * (glyph.character - first.character)))
                   for glyph in line.glyphs]

    def draw(graphics):
        graphics.fill(INK)
        graphics.glyphs(setting, placed)

    return canvas(draw, height=setting.height, classes="passage")


def specimens(heading, longhand, **settings):
    """The passage under each value of one longhand, side by side."""
    return kit.section(heading, kit.comparison(
        kit.figure(kit.well(setting), code=f"{longhand}: {value.replace('_', '-')}")
        for value, setting in settings.items()))


@sketch(size=(1040, 720))
class TextWrap:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.tree.render(kit.stage(
            specimens("TEXT-WRAP", "text-wrap", auto=passage(), stable=passage(), pretty=passage("pretty"),
                      balance=passage("balance")),
            specimens("TEXT-JUSTIFY, JUSTIFIED", "text-justify", auto=passage("pretty", "justify"),
                      inter_word=passage("pretty", "justify"), inter_character=spread(), none=passage("pretty")),
            title="How the lines are set",
            subtitle="One passage, one measure: the breaker, then where a justified line spends its slack",
            footer="Each longhand is one setting of a paragraph, stated on the passage it sets.",
            ruled=True,
        ))

    def draw(self):
        return self.tree
