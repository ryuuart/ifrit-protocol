"""How far apart Chinese and Japanese characters stand, and their columns round what is in the way.

Each setting stands in a tinted room under the call that set it. On the left is
the room within a line: beside letters and digits, the blank half of brackets
and stops by where on a line they are, and a house's own tables of the room
between two kinds of character and of what hangs past an edge. On the right the
lines run down the page: they part round a disc and a star, start beneath a
float, go round a path cut out of a flow, and go on in rows one below another.

EDIT THESE FIRST
  EM — the size of the type the rooms on the left are measured in.
  TABLE — the house's own room between two kinds, in ems.
  HUNG — how much of each mark hangs past the edges of a line.
  DISC, SEAL — where the disc and the star stand in the passage, and how large each is.
"""

from sigil import Path, kit, shapes, sketch
from sigil.elements import Tree, box, canvas, row, rule, text
from sigil.text import Flow, layout

PAPER, INK, FAINT, RED, INDIGO, ROOM = "#f6f4ef", "#1d1b19", "#615c54", "#c74d33", "#3f5a78", "#e9e4d8"
SANS = "'Helvetica Neue', Inter, Helvetica, Arial, sans-serif"
SERIF = "'Iowan Old Style', Palatino, Georgia, 'Times New Roman', serif"
MINCHO = "'Hiragino Mincho ProN', 'Hiragino Mincho Pro', 'Yu Mincho', serif"
MEASURE, GAP = 560, 14
EM = 22
TABLE = {("closing", "ideographs"): 0.25, ("ideographs", "opening"): 0.25, ("ideographs", "digits"): 0, ("ideographs", "・"): -0.25,
         ("・", "ideographs"): -0.25}
HUNG = {"-": (0, 1), ",.": (0, 1), "“”": 1}
WEDGE = Path.polygon([(0, 0), (1, 0), (1, 1)])
DISC, SEAL = (196, 58, 128), (58, 196, 92)

MIXED = "第3回のGPU展"
MARKS = "「光」「影」と「夜」。"
QUOTED = ("“The lamps, one after an\u00adoth\u00ader, were lit,” she wrote, “and the har\u00adbour stood dou\u00adble, "
          "lamp for lamp, in the wa\u00adter.”")
PASSAGE = ("縦組みの文章が障害物に出会うと、その列は頭と足に分かれる。文字は列に沿って落ちてゆき、形に触れる手前で止まり、"
           "形を過ぎたところからまた続いてゆく。除かれるのは箱ではなく形そのものだから、丸の四隅にも星の切れ込みにも字は入り込む。"
           "列は右から左へ進み、上と下に分かれたまま、次の列へと組み上がってゆく。"
           "行に対して働くものは、四分の一だけ回した列に対しても同じように働く。")

STYLESHEET = [
    kit.stylesheet(kit.DARK, plain=True),
    rule(":root", font_family="system-ui", font_variation_settings="'opsz' 17"),
    rule(".stage", padding=(44, 64, 24, 48)),
    rule(".header", gap=8),
    rule(".paper", background=PAPER, color=INK, padding=22, gap=20, line_height="normal", font_variation_settings="",
         width=MEASURE + 44),
    rule(".rule", height=1, background=FAINT),
    rule(".figure", gap=10, align_items="flex-start"),
    rule(".label", font_family=SANS, font_size=15, letter_spacing=0.6, color=RED),
    rule(".code", font_family=SANS, font_size=12.5, color=FAINT, width=MEASURE, margin_bottom=2),
    rule(".japanese", font_family=MINCHO, font_size=EM, line_height=1.5, lang="ja"),
]
CALL = [rule(".figure", gap=6), rule(".label", font_family=SANS, font_size=10.5, font_weight=400, letter_spacing=0, color=FAINT)]


def share(columns: int) -> float:
    return (MEASURE - GAP * (columns - 1)) / columns


def room(call: str, content, columns: int, **declared):
    """Something in a tinted room a share of the measure wide, over the call that set it."""
    return kit.figure(box(content, background=ROOM, width="100%", **{"padding": (8, 10), **declared}),
                      label=call, stylesheet=CALL, width=share(columns))


def japanese(call: str, words: str, columns: int = 4, **declared):
    return room(call, text(words, classes="japanese", **declared), columns)


def ruled(call: str, words: str, ems: float, columns: int = 4, **declared):
    """Text in a measure of whole characters between two hairlines, which show what stands at its edges."""
    held = box(text(words, classes="japanese", **declared), width=ems * EM + 2, border_width=(0, 1), border_color=RED)
    return room(call, held, columns, align_items="center", padding=(8, 0))


def panel(label: str, code: str, *rows):
    return kit.figure([row(each, gap=GAP, align_items="flex-end") for each in rows], label=label, code=code)


