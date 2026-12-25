"""The declarations of an element as keywords and as attributes, for an editor and a type checker.

Written by python/make_declared.py from declarations.py: change that and run it.

A keyword is held to its name and offers the values it has words for, and
takes any value. The values of a dictionary that is spread into a call are
of one type together, which a checker holds against every name there is, so
a call given ``**dict(width=64, color="red")`` would be marked for each of
them. An attribute is held to its value too.
"""

from __future__ import annotations

import builtins
from typing import Any, Generic, TypedDict, TypeVar

from .declarations import (
    AlignContent,
    AlignItems,
    AlignSelf,
    Angle,
    Blend,
    Border,
    CornerShape,
    Count,
    Easing,
    Fills,
    Filters,
    Length,
    Lengths,
    Limits,
    LineColor,
    LineHeight,
    LineStyle,
    Literal,
    Live,
    Mapping,
    Mask,
    MaskSize,
    Moment,
    Number,
    NumberText,
    Overflow,
    Paint,
    Paints,
    Part,
    Path,
    Point,
    Rooms,
    Sequence,
    Several,
    Shadows,
    Shape,
    Shares,
    Stops,
    Strokes,
    Text,
    TextStroke,
    Time,
    Turn,
    Word,
    _Line,
    outline,
)

__all__ = ["Attribute", "Attributes", "Declarations", "ImageDeclarations", "RuleDeclarations", "SpanDeclarations",
           "TextDeclarations", "TypeDeclarations"]

Answer = TypeVar("Answer", covariant=True)
Given = TypeVar("Given", contravariant=True)


class Attribute(Generic[Answer, Given]):
    """An attribute read as one type and assigned another, since a signal may be assigned. It is only an annotation."""

    def __get__(self, thing: object, kind: type | None = None) -> Answer: ...

    def __set__(self, thing: object, value: Given) -> None: ...


