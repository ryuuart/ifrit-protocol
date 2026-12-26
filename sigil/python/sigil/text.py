"""Text set into lines of positioned glyphs.

:func:`layout` shapes and breaks a string and returns a
:class:`TextLayout`: its size, its lines and where every glyph sits. A
graphics draws a layout whole, or glyph by glyph when each glyph is to
move on its own: every glyph knows its cluster and its word, gives its
outline as a path, and is drawn wherever a :class:`PlacedGlyph` puts it. A
:class:`Flow` is a part of a page with shapes cut out of it, for text that runs
round things. A :class:`Paragraph` is the same text kept, to be measured
and set at one width after another with its letters shaped once.

A soft hyphen (``"\u00ad"``) in the text is a place a word may break: it
shows nothing unless a line ends there, and then the line ends in a
hyphen. :func:`hyphenate` puts them where a language breaks its words.

Every position counts characters of the Python string, never bytes.
"""

from __future__ import annotations

import math
import os
import threading
from collections.abc import Mapping
from functools import lru_cache
from typing import Callable, Iterable, Literal, NamedTuple, Sequence

from . import _angle as angles
from . import _length as lengths
from . import _native
from . import _position as positions
from . import _travel as travel
from . import color as colors
from ._native import Flow, Path, hyphenate
from ._stops import CURRENT
from .geometry import Transform, coefficients

__all__ = ["Flow", "TextLayout", "Line", "Glyph", "Annotation", "InlineBox", "Paragraph", "PlacedGlyph", "PlacedBox", "TabStop",
           "layout", "hyphenate", "families", "installed", "register_font"]

#: The properties a text style holds, as the extension reads them.
STYLE: tuple[str, ...] = tuple(_native.Paragraph.STYLE)

#: What a span states besides, which say how it stands against the text it is in.
SPAN_STYLE: tuple[str, ...] = tuple(_native.Paragraph.SPAN_STYLE)

_machine = threading.local()

# Every font registered, its bytes and the family it was given, in the order they were: the fonts of each thread take
# those they have not. One is added under the lock, so that every thread takes them in one order.
_registered: list[tuple[bytes, str | None]] = []
_registering = threading.Lock()


def _fonts() -> _native.Fonts:
    """The machine's fonts and those registered, searched once for each thread that sets text."""
    fonts = getattr(_machine, "fonts", None)
    if fonts is None:
        fonts, _machine.taken = _native.Fonts(), 0
        _machine.fonts = fonts
    while _machine.taken < len(_registered):
        fonts.register(*_registered[_machine.taken])
        _machine.taken += 1
    return fonts


def _revision() -> int:
    """A number that is another once a font has been registered, by which what was set before is known to be stale."""
    return len(_registered)


def families() -> list[str]:
    """Every font family text can be set in, installed on this machine or registered, sorted."""
    return _fonts().families()


def installed(family: str) -> bool:
    """Whether a family of exactly this name is installed on this machine, or registered."""
    return _fonts().has(family)


def register_font(source: str | os.PathLike[str] | bytes | bytearray | memoryview, family: str | None = None) -> list[str]:
    """Registers a font for text to be set in, from its file or its bytes, and returns the family names it is found by.

    ``source`` is a TrueType or OpenType font or a collection of them: the
    path of its file, or its bytes. Its faces are found from then on by
    ``font_family`` as any installed one is, under ``family``, or under the
    name each states for itself. A family registered stands in place of one
    of its name that the machine has. Several fonts registered under one
    family are its weights, its widths and its italics, by what each states
    of itself, and of two that state the same the later is used::

        path = Path(__file__).parent / "Signal.ttf"
        [family] = register_font(path)
        text("Signal", font_family=family)

    It is registered for the whole program, for as long as it runs, and
    registering the same again changes nothing. A tree and a
    :class:`Paragraph` that set text before are set again; a
    :class:`TextLayout` stays as it was set.

    A file that cannot be read raises the :class:`OSError` that opening it
    does, and what is no font a :class:`ValueError`, a font packed for the web as
    WOFF among them. The text of a :class:`sigil.page.Page` is not set in
    what is registered here.
    """
    path = None
    if isinstance(source, (str, os.PathLike)):
        path = os.fspath(source)
        with open(path, "rb") as file:
            source = file.read()
    elif not isinstance(source, (bytes, bytearray, memoryview)):
        raise TypeError(f"a font is registered from the path of its file or from its bytes, not {source!r}")
    if family is not None and not isinstance(family, str):
        raise TypeError(f"'family' takes the name a font is to be found by, such as 'Signal', not {family!r}")
    data = bytes(source)
    with _registering:
        fonts = _fonts()
        before = fonts.revision
        families = fonts.register(data, family, path)
        if fonts.revision != before:
            _registered.append((data, family))
            _machine.taken += 1
    return families


class Line(NamedTuple):
    """One line: the characters it holds and where it sits in the layout.

    In vertical text a line is a column: ``left`` and ``width`` are where
    it stands and how thick it is, ``top`` and ``bottom`` where its text
    starts and ends, and ``baseline`` the x that glyphs lying on their
    side stand on.

    ``ascent`` and ``descent`` are how far the line's faces reach above
    the baseline and below it, the farthest of any on the line, whatever
    the ``line_height`` and the boxes in it make of ``top`` and
    ``bottom``. What a ``line_height`` leaves over them is half above and
    half below. In a column they reach right of the baseline and left of
    it.
    """

    start: int
    end: int
    baseline: float
    top: float
    bottom: float
    left: float
    width: float
    ascent: float
    descent: float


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


class InlineBox(NamedTuple):
    """Room in a line of text for something the author draws there: a picture, a chip, a formula.

    It stands in place of one ``"\\ufffc"`` of the text, and lines break
    beside it as beside a word. ``vertical_align`` is CSS's:
    ``"baseline"``, ``"sub"``, ``"super"``, ``"text-top"``,
    ``"text-bottom"``, ``"middle"``, ``"top"`` or ``"bottom"``, or how far
    its foot is above the baseline: a length, an em of it times the size of
    the text, or a percentage of the height of the line. In a column the
    baseline is the column's middle, as it is for the characters that
    stand upright there, and a length is how far to the right of it the
    middle of the box stands.
    """

    width: float
    height: float
    vertical_align: str | float = "baseline"


class TabStop(NamedTuple):
    """A place along the lines of a text that a tab goes on to, one of its ``tab_stops``.

    ``position`` is how far it is from the edge the lines start at, a
    length. ``align`` is what stands there of the text after the tab, up to
    the next tab or the end of the line: its ``"left"``, its ``"center"``, its
    ``"right"``, or with ``"decimal"`` the first full stop in it, and with
    ``"decimal ,"`` the first of that character, or the end of what has none. ``leader``
    is text set over and over in the gap the tab leaves, such as ``"."``.
    """

    position: float | str
    align: str = "left"
    leader: str = ""


class PlacedBox(NamedTuple):
    """Where an inline box stands in a layout: which box and line it is, its left and top edges, and its size."""

    index: int
    line: int
    x: float
    y: float
    width: float
    height: float


class Annotation(NamedTuple):
    """Where something set small beside a line stands: which line, the characters it is beside, and the room it takes.

    It is the annotation of a ruby, or the emphasis marks of a stretch of the
    line that is in one style, from the first character that is marked to
    the last.
    """

    line: int
    start: int
    end: int
    x: float
    y: float
    width: float
    height: float


class PlacedGlyph(NamedTuple):
    """One glyph of a layout and where to draw it.

    ``transform`` puts the glyph's origin on the baseline and turns and
    scales the glyph about it. A ``fill`` of ``None`` keeps the paint the
    glyph would have had. ``font_variation_settings`` moves this glyph alone
    along the axes of a variable face, ``'"wght" 700'``, and those it does not
    name stay where the text has them. It changes what is drawn and not where:
    every glyph stands where the text was set.
    """

    run: int
    index: int
    transform: Transform
    fill: object = None
    font_variation_settings: str | None = None


#: How outlines are drawn: the width, the cap, the join, the miter limit, the dashes and where they start.
_Stroke = tuple[float, str, str, float, Sequence[float] | None, float]


