"""What the sheet adds to the look of the house."""

from sigil import kit
from sigil.elements import rule

from marked_text.marks import INK, PAPER, RED, ROSE
from marked_text.passage import FACE

BODY = dict(font_family=FACE, font_size=14.5, line_height=1.5)

STYLESHEET = [
    kit.STYLESHEET,
    rule(".title", font_size=72),
    rule(".content", gap=40),
    rule(".section", gap=18),
    rule(".caption", font_size=11.5),
    rule(".well", padding=16),
    rule(".body", color=INK, **BODY),
    rule(".field", position="relative", width="100%"),
    rule(".marker", position="absolute", background=ROSE, border_radius=2),
    rule(".card", background=kit.PALETTE.cell, padding=(10, 12), gap=2, transition="background 1.1s ease-in-out"),
    rule(".card.lit", background=RED),
    rule(".ring", position="absolute", border=(3, "solid", PAPER), border_radius="999px", width=22, height=22, align_items="center", justify_content="center"),
    rule(".listing", font_size=11, line_height=1.42),
]