class TypeDeclarations(TypedDict, total=False):
    """What the text of an element and a stretch of it may state."""

    color: Paint | object
    font_family: Text | object
    font_feature_settings: Text | object
    font_kerning: Word[Literal['auto', 'normal', 'none', 'optical']] | object
    font_optical_sizing: Word[Literal['auto', 'none']] | object
    font_size: Length | object
    font_smooth: Word[Literal['auto', 'never']] | object
    font_stretch: Number | object
    font_style: Live[Literal['normal', 'italic', 'oblique', 'oblique 20deg'] | str] | object
    font_synthesis: Live[Literal['none', 'weight', 'style', 'weight style'] | str] | object
    font_variant_caps: Word[Literal['normal', 'small-caps', 'all-small-caps', 'petite-caps', 'all-petite-caps', 'unicase', 'titling-caps']] | object
    font_variant_east_asian: Live[Literal['normal', 'jis78', 'jis83', 'jis90', 'jis04', 'simplified', 'traditional', 'full-width', 'proportional-width', 'ruby'] | str] | object
    font_variant_emoji: Word[Literal['normal', 'text', 'emoji', 'unicode']] | object
    font_variant_ligatures: Live[Literal['normal', 'none', 'common-ligatures', 'no-common-ligatures', 'discretionary-ligatures', 'no-discretionary-ligatures', 'historical-ligatures', 'no-historical-ligatures', 'contextual', 'no-contextual'] | str] | object
    font_variant_numeric: Live[Literal['normal', 'lining-nums', 'oldstyle-nums', 'proportional-nums', 'tabular-nums', 'diagonal-fractions', 'stacked-fractions', 'ordinal', 'slashed-zero'] | str] | object
    font_variant_position: Word[Literal['normal', 'sub', 'super']] | object
    font_variation_settings: Text | object
    font_weight: Number | object
    horizontal_scale: Number | object
    hyphenate_character: Live[Literal['auto'] | str] | object
    hyphenate_limit_chars: Live[Literal['auto'] | int | str] | object
    initial_letter_wrap: Word[Literal['none', 'first', 'all']] | object
    lang: Text | object
    letter_spacing: Length | object
    line_break: Word[Literal['auto', 'loose', 'normal', 'strict', 'anywhere']] | object
    line_height: LineHeight | object
    overflow_wrap: Word[Literal['normal', 'break-word', 'anywhere']] | object
    ruby_align: Word[Literal['space-around', 'space-between', 'center', 'start']] | object
    ruby_overhang: Word[Literal['auto', 'spaces', 'none']] | object
    ruby_position: Word[Literal['alternate', 'over', 'under']] | object
    tab_size: NumberText | object
    text_autospace: Live[Literal['normal', 'no-autospace', 'ideograph-alpha', 'ideograph-numeric'] | str] | object
    text_autospace_size: Number | object
    text_combine_upright: Live[Literal['none', 'all', 'digits 2'] | str] | object
    text_decoration: Live[Literal['none', 'underline', 'overline', 'line-through', 'underline line-through'] | str] | object
    text_decoration_color: LineColor | object
    text_decoration_line: Live[Literal['none', 'underline', 'overline', 'line-through', 'underline line-through'] | str] | object
    text_decoration_skip_ink: Word[Literal['auto', 'none', 'all']] | object
    text_decoration_style: Word[Literal['solid', 'double', 'dotted', 'dashed', 'wavy']] | object
    text_decoration_thickness: Live[Literal['auto', 'from-font'] | float | str] | object
    text_emphasis: Live[Literal['none', 'dot', 'circle', 'double-circle', 'triangle', 'sesame', 'open'] | str] | object
    text_emphasis_color: LineColor | object
    text_emphasis_position: Live[Literal['over', 'under', 'over right', 'over left', 'under right', 'under left'] | str] | object
    text_emphasis_style: Live[Literal['none', 'dot', 'circle', 'double-circle', 'triangle', 'sesame', 'open'] | str] | object
    text_orientation: Word[Literal['mixed', 'upright', 'sideways']] | object
    text_spacing_trim: Live[Literal['normal', 'space-all', 'trim-both', 'trim-all', 'space-start', 'space-first', 'trim-start', 'space-adjacent', 'trim-adjacent', 'space-end', 'allow-end', 'trim-end'] | str] | object
    text_transform: Live[Literal['none', 'capitalize', 'uppercase', 'lowercase', 'full-width', 'full-size-kana'] | str] | object
    text_underline_offset: Live[Literal['auto'] | float | str] | object
    text_underline_position: Live[Literal['auto', 'from-font', 'under', 'left', 'right'] | str] | object
    text_wrap_mode: Word[Literal['wrap', 'nowrap']] | object
    white_space: Live[Literal['normal', 'nowrap', 'pre', 'pre-wrap', 'pre-line', 'break-spaces'] | str] | object
    white_space_collapse: Word[Literal['collapse', 'preserve', 'preserve-breaks', 'break-spaces']] | object
    word_break: Word[Literal['normal', 'break-all', 'keep-all']] | object
    word_spacing: Length | object


class SpanDeclarations(TypeDeclarations, total=False):
    """What a span may state."""

    initial_letter: Live[Literal['normal'] | float | str] | object
    vertical_align: Live[Literal['baseline', 'sub', 'super', 'text-top', 'text-bottom', 'middle', 'top', 'bottom'] | float | str] | object


