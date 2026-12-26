"""Spans: stretches of a text element's content set apart from the rest.

A text element shows a string, or strings and spans in the order they
read. A :class:`Span` states the type and colour of its stretch; what it
does not state is the text element's, or that of the span it is in::

    text("Signal ", span("lost", font_weight=700, color="#ff5a4e"), " on channel ",
         span(3, text_decoration="underline"))

A :class:`Ruby` is a stretch with a short text set small beside it, which
says how it is read or what it means::

    text(ruby("東京", "とうきょう"), "へ行く")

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
from difflib import get_close_matches
from typing import Iterable, Iterator, Unpack

from sigil import color as colors
from sigil import _length as lengths
from sigil import _native
from sigil._reports import unfollowed
from sigil.text import _RUBY_SIZE, _SHORTHANDS, SPAN_STYLE, STYLE
from . import following, shorthand
from ._declared import SpanDeclarations, TypeDeclarations
from .style import in_units, read
from .variable import Var

__all__ = ["STATES", "Ruby", "Span", "bound", "flat", "holds_ruby", "resolved", "ruby", "sources", "span", "unresolved"]

# What is of the lines of a whole text, which no stretch of it states.
_WHOLE = frozenset(_native.Paragraph.WHOLE_STYLE)

#: What a span may state: every text style property, the colour its stretch
#: is painted in among them, but those of the lines of a whole text, how
#: it stands against the text it is in, and the colour behind it.
STATES = (frozenset(STYLE) - _WHOLE) | frozenset(SPAN_STYLE)

# What the annotation of a ruby does not state, which is one line by itself:
# how it stands in a line, what is beside it, and where it is broken.
_BESIDE = frozenset({*SPAN_STYLE, *_native.Paragraph.UNANNOTATED_STYLE})
_BESIDE |= {name for name, (states, _) in _SHORTHANDS.items() if _BESIDE.issuperset(states)}

# What a span states that may be an em or a rem once read.
_LENGTHS = ("font_size", "letter_spacing", "word_spacing", "line_height", "text_decoration_thickness",
            "text_underline_offset", "vertical_align", "tab_size")


# What of a span is a colour, and no paint.
_COLOURS = ("color", "background")

# How the names of what is of a box begin, of which a span has only what is behind it.
_BOX = ("padding", "margin", "border", "outline", "box_shadow", "corner_shape")


class Span:
    """A stretch of text and the type and colour it states for itself.

    ``parts`` are strings, numbers and spans, in the order they read, and
    iterables of them in order, such as lists and generators, which are
    opened; ``None``, ``True`` and ``False`` are nothing, and a dict, a set
    and bytes are refused, as an element's children are. A span inside a
    span has what the outer one states wherever it states nothing
    itself. ``color`` is a colour, never a gradient, and so is
    ``background``, which is behind the span's own words.

    A part, and what the span states, may be a signal or a computed, whose
    present value the text that shows the span has in its place.
    """

    __slots__ = ("parts", "style", "_unresolved", "_follows")

    def __init__(self, *parts, **style: Unpack[SpanDeclarations]):
        self.parts = tuple(_parts(parts))
        for name, value in style.items():
            if name in _WHOLE:
                raise TypeError(f"'{name}' is of a whole text and its lines: the text or an element round it states "
                                f"it, and a span does not")
            if name.startswith(_BOX):
                raise TypeError(f"'{name}' is of an element's box, and a span has none: its background is as tall as its "
                                f"type and as wide as its words, which a no-break space '\\u00a0' at either end of them "
                                f"widens")
            if name not in STATES and name not in _SHORTHANDS:
                known = STATES | _SHORTHANDS.keys()
                near = get_close_matches(name, sorted(known), 1)
                raise TypeError(f"a span states type and its colour, and '{name}' is neither: " + (
                    f"use one of {', '.join(sorted(known))}" if not near else f"did you mean '{near[0]}'?"))
            if value.__class__ is Var:
                raise TypeError(f"a span takes no variable, and its '{name}' was given {value!r}: the text or an element "
                                f"round it takes one")
            if name in _COLOURS and value is not None and value.__class__ not in following.LIVE:
                try:
                    colors.rgba(value)
                except (TypeError, ValueError) as problem:
                    raise unfollowed(type(problem)(f"a span's '{name}' takes a colour, not {value!r}"
                                                   f"{'' if callable(value) else f': {problem}'}"), value) from None
        if several := _SHORTHANDS.keys() & style.keys():
            live = any(following.holds(style[name]) for name in several)
            style = shorthand.spread(style) if live else shorthand.expanded(style, False)
        self.style = {name: _read(name, value) for name, value in style.items() if value is not None} if style else {}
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


def span(*parts, **style: Unpack[SpanDeclarations]) -> Span:
    """A stretch of a text element's content set in its own type and colour."""
    return Span(*parts, **style)


class Ruby(Span):
    """A stretch of text, its base, with a short text set small beside it, its annotation.

    ``parts`` are those of the base, set as what the ruby is in is, or as a
    span among them states. ``annotation`` is a :class:`Span` with what the
    annotation states for itself, its size among it, which is half that
    of the base unless it says so.
    """

    __slots__ = ("annotation",)

    def __init__(self, base, annotation, **style: Unpack[TypeDeclarations]):
        super().__init__(base)
        for name in style:
            if name in _BESIDE:
                raise TypeError(f"'{name}' is not of the annotation of a ruby, which is one line by itself with nothing "
                                f"beside it: a span round the ruby states it")
        self.annotation = annotation = Span(annotation, **style)
        if any(isinstance(part, Span) for part in annotation.parts):
            raise TypeError("the annotation of a ruby is one text in one style, which the ruby states, and holds no spans")
        self._unresolved = self._unresolved or annotation._unresolved
        self._follows = self._follows or annotation._follows

    def __eq__(self, other) -> bool:
        return isinstance(other, Ruby) and (self.parts, self.annotation) == (other.parts, other.annotation)

    __hash__ = None

    def __repr__(self) -> str:
        base = repr(self.parts[0]) if len(self.parts) == 1 else repr(list(self.parts))
        return f"ruby({base}, {repr(self.annotation)[len('span('):]}"