class TextLayout:
    """Text after setting."""

    __slots__ = ("_native", "text", "_lines", "_glyphs")

    def __init__(self, native: _native.TextLayout, text: str):
        self._native = native
        self.text = text
        self._lines: list[Line] | None = None
        self._glyphs: list[Glyph] | None = None

    @property
    def lines(self) -> list[Line]:
        if self._lines is None:
            self._lines = [Line(*line) for line in self._native.lines()]
        return self._lines

    @property
    def width(self) -> float:
        return self._native.width

    @property
    def height(self) -> float:
        return self._native.height

    @property
    def vertical(self) -> bool:
        """Whether the lines are columns that read downward."""
        return self._native.vertical

    @property
    def baseline(self) -> float:
        """How far the first line's baseline is below the layout's top."""
        return self.lines[0].baseline if self.lines else 0.0

    @property
    def glyphs(self) -> list[Glyph]:
        if self._glyphs is None:
            self._glyphs = [Glyph(*glyph) for glyph in self._native.glyphs()]
        return self._glyphs

    @property
    def inline_boxes(self) -> list[PlacedBox]:
        """Where each inline box stands, for the boxes in lines that are set."""
        return [PlacedBox(*box) for box in self._native.inline_boxes()]

    @property
    def annotations(self) -> list[Annotation]:
        """What is set small beside the lines, rubies and emphasis marks, in the order the text has them.

        Their glyphs are none of :attr:`glyphs`: they are drawn with the whole
        layout, and are in its :meth:`outline`.
        """
        return [Annotation(*annotation) for annotation in self._native.annotations()]

    @property
    def words(self) -> list[list[Glyph]]:
        """The glyphs of each word, in the order the text has its words."""
        words: list[list[Glyph]] = [[] for _ in range(self._native.words)]
        for glyph in self.glyphs:
            words[glyph.word].append(glyph)
        return words

    @property
    def clusters(self) -> list[list[Glyph]]:
        """The glyphs of each cluster, in the order the text has them: a letter with its marks, a ligature."""
        clusters: list[list[Glyph]] = [[] for _ in range(self._native.clusters)]
        for glyph in self.glyphs:
            clusters[glyph.cluster].append(glyph)
        return clusters

    @property
    def overflow_start(self) -> int | None:
        """The character from which the text is not set, for want of room or of lines, or ``None`` when all of it is."""
        return self._native.overflow_start

    def rest(self, glyph: Glyph) -> PlacedGlyph:
        """Where the layout itself puts a glyph."""
        return PlacedGlyph(glyph.run, glyph.index, Transform.translate(glyph.x, glyph.y))

    def outline(self, glyph: Glyph | None = None, *, font_variation_settings: str | None = None) -> Path:
        """One glyph's outline about its own origin, or with none every glyph's in the layout's coordinates.

        ``font_variation_settings`` is where on the axes of its face the one
        glyph is drawn, as a :class:`PlacedGlyph` has it.
        """
        if glyph is None:
            if font_variation_settings is not None:
                raise ValueError("'font_variation_settings' is where one glyph is drawn on the axes of its face: give "
                                 "outline the glyph, or set the text with them")
            return self._native.outline()
        return self._native.outline(glyph.run, glyph.index, font_variation_settings)

    def on_path(self, path: Path, start_offset: float | str = 0.0, *,
                text_anchor: Literal["start", "middle", "end"] = "start",
                side: Literal["left", "right", "auto"] = "left",
                baseline_shift: float | str = 0.0, text_length: float | str | None = None,
                length_adjust: Literal["spacing", "spacingAndGlyphs"] = "spacing",
                offset_rotate: Literal["auto", "reverse"] | str | float = "auto") -> list[PlacedGlyph]:
        """Where every glyph goes when the lines run along a path, the first subpath of it.

        The first line's baseline lies on the path and later lines run
        beside it. Each glyph is turned to the path where its middle
        lies; one that falls past the end of an open path is left out,
        and a closed path is gone round again, where SVG stops after one
        round. Text set in columns runs along no path.

        ``start_offset`` is how far along the path the text stands, a length
        or a share of the path such as ``"75%"``, and ``text_anchor`` which
        part of the text stands there, by SVG's names: its ``"start"``, its
        ``"middle"`` or its ``"end"``. ``baseline_shift`` is how far off the
        path the baseline is, the way the letters rise, and below 0 the other
        way.

        ``side`` is SVG's: ``"left"`` of one who travels the path, which on
        a ring drawn clockwise is outside it, or ``"right"``, where the text
        runs the other way and ``start_offset`` is measured from the path's
        end. With ``"auto"`` it is the left, but text most of whose glyphs
        would be upside down there is turned over where it stands.

        ``text_length`` is the length each line is brought to, a length or a
        share of the path: ``"100%"`` runs from end to end of it. SVG's
        ``length_adjust`` says what gives way: ``"spacing"``, the room
        between letters, or ``"spacingAndGlyphs"``, the letters with it.

        ``offset_rotate`` is how each glyph is turned, about the middle of
        its foot, as a motion path turns what it carries: ``"auto"`` as the
        path heads, ``"auto -90deg"`` a quarter turn back from that, like
        the spokes of a ring, or an angle such as ``0`` for all alike.
        """
        if self.vertical:
            raise ValueError("text set in columns does not run along a path: set it with writing_mode='horizontal-tb'")
        _worded(text_anchor=text_anchor, side=side, length_adjust=length_adjust)
        length = None if text_length is None else positions.distance("text_length", text_length, relative=False)
        if length is not None and length[0] < 0.0:
            raise ValueError(f"'text_length' takes a length of zero or more, not {text_length!r}")
        placed = self._native.on_path(path, positions.distance("start_offset", start_offset, relative=False),
                                      text_anchor, side,
                                      lengths.read("baseline_shift", baseline_shift, relative=False), length,
                                      length_adjust, travel.turn(offset_rotate))
        return [PlacedGlyph(run, index, Transform(transform)) for run, index, transform in placed]

    def _draw_placed(self, picture, placed: Iterable[PlacedGlyph],
                     transform: Transform | Sequence[float] | None = None, paint=None) -> None:
        """Records placed glyphs into a picture, each in its own paint or, having none, in ``paint``.

        A glyph with no paint of its own whose colour a span stated keeps that colour.
        """
        self._native.draw_placed(
            picture,
            [(run, index, coefficients(where), own, axes) for run, index, where, own, axes in placed],
            coefficients(transform), paint)

    def _with_span_colors(self, colors: Sequence) -> "TextLayout":
        """This layout with each span that stated a colour in the one ``colors`` gives it, in the order of the spans.

        A span given ``None`` keeps its colour. Nothing is set again.
        """
        return TextLayout(self._native.with_span_colors(list(colors)), self.text)

    def _draw_backgrounds(self, picture, transform: Transform | Sequence[float] | None = None) -> None:
        """Records what is behind the words of its spans, which is beneath all else of the text and is in no paint of its."""
        self._native.draw_backgrounds(picture, coefficients(transform))

    def _draw(self, picture, transform: Transform | Sequence[float] | None = None, paint=None,
              stroke: _Stroke | None = None, over_spans: bool = False) -> None:
        """Records the layout into a picture with its top left corner at the transform's origin.

        ``paint`` is what the text is painted in, but for a span that
        stated a colour, which keeps it unless ``over_spans``. With a
        ``stroke`` the letters are drawn in outline. What is behind the
        words of a span is not drawn: :meth:`_draw_backgrounds` lays it down
        before.
        """
        if stroke is None:
            self._native.draw(picture, coefficients(transform), paint, over_spans)
        else:
            self._native.draw(picture, coefficients(transform), paint, over_spans, *stroke)


# The size text is set in when none is stated.
_SIZE = 16.0

# How large the type of what is set beside a base is, as a share of the size of the base, when it states none.
_RUBY_SIZE = _native.Paragraph.RUBY_SIZE

