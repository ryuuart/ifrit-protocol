"""The rules that style the kit's pieces, as one stylesheet: roomy or close, in the house's look or a plain one.

Every class a piece carries is styled here and nowhere else, so what a
piece looks like is one rule, and a rule after these restyles it.
"""

from __future__ import annotations

from sigil.elements import Stylesheet, rule
from .look import MONO, PALETTE, SANS, Palette, measures

__all__ = ["PLAIN_STYLESHEET", "STYLESHEET", "stylesheet"]

# The lesser register of a heading, for one inside a well or on a plain sheet.
_MINOR = {"size": 11.5, "weight": 400, "family": MONO, "letter_spacing": 1.4}


def stylesheet(palette: Palette = PALETTE, *, spacious: bool = True, plain: bool = False) -> Stylesheet:
    """The rules that style every piece in a palette, given to the tree or the element the pieces stand in.

    ``spacious=False`` is a smaller title and closer margins, for a
    surface that is filled. ``plain`` is the look of a technical sheet:
    wells with square corners that hold their content at the top left, a
    small monospaced heading and a title of regular weight.
    """
    title, lead, margin, air = measures(spacious)
    edge = {"border_color": palette.rule}
    rules = Stylesheet(
        rule(":root", fill=palette.background, ink=palette.foreground, family=SANS, size=14, line_height=1.4),

        rule(".stage", width="100%", height="100%", padding=margin),
        rule(".header", margin_bottom=26, gap=8),
        rule(".title", size=title, weight=600, letter_spacing=-0.4, line_height=1.15),
        rule(".subtitle", size=lead, ink=palette.ash),
        rule(".content", flex_grow=1, flex_basis=0, min_height=0, gap=28),
        rule(".footer", margin_top=10, size=11, ink=palette.ash),
        rule(".ruled", border_width=(0, 0, 1, 0), padding_bottom=9, **edge),
        rule(".header.ruled", padding_bottom=air, margin_bottom=air),
        rule(".footer.ruled", border_width=(1, 0, 0, 0), padding_top=air, padding_bottom=0, margin_top=air),

        rule(".section", gap=12),
        rule(".heading", size=18, weight=600),
        rule(".heading.minor", **_MINOR),
        rule(".hairline", flex_grow=1, height=1, margin_left=10, align_self="center", fill=palette.rule),
        rule(".note", size=11, ink=palette.ash, max_width="36em", margin_top=4),
        rule(".comparison", display="grid", grid_auto_flow="column", grid_auto_columns="minmax(0px, 1fr)", gap=20,
             align_items="start"),
        rule(".figure", gap=8, min_width=0),
        rule(".label", size=11, letter_spacing=0.5),
        rule(".code", size=11, family=MONO, ink=palette.ash),
        rule(".caption", size=11, ink=palette.ash),
        rule(".well", fill=palette.cell, border_radius=10, overflow="hidden", gap=12, align_items="center",
             justify_content="center"),

        rule(".panel", fill=palette.cell, border_width=1, border_radius=6, padding=11, gap=8, **edge),
        rule(".titles", flex_grow=1, gap=6),
        rule(".titled", gap=10, justify_content="space-between", align_items="center"),
        rule(".eyebrow", size=9.5, family=MONO, letter_spacing=1.6, ink=palette.ash),
        rule(".title_card", align_items="flex-end"),
        rule(".notes", align_items="flex-end", gap=5, size=11, ink=palette.ash),
        rule(".instrument", gap=24, align_items="flex-start"),
        rule(".thumbnail", overflow="hidden", flex_shrink=0, border_radius=6),

        rule(".readings", gap=5),
        rule(".reading", gap=10, justify_content="space-between", align_items="center", size=11, ink=palette.ash),
        rule(".output", flex_shrink=0, family=MONO, ink=palette.figure, features="'tnum'"),
        rule(".meter", gap=4),
        rule(".gauge", width=72, height=72, flex_shrink=0, position="relative", align_items="center",
             justify_content="center", size=11),
        rule(".track", height=6, overflow="hidden", fill=palette.rule),
        rule(".bar", height="100%", fill=palette.figure),
        rule(".arc", position="absolute", inset=0, height="auto", overflow="visible"),
        rule(".scrollbar", width=8, flex_shrink=0, fill=palette.rule),
        rule(".scrollbar.horizontal", width="auto", height=8),
        rule(".thumb", flex_shrink=0, min_height=16, fill=palette.figure),
        rule(".thumb.horizontal", min_width=16, min_height=0),
        rule(".legend", gap=5),
        rule(".entry", gap=6, align_items="center"),
        rule(".swatch", width=10, height=10, flex_shrink=0),
        rule(".console", fill=palette.cell, border_width=1, border_radius=6, padding=(6, 11), gap=5, overflow="hidden",
             family=MONO, size=11, **edge),
        rule(".warn", ink=palette.warm),
        rule(".fail", ink=palette.rose),

        rule(".timeline", size=9.5),
        rule(".rail", height=6, fill=palette.rule),
        rule(".marks", height="2em", position="relative"),
        rule(".mark", position="absolute", top=0, width="20em", margin_left="-10em", align_items="center"),
        rule(".tick", width=1, height=5, flex_shrink=0, fill=palette.ash),
        rule(".tick.minor", height=3),
        rule(".ticker", min_width=0),
        rule(".run", flex_shrink=0, align_items="center", gap=10),
    )
    if not plain:
        return rules
    return Stylesheet(
        *rules,
        rule(":root", line_height=1.2),
        rule(".header", gap=6),
        rule(".title", weight=400, letter_spacing=-0.2),
        rule(".subtitle", size=min(lead, 12)),
        rule(".heading", **_MINOR),
        rule(".well", border_radius=0, align_items="stretch", justify_content="flex-start"),
        rule(".console", border_radius=0),
    )


#: The pieces' stylesheet at its roomier size, for a tree's ``stylesheet``.
STYLESHEET = stylesheet()

#: The plain look at its roomier size: square wells, a small monospaced heading, a title of regular weight.
PLAIN_STYLESHEET = stylesheet(plain=True)
