"""Japanese set in columns that read downward, written on one glyph at a
time from the top of the rightmost column.

The text is set once with ``writing_mode="vertical-rl"``: characters and
kana stand upright, the Latin name and the year lie on their side, and
the brackets and full stops are the forms the face drew for a column.
Every glyph is then placed where the layout rests it, a little late and a
little high until its turn comes.

EDIT THESE FIRST
  TEXT — what is written. FACE — the faces tried for it, in order.
  COLUMN — how long a column may be.
  PACE — how many glyphs arrive each second.
"""

from sigil import Transform, color, kit, motion, sketch
from sigil import text as typesetting

WIDTH, HEIGHT = 960, 600
COLUMN = 440
PACE = 60

FACE = "'Hiragino Mincho ProN', 'Yu Mincho', 'Noto Serif CJK JP', 'Noto Serif JP', serif"
TEXT = (
    "吾輩は猫である。名前はまだ無い。どこで生れたかとんと見当がつかぬ。"
    "何でも薄暗いじめじめした所でニャーニャー泣いていた事だけは記憶している。"
    "吾輩はここで始めて「人間」というものを見た。"
    "Natsume Sōsekiが1905年に書き始めた小説の書き出しである。"
)


@sketch(size=(WIDTH, HEIGHT), capture_at=4.0)
class TextVertical:
    def draw(self):
        canvas = self.context.canvas
        canvas.clear(kit.PALETTE.background)
        time = self.context.clock.time
        canvas.text_font(FACE, 27)
        canvas.text_style(line_height=1.75)
        layout = canvas.text_layout(TEXT, writing_mode="vertical-rl", height=COLUMN)
        right, top = WIDTH - 88, (HEIGHT - COLUMN) / 2

        # A hairline to the left of every column, as ruled paper has.
        canvas.no_fill()
        canvas.stroke(kit.PALETTE.rule)
        canvas.stroke_weight(1)
        for column in layout.lines:
            edge = right - layout.width + column.left
            canvas.line(edge, top, edge, top + COLUMN)

        placed = []
        for order, glyph in enumerate(layout.glyphs):
            arrived = motion.clamp((time * PACE - order) / 6)
            if arrived <= 0:
                break
            eased = 1 - (1 - arrived) ** 3
            rest = layout.rest(glyph)
            placed.append(typesetting.PlacedGlyph(
                rest.run, rest.index,
                Transform.translate(0, -14 * (1 - eased)) @ rest.transform,
                color.with_alpha(kit.PALETTE.foreground, eased)))
        canvas.glyphs(layout, placed, right - layout.width, top)
