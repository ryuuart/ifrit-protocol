"""What a call in the body of a component answers: an element that exists, and is changed by assigning to it.

A description says what an element is to be, and another is made to say
otherwise. The body of a component runs once and describes nothing again:
``circle = box(...)`` makes a :class:`Thing`, and ``circle.translate_x = 5``
moves it. What a thing states is held as an element is, so a tree takes
it as it takes any; the thing holds which one that is now, what was assigned
since, and where the tree mounted it.

An assignment is noted and sent with every other before the next picture.
One that says what is said already is none.
"""

from __future__ import annotations

import os
import warnings
from collections.abc import Iterable
from functools import partial
from types import FunctionType, MethodType
from typing import Any

from sigil import _native
from sigil import color as colors
from sigil import io
from sigil import text as typesetting
from sigil._checked import numbers
from sigil._reports import Raised, Site, blame_made, unfollowed
from sigil.arrange import Rectangle
from sigil.signals import owner as owners
from sigil.signals import values
from . import border, covering, element as elements, flowing, following, handlers, measuring, naming, shorthand, style, stylesheet, transition, variable
from .clean import same
from .computed_style import ComputedStyle
from .element import Element
from .held import held
from .initial import initial
from .kind import IMAGE, TEXT, Kind
from .layout import LAYOUT, BoxLayout, length
from .placed import Place, Placed
from .selector import classes as class_names
from .span import Span

__all__ = ["Thing"]

# What an element holds beside its declarations, which is read of a thing by the same names.
_READ = frozenset({"kind", "children", "key", "options", "painters"})
# What is assigned that is no declaration.
_GIVEN = frozenset({"classes", "stylesheet", "content"})
# What a thing answers and does not take.
_ANSWERED = {"bounds": "it is where it is seen, to be read: assign what moves it, such as width, left and translate_x",
             "place": "it is where the layout put it: assign what the layout reads, such as width and left",
             "shape": "it is the outline it is seen with, to be read: what gives it another is border_shape",
             "parent": "it is what holds it, to be read: a thing stands where the body put it",
             "text": "it is the words as they are set, to be read: assign content",
             "computed_style": "it is what each declaration has come to, to be read: assign each by its name",
             **dict.fromkeys(("settings", "own", "inherited", "declared"),
                             "it is all that is stated, to be read: assign each declaration by its name")}
# What is worked out of where it stands when it is asked.
_MEASURED = frozenset({"bounds", "shape", "place", "parent", "text", "computed_style"})
# What is asked of how it looks and how its words are set, which where it is says nothing of.
_OF_LOOKS = frozenset({"text", "text_rects", "measure", "computed_style"})
# What takes a point of the thing's box to the page or back.
_OF_POINTS = frozenset({"to_local", "to_global"})
# The declarations of which another may say something too: the names of several sides, those of each, and those that
# state several.
_JOINED = (covering.SIDES.keys() | {side for sides in covering.SIDES.values() for side in sides}
           | shorthand.JOINED | border.OUTLINE)
_NO_STATES: frozenset[str] = frozenset()
# Where functions run that are called once the thing may stand, and that may just have written what brings it.
_RUNS_LATER = (owners.FRAME, handlers.HANDLER)
# What stands where nothing is stated.
_ABSENT = object()


