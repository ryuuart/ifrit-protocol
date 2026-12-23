"""Japanese composition at three boundaries: a house prohibition, a full
stop at the end of the measure, and the white between bracket pairs.

Each pair sets one text twice in columns that read downward, plain at the
left and with its rule at the right, over a gold line at the depth both are
set to. Under them one line is set solid and again with its characters
spaced.

EDIT THESE FIRST
  FACE — the faces tried for the Japanese, in order.
  SIZE — the size of the columns, which the depths are multiples of.
"""

from sigil import kit, sketch
from sigil.elements import Tree, box, row, rule, span, text

FACE = "'Hiragino Mincho ProN', 'Yu Mincho', 'Noto Serif CJK JP', serif"
INK = "#e0e3eb"
SIZE = 22

SHEET = [
    kit.PLAIN_SHEET,
    rule(".header", gap=9),
    rule(".well", padding=20),
    rule(".japanese", family=FACE, size=SIZE, ink=INK, line_height=1.5),
]

# A word joiner holds the characters on either side of it on one line.
JOINER = "\u2060"


def column(*words, depth: float, **declared):
    return text(*words, classes="japanese", writing_mode="vertical-rl", position="absolute", left=10, top=0,
                width=112, height=depth, **declared)


def paired(before, after, depth: float):
    def sample(label: str, body):
        measure = box(position="absolute", left=8, top=depth, width=116, height=1, fill=kit.PALETTE.figure)
        return box(text(label, classes="caption"), box(measure, body, position="relative", height=156),
                   width=132, gap=16)

    return kit.well(row(sample("REFERENCE", before), sample("WITH THE RULE", after), gap=24), height=226)


def tracking(spacing: float):
    return kit.well(text("文字の間に流れる白い空間", classes="japanese", size=26, line_height=1,
                         letter_spacing=f"{spacing}em"), height=104)


def closed(words: str):
    """The words with half an em taken out between each closing bracket and the opening one after it."""
    first, *rest = words.split("」「")
    return [first, *(piece for part in rest for piece in (span("」", letter_spacing="-0.5em"), "「" + part))]


def page():
    brackets = "「組版」「余白」「行間」"
    return kit.stage(
        kit.comparison(
            kit.figure(
                paired(column("日本語と組版を学ぶ。", depth=4 * SIZE),
                       column("日本語と組版を学ぶ。".replace("組", JOINER + "組"), depth=4 * SIZE), 4 * SIZE),
                label="KEEP A WORD OPENING TOGETHER", code="House rule: 組 may not start a column",
                caption="The house rule carries the preceding character forward so 組 cannot open the column."),
            kit.figure(
                # The hung stop stands past the measure, in a cell of its own.
                paired(column("文字を組む。", depth=6 * SIZE, align="end"),
                       column("文字を組む。", depth=7 * SIZE, align="end"), 6 * SIZE),
                label="LET THE FULL STOP HANG", code="End aligned · hanging::japanese()",
                caption="Both sentences align to the gold edge. With hanging, the full stop sits beyond it."),
            kit.figure(
                paired(column(brackets, depth=6 * SIZE), column(*closed(brackets), depth=6 * SIZE), 6 * SIZE),
                label="CLOSE THE BRACKET GAP", code="Closing → opening: −0.5 em",
                caption="Two half-empty bracket cells share less white. "
                        "The marks and their size stay unchanged."),
            gap=18),
        kit.comparison(
            kit.figure(tracking(0), label="FULL-WIDTH SPACING", code="tsume = 0",
                       caption="A horizontal reference at 26 px."),
            # A negative tsume opens the gaps by that much of an em.
            kit.figure(tracking(0.12), label="A TIGHTER TEXTURE", code="tsume = −0.12 em",
                       caption="Unclassified full-width gaps close in addition to bracket spacing."),
            gap=18),
        title="At the edge of a Japanese line",
        subtitle="Paired vertical settings at 22 px · gold rules mark the same measure in each pair",
        footer="Japanese locale tailoring comes first. A house table adds prohibitions; "
               "hanging and spacing tables change the room around marks.",
        ruled=True)


@sketch(size=(1100, 810), capture_at=0.05)
class CjkRules:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET)
        self.tree.render(page())

    def draw(self):
        return self.tree
