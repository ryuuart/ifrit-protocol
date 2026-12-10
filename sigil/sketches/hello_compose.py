"""A first page: draw() hands the page a tree, CSS lays it out.

EDIT THESE FIRST
  TITLE — the page heading.
  CARDS — the content and accent colours passed to one reusable function.
  card() — the layout shared by every card.
"""

from sigil import kit, motion, sketch
from sigil.compose import Element, Page, column, h2, p, row
from sigil.compositor import solid, stack

TITLE = "Hello, Compose."
CARDS = [
    ("Describe", "A Python function returns an element.", "#356c69"),
    ("Compose", "The kit supplies the page and its look.", "#536b9c"),
    ("Animate", "The entrance is a function of time.", "#aa674e"),
]


def card(title: str, detail: str, accent: str, t: float, delay: float = 0.0) -> Element:
    entered = motion.tween(t, 0.0, 1.0, "600ms", delay, "ease-out")
    return column(
        h2(title, font_size=26),
        p(detail, font_size=14, color="#dce6e9"),
        gap=14, padding=24, height=172, flex="1 1 0", border_radius=16, color="#ffffff",
        background=f"linear-gradient(135deg, {accent}, #172b36)",
        opacity=entered, translate=(0, 16 * (1 - entered)),
    )


@sketch(size=(900, 360), capture_at=1.1)
class HelloCompose:
    def setup(self):
        self.page = Page(*self.context.size, stylesheet=kit.STYLESHEET)

    def draw(self):
        time = self.context.clock.time
        self.page.render(kit.page(
            row((card(*data, time, index * 0.1) for index, data in enumerate(CARDS)), gap=18),
            title=TITLE,
            subtitle="One description. Layout, type and paint are CSS; motion is Python.",
            footer_text="Edit TITLE, CARDS or card(), then save.",
        ))
        return stack(solid(kit.PALETTE.ground), self.page)
