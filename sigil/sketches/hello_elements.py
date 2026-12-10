"""First components: draw() hands a composer a tree, and the sketch moves what layout placed.

EDIT THESE FIRST
  TITLE — the heading.
  CARDS — the content and accent colours passed to one reusable function.
  card() — the layout shared by every card.
"""

from sigil import kit, motion, sketch
from sigil.elements import Composer, Element, box, canvas, row, text

TITLE = "Hello, Elements."
CARDS = [
    ("Describe", "A Python function returns an element.", "#356c69"),
    ("Lay out", "Boxes are placed as flex rows, columns and grids.", "#536b9c"),
    ("Paint", "Each element paints where it stands, or where you move it.", "#aa674e"),
]


def swatch(accent: str):
    def draw(graphics):
        graphics.no_stroke()
        graphics.fill("#ffffff")
        graphics.circle(graphics.width / 2, graphics.height / 2, graphics.height)
        graphics.fill(accent)
        graphics.circle(graphics.width / 2, graphics.height / 2, graphics.height - 10)
    return draw


def card(title: str, detail: str, accent: str, entered: float) -> Element:
    return box(
        canvas(swatch(accent), width=28, height=28),
        text(title, size=26, weight=600),
        text(detail, size=14, ink="#dce6e9", line_height=1.4),
        key=title, gap=14, padding=24, height=172, flex_grow=1, flex_basis=0,
        border_radius=16, fill=accent, ink="#ffffff", opacity=entered,
    )


@sketch(size=(900, 360), capture_at=1.1)
class HelloElements:
    def setup(self):
        self.composer = Composer(*self.context.size, padding=(36, 44), gap=10,
                                 fill=kit.PALETTE.ground, ink=kit.PALETTE.ink, family=kit.SANS)

    def draw(self):
        time = self.context.clock.time
        entered = [motion.tween(time, 0.0, 1.0, "600ms", index * 0.1, "ease-out") for index in range(len(CARDS))]
        self.composer.render([
            text(TITLE, size=30, weight=600, letter_spacing=-0.4),
            text("One description. Layout is boxes, paint is the drawing verbs, motion is Python.",
                 size=13, ink=kit.PALETTE.ash),
            row((card(*data, amount) for data, amount in zip(CARDS, entered)), gap=18, margin_top=18),
            text("Edit TITLE, CARDS or card(), then save.", size=11, ink=kit.PALETTE.ash, margin_top="auto"),
        ])
        # Layout has put every card in its place. Each rises into it: moved
        # here, after layout and before paint, so no sibling shifts.
        for (title, _, _), amount in zip(CARDS, entered):
            self.composer.find(title).offset = (0, 16 * (1 - amount))
        return self.composer
