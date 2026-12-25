"""One passage set eight times in one measure: four ways its lines may break, and four a justified line may fill.

Every specimen is the same words in the same type, and the only thing that
differs between two columns is the setting named above them. Red is the room
a line's words left in the measure, drawn where it went: at the end of the
line, between its words, or between all of its letters.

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
from sigil.elements import Tree, box, canvas, rule, text
from sigil.text import layout

MEASURE = 236
PASSAGE = (
    "A line breaker decides where every line ends. Filled in turn, each line takes all it can hold; weighed "
    "together, the paragraph gives a little from one line to spare the next a ragged end."
)
INK, RED = kit.PALETTE.figure, kit.PALETTE.warm
TYPE = dict(font_family="'Iowan Old Style', Palatino, Georgia, 'Times New Roman', serif", letter_spacing=0.2, line_height=1.365)
STYLESHEET = [kit.STYLESHEET, rule(".well", padding=14, align_items="flex-start"), rule(".passage", color=INK, **TYPE)]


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


def room(setting, lines, rested, measure):
    """The room each line had to spare, where it stands in ``lines``: ``rested`` is the same lines from their start."""
    def draw(pen):
        pen.no_stroke()
        pen.fill(RED)
        for line, start in zip(lines, rested):
            foot, moved = line[0].y + 3, 0.0
            for glyph, before in zip(line, start):
                added = glyph.x - before.x - moved
                if added > 0.05:
                    pen.rect(glyph.x - added, foot, added, 3)
                moved += added
            if slack(line, measure) > 0.05:
                pen.rect(line[-1].x + line[-1].advance, foot, slack(line, measure), 3)

    return canvas(draw, position="absolute", inset=0)


def passage(text_wrap="wrap", text_align="start", size=16.5):
    """The passage as an element, over the room its lines had to spare."""
    setting, lines = lines_of(text_wrap, text_align, size)
    measure = MEASURE * size / 16.5
    return box(room(setting, lines, lines_of(text_wrap, "start", size)[1], measure),
               text(PASSAGE, text_wrap=text_wrap, text_align=text_align, font_size=size, width=measure, classes="passage"),
               position="relative")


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
        kit.figure(kit.well(setting), label=label, code=words, caption=caption) for label, words, setting, caption in shown),
        note=note, code=code)


def spared(text_wrap):
    """What the lines of the passage leave: the least and the most of the full ones, the last, and the most by which two part."""
    left = [slack(line) for line in lines_of(text_wrap)[1]]
    return min(left[:-1]), max(left[:-1]), left[-1], max(left) - min(left)


@sketch(size=(1200, 1110))
class TextWrap:
    def setup(self):
        measured = {name: spared(name) for name in ("wrap", "pretty", "balance")}
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.tree.render(kit.stage(
            kit.columns(
                kit.section("Filled in turn, or evened", kit.comparison(
                    kit.figure(kit.well(passage(value, size=23)), code=f'text_wrap="{value}"') for value in ("wrap", "balance")),
                    note="Red is the room the words left in their measure."),
                kit.section("The longest line and the shortest", kit.numeral(
                    f"{measured['balance'][-1]:.0f}", "px", caption=f"apart when they are evened, and {measured['wrap'][-1]:.0f} px "
                    "when each line is filled in turn"),
                    kit.table([(name, *(f"{value:.0f}" for value in values)) for name, values in measured.items()],
                              heads=("px to spare", "least", "most", "last line", "apart"), marked=2)),
                spans=(8, 4)),
            specimens(
                "text-wrap", "Where a line ends.", 'text(PASSAGE, text_wrap=…)',
                ("auto", 'text_wrap="wrap"', passage(), "Each line takes all it can hold."),
                ("stable", 'text_wrap="wrap"', passage(), "The same lines, each filled in turn."),
                ("pretty", 'text_wrap="pretty"', passage("pretty"), "The whole paragraph is weighed at once."),
                ("balance", 'text_wrap="balance"', passage("balance"), "As many lines, each as near the others as can be.")),
            specimens(
                "text-justify", "What becomes of the room at its end.", 'text(PASSAGE, text_wrap="pretty", text_align=…)',
                ("auto", 'text_align="justify"', passage("pretty", "justify"), "It is shared between the words."),
                ("inter-word", 'text_align="justify"', passage("pretty", "justify"), "The same, which is what auto comes to."),
                ("inter-character", "graphics.glyphs(setting, placed)", by_letters(), "It is shared between all the letters."),
                ("none", 'text_align="start"', passage("pretty"), "It is left at the end.")),
            title="How the lines are set",
            subtitle="One passage in one measure: where its lines break, and then where a line spends what it has to spare.",
            footer="Each is one setting of a paragraph, stated on the passage it sets",
        ))

    def draw(self):
        return self.tree