class Declarations(TypeDeclarations, total=False):
    """What an element of any kind may state."""

    align_content: AlignContent | object
    align_items: AlignItems | object
    align_self: AlignSelf | object
    aspect_ratio: NumberText | object
    bottom: Length | object
    box_sizing: Word[Literal['border-box', 'content-box']] | object
    clear: Word[Literal['none', 'left', 'right', 'both']] | object
    column_gap: Length | object
    display: Word[Literal['flex', 'grid', 'block', 'flow-root', 'none']] | object
    flex_basis: Length | object
    flex_direction: Word[Literal['row', 'column', 'row-reverse', 'column-reverse']] | object
    flex_grow: NumberText | object
    flex_shrink: NumberText | object
    flex_wrap: Word[Literal['nowrap', 'wrap', 'wrap-reverse']] | object
    float: Word[Literal['none', 'left', 'right']] | object
    gap: Lengths | object
    grid_auto_columns: Lengths | object
    grid_auto_flow: Live[Literal['row', 'column', 'dense', 'row dense', 'column dense'] | str] | object
    grid_auto_rows: Lengths | object
    grid_column: Lengths | object
    grid_column_end: NumberText | object
    grid_column_start: NumberText | object
    grid_row: Lengths | object
    grid_row_end: NumberText | object
    grid_row_start: NumberText | object
    grid_template_columns: Lengths | object
    grid_template_rows: Lengths | object
    height: Length | object
    inset: Lengths | object
    justify_content: AlignContent | object
    justify_items: AlignItems | object
    justify_self: AlignSelf | object
    left: Length | object
    margin: Lengths | object
    margin_bottom: Length | object
    margin_left: Length | object
    margin_right: Length | object
    margin_top: Length | object
    max_height: Length | object
    max_width: Length | object
    min_height: Length | object
    min_width: Length | object
    overflow: Overflow | object
    overflow_x: Overflow | object
    overflow_y: Overflow | object
    padding: Lengths | object
    padding_bottom: Length | object
    padding_left: Length | object
    padding_right: Length | object
    padding_top: Length | object
    position: Word[Literal['static', 'relative', 'absolute', 'fixed', 'sticky']] | object
    right: Length | object
    row_gap: Length | object
    shape_margin: Length | object
    shape_outside: Live[Literal['none', 'margin-box', 'border-box', 'padding-box', 'content-box'] | str | outline.Shape] | object
    top: Length | object
    width: Length | object
    wrap_flow: Word[Literal['auto', 'both', 'start', 'end', 'clear']] | object
    z_index: NumberText | object
    background: Fills | object
    background_blend_mode: Several[str] | object
    border: Border | object
    border_bottom: Border | object
    border_bottom_color: Paint | object
    border_bottom_style: LineStyle | object
    border_bottom_width: Length | object
    border_color: Paints | object
    border_left: Border | object
    border_left_color: Paint | object
    border_left_style: LineStyle | object
    border_left_width: Length | object
    border_radius: Lengths | object
    border_right: Border | object
    border_right_color: Paint | object
    border_right_style: LineStyle | object
    border_right_width: Length | object
    border_shape: Shape | object
    border_style: Live[_Line | str | Sequence[Part[_Line]]] | object
    border_top: Border | object
    border_top_color: Paint | object
    border_top_style: LineStyle | object
    border_top_width: Length | object
    border_width: Lengths | object
    box_shadow: Shadows | object
    corner_shape: Several[CornerShape | str] | object
    outline: Border | object
    outline_color: Paint | object
    outline_offset: Length | object
    outline_style: LineStyle | object
    outline_width: Length | object
    stroke: Strokes | object
    stroke_align: Word[Literal['center', 'inside', 'outside']] | object
    stroke_corners: Length | object
    stroke_dasharray: Lengths | object
    stroke_dashoffset: Length | object
    stroke_end: Number | object
    stroke_linecap: Word[Literal['butt', 'round', 'square']] | object
    stroke_linejoin: Word[Literal['miter', 'round', 'bevel']] | object
    stroke_miterlimit: Number | object
    stroke_start: Number | object
    stroke_width: Length | object
    backdrop_filter: Filters | object
    blur: Length | object
    filter: Filters | object
    mask_image: Mask | object
    mask_mode: Word[Literal['alpha', 'luminance']] | object
    mask_size: MaskSize | object
    mix_blend_mode: Blend | object
    opacity: Number | object
    offset_distance: Length | object
    offset_path: Live[Path | str] | object
    offset_rotate: Turn | object
    rotate: Angle | object
    scale: Number | object
    scale_x: Number | object
    scale_y: Number | object
    skew_x: Angle | object
    skew_y: Angle | object
    transform_origin: Point | object
    translate_x: Length | object
    translate_y: Length | object
    direction: Word[Literal['ltr', 'rtl']] | object
    hanging_marks: Shares | object
    hanging_punctuation: Live[Literal['none', 'first', 'last', 'allow-end', 'force-end'] | str] | object
    hyphenate_limit_lines: Word[Literal['no-limit'] | int] | object
    hyphenate_limit_zone: Length | object
    image_rendering: Word[Literal['auto', 'pixelated']] | object
    justification_limits: Limits | object
    last_line_indent: Length | object
    line_height_step: Length | object
    line_margin: Lengths | object
    mojikumi: Rooms | object
    no_line_end: Text | object
    no_line_start: Text | object
    paint_order: Live[Literal['normal', 'fill', 'stroke'] | str] | object
    pointer_events: Word[Literal['auto', 'none']] | object
    tab_stops: Stops | object
    text_align: Word[Literal['start', 'center', 'end', 'left', 'right', 'justify']] | object
    text_align_last: Word[Literal['auto', 'start', 'center', 'end', 'left', 'right', 'justify']] | object
    text_box_edge: Live[Literal['auto', 'text', 'cap alphabetic', 'ex alphabetic'] | str] | object
    text_indent: Length | object
    text_justify: Word[Literal['auto', 'none', 'inter-word', 'inter-character']] | object
    text_shadow: Shadows | object
    text_stroke: TextStroke | object
    variables: Live[Mapping[str, object]] | object
    ending_style: Moment | object
    starting_style: Moment | object
    transition: Time | object
    transition_behavior: Several[Literal['normal', 'allow-discrete']] | object
    transition_delay: Time | object
    transition_duration: Time | object
    transition_property: Several[str] | object
    transition_timing_function: Several[str | Easing] | object


