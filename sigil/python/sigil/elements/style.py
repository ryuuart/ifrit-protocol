"""What an element may declare, and how a declaration is read.

A declaration is a keyword argument of an element. Each belongs to one of
four groups, and the set decides which step reads it:

- :data:`PAINT` declarations say how an element is painted: its own box
  (:data:`BOX`), the group it and what it holds are composited as
  (:data:`GROUP`), and where that is painted from where layout put it
  (:data:`~sigil.elements.transform.TRANSFORM`). A kind of element may
  read others of its own beside them.
- :data:`INHERITED` declarations are the type and colour text is set in, and
  how the pixels of images are shown, and the variables other declarations
  take. An element that does not state one has the value of the element it is in.
- :data:`~sigil.elements.transition.NAMES` say how the others change:
  which take time to, and what the element starts from and ends as. An
  element of any kind may state them.
- Every other declaration is a setting of whatever layout places the
  element. An element keeps those as they were written, a list as a
  tuple, and knows nothing of what they mean: the layout of the tree it is
  mounted on reads them, and refuses the ones it does not take.

A paint or type declaration that has more than one spelling, or a range,
is read where it is written, by :data:`READ`, into the one form painting
takes: an angle into radians, a corner radius into a number or four, a
shadow or a stroke into a list. One that cannot be read is refused there, naming
itself: a shape that is neither a path nor a function, a colour that is
not one, a blend no layer has, a number that is not finite, a size below
zero, a family or a font's settings that are not text, a style of letters
or a line drawn with them that there is none of, or an alignment lines do
not have.
Every number is read by :func:`sigil._length.number`, so it is
anything Python counts as one but a truth value. Text and whole numbers
written again, as a frame's are in the next, are read once while they
are kept.

A length is read by :mod:`sigil._length`: a point becomes units
where it is written, and an em or a rem is kept as it was written, since
the sizes it is times are known only where the element is placed. There
:func:`resolved` brings the declarations that hold one to units.

A value that takes a variable of :mod:`sigil.elements.variable` is kept as
it was written too, unread, since what the variable is is known only where
the element is placed. There :func:`bound` puts its value in its place and
has the declaration read.
"""

from __future__ import annotations

import dataclasses
from collections import defaultdict
from collections.abc import Mapping
from types import MappingProxyType

from sigil import _angle as angles
from sigil import _length as lengths
from sigil import _native
from sigil import _position as positions
from sigil import _travel as travel
from sigil import color as colors
from sigil import text as typesetting
from sigil._reports import about, unfollowed
from sigil.text import STYLE as _TEXT_STYLE
from . import border, covering, effect, ink, lettering
from . import outline, shadow, shorthand, stroke, transform, transition, variable
from .handlers import NAMES as _HANDLERS
from .held import held
from .kept import Kept
from .transform import TRANSFORM

__all__ = ["BOX", "GROUP", "INHERITED", "PAINT", "READ", "SETTING", "TAKEN", "TEXT_OPTIONS", "TYPE", "bound", "declarations", "in_units", "overlaid",
           "read", "refuse_options", "resolved"]

#: The declarations that paint an element's own box: what it is filled
#: with and how its fills blend, its border's colours and styles, how its corners are rounded or cut, the
#: shadows it casts, the strokes along its edge and the outline round it,
#: and the shape all of those follow in place of the box.
BOX = frozenset({"background", "background_blend_mode", "border_radius", "corner_shape", "box_shadow",
                 "border_shape"}) | border.NAMES | border.OUTLINE | stroke.NAMES

#: The declarations that say how an element and everything in it meet what
#: is beneath them, as one group: faded, blended, blurred, filtered, masked.
GROUP = frozenset({"opacity", "mix_blend_mode", "blur"}) | effect.EFFECTS

#: The declarations that paint an element: what every kind this package offers reads.
PAINT = BOX | GROUP | TRANSFORM

#: The declarations that are the type text is set in: every text style
#: property but its colour, which is painted, so that another colour sets
#: nothing again.
TYPE = frozenset(_TEXT_STYLE) - {"color"}

#: The declarations that say how the lines of a whole text are set, each an
#: argument of that name of :func:`sigil.text.layout`: where they and the last
#: of them are aligned, where a justified one opens, and what a text's box is
#: trimmed to.
SETTING = frozenset({"text_align", "text_align_last", "text_justify", "text_box_edge"})

#: The declarations text is set by, which an element takes from the one it
#: is in when it states none: its type, the colour it is painted in, the line
#: round its letters and whether that is over them, how its lines are set and
#: the shadows its glyphs cast; how the pixels of images are shown; whether
#: the pointer passes over it; and the variables a declaration takes by name.
INHERITED = TYPE | SETTING | frozenset(lettering.READ) | {"color", "text_shadow", "image_rendering", "pointer_events",
                                                              "variables"}

