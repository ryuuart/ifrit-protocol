"""Spans: stretches of a text element's content set apart from the rest.

A text element shows a string, or strings and spans in the order they
read. A :class:`Span` states the type and colour of its stretch; what it
does not state is the text element's, or that of the span it is in::

    text("Signal ", span("lost", font_weight=700, color="#ff5a4e"), " on channel ",
         span(3, text_decoration="underline"))

The text is still one paragraph: it breaks into lines, aligns and is
measured as a whole, and a span changes only how its own characters are
set and painted.

A span's ``font_size``, ``letter_spacing``, ``word_spacing``,
``line_height``, ``tab_size``, ``vertical_align`` and the thickness and the offset of its
lines take lengths, read as an element's are. Its ``font_size`` in
ems is times the size of what it is in, the text or the span round it;
the others in ems are times its own size; a rem is times the size of the
tree's root. :func:`resolved`
brings them to units once the tree knows those sizes.
"""

from __future__ import annotations

from collections.abc import Mapping, Set
from typing import Iterable, Iterator

from sigil import color as colors
from sigil import _length as lengths
from sigil.text import _SHORTHANDS, SPAN_STYLE, STYLE
from . import following, shorthand
from .style import in_units, read

__all__ = ["STATES", "Span", "bound", "flat", "resolved", "sources", "span", "unresolved"]

# What is of the lines of a whole text, which no stretch of it states.
_WHOLE = frozenset({"no_line_start", "no_line_end", "hanging_punctuation", "line_margin", "hyphenate_limit_lines",
                    "hyphenate_limit_zone", "direction", "text_indent", "last_line_indent", "tab_stops",
                    "line_height_step", "justification_limits"})

#: What a span may state: every text style property, the colour its stretch
#: is painted in among them, but those of the lines of a whole text, and how
#: it stands against the text it is in.
STATES = (frozenset(STYLE) - _WHOLE) | frozenset(SPAN_STYLE)

# What a span states that may be an em or a rem once read.
_LENGTHS = ("font_size", "letter_spacing", "word_spacing", "line_height", "text_decoration_thickness",
            "text_underline_offset", "vertical_align", "tab_size")


class Span:
    """A stretch of text and the type and colour it states for itself.

    ``parts`` are strings, numbers and spans, in the order they read, and
    iterables of them in order, such as lists and generators, which are
    opened; ``None``, ``True`` and ``False`` are nothing, and a dict, a set
    and bytes are refused, as an element's children are. A span inside a
    span has what the outer one states wherever it states nothing
    itself. ``color`` is a colour, never a gradient.

    A part, and what the span states, may be a signal or a computed, whose
    present value the text that shows the span has in its place.
    """

    __slots__ = ("parts", "style", "_unresolved", "_follows")

    def __init__(self, *parts, **style):
        self.parts = tuple(_parts(parts))
        for name, value in style.items():
            if name in _WHOLE:
                raise TypeError(f"'{name}' is of a whole text and its lines: the text or an element round it states "
                                f"it, and a span does not")
            if name not in STATES and name not in _SHORTHANDS:
                raise TypeError(f"a span states type and its colour, and '{name}' is neither: "
                                f"use one of {', '.join(sorted(STATES | _SHORTHANDS.keys()))}")
            if name == "color" and value is not None and value.__class__ not in following.LIVE:
                try:
                    colors.rgba(value)
                except (TypeError, ValueError) as problem:
                    raise type(problem)(f"a span's 'color' takes a colour, not {value!r}: {problem}") from None
        if several := _SHORTHANDS.keys() & style.keys():
            live = any(following.holds(style[name]) for name in several)
            style = shorthand.spread(style) if live else shorthand.expanded(style, False)
        self.style = {name: read(name, value) for name, value in style.items() if value is not None} if style else {}
        # Whether this span, or one inside it, states an em or a rem: a
        # length read as one is kept as the text it was written in.
        unresolved = follows = False
        if self.style:
            for name in _LENGTHS:
                if lengths.unresolved(self.style.get(name)):
                    unresolved = True
            for value in self.style.values():
                if value.__class__ in following.LIVE:
                    follows = True
        for part in self.parts:
            if part.__class__ is not str:
                if isinstance(part, Span):
                    unresolved, follows = unresolved or part._unresolved, follows or part._follows
                elif part.__class__ in following.LIVE:
                    follows = True
        self._unresolved = unresolved
        # Whether a signal or a computed is in it, itself or in a span inside it.
        self._follows = follows

    def __eq__(self, other) -> bool:
        return isinstance(other, Span) and (self.parts, self.style) == (other.parts, other.style)

    __hash__ = None

    def __repr__(self) -> str:
        stated = "".join(f", {name}={value!r}" for name, value in self.style.items())
        return f"span({', '.join(repr(part) for part in self.parts)}{stated})"


