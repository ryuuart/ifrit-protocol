"""Spans: stretches of a text element's content set apart from the rest.

A text element shows a string, or strings and spans in the order they
read. A :class:`Span` states the type and ink of its stretch; what it
does not state is the text element's, or that of the span it is in::

    text("Signal ", span("lost", weight=700, ink="#ff5a4e"), " on channel ", span(3, underline=True))

The text is still one paragraph: it breaks into lines, aligns and is
measured as a whole, and a span changes only how its own characters are
set and painted.
"""

from __future__ import annotations

from typing import Iterable, Iterator

from .. import color as colors
from ..text import STYLE

__all__ = ["STATES", "Span", "flat", "span"]

#: What a span may state: the ink its stretch is painted in, and every
#: text style property but the colour, which is the ink.
STATES = frozenset({"ink"} | (set(STYLE) - {"color"}))


class Span:
    """A stretch of text and the type and ink it states for itself.

    ``parts`` are strings, numbers and spans, in the order they read. A
    span inside a span has what the outer one states wherever it states
    nothing itself. ``ink`` is a colour.
    """

    __slots__ = ("parts", "style")

    def __init__(self, *parts, **style):
        self.parts = tuple(_parts(parts))
        for name, value in style.items():
            if name not in STATES:
                raise TypeError(f"a span states type and ink, and '{name}' is neither: "
                                f"use one of {', '.join(sorted(STATES))}")
            if name == "ink" and value is not None:
                try:
                    colors.rgba(value)
                except (TypeError, ValueError):
                    raise TypeError(f"a span's 'ink' is a colour, not {value!r}") from None
        self.style = {name: value for name, value in style.items() if value is not None}

    def __eq__(self, other) -> bool:
        return isinstance(other, Span) and (self.parts, self.style) == (other.parts, other.style)

    __hash__ = None

    def __repr__(self) -> str:
        stated = "".join(f", {name}={value!r}" for name, value in self.style.items())
        return f"span({', '.join(repr(part) for part in self.parts)}{stated})"


def span(*parts, **style) -> Span:
    """A stretch of a text element's content set in its own type and ink."""
    return Span(*parts, **style)


def _parts(parts) -> Iterator["str | Span"]:
    """Parts as given, with lists and generators opened, ``None`` dropped and numbers written out."""
    for part in parts:
        if part is None or part is False:
            continue
        if isinstance(part, (str, Span)):
            yield part
        elif isinstance(part, (int, float)):
            yield str(part)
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