# What an element is given beside its declarations, which no rule states,
# each with what it is.
_GIVEN = {
    "key": "it names the element among its siblings",
    "children": "they are what the element holds",
    "paint": "it is the steps the element is painted by",
    "content": "it is what the element shows",
    "options": "they are its kind's own settings that are not declarations",
    "layout": "it is the layout's settings as one object, and each of them is stated by its own name, "
              "such as width=120",
    "classes": "they are the names a selector matches the element by",
    "stylesheet": "it is the rules that apply to the element and everything in it",
    **dict.fromkeys(sorted(_HANDLERS), "it is a function that is called when that happens to the one thing it is given to"),
}

#: The names an element of any kind takes for itself, so that nothing it
#: states by one reaches its layout: its paint and its type, how they
#: change, what states several of them at once, and what it is given
#: beside its declarations.
TAKEN = (PAINT | INHERITED | transition.NAMES | shorthand.NAMES | _GIVEN.keys()
         | (border.JOINED - {f"border_{side}_width" for side in border.SIDES}))

#: What text(...) takes beside its parts and its declarations: how the text
#: is broken into lines and set, which nothing states of a text but the call
#: that makes it. To an element of another kind they are names like any
#: other, for the kind to declare or the layout to take.
TEXT_OPTIONS = frozenset({"text_wrap", "max_lines", "text_overflow", "writing_mode", "paragraph_spacing", "move", "by"})


def refuse_options(names, options: frozenset, where: str) -> None:
    """Refuses, among the ``names`` of what is stated for an element, one of the ``options`` its maker alone is given."""
    for name in sorted(options.intersection(names)):
        raise TypeError(f"{where}: '{name}' is given to text(...) itself, not a declaration a rule states: "
                        f"it says how that one text is set or drawn")

#: What a tree is set in where no element says otherwise.
ROOT = {"color": "#000000", "text_align": "start", "font_size": 16.0, "variables": variable.NONE}


def _radii(name: str, value) -> float | str | tuple:
    """Corner radii: one for every corner, or CSS's two, three or four, clockwise from the top left.

    Each is a length, so a radius in ems or rems stays text until the tree
    brings it to units, or a share of the box, ``(share, True)``: of its
    width across the corner and of its height down it. Where one is a
    share there are four, whether or not they are alike.
    """
    # One radius for every corner, written as a number, is read without a question.
    if value.__class__ is float or value.__class__ is int:
        if 0 <= value <= lengths.FURTHEST:
            return float(value)
        if value < 0:
            raise ValueError(f"'{name}' takes radii of zero or more, not {value!r}")
        return lengths.number(name, value, "radii")
    parts = value if isinstance(value, (tuple, list)) else (value,)
    takes = (f"'{name}' takes a length, or up to four for the corners clockwise from the top left, each a number "
             f"or text such as '12px', '12pt', '1.5em', '0.75rem' or '50%', not {value!r}")
    try:
        if not 1 <= len(parts) <= 4:
            raise TypeError
        read = (positions.distance(name, part) for part in parts)
        parts = tuple((amount, share) if share else amount for amount, share in read)
    except TypeError:
        raise TypeError(takes) from None
    except ValueError as problem:
        raise ValueError(f"{takes}: {problem}") from None
    if any((part[0] if isinstance(part, tuple) else lengths.resolved(part, 1.0, 1.0)) < 0 for part in parts):
        raise ValueError(f"'{name}' takes radii of zero or more, not {value!r}")
    if len(parts) == 1:
        return parts * 4 if isinstance(parts[0], tuple) else parts[0]
    top_left, top_right, bottom_right, bottom_left = (
        (parts[0], parts[1], parts[0], parts[1]) if len(parts) == 2
        else (parts[0], parts[1], parts[2], parts[1]) if len(parts) == 3
        else parts)
    if top_left == top_right == bottom_right == bottom_left and not isinstance(top_left, tuple):
        return top_left
    return (top_left, top_right, bottom_right, bottom_left)


def _opacity(name: str, value) -> float:
    """How opaque: from 0 to 1, a number beyond either read as that end, as CSS reads one."""
    return min(1.0, max(0.0, lengths.number(name, value)))


def _sigma(name: str, value) -> float | str:
    sigma = lengths.read(name, value)
    if lengths.resolved(sigma, 1.0, 1.0) < 0:
        raise ValueError(f"'{name}' takes a blur of zero or more, not {value!r}")
    return sigma


