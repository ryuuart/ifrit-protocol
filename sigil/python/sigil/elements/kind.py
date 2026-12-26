"""Kinds: what an element is.

A :class:`Kind` answers the questions the tree asks of an element: what
its box is before anything is declared, how large its own content is,
how that content is painted, and whether that painting may come out
otherwise with nothing about the element changed. The box itself, its
background, border and shadows, is no kind's: it is painted first, the same
way for every kind. The kinds this package offers (a box,
text, a canvas, an image) are written against this interface and nothing
else, so a sketch that needs another kind writes one the same way::

    class Meter(Kind):
        name = "meter"
        layout = {"height": "8px"}
        declares = PAINT | {"level"}

        def paint(self, graphics, placed):
            x, y, width, height = placed.inner
            graphics.no_stroke()
            graphics.fill(placed.color)
            graphics.rect(x, y, width * placed.own["level"], height)

    METER = Meter()

    def meter(level, **declared):
        return Element(METER, level=level, **declared)
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from sigil import _native
from sigil import compositor as composition
from sigil import text as typesetting
from sigil import _length as lengths
from sigil.draw import Graphics
from sigil.geometry import Transform
from sigil.painter import Painter, extent
from . import breaks
from . import columns as columned
from . import decorating
from . import ink
from . import lettering
from . import naming
from . import paint as painting
from . import thread as threads
from .handlers import NAMES as HANDLERS
from .placed import Placed
from .span import flat
from .style import FITS, PAINT, SETTING, TEXT_OPTIONS, TYPE

__all__ = ["BOX", "CANVAS", "FITS", "GRID", "IMAGE", "Kind", "ROW", "TEXT"]


class Kind:
    """What an element is: its box by default, the size of its content, and the painting of that content.

    An instance is shared by every element of the kind and keeps nothing
    about any one of them. What it works out for one element it keeps in
    that element's ``placed.state``, which is emptied whenever
    :meth:`depends` changes its answer.
    """

    #: What the kind is called where an element is named to its author.
    name = "element"
    #: The layout settings every element of the kind starts from. A layout
    #: takes the ones it knows and passes over the rest, so a kind written
    #: with boxes in mind still mounts under a layout that has none. The
    #: layout reads them as it reads the element's own, so under the box
    #: layout a length in them may be in px, pt, em or rem.
    layout: dict[str, Any] = {}
    #: The declarations an element of the kind may state besides layout settings and type.
    declares: frozenset[str] = PAINT
    #: Whether the kind has content of its own whose size layout must ask for.
    measured = False
    # Whether the kind's painting sets the graphics for all it draws, so that nothing is set for it.
    _sets_out = False
    # The names its maker alone takes, as settings of the kind's own that nothing states of an element once it is made.
    # To an element of any other kind they are names like any other, for the kind to declare or the layout to take.
    _given: frozenset[str] = frozenset()
    # Whether what it shows is a maker or a composition, which says itself whether it would be another picture now.
    _shows_a_maker = False
    # How each declaration is read that only the kind has, or reads otherwise than others do, by its name.
    _reads: Mapping[str, Callable[[str, Any], Any]] = {}
    # What each declaration that only the kind has is where nothing is said of it.
    _unsaid: Mapping[str, Any] = {}
    # What an element of the kind that is a thing is asked besides what every thing is, by name: a function of the thing.
    _answers: Mapping[str, Callable[..., Any]] = {}

    def __init_subclass__(cls, **settings: Any) -> None:
        super().__init_subclass__(**settings)
        taken = sorted(HANDLERS.intersection(getattr(cls, "declares", ())))
        if taken:
            raise TypeError(f"{cls.__name__} declares '{taken[0]}', which every thing is given a handler by, a function that is "
                            "called when that happens: the declaration needs another name")
        for names in (cls.declares, cls._given):
            if isinstance(names, (frozenset, set)):
                naming.DECLARED.update(names)

    def _given_to_hold(self, element: Any) -> Sequence[Any]:
        """What an element of the kind was given to hold, by which it is named to its author."""
        return element.children

    def _met(self, placed: Placed, x: float, y: float) -> Sequence[tuple[tuple[Any, ...], Any]]:
        """What it shows that is no element and is seen at a point of the page, the nearest first.

        Each is a thing with those round it, inside first, as far as the
        element, and where it was met. One that ``pointer_events`` has passed
        over is not among them.
        """
        return ()

    def _stand_in(self, placed: Placed) -> Sequence[Any]:
        """The things it shows that are no elements, each before what it holds."""
        return ()

    def check_content(self, content: Any) -> None:
        """Raises for content that an element of the kind cannot show, saying what it takes.

        It is asked where content is written, for an element that is made or
        with ``placed.set``, and of each value of a signal given for it
        before the element shows that. What is raised of a signal names the
        element and the signal, and the element keeps what it showed. A
        kind that says nothing here meets whatever it is given in its other
        methods.
        """

    def depends(self, placed: Placed) -> object:
        """What the size of the element's content depends on.

        The tree asks when it states the element, which is when the
        element or what reaches it from the elements it is in changed, and
        compares the answer with the last one: when it differs, the
        content is measured anew and ``placed.state`` starts empty. So the
        answer is worked out from the element, what reaches it and what it
        shows; a kind whose answer reads anything else says the element is
        :meth:`volatile`, and is asked at every render and paint as well.
        """
        return None

    def measure(self, placed: Placed, known_width: float | None, known_height: float | None,
                width: float, height: float) -> tuple[float, float]:
        """The size of the element's content, asked only of a kind that is :attr:`measured`.

        A known length is one layout has already decided for the content,
        inside the padding and border. Otherwise the room on offer along an
        axis is a length, zero for the least the content can take, or
        infinity for all it wants. A width that comes to another than the
        content answered for the room on offer, as one wider than that room
        does, is known when its height is asked for again, and so with a
        height. When both are known they are the room the content is laid
        out in: the box layout tells each content it lays out so last,
        before it rounds the box's edges to whole units.

        A kind that shows text keeps a :class:`sigil.text.Paragraph` in
        ``placed.state`` and answers what its ``measure`` does: its text is
        then shaped once, however many rooms layout asks about.

        So the room the content is painted in may be a fraction of a unit
        less than what was answered. Content that comes out otherwise in
        less room than it asked for, as text breaks into another line,
        answers whole units, each rounded up, or keeps in ``placed.state``
        what it worked out for the room it was told last and paints that.
        """
        return (0.0, 0.0)

    def has_baseline(self, placed: Placed) -> bool:
        """Whether the element's content stands on a line, by which a layout may line it up with other contents.

        One that does not stands on its bottom edge, as an image does. The
        answer changes only when what :meth:`depends` answers does.
        """
        return False

    def baseline(self, placed: Placed, width: float | None) -> float:
        """How far below the top of the content its first line stands, in a room ``width`` wide, or as wide as it wants.

        Asked only of an element that :meth:`has_baseline`.
        """
        return 0.0

    def paint(self, graphics: Graphics, placed: Placed) -> None:
        """Paints what the element shows, with the box's top left corner at the origin.

        The box is already painted when this is called: a kind draws its
        content in ``placed.inner``, the room inside the border and
        padding. The graphics starts in the element's type and colour, as a
        canvas does. A kind that shows nothing of its own paints nothing.
        """

    def volatile(self, placed: Placed) -> bool:
        """Whether the element may paint, or its content measure, otherwise with nothing about it changed.

        A tree keeps what an element painted, from its box's own top left
        corner, and paints that again wherever the element is moved to, by
        layout or by its offset, for as long as nothing the element states
        (its opacity and its transform among that) or holds, and nothing of
        its size, changes. A
        kind whose painting reads anything else, such as where the element
        stands on the surface, the elements around it or what the sketch
        keeps, says so here, and the element is painted every time; what
        stands beside it is still kept. A measured kind that says so is
        asked :meth:`depends` at every render and paint too. The canvas is
        one: its function is called each time it is painted, and may draw
        otherwise each time. A kind that is told when what it reads changed
        need not say so: it has the element painted again only then, with
        ``placed.repaint()``, or measured again with ``placed.remeasure()``.
        """
        return False

    def __repr__(self) -> str:
        return f"<kind {self.name}>"


class _Container(Kind):
    _sets_out = True

    def __init__(self, name: str, **layout: str):
        self.name = name
        self.layout = layout


#: A box whose children stack downward.
BOX = _Container("box", display="flex", flex_direction="column")
#: A box whose children run across.
ROW = _Container("row", display="flex", flex_direction="row")
#: A box whose children fill the tracks it declares.
GRID = _Container("grid", display="grid")


class _Text(Kind):
    """Text set in the type the element inherits, broken at the width layout gives it.

    What it shows is a string, or a :class:`~sigil.elements.Span` whose
    stretches are set in the type and colour each states.

    The text is shaped once for each change to what it shows or how it is
    set, and broken once for each length a line may be that layout asks
    about, of which the last few are kept. It is painted with the lines it
    was set in for the room layout laid it out in, before that room was
    rounded to whole units, so it paints the lines its box was measured
    for, aligned in the room it is painted in. A span's colour is painted,
    not set: a span whose colour alone changed is painted in it with nothing
    set again.

    Where the layout has areas for the text to run round, or the element
    states columns, the text is set into what that leaves of its room; and
    an element that shows a flow shows its part of the text sent into it.
    """

    name = "text"
    measured = True
    _sets_out = True
    declares = PAINT | {"text_box_trim"}
    _given = TEXT_OPTIONS

    def depends(self, placed: Placed) -> object:
        inherited = placed.inherited
        style = {name: value for name, value in inherited.items() if name in TYPE or name == decorating.AROUND}
        # What it shows with its spans' lengths in units, as the tree
        # resolved them, and of each span's colour only whether it states one.
        string, stretches, ruby = flat(placed.shows)
        if stretches:
            stretches = tuple((start, end, {**stated, "color": True} if "color" in stated else stated)
                              for start, end, stated in stretches)
        options = dict(placed.element.options)
        # How its pieces are painted, which nothing is set by.
        del options["move"], options["by"]
        for name in SETTING:
            if name in inherited:
                options[name] = inherited[name]
        if "text_box_trim" in placed.own:
            options["text_box_trim"] = placed.own["text_box_trim"]
        # An em is times the size of the text's own type.
        options["paragraph_spacing"] = lengths.resolved(options["paragraph_spacing"], *placed._sizes)
        options["ruby"] = ruby
        return (string, stretches, options, style)

    @staticmethod
    def vertical(placed: Placed) -> bool:
        """Whether the element's text stands in columns."""
        return placed.element.options.get("writing_mode", "horizontal-tb") != "horizontal-tb"

    @staticmethod
    def paragraph(placed: Placed) -> typesetting.Paragraph:
        """The element's own text, ready to be set in any room."""
        state = placed.state
        if _PARAGRAPH not in state:
            string, _, options, style = placed.depends
            # The spans as they are shown, their inks among them, in the order their colours are given when painted.
            style, lines = decorating.stretches(style, len(string))
            stretches = (*lines, *flat(placed.shows)[1])
            state[_PARAGRAPH] = typesetting.Paragraph(string, spans=stretches, **options, **style)
            state[_INKS] = _inks(stretches)
        return state[_PARAGRAPH]

    def alone(self, placed: Placed) -> _native.Paragraph | None:
        """The element's text where its size is that of the text set by itself, which the boxes measure with no call here.

        ``None`` for one that shows a flow or sends its text into one,
        runs round something in its room or is set in columns:
        :meth:`measure` says what size that is.
        """
        settings = placed.settings
        if (threads.of(placed) is not None or placed.state.get(threads.AREAS)
                or any(getattr(settings, name, None) is not None
                       for name in ("flow_into", "column_count", "column_width"))):
            return None
        return self.paragraph(placed)._native

    def laid_out(self, placed: Placed, extent: float) -> None:
        """Takes the length the boxes laid a line of the element's text out in, and the text as they set it there."""
        self._laid_out(placed, extent)
        self.set(placed, extent)

    def set(self, placed: Placed, extent: float | None, height: float | None = None) -> typesetting.TextLayout:
        """The element's text broken at ``extent``, set once for each room asked while it is among the last kept.

        The extent is how long a line may be: a width, or for vertical
        text a height. ``height`` is the height of the room of text in
        columns, or ``None`` for as tall as they come to. What the text
        runs round in the room is told apart too.
        """
        settings = placed.state.setdefault(_SETTINGS, {})
        areas = placed.state.get(threads.AREAS, ())
        asked = (extent, height, areas) if areas or height is not None else extent
        # The rooms asked most recently are last: one asked again is taken
        # out and put back, and the first goes once there are too many.
        set_text = settings.pop(asked, None)
        if set_text is None:
            set_text = self._set(placed, extent, height)
            if len(settings) >= _KEPT:
                del settings[next(iter(settings))]
        settings[asked] = set_text
        return set_text

    def _set(self, placed: Placed, extent: float | None, height: float | None) -> typesetting.TextLayout:
        paragraph = self.paragraph(placed)
        # The most and the least a text can take are those of its words, whatever is in its room.
        if not extent:
            return paragraph._set(extent)
        if self.vertical(placed):
            areas = placed.state.get(threads.AREAS, ())
            return (columned.set_down(paragraph, extent, areas, placed.element.options["writing_mode"]) if areas
                    else paragraph._set(extent))
        areas, columns = placed.state.get(threads.AREAS, ()), columned.of(placed, extent)
        if not areas and columns is None:
            return paragraph._set(extent)
        options = placed.element.options
        return columned.set_in(paragraph, extent, height, areas, columns,
                               None if columns is None else placed.settings.column_fill,
                               options["max_lines"] is not None or options["text_overflow"] != "clip",
                               breaks.keep(placed))

    @staticmethod
    def extent(placed: Placed, length: float) -> float:
        """How long a line may be in a room ``length`` long: that of the room layout laid the text out in, unrounded."""
        measured = placed.state.get(_MEASURED)
        return length if measured is None or abs(measured - length) > 1.0 else measured

    def placed(self, placed: Placed) -> tuple[typesetting.TextLayout, float, float]:
        """The element's text as it is set in the room layout gave it, and where its top left corner is.

        It has the lines it was measured to have in the room it was laid
        out in, before that room was rounded to whole units, and its lines
        are aligned in the room it is painted in. Its spans are in the inks
        they state now. Columns that stack from the right start at the
        right of the room.
        """
        x, y, width, height = placed.inner
        shown = threads.of(placed)
        if shown is not None:
            thread, index = shown
            if thread.source is None:
                return (_nothing(), x, y)
            part = thread.part(index)
            return (part if isinstance(thread, threads.Left) else self._inked(thread.source, part), x, y)
        if getattr(placed.settings, "flow_into", None) is not None:
            return (_nothing(), x, y)
        vertical = self.vertical(placed)
        extent = height if vertical else width
        measured = self.extent(placed, extent)
        if columned.of(placed, extent) is not None and not vertical:
            set_text = self.set(placed, measured, height)
        elif measured == extent:
            set_text = self.set(placed, extent)
        else:
            set_text = self.set(placed, measured)
            # Set in the rounded room too, it is aligned there; it is
            # painted so when that breaks it into the same lines. Text
            # that lines up with the left of any room is not set again.
            if not self.leftward(placed):
                in_room = self.set(placed, extent)
                if in_room.overflow_start == set_text.overflow_start and _breaks(in_room) == _breaks(set_text):
                    set_text = in_room
        set_text = self._inked(placed, set_text)
        if not vertical:
            return (set_text, x, y)
        from_right = placed.element.options["writing_mode"] == "vertical-rl"
        return (set_text, x + (width - set_text.width if from_right else 0.0), y)

    @staticmethod
    def _inked(placed: Placed, set_text: typesetting.TextLayout) -> typesetting.TextLayout:
        """A setting of an element's text with its spans in the inks they state now."""
        shows = placed.shows
        if shows.__class__ is not str:
            # The lines handed to the text are spans over all of it, before its own.
            around = (None,) * len(placed.inherited.get(decorating.AROUND, ()))
            inks = (*around, *_inks(flat(shows)[1]))
            if inks != placed.state[_INKS]:
                return set_text._with_span_colors(inks)
        return set_text

    @staticmethod
    def leftward(placed: Placed) -> bool:
        """Whether every line of the element's text starts at the left of the room it is set in, or the top of a column, however long that room is."""
        inherited = placed.inherited
        align, last = inherited["text_align"], inherited.get("text_align_last", "auto")
        if last != "auto" and last != align:
            # Of two that differ and both start a line at the left, one is the start.
            if align not in ("left", "start") or last not in ("left", "start"):
                return False
            align = "start"
        if align != "start":
            return align == "left"
        reads = inherited.get("direction")
        return reads == "ltr" if reads is not None else _RIGHT_TO_LEFT.search(placed.depends[0]) is None

    @staticmethod
    def _laid_out(placed: Placed, extent: float) -> None:
        """Keeps the length of the room layout laid the text out in, whose lines it is painted with.

        The element's place is that room rounded to whole units, so the
        place may stay as it was while the lines painted in it change.
        """
        if placed.state.get(_MEASURED) != extent:
            placed.state[_MEASURED] = extent
            placed.repaint()

    def measure(self, placed: Placed, known_width: float | None, known_height: float | None,
                width: float, height: float) -> tuple[float, float]:
        # A box is a whole number of units each way, so that one rounded to
        # the surface's grid is never smaller than what is set in it. Both
        # lengths known are the room the text is laid out in, which it is
        # painted as set in.
        shown = threads.of(placed)
        if shown is not None:
            return self._measure_shown(placed, *shown, known_width, known_height, width)
        if self.vertical(placed):
            if known_height is not None:
                if known_width is not None:
                    self._laid_out(placed, known_height)
                return (math.ceil(self.set(placed, known_height).width), known_height)
            if height == 0.0:
                return self._least(placed)
            set_text = self.set(placed, None if math.isinf(height) else height)
            return (math.ceil(set_text.width), math.ceil(set_text.height))
        if known_width is not None:
            if known_height is not None:
                self._laid_out(placed, known_width)
            return (known_width, math.ceil(self.set(placed, known_width).height))
        if width == 0.0:
            return self._least(placed)
        set_text = self.set(placed, None if math.isinf(width) else width)
        columns = None if set_text.width <= 0.0 else columned.of(placed, set_text.width)
        # As wide as its widest line with the indent before it, or as all the columns of a count of them that wide.
        across = max(set_text.width, 0.0)
        if columns is not None and math.isinf(width):
            across = across * columns.count + columns.gap * (columns.count - 1)
            set_text = self.set(placed, across)
        return (math.ceil(across), math.ceil(set_text.height))

    def _least(self, placed: Placed) -> tuple[float, float]:
        """The size of the element's text made as narrow as it goes."""
        width, height = self.paragraph(placed)._least_size()
        return (math.ceil(max(width, 0.0)), math.ceil(max(height, 0.0)))

    def _measure_shown(self, placed: Placed, thread, index: int, known_width, known_height, width: float) -> tuple:
        """The size of what an element shows of a flow: all of it that the elements before leave."""
        if known_width is not None and known_height is not None:
            self._laid_out(placed, known_width)
            return (known_width, known_height)
        if thread.source is None:
            return (known_width or 0.0, known_height or 0.0)
        room = known_width if known_width is not None else None if math.isinf(width) else width
        part = thread.measured(placed, index, room)
        return (math.ceil(part.width) if known_width is None else known_width,
                math.ceil(part.height) if known_height is None else known_height)

    def has_baseline(self, placed: Placed) -> bool:
        """Text whose lines run across does; text that stands in columns has none to share with it."""
        return not self.vertical(placed)

    def baseline(self, placed: Placed, width: float | None) -> float:
        shown = threads.of(placed)
        if shown is not None:
            thread, index = shown
            return 0.0 if thread.source is None else thread.measured(placed, index, width).baseline
        return self.set(placed, width).baseline

    def paint(self, graphics: Graphics, placed: Placed) -> None:
        set_text, x, y = self.placed(placed)
        for _, draw in self._beneath(placed, set_text, x, y):
            draw(graphics)
        self._letters(graphics, self._written(placed), set_text, x, y)

    @staticmethod
    def _letters(graphics: Graphics, placed: Placed, set_text: typesetting.TextLayout, x: float, y: float) -> None:
        """Paints the letters of a text, and what they cast, as the element they were written in declares them."""
        inherited = placed.inherited
        if (placed.element.options["move"] is None and not inherited.get("text_stroke")
                and not inherited.get("text_shadow")):
            # Letters that are filled where they were set, and nothing more.
            set_text._draw(graphics.picture, graphics.transform @ Transform.translate(x, y), graphics._paint_of(placed.color))
            return
        lettering.draw(graphics, placed, set_text, x, y)

    def _beneath(self, placed: Placed, set_text: typesetting.TextLayout, x: float, y: float) -> list[painting._Mark]:
        """The marks under the letters, the lowest first: the rules between columns, and what is behind the words of spans.

        Those words are where they were set, whatever a ``move`` does with
        the pieces of the text. Their backgrounds are drawn by the text, all
        in one mark whose colours it keeps to itself.
        """
        marks: list[painting._Mark] = []
        rule, room = getattr(placed.settings, "column_rule", None), placed.inner
        columns = None if rule is None or self.vertical(placed) else columned.of(placed, self.extent(placed, room[2]))
        if columns is not None:
            marks.append(((placed.color if rule[2] == ink.CURRENT else rule[2],),
                          lambda graphics: columned.rules(graphics, rule, columns, set_text, room, placed.color)))
        marks.append(((), lambda graphics: set_text._draw_backgrounds(
            graphics.picture, graphics.transform @ Transform.translate(x, y))))
        return marks

    @staticmethod
    def _written(placed: Placed) -> Placed:
        """The element the letters shown were written in, whose colour they are in: another one where they are of a flow."""
        shown = threads.of(placed)
        return placed if shown is None or shown[0].source is None else shown[0].source