class Thing(Element):
    """An element made in the body of a component, which is there from then on and is changed by assigning to it.

    Every declaration it can be given is an attribute, and so are
    ``content``, ``classes`` and ``stylesheet``::

        circle = box(width=40, height=40, border_radius=20, background="#efb87e")
        circle.translate_x = 120
        circle.background = "#ffffff"

    Reading one gives what was written, or CSS's initial value where nothing
    was: an opacity nobody wrote is 1. It never gives what a rule states,
    what is handed down, what a transition is on its way through or what the
    layout made of it: that is :attr:`computed_style`. Where the thing is,
    and what it touches, it is asked by :attr:`bounds`, :attr:`shape`,
    :attr:`place` and what is beside them, and how its words are set by
    :attr:`text` and :meth:`text_rects`.
    ``None`` takes a declaration back. A few are read as what the text of
    them says: ``classes`` as a frozenset of names, ``stylesheet`` as a
    :class:`~sigil.elements.Stylesheet`, ``border``, ``outline`` and one
    side's border as ``(width, style, colour)``, ``transition`` with every
    part of it spelled out, and ``text_decoration``, ``text_emphasis`` and
    ``white_space`` with the parts that say anything.

    A signal or a computed assigned is followed from then on. A plain value
    assigned over one ends that, and says so once.

    A thing stands in one place at a time: another element may be given it
    once the component that gave it to the first has ended. Assigning to one that stands nowhere, not
    yet or no longer, shows nothing until it stands somewhere.

    What is to be done when something happens to it is a function given by a
    word of its own, ``on_click`` and those beside it, with the call or
    assigned later. ``None`` takes it away, nothing is stated or painted for
    another, and it is called with the :class:`~sigil.events.PointerEvent`,
    or with nothing where it asks for nothing::

        circle.on_click = lambda: count.set(count() + 1)
    """

    __slots__ = ("_element", "_written", "_placed", "_last", "_holders", "_assigned", "_states", "__weakref__")

    #: What it states, as the element a tree mounts, without what was assigned since.
    _element: Element
    #: What was assigned since, by name.
    _written: dict[str, Any]
    #: Where a tree mounted it, while it is there.
    _placed: Placed | None
    #: Where it stood last, while that is on its way out and is still seen.
    _last: Placed | None
    #: The components whose bodies gave it to an element to hold.
    _holders: owners.Holders
    #: Where each word was assigned whose value could not be told right or wrong there, and each handler.
    _assigned: dict[str, Site] | None
    #: Of ``"hover"`` and ``"active"``, those that hold for it.
    _states: frozenset[str]

    def __init__(self, *given: Any, **declared: Any) -> None:
        # An element made by its class is a thing in a body too.
        element = object.__new__(Element)
        Element.__init__(element, *given, **declared)
        _stand(self, element)

    # -- reading ----------------------------------------------------------------

    def __getattr__(self, name: str) -> Any:
        # The slots of an element are empty in a thing, so what it states is looked for here.
        if name in _READ:
            return getattr(self._element, name)
        if name in _MEASURED:
            # An AttributeError was raised as it was worked out, by a function of the author's: it is raised again here,
            # where it is not taken to say that there is no such attribute.
            return getattr(Thing, name).fget(self)
        if name[0] == "_":
            if name in Thing.__slots__ or name[:2] == "__":
                raise AttributeError(f"'Thing' has no attribute '{name}'")
            return getattr(self._settled(), name)
        if name in handlers.NAMES:
            return (self._hears or {}).get(name)
        written = self._written
        if name in _GIVEN:
            return written[name] if name in written else getattr(self._element, name)
        answers = self._element.kind._answers
        if name in answers:
            return MethodType(answers[name], self)
        stated = self._stated(name)
        if stated is not _ABSENT:
            return stated
        self._know(name, "read")
        return initial(self._element.kind, name)

    def _stated(self, name: str) -> Any:
        """What was last written for a declaration, by itself or in one that states it too, or nothing."""
        written = self._written
        if name in written:
            value = written[name]
            if value is not None or name not in _JOINED:
                return _ABSENT if value is None else value
        element = self._settled() if written and name in _JOINED else self._element
        declared = element._declared
        if name in declared:
            return declared[name]
        if element._typed is not None and getattr(element._typed, name, None) is not None:
            return getattr(element._typed, name)
        if name in shorthand.NAMES:
            states = tuple(shorthand.several(name, None))
            parts = [declared.get(part, _ABSENT) for part in states]
            if all(part is _ABSENT for part in parts):
                return _ABSENT
            if parts[0].__class__ in (following.Part, variable.Part):
                return parts[0].value
            parts = [initial(element.kind, one) if part is _ABSENT else part for one, part in zip(states, parts)]
            return (_changes(*parts) if name == "transition" else _words(element.kind, name, dict(zip(states, parts)))
                    if name in typesetting._SHORTHANDS else tuple(parts))
        for every, sides in covering.SIDES.items():
            if name in sides and every in declared:
                return covering.side(declared[every], sides.index(name), len(sides))
        return _ABSENT

    # -- where it is ------------------------------------------------------------

    @property
    def bounds(self) -> Rectangle:
        """Where the thing is seen on the page: the upright :class:`~sigil.arrange.Rectangle` round its box, border included.

        Every transform of the thing and of what it is in is in it, so of one
        that is turned it is larger than the box: :attr:`shape` is its
        outline, and :attr:`place` its box as the layout put it, with no
        transform. It holds every assignment and every signal set before that
        line. One that is not displayed and one that a scale of 0 flattens
        have a rectangle of no size, and one that stands nowhere is refused:
        in the body nothing stands yet, so it is a frame function that asks.
        One on its way out has those it is still seen with.
        """
        return measuring.bounds(self._where("bounds"))

    @property
    def shape(self) -> _native.Path:
        """The thing's outline as it is seen on the page, as a :class:`sigil.Path`.

        It is the box with its corners rounded, or the ``border_shape``, moved
        by every transform of the thing and of what it is in, so two shapes
        may be laid over each other, one asked what is nearest to a point,
        and one given to a :class:`~sigil.text.Flow` to run round::

            across = paths.intersect(one.shape, other.shape).bounds()[2]

        It holds every assignment and every signal set before that line. What
        an ``overflow`` round it cuts off is in it. One that is not displayed
        has a path with nothing in it, one that a scale of 0 flattens has a
        path that covers nothing, and one that stands nowhere is refused. One
        on its way out has the shape it is still seen with until it has gone,
        which nothing assigned to it since is in.
        """
        return measuring.shape(self._where("shape"))

    @property
    def place(self) -> Place:
        """Where the layout put the thing in what holds it: ``x``, ``y``, ``width``, ``height``, ``padding`` and ``border``.

        No transform is in it, its own or another. ``place.inner`` is the
        room inside border and padding, counted from the corner of its box.
        It holds every assignment and every signal set before that line. Of a
        thing that stands nowhere it is refused.
        """
        return self._where("place").place

    @property
    def parent(self) -> Element | None:
        """The thing it stands in, or ``None`` for the outermost and for one that stands nowhere."""
        placed = self._standing("parent")
        while placed is not None:
            placed = placed.parent
            if placed is not None:
                thing = placed._left if placed._thing is None else placed._thing
                if thing is not None:
                    return thing
        return None

    def to_local(self, x: float, y: float) -> tuple[float, float]:
        """The point ``(x, y)`` of the page as the thing has it, counted from the corner of its box.

        It is taken back through every transform of the thing and of what it
        is in, so what it answers may be assigned to ``left`` and ``top`` of
        what the thing holds, less the border. A thing that a scale of 0
        flattens has no one point there, and is refused.
        """
        numbers(x=x, y=y)
        placed = self._where("to_local")
        try:
            return measuring.standing(placed).inverse().apply(x, y)
        except ValueError:
            flat = measuring.flattened(placed)
            whose = ("its own transform" if flat is placed else "what it and those round it are scaled by"
                     if flat is None else f"the transform of {flat.element!r} round it")
            raise ValueError(f"'to_local' is asked of {self!r}, which {whose} flattens, as a scale of 0 does, so no one "
                             "point of it lies there: ask contains_point, which answers False, or give it a scale "
                             "other than 0") from None

    def to_global(self, x: float, y: float) -> tuple[float, float]:
        """Where the point ``(x, y)`` of the thing, counted from the corner of its box, is seen on the page."""
        numbers(x=x, y=y)
        return measuring.standing(self._where("to_global")).apply(x, y)

    def contains_point(self, x: float, y: float) -> bool:
        """Whether a point of the page, such as the pointer's, is in the thing's :attr:`shape`.

        It asks of the thing alone, whatever lies over it or cuts it off:
        :meth:`elements_from_point` is what asks for what is seen there. A
        thing that stands nowhere, is not displayed or is flattened has no
        point in it, and one on its way out has those it is still seen at.
        """
        numbers(x=x, y=y)
        placed = self._standing("contains_point")
        return placed is not None and measuring.contains(placed, x, y)

    def intersects(self, other: Element) -> bool:
        """Whether the :attr:`shape` of the thing and that of another overlap.

        Two that only share a side do not, and an overlap too narrow to tell
        from that is taken for it: one below about a twenty-five thousandth of
        how far the two reach from the corner of the page, such as 0.04 of a
        unit at the far side of a page 1,000 wide. A thing that stands nowhere,
        is not displayed or is flattened overlaps nothing, so a loop over all
        pairs asks it like any other. One on its way out overlaps what it is
        seen to until it has gone. How far two overlap is
        ``paths.intersect(one.shape, other.shape).bounds()``.
        """
        if other.__class__ is not Thing:
            raise TypeError(f"intersects() takes another thing that the body made, not {other!r}: whether a path meets it "
                            "is paths.intersect(thing.shape, path).area() > 0")
        # Asked last, it is known to stand there still once all that was written is brought up.
        beside, placed = other._standing("intersects"), self._standing("intersects")
        return placed is not None and beside is not None and measuring.touch(placed, beside)

    def elements_from_point(self, x: float, y: float) -> list[Element]:
        """The things in this one, itself among them, that are seen at a point of the page: the front one first.

        A thing comes after all it holds, so this one is the last, where the
        point is in it. Each is asked by its :attr:`shape`. Passed over are
        those that are not displayed, are flattened, are on their way out, or
        are cut off there by what they are in, and at a point off the frame
        there are none, whatever runs over its edge. A text given as a bare string
        is no thing, and is answered as the thing it is in.
        """
        numbers(x=x, y=y)
        placed = self._standing("elements_from_point")
        return [] if placed is None else measuring.from_point(placed, x, y)

    @property
    def text(self) -> typesetting.TextLayout:
        """The words of a thing that ``text(...)`` made, as they are set in the room the layout gave them.

        It is a :class:`~sigil.text.TextLayout`, with its ``lines`` and every
        glyph, counted from the corner of the room inside border and
        padding. So the first line's baseline begins on the page at::

            room, line = words.place.inner, words.text.lines[0]
            words.to_global(room.x + line.left, room.y + line.baseline)

        Columns that stack from the right are counted from where they begin
        at the right of that room, and :meth:`text_rects` has that counted
        in. It holds every assignment and every signal set before that line.
        Of a thing that stands nowhere it is refused.
        """
        return self._set_text("text")[0]

    def text_rects(self, start: int, end: int) -> list[Rectangle]:
        """Where the characters from ``start`` up to ``end`` are seen on the page: one rectangle for each line they are on.

        They are counted from 0 as Python counts them, in all that the thing
        shows, its spans one after another, which ``thing.text.text`` is::

            start = PASSAGE.index("where it is")
            for spot in words.text_rects(start, start + len("where it is")):
                ...

        Each is as tall as its line, or as wide as its column, and upright,
        so of words that are turned it is the rectangle round them. White
        space that a line was broken at takes no room, and a range of nothing
        has no rectangle. Letters drawn as one shape, as many a face has
        ``fi``, have an equal share of it each, and an accent or a part of an
        emoji has the whole of what it is seen in. It is where the words are
        set, before a ``move`` has put each letter elsewhere. Where words of the other direction part what was
        asked for on a line there is one for each part, from left to right.
        One that is not displayed has none, and one that stands nowhere is
        refused. It is another list each time, so a signal that hands it on
        in every frame is ``signal([], equals=operator.eq)``, for which an
        equal one is no change.
        """
        for name, value in (("start", start), ("end", end)):
            if value.__class__ is not int:
                raise TypeError(f"'{name}' is a place among the characters of the text, a whole number such as "
                                f"PASSAGE.index('word') answers, not {value!r}")
        layout, x, y = self._set_text("text_rects")
        if not 0 <= start <= end <= len(layout.text):
            raise ValueError(f"text_rects({start}, {end}) is asked of {self!r}, which shows {len(layout.text)} characters: "
                             f"give a start from 0 and an end no less than that and no more than {len(layout.text)}")
        return measuring.text_rects(self._mounted, layout, x, y, start, end)

    def measure(self, width: float | None = None) -> tuple[float, float]:
        """``(width, height)`` of the box the thing would have as the only one in a room ``width`` wide, or as wide as it wants.

        It is set in the type, the colour and the stylesheets that what holds
        it hands down now, by itself, and as it is once what changes in it
        has come to an end. It is what a box is to be given before it is
        opened to its words, or a text before it is fitted in a room. With no
        width it is no wider than the page. A place of its own, such as
        ``left`` with ``position="absolute"``, takes nothing off the room.
        By itself it shows no flow, so a text with ``flow_from`` is as tall as
        it states and no more: measure the words that are sent into the flow.
        Nothing that stands is touched, and nothing is laid out again. What
        stands nowhere is refused: before the thing is there,
        ``sigil.text.Paragraph(words, ...).measure(width)`` measures text.
        """
        if width is not None:
            numbers(width=width)
            if width < 0:
                raise ValueError(f"'width' is the width of the room a thing is measured in, 0 or more, not {width!r}")
        placed = self._where("measure")
        return placed._tree._measure_standing(placed, self._settled(), width)

    @property
    def computed_style(self) -> ComputedStyle:
        """What each declaration of the thing has come to in this frame, to be read by its name.

        It is what the rules, what holds the thing and the transitions make
        of what was written, where ``thing.background`` is what was written
        itself::

            look = card.computed_style
            red, green, blue, _ = look.background
            ring.border_color = look.background

        :class:`~sigil.elements.computed_style.ComputedStyle` says what each
        is answered as. It is as it was when it was asked for, with every
        assignment and every signal set before that line, and is asked for
        again in the next frame. Of a thing that stands nowhere it is refused.
        """
        return ComputedStyle(self._where("computed_style"))

    def _set_text(self, name: str) -> tuple[typesetting.TextLayout, float, float]:
        """The words of a text as they are set, and where the corner they are counted from is in its box."""
        kind = self._element.kind
        if kind is not TEXT:
            raise AttributeError(f"'{name}' is asked of {self!r}, which is a {kind.name} and has no words of its own: ask "
                                 "the thing that text(...) made")
        return TEXT.placed(self._where(name))

    def _standing(self, name: str) -> Placed | None:
        """Where it is mounted, laid out as a picture of all that was written until now shows it, or ``None`` where it stands nowhere.

        It is where it is on its way out too, unless it stands in another place already. ``name`` is what is asked of it.
        """
        place = owners._place
        if (place is owners.COMPUTED or place is owners.DRAWING) and values._is_followed():
            # What runs again as a signal is another does not as this is. A step of paint, which notes nothing, runs in
            # every picture, and what is asked by untrack is meant to be asked for that moment.
            owners.warn_here(lambda: f"'{name}' of {self!r} is asked {place.where}, and not again as the thing is another: "
                             "ask in a function under @use_frame, and hand the answer on by a signal" if name in _OF_LOOKS else
                             f"'{name}' of {self!r} is asked {place.where} and not as the thing is moved: "
                             + ("ask in the body for hold = use_bounds(thing) and count from hold().x and hold().y here, "
                                "or where it is turned or scaled " if name in _OF_POINTS else
                                "ask in the body for at = use_bounds(thing) and read at() here, or ")
                             + "ask in a function under @use_frame and hand the answer on by a signal")
        if self._placed is None and place in _RUNS_LATER and owners._owner.work.stand is not None:
            # A signal written in this function may be what brings it.
            owners._owner.work.stand()
        placed = self._mounted
        if placed is None:
            return None
        # What it is brought up to may take it away.
        placed._tree._stand_as_shown()
        return self._mounted

    @property
    def _mounted(self) -> Placed | None:
        """Where it is mounted, or while it is on its way out where it was, as it was last laid out."""
        return self._last if self._placed is None else self._placed

    def _where(self, name: str) -> Placed:
        """Where it stands, for ``name`` to be worked out of it, or a refusal where that is nowhere."""
        placed = self._standing(name)
        if placed is None:
            raise ValueError(f"'{name}' is asked of {self!r}, which stands nowhere on the frame: it is there once the "
                             "body has returned what holds it, and while no condition leaves it out, so ask in a "
                             "function under @use_frame" + (
                                 "" if name in _OF_LOOKS else ", or count from the corner of hold = use_bounds(thing), "
                                 "hold().x and hold().y, which are zeros until then" if name in _OF_POINTS else
                                 ", or have what follows it read use_bounds(thing), which is zeros until then"))
        return placed

    # -- changing ---------------------------------------------------------------

    def __setattr__(self, name: str, value: Any) -> None:
        if name[0] == "_":
            object.__setattr__(self, name, value)
            return
        place = owners._place
        if place is owners.DRAWING or place is owners.COMPUTED:
            raise RuntimeError(f"'{name}' of {self!r} is assigned {place.where}: assign it in a function under "
                               "@use_frame, or give it a signal or a computed to follow")
        if place is owners.BODY:
            _give_functions((value,))
        if name in handlers.NAMES:
            # It says nothing of what is seen, so no tree is told.
            self._hears = {**(self._hears or {}), name: handlers.checked(name, value, self)}
            self._assigned = {**(self._assigned or {}), name: owners.nearest()}
        elif name in _GIVEN:
            self._note(name, self._give(name, value))
        elif name in shorthand.NAMES and not following.holds(value):
            self._know(name, "assigned")
            # All are read before one is noted, so that one that is refused leaves none of the others.
            parts = {each: part if part is None else self._read(each, held(part))
                     for each, part in shorthand.several(name, value).items()}
            for each, part in parts.items():
                self._note(each, part)
        else:
            self._know(name, "assigned")
            self._note(name, value if value is None else self._read(name, held(value)))
        if _altered_in_place(value):
            self.repaint()

    def __delattr__(self, name: str) -> None:
        raise AttributeError(f"'{name}' is not deleted from {self!r}: assign None to it, which takes it back")

    def replace(self, **given: Any) -> Element:
        raise TypeError(f"replace() makes another element of one that is a value, and {self!r} is a thing, which "
                        "changes: assign to it, as in thing.width = 5, or call its component again for another")

    def repaint(self) -> None:
        """Has the thing drawn again in the next picture.

        It is for plain data, which cannot be followed: a drawing that reads
        a list the sketch changes in place is not run again for it, and this
        says that the list is another now. A drawing that reads signals needs
        none. Nothing is drawn at once, and of a thing that stands nowhere it
        is nothing.
        """
        if self._placed is not None:
            kind = self._element.kind
            if kind.measured and not kind._sets_out:
                # What a kind of a sketch's own shows may be of another size too.
                self._placed.remeasure()
            else:
                self._placed.repaint()

    def _know(self, name: str, how: str) -> None:
        """Refuses a name that a thing of the kind has nothing under."""
        element, placed = self._element, self._placed
        kind = element.kind
        if (name in kind.declares or name in LAYOUT or name in style.INHERITED or name in transition.NAMES
                or name in shorthand.NAMES or placed is not None and name in placed._tree.layout.settings()):
            return
        if name in kind._answers:
            raise AttributeError(f"'{name}' is not {how} of {self!r}: it is what a {kind.name} is asked, as in {kind.name}.{name}(...)")
        if name in _ANSWERED:
            raise AttributeError(f"'{name}' is not {how} of {self!r}: {_ANSWERED[name]}")
        if name in element.options:
            if how == "read":
                raise AttributeError(f"'{name}' was given to {kind.name}(...), and is in options['{name}']")
            raise AttributeError(f"'{name}' is given to {kind.name}(...) where it is called, and is not assigned "
                                 "afterwards: it is one of its kind's own settings that are not declarations")
        if name in style._GIVEN or name in _READ:
            raise AttributeError(f"'{name}' is given to {kind.name}(...) where it is called, and is not {how} "
                                 f"afterwards{': ' + style._GIVEN[name] if name in style._GIVEN else ''}")
        if name in typesetting.SPAN_STYLE:
            raise AttributeError(f"'{name}' is of a span and the text it is in, and a {kind.name} does not state it: a span "
                                 f"among the parts of a text does, such as text(span('a', {name}=...), 'b')")
        if (said := handlers.way(name)) is not None:
            raise AttributeError(f"a {kind.name} declares no '{name}': {said}")
        near = naming.near(kind, name, LAYOUT if placed is None else placed._tree.layout.settings())
        raise AttributeError(f"a {kind.name} declares no '{name}'" + (f": did you mean '{near}'?" if near else
                             ": what it takes is what it could be given where it is made"))

    def _read(self, name: str, value: Any) -> Any:
        """What :meth:`_taken` answers, or its refusal, which of a function says how what it answers is followed."""
        try:
            return self._taken(name, value)
        except (TypeError, ValueError) as problem:
            raise unfollowed(problem, value)

    def _taken(self, name: str, value: Any) -> Any:
        """A value as it is kept, refused where it was written if it cannot be one of ``name``."""
        if following.holds(value) or variable.holds(value):
            return value
        if name in LAYOUT:
            layout = None if self._placed is None else self._placed._tree.layout
            if isinstance(layout, BoxLayout):
                read = layout._flowing if name in flowing.NAMES else layout._checked
                read(self._element, name, value, *self._placed._sizes)
            elif name not in flowing.NAMES:
                length(name, value)
        elif name in self._element.kind._reads:
            self._element.kind._reads[name](name, value)
        elif name in style.READ:
            read = style.read(name, value)
            if name == "transition_property" and self._placed is not None:
                kind, settings = self._element.kind, self._placed._tree.layout.settings()
                transition.check(read, kind.declares | style.INHERITED | settings.keys(), kind.name)
        return value

    def _give(self, name: str, value: Any) -> Any:
        """What is given beside the declarations, as it is kept."""
        if name == "classes":
            value = tuple(value) if isinstance(value, list) else value
            return held(value) if following.holds(value) else class_names(value)
        if name == "stylesheet":
            return stylesheet.given(value)
        element = self._element
        if element.content is None:
            raise AttributeError(f"'content' is what a thing shows, and a {element.kind.name} shows nothing of its own: "
                                 "assign to what is in it")
        if value is None:
            raise TypeError(f"'content' is what a {element.kind.name} shows, and None is nothing to show"
                            + (": write '' for no text" if element.kind is TEXT else ""))
        if element.kind is TEXT and value.__class__ is not str:
            value = value if isinstance(value, Span) else Span(value)
            elements._refuse_ruby(value, element.options["move"])
            if not value._follows:
                value = elements._worded(value)
        if element.kind is IMAGE and isinstance(value, (str, os.PathLike)):
            value = io.image(value)
        if not elements._is_live(value):
            element.kind.check_content(value)
        return value

    def _note(self, name: str, value: Any) -> None:
        """Notes what was written for one name, where it says otherwise than what is there."""
        joined = name in _JOINED
        if joined:
            # What was assigned before stands beneath it, as one assignment after another does.
            self._settled()
        written = self._written
        if name in _GIVEN:
            present = written[name] if name in written else getattr(self._element, name)
            if same(value, present):
                return
        else:
            present = written[name] if name in written else self._element._declared.get(name)
            if (same(value, present) and (value.__class__ is bool) is (present.__class__ is bool)
                    and (value is not None or self._element._typed is None)
                    and (not joined or self._element._declared.keys().isdisjoint(covering.SIDES.get(name, ())))):
                return
        self._lead(name, value)
        live = elements._is_live if name == "content" else following.holds
        if present is not None and live(present) and not live(value):
            warnings.warn(f"'{name}' of {self!r} followed a signal, and the plain value assigned here ends that: "
                          "write the signal itself, or assign a computed, for it to go on", UserWarning, stacklevel=3)
        written[name] = value
        if self._placed is not None:
            self._placed._tree._write(self)

    def _lead(self, name: str, value: Any) -> None:
        """Notes the line that assigns a word, where what is wrong with the value would come to light only later."""
        if self._placed is None or following.holds(value) or variable.holds(value) or value.__class__ is Span:
            if self._assigned is None:
                self._assigned = {}
            # The last to be assigned comes last, since one that states several words says them over what was there.
            self._assigned.pop(name, None)
            self._assigned[name] = owners.nearest()
        elif self._assigned:
            self._assigned.pop(name, None)

    def _blamed(self, error: Raised) -> Raised:
        """An error of the thing, with the line of the sketch that it is of."""
        assigned = {}
        for name, site in (self._assigned or {}).items():
            assigned.update(dict.fromkeys(shorthand.several(name, None) if name in shorthand.NAMES else (), site))
            assigned[name] = site
        return blame_made(error, self._element._site, assigned)

    # -- what a tree takes ------------------------------------------------------

    def _settled(self) -> Element:
        """What it states with all that was assigned, as the element a tree mounts.

        Where that cannot be, what was assigned is let go of and the rest stands.
        """
        written = self._written
        if written:
            self._written = {}
            given = {name: value for name, value in written.items() if name != "content"}
            try:
                self._element = self._element._replaced(written.get("content"), given)
            except (TypeError, ValueError) as problem:
                raise self._blamed(problem)
        return self._element

    @property
    def _whole(self) -> Any:
        """What stands for it where two elements that hold children are compared: itself, since it is no value."""
        return self

    def __eq__(self, other: object) -> bool:
        return self is other

    __hash__ = object.__hash__

    def __repr__(self) -> str:
        return repr(self._element)