def _size(name: str, value) -> float | str:
    size = lengths.read(name, value)
    if lengths.resolved(size, 1.0, 1.0) < 0:
        raise ValueError(f"'{name}' takes a size of zero or more, not {value!r}")
    return size


def _step(name: str, value) -> float | str:
    step = lengths.read(name, value)
    if lengths.resolved(step, 1.0, 1.0) < 0:
        raise ValueError(f"'{name}' takes a length of zero or more, not {value!r}")
    return step


def _line_height(name: str, value) -> float | str:
    """How tall a line is: a multiple of the size, zero or more, a length, or ``"normal"``, as tall as the face asks.

    A number is a multiple, so a length is text that names its unit, and
    stays text once it is in units: ``"16.0px"``.
    """
    takes = "a multiple of the size, a number such as 1.2, a length as text, such as '22px' or '1.2em', or 'normal'"
    if not isinstance(value, str):
        return lengths.number(name, value, takes, least=0.0)
    text = value.strip()
    if text == "normal":
        return text
    try:
        # Text with no unit might mean either, so it is refused.
        height = lengths.read(name, text if text[-1:].isalpha() else "")
    except ValueError:
        raise ValueError(f"'{name}' takes {takes}, not {value!r}") from None
    lengths.ranged(name, lengths.resolved(height, 1.0, 1.0), takes, value, least=0.0)
    return height if isinstance(height, str) else f"{height!r}px"


def _text(name: str, value) -> str:
    """Text the type is set by as written: a family's name, or CSS's variation or feature settings.

    Settings are read as text is set by, and a list that cannot be read
    whole is refused.
    """
    if not isinstance(value, str):
        what = "the name of a font family, such as 'Inter'" if name == "font_family" else (
            "CSS's settings as text, such as '\"wght\" 650'" if name == "font_variation_settings"
            else "CSS's settings as text, such as '\"tnum\", \"liga\" 0'")
        raise TypeError(f"'{name}' takes {what}, not {value!r}")
    if name != "font_family":
        try:
            _native.Paragraph("", {name: value})
        except ValueError as problem:
            raise ValueError(f"'{name}' takes CSS's settings as text: {problem}") from None
    return value


# The declarations a text is set by that are words, each with what it says and one of its values.
_WORDED = {
    "font_style": ("whether the letters are upright, a face's italic or leant over", "italic"),
    "font_synthesis": ("what is made up of a face its family lacks", "weight"),
    "font_variant_position": ("whether the forms of an index or an exponent are set", "super"),
    "font_variant_caps": ("which of a face's capitals are set", "small-caps"),
    "font_variant_numeric": ("which of a face's figures are set", "oldstyle-nums tabular-nums"),
    "font_variant_ligatures": ("which letters are drawn as one", "no-common-ligatures"),
    "font_variant_east_asian": ("which forms of Han characters are set", "traditional"),
    "font_variant_emoji": ("whether a sign that is an emoji too is drawn as one", "emoji"),
    "text_transform": ("which letters the text is set in instead of those it is written in", "uppercase"),
    "text_decoration_line": ("which lines are drawn with the letters", "underline line-through"),
    "text_decoration_style": ("how the lines with the letters are drawn", "wavy"),
    "text_underline_position": ("where an underline is put", "under"),
    "text_decoration_skip_ink": ("whether lines are broken for the letters that reach into them", "none"),
    "ruby_position": ("which side of its base what is set beside it is on", "under"),
    "ruby_align": ("how the narrower of a base and what is set beside it stands", "center"),
    "ruby_overhang": ("what an annotation wider than its base stands over", "none"),
    "text_emphasis_style": ("the mark beside each character", "filled dot"),
    "text_emphasis_position": ("which side of the text its marks are on", "under right"),
    "initial_letter_wrap": ("which lines beside an initial go by its shape", "first"),
    "word_break": ("where a word may be broken", "keep-all"),
    "overflow_wrap": ("whether a word too long for its line is broken", "anywhere"),
    "text_wrap_mode": ("whether lines break to fit their room", "nowrap"),
    "white_space_collapse": ("what is left of the white space a text is written with", "collapse"),
    "hyphenate_character": ("what a line ends in that breaks a word", "auto"),
    "direction": ("which way a text reads", "rtl"),
    "font_optical_sizing": ("whether a face made for several sizes is set in the drawing for its size", "auto"),
    "font_kerning": ("how letters are kerned", "normal"),
    "font_smooth": ("whether the edges of letters are smoothed", "never"),
    "text_spacing_trim": ("where full-width marks give up their blank halves", "trim-both"),
    "text_autospace": ("beside what a Han character is given room", "ideograph-alpha"),
    "lang": ("a language's tag", "ja"),
    "line_break": ("how strictly the rules of where a line may break are kept", "strict"),
    "no_line_start": ("the characters no line starts with", "\u30fc\u3063"),
    "no_line_end": ("the characters no line ends with", "\u00a3"),
    "hanging_punctuation": ("which marks hang past the edges of the lines", "first allow-end last"),
    "text_orientation": ("how the characters of a column stand", "upright"),
    "text_combine_upright": ("what is set across a column in the room of one character", "all"),
    "text_align_last": ("where the last line of a paragraph sits", "justify"),
    "text_justify": ("where a justified line opens", "inter-character"),
    "text_box_trim": ("which ends of a text are cut back to its letters", "trim-both"),
    "text_box_edge": ("what of the letters a text is cut back to", "cap alphabetic"),
}