# What a text keeps in its element's state: the text ready to be set, the
# inks of its spans when it was made, the settings in each room asked,
# and the extent of the room layout last laid it out in.
_PARAGRAPH, _INKS, _SETTINGS, _MEASURED = "paragraph", "inks", "settings", "measured"

# How many settings of one text are kept, the most recently asked: the
# least and the most it can take, and enough rooms besides for one that
# moves among a dozen lengths and back, as an animation that repeats does,
# to find each set.
_KEPT = 16

# A character of a script written from right to left, or a mark that
# starts text running that way: text with none of them is set from the left.
_RIGHT_TO_LEFT = re.compile("[\u0590-\u08ff\u200f\u202b\u202e\u2067\ufb1d-\ufdff\ufe70-\ufefc"
                            "\U00010800-\U00010fff\U0001e800-\U0001efff]")


def _nothing() -> typesetting.TextLayout:
    """What an element shows whose text is shown elsewhere, or that shows a flow no text is sent into."""
    return typesetting.Paragraph("").layout()


def _breaks(set_text: typesetting.TextLayout) -> list:
    """Where each line of a setting starts and ends in its text."""
    return [line[:2] for line in set_text._native.lines()]


def _named(name: str, value, names) -> str:
    if not isinstance(value, str) or value not in names:
        raise ValueError(f"'{name}' takes {', '.join(names[:-1])} or {names[-1]}, not {value!r}")
    return value