# What says by a word how text is set, each with one of its words.
_WORDS = {
    "text_align": "start", "text_wrap": "balance", "writing_mode": "vertical-rl", "text_align_last": "auto",
    "text_justify": "inter-word", "text_box_trim": "trim-both", "text_box_edge": "cap alphabetic",
    "font_style": "italic", "font_synthesis": "weight", "font_variant_position": "super",
    "font_variant_caps": "small-caps", "font_variant_numeric": "tabular-nums",
    "font_variant_ligatures": "no-common-ligatures", "font_variant_east_asian": "full-width",
    "font_variant_emoji": "emoji", "text_transform": "uppercase", "text_decoration": "underline",
    "text_decoration_line": "underline", "text_decoration_style": "wavy", "text_underline_position": "under",
    "text_decoration_skip_ink": "none", "ruby_position": "under", "ruby_align": "center", "ruby_overhang": "none",
    "text_emphasis": "filled dot", "text_emphasis_style": "filled dot", "text_emphasis_position": "under right",
    "initial_letter_wrap": "first",
    "font_optical_sizing": "auto", "font_kerning": "auto", "text_spacing_trim": "normal",
    "text_autospace": "no-autospace", "line_break": "strict",
    "text_orientation": "upright", "text_combine_upright": "digits 2", "font_smooth": "never",
    "word_break": "keep-all", "overflow_wrap": "anywhere", "text_wrap_mode": "nowrap", "white_space": "pre-line",
    "white_space_collapse": "collapse", "hyphenate_character": "auto", "direction": "rtl",
    "hanging_punctuation": "first", "text_anchor": "middle", "side": "left", "length_adjust": "spacing",
}


def _worded(**given: object) -> None:
    """Refuses by its name what is said by a word and was given anything but text."""
    for name, value in given.items():
        if name in _WORDS and not isinstance(value, str):
            raise TypeError(f"'{name}' takes a word as text, such as '{_WORDS[name]}', not {value!r}") from None


#: What one ``text_decoration`` states, each with what it is where the value does not say.
_DECORATION = {"text_decoration_line": "none", "text_decoration_style": "solid", "text_decoration_color": CURRENT,
              "text_decoration_thickness": "auto"}


def _is_ink(written: str) -> bool:
    """Whether a part of what states several properties is its colour, or the name of the letters' own."""
    try:
        return written.lower() == CURRENT or bool(colors.rgba(written))
    except ValueError:
        return False


_LINES = ("underline", "overline", "line-through")
_LINE_STYLES = frozenset(_native.Paragraph.TEXT_DECORATION_STYLES)


@lru_cache(maxsize=256)
def _decoration(written: str) -> tuple[str, str, str, str]:
    """The lines, the style, the colour and the thickness a ``text_decoration`` states, in any order."""
    stated: dict[str, str] = {}
    lines = []
    for part in colors.parts(written):
        if part in _LINES and part not in lines and stated.get("text_decoration_line") != "none":
            lines.append(part)
            name, part = "text_decoration_line", ""
        elif part == "none" and not lines:
            name = "text_decoration_line"
        elif part in _LINE_STYLES:
            name = "text_decoration_style"
        elif part in ("auto", "from-font") or part[:1] in "+-.0123456789":
            name = "text_decoration_thickness"
        else:
            name = "text_decoration_color" if _is_ink(part) else ""
        if not name or part and name in stated:
            raise ValueError(f"'{part or written}' is not of a 'text_decoration' beside what else it says: use none, or any "
                             f"of {', '.join(_LINES)}, and beside them one of {', '.join(sorted(_LINE_STYLES))}, a "
                             f"colour and a thickness, such as 'underline wavy #ff0000 2px'")
        stated[name] = part
    if not stated:
        raise ValueError("a 'text_decoration' says which lines are drawn with a text, such as 'underline', or 'none', "
                         f"not {written!r}")
    if lines:
        stated["text_decoration_line"] = " ".join(line for line in _LINES if line in lines)
    return tuple(stated.get(name, unsaid) for name, unsaid in _DECORATION.items())


#: What one ``text_emphasis`` states, each with what it is where the value does not say.
_EMPHASIS = {"text_emphasis_style": "none", "text_emphasis_color": CURRENT}


@lru_cache(maxsize=256)
def _emphasis(written: str) -> tuple[str, str]:
    """The mark and the colour a ``text_emphasis`` states, in either order."""
    marks: list[str] = []
    inks: list[str] = []
    for part in colors.parts(written):
        (inks if _is_ink(part) else marks).append(part)
    if len(inks) > 1 or not (marks or inks):
        raise ValueError(f"{written!r} is not a 'text_emphasis': use none, or a mark, such as 'filled dot' or 'open', and a "
                         f"colour beside it, such as 'filled dot #ff0000'")
    return " ".join(marks) or "none", inks[0] if inks else CURRENT


#: What one ``white_space`` states, each with what it is where the value does not say.
_WHITE_SPACE = {"white_space_collapse": "collapse", "text_wrap_mode": "wrap"}

# The words that state both, and those that state one of the two.
_SPACES = {"normal": ("collapse", "wrap"), "pre": ("preserve", "nowrap"), "pre-wrap": ("preserve", "wrap"),
           "pre-line": ("preserve-breaks", "wrap")}
_COLLAPSES = tuple(_native.Paragraph.WHITE_SPACE_COLLAPSES)
_WRAP_MODES = tuple(_native.Paragraph.TEXT_WRAP_MODES)


@lru_cache(maxsize=64)
def _white_space(written: str) -> tuple[str, str]:
    """What is left of the white space and whether lines break to fit, as one ``white_space`` states them."""
    words = written.split()
    if len(words) == 1 and words[0] in _SPACES:
        return _SPACES[words[0]]
    stated: dict[str, str] = {}
    for word in words:
        name = ("white_space_collapse" if word in _COLLAPSES else "text_wrap_mode" if word in _WRAP_MODES else "")
        if not name or name in stated:
            break
        stated[name] = word
    else:
        if stated:
            return tuple(stated.get(name, unsaid) for name, unsaid in _WHITE_SPACE.items())
    raise ValueError(f"{written!r} is not a 'white_space': use normal, nowrap, pre, pre-wrap, pre-line or break-spaces, "
                     f"or one of {', '.join(_COLLAPSES)} and one of {', '.join(_WRAP_MODES)}")


#: What states several properties in one value: the ones it states, and what reads the value as theirs in that order.
_SHORTHANDS: dict[str, tuple[dict, Callable[[str], tuple]]] = {
    "text_decoration": (_DECORATION, _decoration), "text_emphasis": (_EMPHASIS, _emphasis),
    "white_space": (_WHITE_SPACE, _white_space)}


def _expanded(stated: dict, taking: bool = True) -> dict:
    """Properties with each that states several named by those it states, over any of them before it; the same dict without one.

    ``None`` for one takes all it states back, or says nothing where ``taking`` is false.
    """
    if _SHORTHANDS.keys().isdisjoint(stated):
        return stated
    expanded: dict = {}
    for name, value in stated.items():
        if name not in _SHORTHANDS:
            expanded[name] = value
        elif value is not None or taking:
            states, reading = _SHORTHANDS[name]
            if value is not None:
                _worded(**{name: value})
            for each, part in zip(states, (None,) * len(states) if value is None else reading(value)):
                expanded.pop(each, None)
                expanded[each] = part
    return expanded


def _slanted(value):
    """A ``font_style`` with the angle of an oblique in degrees, whatever unit it was written in."""
    words = value.split() if isinstance(value, str) else ()
    if len(words) == 2 and words[0] == "oblique" and angles._is_angle(words[1]) and not words[1].endswith("deg"):
        return f"oblique {math.degrees(angles.read('font_style', words[1])):.6g}deg"
    return value


# What a number of a style that is no length is, each with the least and the most it may be.
_NUMBERS = {
    "font_weight": ("a weight from 1 to 1000, such as 400 or 700", 1.0, 1000.0),
    "font_stretch": ("a multiple of the face's normal width, a number such as 1.25", 0.0, None),
    "horizontal_scale": ("a multiple of the width the letters have, a number such as 0.9", 0.0, None),
    "text_autospace_size": ("a share of the width of a Han character, a number such as 0.25", 0.0, None),
}


def _number(name: str, value) -> float:
    """A number the type is set by that is no length, or a refusal that says what ``name`` takes."""
    takes, least, most = _NUMBERS[name]
    return lengths.number(name, value, takes, least=least, most=most)


def _reach(name: str, value, size: float):
    """A length in units, an em of it times ``size``, or a percentage or a word as it is written."""
    if isinstance(value, str):
        text = value.strip()
        return text if text.endswith("%") or text[:1] not in "+-.0123456789" else _units(name, text, size)
    return lengths.number(name, value, "a length, a percentage as text, or a word")


