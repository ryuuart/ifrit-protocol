"""A page written the way HTML writes one: a function that returns the tree.

The file has no class and no decorator. describe(ctx) returns the page at
the sketch's time, and it is called again at every step; the page changes
only where the tree does.

EDIT THESE FIRST
  STEPS — the list the page reads out.
  describe() — the tree itself.
"""

from sigil import configure, kit
from sigil.compose import article, div, h2, li, p, ul

STEPS = [
    "Write a function that returns a tree.",
    "Declare the frame with configure().",
    "Save the file; the page redraws.",
]

configure(size=(900, 460), capture_at=1.0, background=kit.PALETTE.ground, stylesheet=kit.STYLESHEET)


def describe(ctx):
    filled = min(ctx.time / 1.5, 1.0)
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
        subtitle="describe(ctx) returns the page at a time.",
    )