def _worded(name: str, value) -> str:
    """Text a text is set by, tried on one with no words: the names each takes are the extension's."""
    what, such = _WORDED[name]
    if not isinstance(value, str):
        raise TypeError(f"'{name}' takes {what} as text, such as '{such}', not {value!r}")
    try:
        if name in _TEXT_STYLE:
            value = typesetting._slanted(value) if name == "font_style" else value
            _native.Paragraph("", {name: value})
        else:
            _native.Paragraph("", {}, **{name: value})
    except ValueError as problem:
        raise ValueError(f"'{name}' takes {what}: {problem}") from None
    return value


# The declarations whose value is a length, a percentage or a word, each with what it takes.
_WORDED_LENGTHS = {
    "text_decoration_thickness": "a length of zero or more, a percentage of the size of the type or 'auto'",
    "text_underline_offset": "a length, a percentage of the size of the type or 'auto'",
    "hyphenate_limit_zone": "a length of zero or more or a percentage of the line",
    "vertical_align": "a length above the baseline, a percentage of the height of the line or one of CSS's names",
}


def _reach(name: str, value) -> float | str:
    """A length, or a percentage or a word as it is written, whichever of them the extension takes for ``name``."""
    read = value.strip() if isinstance(value, str) else value
    if not isinstance(read, str) or read[:1] in "+-.0123456789" and not read.endswith("%"):
        read = lengths.read(name, value)
    tried = {name: lengths.resolved(read, 1.0, 1.0) if lengths.unresolved(read) else read}
    try:
        _native.Paragraph("", tried) if name in _TEXT_STYLE else _native.Paragraph("", {}, [(0, 0, tried)])
    except ValueError as problem:
        raise ValueError(f"'{name}' takes {_WORDED_LENGTHS[name]}: {problem}") from None
    return read


def _line_color(name: str, value):
    """The colour of the lines or the marks drawn with the letters, or the name of the letters' own."""
    if isinstance(value, str) and value.strip().lower() == ink.CURRENT:
        return ink.CURRENT
    try:
        colors.rgba(value)
    except (TypeError, ValueError) as problem:
        raise type(problem)(f"'{name}' takes a colour, or 'currentcolor', not {value!r}: {problem}") from None
    return value if isinstance(value, str) else tuple(value)


def _line_margin(name: str, value) -> float | str | tuple:
    """The room before and after every line: one length of zero or more for both, or the two."""
    parts = value if isinstance(value, (tuple, list)) else (value,)
    takes = f"'{name}' takes a length of zero or more, or two, before every line and after it, not {value!r}"
    if not 1 <= len(parts) <= 2:
        raise ValueError(takes)
    try:
        parts = tuple(lengths.read(name, part) for part in parts)
    except (TypeError, ValueError) as problem:
        raise type(problem)(f"{takes}: {problem}") from None
    if any(lengths.resolved(part, 1.0, 1.0) < 0 for part in parts):
        raise ValueError(takes)
    return parts[0] if parts[0] == parts[-1] else parts


def _tab_size(name: str, value) -> float | str:
    """How far apart the stops of a tab are: a number of spaces, zero or more, or a length.

    A length is text that names its unit, and stays text once it is in
    units: ``"32.0px"``.
    """
    takes = "a number of spaces, such as 4, or a length as text, such as '32px' or '2em'"
    if not isinstance(value, str):
        return lengths.number(name, value, takes, least=0.0)
    size = lengths.read(name, typesetting._tab_length(value))
    lengths.ranged(name, lengths.resolved(size, 1.0, 1.0), takes, value, least=0.0)
    return size if isinstance(size, str) else f"{size!r}px"


