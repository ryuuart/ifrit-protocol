"""Spans: stretches of a text element's content set apart from the rest.

A text element shows a string, or strings and spans in the order they
read. A :class:`Span` states the type and ink of its stretch; what it
does not state is the text element's, or that of the span it is in::

    text("Signal ", span("lost", weight=700, ink="#ff5a4e"), " on channel ", span(3, underline=True))

The text is still one paragraph: it breaks into lines, aligns and is
measured as a whole, and a span changes only how its own characters are
set and painted.

A span's ``size``, ``letter_spacing`` and ``word_spacing`` are lengths,
read as an element's are. Its ``size`` in ems is times the size of what
it is in, the text or the span round it; its spacing in ems is times its
own size; a rem is times the size of the tree's root. :func:`resolved`
brings them to units once the tree knows those sizes.
"""

from __future__ import annotations

from collections.abc import Mapping, Set
from typing import Iterable, Iterator

from sigil import color as colors
from sigil import _length as lengths
from sigil.text import STYLE
from .style import read

__all__ = ["STATES", "Span", "flat", "resolved", "span", "unresolved"]

# What is of the lines of a whole text, which no stretch of it states.
_WHOLE = frozenset({"no_line_start", "no_line_end", "hanging_punctuation", "line_margin"})

#: What a span may state: the ink its stretch is painted in, and every
#: text style property but the colour, which is the ink, and those of the
#: lines of a whole text.
STATES = frozenset({"ink"} | (set(STYLE) - _WHOLE - {"color"}))

# What a span states that may be an em or a rem once read.
_LENGTHS = ("size", "letter_spacing", "word_spacing")


class Span:
    """A stretch of text and the type and ink it states for itself.

    ``parts`` are strings, numbers and spans, in the order they read, and
    iterables of them in order, such as lists and generators, which are
    opened; ``None``, ``True`` and ``False`` are nothing, and a dict, a set
    and bytes are refused, as an element's children are. A span inside a
    span has what the outer one states wherever it states nothing
    itself. ``ink`` is a colour.
    """

    __slots__ = ("parts", "style", "_unresolved")

    def __init__(self, *parts, **style):
        self.parts = tuple(_parts(parts))
        for name, value in style.items():
            if name in _WHOLE:
                raise TypeError(f"'{name}' is of a whole text and its lines: the text or an element round it states "
                                f"it, and a span does not")
            if name not in STATES:
                raise TypeError(f"a span states type and ink, and '{name}' is neither: "
                                f"use one of {', '.join(sorted(STATES))}")
            if name == "ink" and value is not None:
                try:
                    colors.rgba(value)
                except (TypeError, ValueError) as problem:
                    raise type(problem)(f"a span's 'ink' takes a colour, not {value!r}: {problem}") from None
        self.style = {name: read(name, value) for name, value in style.items() if value is not None} if style else {}
        if "line_height" in self.style and self.style["line_height"] is None:
            raise ValueError("a span's 'line_height' takes a number: 'normal' is what a text or an element round it "
                             "states, and a span that states none has that of the text it is in")
        # Whether this span, or one inside it, states an em or a rem: a
        # length read as one is kept as the text it was written in.
        unresolved = False
        if self.style:
            for name in _LENGTHS:
                if isinstance(self.style.get(name), str):
                    unresolved = True
        for part in self.parts:
            if isinstance(part, Span) and part._unresolved:
                unresolved = True
        self._unresolved = unresolved

    def __eq__(self, other) -> bool:
        return isinstance(other, Span) and (self.parts, self.style) == (other.parts, other.style)

    __hash__ = None

    def __repr__(self) -> str:
        stated = "".join(f", {name}={value!r}" for name, value in self.style.items())
        return f"span({', '.join(repr(part) for part in self.parts)}{stated})"


def span(*parts, **style) -> Span:
    """A stretch of a text element's content set in its own type and ink."""
    return Span(*parts, **style)


# What is iterable but holds no parts, nor children, in an order: bytes,
# which are not text, and a dict or a set.
_UNORDERED = (bytes, bytearray, memoryview, Mapping, Set)


def _unordered(value) -> str:
    """Why bytes, a dict or a set are not a list of parts, nor of children, as a refusal says it."""
    if isinstance(value, (bytes, bytearray, memoryview)):
        return "bytes are not text until they are decoded"
    return "a dict or a set holds nothing in an order, so a list of its keys or values is given instead"


def _parts(parts) -> Iterator["str | Span"]:
    """Parts as given: lists and generators opened, ``None``, ``True`` and ``False`` dropped, numbers written out."""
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
            style = {"color" if name == "ink" else name: value for name, value in part.style.items()}
            stretches[slot] = (start, end, style)
        return end

    walk(content, 0)
    return ("".join(pieces), tuple(stretch for stretch in stretches if stretch is not None))


def unresolved(content) -> bool:
    """Whether what a text element shows has a span in it that states an em or a rem."""
    return isinstance(content, Span) and content._unresolved


def resolved(content, size: float, rem: float):
    """What a text element shows, with every em and rem its spans state in units.

    ``size`` is the text element's own size and ``rem`` the root's. A
    span's ``size`` in ems is times the size of what it is in, and its
    spacing in ems times its own size. Content with no em or rem in it is
    answered as it is.
    """
    if not unresolved(content):
        return content

    def in_units(part: Span, around: float) -> Span:
        style = part.style
        own = lengths.resolved(style["size"], around, rem) if "size" in style else around
        style = {name: own if name == "size" else lengths.resolved(value, own, rem) if name in _LENGTHS else value
                 for name, value in style.items()}
        return Span(*(in_units(piece, own) if isinstance(piece, Span) else piece for piece in part.parts), **style)

    return in_units(content, size)
