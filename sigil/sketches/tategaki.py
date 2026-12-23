"""One Japanese paragraph in columns that read downward, with the three ways
type stands in a column: characters upright, a Latin word on its side, and
two-digit numbers set across the column, as a date is in vertical prose.

The paragraph settles one character at a time in the order it is read, down
each column and then on to the next at the left. Beside it each of the three
ways has a short column to itself.

EDIT THESE FIRST
  SIZE — the size of the paragraph's type.
  DEPTH — how far down each of its columns runs.
  SPREAD — the seconds between the first character setting out and the last.
"""

import re

from sigil import glyphs, sketch
from sigil.elements import Tree, box, canvas, column, linear, row, text
from sigil.text import InlineBox, layout

WIDTH, HEIGHT = 900, 640
SIZE, DEPTH = 30, 436
START, SPREAD = 0.18, 1.1

MINCHO = "'Hiragino Mincho ProN', 'Yu Mincho', 'Songti SC', 'Noto Serif CJK JP'"
SHELL, INDIGO, VERMILION = "#ebe7de", "#7a96ad", "#d84b37"

PASSAGE = ("縦組みの文章は、上から下へ、右から左へと流れる。平成31年12月、組版の器SigilWeaveは縦書きに対応した。"
           "字は立ち、欧文は寝る。数字は縦中横に組み、二桁のまま読ませる。行は列となり、列は右から左へ積まれてゆく。")


class Columns:
    """Text in columns from the right, every two-digit number in it standing upright across its column.

    ``styles`` are the parts of the text set apart, each with its style.
    """

    def __init__(self, words: str, size: float, depth: float, styles: dict):
        style = dict(family=MINCHO, lang="ja", size=size)
        numbers = re.findall(r"\d\d", words)
        # A number keeps one character's room down the column, and is laid there by hand.
        words = re.sub(r"\d\d", "\ufffc", words)
        spans = [(words.index(part), words.index(part) + len(part), own) for part, own in styles.items()
                 if part in words]
        body = layout(words, writing_mode="vertical-rl", height=depth, spans=spans,
                      inline_boxes=[InlineBox(0, size)] * len(numbers), **style)
        self.width = body.width
        placed = [(piece.glyphs[0].character, piece, 0, 0) for piece in glyphs.split(body)]
        slots = [at for at, character in enumerate(words) if character == "\ufffc"]
        for at, number, slot in zip(slots, numbers, body.inline_boxes):
            across = layout(number, line_height=1, spans=[(0, 2, styles.get(number, {}))], **style)
            stands = body.lines[slot.line]
            placed += [(at, piece, stands.left + (stands.width - across.width) / 2, slot.y)
                       for piece in glyphs.split(across)]
        # In the order the text is read.
        self.placed = [piece for _, *piece in sorted(placed, key=lambda entry: entry[0])]

    def draw(self, graphics, moved=lambda index: glyphs.Move()) -> None:
        """Draws every character, the one at each index ``moved`` from its place."""
        for index, (piece, x, y) in enumerate(self.placed):
            piece.draw(graphics, x, y, moved(index))


def label(words: str, size: float, ink=SHELL, tracking: float = 0, **declared):
    return text(words, size=size, ink=ink, letter_spacing=tracking, **declared)


def specimen(name: str, body):
    return column(label(name, 12, INDIGO, 2), body, gap=12, align_items="flex-start")


def short(words: str, size: float, ink=SHELL):
    return text(words, family=MINCHO, lang="ja", size=size, ink=ink, writing_mode="vertical-rl", width=46, height=140)


@sketch(size=(WIDTH, HEIGHT), capture_at=2.4)
class Tategaki:
    def setup(self):
        self.tree = Tree(WIDTH, HEIGHT, family="Helvetica", ink=SHELL, fill=linear("#161412", "#0e0d0c"))
        self.passage = Columns(PASSAGE, SIZE, DEPTH, {
            "縦組み": dict(color=VERMILION), "SigilWeave": dict(size="0.86em", color=INDIGO)})
        self.year = Columns("令和07年", 28, 140, {"07": dict(color=VERMILION)})

    def draw(self):
        since, each = self.context.clock.time - START, SPREAD / (len(self.passage.placed) - 1)

        def settling(index):
            return glyphs.enter(index, since, glyphs.Move((0, 30)), each=each, duration=0.52)

        self.tree.render(box(
            canvas(lambda graphics: self.passage.draw(graphics, settling), position="absolute", top=92, right=56,
                   width=self.passage.width, height=DEPTH),
            column(
                label("縦組み", 46, family=MINCHO, lang="ja"),
                box(width=120, height=1, fill=INDIGO),
                label("VERTICAL-RL", 15, INDIGO, 4),
                label("UTR#50 orientation, 'vert' forms,\ntate-chu-yoko digits, rotated Latin", 14, tracking=0.5,
                      width=240),
                row(specimen("UPRIGHT", short("字は立つ", 28)),
                    specimen("ROTATED", short("Latin lies", 24, INDIGO)),
                    specimen("TATE-CHU-YOKO", canvas(self.year.draw, margin_left=46 - self.year.width,
                                                     width=self.year.width, height=140)),
                    gap=34, margin_top=36),
                label("one paragraph · one writingMode · three forms", 13, "#8c8780", width=300, margin_top=32),
                position="absolute", left=64, top=88, gap=10, align_items="flex-start"),
            label("cluster-unit entrance staggers DOWN the column, columns advance right to left", 13, "#7a7570",
                  position="absolute", left=64, bottom=46),
            width="100%", height="100%"))
        return self.tree
