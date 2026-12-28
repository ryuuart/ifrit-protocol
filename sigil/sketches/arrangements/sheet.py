"""The rules of the sheet that the house look does not have."""

from sigil import kit
from sigil.elements import rule

from arrangements import called, needs
from arrangements.pen import PAPER, WARM

STYLESHEET = [
    kit.STYLESHEET,
    rule(".title", font_size=72),
    rule(".content", gap=33),
    rule(".section", gap=16),
    rule(".listing.call", font_size=11, line_height=1.3, white_space="pre-wrap", margin_bottom=-4),
    rule(".pinned, .refused", position="absolute"),
    rule(".pinned", flex_direction="row", justify_content="space-between", align_items="center", padding=(0, 6), background=PAPER, font_size=10, font_weight=700),
    rule(".refused", stroke=WARM, stroke_dasharray=(4, 3)),
    *called.STYLESHEET, *needs.STYLESHEET,
]