def span(*parts, **style) -> Span:
    """A stretch of a text element's content set in its own type and colour."""
    return Span(*parts, **style)


# What is iterable but holds no parts, nor children, in an order: bytes,
# which are not text, and a dict or a set.
_UNORDERED = (bytes, bytearray, memoryview, Mapping, Set)


def _unordered(value) -> str:
    """Why bytes, a dict or a set are not a list of parts, nor of children, as a refusal says it."""
    if isinstance(value, (bytes, bytearray, memoryview)):
        return "bytes are not text until they are decoded"
    return "a dict or a set holds nothing in an order, so a list of its keys or values is given instead"


def _parts(parts) -> Iterator:
    """Parts as given: lists and generators opened, ``None``, ``True`` and ``False`` dropped, numbers written out.

    What is left are strings, spans, and signals and computeds as they are.
    """
    for part in parts:
        if isinstance(part, (str, Span)):
            yield part
        elif part is None or part is True or part is False:
            continue
        elif isinstance(part, (int, float)):
            yield str(part)
        elif isinstance(part, _UNORDERED):
            raise TypeError(f"a part of a text is a string, a number or a span, not {part!r}: {_unordered(part)}")
        elif isinstance(part, Iterable):
            yield from _parts(part)
        elif part.__class__ in following.LIVE:
            yield part
        else:
            raise TypeError(f"a part of a text is a string, a number or a span, not {part!r}")


def flat(content) -> tuple[str, tuple[tuple[int, int, dict], ...]]:
    """What a text element shows as one string, and the stretches of it that are set apart.

    Each stretch is ``(start, end, style)`` in characters of the string,
    its style in the words of :func:`sigil.text.layout`. A span is listed
    before the spans inside it, which is the order that lays the inner
    one's style over the outer's.
    """
    if not isinstance(content, Span):
        return (str(content), ())
    pieces: list[str] = []
    stretches: list = []

    def walk(part: Span, start: int) -> int:
        slot = len(stretches)
        stretches.append(None)
        end = start
        for piece in part.parts:
            if isinstance(piece, Span):
                end = walk(piece, end)
            else:
                pieces.append(piece)
                end += len(piece)
        if part.style and end > start:
            stretches[slot] = (start, end, dict(part.style))
        return end

    walk(content, 0)
    return ("".join(pieces), tuple(stretch for stretch in stretches if stretch is not None))


def sources(content: Span) -> Iterator:
    """The signals and computeds in a span and the spans inside it, each as often as it stands there."""
    for part in content.parts:
        if isinstance(part, Span):
            yield from sources(part)
        else:
            yield from following.sources(part)
    yield from following.sources(content.style)


def bound(content: Span, values: Mapping) -> Span:
    """A span with what ``values`` has for each signal and computed in its place."""
    if not content._follows:
        return content
    return Span(*(bound(part, values) if isinstance(part, Span) else following.bound(part, values)
                  for part in content.parts),
                **{name: following.bound(value, values) for name, value in content.style.items()})


def unresolved(content) -> bool:
    """Whether what a text element shows has a span in it that states an em or a rem."""
    return isinstance(content, Span) and content._unresolved


def resolved(content, size: float, rem: float):
    """What a text element shows, with every em and rem its spans state in units.

    ``size`` is the text element's own size and ``rem`` the root's. A
    span's ``font_size`` in ems is times the size of what it is in, and its
    spacing and its ``line_height`` in ems times its own size. Content with no em or rem in it is
    answered as it is.
    """
    if not unresolved(content):
        return content

    def within(part: Span, around: float) -> Span:
        style = part.style
        own = lengths.resolved(style["font_size"], around, rem) if "font_size" in style else around
        style = {name: own if name == "font_size" else in_units(name, value, own, rem) if name in _LENGTHS else value
                 for name, value in style.items()}
        return Span(*(within(piece, own) if isinstance(piece, Span) else piece for piece in part.parts), **style)

    return within(content, size)