def _indent(name: str, value) -> float | str:
    """How far the first line starts in from the edge, or the lines the words beside the length say."""
    length, keywords = typesetting._indent(value)
    return typesetting._indented(lengths.read(name, length), keywords)


def _tab_stops(name: str, value) -> tuple[typesetting.TabStop, ...]:
    """The places a tab goes on to, each with what stands there of the text and what fills the gap."""
    stops = tuple(stop._replace(position=lengths.read(name, stop.position)) for stop in typesetting._tab_stops(value))
    _tried(name, [(0.0, stop.align, stop.leader) for stop in stops])
    return stops


def _limit_chars(name: str, value) -> str:
    """How many characters a word that is broken has: in all, before the hyphen and after it."""
    return _tried(name, typesetting._limit_chars(value))


def _limit_lines(name: str, value) -> int | str:
    """How many lines on end may break a word: a whole number, or ``"no-limit"``."""
    return _tried(name, typesetting._limit_lines(value))


def _initial_letter(name: str, value) -> int | float | str:
    """How many lines tall a span is set that starts a text, and the line it stands on."""
    return _tried(name, typesetting._initial_letter(value))


def _mojikumi(name: str, value) -> tuple:
    """The room between two characters by the kind of each."""
    return _tried(name, typesetting._mojikumi(value))


def _hanging_marks(name: str, value) -> tuple:
    """How much of each mark stands past the edge of a line."""
    return _tried(name, typesetting._hanging_marks(value))


def _limits(name: str, value) -> MappingProxyType:
    """The least and the most of each thing that gives in a justified line."""
    return MappingProxyType(_tried(name, typesetting._limits(value)))


def _tried(name: str, value):
    """``value``, once a text with no words has taken it for ``name``: what each takes is the extension's to say."""
    try:
        _native.Paragraph("", {name: value}) if name in _TEXT_STYLE else _native.Paragraph("", {}, [(0, 0, {name: value})])
    except (TypeError, ValueError) as problem:
        raise type(problem)(f"'{name}': {problem}") from None
    return value


# How lines of text are aligned: the names sigil.text.layout takes as ``text_align``.
_TEXT_ALIGNS = tuple(_native.Paragraph.TEXT_ALIGNS)


def _align(name: str, value) -> str:
    if not isinstance(value, str) or value not in _TEXT_ALIGNS:
        raise ValueError(f"'{name}' takes one of {', '.join(_TEXT_ALIGNS)}, not {value!r}")
    return value


#: How an image's source is fitted to the room its element has, by the names of CSS ``object-fit``.
FITS = ("fill", "contain", "cover", "none")


def _fit(name: str, value) -> str:
    if not isinstance(value, str) or value not in FITS:
        raise ValueError(f"'{name}' takes the way an image fits its box, one of {', '.join(FITS)}, not {value!r}")
    return value


#: How an image is drawn at another size than its own, by the names of CSS ``image-rendering``.
RENDERINGS = ("auto", "pixelated")


def _rendering(name: str, value) -> str:
    if value not in RENDERINGS:
        raise ValueError(f"'{name}' takes {' or '.join(RENDERINGS)}, not {value!r}")
    return value


#: The words ``pointer_events`` takes.
PASSINGS = ("auto", "none")


def _passed_over(name: str, value) -> str:
    if value not in PASSINGS:
        raise ValueError(f"'{name}' takes 'auto', or 'none' for the pointer to pass over it, not {value!r}")
    return value


def _blend(name: str, value) -> str:
    if not isinstance(value, str):
        raise TypeError(f"'{name}' takes the name of a blend, such as 'multiply', not {value!r}")
    try:
        # A layer takes the names there are: the binding holds the one list of them.
        _native.Picture().push(blend_mode=value)
    except ValueError as problem:
        raise ValueError(f"'{name}' takes the name of a blend, such as 'multiply', not {value!r}: {problem}") from None
    return value


def _blends(name: str, value) -> tuple[str, ...]:
    """How each of an element's fills meets those beneath it: the name of a blend, or a list of them."""
    listed = value.split(",") if isinstance(value, str) else value if isinstance(value, (tuple, list)) else (value,)
    if not listed:
        raise ValueError(f"'{name}' takes the name of a blend, such as 'multiply', or a list of them, not {value!r}")
    return tuple(_blend(name, each.strip() if isinstance(each, str) else each) for each in listed)