class TextDeclarations(Declarations, total=False):
    """What a text may state."""

    column_count: Count | object
    column_fill: Word[Literal['balance', 'auto']] | object
    column_rule: Border | object
    column_width: Length | object
    flow_from: Text | object
    flow_into: Text | object
    orphans: Number | object
    text_box_trim: Word[Literal['none', 'trim-start', 'trim-end', 'trim-both']] | object
    widows: Number | object


class ImageDeclarations(Declarations, total=False):
    """What an image may state."""

    object_fit: Word[Literal['fill', 'contain', 'cover', 'none']] | object
    object_position: Point | object


class RuleDeclarations(TextDeclarations, ImageDeclarations, total=False):
    """What a rule may state, whichever kind of element it matches."""


class Attributes:
    """Every declaration an element may state, by its name."""

    __slots__ = ()

    align_content: Attribute[builtins.str | Any, AlignContent]
    align_items: Attribute[builtins.str | Any, AlignItems]
    align_self: Attribute[builtins.str | Any, AlignSelf]
    aspect_ratio: Attribute[builtins.float | Any, NumberText]
    backdrop_filter: Attribute[builtins.str | Any, Filters]
    background: Attribute[builtins.str | Any, Fills]
    background_blend_mode: Attribute[builtins.str | Any, Several[str]]
    blur: Attribute[builtins.float | Any, Length]
    border: Attribute[Any, Border]
    border_bottom: Attribute[Any, Border]
    border_bottom_color: Attribute[builtins.str | Any, Paint]
    border_bottom_style: Attribute[builtins.str | Any, LineStyle]
    border_bottom_width: Attribute[builtins.float | Any, Length]
    border_color: Attribute[builtins.str | Any, Paints]
    border_left: Attribute[Any, Border]
    border_left_color: Attribute[builtins.str | Any, Paint]
    border_left_style: Attribute[builtins.str | Any, LineStyle]
    border_left_width: Attribute[builtins.float | Any, Length]
    border_radius: Attribute[Any, Lengths]
    border_right: Attribute[Any, Border]
    border_right_color: Attribute[builtins.str | Any, Paint]
    border_right_style: Attribute[builtins.str | Any, LineStyle]
    border_right_width: Attribute[builtins.float | Any, Length]
    border_shape: Attribute[Any, Shape]
    border_style: Attribute[builtins.str | Any, Live[_Line | str | Sequence[Part[_Line]]]]
    border_top: Attribute[Any, Border]
    border_top_color: Attribute[builtins.str | Any, Paint]
    border_top_style: Attribute[builtins.str | Any, LineStyle]
    border_top_width: Attribute[builtins.float | Any, Length]
    border_width: Attribute[Any, Lengths]
    bottom: Attribute[builtins.float | Any, Length]
    box_shadow: Attribute[Any, Shadows]
    box_sizing: Attribute[builtins.str | Any, Word[Literal['border-box', 'content-box']]]
    clear: Attribute[builtins.str | Any, Word[Literal['none', 'left', 'right', 'both']]]
    color: Attribute[builtins.str | Any, Paint]
    column_count: Attribute[builtins.float | Any, Count]
    column_fill: Attribute[builtins.str | Any, Word[Literal['balance', 'auto']]]
    column_gap: Attribute[builtins.float | Any, Length]
    column_rule: Attribute[Any, Border]
    column_width: Attribute[builtins.float | Any, Length]
    corner_shape: Attribute[Any, Several[CornerShape | str]]
    direction: Attribute[builtins.str | Any, Word[Literal['ltr', 'rtl']]]
    display: Attribute[builtins.str | Any, Word[Literal['flex', 'grid', 'block', 'flow-root', 'none']]]
    ending_style: Attribute[Any, Moment]
    filter: Attribute[builtins.str | Any, Filters]
    flex_basis: Attribute[builtins.float | Any, Length]
    flex_direction: Attribute[builtins.str | Any, Word[Literal['row', 'column', 'row-reverse', 'column-reverse']]]
    flex_grow: Attribute[builtins.float | Any, NumberText]
    flex_shrink: Attribute[builtins.float | Any, NumberText]
    flex_wrap: Attribute[builtins.str | Any, Word[Literal['nowrap', 'wrap', 'wrap-reverse']]]
    float: Attribute[builtins.str | Any, Word[Literal['none', 'left', 'right']]]
    flow_from: Attribute[builtins.str | Any, Text]
    flow_into: Attribute[builtins.str | Any, Text]
    font_family: Attribute[builtins.str | Any, Text]
    font_feature_settings: Attribute[builtins.str | Any, Text]
    font_kerning: Attribute[builtins.str | Any, Word[Literal['auto', 'normal', 'none', 'optical']]]
    font_optical_sizing: Attribute[builtins.str | Any, Word[Literal['auto', 'none']]]
    font_size: Attribute[builtins.float | Any, Length]
    font_smooth: Attribute[builtins.str | Any, Word[Literal['auto', 'never']]]
    font_stretch: Attribute[builtins.float | Any, Number]
    font_style: Attribute[builtins.str | Any, Live[Literal['normal', 'italic', 'oblique', 'oblique 20deg'] | str]]
    font_synthesis: Attribute[builtins.str | Any, Live[Literal['none', 'weight', 'style', 'weight style'] | str]]
    font_variant_caps: Attribute[builtins.str | Any, Word[Literal['normal', 'small-caps', 'all-small-caps', 'petite-caps', 'all-petite-caps', 'unicase', 'titling-caps']]]
    font_variant_east_asian: Attribute[builtins.str | Any, Live[Literal['normal', 'jis78', 'jis83', 'jis90', 'jis04', 'simplified', 'traditional', 'full-width', 'proportional-width', 'ruby'] | str]]
    font_variant_emoji: Attribute[builtins.str | Any, Word[Literal['normal', 'text', 'emoji', 'unicode']]]
    font_variant_ligatures: Attribute[builtins.str | Any, Live[Literal['normal', 'none', 'common-ligatures', 'no-common-ligatures', 'discretionary-ligatures', 'no-discretionary-ligatures', 'historical-ligatures', 'no-historical-ligatures', 'contextual', 'no-contextual'] | str]]
    font_variant_numeric: Attribute[builtins.str | Any, Live[Literal['normal', 'lining-nums', 'oldstyle-nums', 'proportional-nums', 'tabular-nums', 'diagonal-fractions', 'stacked-fractions', 'ordinal', 'slashed-zero'] | str]]
    font_variant_position: Attribute[builtins.str | Any, Word[Literal['normal', 'sub', 'super']]]
    font_variation_settings: Attribute[builtins.str | Any, Text]
    font_weight: Attribute[builtins.float | Any, Number]
    gap: Attribute[Any, Lengths]
    grid_auto_columns: Attribute[Any, Lengths]
    grid_auto_flow: Attribute[builtins.str | Any, Live[Literal['row', 'column', 'dense', 'row dense', 'column dense'] | str]]
    grid_auto_rows: Attribute[Any, Lengths]
    grid_column: Attribute[Any, Lengths]
    grid_column_end: Attribute[builtins.float | Any, NumberText]
    grid_column_start: Attribute[builtins.float | Any, NumberText]
    grid_row: Attribute[Any, Lengths]
    grid_row_end: Attribute[builtins.float | Any, NumberText]
    grid_row_start: Attribute[builtins.float | Any, NumberText]
    grid_template_columns: Attribute[Any, Lengths]
    grid_template_rows: Attribute[Any, Lengths]
    hanging_marks: Attribute[Any, Shares]
    hanging_punctuation: Attribute[builtins.str | Any, Live[Literal['none', 'first', 'last', 'allow-end', 'force-end'] | str]]
    height: Attribute[builtins.float | Any, Length]
    horizontal_scale: Attribute[builtins.float | Any, Number]
    hyphenate_character: Attribute[builtins.str | Any, Live[Literal['auto'] | str]]
    hyphenate_limit_chars: Attribute[builtins.float | Any, Live[Literal['auto'] | int | str]]
    hyphenate_limit_lines: Attribute[builtins.float | Any, Word[Literal['no-limit'] | int]]
    hyphenate_limit_zone: Attribute[builtins.float | Any, Length]
    image_rendering: Attribute[builtins.str | Any, Word[Literal['auto', 'pixelated']]]
    initial_letter_wrap: Attribute[builtins.str | Any, Word[Literal['none', 'first', 'all']]]
    inset: Attribute[Any, Lengths]
    justification_limits: Attribute[Any, Limits]
    justify_content: Attribute[builtins.str | Any, AlignContent]
    justify_items: Attribute[builtins.str | Any, AlignItems]
    justify_self: Attribute[builtins.str | Any, AlignSelf]
    lang: Attribute[builtins.str | Any, Text]
    last_line_indent: Attribute[builtins.float | Any, Length]
    left: Attribute[builtins.float | Any, Length]
    letter_spacing: Attribute[builtins.float | Any, Length]
    line_break: Attribute[builtins.str | Any, Word[Literal['auto', 'loose', 'normal', 'strict', 'anywhere']]]
    line_height: Attribute[builtins.float | Any, LineHeight]
    line_height_step: Attribute[builtins.float | Any, Length]
    line_margin: Attribute[Any, Lengths]
    margin: Attribute[Any, Lengths]
    margin_bottom: Attribute[builtins.float | Any, Length]
    margin_left: Attribute[builtins.float | Any, Length]
    margin_right: Attribute[builtins.float | Any, Length]
    margin_top: Attribute[builtins.float | Any, Length]
    mask_image: Attribute[builtins.str | Any, Mask]
    mask_mode: Attribute[builtins.str | Any, Word[Literal['alpha', 'luminance']]]
    mask_size: Attribute[Any, MaskSize]
    max_height: Attribute[builtins.float | Any, Length]
    max_width: Attribute[builtins.float | Any, Length]
    min_height: Attribute[builtins.float | Any, Length]
    min_width: Attribute[builtins.float | Any, Length]
    mix_blend_mode: Attribute[builtins.str | Any, Blend]
    mojikumi: Attribute[Any, Rooms]
    no_line_end: Attribute[builtins.str | Any, Text]
    no_line_start: Attribute[builtins.str | Any, Text]
    object_fit: Attribute[builtins.str | Any, Word[Literal['fill', 'contain', 'cover', 'none']]]
    object_position: Attribute[builtins.str | Any, Point]
    offset_distance: Attribute[builtins.float | Any, Length]
    offset_path: Attribute[builtins.str | Any, Live[Path | str]]
    offset_rotate: Attribute[builtins.float | Any, Turn]
    opacity: Attribute[builtins.float | Any, Number]
    orphans: Attribute[builtins.float | Any, Number]
    outline: Attribute[Any, Border]
    outline_color: Attribute[builtins.str | Any, Paint]
    outline_offset: Attribute[builtins.float | Any, Length]
    outline_style: Attribute[builtins.str | Any, LineStyle]
    outline_width: Attribute[builtins.float | Any, Length]
    overflow: Attribute[builtins.str | Any, Overflow]
    overflow_wrap: Attribute[builtins.str | Any, Word[Literal['normal', 'break-word', 'anywhere']]]
    overflow_x: Attribute[builtins.str | Any, Overflow]
    overflow_y: Attribute[builtins.str | Any, Overflow]
    padding: Attribute[Any, Lengths]
    padding_bottom: Attribute[builtins.float | Any, Length]
    padding_left: Attribute[builtins.float | Any, Length]
    padding_right: Attribute[builtins.float | Any, Length]
    padding_top: Attribute[builtins.float | Any, Length]
    paint_order: Attribute[builtins.str | Any, Live[Literal['normal', 'fill', 'stroke'] | str]]
    pointer_events: Attribute[builtins.str | Any, Word[Literal['auto', 'none']]]
    position: Attribute[builtins.str | Any, Word[Literal['static', 'relative', 'absolute', 'fixed', 'sticky']]]
    right: Attribute[builtins.float | Any, Length]
    rotate: Attribute[builtins.float | Any, Angle]
    row_gap: Attribute[builtins.float | Any, Length]
    ruby_align: Attribute[builtins.str | Any, Word[Literal['space-around', 'space-between', 'center', 'start']]]
    ruby_overhang: Attribute[builtins.str | Any, Word[Literal['auto', 'spaces', 'none']]]
    ruby_position: Attribute[builtins.str | Any, Word[Literal['alternate', 'over', 'under']]]
    scale: Attribute[builtins.float | Any, Number]
    scale_x: Attribute[builtins.float | Any, Number]
    scale_y: Attribute[builtins.float | Any, Number]
    shape_margin: Attribute[builtins.float | Any, Length]
    shape_outside: Attribute[builtins.str | Any, Live[Literal['none', 'margin-box', 'border-box', 'padding-box', 'content-box'] | str | outline.Shape]]
    skew_x: Attribute[builtins.float | Any, Angle]
    skew_y: Attribute[builtins.float | Any, Angle]
    starting_style: Attribute[Any, Moment]
    stroke: Attribute[builtins.str | Any, Strokes]
    stroke_align: Attribute[builtins.str | Any, Word[Literal['center', 'inside', 'outside']]]
    stroke_corners: Attribute[builtins.float | Any, Length]
    stroke_dasharray: Attribute[Any, Lengths]
    stroke_dashoffset: Attribute[builtins.float | Any, Length]
    stroke_end: Attribute[builtins.float | Any, Number]
    stroke_linecap: Attribute[builtins.str | Any, Word[Literal['butt', 'round', 'square']]]
    stroke_linejoin: Attribute[builtins.str | Any, Word[Literal['miter', 'round', 'bevel']]]
    stroke_miterlimit: Attribute[builtins.float | Any, Number]
    stroke_start: Attribute[builtins.float | Any, Number]
    stroke_width: Attribute[builtins.float | Any, Length]
    tab_size: Attribute[builtins.float | Any, NumberText]
    tab_stops: Attribute[Any, Stops]
    text_align: Attribute[builtins.str | Any, Word[Literal['start', 'center', 'end', 'left', 'right', 'justify']]]
    text_align_last: Attribute[builtins.str | Any, Word[Literal['auto', 'start', 'center', 'end', 'left', 'right', 'justify']]]
    text_autospace: Attribute[builtins.str | Any, Live[Literal['normal', 'no-autospace', 'ideograph-alpha', 'ideograph-numeric'] | str]]
    text_autospace_size: Attribute[builtins.float | Any, Number]
    text_box_edge: Attribute[builtins.str | Any, Live[Literal['auto', 'text', 'cap alphabetic', 'ex alphabetic'] | str]]
    text_box_trim: Attribute[builtins.str | Any, Word[Literal['none', 'trim-start', 'trim-end', 'trim-both']]]
    text_combine_upright: Attribute[builtins.str | Any, Live[Literal['none', 'all', 'digits 2'] | str]]
    text_decoration: Attribute[builtins.str | Any, Live[Literal['none', 'underline', 'overline', 'line-through', 'underline line-through'] | str]]
    text_decoration_color: Attribute[builtins.str | Any, LineColor]
    text_decoration_line: Attribute[builtins.str | Any, Live[Literal['none', 'underline', 'overline', 'line-through', 'underline line-through'] | str]]
    text_decoration_skip_ink: Attribute[builtins.str | Any, Word[Literal['auto', 'none', 'all']]]
    text_decoration_style: Attribute[builtins.str | Any, Word[Literal['solid', 'double', 'dotted', 'dashed', 'wavy']]]
    text_decoration_thickness: Attribute[builtins.float | Any, Live[Literal['auto', 'from-font'] | float | str]]
    text_emphasis: Attribute[builtins.str | Any, Live[Literal['none', 'dot', 'circle', 'double-circle', 'triangle', 'sesame', 'open'] | str]]
    text_emphasis_color: Attribute[builtins.str | Any, LineColor]
    text_emphasis_position: Attribute[builtins.str | Any, Live[Literal['over', 'under', 'over right', 'over left', 'under right', 'under left'] | str]]
    text_emphasis_style: Attribute[builtins.str | Any, Live[Literal['none', 'dot', 'circle', 'double-circle', 'triangle', 'sesame', 'open'] | str]]
    text_indent: Attribute[builtins.float | Any, Length]
    text_justify: Attribute[builtins.str | Any, Word[Literal['auto', 'none', 'inter-word', 'inter-character']]]
    text_orientation: Attribute[builtins.str | Any, Word[Literal['mixed', 'upright', 'sideways']]]
    text_shadow: Attribute[Any, Shadows]
    text_spacing_trim: Attribute[builtins.str | Any, Live[Literal['normal', 'space-all', 'trim-both', 'trim-all', 'space-start', 'space-first', 'trim-start', 'space-adjacent', 'trim-adjacent', 'space-end', 'allow-end', 'trim-end'] | str]]
    text_stroke: Attribute[Any, TextStroke]
    text_transform: Attribute[builtins.str | Any, Live[Literal['none', 'capitalize', 'uppercase', 'lowercase', 'full-width', 'full-size-kana'] | str]]
    text_underline_offset: Attribute[builtins.float | Any, Live[Literal['auto'] | float | str]]
    text_underline_position: Attribute[builtins.str | Any, Live[Literal['auto', 'from-font', 'under', 'left', 'right'] | str]]
    text_wrap_mode: Attribute[builtins.str | Any, Word[Literal['wrap', 'nowrap']]]
    top: Attribute[builtins.float | Any, Length]
    transform_origin: Attribute[builtins.str | Any, Point]
    transition: Attribute[Any, Time]
    transition_behavior: Attribute[builtins.str | Any, Several[Literal['normal', 'allow-discrete']]]
    transition_delay: Attribute[Any, Time]
    transition_duration: Attribute[Any, Time]
    transition_property: Attribute[builtins.str | Any, Several[str]]
    transition_timing_function: Attribute[builtins.str | Any, Several[str | Easing]]
    translate_x: Attribute[builtins.float | Any, Length]
    translate_y: Attribute[builtins.float | Any, Length]
    variables: Attribute[Any, Live[Mapping[str, object]]]
    white_space: Attribute[builtins.str | Any, Live[Literal['normal', 'nowrap', 'pre', 'pre-wrap', 'pre-line', 'break-spaces'] | str]]
    white_space_collapse: Attribute[builtins.str | Any, Word[Literal['collapse', 'preserve', 'preserve-breaks', 'break-spaces']]]
    widows: Attribute[builtins.float | Any, Number]
    width: Attribute[builtins.float | Any, Length]
    word_break: Attribute[builtins.str | Any, Word[Literal['normal', 'break-all', 'keep-all']]]
    word_spacing: Attribute[builtins.float | Any, Length]
    wrap_flow: Attribute[builtins.str | Any, Word[Literal['auto', 'both', 'start', 'end', 'clear']]]
    z_index: Attribute[builtins.float | Any, NumberText]