def _style(properties: dict, around: float | None = None, unstated: float | None = None) -> dict:
    """A style's properties as the extension reads them, every length in units.

    ``around`` is the size of the type a span is in, which an em in its
    ``font_size`` is times, and ``None`` for text's own style. An em in its
    other lengths is times its own size, which is ``unstated`` where it states
    none, or that of what it is in.
    """
    properties = _expanded(properties)
    for name in properties:
        if name not in STYLE and name not in SPAN_STYLE:
            raise ValueError(f"'{name}' is not a text style property: use one of {', '.join(STYLE)}")
    style = {name: value for name, value in properties.items() if value is not None}
    if isinstance(style.get("font_size"), str):
        style["font_size"] = _units("font_size", style["font_size"], around)
    size = style.get("font_size", unstated or (_SIZE if around is None else around))
    for name in ("letter_spacing", "word_spacing", "last_line_indent", "line_height_step"):
        if isinstance(style.get(name), str):
            style[name] = _units(name, style[name], size)
    for name in ("text_decoration_thickness", "text_underline_offset", "vertical_align", "hyphenate_limit_zone"):
        if name in style:
            style[name] = _reach(name, style[name], size)
    if "font_style" in style:
        style["font_style"] = _slanted(style["font_style"])
    for name in _NUMBERS:
        if name in style:
            style[name] = _number(name, style[name])
    height = style.get("line_height")
    if isinstance(height, str) and height != "normal":
        # Text with no unit might mean a multiple or a length.
        if not height.strip()[-1:].isalpha():
            raise ValueError(f"'line_height' takes a multiple of the size, a number such as 1.2, a length as text, such as "
                             f"'22px' or '1.2em', or 'normal', not {height!r}")
        style["line_height"] = f"{_units('line_height', height, size)!r}px"
    if (margin := style.get("line_margin")) is not None:
        before, after = margin if isinstance(margin, (tuple, list)) else (margin, margin)
        style["line_margin"] = (_units("line_margin", before, size), _units("line_margin", after, size))
    if isinstance(tab := style.get("tab_size"), str):
        style["tab_size"] = f"{_units('tab_size', _tab_length(tab), size)!r}px"
    if "text_indent" in style:
        length, keywords = _indent(style["text_indent"])
        style["text_indent"] = _indented(_units("text_indent", length, size), keywords)
    if "tab_stops" in style:
        style["tab_stops"] = [(_units("tab_stops", stop.position, size), stop.align, stop.leader)
                              for stop in _tab_stops(style["tab_stops"])]
    if "hyphenate_limit_chars" in style:
        style["hyphenate_limit_chars"] = _limit_chars(style["hyphenate_limit_chars"])
    if "hyphenate_limit_lines" in style:
        style["hyphenate_limit_lines"] = _limit_lines(style["hyphenate_limit_lines"])
    if "justification_limits" in style:
        style["justification_limits"] = _limits(style["justification_limits"])
    if "mojikumi" in style:
        style["mojikumi"] = _mojikumi(style["mojikumi"])
    if "hanging_marks" in style:
        style["hanging_marks"] = _hanging_marks(style["hanging_marks"])
    if "initial_letter" in style:
        style["initial_letter"] = _initial_letter(style["initial_letter"])
    return style


def _units(name: str, value: float | str, size: float | None) -> float:
    """A length text is set by, in units: a number, or text whose ems are times ``size``."""
    if not isinstance(value, str):
        return float(value)
    read = lengths.read(name, value, relative=size is not None)
    if isinstance(read, str) and read.endswith("rem"):
        raise ValueError(f"{value!r} is not a length for '{name}': a rem is times the size of a tree's root, and text "
                         f"set by itself is in no tree: write a number, or text such as '12px' or '1.5em'")
    return lengths.resolved(read, size, size)


def _boxes(inline_boxes: Iterable[InlineBox], size: float) -> list[tuple]:
    """Inline boxes as the extension reads them, what stands above the baseline in units."""
    boxes = [InlineBox(*box) for box in inline_boxes]
    return [(box.width, box.height, _reach("vertical_align", box.vertical_align, size)) for box in boxes]


def _rubies(ruby: Iterable[tuple], spans: Sequence[tuple[int, int, dict]], size: float) -> list[tuple]:
    """What is set small beside parts of a text as the extension reads it, its lengths in units.

    An em in the ``font_size`` of one is times the size its base is in, and in
    its other lengths times its own, which is half of that where it states
    none. ``spans`` are read already, and ``size`` is that of the text.
    """
    read = []
    for each in ruby:
        parts = tuple(each) if isinstance(each, (tuple, list)) else ()
        if (len(parts) not in (3, 4) or not isinstance(parts[2], str)
                or len(parts) == 4 and not isinstance(parts[3], Mapping)):
            raise TypeError(f"'ruby' takes a list of what is set beside parts of the text, each the characters it is beside, "
                            f"its text and its style if it has one of its own, such as (0, 2, 'reading') or "
                            f"(0, 2, 'reading', dict(ruby_position='under')), not {each!r}")
        start, end, written = parts[:3]
        base = next((span["font_size"] for first, last, span in reversed(spans)
                     if first <= start and end <= last and "font_size" in span), size)
        read.append((start, end, written, _style(dict(parts[3]) if len(parts) == 4 else {}, base, base * _RUBY_SIZE)))
    return read