#: How each declaration with more than one spelling is read, by name. A
#: reader is given the name and the value as written, and answers the
#: value painting takes.
READ = {
    "background": ink.fills,
    "background_blend_mode": _blends,
    "color": ink.read,
    **{name: border.style if name.endswith("_style") else border.color for name in border.NAMES},
    "outline_color": ink.read,
    "outline_style": border.style,
    "outline_width": border.width,
    "outline_offset": border.offset,
    **stroke.READ,
    "border_radius": _radii,
    "corner_shape": outline.corner_shape,
    "border_shape": outline.shape,
    "box_shadow": shadow.box_shadows,
    "text_shadow": shadow.text_shadows,
    **lettering.READ,
    "opacity": _opacity,
    "mix_blend_mode": _blend,
    "blur": _sigma,
    **effect.READ,
    "translate_x": positions.distance,
    "translate_y": positions.distance,
    "rotate": angles.read,
    "skew_x": angles.read,
    "skew_y": angles.read,
    "scale": transform.factor,
    "scale_x": transform.factor,
    "scale_y": transform.factor,
    "transform_origin": positions.origin,
    "offset_path": travel.path,
    "offset_distance": positions.distance,
    "offset_rotate": transform.turn,
    "font_size": _size,
    "letter_spacing": lengths.read,
    "word_spacing": lengths.read,
    "line_height": _line_height,
    **dict.fromkeys(typesetting._NUMBERS, typesetting._number),
    "text_decoration_color": _line_color,
    "text_emphasis_color": _line_color,
    **dict.fromkeys(_WORDED_LENGTHS, _reach),
    "font_family": _text,
    "font_variation_settings": _text,
    "font_feature_settings": _text,
    **dict.fromkeys(_WORDED, _worded),
    "line_margin": _line_margin,
    "tab_size": _tab_size,
    "tab_stops": _tab_stops,
    "text_indent": _indent,
    "last_line_indent": lengths.read,
    "line_height_step": _step,
    "initial_letter": _initial_letter,
    "mojikumi": _mojikumi,
    "hanging_marks": _hanging_marks,
    "hyphenate_limit_chars": _limit_chars,
    "hyphenate_limit_lines": _limit_lines,
    "justification_limits": _limits,
    "text_align": _align,
    "object_fit": _fit,
    "object_position": positions.origin,
    "image_rendering": _rendering, "pointer_events": _passed_over,
    "variables": variable.stated,
}

# The declarations whose values may hold an em or a rem once read, and the
# ones among them that hold values with lengths of their own, each with
# what those lengths are called.
_RELATIVE = frozenset({"border_radius", "blur", "translate_x", "translate_y", "transform_origin", "font_size",
                       "letter_spacing", "word_spacing", "line_height", "line_margin", "text_decoration_thickness",
                       "text_underline_offset", "vertical_align", "hyphenate_limit_zone", "tab_size", "tab_stops",
                       "text_indent", "last_line_indent", "line_height_step", "box_shadow", "text_shadow", "outline_width", "outline_offset",
                       "mask_size", "offset_distance", "object_position",
                       "stroke", "stroke_width", "stroke_dasharray", "stroke_dashoffset", "stroke_corners", "text_stroke"})
_HOLDING = {"box_shadow": shadow.LENGTHS, "text_shadow": shadow.LENGTHS, "stroke": stroke.LENGTHS,
            "text_stroke": stroke.LENGTHS}


def _laid_over(name: str, value) -> MappingProxyType:
    """Declarations an element states for a moment of its own, each read as it is where the element states it now.

    One stated as ``None`` is kept as :data:`~sigil.elements.variable.UNSET`: at that moment the element does not
    state it.
    """
    if not isinstance(value, Mapping):
        raise TypeError(f"'{name}' takes a dictionary of declarations, such as dict(opacity=0), not {value!r}")
    given = {}
    # An element may leave otherwise than it changes while it is there, and starts to change as it does then.
    for each, stated in (value if name == "starting_style" and "transition" in value
                         else shorthand.expanded(dict(value))).items():
        if (each in _GIVEN or each in ("transition", "variables", *_MOMENTS)
                or name == "starting_style" and each in transition.NAMES):
            raise TypeError(f"'{name}' takes declarations that can change, and '{each}' is not one")
        given[each] = variable.UNSET if stated is None else read(each, held(stated))
    return MappingProxyType(given)


# The declarations an element states for a moment of its own.
_MOMENTS = ("starting_style", "ending_style")

# The declarations read as they are where a variable is taken inside them: each part of them is read apart.
_PARTED = frozenset({"variables", *_MOMENTS})

READ.update(transition.READ, starting_style=_laid_over, ending_style=_laid_over)


