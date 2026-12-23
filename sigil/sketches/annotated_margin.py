"""Things that stand beside a text and reserve no room in it, each placed from the type as it was laid out.

A number stands under each of the first words, a note and its leader beside
each line, a rule under the passage as wide as its lines come to, and a bar
under each word of a line whose words rise in turn, filled as far as the
word has come.

EDIT THESE FIRST
  MEASURE — the width the passage is set to; every number and note follows the new wrap.
  GUTTER — how far the notes stand off the text.
  EACH, LASTS — how far apart the words set out, and how long each takes.
"""

import re

from sigil import color, glyphs, motion, sketch, text as typesetting
from sigil.elements import Tree, box, paint, row, rule, text

WIDTH, HEIGHT = 1100, 760
MEASURE, GUTTER = 430, 26
LEFT, TOP = 300, 150
LEADER = GUTTER - 6
START, EACH, LASTS = 0.2, 0.09, 0.42

PAPER, INK, MARK, HOT = "#f8f7f5", "#1b1d21", "#31678b", "#c7492d"
FAINT = color.with_alpha(INK, 0.6)
SERIF = "'Iowan Old Style', Palatino, Georgia, 'Times New Roman', serif"
GROTESQUE = "'Helvetica Neue', Inter, Helvetica, Arial, sans-serif"

PASSAGE = ("Marginalia stand beside a text and reserve nothing. Each note here is placed from the line it names, "
           "so a change of measure carries every one of them to wherever its line went.")
BEATS = "A marker placed from a beat agrees with the letters by construction."
WORDS = [word.span() for word in re.finditer(r"\S+", PASSAGE)][:6]

# How far the serif reaches over a baseline and under it, as shares of its size.
EM = typesetting.layout("x", family=SERIF, size=1)
ASCENT, DESCENT = EM.baseline, EM.height - EM.baseline
SIZE, SMALLER, LEADING = 19, 17, 1.55  # The passage's lines stand this many times the face's own height apart.

SHEET = [
    rule(":root", family=SERIF, size=SIZE, ink=INK, fill=PAPER),
    rule(".note", family=GROTESQUE, size=10, ink=FAINT),
    rule(".heading", letter_spacing=1.8),
    rule(".range", letter_spacing=0.4),
]


def annotate(graphics, placed) -> None:
    """The numbers under the first words, a note beside every line, and the rule under them all."""
    lines = placed.text.lines
    graphics.no_stroke()
    graphics.text_font(GROTESQUE, 8.5)
    graphics.text_style(letter_spacing=0.4)
    graphics.text_align("left", "top")
    graphics.fill(MARK)
    for word in glyphs.split(placed.text, "words")[:len(WORDS)]:
        foot = lines[word.glyphs[0].line].baseline + DESCENT * SIZE
        graphics.text(str(word.index + 1), word.box.x, foot + 5)
    graphics.rect(0, round(lines[-1].baseline + DESCENT * SIZE + 14), max(line.width for line in lines), 1)
    graphics.text_align("right", "top")
    graphics.fill(FAINT)
    for index, line in enumerate(lines):
        top = round(line.baseline - ASCENT * SIZE)
        graphics.text(f"line {index} · baseline {int(placed.bounds[1] + line.baseline)}", -GUTTER - LEADER - 8, top)
        graphics.rect(-GUTTER - LEADER, top, LEADER, 1)


def cascade(time: float):
    """The words rising in turn, and over them a bar under each, filled as far as the word has come."""
    def draw(graphics, placed) -> None:
        words = glyphs.split(placed.text, "words")
        graphics.no_stroke()
        graphics.fill(placed.ink)
        for word in words:
            word.draw(graphics, move=glyphs.enter(word.index, time, glyphs.Move((0, 14)), each=EACH, duration=LASTS))
        for word in words:
            foot = round(placed.text.lines[word.glyphs[0].line].baseline + DESCENT * SMALLER + 5)
            come = motion.tween(time, 0, 1, LASTS, motion.stagger(word.index, EACH))
            for share, tint in ((1, color.with_alpha(HOT, 0.12)), (come, HOT)):
                graphics.fill(tint)
                graphics.rect(word.box.x, foot, (word.box.width - 2) * share, 3)
    return draw


def at(left, top, element):
    return box(element, position="absolute", left=left, top=top)


@sketch(size=(WIDTH, HEIGHT), capture_at=1.0)
class AnnotatedMargin:
    def setup(self):
        self.tree = Tree(WIDTH, HEIGHT, sheet=SHEET)

    def draw(self):
        time = self.context.clock.time - START
        self.tree.render([
            at(52, 44, box(
                text("Beside the text", classes="note", size=26, ink=INK),
                text("Notes follow the words and lines they describe, without changing the passage's layout.",
                     classes="note", size=12, width=570),
                gap=6)),
            # A line is opened half over the type and half under it: set lower by the half under, all of it is over.
            at(LEFT, TOP + (LEADING - 1) / 2 * EM.height * SIZE,
               text(PASSAGE, width=MEASURE, line_height=LEADING * EM.height, paint=[paint.content, annotate])),
            at(LEFT, HEIGHT - 255, text("FOLLOWING THE ENTRANCE", classes="note heading", ink=HOT)),
            at(LEFT, HEIGHT - 210, text(BEATS, size=SMALLER, width=MEASURE, paint=cascade(time))),
            at(788, TOP, box(
                text("WORD RANGES", classes="note heading", ink=MARK),
                text("Each marker follows its word. The range counts UTF-16 units from the start of the passage.",
                     classes="note", size=11),
                box((row(text(index, classes="note range", ink=MARK, width=18),
                         text(f"{start}–{end}", classes="note range", ink=INK), gap=14)
                     for index, (start, end) in enumerate(WORDS, 1)), gap=7),
                width=250, gap=10)),
            at(52, HEIGHT - 34, text("a sibling annotation reserves nothing and lags a frame; a reading that must "
                                     "never lag is part of the text", classes="note", letter_spacing=0.2)),
        ])
        return self.tree