def ruby(base, annotation, **style: Unpack[TypeDeclarations]) -> Ruby:
    """A part of a text with a short text set small beside it: how it is read, or what it means.

    ``base`` and ``annotation`` are the ``<ruby>`` and the ``<rt>`` of HTML. The
    base is a string, a span, or a list of parts, set as the text round it
    is. The annotation is a string, or a list of strings, numbers and
    signals, set as the base is, in half its size, but for what ``style``
    states of the type and the colour of the annotation alone. An em in
    its ``font_size`` is times the size of the base.

    ``ruby_position`` is which side of the base it is on, ``ruby_align`` how
    the narrower of the two stands in the room of the wider, and
    ``ruby_overhang`` what an annotation wider than its base may stand over:
    each is stated here, or by the text or any element round it.

    A line does not break within a base. A word whose characters each have a
    reading of their own is a ruby for each, and a base with two
    annotations is a ruby in a ruby.
    """
    return Ruby(base, annotation, **style)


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
            raise unfollowed(TypeError(f"a part of a text is a string, a number or a span, not {part!r}"), part)


def _read(name: str, value) -> object:
    """What a span states, as painting takes it."""
    if name == "background":
        # An element's is a list of paints, and a span's a colour, which is read already.
        return value
    try:
        return read(name, value)
    except (TypeError, ValueError) as problem:
        raise unfollowed(problem, value)


def flat(content) -> tuple[str, tuple[tuple[int, int, dict], ...], tuple[tuple[int, int, str, dict], ...]]:
    """What a text element shows as one string, the stretches of it that are set apart, and what is set beside some.

    Each stretch is ``(start, end, style)`` in characters of the string,
    its style in the words of :func:`sigil.text.layout`. A span is listed
    before the spans inside it, which is the order that lays the inner
    one's style over the outer's. Each annotation is ``(start, end, text,
    style)``, that of a ruby within another before the other's.
    """
    if not isinstance(content, Span):
        return (str(content), (), ())
    pieces: list[str] = []
    stretches: list = []
    beside: list = []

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
        if part.__class__ is Ruby and end > start and (written := "".join(part.annotation.parts)):
            beside.append((start, end, written, dict(part.annotation.style)))
        return end

    walk(content, 0)
    return ("".join(pieces), tuple(stretch for stretch in stretches if stretch is not None), tuple(beside))


def holds_ruby(content: Span) -> bool:
    """Whether a ruby is among the parts of a span, or in a span inside it."""
    return any(isinstance(part, Span) and (part.__class__ is Ruby or holds_ruby(part)) for part in content.parts)


def sources(content: Span) -> Iterator:
    """The signals and computeds in a span and the spans inside it, each as often as it stands there."""
    for part in content.parts:
        if isinstance(part, Span):
            yield from sources(part)
        else:
            yield from following.sources(part)
    yield from following.sources(content.style)
    if content.__class__ is Ruby:
        yield from sources(content.annotation)


def bound(content: Span, values: Mapping) -> Span:
    """A span with what ``values`` has for each signal and computed in its place."""
    if not content._follows:
        return content
    parts = [bound(part, values) if isinstance(part, Span) else following.bound(part, values) for part in content.parts]
    if content.__class__ is Ruby:
        annotation = bound(content.annotation, values)
        return Ruby(parts, annotation.parts, **annotation.style)
    return Span(*parts, **{name: following.bound(value, values) for name, value in content.style.items()})


def unresolved(content) -> bool:
    """Whether what a text element shows has a span in it that states an em or a rem."""
    return isinstance(content, Span) and content._unresolved


def resolved(content, size: float, rem: float):
    """What a text element shows, with every em and rem its spans state in units.

    ``size`` is the text element's own size and ``rem`` the root's. A
    span's ``font_size`` in ems is times the size of what it is in, and its
    spacing and its ``line_height`` in ems times its own size. What an
    annotation is in is its base, half whose size is its own where it
    states none. Content with no em or rem in it is answered as it is.
    """
    if not unresolved(content):
        return content

    def within(part: Span, around: float, unstated: float) -> Span:
        style = part.style
        own = lengths.resolved(style["font_size"], around, rem) if "font_size" in style else unstated
        style = {name: own if name == "font_size" else in_units(name, value, own, rem) if name in _LENGTHS else value
                 for name, value in style.items()}
        parts = [within(piece, own, own) if isinstance(piece, Span) else piece for piece in part.parts]
        if part.__class__ is not Ruby:
            return Span(*parts, **style)
        base = _size(parts, own)
        annotation = within(part.annotation, base, base * _RUBY_SIZE)
        return Ruby(parts, annotation.parts, **annotation.style)

    return within(content, size, size)


def _size(parts, around: float) -> float:
    """The size a base is in, whose lengths are in units: that of a span that is all of it, or of the text round it."""
    while len(parts) == 1 and isinstance(parts[0], Span):
        around, parts = parts[0].style.get("font_size", around), parts[0].parts
    return around
