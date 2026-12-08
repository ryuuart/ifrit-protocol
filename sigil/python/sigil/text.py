"""Text set into lines of positioned glyphs.

:func:`layout` shapes and breaks a string and returns a :class:`Layout`:
its size, its lines and where every glyph sits. A layout is drawn whole,
or glyph by glyph when each glyph is to move on its own: every glyph
knows its cluster and its word, gives its outline as a path, and is drawn
wherever a :class:`Placed` puts it. A :class:`Flow` is a column with
shapes cut out of it, for text that runs round things.

A soft hyphen (``"\u00ad"``) in the text is a place a word may break: it
shows nothing unless a line ends there, and then the line ends in a
hyphen. :func:`hyphenate` puts them where a language breaks its words.

Every position counts characters of the Python string, never bytes.
"""

from __future__ import annotations

import os
from typing import Iterable, NamedTuple, Sequence

from . import _native
from ._native import Flow, Fonts, Path, hyphenate
from .geometry import Transform, coefficients

__all__ = ["Flow", "Fonts", "Layout", "Line", "Glyph", "Placed", "layout", "hyphenate", "default_fonts", "register_font"]

#: The properties a text style holds.
STYLE = (
    "family", "size", "weight", "italic", "stretch", "line_height", "letter_spacing",
    "word_spacing", "variations", "features", "color", "underline", "strikethrough",
)

_default: Fonts | None = None
_current: list[Fonts] = []


def default_fonts() -> Fonts:
    """The faces text is set in when no sketch is running: the machine's own."""
    global _default
    if _current:
        return _current[-1]
    if _default is None:
        _default = Fonts(system=True)
    return _default


class _Using:
    """Makes a collection of faces the one text is set in, inside a ``with``."""

    def __init__(self, fonts: Fonts):
        self.fonts = fonts

    def __enter__(self) -> Fonts:
        _current.append(self.fonts)
        return self.fonts

    def __exit__(self, *problem) -> None:
        _current.pop()


def using(fonts: Fonts) -> _Using:
    return _Using(fonts)


def register_font(source: str | os.PathLike | bytes, fonts: Fonts | None = None) -> list[str]:
    """Adds the faces of a font file, or of a font file's bytes, and names their families."""
    if not isinstance(source, (bytes, bytearray, memoryview)):
        with open(source, "rb") as file:
            source = file.read()
    return (fonts or default_fonts()).register(bytes(source))


class Line(NamedTuple):
    """One line: the characters it holds and where it sits in the layout.

    In vertical text a line is a column: ``left`` and ``width`` are where
    it stands and how thick it is, ``top`` and ``bottom`` where its text
    starts and ends, and ``baseline`` the x that glyphs lying on their
    side stand on.
    """

    start: int
    end: int
    baseline: float
    top: float
    bottom: float
    left: float
    width: float


class Glyph(NamedTuple):
    """One glyph: which run and line hold it, the character it begins, its cluster and word, and its origin.

    ``cluster`` and ``word`` count from the start of the text. A word is
    a stretch with no white space in it, and white space counts with the
    word before it.
    """

    run: int
    index: int
    line: int
    character: int
    cluster: int
    word: int
    x: float
    y: float
    advance: float


