"""One passage set eight times in one measure: four ways its lines may break, and four a justified line may fill.

Every specimen is the same words in the same type, and the only thing that
differs between two columns is the setting named above them. Red is the room
a line's words left in the measure, drawn where it went: at the end of the
line, between its words, or between all of its letters. Above them the
first and the last way of breaking stand large, with how long each line is.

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
from sigil.elements import Tree, box, canvas, row, rule, span, text
from sigil.text import layout

MEASURE = 236
PASSAGE = (
    "A line breaker decides where every line ends. Filled in turn, each line takes all it can hold; weighed "
    "together, the paragraph gives a little from one line to spare the next a ragged end."
)
INK, RED, GREY = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.cool
TYPE = dict(font_family="'Iowan Old Style', Palatino, Georgia, 'Times New Roman', serif", letter_spacing=0.2, line_height=1.365)
STYLESHEET = [kit.STYLESHEET, rule(".well", padding=14, align_items="flex-start"), rule(".passage", color=INK, **TYPE),
              rule(".passage.same", color=GREY)]


def lines_of(text_wrap="wrap", text_align="start", size=16.5):
    """The passage as it is laid out, and the glyphs of each of its lines."""
    setting = layout(PASSAGE, width=MEASURE * size / 16.5, text_wrap=text_wrap, text_align=text_align, font_size=size, **TYPE)
    return setting, [line.glyphs for line in glyphs.split(setting, "lines")]


def slack(line, measure=MEASURE):
    """How much of the measure a line leaves."""
    return measure - line[-1].x - line[-1].advance


def spread(line):
    """A line justified by its letters: each stands on from the one before by an equal share of the slack."""
    share = slack(line) / (line[-1].character - line[0].character)
    return [glyph._replace(x=glyph.x + share * (glyph.character - line[0].character)) for glyph in line]


def room(setting, lines, rested, measure, thick=1.5):
    """The room each line had to spare, where it stands in ``lines``: ``rested`` is the same lines from their start."""
    def draw(pen):
        pen.no_stroke()
        pen.fill(RED)
        for line, start in zip(lines, rested):
            foot, moved = line[0].y + 3, 0.0
            for glyph, before in zip(line, start):
                added = glyph.x - before.x - moved
                if added > 0.05:
                    pen.rect(glyph.x - added, foot, added, thick)
                moved += added
            if slack(line, measure) > 0.05:
                pen.rect(line[-1].x + line[-1].advance, foot, slack(line, measure), thick)

    return canvas(draw, position="absolute", inset=0)


def passage(text_wrap="wrap", text_align="start", size=16.5, thick=1.5, same=False):
    """The passage as an element, over the room its lines had to spare; grey where it comes to the ``same`` as the one before."""
    setting, lines = lines_of(text_wrap, text_align, size)
    measure = MEASURE * size / 16.5
    return box(room(setting, lines, lines_of(text_wrap, "start", size)[1], measure, thick),
               text(PASSAGE, text_wrap=text_wrap, text_align=text_align, font_size=size, width=measure,
                    classes="passage same" if same else "passage"),
               position="relative")


def measured(text_wrap):
    """The passage set large, with how long each of its lines is, in the units of the small settings, at their end."""
    size = 20.5
    setting, lines = lines_of(text_wrap, size=size)
    ends = box((text(f"{(line[-1].x + line[-1].advance) * 16.5 / size:.0f}", classes="caption", color=RED if text_wrap == "balance" else GREY,
                     position="absolute", right=0, top=line[0].y - 12) for line in lines), width=30, position="relative")
    return row(passage(text_wrap, size=size, thick=3), ends, align_items="stretch", width="100%", justify_content="space-between")


def spares():
    """What each line leaves, a bar for every line: filled in turn in grey, evened in red."""
    def draw(pen):
        pen.no_stroke()
        pen.text_style(kit.SANS, 11)

        def said(line, filled, evened, top):
            for words, color, align, x in ((line, INK, "left", 0), (filled, INK, "right", pen.width - 60), (evened, RED, "right", pen.width)):
                pen.fill(color)
                pen.text_align(align)
                pen.text(words, x, top + 11)

        said("line", "wrap", "balance", 0)
        for at, (filled, evened) in enumerate(zip(lines_of("wrap")[1], lines_of("balance")[1]), 1):
            pen.fill(GREY)
            pen.rect(32, at * 15 + 2, slack(filled), 5)
            pen.fill(RED)
            pen.rect(32, at * 15 + 7, slack(evened), 5)
            said(f"{at}", f"{slack(filled):.0f}", f"{slack(evened):.0f}", at * 15)

    return canvas(draw, height=8 * 15)


def by_letters():
    """The passage with every full line spread by hand, for a text is justified between its words alone."""
    setting, lines = lines_of("pretty")
    placed = [*map(spread, lines[:-1]), lines[-1]]

    def draw(pen):
        pen.fill(INK)
        pen.glyphs(setting, [setting.rest(glyph) for line in placed for glyph in line])

    return box(room(setting, placed, lines, MEASURE), canvas(draw, width=MEASURE, height=setting.height),
               position="relative")


def specimens(heading, note, code, *shown):
    return kit.section(heading, kit.comparison(
        kit.figure(kit.well(setting), label=[label, "    ", span(words, font_family=kit.MONO, font_size=11, font_weight=400, color=GREY)], caption=caption)
        for label, words, setting, caption in shown), note=note, code=code)


@sketch(size=(1200, 1122))
class TextWrap:
    def setup(self):
        filled, evened = (slack(lines_of(value)[1][-1]) for value in ("wrap", "balance"))
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.tree.render(kit.stage(
            kit.columns(
                kit.section("Filled in turn, or evened", kit.comparison(
                    kit.figure(kit.well(measured(value), padding=(26, 14)), code=f'text_wrap="{value}"') for value in ("wrap", "balance")),
                    note=f"Red is the room the words left in their measure; at the right, how long each line is, of {MEASURE}."),
                kit.section("What the last line leaves", kit.numeral(
                    f"{evened:.0f}", "px", caption=f"of {MEASURE} when the lines are evened, and {filled:.0f} px when each is filled in turn"),
                    spares(), code='text_wrap="balance"', gap=16),
                spans=(8, 4)),
            specimens(
                "text-wrap", "Where a line ends.", 'text(PASSAGE, text_wrap=…)',
                ("auto", '"wrap"', passage(), "Each line takes all it can hold."),
                ("stable", '"wrap"', passage(same=True), "The same as auto."),
                ("pretty", '"pretty"', passage("pretty"), "The whole paragraph is weighed at once."),
                ("balance", '"balance"', passage("balance"), "As many lines, each as near the others as can be.")),
            specimens(
                "text-justify", "What becomes of the room at its end.", 'text(PASSAGE, text_wrap="pretty", text_align=…)',
                ("auto", '"justify"', passage("pretty", "justify"), "It is shared between the words."),
                ("inter-word", '"justify"', passage("pretty", "justify", same=True), "The same as auto."),
                ("inter-character", "placed by hand", by_letters(), "It is shared between all the letters."),
                ("none", '"start"', passage("pretty"), "It is left at the end.")),
            title="How the lines are set",
            subtitle="One passage in one measure: where its lines break, and then where a line spends what it has to spare.",
            footer="Each is one setting of a paragraph, stated on the passage it sets",
        ))

    def draw(self):
        return self.tree
