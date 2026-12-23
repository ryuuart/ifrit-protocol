"""A starter sketch: three cards laid out in a row, a wave the pen draws every
frame, and a number that counts, all on one page and one clock.

EDIT THESE FIRST
  CARDS — the words and the colour of each card.
  SPEED — how fast the wave swells and the middle card rises, in radians a second.
  wave() — what the pen draws in its well.
"""

from math import sin

from sigil import kit, sketch
from sigil.elements import Tree, box, row, rule, text

CARDS = [
    ("01 / MAKE", "Edit", "A colour, a curve, a word.", "#f4baa5"),
    ("02 / TRY", "Save", "Your canvas follows along.", "#bfdadf"),
    ("03 / PLAY", "Repeat", "Keep the part you love.", "#dbe6b4"),
]
SPEED = 1.6
DARK = "#253b40"

SHEET = [
    kit.SHEET,
    rule(":root", size=11, line_height="normal"),
    rule(".stage", padding=(42, 48, 32)),
    rule(".header", margin_bottom=32),
    rule(".title", weight=400, line_height="normal"),
    rule(".subtitle", size=12),
    rule(".footer", margin_top=32),
    rule(".card", flex_grow=1, height=150, padding=24, gap=10, border_radius=18, ink=DARK),
    rule(".figure", gap=12),
    rule(".label", size=20, letter_spacing=0),
    rule(".well", height=174, border_radius=18, gap=8),
]


def eyebrow(words):
    """A small spaced line in the ink of whatever it stands in, not the one the kit gives it."""
    return text(words, classes="eyebrow", ink=None)


def card(step, title, note, colour, **declared):
    return box(eyebrow(step), text(title, size=28), text(note), classes="card", fill=colour, **declared)


def wave(time):
    def draw(pen):
        middle = pen.height / 2
        pen.no_fill()
        pen.stroke("#587075")
        pen.stroke_weight(1)
        pen.line(24, middle, pen.width - 24, middle)
        pen.stroke("#bee1d5")
        pen.stroke_weight(3)
        pen.begin_shape()
        for x in range(24, int(pen.width) - 23, 4):
            pen.vertex(x, middle + sin(x * 0.03 + time * 2) * pen.height * 0.28 * sin(time * SPEED))
        pen.end_shape()
    return draw


@sketch(size=(1000, 700), capture_at=1.0)
class Hello:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET)

    def draw(self):
        time = self.context.clock.time
        make, attempt, play = CARDS
        self.tree.render(kit.stage(
            row(card(*make), card(*attempt, translate_y=-3 * sin(time * SPEED)), card(*play), gap=18),
            row(
                kit.figure(kit.well(wave(time), fill=DARK), label="A line with a little life.",
                           caption="Draw every frame with the pen.", flex_grow=1),
                kit.figure(kit.well(text(25 * int(time), size=64), eyebrow("and counting")),
                           label="A value that changes.", caption="Update only when data changes.", width=240),
                gap=24),
            title="Hello, Grimoire.",
            subtitle="Start with a shape. Give it a rhythm. Make it your own.",
            footer="Open hello_cards.py  ·  change a colour or a word  ·  save to reload",
        ))
        return self.tree