def _initial_letter(value) -> int | float | str:
    """How tall an initial is and where it stands, as CSS writes it: a number is how many lines."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise TypeError(f"'initial_letter' takes how many lines tall it is, such as 3, or that and the line it stands on as "
                        f"text, such as '3 2' or '3 raise', not {value!r}")
    return value


def _indent(text_indent) -> tuple[object, tuple[str, ...]]:
    """A ``text_indent`` taken apart: its length as it is written, and the words beside it that say which lines take it."""
    if not isinstance(text_indent, str):
        return lengths.number("text_indent", text_indent, "a length, a number of units, such as 12, or text such as "
                                                          "'1.5em' or '24px hanging'"), ()
    words = text_indent.split()
    keywords = tuple(word for word in ("hanging", "each-line") if word in words)
    if len(words) != len(keywords) + 1:
        raise ValueError(f"'text_indent' takes one length, and beside it 'hanging', 'each-line' or both, such as "
                         f"'24px hanging', not {text_indent!r}")
    return next(word for word in words if word not in keywords), keywords


def _indented(length: float | str, keywords: tuple[str, ...]) -> float | str:
    """A ``text_indent`` in one value again: a length that is read, and the words that say which lines take it."""
    if not keywords:
        return length
    return " ".join((length if isinstance(length, str) else f"{length!r}px", *keywords))


def _tab_length(written: str) -> str:
    """A ``tab_size`` that is text, which is a length: text with no unit might mean a number of spaces, so it is refused."""
    if not written.strip()[-1:].isalpha():
        raise ValueError(f"'tab_size' takes a number of spaces, such as 4, or a length as text, such as '32px' or '2em', "
                         f"not {written!r}")
    return written


def _tab_stops(value) -> tuple[TabStop, ...]:
    """A list of ``tab_stops`` as it is written, each stop a :class:`TabStop` or one written as a tuple or as its position."""
    takes = "'tab_stops' takes a list of places a tab goes on to, each a length, such as 120, or a length, what stands "
    takes += "there and what fills the gap, such as (120, 'right', '.')"
    if isinstance(value, (str, TabStop)) or not isinstance(value, Iterable):
        raise TypeError(f"{takes}, not {value!r}")
    stops = []
    for each in value:
        parts = tuple(each) if isinstance(each, (tuple, list)) else (each,)
        if not 1 <= len(parts) <= 3 or not all(isinstance(part, str) for part in parts[1:]):
            raise TypeError(f"{takes}, not {each!r}")
        if not isinstance(parts[0], str):
            lengths.number("tab_stops", parts[0], "a length for where a stop is, a number, or text such as '12px' or '1.5em'")
        stops.append(TabStop(*parts))
    return tuple(stops)


def _limit_chars(value) -> str:
    """How many characters a word that is broken has, as CSS writes it: a whole number is that many in all of the word."""
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise TypeError(f"'hyphenate_limit_chars' takes a whole number, or one to three as text, for the word, before the "
                        f"hyphen and after it, such as '6 3 2', not {value!r}")
    return str(value)


def _limit_lines(value) -> int | str:
    """How many lines on end may break a word: a whole number, or ``"no-limit"``."""
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise TypeError(f"'hyphenate_limit_lines' takes a whole number, such as 2, or 'no-limit', not {value!r}")
    return value


def _limits(value) -> dict:
    """The least and the most of each thing that gives in a justified line, by its name."""
    if not isinstance(value, Mapping):
        raise TypeError(f"'justification_limits' takes a dictionary of the least and the most of word_spacing, "
                        f"letter_spacing and horizontal_scale, such as dict(word_spacing=(0.8, 1.4)), not {value!r}")
    return {name: tuple(bounds) if isinstance(bounds, list) else bounds for name, bounds in value.items()}


def _mojikumi(value) -> tuple[tuple[str, str, float], ...]:
    """The room between two characters by the kind of each: the kind before, the one after it, and the room."""
    takes = "'mojikumi' takes a dictionary of the room between two kinds of character, in ems, by the kind before and the "
    takes += "one after it, such as {('ideographs', 'letters'): 0.25}"
    if isinstance(value, Mapping):
        value = [(*pair, room) if isinstance(pair, tuple) else (pair, room) for pair, room in value.items()]
    if isinstance(value, str) or not isinstance(value, Iterable):
        raise TypeError(f"{takes}, not {value!r}")
    pairs = []
    for each in value:
        parts = tuple(each) if isinstance(each, (tuple, list)) else ()
        if len(parts) != 3 or not (isinstance(parts[0], str) and isinstance(parts[1], str)):
            raise TypeError(f"{takes}, not {each!r}")
        pairs.append((parts[0], parts[1], lengths.number("mojikumi", parts[2], "a room in ems, a number such as 0.25")))
    return tuple(pairs)


def _hanging_marks(value) -> tuple[tuple[str, float, float], ...]:
    """How much of each mark stands past the edge of a line: the character, the share before a line and that after one."""
    takes = "'hanging_marks' takes a dictionary of the share of its width each mark stands past an edge by, one for both edges "
    takes += "or one before a line and one after it, such as {'-': (0, 0.5)}"
    if isinstance(value, Mapping):
        value = [(marks, *(shares if isinstance(shares, (tuple, list)) else (shares, shares)))
                 for marks, shares in value.items()]
    if isinstance(value, str) or not isinstance(value, Iterable):
        raise TypeError(f"{takes}, not {value!r}")
    shares = []
    for each in value:
        parts = tuple(each) if isinstance(each, (tuple, list)) else ()
        if len(parts) != 3 or not isinstance(parts[0], str):
            raise TypeError(f"{takes}, not {each!r}")
        if not parts[0]:
            raise ValueError(f"{takes}, and '' has no mark in it")
        before, after = (lengths.number("hanging_marks", part, "a share of a mark's width, a number from -1 to 1")
                         for part in parts[1:])
        shares += [(mark, before, after) for mark in parts[0]]
    return tuple(shares)


def _wrapping(text_wrap) -> None:
    """Refuses a ``text_wrap`` that says whether lines break and not where, naming what does say it."""
    if text_wrap == "nowrap":
        raise ValueError("'text_wrap' says where lines break, by wrap, balance or pretty: a text whose lines do not break "
                         "to fit its room states text_wrap_mode='nowrap', or white_space='nowrap'")


def _ellipsis(text_overflow) -> str | None:
    """What a ``text_overflow`` ends text with that is not all set, or ``None`` for nothing."""
    if not isinstance(text_overflow, str):
        raise TypeError(f"'text_overflow' takes 'clip', 'ellipsis' or the text that ends text not all set, such as "
                        f"' (more)', not {text_overflow!r}")
    return {"clip": None, "ellipsis": "\u2026"}.get(text_overflow, text_overflow)


class Paragraph:
    """Text and how it is to be set, for one who measures it and sets it at one width after another.

    It takes what :func:`layout` takes but the room, and refuses there
    what that refuses::

        paragraph = Paragraph("signal steady and strong", font_size=12)
        width, height = paragraph.measure(80)
        graphics.text(paragraph.layout(80), 20, 40)

    The text is shaped once, when it is first measured or set, and held
    shaped for as long as the paragraph is. The sizes and the layouts asked
    for lately are kept with it, a fixed number of each, known by the length
    their lines were broken at. A paragraph never changes, so none of them
    goes stale: other text, or a text in another style, is another
    ``Paragraph``.
    """

    __slots__ = ("_native", "_text", "_vertical")

    def __init__(self, text: str, *, spans: Iterable[tuple[int, int, dict]] | None = None, text_align: str = "start",
                 text_wrap: str = "wrap", max_lines: int | None = None, text_overflow: str = "clip",
                 writing_mode: str = "horizontal-tb", paragraph_spacing: float | str = 0.0, inline_boxes: Iterable[InlineBox] = (),
                 text_align_last: str = "auto", text_justify: str = "auto", text_box_trim: str = "none",
                 text_box_edge: str = "auto", ruby: Iterable[tuple] = (), **style):
        style = _style(style)
        size = style.get("font_size", _SIZE)
        spans = [(start, end, _style(dict(span), size)) for start, end, span in (spans or [])]
        ruby = _rubies(ruby, spans, size)
        _wrapping(text_wrap)
        ellipsis = _ellipsis(text_overflow)
        try:
            self._native = _native.Paragraph(text, style, spans, text_align, text_wrap, max_lines,
                                             ellipsis, writing_mode,
                                             _units("paragraph_spacing", paragraph_spacing, size),
                                             _boxes(inline_boxes, size), text_align_last,
                                             text_justify, text_box_trim, text_box_edge, ruby)
        except (TypeError, ValueError):
            # The extension takes nothing but text for a word, and what it was given instead is named only then.
            _worded(text_align=text_align, text_wrap=text_wrap, writing_mode=writing_mode,
                    text_align_last=text_align_last, text_justify=text_justify, text_box_trim=text_box_trim,
                    text_box_edge=text_box_edge, **style)
            for *_, own in (*spans, *ruby):
                _worded(**own)
            raise
        self._text = text
        self._vertical = writing_mode != "horizontal-tb"

    @property
    def text(self) -> str:
        """The text the paragraph was made of."""
        return self._text

    def layout(self, width: float | None = None, *, height: float | None = None, flow=None) -> TextLayout:
        """The text set with its lines broken at ``width``, or with none only where the text ends them.

        Vertical text breaks its columns at ``height`` instead and takes no
        ``width``. With a ``flow`` the lines fill the stretches it opens and
        ``width`` is not used, and nothing is kept of that. Each is as
        :func:`layout` has it.
        """
        return self._set(self._extent(width, height), flow)

    def measure(self, width: float | None = None, *, height: float | None = None) -> tuple[float, float]:
        """How wide and how tall :meth:`layout` comes to at ``width``, or for vertical text at ``height``.

        It is exactly that layout's ``width`` and ``height``. It takes less
        than setting the text does, since no glyph is placed where the lines
        alone say the size.
        """
        return self._native.measure(_fonts(), self._extent(width, height))

    def _extent(self, width: float | None, height: float | None) -> float | None:
        """How long a line may be: the one of the two that the text's lines run along."""
        if self._vertical:
            if width is not None:
                raise ValueError("vertical text breaks its columns at a height: give height, not width")
            return height
        if height is not None:
            raise ValueError("horizontal text breaks its lines at a width: a height is for vertical text")
        return width

    def _least_size(self) -> tuple[float, float]:
        """How wide and how tall the text is made as narrow as it goes, no line of it broken within a word."""
        return self._native.least_size(_fonts())

    def _set(self, extent: float | None = None, flow=None) -> TextLayout:
        """The text set into lines ``extent`` long, whichever way they run, or into ``flow``."""
        return TextLayout(self._native.layout(_fonts(), extent, flow), self._text)


