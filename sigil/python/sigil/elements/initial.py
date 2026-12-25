"""What a declaration is where nobody has written it: CSS's initial value, as an author writes it.

A word of the type that this package has otherwise than CSS where it is not
stated, such as ``white_space``, is what this package has.

This is what reading a thing answers for a name it was never given. It is
not what the element comes to: what a rule states, what is handed down and
what a transition is on its way through are read of its ``computed_style``,
and where the layout put it of its ``place`` and its ``bounds``.
"""

from __future__ import annotations

from typing import Any

from . import border, covering
from .kind import Kind

__all__ = ["initial"]

_ZERO = ("blur", "border_radius", "translate_x", "translate_y", "rotate", "skew_x", "skew_y", "offset_distance",
         "outline_offset", "stroke_dashoffset", "stroke_start", "letter_spacing", "word_spacing", "z_index",
         "text_indent", "last_line_indent", "line_height_step", "hyphenate_limit_zone",
         "flex_grow", "padding", "margin", "gap", "border_width", "shape_margin",
         *(side for name in ("padding", "margin", "gap", "border_width") for side in covering.SIDES[name]))
_ONE = ("opacity", "scale", "scale_x", "scale_y", "font_stretch", "horizontal_scale", "stroke_width", "stroke_end",
        "flex_shrink")
_NONE = ("filter", "backdrop_filter", "mask_image",
         "offset_path", "stroke", "text_decoration", "text_decoration_line", "text_emphasis", "text_emphasis_style",
         "text_transform", "text_combine_upright", "initial_letter_wrap", "text_stroke", "border_style", "outline_style",
         "stroke_dasharray", "grid_template_columns", "grid_template_rows", "float", "clear", "flow_into", "flow_from",
         "shape_outside", "column_rule", "hanging_punctuation", "text_box_trim", *border._STYLED)
_NORMAL = ("background_blend_mode", "mix_blend_mode", "line_height", "font_style", "font_feature_settings",
           "font_variation_settings", "font_variant_position", "font_variant_caps", "font_variant_numeric",
           "font_variant_ligatures", "font_variant_east_asian", "font_variant_emoji", "word_break", "overflow_wrap",
           "text_autospace", "text_spacing_trim", "paint_order", "align_items", "align_content", "justify_items", "justify_content")
_AUTO = ("font_kerning", "font_optical_sizing", "font_smooth", "hyphenate_character", "hyphenate_limit_chars",
         "text_decoration_thickness", "text_decoration_skip_ink", "text_underline_offset", "text_underline_position",
         "ruby_overhang", "align_self", "justify_self", "text_align_last", "text_justify",
         "grid_auto_columns", "grid_auto_rows", "grid_row", "grid_column", "image_rendering", "line_break", "pointer_events",
         "column_count", "column_width", "wrap_flow", "text_box_edge", "mask_size", "offset_rotate",
         *covering.SIDES["grid_row"], *covering.SIDES["grid_column"])

_INITIAL: dict[str, Any] = {
    **dict.fromkeys(_ZERO, 0.0), **dict.fromkeys(_ONE, 1.0), **dict.fromkeys(_NONE, "none"),
    **dict.fromkeys(_NORMAL, "normal"), **dict.fromkeys(_AUTO, "auto"),
    **dict.fromkeys(("border_color", "outline_color", "text_decoration_color", "text_emphasis_color", *border._COLORS),
                    "currentcolor"),
    **dict.fromkeys(("overflow", "overflow_x", "overflow_y"), "visible"),
    "background": "transparent", "box_shadow": (), "text_shadow": (), "border_shape": None, "stroke_corners": None,
    "tab_stops": (), "mojikumi": (), "hanging_marks": (), "justification_limits": None,
    "font_synthesis": "weight style", "tab_size": 8.0, "text_autospace_size": 0.125, "text_orientation": "mixed",
    "text_decoration_style": "solid", "text_emphasis_position": "over right", "ruby_position": "alternate",
    "ruby_align": "space-around", "hyphenate_limit_lines": "no-limit",
    # All the white space a text is written with is kept where nothing is said of it, where CSS has it collapse.
    "white_space": "pre-wrap", "white_space_collapse": "preserve", "text_wrap_mode": "wrap",
    "column_fill": "balance", "orphans": 2.0, "widows": 2.0, "mask_mode": "alpha",
    "color": "#000000", "font_size": 16.0, "font_weight": 400.0, "text_align": "start",
    "transform_origin": "center", "object_fit": "fill", "object_position": "center", "stroke_linecap": "butt",
    "stroke_linejoin": "miter", "stroke_miterlimit": 4.0, "stroke_align": "center", "outline_width": 0.0,
    "display": "block", "position": "static", "box_sizing": "border-box", "flex_direction": "row",
    "flex_wrap": "nowrap", "grid_auto_flow": "row",
    "transition_property": "all", "transition_duration": 0.0, "transition_timing_function": "ease",
    "transition_delay": 0.0, "transition_behavior": "normal",
}

# The settings that ask for a size or a place, which are no number until the layout has worked one out.
_WORKED_OUT = frozenset({"width", "height", "min_width", "min_height", "max_width", "max_height", "flex_basis",
                         "aspect_ratio", "inset", *covering.SIDES["inset"]})


def initial(kind: Kind, name: str) -> Any:
    """What ``name`` is on an element of ``kind`` that does not state it, or a refusal where that is no value to use."""
    if name in kind.layout:
        return kind.layout[name]
    if name in kind._unsaid:
        return kind._unsaid[name]
    if name in _INITIAL:
        return _INITIAL[name]
    if name in _WORKED_OUT:
        raise AttributeError(f"'{name}' of a {kind.name} was never written, and what it comes to is worked out by the "
                             f"layout: read computed_style.{name}, or bounds, which is where it is on the page")
    raise AttributeError(f"'{name}' of a {kind.name} was never written, so there is nothing to read: write it first")
