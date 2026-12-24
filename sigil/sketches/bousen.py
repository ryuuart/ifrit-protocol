"""What a Japanese column carries besides its characters: a line down the
right of a phrase and one down the left of another, a wash over a third,
and a note in the margin whose leader ends at the phrase it is about.

A short text beside the passage arrives one column at a time, from the
right, while the line at its side stands still. At the left a run of
punctuation is set twice, the second time in the forms the face keeps for
a column, and along the foot each way of marking a phrase has a column to
itself.

EDIT THESE FIRST
  SIZE — the size of the passage's type; its columns and their marks follow it.
  DEPTH — how far down its columns run, which decides where they break.
  VERMILION, INDIGO — the inks of the line at the right and the line at the left.
  EACH — the seconds between one column of the short text setting out and the next.
"""

from sigil import color, glyphs, sketch
from sigil import text as typesetting
from sigil.elements import Tree, box, column, linear_gradient, paint, row, rule, text

WIDTH, HEIGHT = 900, 640
SIZE, DEPTH = 27, 430
START, EACH, LASTS = 0.22, 0.21, 0.52

INK, FAINT, VERMILION, INDIGO = "#1d1b19", "#6f6a60", "#bd3227", "#314d67"
WASH = color.with_alpha(INDIGO, 0.13)
MINCHO = "'Hiragino Mincho ProN', 'Yu Mincho', 'Songti SC', 'Noto Serif CJK JP'"

PASSAGE = ("縦組みの本文にも、傍線を引くことができる。線は列の右に立ち、約物は列の心に寄る。"
           "小書きの仮名は縦の形に替わり、列は右から左へ組み上がってゆく。")
# Marks drawn at the middle of a column, each in the room its ink needs, and small kana cut for a column.
COLUMN_FORMS = '"valt", "vpal", "vkna"'

STYLESHEET = [
    rule(":root", font_family="Helvetica", font_size=10, line_height=1, color=FAINT,
         background=linear_gradient("#f5f1e8", "#efeae0")),
    rule(".mincho", font_family=MINCHO, lang="ja", color=INK),
    rule(".vertical", line_height=1.5),
    rule(".note", font_size=11),
]


def rooms(layout, phrase: str):
    """The room a phrase takes in each column it stands in, as wide as its characters: x, y, width, height."""
    start = layout.text.index(phrase)
    held = {}
    for piece in glyphs.split(layout):
        if start <= piece.glyphs[0].character < start + len(phrase):
            held.setdefault(piece.glyphs[0].line, []).append(piece.bounds)
    for index, bounds in held.items():
        line, top = layout.lines[index], bounds[0].y
        yield (line.baseline - line.descent, top, line.ascent + line.descent,
               bounds[-1].y + bounds[-1].height - top)


def band(phrase: str, ink, side: str = "over", thickness: float = 2):
    """A line at the ``"left"`` or ``"right"`` of a phrase, or a wash ``"over"`` it."""
    def draw(graphics, placed):
        graphics.no_stroke()
        graphics.fill(ink)
        for x, y, width, height in rooms(placed.text, phrase):
            left = {"left": x - thickness, "right": x + width, "over": x}[side]
            graphics.rect(left, y, width if side == "over" else thickness, height)
    return draw


def mark(phrase: str, words, reach: float = 168, drop: float = 42):
    """A note in the margin left of a phrase, over a leader that runs to the phrase's edge."""
    def draw(graphics, placed):
        places = list(rooms(placed.text, phrase))
        left, top = min(place[0] for place in places) - reach, min(place[1] for place in places)
        graphics.no_stroke()
        graphics.fill(VERMILION)
        graphics.rect(left, top + drop, reach, 1)
        graphics.fill(FAINT)
        graphics.text_align("left", "top")
        graphics.text(words, left, top)
    return draw


def vertical(words: str, size: float, *marks, **declared):
    """Japanese in columns from the right, with its marks drawn under the characters."""
    return text(words, classes="mincho vertical", font_size=size, writing_mode="vertical-rl",
                paint=[*marks, paint.content], **declared)


def specimen(name: str, body, width: float, gap: float, **declared):
    return column(text(name, width=width, **declared), body, gap=gap, align_items="flex-start")


def punctuation(name: str, **declared):
    # Every mark keeps its full room unless the face itself is asked to take some back.
    body = vertical("「あっ」、。", 26, height=156, margin_left=3, text_spacing_trim="space-all", **declared)
    return specimen(name, body, 96, 10, classes="note", color=INDIGO, letter_spacing=1.5)


def banded(name: str, *how):
    return specimen(name, vertical("傍線例", 18, band("傍線例", *how), height=62, margin_left=1), 132, 8,
                    font_size=9, letter_spacing=0.6)


@sketch(size=(WIDTH, HEIGHT), capture_at=2.6)
class Bousen:
    def setup(self):
        self.tree = Tree(WIDTH, HEIGHT, stylesheet=STYLESHEET)
        self.note = typesetting.layout(
            "mark() — anchored to the phrase,\nnot to a coordinate", font_family="Helvetica", font_size=10,
            line_height=1, width=150,
            spans=[(0, 7, {"font_size": 11, "letter_spacing": 1, "color": VERMILION})])

    def draw(self):
        since = self.context.clock.time - START
        self.tree.render([
            vertical(PASSAGE, SIZE,
                     band("傍線", VERMILION, "right", 2.5), band("約物", INDIGO, "left"), band("小書きの仮名", WASH),
                     mark("列は右から左へ", self.note),
                     position="absolute", top=96, right=60, height=DEPTH),
            column(
                text("傍線", classes="mincho", font_size=44),
                box(width=120, height=1, background=VERMILION),
                text("THE COLUMN'S FURNITURE", font_size=13, color=INDIGO, letter_spacing=3),
                text("a band beside the column, not beneath a\nline · a mark on the phrase it names",
                     font_size=13, color=INK, letter_spacing=0.4, width=260),
                row(punctuation("AS THE FACE GIVES IT"),
                    punctuation("valt · vpal · vkna", color=VERMILION, font_feature_settings=COLUMN_FORMS),
                    gap=30, margin_top=30),
                text("The same punctuation, twice. The second column requests the face's vertical forms.",
                     classes="note", width=220, margin_top=11),
                position="absolute", left=64, top=92, gap=10, align_items="flex-start"),
            vertical("列ごとに文字が現れる。右から左へ。", 21, band("右から左へ", VERMILION, "right"),
                     position="absolute", right=428, top=150, height=300, color=INDIGO, by="lines",
                     move=lambda line: glyphs.enter(line.index, since, glyphs.Move((0, 18)), each=EACH,
                                                    duration=LASTS)),
            text("One column per beat.\nThe sideline remains fixed while the letters arrive.", classes="note",
                 position="absolute", left=330, top=450, width=155),
            row(banded("UNDERLINE · RIGHT", VERMILION, "right", 2.5), banded("OVERLINE · LEFT", INDIGO, "left"),
                banded("HIGHLIGHT · PITCH", WASH), gap=26, position="absolute", left=64, top=512),
            text("the entrance beats over COLUMNS · a band is beside the column, never beneath a line",
                 font_size=12, position="absolute", left=64, top=HEIGHT - 44),
        ])
        return self.tree