def layout(text: str, *, spans: Iterable[tuple[int, int, dict]] | None = None, text_align: str = "start",
           width: float | None = None, flow=None, text_wrap: str = "wrap",
           max_lines: int | None = None, text_overflow: str = "clip",
           writing_mode: str = "horizontal-tb", height: float | None = None,
           paragraph_spacing: float | str = 0.0, inline_boxes: Iterable[InlineBox] = (),
           text_align_last: str = "auto", text_justify: str = "auto", text_box_trim: str = "none",
           text_box_edge: str = "auto", ruby: Iterable[tuple] = (), **style) -> TextLayout:
    """Sets ``text`` in ``style``, in the fonts installed on this machine and those :func:`register_font` was given.

    ``spans`` restyle ranges of characters, each ``(start, end, style)``,
    and one that goes outside the text or ends before it starts is refused;
    ``width`` is where lines break, and with none a line ends only where
    the text does; ``text_align`` is one of start, center, end, left, right or
    justify.

    ``text_align_last`` and ``text_justify`` are CSS's. The first is where
    the last line of every paragraph sits: ``"auto"``, as the others do but
    for justified text, whose last line starts at the edge, or any that
    ``text_align`` takes. The second is where a justified line opens to reach
    both edges: ``"auto"`` between its words and on either side of every
    Chinese or Japanese character, ``"inter-word"`` between its words alone,
    ``"inter-character"`` between every character and the next, so that a
    line of one word reaches them too, but not between two of a script whose
    letters join, such as Arabic, or ``"none"`` nowhere.

    ``line_height`` is the distance between baselines, as CSS takes it: a
    number of times the size of the type, a length such as ``"18px"`` or
    ``"1.2em"``, or ``"normal"``, which it is when it is not stated, for
    what the face itself asks for.

    ``text_box_trim`` cuts the room a line has over and under its letters
    from the ends of the text, by CSS's names: ``"trim-start"`` over the
    first line, ``"trim-end"`` under the last, ``"trim-both"``, or
    ``"none"``. ``text_box_edge`` is what they are cut back to:
    ``"text"``, which ``"auto"`` is, the reach the face gives its letters,
    or one word for the top, ``"text"``, ``"cap"`` or ``"ex"``, and one
    for the bottom, ``"text"`` or ``"alphabetic"``, the baseline. With
    ``"cap alphabetic"`` a line of capitals is as tall as they are. Text
    set into a ``flow`` is not trimmed.

    ``text_wrap`` chooses where text set to a ``width`` breaks, by CSS's
    names: ``"wrap"`` lets each line take all that
    fits; ``"balance"`` keeps that many lines and makes them as near one
    length as they can be, for a heading; ``"pretty"`` leaves the least
    ragged edge and no word alone on the last line, for running text.

    ``word_break`` and ``overflow_wrap`` are where a word may be broken, by
    CSS's names: ``"break-all"`` between any two letters, ``"keep-all"``
    nowhere in a word, one of Chinese or Japanese too; and for a word that no line
    has room for, ``"break-word"`` or ``"anywhere"``, which also lets the
    text be made as narrow as a letter. ``text_wrap_mode`` is ``"wrap"``, or
    ``"nowrap"`` for lines that end only where the text does.

    ``white_space_collapse`` is what is left of the spaces, the tabs and the
    line breaks a text is written with: ``"preserve"``, all of it, as it is when
    it is not stated and where CSS has ``"collapse"``, each run of it one
    space, for text written over several lines of a source;
    ``"preserve-breaks"``, the breaks alone; or ``"break-spaces"``, all of
    it, with no space hanging past the end of a line. ``white_space`` states
    it and ``text_wrap_mode`` in one, as CSS does: ``"normal"``,
    ``"nowrap"``, ``"pre"``, ``"pre-wrap"``, ``"pre-line"``,
    ``"break-spaces"``, or a word of each.

    A word broken at a soft hyphen ends its line in ``hyphenate_character``,
    ``"auto"`` for the face's hyphen or any text. ``hyphenate_limit_chars`` is
    how many characters a word must have to be broken, and how many before
    the hyphen and after it: ``6``, or ``"6 3 2"``, any of them ``"auto"``.
    ``hyphenate_limit_lines`` is the most lines on end that break one, or
    ``"no-limit"``, and ``hyphenate_limit_zone`` how much of a line may be
    left empty before one is broken to fill it, a length or a percentage of
    the line.

    ``direction`` is which way the text reads, ``"ltr"`` or ``"rtl"``: at
    which edge its lines start, and at which side of it the marks stand
    that have no way of their own. Unstated, it is the way its first letter that has
    one reads, where CSS has ``"ltr"``.

    ``text_indent`` starts the first line of the text in from the edge, as
    CSS has it. The word ``each-line`` beside the length has the first line
    after every line break take it too, each being a paragraph's, and
    ``hanging`` all the lines that otherwise would not: ``"24px hanging
    each-line"`` is what the bullets of a list hang into.
    ``last_line_indent``, for which CSS has no word, starts the last line of
    every paragraph in besides. ``paragraph_spacing`` is the room left
    between one paragraph and the next.

    A tab goes on to the next stop, one every ``tab_size`` from the edge of the
    text: a number of spaces, 8 when it is not stated, or a length as text,
    ``"32px"``. ``tab_stops`` are stops of the author's own, which CSS has
    not, a list of :class:`TabStop` or of what one is made of:
    ``[120, (300, "right", ".")]``.

    ``line_height_step`` makes every line as high as the fewest whole steps
    that hold it, so that the lines of one text stand level with those of
    another. ``justification_limits`` is how far a justified line goes with
    what may give in it, the least and the most of each as a ratio, spent in this
    order: ``word_spacing``, of the width of a space, ``letter_spacing``, of
    the size of the type and 0 for none, and ``horizontal_scale``, of the
    width of the letters; ``dict(word_spacing=(0.8, 1.4),
    letter_spacing=(-0.01, 0.03))``. A line may then be drawn together as
    well as opened, and what none of them may take goes to its spaces. One
    that is not named is from two thirds to one and a half for the
    spaces, and nothing for the others.

    ``text_indent``, ``last_line_indent``, ``paragraph_spacing``,
    ``line_height_step``, ``letter_spacing``, ``word_spacing`` and
    ``font_size`` are numbers of units or text such as ``"12pt"``; an em is
    times the size of the text, and in a span's ``font_size`` times the size
    of the text it is in.

    ``inline_boxes`` are room in the lines for what the author draws
    there, one :class:`InlineBox` for each ``"\\ufffc"`` of the text, in
    order; :attr:`TextLayout.inline_boxes` says where they stand. A box taller
    than its line opens that line and no other: a ``line_height`` as tall
    as the box opens them all alike.

    ``max_lines`` is the most lines that are set, and
    :attr:`TextLayout.overflow_start` then says where the text left unset
    starts. ``text_overflow`` is what ends it there: nothing with
    ``"clip"``, as it is when it is not stated, the one character
    ``"\u2026"`` with ``"ellipsis"``, and any other text as it is written.
    The end of the text that is set gives way until that fits after it,
    within the width, whether the text stopped at ``max_lines`` or ran out of
    flow, or all of it is set and the last line, such as one long word, stands past the edge.

    ``font_style`` is ``"normal"``, ``"italic"``, or ``"oblique"``, the
    upright letters leant over, by the angle beside it, as in ``"oblique
    20deg"``, or by 14 degrees. A family with no italic, or none as heavy as
    the ``font_weight``, has one made up, but by a ``font_synthesis`` that
    leaves out ``"style"`` or ``"weight"``, or is ``"none"``.
    ``horizontal_scale`` widens or narrows every letter and its advance, a
    number of times: CSS has no word for it, and it is that of typesetting
    programs.

    ``text_transform`` sets the text in other letters than it is written in,
    ``"uppercase"``, ``"lowercase"`` or ``"capitalize"``, by the rules of its
    ``lang``, and beside one of those ``"full-width"`` and
    ``"full-size-kana"``. Positions count the characters of the text as it is written.

    ``font_variant_caps``, ``font_variant_numeric``,
    ``font_variant_ligatures``, ``font_variant_east_asian`` and
    ``font_variant_position`` ask a face for forms it has besides those it is
    set in, by CSS's words, such as ``"small-caps"``, ``"oldstyle-nums
    tabular-nums"`` or ``"super"``; a face without them is set as it is, and none is made up.
    ``font_feature_settings`` stand over them. ``font_variant_emoji`` is
    whether a character that is a sign and an emoji is drawn as ``"text"`` or as an ``"emoji"``.

    ``text_decoration`` is the lines drawn with the letters, any of
    ``"underline"``, ``"overline"`` and ``"line-through"``, or ``"none"``,
    and beside them, in any order, how they are drawn, ``"solid"``,
    ``"double"``, ``"dotted"``, ``"dashed"`` or ``"wavy"``, their colour and
    their thickness: ``"underline wavy #ff0000 2px"``. Each has a name of its own,
    ``text_decoration_line``, ``text_decoration_style``,
    ``text_decoration_color``, which is ``"currentcolor"`` until it is
    stated, and ``text_decoration_thickness``, a length, a percentage of the
    size of the type, or ``"auto"``, as the face has it. A line belongs to
    what asked for it: a span's is drawn besides those of the text it is in,
    and those run on through the span, at their own height and in their own
    colour, whatever it states.

    ``text_underline_offset`` moves an underline off the text, by a length or a
    percentage of the size from the baseline, and ``text_underline_position``
    puts it ``"under"`` all that the face reaches down to. Lines under and over the letters
    are broken where one reaches into them, but with a
    ``text_decoration_skip_ink`` of ``"none"``; with ``"all"`` characters that
    stand upright in a column break one too. In a column an underline is at the right of the
    letters for Japanese and Korean, by ``lang``, and at their left
    otherwise, or at the ``"left"`` or the ``"right"`` that
    ``text_underline_position`` names.

    A span's ``vertical_align`` is where it stands against the text it is in:
    ``"sub"``, ``"super"``, ``"text-top"``, ``"text-bottom"``,
    ``"middle"``, ``"top"``, ``"bottom"``, or how far above the baseline, a
    length or a percentage of the height of its line. Its letters are as
    large as they were: a ``font_size`` beside it makes them smaller.

    A span's ``background`` is a colour behind its words, on every line they
    are on: from the first of them there to the last, as tall as the
    span's face reaches above and below the baseline, whatever the height of
    the line, beneath all that is drawn of the text. That of a span within
    another is over the other's.

    ``ruby`` is what is set small beside parts of the text, how a word is
    read or what it means, each ``(start, end, annotation)`` over a range of
    characters as a span's is, its base, or ``(start, end, annotation, style)``, in half the size
    of its base unless its style states a ``font_size``. No line breaks
    within a base, and two over the same characters are two annotations of
    one base. ``ruby_position`` is ``"over"`` the base, or at the right of a column,
    ``"under"`` it, or ``"alternate"``, over it and a second one under.
    ``ruby_align`` is how the narrower of a base and its annotation stands
    in the room of the wider: ``"space-around"``, ``"space-between"``,
    ``"center"`` or ``"start"``. ``ruby_overhang`` is what an annotation
    wider than its base may stand over beside it: ``"auto"``, kana, marks
    and spaces, ``"spaces"`` alone, or ``"none"``.

    ``text_emphasis`` sets a small mark beside each character, as Chinese and
    Japanese are stressed: ``"dot"``, ``"circle"``, ``"double-circle"``,
    ``"triangle"`` or ``"sesame"``, ``"filled"`` as it is unasked or ``"open"``,
    or a character of your own in quotes, and beside it a colour,
    ``"open dot #ff0000"``. ``text_emphasis_style`` and
    ``text_emphasis_color`` are its two parts. ``text_emphasis_position`` is
    ``"over"`` or ``"under"`` a line, and at the ``"right"`` or the ``"left"``
    of a column, ``"under left"``. :attr:`TextLayout.annotations` says where all
    that is set beside the lines stands.

    A span's ``initial_letter`` makes it an initial, where it starts the text
    or a paragraph: so many lines tall, ``3``, with the lines beside it made
    shorter, and standing on the third of them, on another, ``"3 2"``, or on
    the first, ``"3 raise"``. Its ``font_size`` comes from that. With an
    ``initial_letter_wrap`` of ``"first"`` the first line goes by the shape of the
    letter, as is wanted of an A, and with ``"all"`` each of them.

    ``writing_mode`` is ``"horizontal-tb"``, or ``"vertical-rl"`` for
    columns that read downward and stack from the right, as Chinese and
    Japanese are set, or ``"vertical-lr"`` for columns that stack from
    the left. Vertical text breaks its columns at ``height`` and takes no
    ``width``; each character stands upright or lies on its side as
    ``text_orientation`` says, and :attr:`TextLayout.lines` are the columns.

    With a ``flow`` the lines fill the stretches the flow opens, each
    aligned within its own, and ``width`` is not used. A flow is a
    :class:`Flow`, or anything with a ``width`` and a
    ``band(top, height)`` that returns the open stretches of that band
    as ``(start, length)`` pairs, an empty list for a band with no room,
    or ``None`` where the flow ends. ``top`` is how far down the text
    has come and never goes back, though a band may be asked for again with
    another ``height``; a flow that puts its bands elsewhere on the
    page, as linked columns do, also has a ``page_top(top)`` that
    returns where the band just asked for stands. For vertical text a
    :class:`Flow` is made with the same ``writing_mode``. One of your own then
    answers along the columns: its ``width`` is how long a column may be, a
    band is a strip of the page ``top`` from the edge the first column stands
    at, and a stretch is measured from the head of the page; where columns
    stack from the right it also has a ``height``, how far they may
    go, which is where that edge is.

    ``font_feature_settings`` and ``font_variation_settings`` are CSS's
    ``font-feature-settings`` and ``font-variation-settings`` text, such as
    ``'"liga" 0, "tnum"'`` and ``'"wght" 650'``, and a list that cannot be read whole is refused.

    ``font_optical_sizing`` is CSS's property of that name. With
    ``"auto"``, which it is when it is not stated, a face drawn for
    several sizes is set in the drawing for the size of the type, a
    span's for the size of the span; ``font_variation_settings`` that set
    the axis ``"opsz"`` choose the drawing instead. ``"none"`` leaves the
    face at the optical size it has by itself.

    ``font_kerning`` is how the room between two letters is adjusted:
    ``"auto"`` and ``"normal"`` by the face's own table of pairs,
    ``"none"`` not at all, as CSS has them, and ``"optical"`` by the
    letters' outlines, so that each pair in a word stands as far apart as
    two of the face's own ``n`` do.

    ``text_spacing_trim`` is CSS's: where a full-width Chinese or Japanese
    bracket or stop gives up the blank half of its width, in a face that has
    the feature for it. With ``"normal"`` one does where two meet, and a closing
    one at the end of a line that has no room for it whole. ``"space-all"``
    leaves every one a whole character wide, ``"trim-both"`` trims where two
    meet and at both edges of every line, and ``"trim-all"`` everywhere. Each
    place has words of its own, any of them together: ``"space-start"``,
    ``"space-first"``, which trims an opening one at the start of every line but
    the first of a paragraph, or ``"trim-start"``; ``"trim-adjacent"`` or
    ``"space-adjacent"``; ``"space-end"``, ``"allow-end"`` or ``"trim-end"``. One
    left out is ``trim-start``, ``trim-adjacent`` and ``allow-end``.

    ``text_autospace`` is CSS's: a Han character or a kana stands a little off
    a letter or a digit beside it with no space between them, as ``"normal"``
    has it. ``"ideograph-alpha"`` is beside letters alone,
    ``"ideograph-numeric"`` beside digits, and ``"no-autospace"`` neither.
    ``text_autospace_size``, for which CSS has no word, is how far, as a
    share of the width of a Han character, 0.125 when it is not stated.

    ``mojikumi`` is a house's own table of the room between two characters, by
    the Japanese name typesetting programs have it under, since CSS has none:
    ``{("closing", "ideographs"): 0.25}`` puts a quarter of an em after a closing
    mark with a Han character or a kana after it, and a room below 0 brings two
    together. A kind of character is ``"ideographs"``, kana among them,
    ``"letters"``, ``"digits"``, the full-width marks by where their ink stands,
    ``"opening"``, ``"closing"`` or ``"middle"``, or any other text, for the
    characters in it, but a word that is none of these, which is refused. What it says of two is said in place of
    ``text_autospace``, and of two pairs that hold the same the later one says.

    ``lang`` is the language the text is in, as HTML's attribute of that
    name writes it: a tag such as ``"ja"``, ``"en-GB"`` or ``"zh-Hant"``.
    A face that draws a character differently for a language draws it so,
    a character the family lacks is looked for in the language's own
    faces, and Chinese and Japanese lines break by their own rules where
    ``line_break`` is ``"normal"`` or ``"loose"``.

    ``line_break`` is CSS's too: how strictly the rules of where a line
    may break are kept. ``"strict"``, which ``"auto"`` is here, keeps a
    small kana and the prolonged sound mark from starting a line,
    ``"normal"`` does not, ``"loose"`` keeps the fewest rules, and with
    ``"anywhere"`` a line may break between any two characters.
    ``no_line_start`` and ``no_line_end`` are characters, written one
    after another, that no line may start with and none may end with
    besides: each takes the character beside it along to its line.

    ``text_orientation`` is how the characters of a column stand, by CSS's
    names: ``"mixed"``, each as Unicode says it does, ``"upright"``, Latin
    letters too, one below another, or ``"sideways"``, every one on its
    side. ``text_combine_upright`` is CSS's too: with ``"all"`` the text it
    is stated for, a span's most often, is set across the column in the
    room of one character, and narrowed where it is wider, and with
    ``"digits 2"``, or 3 or 4, every number of that many digits or fewer.
    What is set so is one cluster of the layout. Horizontal text takes
    neither.

    ``font_smooth`` is CSS's: with ``"never"`` the letters are not
    antialiased, so that every pixel is a letter's or is not and their
    edges are steps, as on an old screen, and with ``"auto"``, which it is
    when it is not stated, they are. A line under or through them is drawn
    the same either way.

    ``hanging_punctuation`` is CSS's: the marks that stand past the edges
    of the lines, so that the letters are what line up, for text set to a
    ``width`` or a ``height`` or into a ``flow``. ``"none"``, or any of ``"first"``, a
    bracket or quote that opens the first line, ``"last"``, one that
    closes the last, and ``"allow-end"`` or ``"force-end"``, a stop or
    comma at the end of any line, hung where there is no room for it or
    always. A line's ``left`` and ``width`` take in what hangs.
    ``hanging_marks``, for which CSS has no word, is how much of each mark
    does, at the edges of every line: ``{"-": (0, 0.5), "\u201c\u201d": 0.4}``
    hangs half of a hyphen after a line that breaks a word, whatever is drawn
    there, and two fifths of a quote before a line or after it. The text is
    the marks it is of, and a share below 0 stands them in from the edge.

    ``line_margin`` is room kept clear before every line, and after every
    line that another follows, for readings, notes or marks drawn there:
    ``(before, after)``, or one length for both. A line's ``top`` and
    ``bottom`` leave it out.

    What is of the lines and not of the letters is stated by the whole text,
    and refused in a span: the characters kept from a line's edges, the marks
    that hang, the ``mojikumi``, the room about the lines and their step, the indents, the tab
    stops, the direction, the limits of justifying, and how many lines break
    a word and for how much room. A ``vertical_align``, an
    ``initial_letter`` and a ``background`` are a span's alone.
    """
    paragraph = Paragraph(text, spans=spans, text_align=text_align, text_wrap=text_wrap,
                          max_lines=max_lines, text_overflow=text_overflow, writing_mode=writing_mode,
                          paragraph_spacing=paragraph_spacing, inline_boxes=inline_boxes,
                          text_align_last=text_align_last, text_justify=text_justify, text_box_trim=text_box_trim,
                          text_box_edge=text_box_edge, ruby=ruby, **style)
    return paragraph.layout(width, height=height, flow=flow)