def beside_letters():
    values = [japanese(f'"{value}"', MIXED, 2, text_autospace=value)
              for value in ("normal", "no-autospace", "ideograph-alpha", "ideograph-numeric")]
    return panel("BESIDE LETTERS AND DIGITS", "text_autospace: an eighth of a Han character unless text_autospace_size says another share.",
                 values[:2], values[2:],
                 [japanese(f"text_autospace_size={size}", MIXED, 2, text_autospace_size=size) for size in (0.25, 0.5)])


def blank_halves():
    values = ("normal", "space-all", "trim-both", "trim-all", "space-first", "trim-start", "space-adjacent", "space-end")
    each = [ruled(f'"{value}"', MARKS, 5, text_spacing_trim=value) for value in values]
    return panel("THE BLANK HALF OF A MARK", "text_spacing_trim, in five characters to a line: at its start, between two marks and at its end.",
                 each[:4], each[4:])


def tables():
    words = "昭和64年「冬・春」の夜"
    return panel(
        "A HOUSE'S OWN TABLE", 'mojikumi={("closing", "ideographs"): 0.25, …}: ems between one kind and the next, nearer below 0.',
        [japanese("unstated", words, 2), japanese("mojikumi=TABLE", words, 2, mojikumi=TABLE)])


def hung():
    def quoted(call: str, **declared):
        held = box(text(QUOTED, font_family=SERIF, font_size=15, line_height=1.35, lang="en", text_align="justify", **declared),
                   width=152, border_width=(0, 1), border_color=RED)
        return room(call, held, 3, align_items="center")

    return panel("PAST THE EDGE", 'hanging_marks={"-": (0, 1), "“”": 1}: how much of each mark, before a line and after it.',
                 [quoted("unstated"), quoted("half of each", hanging_marks=dict.fromkeys(HUNG, 0.5)),
                  quoted("hanging_marks=HUNG", hanging_marks=HUNG)])


def parted():
    def standing(place, shape, colour):
        left, top, size = place
        return box(position="absolute", left=left, top=top, width=size, height=size, background=colour, border_shape=shape,
                   shape_outside="border-box", shape_margin=8, wrap_flow="both")

    passage = box(standing(DISC, shapes.circle(), RED), standing(SEAL, shapes.star(6), INDIGO),
                  text(PASSAGE, classes="japanese", font_size=19, line_height=1.7, writing_mode="vertical-rl", height=320),
                  position="relative", width="100%")
    return panel("COLUMNS THAT PART", 'wrap_flow="both" beside text(…, writing_mode="vertical-rl"): above a shape, and on beneath it.',
                 [room('shape_outside="border-box", shape_margin=8', passage, 1, padding=14)])


def beneath():
    def floated(call: str, **declared):
        stone = box(float="right", width=104, height=104, background=INDIGO, **declared)
        words = text(PASSAGE[:46], classes="japanese", font_size=16, line_height=1.6, writing_mode="vertical-rl", height=150)
        return room(call, box(stone, words, width="100%"), 2, padding=12)

    return panel("BENEATH A FLOAT", "Beside a float a column starts under it, or under the shape it states.",
                 [floated('float="right"'),
                  floated('float="right", shape_outside="polygon(…)"', border_shape=WEDGE,
                          shape_outside="polygon(0 0, 100% 0, 100% 100%)")])


def flows():
    style = dict(font_family=MINCHO, font_size=16, line_height=1.6, lang="ja")
    width, height = share(2) - 24, 190
    leaf = shapes.star(4, inner_radius=0.45, radius=58, x=127, y=89)

    def set_in(flow, words, drawn):
        made = layout(words, flow=flow, writing_mode="vertical-rl", **style)

        def draw(graphics):
            drawn(graphics)
            graphics.fill(INK)
            graphics.text(made, 0, 0)

        return canvas(draw, width=width, height=height)

    def cut(graphics):
        graphics.no_stroke()
        graphics.fill(RED)
        graphics.path(leaf)

    def between(graphics):
        graphics.stroke(FAINT)
        graphics.line(0, height / 2, width, height / 2)

    around = Flow(width, height, writing_mode="vertical-rl").exclude(leaf, 6)
    rows = Flow.columns(2, width, height, 18, writing_mode="vertical-rl")
    return panel("A FLOW THAT RUNS DOWN", 'sigil.text.Flow(width, height, writing_mode="vertical-rl"): what is cut out is where it is on the page.',
                 [room(".exclude(path, 6)", set_in(around, PASSAGE[:93], cut), 2, padding=12),
                  room("Flow.columns(2, …) is two rows", set_in(rows, PASSAGE[:84], between), 2, padding=12)])


def paper(first, *panels):
    """Panels one under another on one sheet of paper, ruled apart."""
    return box(first, ((box(classes="rule"), each) for each in panels), classes="paper")


@sketch(size=(1360, 1240))
class CjkSpacing:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.tree.render(kit.stage(
            row(paper(beside_letters(), blank_halves(), tables(), hung()), paper(parted(), beneath(), flows()),
                gap=40, align_items="flex-start"),
            title="Chinese and Japanese spacing",
            subtitle="The room between characters by CSS's words and a house's own tables, and columns round a shape"))

    def draw(self):
        return self.tree