def _stand(thing: Thing, element: Element) -> Element:
    """Has ``thing`` be what ``element`` says, and answers it."""
    if owners._place is owners.BODY:
        for child in element.children:
            if child.__class__ is Thing:
                holders = owners.held_by_one_more(child._holders)
                if holders is None:
                    raise ValueError(f"{child!r} is given to {element!r}, and stands in another already: a thing "
                                     "stands in one place, so call its component again for another")
                child._holders = holders
    thing._element, thing._written, thing._placed, thing._last, thing._holders = element, {}, None, None, ()
    thing._assigned = None
    if not element._site:
        object.__setattr__(element, "_site", owners.nearest(3))
    #: Each handler it was given, by its word.
    thing._hears = element._hears
    thing._states = _NO_STATES
    return thing


def over(element: Element) -> Element:
    """The thing an element just made in a body is."""
    if element.__class__ is Thing:
        return element
    if element.painters is not None:
        owners.give(*element.painters)
    _give_functions(element._declared.values())
    return _stand(object.__new__(Thing), element)


def _give_functions(values: Iterable[Any]) -> None:
    """Notes the functions among what a body declares, which are asked as the thing is drawn."""
    for value in values:
        if value.__class__ in (tuple, list):
            _give_functions(value)
        elif value.__class__ in (FunctionType, MethodType, partial):
            owners.give(value)


