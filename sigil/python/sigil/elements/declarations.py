"""The table of declarations: every one an element may state, by its name, with what may be written for it.

It is what an editor knows of them, and nothing here runs. The keywords of
the calls that make elements, of a rule and of a span, and the attributes a
thing is changed by, are two views of this table, and both are written out
from it, in ``_declared.py``, by ``python/make_declared.py``: a declaration is
added or retyped here, and that is run. What a value comes to, and which are
refused, is said where each is read, in :data:`~sigil.elements.style.READ`
and by the layout.

A name whose every value is one of a few words lists them, and another word
assigned is marked. One that takes more than its words, such as two of them
side by side, takes any text and lists the ones to complete. A signal or a
computed of text is taken for either, since what it will hold is not known
where it is written.

These are settings of a box layout and of the kinds this package offers. A
layout and a kind of an author's own declare names this table does not have.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any, Literal, Protocol, TypeAlias, TypeVar

from sigil import compositor
from sigil._laid import Laid
from sigil._native import Gradient, Image, Path, Pattern
from sigil.motion import Easing
from sigil.shapes import CornerShape
from sigil.signals import Readable
from sigil.text import TabStop
from . import outline
from .shadow import Shadow
from .stroke import Stroke
from .variable import Var

__all__ = ["OfElements", "OfImages", "OfSpans", "OfTexts", "OfType"]

Value = TypeVar("Value")

#: A value as an element may be given it: itself, a signal or a computed of it, a variable, or ``None`` for nothing said.
Live: TypeAlias = Value | Readable[Value | None] | Var | None
#: One of a few words, or a signal or a computed of text.
Word: TypeAlias = Value | Readable[Value | None] | Readable[str | None] | Var | None
#: One value of a list, which may be live or a variable by itself.
Part: TypeAlias = Value | Readable[Value] | Var
#: One value, or several in a list.
Several: TypeAlias = Live[Value | Sequence[Part[Value]]]

Number: TypeAlias = Live[float]
#: A number, or text that says it as CSS does.
NumberText: TypeAlias = Live[float | str]
#: A number of the surface's units, or text with a unit: ``"12px"``, ``"12pt"``, ``"1.5em"``, ``"0.75rem"``, ``"50%"``.
Length: TypeAlias = Live[float | str]
#: A length, or up to four of them for the sides or the corners.
Lengths: TypeAlias = Several[float | str]
#: A number of radians, or text such as ``"45deg"``.
Angle: TypeAlias = Live[float | str]
#: A place in a box, across and then down: ``"left bottom"``, ``("50%", 0)``.
Point: TypeAlias = Live[str | Sequence[Part[float | str]]]
Text: TypeAlias = Live[str]
#: Other declarations by their names, in force for a moment of the element's own.
Moment: TypeAlias = Live[Mapping[str, object]]


class Maker(Protocol):
    """What makes a picture when it is painted, such as a tree, a page, a world or a video."""

    def _paint(self, *given: Any, **named: Any) -> Any: ...


#: A colour as text or three or four numbers, or what a graphics paints with.
_Paint: TypeAlias = (str | Sequence[float] | Gradient | Image | Pattern | compositor.Node | Maker
                     | tuple[str, float, float])
#: A paint, or one laid against the box: a gradient of this package's, or a function of the box's width and height.
_Fill: TypeAlias = _Paint | Laid | Callable[[float, float], object]
_Filter: TypeAlias = str | Callable[..., object]
_Line = Literal["none", "solid", "dashed", "dotted", "double"]

Paint: TypeAlias = Live[_Paint]
Paints: TypeAlias = Several[_Paint]
Fills: TypeAlias = Several[_Fill]
Shadows: TypeAlias = Several[Shadow]
Strokes: TypeAlias = Several[Stroke | _Fill]
Filters: TypeAlias = Several[_Filter]
Mask: TypeAlias = Live[str | _Fill]
Shape: TypeAlias = Live[outline.Shape]
#: A width, a style and a colour in any order: ``"1px solid red"``, ``(1, "solid", "red")``.
Border: TypeAlias = Several[float | _Paint]
LineStyle: TypeAlias = Word[_Line]
Blend: TypeAlias = Live[Literal[
    "normal", "multiply", "screen", "overlay", "darken", "lighten", "color-dodge", "color-burn", "hard-light",
    "soft-light", "difference", "exclusion", "hue", "saturation", "color", "luminosity"] | str]
Time: TypeAlias = Several[float | str]
Overflow: TypeAlias = Word[Literal["visible", "hidden", "clip", "scroll"]]
AlignItems: TypeAlias = Live[Literal[
    "normal", "stretch", "center", "start", "end", "flex-start", "flex-end", "self-start", "self-end", "baseline"] | str]
AlignSelf: TypeAlias = Live[Literal[
    "auto", "normal", "stretch", "center", "start", "end", "flex-start", "flex-end", "self-start", "self-end",
    "baseline"] | str]
AlignContent: TypeAlias = Live[Literal[
    "normal", "stretch", "center", "start", "end", "flex-start", "flex-end", "space-between", "space-around",
    "space-evenly"] | str]
#: A multiple of the size of the type, or a length as text.
LineHeight: TypeAlias = Live[Literal["normal"] | float | str]
#: A width and a colour in either order.
TextStroke: TypeAlias = Several[Stroke | float | _Paint]
MaskSize: TypeAlias = Live[Literal["auto", "cover", "contain"] | float | str | Sequence[Part[float | str] | None]]
Turn: TypeAlias = Live[Literal["auto", "reverse"] | float | str]
#: How much an element grows, how much it shrinks and the size it does so from.
Flex: TypeAlias = Live[Literal["auto", "none", "initial"] | float | str | Sequence[Part[float | str]]]
Count: TypeAlias = Live[Literal["auto"] | float]
#: The colour of what is drawn beside the letters, which is no paint.
LineColor: TypeAlias = Live[Literal["currentcolor"] | str | Sequence[float]]
#: The colour behind the words of a span, which is no paint.
Shade: TypeAlias = Live[str | Sequence[float]]
#: Where a tab goes on to: a length, or that with what stands there and what fills the gap.
_Stop: TypeAlias = TabStop | float | str | Sequence[float | str]
Stops: TypeAlias = Live[Sequence[Part[_Stop]]]
#: The least and the most of each thing that gives in a justified line.
Limits: TypeAlias = Live[Mapping[str, Sequence[float]]]
#: The room between two characters, by the kind before and the one after it.
Rooms: TypeAlias = Live[Mapping[tuple[str, str], float] | Sequence[tuple[str, str, float]]]
#: The share of its width a mark stands past an edge by: one, or that before a line and that after it.
Shares: TypeAlias = Live[Mapping[str, float | Sequence[float]] | Sequence[tuple[str, float, float]]]

# The table. A declaration is called ``float``, so the number of that name is written in none of the types below, nor
# is any other name a declaration has: such a type is one of the names above.


class OfType:
    """The type and the colour a stretch of text is set in, which a span states too."""

    color: Paint
    font_family: Text
    font_feature_settings: Text
    font_kerning: Word[Literal["auto", "normal", "none", "optical"]]
    font_optical_sizing: Word[Literal["auto", "none"]]
    font_size: Length
    font_smooth: Word[Literal["auto", "never"]]
    font_stretch: Number
    font_style: Live[Literal["normal", "italic", "oblique", "oblique 20deg"] | str]
    font_synthesis: Live[Literal["none", "weight", "style", "weight style"] | str]
    font_variant_caps: Word[Literal["normal", "small-caps", "all-small-caps", "petite-caps", "all-petite-caps", "unicase",
                                    "titling-caps"]]
    font_variant_east_asian: Live[Literal["normal", "jis78", "jis83", "jis90", "jis04", "simplified", "traditional",
                                          "full-width", "proportional-width", "ruby"] | str]
    font_variant_emoji: Word[Literal["normal", "text", "emoji", "unicode"]]
    font_variant_ligatures: Live[Literal[
        "normal", "none", "common-ligatures", "no-common-ligatures", "discretionary-ligatures",
        "no-discretionary-ligatures", "historical-ligatures", "no-historical-ligatures", "contextual",
        "no-contextual"] | str]
    font_variant_numeric: Live[Literal[
        "normal", "lining-nums", "oldstyle-nums", "proportional-nums", "tabular-nums", "diagonal-fractions",
        "stacked-fractions", "ordinal", "slashed-zero"] | str]
    font_variant_position: Word[Literal["normal", "sub", "super"]]
    font_variation_settings: Text
    font_weight: Number
    horizontal_scale: Number
    hyphenate_character: Live[Literal["auto"] | str]
    hyphenate_limit_chars: Live[Literal["auto"] | int | str]
    initial_letter_wrap: Word[Literal["none", "first", "all"]]
    lang: Text
    letter_spacing: Length
    line_break: Word[Literal["auto", "loose", "normal", "strict", "anywhere"]]
    line_height: LineHeight
    overflow_wrap: Word[Literal["normal", "break-word", "anywhere"]]
    ruby_align: Word[Literal["space-around", "space-between", "center", "start"]]
    ruby_overhang: Word[Literal["auto", "spaces", "none"]]
    ruby_position: Word[Literal["alternate", "over", "under"]]
    tab_size: NumberText
    text_autospace: Live[Literal["normal", "no-autospace", "ideograph-alpha", "ideograph-numeric"] | str]
    text_autospace_size: Number
    text_combine_upright: Live[Literal["none", "all", "digits 2"] | str]
    text_decoration: Live[Literal["none", "underline", "overline", "line-through", "underline line-through"] | str]
    text_decoration_color: LineColor
    text_decoration_line: Live[Literal["none", "underline", "overline", "line-through", "underline line-through"] | str]
    text_decoration_skip_ink: Word[Literal["auto", "none", "all"]]
    text_decoration_style: Word[Literal["solid", "double", "dotted", "dashed", "wavy"]]
    text_decoration_thickness: Live[Literal["auto", "from-font"] | float | str]
    text_emphasis: Live[Literal["none", "dot", "circle", "double-circle", "triangle", "sesame", "open"] | str]
    text_emphasis_color: LineColor
    text_emphasis_position: Live[Literal["over", "under", "over right", "over left", "under right", "under left"] | str]
    text_emphasis_style: Live[Literal["none", "dot", "circle", "double-circle", "triangle", "sesame", "open"] | str]
    text_orientation: Word[Literal["mixed", "upright", "sideways"]]
    text_spacing_trim: Live[Literal[
        "normal", "space-all", "trim-both", "trim-all", "space-start", "space-first", "trim-start", "space-adjacent",
        "trim-adjacent", "space-end", "allow-end", "trim-end"] | str]
    text_transform: Live[Literal["none", "capitalize", "uppercase", "lowercase", "full-width", "full-size-kana"] | str]
    text_underline_offset: Live[Literal["auto"] | float | str]
    text_underline_position: Live[Literal["auto", "from-font", "under", "left", "right"] | str]
    text_wrap_mode: Word[Literal["wrap", "nowrap"]]
    white_space: Live[Literal["normal", "nowrap", "pre", "pre-wrap", "pre-line", "break-spaces"] | str]
    white_space_collapse: Word[Literal["collapse", "preserve", "preserve-breaks", "break-spaces"]]
    word_break: Word[Literal["normal", "break-all", "keep-all"]]
    word_spacing: Length


class OfSpans:
    """What a span alone may state: how it stands against the text it is in, and the colour behind it."""

    background: Shade
    initial_letter: Live[Literal["normal"] | float | str]
    vertical_align: Live[Literal["baseline", "sub", "super", "text-top", "text-bottom", "middle", "top", "bottom"]
                         | float | str]


class OfElements:
    """What an element of any kind may state beside its type."""

    # Where it stands and how large it is.
    align_content: AlignContent
    align_items: AlignItems
    align_self: AlignSelf
    aspect_ratio: NumberText
    bottom: Length
    box_sizing: Word[Literal["border-box", "content-box"]]
    clear: Word[Literal["none", "left", "right", "both"]]
    column_gap: Length
    display: Word[Literal["flex", "grid", "block", "flow-root", "none"]]
    flex: Flex
    flex_basis: Length
    flex_direction: Word[Literal["row", "column", "row-reverse", "column-reverse"]]
    flex_grow: NumberText
    flex_shrink: NumberText
    flex_wrap: Word[Literal["nowrap", "wrap", "wrap-reverse"]]
    float: Word[Literal["none", "left", "right"]]
    gap: Lengths
    grid_auto_columns: Lengths
    grid_auto_flow: Live[Literal["row", "column", "dense", "row dense", "column dense"] | str]
    grid_auto_rows: Lengths
    grid_column: Lengths
    grid_column_end: NumberText
    grid_column_start: NumberText
    grid_row: Lengths
    grid_row_end: NumberText
    grid_row_start: NumberText
    grid_template_columns: Lengths
    grid_template_rows: Lengths
    height: Length
    inset: Lengths
    justify_content: AlignContent
    justify_items: AlignItems
    justify_self: AlignSelf
    left: Length
    margin: Lengths
    margin_bottom: Length
    margin_left: Length
    margin_right: Length
    margin_top: Length
    max_height: Length
    max_width: Length
    min_height: Length
    min_width: Length
    overflow: Overflow
    overflow_x: Overflow
    overflow_y: Overflow
    padding: Lengths
    padding_bottom: Length
    padding_left: Length
    padding_right: Length
    padding_top: Length
    position: Word[Literal["static", "relative", "absolute", "fixed", "sticky"]]
    right: Length
    row_gap: Length
    shape_margin: Length
    shape_outside: Live[Literal["none", "margin-box", "border-box", "padding-box", "content-box"] | str | outline.Shape]
    top: Length
    width: Length
    wrap_flow: Word[Literal["auto", "both", "start", "end", "clear"]]
    z_index: NumberText

    # Its box.
    background: Fills
    background_blend_mode: Several[str]
    border: Border
    border_bottom: Border
    border_bottom_color: Paint
    border_bottom_style: LineStyle
    border_bottom_width: Length
    border_color: Paints
    border_left: Border
    border_left_color: Paint
    border_left_style: LineStyle
    border_left_width: Length
    border_radius: Lengths
    border_right: Border
    border_right_color: Paint
    border_right_style: LineStyle
    border_right_width: Length
    border_shape: Shape
    border_style: Live[_Line | str | Sequence[Part[_Line]]]
    border_top: Border
    border_top_color: Paint
    border_top_style: LineStyle
    border_top_width: Length
    border_width: Lengths
    box_shadow: Shadows
    corner_shape: Several[CornerShape | str]
    outline: Border
    outline_color: Paint
    outline_offset: Length
    outline_style: LineStyle
    outline_width: Length
    stroke: Strokes
    stroke_align: Word[Literal["center", "inside", "outside"]]
    stroke_corners: Length
    stroke_dasharray: Lengths
    stroke_dashoffset: Length
    stroke_end: Number
    stroke_linecap: Word[Literal["butt", "round", "square"]]
    stroke_linejoin: Word[Literal["miter", "round", "bevel"]]
    stroke_miterlimit: Number
    stroke_start: Number
    stroke_width: Length

    # It and what it holds as one group.
    backdrop_filter: Filters
    blur: Length
    filter: Filters
    mask_image: Mask
    mask_mode: Word[Literal["alpha", "luminance"]]
    mask_size: MaskSize
    mix_blend_mode: Blend
    opacity: Number

    # Where it is painted from where the layout put it.
    offset_distance: Length
    offset_path: Live[Path | str]
    offset_rotate: Turn
    rotate: Angle
    scale: Number
    scale_x: Number
    scale_y: Number
    skew_x: Angle
    skew_y: Angle
    transform_origin: Point
    translate_x: Length
    translate_y: Length

    # What it hands down beside its type.
    direction: Word[Literal["ltr", "rtl"]]
    hanging_marks: Shares
    hanging_punctuation: Live[Literal["none", "first", "last", "allow-end", "force-end"] | str]
    hyphenate_limit_lines: Word[Literal["no-limit"] | int]
    hyphenate_limit_zone: Length
    image_rendering: Word[Literal["auto", "pixelated"]]
    justification_limits: Limits
    last_line_indent: Length
    line_height_step: Length
    line_margin: Lengths
    mojikumi: Rooms
    no_line_end: Text
    no_line_start: Text
    paint_order: Live[Literal["normal", "fill", "stroke"] | str]
    pointer_events: Word[Literal["auto", "none"]]
    tab_stops: Stops
    text_align: Word[Literal["start", "center", "end", "left", "right", "justify"]]
    text_align_last: Word[Literal["auto", "start", "center", "end", "left", "right", "justify"]]
    text_box_edge: Live[Literal["auto", "text", "cap alphabetic", "ex alphabetic"] | str]
    text_indent: Length
    text_justify: Word[Literal["auto", "none", "inter-word", "inter-character"]]
    text_shadow: Shadows
    text_stroke: TextStroke
    variables: Live[Mapping[str, object]]

    # How it changes.
    ending_style: Moment
    starting_style: Moment
    transition: Time
    transition_behavior: Several[Literal["normal", "allow-discrete"]]
    transition_delay: Time
    transition_duration: Time
    transition_property: Several[str]
    transition_timing_function: Several[str | Easing]


class OfTexts:
    """What a text alone may state: how it is set in columns, is trimmed, and goes on in other elements."""

    column_count: Count
    column_fill: Word[Literal["balance", "auto"]]
    column_rule: Border
    column_width: Length
    flow_from: Text
    flow_into: Text
    orphans: Number
    text_box_trim: Word[Literal["none", "trim-start", "trim-end", "trim-both"]]
    widows: Number


class OfImages:
    """What an image alone may state: how its source is fitted to its room."""

    object_fit: Word[Literal["fill", "contain", "cover", "none"]]
    object_position: Point