class Placed(NamedTuple):
    """One glyph of a layout and where to draw it.

    ``transform`` puts the glyph's origin on the baseline and turns and
    scales the glyph about it. ``paint`` of ``None`` keeps the paint the
    glyph would have had.
    """

    run: int
    index: int
    transform: Transform
    paint: object = None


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
    def vertical(self) -> bool:
        """Whether the lines are columns that read downward."""
        return self.native.vertical

    @property
    def baseline(self) -> float:
        """How far the first line's baseline is below the layout's top."""
        return self.lines[0].baseline if self.lines else 0.0

    @property
    def glyphs(self) -> list[Glyph]:
        if self._glyphs is None:
            self._glyphs = [Glyph(*glyph) for glyph in self.native.glyphs()]
        return self._glyphs

    @property
    def words(self) -> list[list[Glyph]]:
        """The glyphs of each word, in the order the text has its words."""
        words: list[list[Glyph]] = [[] for _ in range(self.native.words)]
        for glyph in self.glyphs:
            words[glyph.word].append(glyph)
        return words

    @property
    def clusters(self) -> list[list[Glyph]]:
        """The glyphs of each cluster, in the order the text has them: a letter with its marks, a ligature."""
        clusters: list[list[Glyph]] = [[] for _ in range(self.native.clusters)]
        for glyph in self.glyphs:
            clusters[glyph.cluster].append(glyph)
        return clusters

    @property
    def overflow(self) -> int | None:
        """The character from which the text is not set, for want of room or of lines, or ``None`` when all of it is."""
        return self.native.overflow

    def rest(self, glyph: Glyph) -> Placed:
        """Where the layout itself puts a glyph."""
        return Placed(glyph.run, glyph.index, Transform.translate(glyph.x, glyph.y))

    def outline(self, glyph: Glyph | None = None) -> Path:
        """One glyph's outline about its own origin, or with none every glyph's in the layout's coordinates."""
        if glyph is None:
            return self.native.outline()
        return self.native.outline(glyph.run, glyph.index)

    def along(self, path: Path, start: float = 0.0) -> list[Placed]:
        """Where every glyph goes when the lines run along a path, starting ``start`` along it.

        The first line's baseline lies on the path and later lines run
        beside it. Each glyph is turned to the path where its middle
        lies; one that falls past the end of an open path is left out.
        """
        return [Placed(run, index, Transform(transform))
                for run, index, transform in self.native.along(path, float(start))]

    def draw_placed(self, picture, placed: Iterable[Placed],
                    transform: Transform | Sequence[float] | None = None, paint=None) -> None:
        """Records placed glyphs into a picture, each in its own paint or, having none, in ``paint``."""
        self.native.draw_placed(
            picture,
            [(run, index, coefficients(where), paint if own is None else own)
             for run, index, where, own in placed],
            coefficients(transform))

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
           width: float | None = None, flow=None, wrap: str = "wrap", indent: float = 0.0,
           hanging: bool = False, max_lines: int | None = None, ellipsis: str | None = None,
           writing_mode: str = "horizontal-tb", height: float | None = None,
           paragraph_spacing: float = 0.0,
           fonts: Fonts | None = None, **style) -> Layout:
    """Sets ``text`` in ``style``.

    ``spans`` restyle ranges of characters, each ``(start, end, style)``;
    ``width`` is where lines break, and with none a line ends only where
    the text does; ``align`` is one of start, center, end, left, right or
    justify.

    ``wrap`` chooses where text set to a ``width`` breaks, by the names
    CSS gives ``text-wrap``: ``"wrap"`` lets each line take all that
    fits; ``"balance"`` keeps that many lines and makes them as near one
    length as they can be, for a heading; ``"pretty"`` leaves the least
    ragged edge and no word alone on the last line, for running text.

    ``indent`` starts the first line of every paragraph in from the edge;
    a line break in the text ends a paragraph. With ``hanging`` every
    line but the first takes the indent instead, which is what a bullet
    hangs into. ``paragraph_spacing`` is the room left between one
    paragraph and the next.

    ``max_lines`` is the most lines that are set, and :attr:`Layout.overflow`
    then says where the text left unset starts. With an ``ellipsis`` the
    end of the text that is set gives way until the ellipsis fits after
    it, whether the text stopped at ``max_lines`` or ran out of flow.

    ``writing_mode`` is ``"horizontal-tb"``, or ``"vertical-rl"`` for
    columns that read downward and stack from the right, as Chinese and
    Japanese are set, or ``"vertical-lr"`` for columns that stack from
    the left. Vertical text breaks its columns at ``height`` and takes no
    ``width``; each character stands upright or lies on its side as
    Unicode says it does, and :attr:`Layout.lines` are the columns.

    With a ``flow`` the lines fill the stretches the flow opens, each
    aligned within its own, and ``width`` is not used. A flow is a
    :class:`Flow`, or anything with a ``width`` and a
    ``band(top, height)`` that returns the open stretches of that band
    as ``(start, length)`` pairs, an empty list for a band with no room,
    or ``None`` where the flow ends. ``top`` is how far down the text
    has come and only grows; a flow that puts its bands elsewhere on the
    page, as linked columns do, also has a ``page_top(top)`` that
    returns where the band just asked for stands.
    """
    spans = [(start, end, _style(dict(span))) for start, end, span in (spans or [])]
    if writing_mode != "horizontal-tb":
        if width is not None:
            raise ValueError("vertical text breaks its columns at a height: give height, not width")
        width = height
    elif height is not None:
        raise ValueError("horizontal text breaks its lines at a width: a height is for vertical text")
    native = _native.layout_text(fonts or default_fonts(), text, _style(style), spans, align, width, flow, wrap,
                                 float(indent), bool(hanging), max_lines, ellipsis, writing_mode,
                                 float(paragraph_spacing))
    return Layout(native, text)