def _text_options(text_wrap: str, max_lines, text_overflow, writing_mode: str, paragraph_spacing, move, by: str) -> dict:
    """How a text element is set, read where it is written: each option refused there, naming itself.

    ``text_wrap`` and ``writing_mode`` are among the names text is set by,
    ``max_lines`` is a whole number of lines from zero or ``None``,
    ``text_overflow`` is text, ``paragraph_spacing`` is a length from zero, and ``move`` is a function or ``None``, given what ``by`` names. A
    length in ems or rems is kept as it was written, and is units where the
    text is placed.
    """
    if max_lines is not None:
        lines = lengths.number("max_lines", max_lines, "a whole number of lines, such as 2", least=0.0)
        if lines != int(lines):
            raise ValueError(f"'max_lines' takes a whole number of lines, such as 2, not {max_lines!r}")
        max_lines = int(lines)
    typesetting._ellipsis(text_overflow)
    typesetting._wrapping(text_wrap)
    if move is not None and not callable(move):
        raise TypeError(f"'move' takes a function that is given each piece of the text and answers how it is drawn, "
                        f"such as lambda piece: glyphs.enter(piece.index, time), not {move!r}")
    by = _named("by", by, _PIECES)
    if move is None and by != "characters":
        raise ValueError(f"'by' says which pieces 'move' is given, and a text with no 'move' is painted whole: "
                         f"by={by!r} says nothing")
    return {"text_wrap": _named("text_wrap", text_wrap, _TEXT_WRAPS), "max_lines": max_lines,
            "text_overflow": text_overflow,
            "writing_mode": _named("writing_mode", writing_mode, _WRITING_MODES),
            "paragraph_spacing": _spacing("paragraph_spacing", paragraph_spacing,
                                          "a number of units from zero, such as 8", least=0.0),
            "move": move, "by": by}