class _Part(TextLayout):
    """The lines of a setting that stand between two heights, as a layout of their own.

    It shares the setting, so a line, a glyph and a character are counted
    from the start of the whole text, but for the line a glyph is in.
    ``overflow`` is where what these lines leave starts.
    """

    __slots__ = ("_whole", "_first", "_last", "_top", "_bottom")

    def __init__(self, whole: TextLayout, top: float, bottom: float):
        super().__init__(whole._native, whole.text)
        self._whole, self._top, self._bottom = whole, top, bottom
        inside = [index for index, line in enumerate(whole.lines) if top <= line.top < bottom]
        self._first, self._last = (inside[0], inside[-1] + 1) if inside else (0, 0)
        self._lines = whole.lines[self._first:self._last]

    @property
    def width(self) -> float:
        return max((line.left + line.width for line in self._lines), default=0.0)

    @property
    def height(self) -> float:
        return max((line.bottom for line in self._lines), default=0.0)

    @property
    def glyphs(self) -> list[Glyph]:
        if self._glyphs is None:
            self._glyphs = [glyph._replace(line=glyph.line - self._first) for glyph in self._whole.glyphs
                            if self._first <= glyph.line < self._last]
        return self._glyphs

    @property
    def inline_boxes(self) -> list[PlacedBox]:
        return [box._replace(line=box.line - self._first) for box in self._whole.inline_boxes
                if self._first <= box.line < self._last]

    @property
    def annotations(self) -> list[Annotation]:
        return [each._replace(line=each.line - self._first) for each in self._whole.annotations
                if self._first <= each.line < self._last]

    @property
    def words(self) -> list[list[Glyph]]:
        """The glyphs these lines have of each word they hold any of, in the order the text has its words."""
        return self._gathered("word")

    @property
    def clusters(self) -> list[list[Glyph]]:
        """The glyphs of each cluster in these lines, in the order the text has them."""
        return self._gathered("cluster")

    def _gathered(self, by: str) -> list[list[Glyph]]:
        gathered: dict[int, list[Glyph]] = {}
        for glyph in self.glyphs:
            gathered.setdefault(getattr(glyph, by), []).append(glyph)
        return [gathered[number] for number in sorted(gathered)]

    @property
    def overflow_start(self) -> int | None:
        for line in self._whole.lines[self._last:]:
            if line.top >= self._bottom:
                return line.start
        return self._whole.overflow_start

    def outline(self, glyph: Glyph | None = None, *, font_variation_settings: str | None = None) -> Path:
        if glyph is not None or font_variation_settings is not None:
            return super().outline(glyph, font_variation_settings=font_variation_settings)
        path = Path()
        for each in self.glyphs:
            try:
                path.extend(super().outline(each).transformed([1.0, 0.0, 0.0, 1.0, each.x, each.y]))
            except ValueError:
                # A space, or a glyph that is a picture, has no outline.
                continue
        for index, each in enumerate(self._whole.annotations):
            if self._first <= each.line < self._last:
                path.extend(self._native.annotation_outline(index))
        return path

    def on_path(self, path: Path, start_offset: float | str = 0.0, *,
                text_anchor: Literal["start", "middle", "end"] = "start",
                side: Literal["left", "right", "auto"] = "left",
                baseline_shift: float | str = 0.0, text_length: float | str | None = None,
                length_adjust: Literal["spacing", "spacingAndGlyphs"] = "spacing",
                offset_rotate: Literal["auto", "reverse"] | str | float = "auto") -> list[PlacedGlyph]:
        """Refused: what these lines hold is a part of a setting, and a path takes the whole of one."""
        raise ValueError("a part of a text continued through several elements is not run along a path: set the text "
                         "itself with sigil.text.layout")

    def _with_span_colors(self, colors: Sequence) -> "_Part":
        return _Part(self._whole._with_span_colors(colors), self._top, self._bottom)

    def _draw_backgrounds(self, picture, transform=None) -> None:
        if self._native.has_backgrounds:
            self._cut(picture, transform, lambda: super(_Part, self)._draw_backgrounds(picture, transform))

    def _draw(self, picture, transform=None, paint=None, stroke=None, over_spans=False) -> None:
        self._cut(picture, transform, lambda: super(_Part, self)._draw(picture, transform, paint, stroke, over_spans))

    def _cut(self, picture, transform, draw) -> None:
        """Has ``draw`` record the whole text, of which these lines alone are shown."""
        if self._first == self._last:
            return
        if self._last - self._first == len(self._whole.lines):
            draw()
            return
        # The other lines stand far above and below these, so the cut goes through none.
        reach = 1.0e5
        room = Path.rect(-reach, self._top, 2.0 * reach, min(self._bottom, reach) - self._top)
        picture.push(room, coefficients(transform))
        draw()
        picture.pop()