def overlaid(under: dict, over: dict) -> dict:
    """The declarations ``over`` stated on top of ``under``, and so the ones each states for an element's start or end."""
    merged = covering.overlaid(under, over)
    if "variables" in under and "variables" in over:
        merged["variables"] = MappingProxyType({**under["variables"], **over["variables"]})
    for name in _MOMENTS:
        if name in under and name in over:
            merged[name] = MappingProxyType(covering.overlaid(under[name], over[name]))
    return merged


class Stated(dict):
    """What an element states, as a dict that refuses to be written to: a copy of what it is made from."""

    __slots__ = ()

    def _refuse(self, *given, **named):
        raise TypeError("what an element states is read, never written: describe another element, or restate a "
                        "mounted one with placed.set")

    __setitem__ = __delitem__ = __ior__ = setdefault = update = pop = popitem = clear = _refuse


#: What is held of a group of declarations none of which is stated, shared by every element that states none.
NOTHING = Stated()


#: The classes of values that are neither a maker nor a function and hold none.
SIMPLE = frozenset({str, int, float, bool})

# What an element states of how its declarations change, looked for among the names each element states.
_CHANGES = transition.NAMES


# What declarations were read as: under each name, by the text or the whole
# number written, the value painting takes and whether it holds an em or a
# rem. The name and what was written decide a reading alone, and neither
# changes, so an entry is never stale. It stays while it is asked for
# within the bound its name has, for as long as the program runs. A value
# that is refused is not kept, so it is refused again wherever it is
# written.
_READINGS: defaultdict[str, Kept] = defaultdict(lambda: Kept(16384))


def _reading(name: str, value) -> tuple[object, bool]:
    """What a declaration :data:`READ` has a reader for reads as, and whether that holds an em or a rem.

    Text and whole numbers are read once while they are kept. Nothing else
    is kept: a truth value and a fraction equal whole numbers and are not
    read as they are, and other values may change or not be hashed.
    """
    if value.__class__ is not str and value.__class__ is not int:
        read = _read_by(READ[name], name, value)
        return read, name in _RELATIVE and _unresolved(name, read)
    kept = _READINGS[name]
    found = kept[value]
    if found is None:
        read = _read_by(READ[name], name, value)
        found = (read, name in _RELATIVE and _unresolved(name, read))
        kept.put(value, found)
    return found


def _read_by(reader, name: str, value):
    """What a reader has a declaration read as, or its refusal, which says that it is about that one."""
    try:
        return reader(name, value)
    except Exception as problem:
        raise about(problem, name)


def read(name: str, value):
    """One declaration's value as painting takes it.

    A name :data:`READ` has a reader for is read by it, and refused there
    when its value cannot be; any other value is answered as written, and
    so is one that takes a variable, which is read once it is bound.
    """
    if value.__class__ not in SIMPLE and name not in _PARTED and variable.holds(value):
        return value
    return _reading(name, value)[0] if name in READ else value


def declarations(kind, given: dict, typed=None, *, reading: bool = True) -> tuple[dict, dict, dict, bool, bool, int]:
    """An element's keyword arguments sorted into layout settings, own and inherited declarations.

    ``kind`` is the element's :class:`~sigil.elements.Kind`: its
    ``declares`` are the names the element may state of its own, a type
    or colour name is inherited, and every other name is a setting of the
    layout. ``None`` says nothing: a name given it is taken out of
    ``given``, as if it had not been written. ``typed`` is a layout's settings object, whose fields that
    are not what they are when unstated are settings too: one that is says
    nothing, as an object holds a value for every field whether or not
    its author wrote one, and neither does one the object works out itself. Each value in ``given`` is put back into it as
    :func:`~sigil.elements.held.held` has it, and own and inherited
    declarations are read by :func:`read` on the way, unless ``reading``
    is false because ``given`` was held and read already, as a rule's
    declarations are. Answered after the three are whether one of them,
    once read, holds an em or a rem, whether every one was given as a
    value of :data:`SIMPLE`, and what is known only where the element is
    placed: 0 for nothing, :data:`~sigil.elements.variable.FOLLOWS` where one
    holds a signal or a computed, which is left as it is, and else
    :data:`~sigil.elements.variable.TAKES` where one states variables or takes
    one, so that :func:`bound` has something to do.
    """
    # Each is a dict of its own from the first declaration it holds.
    settings = own = inherited = NOTHING
    relative, simple, varies, silent = False, True, 0, False
    if typed is not None:
        for field in dataclasses.fields(typed):
            value = getattr(typed, field.name) if field.init else None
            if value is not None and not _unstated(field, value):
                if settings is NOTHING:
                    settings = {}
                settings[field.name] = value
                late = variable.holds(value)
                if late > varies:
                    varies = late
    declares = kind.declares
    for name, value in given.items():
        if value is None:
            silent = True
            continue
        declaring = name in declares
        if declaring or name in _CHANGES:
            if reading and not declaring and name in _MOMENTS and kind._given and isinstance(value, Mapping):
                refuse_options(value.keys() - declares, kind._given, f"'{name}'")
            if own is NOTHING:
                own = {}
            declared = own
        elif name in INHERITED:
            if inherited is NOTHING:
                inherited = {}
            declared = inherited
        else:
            if settings is NOTHING:
                settings = {}
            if value.__class__ not in SIMPLE:
                simple = False
                if reading:
                    given[name] = value = held(value)
                late = variable.holds(value)
                if late > varies:
                    varies = late
            settings[name] = value
            continue
        if value.__class__ not in SIMPLE:
            simple = False
            if reading:
                given[name] = value = held(value)
            late = variable.holds(value)
            if late or name == "variables":
                varies = max(varies, late, variable.TAKES)
                if name not in _PARTED or late == variable.FOLLOWS:
                    declared[name] = value
                    continue
        try:
            if name in kind._reads:
                if reading:
                    value = _read_by(kind._reads[name], name, value)
                    relative = relative or name in _RELATIVE and _unresolved(name, value)
            elif name in READ:
                if reading:
                    value, holds = _reading(name, value)
                    relative = relative or holds
                elif not relative and name in _RELATIVE:
                    relative = _unresolved(name, value)
        except (TypeError, ValueError) as problem:
            raise unfollowed(problem, value)
        declared[name] = value
    if silent:
        for name in [name for name, value in given.items() if value is None]:
            del given[name]
    return settings, own, inherited, relative, simple, varies


