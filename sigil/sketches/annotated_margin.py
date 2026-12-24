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

SIZE, SMALLER, LEADING = 19, 17, 1.55  # The passage's lines stand this many times the face's own height apart.
# The face's own line height, as a share of its size.
NATURAL = typesetting.layout("x", font_family=SERIF, font_size=1).height

STYLESHEET = [
    rule(":root", font_family=SERIF, font_size=SIZE, color=INK, background=PAPER),
    rule(".note", font_family=GROTESQUE, font_size=10, color=FAINT),
    rule(".heading", letter_spacing=1.8),
    rule(".range", letter_spacing=0.4),
]


def annotate(graphics, placed) -> None:
    """The numbers under the first words, a note beside every line, and the rule under them all."""
    lines = placed.text.lines
    graphics.no_stroke()
    graphics.text_font(GROTESQUE, 8.5)
    graphics.text_style(letter_spacing=0.4, line_height="normal")
    graphics.text_align("left", "top")
    graphics.fill(MARK)
    for word in glyphs.split(placed.text, "words")[:len(WORDS)]:
        line = lines[word.glyphs[0].line]
        graphics.text(str(word.index + 1), word.bounds.x, line.baseline + line.descent + 5)
    graphics.rect(0, round(lines[-1].baseline + lines[-1].descent + 14), max(line.width for line in lines), 1)
    graphics.text_align("right", "top")
    graphics.fill(FAINT)
    for index, line in enumerate(lines):
        top = round(line.baseline - line.ascent)
        graphics.text(f"line {index} · baseline {int(placed.bounds[1] + line.baseline)}", -GUTTER - LEADER - 8, top)
        graphics.rect(-GUTTER - LEADER, top, LEADER, 1)


def meter(time: float):
    """A bar under each word, filled as far as the word has come."""
    def draw(graphics, placed) -> None:
        graphics.no_stroke()
        for word in glyphs.split(placed.text, "words"):
            foot = round(word.bounds.y + word.bounds.height + 5)
            come = motion.tween(time, 0, 1, LASTS, motion.stagger(word.index, EACH))
            for share, tint in ((1, color.with_alpha(HOT, 0.12)), (come, HOT)):
                graphics.fill(tint)
                graphics.rect(word.bounds.x, foot, (word.bounds.width - 2) * share, 3)
    return draw


def at(left, top, element):
    return box(element, position="absolute", left=left, top=top)


@sketch(size=(WIDTH, HEIGHT), capture_at=1.0)
class AnnotatedMargin:
    def setup(self):
        self.tree = Tree(WIDTH, HEIGHT, stylesheet=STYLESHEET)

    def draw(self):
        time = self.context.clock.time - START
        self.tree.render([
            at(52, 44, box(
                text("Beside the text", classes="note", font_size=26, color=INK),
                text("Notes follow the words and lines they describe, without changing the passage's layout.",
                     classes="note", font_size=12, width=570),
                gap=6)),
            # A line is opened half over the type and half under it: set lower by the half under, all of it is over.
            at(LEFT, TOP + (LEADING - 1) / 2 * NATURAL * SIZE,
               text(PASSAGE, width=MEASURE, line_height=LEADING * NATURAL, paint=[paint.content, annotate])),
            at(LEFT, HEIGHT - 255, text("FOLLOWING THE ENTRANCE", classes="note heading", color=HOT)),
            at(LEFT, HEIGHT - 210, text(
                BEATS, font_size=SMALLER, width=MEASURE, by="words", paint=[paint.content, meter(time)],
                move=lambda word: glyphs.enter(word.index, time, glyphs.Move((0, 14)), each=EACH, duration=LASTS))),
            at(788, TOP, box(
                text("WORD RANGES", classes="note heading", color=MARK),
                text("Each marker follows its word. The range counts characters from the start of the passage.",
                     classes="note", font_size=11),
                box((row(text(index, classes="note range", color=MARK, width=18),
                         text(f"{start}–{end}", classes="note range", color=INK), gap=14)
                     for index, (start, end) in enumerate(WORDS, 1)), gap=7),
                width=250, gap=10)),
            at(52, HEIGHT - 34, text("an annotation reserves nothing; what must make room for itself is set in the "
                                     "text", classes="note", letter_spacing=0.2)),
        ])
        return self.tree
