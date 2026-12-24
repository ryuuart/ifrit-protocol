"""A page written the way HTML writes one: the whole tree, handed over at every frame.

draw() builds the page at the sketch's time and hands it to the page it
holds; the page changes only where the tree does.

EDIT THESE FIRST
  STEPS — the list the page reads out.
  tree() — the tree itself.
"""

from sigil import kit, sketch
from sigil.page import Page, article, div, h2, li, p, ul
from sigil.compositor import solid, stack

STEPS = [
    "Write a function that returns a tree.",
    "Declare the frame with @sketch.",
    "Save the file; the page redraws.",
]

def tree(time):
    filled = min(time / 1.5, 1.0)
    return kit.page(
        article(
            h2("A page is a function of time."),
            p("Like a document in a browser, the tree is the whole program: "
              "boxes, text and lists, laid out and drawn by the page."),
            ul((li(step) for step in STEPS), margin=0, padding_left=20),
            div(div(width=f"{filled * 100}%", height=8, background="#8bd0bd"),
                height=8, border_radius=4, background="#ffffff22", overflow="hidden"),
            display="flex", flex_direction="column", gap=14,
        ),
        title="Hello, page.",
        subtitle="draw() hands the page its tree at a time.",
    )


@sketch(size=(900, 460), capture_at=1.0)
class PageOfTime:
    def setup(self):
        self.page = Page(*self.context.size, stylesheet=kit.PAGE_STYLESHEET)

    def draw(self):
        self.page.render(tree(self.context.clock.time))
        return stack(solid(kit.PALETTE.background), self.page)
