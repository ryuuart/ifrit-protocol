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

from dataclasses import replace

from sigil import glyphs, sketch
from sigil.elements import Tree, box, column, linear_gradient, row, span, text
from sigil.text import layout

WIDTH, HEIGHT = 900, 640
SIZE, DEPTH = 30, 436
START, SPREAD = 0.18, 1.1

MINCHO = "'Hiragino Mincho ProN', 'Yu Mincho', 'Songti SC', 'Noto Serif CJK JP'"
SHELL, INDIGO, VERMILION = "#ebe7de", "#7a96ad", "#d84b37"

PASSAGE = (span("縦組み", color=VERMILION), "の文章は、上から下へ、右から左へと流れる。平成31年12月、組版の器",
           span("sigil.text", font_size="0.86em", color=INDIGO), "は縦書きに対応した。字は立ち、欧文は寝る。"
           "数字は縦中横に組み、二桁のまま読ませる。行は列となり、列は右から左へ積まれてゆく。")

# How wide a number of two digits is, in ems: it is set in the room of one character, and let out to this.
ACROSS = max(1, layout("00", font_family=MINCHO, lang="ja", font_size=1).width)


def let_out(piece):
    """A number at its own width across the column, and any other character as it is set."""
    return glyphs.Move(scale=(ACROSS if len(piece.glyphs) == 2 else 1, 1))


def vertical(*words, size: float, **declared):
    """Text in columns from the right, every two-digit number in it standing upright across its column."""
    return text(*words, font_family=MINCHO, lang="ja", font_size=size, writing_mode="vertical-rl",
                text_combine_upright="digits 2", move=let_out, **declared)


def label(words: str, size: float, ink=SHELL, tracking: float = 0, **declared):
    return text(words, font_size=size, color=ink, letter_spacing=tracking, **declared)


def specimen(name: str, body):
    return column(label(name, 12, INDIGO, 2), body, gap=12, align_items="flex-start")


def short(*words, size: float = 28, ink=SHELL):
    return vertical(*words, size=size, color=ink, width=46, height=140)


@sketch(size=(WIDTH, HEIGHT), capture_at=2.4)
class Tategaki:
    def setup(self):
        self.tree = Tree(WIDTH, HEIGHT, font_family="Helvetica", color=SHELL,
                         background=linear_gradient("#161412", "#0e0d0c"))

    def draw(self):
        since = self.context.clock.time - START

        def settling(graphics, placed):
            for piece in glyphs.split(placed.text):
                # The two digits of a number settle one after the other.
                for place, glyph in enumerate(piece.glyphs):
                    arriving = glyphs.enter(glyph.character + place, since, glyphs.Move((0, 30)), total=SPREAD,
                                            count=len(placed.text.text), duration=0.52)
                    replace(piece, glyphs=(glyph,)).draw(graphics, move=let_out(piece) + arriving)

        self.tree.render(box(
            vertical(*PASSAGE, size=SIZE, paint=settling, position="absolute", top=92, right=56, height=DEPTH),
            column(
                label("縦組み", 46, font_family=MINCHO, lang="ja"),
                box(width=120, height=1, background=INDIGO),
                label("VERTICAL-RL", 15, INDIGO, 4),
                label("UTR#50 orientation, 'vert' forms,\ntate-chu-yoko digits, rotated Latin", 14, tracking=0.5,
                      width=240),
                row(specimen("UPRIGHT", short("字は立つ")),
                    specimen("ROTATED", short("Latin lies", size=24, ink=INDIGO)),
                    specimen("TATE-CHU-YOKO", short("令和", span("07", color=VERMILION), "年")),
                    gap=34, margin_top=36),
                label("one paragraph · one writing_mode · three forms", 13, "#8c8780", width=300, margin_top=32),
                position="absolute", left=64, top=88, gap=10, align_items="flex-start"),
            label("each letter enters after the one above it, and each column after the one to its right", 13, "#7a7570",
                  position="absolute", left=64, bottom=46),
            width="100%", height="100%"))
        return self.tree