def _changes(properties: Any, durations: Any, easings: Any, delays: Any, behaviors: Any) -> str:
    """The five properties of ``transition`` as the text that states them, one change after another."""
    listed = [part if isinstance(part, tuple) else (part,) for part in (properties, durations, easings, delays, behaviors)]
    return ", ".join(f"{name} {duration}s {easing} {delay}s {behavior}" for name, duration, easing, delay, behavior in
                     zip(*([part[index % len(part)] for index in range(len(listed[0]))] for part in listed)))


def _words(kind: Kind, name: str, parts: dict[str, Any]) -> str:
    """What one word of a text states several others as, as the text that states them: those that say anything."""
    said = []
    for each, part in parts.items():
        if following.holds(part) or variable.holds(part):
            raise AttributeError(f"'{name}' has no text while its '{each}' is {part!r}: read each of its parts, "
                                 f"{', '.join(parts)}")
        if part != typesetting._SHORTHANDS[name][0][each]:
            said.append(part if isinstance(part, str) else f"{part!r}px" if isinstance(part, (int, float))
                        else colors.css(part))
    return " ".join(said) or ("normal" if name == "white_space" else "none")


def _altered_in_place(value: Any) -> bool:
    """Whether a value is numbers held in place, such as an array, which may be the very one given before and hold others."""
    return value.__class__ is bytearray or getattr(value, "ndim", 0) > 0


# What an element made by its class in a body is an instance of.
elements._THING = Thing
