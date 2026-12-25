"""The rules that style the kit's pieces, as one stylesheet, on paper or in another palette, roomy or close.

Every class a piece carries is styled here and nowhere else, so what a
piece looks like is one rule, and a rule after these restyles it. A colour
in a rule is a variable with the palette's own behind it, so that a dark
field turns what stands in it by stating the variables anew.
"""

from __future__ import annotations

from dataclasses import asdict

from sigil.color import rgba
from sigil.elements import Stylesheet, rule, var
from .look import DARK, MONO, PALETTE, SANS, Palette, measures

__all__ = ["PLAIN_STYLESHEET", "STYLESHEET", "stylesheet"]


def stylesheet(palette: Palette = PALETTE, *, spacious: bool = True, plain: bool = False) -> Stylesheet:
    """The rules that style every piece in a palette, given to the tree or the element the pieces stand in.

    ``spacious=False`` is a smaller title and closer margins, for a
    surface that is filled. ``plain`` has a well hold its content at the
    top left, where it is otherwise at the centre.
    """
    title, long_title, longer_title, lead, margin, air = measures(spacious)
    ink, ash, field, hair, accent = (var(f"kit-{name}", getattr(palette, name))
                                     for name in ("foreground", "ash", "cell", "rule", "warm"))
    small = {"font_size": 11, "color": ash}
    # What frames a sheet is in the look's face, whatever face the sheet itself is in.
    face = {"font_family": SANS, "font_variation_settings": "normal"}
    # Figures that stand under one another, or change where they stand, are all of one width.
    figures = {"font_variant_numeric": "tabular-nums"}
    return Stylesheet(
        rule(":root", background=palette.background, color=palette.foreground, font_family=SANS, font_size=13,
             line_height=1.3),

        # The sheet.
        rule(".stage", width="100%", height="100%", padding=margin),
        rule(".header", margin_bottom=20),
        # The line of titles is a gutter longer than the sheet is wide, so that a third of it is four of the twelve
        # columns with the gutter after them. The title takes all that the subtitle leaves.
        rule(".title_row", flex_direction="row", flex_wrap="wrap", align_items="flex-end", row_gap=6, margin_right=-20),
        rule(".title", flex_grow=10_000, padding_right=20, font_size=title, font_weight=700, letter_spacing="-0.045em", line_height=0.95,
             margin_left="-0.015em", **face),
        rule(".title.long", font_size=long_title),
        rule(".title.longer", font_size=longer_title),
        rule(".title.minor", flex_grow=0, font_size=22, letter_spacing="-0.02em", line_height=1.1, margin_left=0,
             padding_right=0),
        rule(".subtitle", flex_grow=1, flex_basis="33.3333%", padding_right=20, font_size=lead, **face),
        rule(".content", flex_grow=1, flex_basis=0, min_height=0, gap=24),
        rule(".footer", margin_top=10, **small, **face),
        rule(".ruled", border_width=(0, 0, 1, 0), border_color=hair, padding_bottom=9),
        rule(".header.ruled", border_width=(0, 0, 3, 0), border_color=ink, padding_bottom=air - 4, margin_bottom=air),
        rule(".footer.ruled", border_width=(1, 0, 0, 0), padding_top=air - 5, padding_bottom=0, margin_top=air),
        rule(".columns", display="grid", grid_template_columns="repeat(12, minmax(0px, 1fr))", column_gap=20, row_gap=20),
        rule(".column", min_width=0, gap=20),

        # Its parts.
        rule(".section", border_width=(3, 0, 0, 0), border_color=ink, padding_top=8, gap=12),
        rule(".section.minor", border_width=(1, 0, 0, 0), padding_top=7, gap=8),
        rule(".head", flex_direction="row", flex_wrap="wrap", align_items="baseline", column_gap=10, row_gap=2),
        rule(".heading", font_size=15, font_weight=700, letter_spacing="-0.01em", **face),
        rule(".heading.minor", font_size=12.5, letter_spacing=0),
        rule(".note", flex_grow=1, font_size=12, color=ash, **face),
        rule(".comparison", display="grid", grid_auto_flow="column", grid_auto_columns="minmax(0px, 1fr)", gap=20,
             align_items="start"),
        rule(".figure", gap=8, min_width=0),
        rule(".label", font_size=12.5, font_weight=500, line_height=1.2, **face),
        rule(".code", font_family=MONO, line_height=1.25, **small),
        rule(".code.far", margin_left="auto", padding_left=14),
        rule(".code.under", margin_bottom=-4),
        rule(".caption", **small, **face),
        # At least as wide as for a figure, so that the names after several stand under one another, one after an i too.
        rule(".index", align_self="baseline", min_width="1.5em", text_align="center", padding=(1, 5), font_size=10.5,
             font_weight=700, background=ink,
             color=var("kit-background", palette.background), **face),
        # A number stands a unit out of its line above and below, so that a row that has one is no higher than another.
        rule(".tag", flex_direction="row", align_items="baseline", gap=8, margin=(-1, 0)),
        rule(".well", background=field, overflow="hidden", gap=12,
             align_items="stretch" if plain else "center", justify_content="flex-start" if plain else "center"),
        rule(".dark", background=DARK.background, color=DARK.foreground, border_color=DARK.rule,
             variables={**{f"kit-{name}": color for name, color in asdict(DARK).items()}, "kit-axis": _axis(DARK)}),

        rule(".panel", background=field, padding=12, gap=8),
        rule(".titles", flex_grow=1, gap=4),
        rule(".titled", gap=10, justify_content="space-between", align_items="baseline"),
        rule(".eyebrow", font_size=10.5, color=ash, **face),
        rule(".title_card", align_items="flex-end"),
        rule(".notes", align_items="flex-end", gap=3, **small),
        rule(".instrument", gap=20, align_items="flex-start"),
        rule(".thumbnail", overflow="hidden", flex_shrink=0),

        # What it says of its values.
        rule(".listing", font_family=MONO, font_size=14, line_height=1.5, white_space="pre"),
        rule(".numeral", gap=4),
        rule(".number", font_size=168, font_weight=700, letter_spacing="-0.03em", line_height=0.8, color=accent,
             padding=(6, 0), **figures, **face),
        rule(".number.long", font_size=132),
        rule(".number.minor", font_size=34, font_weight=500, letter_spacing="-0.02em", line_height=1, color=ink, padding=0),
        rule(".number.unit", font_size=34, font_weight=500, letter_spacing="-0.02em", line_height=1, padding=0),
        rule(".number.minor.unit", font_size=17),
        # The last words of a table beside a figure stand on the line its digits stand on.
        rule(".aside", flex_grow=1, flex_basis=0, min_width=0, margin=(0, 0, 0, 36)),
        rule(".table", display="grid", align_items="stretch", font_size=12, line_height="16px", **figures, **face),
        rule(".cell", padding=(5, 0), border_width=(1, 0, 0, 0), border_color=hair),
        rule(".cell.measured", padding_left=14, text_align="right"),
        rule(".cell.measured.left", text_align="left"),
        rule(".cell.heads", padding=(0, 0, 5), border_width=0, **small),
        rule(".cell.heads.measured", padding_left=14),
        # What is grey in a row, its code and its captions, is in the accent where the row is.
        rule(".cell.marked", color=accent, font_weight=700, variables={"kit-ash": accent}),
        # A plot is given its colours as variables, which it reads where it stands: on a dark field, those of the field.
        rule(".chart", font_size=10.5, line_height=1.2, color=ink, variables={
            "chart-axis": var("kit-axis", _axis(palette)), "chart-words": ash, "chart-marked": accent,
            "chart-second": var("kit-cool", palette.cool), "chart-third": var("kit-sky", palette.sky)}, **figures, **face),
        rule(".readings", gap=5, **small),
        rule(".reading", gap=10, justify_content="space-between", align_items="baseline"),
        rule(".output", flex_shrink=0, font_weight=500, color=ink, **figures),
        rule(".strip", height=26),
        rule(".meter", gap=5, **small),
        rule(".gauge", width=72, height=72, flex_shrink=0, position="relative", align_items="center",
             justify_content="center", font_size=12),
        rule(".track", height=5, position="relative", overflow="hidden", background=hair),
        rule(".bar", height="100%", background=accent),
        # The parts of a bar stand side by side with the ground between them, and the track is what they leave of it.
        rule(".track.parts", flex_direction="row", gap=1, height=10, background="transparent"),
        rule(".part", flex_basis=0, height="100%"),
        rule(".bar.second", background=ink),
        rule(".bar.third", background=var("kit-sky", palette.sky)),
        rule(".part.rest", background=hair),
        rule(".arc", position="absolute", inset=0, height="auto", overflow="visible"),
        rule(".dial", width=72, height=72, flex_shrink=0, position="relative"),
        rule(".round", position="absolute", inset=0),
        rule(".hand", position="absolute", left="50%", top="50%", width="50%", height=3, margin_top=-1.5,
             transform_origin="0 50%", background=accent),
        rule(".dimension", align_items="center", gap=3, font_size=11, line_height=1.2, **figures, **face),
        rule(".dimension.vertical", flex_direction="row", gap=7),
        # Its line fills the box it is laid between two points by, and its length stands out of that box on either side.
        rule(".dimension.between", position="absolute", justify_content="flex-end", white_space="nowrap"),
        rule(".dimension.between.vertical", justify_content="flex-start"),
        rule(".span", height=9, align_self="stretch", flex_shrink=0),
        rule(".span.vertical", width=9, height="auto"),
        rule(".scrollbar", width=5, flex_shrink=0, background=hair),
        rule(".scrollbar.horizontal", width="auto", height=5),
        rule(".thumb", flex_shrink=0, min_height=16, background=ink),
        rule(".thumb.horizontal", min_width=16, min_height=0),
        rule(".legend", gap=5),
        rule(".entry", gap=7, align_items="center"),
        rule(".swatch", width=10, height=10, flex_shrink=0),
        rule(".console", background=field, padding=(9, 12), gap=5, overflow="hidden", font_family=MONO, font_size=11),
        rule(".warn", color=accent),
        rule(".fail", color=accent, font_weight=700),

        rule(".timeline", font_size=10.5, position="relative"),
        rule(".rail", height=1, background=ink),
        rule(".marks", height="2em", position="relative"),
        rule(".mark", position="absolute", top=0, width="20em", margin_left="-10em", align_items="center", gap=2),
        rule(".mark.first", margin_left=0, align_items="flex-start"),
        rule(".mark.last", margin_left="-20em", align_items="flex-end"),
        rule(".tick", width=1, height=6, flex_shrink=0, background=ink),
        rule(".tick.minor", height=4),
        rule(".now", position="absolute", top=-7, width=3, height=15, margin_left=-1.5, background=accent),
        rule(".ticker", min_width=0),
        rule(".run", flex_shrink=0, align_items="center", gap=10),
    )


def _axis(palette: Palette) -> str:
    """The colour of the axis under a chart: the ink, and where that is light, a grey the lines over it stand out from."""
    return palette.ash if sum(rgba(palette.foreground)[:3]) > sum(rgba(palette.background)[:3]) else palette.foreground


#: The pieces' stylesheet at its roomier size, for a tree's ``stylesheet``.
STYLESHEET = stylesheet()

#: The same, with what a well holds at its top left.
PLAIN_STYLESHEET = stylesheet(plain=True)