def _spacing(name: str, value, takes: str, least: float | None = None) -> float | str:
    """A length a text is set by, in units, or in ems or rems as it was written."""
    takes = f"{takes}, or text such as '12pt' or '1.5em'"
    if not isinstance(value, str):
        return lengths.number(name, value, takes, least=least)
    try:
        read = lengths.read(name, value)
    except ValueError:
        raise ValueError(f"'{name}' takes {takes}, not {value!r}") from None
    lengths.ranged(name, lengths.resolved(read, 1.0, 1.0), takes, value, least=least)
    return read


# The names text is set by, as the extension reads them.
_TEXT_WRAPS = tuple(_native.Paragraph.TEXT_WRAPS)
_WRITING_MODES = tuple(_native.Paragraph.WRITING_MODES)
# The pieces a text is parted into, as sigil.glyphs.split names them.
_PIECES = ("characters", "words", "lines")


def _inks(stretches) -> tuple:
    """The colour each stretch of a text's spans states, or ``None`` where it states none, in the spans' order."""
    return tuple(stated.get("color") for _, _, stated in stretches)


class _Canvas(Kind):
    """An element drawn by a function of a graphics the size of its content, which starts in the element's type and colour."""

    name = "canvas"
    _sets_out = True

    def check_content(self, content: Any) -> None:
        if not callable(content):
            raise TypeError("canvas takes a function of a graphics")

    def volatile(self, placed: Placed) -> bool:
        """A canvas's function may draw otherwise each time, so it is called whenever it is painted, unless its tree follows it."""
        return True

    def paint(self, graphics: Graphics, placed: Placed) -> None:
        x, y, width, height = placed.inner
        if width > 0 and height > 0:
            surface = Graphics(width, height)
            painting.started(surface, placed)
            placed.element.content(surface)
            graphics.draw(surface, x, y)