def _unstated(field: dataclasses.Field, value) -> bool:
    """Whether a field of a layout's settings object holds the value it has when it is not stated."""
    default = field.default
    if default is None:
        return False
    if default is dataclasses.MISSING:
        if field.default_factory is dataclasses.MISSING:
            return False
        # A list among them is a tuple in what an element holds.
        default = held(field.default_factory())
    try:
        return value is default or bool(value == default)
    except Exception:
        return False


def bound(declared: dict, find) -> tuple[dict, bool]:
    """Declarations with each variable they take the value ``find`` answers for its name, read as painting takes them.

    One that takes a variable with no value and no fallback is left out,
    as CSS has it. Answered after them is whether one holds an em or a rem.
    """
    settled, relative = {}, False
    for name, value in declared.items():
        if name in _MOMENTS:
            value = MappingProxyType(bound(value, find)[0])
        elif name != "variables" and value.__class__ not in SIMPLE and variable.holds(value):
            value = _read_by(lambda _, each: variable.bound(each, find), name, value)
            if value is variable.UNSET:
                continue
            value = read(name, value)
        settled[name] = value
        relative = relative or name in _RELATIVE and value is not variable.UNSET and _unresolved(name, value)
    return settled, relative


def _unresolved(name: str, value) -> bool:
    """Whether a declaration :data:`READ` has read holds an em or a rem, which it keeps as text."""
    if name in _HOLDING:
        return any(lengths.unresolved(getattr(each, part)) for each in value for part in _HOLDING[name])
    return lengths.unresolved(value)


def in_units(name: str, value, em: float, rem: float):
    """What a declaration :data:`READ` has read is with every em in it times ``em`` and every rem times ``rem``."""
    if name in ("line_height", "tab_size"):
        # A number is a multiple of the size, or of a space, so a length keeps its unit.
        return f"{lengths.resolved(value, em, rem)!r}px" if lengths.unresolved(value) else value
    if name in _HOLDING:
        return tuple(dataclasses.replace(each, **{part: lengths.resolved(getattr(each, part), em, rem)
                                                  for part in _HOLDING[name]})
                     for each in value)
    if name == "text_indent":
        length, keywords = typesetting._indent(value)
        return typesetting._indented(lengths.resolved(length, em, rem), keywords)
    if name == "tab_stops":
        return tuple(stop._replace(position=lengths.resolved(stop.position, em, rem)) for stop in value)
    if name in _WORDED_LENGTHS and not lengths.unresolved(value):
        # A percentage or a word is as it was written.
        return value
    return lengths.resolved(value, em, rem)


def resolved(declared: dict, em: float, rem: float) -> dict:
    """Declarations as :func:`declarations` read them, with every em times ``em`` and every rem times ``rem``.

    The same dictionary when none holds an em or a rem, so declarations
    that state none are never copied.
    """
    changed = {name: in_units(name, value, em, rem) for name, value in declared.items()
               if name in _RELATIVE and _unresolved(name, value)}
    return {**declared, **changed} if changed else declared
