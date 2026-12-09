"""Text set into lines of positioned glyphs.

:func:`layout` shapes and breaks a string and returns a :class:`Layout`:
its size, its lines and where every glyph sits. A layout is drawn whole,
or glyph by glyph when each glyph is to move on its own.

Every position counts characters of the Python string, never bytes.
"""

from __future__ import annotations

import threading
from typing import Iterable, NamedTuple, Sequence

from . import _native
from .geometry import Transform, coefficients

__all__ = ["Layout", "Line", "Glyph", "layout", "families", "installed"]

#: The properties a text style holds.
STYLE = (
    "family", "size", "weight", "italic", "stretch", "line_height", "letter_spacing",
    "word_spacing", "variations", "features", "color", "underline", "strikethrough",
)

_machine = threading.local()


def _fonts() -> _native.Fonts:
    """The machine's fonts, searched once for each thread that sets text."""
    fonts = getattr(_machine, "fonts", None)
    if fonts is None:
        fonts = _machine.fonts = _native.Fonts()
    return fonts


def families() -> list[str]:
    """Every font family installed on this machine, sorted."""
    return _fonts().families()


def installed(family: str) -> bool:
    """Whether a family of exactly this name is installed on this machine."""
    return _fonts().has(family)


class Line(NamedTuple):
    """One line: the characters it holds and where it sits in the layout."""

    start: int
    end: int
    baseline: float
    top: float
    bottom: float
    left: float
    width: float


class Glyph(NamedTuple):
    """One glyph: which run and line hold it, the character it begins, and its origin."""

    run: int
    index: int
    line: int
    character: int
    x: float
    y: float
    advance: float


class Layout:
    """Text after setting."""

    __slots__ = ("native", "text", "lines", "_glyphs")

    def __init__(self, native: _native.TextLayout, text: str):
        self.native = native
        self.text = text
        self.lines = [Line(*line) for line in native.lines()]
        self._glyphs: list[Glyph] | None = None

    @property
    def width(self) -> float:
        return self.native.width

    @property
    def height(self) -> float:
        return self.native.height

    @property
    def baseline(self) -> float:
        """How far the first line's baseline is below the layout's top."""
        return self.lines[0].baseline if self.lines else 0.0

    @property
    def glyphs(self) -> list[Glyph]:
        if self._glyphs is None:
            self._glyphs = [Glyph(*glyph) for glyph in self.native.glyphs()]
        return self._glyphs

    def draw(self, picture, transform: Transform | Sequence[float] | None = None, paint=None,
             stroke_width: float | None = None) -> None:
        """Records the layout into a picture with its top left corner at the transform's origin."""
        self.native.draw(picture, coefficients(transform), paint, stroke_width)

    def draw_glyph(self, picture, glyph: Glyph, transform: Transform | Sequence[float] | None = None,
                   paint=None, about: Transform | None = None) -> None:
        """Records one glyph of a layout placed by ``transform``.

        ``about`` turns and scales the glyph about its own origin on the
        baseline before it is carried to where the layout put it.
        """
        placed = Transform() if transform is None else Transform(coefficients(transform))
        placed = placed @ Transform.translate(glyph.x, glyph.y)
        if about is not None:
            placed = placed @ about
        self.native.draw_glyph(picture, glyph.run, glyph.index, placed.coefficients, paint)


def _style(properties: dict) -> dict:
    for name in properties:
        if name not in STYLE:
            raise ValueError(f"'{name}' is not a text style property: use one of {', '.join(STYLE)}")
    return {name: value for name, value in properties.items() if value is not None}


def layout(text: str, *, spans: Iterable[tuple[int, int, dict]] | None = None, align: str = "start",
           width: float | None = None, **style) -> Layout:
    """Sets ``text`` in ``style``, in the fonts installed on this machine.

    ``spans`` restyle ranges of characters, each ``(start, end, style)``;
    ``width`` is where lines break, and with none a line ends only where
    the text does; ``align`` is one of start, center, end, left, right or
    justify.
    """
    spans = [(start, end, _style(dict(span))) for start, end, span in (spans or [])]
    native = _native.layout_text(_fonts(), text, _style(style), spans, align, width)
    return Layout(native, text)