class _Image(Kind):
    """An image, or what a maker makes, fitted to the element's content.

    ``object_fit`` says how, when the room is not the source's shape: ``fill``
    stretches the source over the room, and is what an image does
    unasked; ``contain`` shows all of it, as large as fits; ``cover``
    fills the room with it, cut where it runs over; ``none`` shows it at
    its own size. The last three stand it at ``object_position``, in the
    middle unasked, and any other is refused where it is written.
    ``image_rendering`` is how an image is drawn at another size:
    ``auto`` or ``pixelated``, taken from the element it is in where it
    states none, and an element that states any but the first and shows
    something else is refused. The source is cut to the room, rounded
    as far as the box's corners reach in, or to the shape the element
    declares.
    """

    name = "image"
    measured = True
    _sets_out = True
    _shows_a_maker = True
    declares = PAINT | {"object_fit", "object_position"}

    @staticmethod
    def natural(source) -> tuple[float, float]:
        """How large ``source`` is by itself, none for a composition, or a refusal of what an image element cannot show."""
        if isinstance(source, _native.Image):
            return (float(source.width), float(source.height))
        if isinstance(source, composition.Node):
            return (0.0, 0.0)
        if composition.is_maker(source):
            return extent(source)
        if isinstance(source, _native.Picture):
            raise TypeError("image() is not given a Picture, which has no size of its own to be shown at: give it the "
                            "graphics, the tree or the page that drew it, or draw it in "
                            "canvas(lambda graphics: graphics.draw(picture))")
        raise TypeError(f"image() shows a picture file, an Image, a maker or a composition, not {source!r}: name "
                        "a file where image(...) is called, and elsewhere read it, as an array is, with sigil.io.image")

    def check_content(self, content: Any) -> None:
        self.natural(content)

    def depends(self, placed: Placed) -> object:
        return self.natural(placed.element.content)

    def volatile(self, placed: Placed) -> bool:
        """Only an image is shown as it was: a maker makes anew, at the size it has then, and a composition or a picture may show otherwise."""
        return not isinstance(placed.element.content, _native.Image)

    def measure(self, placed: Placed, known_width: float | None, known_height: float | None,
                width: float, height: float) -> tuple[float, float]:
        natural_width, natural_height = placed.depends
        if known_width is not None and natural_width > 0:
            return (known_width, known_width * natural_height / natural_width)
        if known_height is not None and natural_height > 0:
            return (known_height * natural_width / natural_height, known_height)
        return (natural_width, natural_height)

    @staticmethod
    def fitted(fit: str, natural: tuple[float, float], room: tuple[float, float, float, float],
               position=((0.5, True), (0.5, True))):
        """Where a source of a ``natural`` size is drawn in a ``room``, as ``(x, y, width, height)``.

        Each part of ``position`` is a length from the room's left or top,
        or a share: that much of the source stands at that much of the room.
        """
        if fit not in FITS:
            raise ValueError(f"{fit!r} is not a way an image fits its box: use {', '.join(FITS)}")
        x, y, width, height = room
        natural_width, natural_height = natural
        if fit == "fill" or natural_width <= 0 or natural_height <= 0:
            return room
        scale = (1.0 if fit == "none" else
                 min(width / natural_width, height / natural_height) if fit == "contain" else
                 max(width / natural_width, height / natural_height))
        drawn_width, drawn_height = natural_width * scale, natural_height * scale
        (across, shares_across), (down, shares_down) = position
        return (x + (across * (width - drawn_width) if shares_across else across),
                y + (down * (height - drawn_height) if shares_down else down), drawn_width, drawn_height)

    def paint(self, graphics: Graphics, placed: Placed) -> None:
        room = placed.inner
        if room[2] <= 0 or room[3] <= 0:
            return
        source = placed.element.content
        if isinstance(source, composition.Node):
            self._only_images(placed, source)
            # A composition has no size of its own: it is made at the room's.
            if self.cut(placed):
                with graphics.layer(clip=painting.content_outline(placed)):
                    graphics.image(source, *room)
            else:
                graphics.image(source, *room)
            return
        # With no frame at work it is painted at the time the tree was last told, as the tree itself is.
        made = (source if isinstance(source, _native.Image)
                else Painter.current(placed._tree._time).content(source))
        if not isinstance(made, _native.Image):
            self._only_images(placed, source)
        natural, own = placed.depends, placed.own
        x, y, width, height = self.fitted(own.get("object_fit", "fill"), natural, room,
                                          *([own["object_position"]] if "object_position" in own else ()))
        # The source is cut to the room only where it would show outside
        # it: where it runs over, or where the room is not a plain rectangle.
        runs_over = x < room[0] or y < room[1] or width > room[2] or height > room[3]
        if runs_over or self.cut(placed):
            with graphics.layer(clip=painting.content_outline(placed)):
                self._draw(graphics, made, natural, x, y, width, height, placed.inherited.get("image_rendering", "auto"))
        else:
            self._draw(graphics, made, natural, x, y, width, height, placed.inherited.get("image_rendering", "auto"))

    @staticmethod
    def _only_images(placed: Placed, source):
        """Refuses an ``image_rendering`` the element states of what is not an image and has no pixels of its own to show."""
        if placed.element._inherited.get("image_rendering", "auto") != "auto":
            raise TypeError(f"an image element takes an 'image_rendering' for an Image, not for {source!r}")

    @staticmethod
    def cut(placed: Placed) -> bool:
        """Whether the room the source is shown in is more than a plain rectangle: rounded, or a shape."""
        own = placed.own
        return bool(own.get("border_radius")) or "border_shape" in own

    @staticmethod
    def _draw(graphics, made, natural, x, y, width, height, image_rendering):
        if isinstance(made, _native.Image):
            graphics.image(made, x, y, width, height, image_rendering=image_rendering)
            return
        if not isinstance(made, _native.Picture):
            # What a maker the device makes, stretched over its place.
            graphics.image(made, x, y, width, height)
            return
        graphics.translate(x, y)
        graphics._stretch(made, natural, width, height)


TEXT = _Text()
CANVAS = _Canvas()
IMAGE = _Image()
