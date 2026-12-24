"""First components: draw() hands a tree its description, and the sketch moves what layout placed.

EDIT THESE FIRST
  TITLE — the heading.
  CARDS — the content and accent colours passed to one reusable function.
  card() — the layout shared by every card.
"""

from sigil import kit, motion, sketch
from sigil.elements import Tree, Element, box, canvas, row, text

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
        graphics.circle(graphics.width / 2, graphics.height / 2, graphics.height / 2)
        graphics.fill(accent)
        graphics.circle(graphics.width / 2, graphics.height / 2, graphics.height / 2 - 5)
    return draw


def card(title: str, detail: str, accent: str, entered: float) -> Element:
    return box(
        canvas(swatch(accent), width=28, height=28),
        text(title, font_size=26, font_weight=600),
        text(detail, font_size=14, color="#dce6e9", line_height=1.4),
        key=title, gap=14, padding=24, height=172, flex_grow=1, flex_basis=0,
        border_radius=16, background=accent, color="#ffffff", opacity=entered,
    )


@sketch(size=(900, 360), capture_at=1.1)
class HelloElements:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=(36, 44), gap=10,
                                 background=kit.PALETTE.background, color=kit.PALETTE.foreground, font_family=kit.SANS)

    def draw(self):
        time = self.context.clock.time
        entered = [motion.tween(time, 0.0, 1.0, "600ms", index * 0.1, "ease-out") for index in range(len(CARDS))]
        self.tree.render([
            text(TITLE, font_size=30, font_weight=600, letter_spacing=-0.4),
            text("One description. Layout is boxes, paint is the drawing verbs, motion is Python.",
                 font_size=13, color=kit.PALETTE.ash),
            row((card(*data, amount) for data, amount in zip(CARDS, entered)), gap=18, margin_top=18),
            text("Edit TITLE, CARDS or card(), then save.", font_size=11, color=kit.PALETTE.ash, margin_top="auto"),
        ])
        # Layout has put every card in its place. Each rises into it: moved
        # here, after layout and before paint, so no sibling shifts.
        for (title, _, _), amount in zip(CARDS, entered):
            self.tree.find(title).offset = (0, 16 * (1 - amount))
        return self.tree
