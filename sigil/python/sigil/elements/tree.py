"""The tree: where descriptions are mounted, and from where they are painted.

A :class:`Tree` is a reconciler. It keeps one :class:`Placed` for
every element of the last description, and describing again changes only
what differs: a child with a key is the same child wherever it moves, one
without is the next of its kind, and what is no longer described is let
go, at once or when it has changed to what it states for its leaving. An
element is a value, so one equal to the element mounted, under what the
element it is in passed down before, is passed over with everything in
it, and one equal in all but what it holds is not stated again. What
an element states takes time to change, the tree changes as it is told the
time, which is the time of each frame it is painted in. It decides nothing
else. Where each element stands it asks of its
:class:`~sigil.elements.Layout`, and only when something the layout reads
changed; what an element is, it asks of the element's
:class:`~sigil.elements.Kind`; painting walks the placed elements in order,
and paints what did not change since it last painted from what it kept.
"""

from __future__ import annotations

import dataclasses
import math
from contextlib import suppress
from typing import Iterator

from sigil import _native
from sigil import text as typesetting
from sigil import _length as lengths
from sigil.draw import Graphics
from sigil.geometry import IDENTITY, Transform
from sigil.painter import Painter
from sigil.reconcile import pair
from . import clean
from . import outline as outlines
from . import paint as painting
from . import sheet as sheets
from . import span as spans
from . import style
from . import textures
from . import transform as transforming
from . import transition as transitions
from .border import SIDES
from .changing import Changing, Values
from .containing import depth
from .counts import Counts
from .element import Element, box
from .ink import CURRENT
from .kind import TEXT
from .layout import BoxLayout, Layout, Place
from .style import INHERITED, ROOT

__all__ = ["Tree", "Placed"]

class Placed:
    """An element where the tree mounted it, and after layout where it stands.

    A placed element outlives the description it came from: the next
    description that has the same child at the same place, or with the same
    key, changes this one and makes no other.
    """

    __slots__ = ("element", "_given", "parent", "children", "inherited", "own", "shows", "rules", "depends", "state",
                 "handle", "settings", "place", "_tree", "_origin", "_offset", "_sizes", "_scope", "_matched",
                 "_styled", "_context", "_altered", "_clean", "_kept", "_kept_under", "_part", "_past",
                 "_located", "_released", "_changing", "_leaving", "_pinned", "__weakref__")

    def __init__(self, tree: "Tree", element: Element, parent: "Placed | None"):
        #: The description this was last given, or an earlier one that equals
        #: it in all it holds.
        self.element = element
        # The description last given that equals ``element`` in all it
        # holds, while what is mounted here is what both describe; else
        # ``None``. Given again, it is known without being compared. It is
        # let go when another is given, or when anything here is described
        # or stated otherwise. Each part of a tree keeps its own two, given
        # when it was last gone into and when it was last passed over, so
        # parts one in another may keep elements of as many descriptions.
        self._given: Element | None = None
        self.parent = parent
        self.children: list[Placed] = []
        self._offset = (0.0, 0.0)
        #: The type and ink in force here: what the element and the rules
        #: that match it state, over what the element it is in has, every
        #: length in units.
        self.inherited: dict = {}
        #: The element's own paint declarations over those of the rules
        #: that match it, every length in units. It is the very dict the
        #: element holds when no rule matches and it states no em or rem,
        #: so it is read and never written, as :attr:`inherited`, which the
        #: elements in it share, and :attr:`shows` are: :meth:`set` is how
        #: a declaration is changed.
        self.own: dict = element._own
        #: What the element shows, ``element.content``, with every length
        #: its spans state in units. It is ``element.content`` itself when
        #: no span in it states an em or a rem.
        self.shows = element.content
        #: The rules of the sheets in force that match the element, weakest
        #: first: where what it was not given itself came from.
        self.rules: tuple = ()
        #: What the element's kind last said its content's size depends on.
        self.depends: object = None
        #: The kind's own workings for this element, emptied when
        #: :attr:`depends` changes.
        self.state: dict = {}
        #: The layout's own: whatever it keeps for this element.
        self.handle = None
        #: The element's layout settings, over those of the rules that
        #: match it, as the tree's layout read them: an object of the
        #: layout's ``Settings`` class. The box layout's hold every length
        #: in px.
        self.settings = None
        #: Where the layout last put the element, from the corner of the
        #: box it is in. A sketch reads :attr:`bounds`, which is this on
        #: the surface and is brought up to date first.
        self.place = Place()
        self._tree = tree
        self._origin = (0.0, 0.0)
        # The sizes of the element's own type and of the root's when the
        # layout last read its settings: what an em and a rem were times.
        self._sizes: tuple[float, float] | None = None
        # The sheets in force here, what the element matched in them, and
        # the element as the rules that match it state it, when the tree
        # last stated it.
        self._scope: sheets.Scope | None = None
        self._matched: sheets.Matched | None = None
        self._styled: Element | None = None
        # What the element it is in passed down when it was last stated:
        # the type and ink in force there, the sheets in force there, and
        # the size a rem was times. ``None`` until it is first stated.
        self._context: tuple | None = None
        # Whether an element in it was stated anew by ``set`` since it was
        # last described, so that what is mounted inside it is not what its
        # element describes.
        self._altered = False
        # Whether what it and everything in it record is what they recorded
        # when last painted, and when it is, the recording kept of them, if
        # any, and the drawing settings it was recorded under: ``None``
        # until it is first painted, and ``()`` once it is painted and no
        # recording is kept.
        self._clean = False
        self._kept: _native.Picture | None = None
        self._kept_under: tuple | None = None
        # What a texture of the recording kept is, once a live paint asked,
        # or a mark that the recording was not painted since it was made.
        self._part = None
        # How the textures of its recordings fared.
        self._past = None
        # The place it had when the tree last worked out where it stands.
        self._located: Place | None = None
        # Whether the tree let it go, so that layout no longer places it.
        self._released = False
        # What of it is changing over time, once it states that anything does.
        self._changing: Changing | None = None
        # Whether no description holds it any longer and it is on its way
        # to its ``ending_style``; and where it stood, as settings, when
        # that takes it out of the flow.
        self._leaving = False
        self._pinned: dict = {}

    @property
    def key(self):
        return self.element.key

    @property
    def leaving(self) -> bool:
        """Whether no description holds the element any longer, and it is still changing to its ``ending_style``."""
        return self._leaving

    @property
    def offset(self) -> tuple[float, float]:
        """How far, across and down, the element and everything in it is painted from where layout put it.

        It lasts until a description is rendered again.
        """
        return self._offset

    @offset.setter
    def offset(self, moved: tuple[float, float]) -> None:
        if self._released:
            _refuse_released("offset")
        if not clean.same(moved, self._offset):
            clean.moved(self)
        self._offset = moved
        self._tree._offsets.add(self)

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        """``(x, y, width, height)`` of the element's box, border included, on the surface."""
        if self._released:
            _refuse_released("bounds")
        self._tree.lay_out()
        return (self._origin[0], self._origin[1], self.place.width, self.place.height)

    @property
    def padding(self) -> tuple[float, float, float, float]:
        """The padding layout resolved, as ``(top, right, bottom, left)``."""
        if self._released:
            _refuse_released("padding")
        self._tree.lay_out()
        return self.place.padding

    @property
    def border(self) -> tuple[float, float, float, float]:
        """The border widths layout resolved, as ``(top, right, bottom, left)``."""
        if self._released:
            _refuse_released("border")
        self._tree.lay_out()
        return self.place.border

    @property
    def inner(self) -> tuple[float, float, float, float]:
        """``(x, y, width, height)`` of the room inside the border and padding, from the box's own corner.

        This is the rectangle a kind paints its content in.
        """
        if self._released:
            _refuse_released("inner")
        _, _, width, height = self.bounds
        (pad_top, pad_right, pad_bottom, pad_left), (top, right, bottom, left) = self.place.padding, self.place.border
        return (left + pad_left, top + pad_top,
                max(0.0, width - left - pad_left - right - pad_right),
                max(0.0, height - top - pad_top - bottom - pad_bottom))

    @property
    def outline(self) -> _native.Path:
        """The element's outline as a path, from its box's own top left corner.

        It is the shape the element declares, in its box, or with none the
        box with its corners rounded. The element's fill, border and
        shadows follow it, and what the element holds is cut to it where
        the element cuts off what runs over.
        """
        if self._released:
            _refuse_released("outline")
        return outlines.of(self)

    @property
    def content(self) -> tuple[float, float, float, float]:
        """``(x, y, width, height)`` of the room inside the border and padding, on the surface."""
        if self._released:
            _refuse_released("content")
        x, y, width, height = self.inner
        return (self._origin[0] + x, self._origin[1] + y, width, height)

    @property
    def transform(self) -> Transform:
        """How the element is painted from where layout put it: what its transform declarations come to.

        It maps a point of the element's box, from the box's own top left
        corner, to where that point is painted. The identity for an
        element that states none.
        """
        if self._released:
            _refuse_released("transform")
        _, _, width, height = self.bounds
        moved = transforming.matrix(self.own, width, height, self.place.x, self.place.y)
        return IDENTITY if moved is None else moved

    @property
    def ink(self):
        """What the element's text is painted in: its own ink, or that of the element it is in."""
        return self.inherited["ink"]

    @property
    def text(self) -> typesetting.Layout | None:
        """A text element's text as it is set in the room layout gave it: its lines and every glyph."""
        if self._released:
            _refuse_released("text")
        return self._tree._text_of(self)

    def set(self, *, content=None, **declared) -> None:
        """States declarations of this element anew where it is mounted, with no new description.

        The element keeps its children and its place; ``None`` takes a
        declaration back, and ``content`` replaces what the element shows,
        such as a text's string. This is how what was described once is
        changed afterwards. What the element holds is stated again only
        where what the element passes down to it changed, and nothing else
        in the tree is visited. A later description given to the tree
        brings the element back to what that description says.
        """
        if self._released:
            _refuse_released("set")
        self._tree._refuse_while_busy("placed.set")
        self._tree._restate(self, self.element.restated(content=content, **declared))

    def paint_own(self, graphics: Graphics) -> None:
        """Paints the element's box and what it shows, with the box's top left corner at the origin.

        This is what an element with no ``paint`` of its own is painted
        by, so a ``paint`` function calls it to add to the usual painting
        and leaves it out to replace it.
        """
        self._tree._paint_own(self, graphics)

    def __repr__(self) -> str:
        return f"<placed {self.element!r}>"


class Tree:
    """A surface ``width`` by ``height`` that a description is mounted on, laid out in and painted from.

    ``layout`` is what places the elements, a
    :class:`~sigil.elements.Layout`; with none it is a
    :class:`~sigil.elements.BoxLayout`, CSS's boxes. ``declared`` are
    declarations of the surface itself, which is a box holding the
    described elements: its ``fill``, the ``ink`` and type everything is
    set in unless it says otherwise, and whatever settings the layout
    takes, such as a box layout's ``padding``. Its size is the tree's,
    and the ``size`` of its type is what a length in rems is times.
    ``sheet`` among them is a :class:`~sigil.elements.Sheet`, or rules
    and sheets, that applies to everything described; ``:root`` in it is
    the surface, whose own declarations are these, so they win over it.
    """

    def __init__(self, width: float, height: float, *, layout: Layout | None = None, **declared):
        self.width = float(width)
        self.height = float(height)
        self.layout = BoxLayout() if layout is None else layout
        taken = sorted(style.TAKEN & self.layout.settings().keys())
        if taken:
            raise TypeError(f"{type(self.layout).__name__} names a setting {', '.join(taken)}, which every element "
                            f"already declares for its painting or its text or is given itself, so nothing stated by "
                            f"that name would reach the layout: the setting needs another name")
        # Refused here, where they were written, if the layout does not take them.
        surface = box(**declared)
        matched = (sheets.UNMATCHED if surface.sheet is None
                   else sheets.Scope(None, surface.sheet, None).matched(surface.kind, surface.classes, True))
        styled = matched.styled(surface)._bound(ROOT["variables"])
        *_, self._size, _ = _resolved(styled, ROOT, None)
        _read(self.layout, surface, styled, matched, (self._size, self._size))
        # The sheet as read, so every description is given the same one.
        self._declared = declared if surface.sheet is None else {**declared, "sheet": surface.sheet}
        # The size of the root's type: what a rem is times. The root is
        # described with the same declarations every time, so a render
        # starts from this, and only restating the root changes it.
        self._rem = self._size
        self._root: Placed | None = None
        self._mounted: dict[int, Placed] = {}
        # The first element with each key, in the tree's order, or ``None``
        # when something was mounted, let go or reordered since it was made.
        self._by_key: dict | None = None
        # The time last told, in seconds, or ``None`` before the first.
        self._time: float | None = None
        # The elements with something held or changing, or leaving; and
        # whether one of them waits for the time to begin.
        self._moving: dict[Placed, None] = {}
        self._waiting = False
        # Whether an element's change is being passed down to what is in it.
        self._following = False
        # The elements whose offset was set since the last render.
        self._offsets: set[Placed] = set()
        # The elements mounted since the layout last arranged, which are
        # worked out on the surface whatever it answers.
        self._unlocated: dict[Placed, None] = {}
        # The elements of a measured kind that says they are volatile, whose
        # content may be another size with nothing about them changed.
        self._watched: set[Placed] = set()
        # Whether an element was stated whose ``ending_style`` takes it out of
        # the flow, which stands then where it was last laid out.
        self._pins = False
        # Whether something the layout reads changed since it last arranged.
        self._stale = True
        self._counts = Counts()
        # The picture last answered, the size of the surface it was painted
        # at and the parts it shows from textures by name, while the surface
        # itself is clean; else ``None``.
        self._painted: tuple | None = None
        # What one live paint leaves the next.
        self._run = textures.Run()
        # The paint under way that shows parts from textures, if any.
        self._showing: textures.Showing | None = None
        # The tree of its own an element is measured on, once one was asked for.
        self._measuring: Tree | None = None
        # How deep painting is in recordings it makes to keep: one made
        # inside another keeps nothing of its own.
        self._keeping = 0
        # What the tree is in the middle of, a key of ``_INSIDE``, while it
        # renders, lays out or paints; else ``None``.
        self._busy: str | None = None

    @property
    def counts(self) -> Counts:
        """The work the tree did since it was made, as a :class:`~sigil.elements.Counts`.

        Each count only goes up: read them before and after, and the
        difference is the work done in between.
        """
        return dataclasses.replace(self._counts)

    def resize(self, width: float, height: float) -> None:
        width, height = float(width), float(height)
        if (width, height) != (self.width, self.height):
            self.width, self.height = width, height
            self._stale = True

    # -- description to what is mounted ------------------------------------------

    def render(self, description) -> None:
        """Makes what is mounted match a description, changing only what differs.

        An element equal to the one mounted where it falls, under the same
        type, ink, sheets and rem as before, is passed over with
        everything in it, and one equal in all but what it holds is not
        stated again. Every offset set since the last render is set back.

        An element of a measured kind that says it is volatile, such as an
        image of a maker, is asked what the size of its content depends on
        at every render, stated or not, and at every paint.

        A render that raises, whatever raised (the description, the
        layout, a kind), leaves nothing mounted: the next description
        starts the tree afresh. A render asked for from inside the tree's
        own render, layout or painting is refused and changes nothing.
        """
        self._refuse_while_busy("Tree.render")
        if self._pins and self._stale:
            # What this description leaves out may be left standing where it is now.
            with suppress(Exception):
                self.lay_out()
        self._busy = "rendering"
        try:
            surface = box(description, **self._declared)
            self._rem = self._size
            self._root = self._reconcile(None, [] if self._root is None else [self._root], [surface],
                                         (ROOT, None, self._rem), 0)[0]
            self._watch()
            for placed in self._offsets:
                if not clean.same(placed._offset, (0.0, 0.0)):
                    clean.moved(placed)
                    placed._offset = (0.0, 0.0)
            self._offsets.clear()
        except BaseException as error:
            # Part of the description may be mounted and part not, and no
            # description stands for that, so everything is let go.
            self._let_go(error)
            raise
        finally:
            self._busy = None

    def _let_go(self, error: BaseException) -> None:
        """Lets go of everything mounted and everything the tree keeps of it, telling the layout of each.

        Each element is let go after everything in it. What the layout
        raises as it lets one go does not stop the rest, and is noted on
        ``error``, the reason they are let go.
        """
        mounted = self._mounted
        self._mounted, self._root, self._by_key, self._offsets, self._stale = {}, None, None, set(), True
        self._unlocated, self._watched, self._painted, self._moving = {}, set(), None, {}
        # An element is mounted after the element it is in, so the latest mounted is let go first.
        for placed in reversed(mounted.values()):
            placed._clean, placed._released = False, True
            placed._kept = placed._part = placed._past = None
            try:
                self.layout.released(placed)
            except BaseException as problem:
                error.add_note(f"letting go of {placed!r}, the layout raised {problem!r}")
            placed.parent = None

    def _refuse_while_busy(self, called: str) -> None:
        """Refuses a call that changes what is mounted while the tree renders, lays out or paints."""
        if self._busy is not None:
            raise RuntimeError(f"'{called}' is called from inside {_INSIDE[self._busy]}: a tree is described "
                               f"between its renders, lay-outs and paints, never inside one")

    def _reconcile(self, parent: Placed | None, old: list[Placed], new: list[Element], context: tuple,
                   level: int) -> list[Placed]:
        """Pairs a list of described children with what is mounted, under what ``parent`` passes down.

        ``context`` is what it passes down: the type and ink in force in
        ``parent``, the sheets in force there, and the size a rem is times.
        Only what changed is stated. Each child is brought up to its
        description here and what it holds by :meth:`_describe_children`,
        two calls a level, so that a tree is described as deep as the
        interpreter's recursion allows. ``level`` is how many elements the
        children are in.

        An element no longer described that states an ``ending_style``
        stays among its siblings until it has changed to it. One with a
        key that is described again before then is the same element, and
        turns back from where it is; one without is not looked for.
        """
        # Comparing an element with all it holds goes through what is in it,
        # and where it differs each of those is compared in turn. Below the
        # first levels only those at a level that is a power of two are
        # compared so, and the ones between are gone into, so what lies deep
        # is not compared once for every element it is in.
        whole = level < 5 or not level & (level - 1)
        before_these = old
        if self._moving and any(placed._leaving for placed in old):
            old = ([placed for placed in old if not placed._leaving]
                   + [placed for placed in old if placed._leaving and placed.key is not None])
        was, left = pair(old, new, lambda placed: _identity(placed.element), _identity)
        for placed in left:
            if not (placed._leaving or self._leave(placed)):
                self._release(placed)
        result = []
        for element, placed in zip(new, was):
            if placed is None:
                placed = Placed(self, element, parent)
                self._mounted[id(placed)] = placed
                self._unlocated[placed] = None
                self.layout.mounted(placed)
                self._state(placed, None, element, context)
            else:
                before = placed.element
                if placed._leaving:
                    placed._leaving, placed._pinned, placed.element, self._by_key = False, {}, element, None
                    self._state(placed, before, element, context)
                elif not _unchanged(placed._context, context):
                    placed.element = element
                    self._state(placed, before, element, context)
                elif not placed._altered and _described_as(placed, element, whole or not element.children):
                    result.append(placed)
                    continue
                elif before._alike(element):
                    # Nothing it states changed and nothing that reaches it
                    # did, so it is not stated. The equal element is its
                    # description now, and what it held of the one before as
                    # that one wrote it, it holds of this one.
                    placed.element = element
                    if placed.own is before._own:
                        placed.own = element._own
                    elif before._asked != element._asked:
                        # Its paint is its own over a rule's, or in units or on
                        # its way, and holds what the one before showed.
                        self._state(placed, before, element, context)
                    if placed.shows is before.content:
                        placed.shows = element.content
                    if placed._styled is before:
                        placed._styled = element
                else:
                    placed.element = element
                    self._state(placed, before, element, context)
            self._describe_children(placed, element, level)
            result.append(placed)
        if self._moving and any(placed._leaving for placed in before_these):
            return self._with_leaving(before_these, result, context)
        return result

    def _with_leaving(self, before: list[Placed], described: list[Placed], context: tuple) -> list[Placed]:
        """The described elements with those leaving among them, each after the sibling it stood after ``before``."""
        places = {placed: index for index, placed in enumerate(described)}
        after: dict[int, list[Placed]] = {}
        place = -1
        for placed in before:
            if placed._leaving:
                after.setdefault(place, []).append(placed)
                if not _unchanged(placed._context, context):
                    self._state(placed, placed.element, placed.element, context)
                    self._state_inside(placed)
            else:
                place = places.get(placed, place)
        result = after.get(-1, [])
        for index, placed in enumerate(described):
            result.append(placed)
            result.extend(after.get(index, ()))
        return result

    def _leave(self, placed: Placed) -> bool:
        """Has an element no longer described change to its ``ending_style``; ``False`` when nothing of it would."""
        ending = placed._styled._own.get("ending_style")
        if ending is None:
            return False
        placed._leaving = True
        if ending.get("position") in ("absolute", "fixed"):
            placed._pinned = _pinned(placed, ending, self.layout.settings())
        self._state(placed, placed.element, placed.element, placed._context)
        self._by_key = None
        return placed._changing is not None and placed._changing.under_way

    def _restate(self, placed: Placed, element: Element) -> None:
        """States one mounted element anew, leaving what it holds mounted as it is.

        What is in it is not described again, so a change made to one of
        them earlier stands; each is stated again only where the type,
        ink, sheets or rem that reach it changed.
        """
        context = self._context_of(placed.parent)
        # Styled, resolved and read before anything changes, so a refusal leaves the element as it was.
        styling = self._styling(placed, element)
        resolution = self._resolution(placed, styling[2], context[0])
        settings = _read(self.layout, element, styling[2], styling[1], resolution[3:])
        before, placed.element = placed.element, element
        rem = self._rem
        try:
            self._state(placed, before, element, context, styling, resolution, settings)
            if placed.parent is None:
                self._rem = placed.inherited["size"]
            self._state_inside(placed)
        except BaseException:
            # A rule of the element's new sheet may be refused by an element
            # in it, found only when that one is stated: the element and
            # everything in it are stated back as they were, so a refusal
            # leaves them all as they were.
            placed.element, self._rem = before, rem
            self._state(placed, element, before, context)
            self._state_inside(placed)
            self._stale = True
            raise
        # What is mounted in the elements it is in is no longer what their descriptions say.
        placed._given = None
        above = placed.parent
        while above is not None and not above._altered:
            above._altered, above._given = True, None
            above = above.parent

    def _state_inside(self, placed: Placed) -> None:
        """States again, as each is described, what an element holds where what reaches it changed, and nothing else."""
        context = self._context_of(placed)
        for inside in placed.children:
            if not _unchanged(inside._context, context):
                self._state(inside, inside.element, inside.element, context)
                self._state_inside(inside)

    def _context_of(self, placed: Placed | None) -> tuple:
        """What an element passes down to the elements in it; for ``None``, what the root is stated under."""
        if placed is None:
            return (ROOT, None, self._rem)
        return (placed.inherited, placed._scope, self._rem)

    def _describe_children(self, placed: Placed, element: Element, level: int) -> None:
        """Brings what a placed element holds up to its description, under what the element passes down."""
        placed._altered = False
        given, placed._given = placed._given, None
        if given is not None:
            # What was last given equals what is mounted, so what it held was given to each of those in it.
            for inside, held in zip((inside for inside in placed.children if not inside._leaving), given.children):
                inside._given = held
        if not element.children and not placed.children:
            return
        children = self._reconcile(placed, placed.children, element.children, self._context_of(placed), level + 1)
        # Placed elements compare by identity, so this says whether any child is another or in another place.
        changed = children != placed.children
        placed.children = children
        if changed:
            clean.unclean(placed)
            # Whatever is mounted or let go changes the children of the
            # element it is in, so this is where the layout and the key
            # index learn of it.
            self.layout.ordered(placed)
            self._by_key, self._stale = None, True

    def _styling(self, placed: Placed, element: Element) -> tuple:
        """The sheets in force at an element, the rules that match it, and it as they and it state it, every variable bound.

        Where no sheet is in force the element is answered as it is. What
        the element matched when it was last stated it matches again while
        the sheets in force, its kind, its classes and whether it holds a
        sheet are the same, so it is not looked up again.
        """
        outer = None if placed.parent is None else placed.parent._scope
        if element.sheet is None:
            if outer is None:
                return None, sheets.UNMATCHED, self._ending(placed, element)
            scope = outer
        else:
            scope = sheets.within(outer, element.sheet, placed, placed._scope)
        matched, styled = placed._matched, placed._styled
        if not (matched is not None and placed._scope is scope and styled.kind is element.kind
                and (styled.sheet is None) is (element.sheet is None)
                and (styled.classes is element.classes or styled.classes == element.classes)):
            matched = scope.matched(element.kind, element.classes, element.sheet is not None)
        return scope, matched, self._ending(placed, matched.styled(element))

    def _ending(self, placed: Placed, styled: Element) -> Element:
        """An element as it states itself, with its ``ending_style`` over that while it is leaving, each variable bound."""
        if placed._leaving:
            styled = styled._overlaid({**placed._pinned, **styled._own.get("ending_style", {})})
        return styled._bound(self._context_of(placed.parent)[0]["variables"]) if styled._varies else styled

    def _resolution(self, placed: Placed, element: Element, inherited: dict) -> tuple:
        """An element's type, own paint and content as the tree places them, every length in units, and its sizes.

        ``element`` is the element as the rules that match it and its own
        keywords state it. ``inherited`` is the type of the element it is in. An element that
        states no em or rem is answered with its own declarations, and only
        the type it states is merged. The last two answered are the size
        of its own type and of the root's, which an em and a rem in its
        layout settings are times.
        """
        if not element._unresolved:
            typed = _typed(inherited, element._inherited)
            size = typed["size"]
            return (typed, element._own, element.content, size, size if placed.parent is None else self._rem)
        return _resolved(element, inherited, None if placed.parent is None else self._rem)

    def _state(self, placed: Placed, before: Element | None, element: Element, context: tuple,
               styling: tuple | None = None, resolution: tuple | None = None, settings=None) -> None:
        """Brings a placed element's own layout, type, paint and measured content up to a description.

        ``context`` is what the element it is in passes down. The rules
        that match the element come first, then type, so the element's
        layout settings and its own paint are read with its em and rem in
        units. The layout reads the settings again when they, with the
        rules', or the kind change, or when an em or a rem in them is
        times a size that changed. Type equal to what the element passed
        down before is passed down as the same dict, so what is in it
        finds what reaches it unchanged.
        """
        self._counts.stated += 1
        held = (placed.own, placed.inherited, placed.shows, placed.settings)
        inherited = context[0]
        scope, matched, styled = self._styling(placed, element) if styling is None else styling
        typed, own, content, *sizes = self._resolution(placed, styled, inherited) if resolution is None else resolution
        sizes = tuple(sizes)
        previous, changing = placed._styled, placed._changing
        # What an em and a rem were times when the settings kept were read: on the way to another
        # size, those kept are read at the one it is going to.
        read_at = placed._sizes if changing is None else (changing.target.inherited["size"], placed._sizes[1])
        if settings is None:
            if (previous is None or previous.kind is not element.kind
                    or not clean.same(previous._settings, styled._settings)
                    or (sizes != read_at and _relative(styled))):
                settings = _read(self.layout, element, styled, matched, sizes)
            else:
                settings = placed.settings if changing is None else changing.target.settings
        if changing is not None or not transitions.NAMES.isdisjoint(own):
            typed, own, settings = self._changed(placed, before, element, styled, matched, inherited, sizes,
                                                 Values(typed, own, settings))
            if typed["size"] != sizes[0]:
                sizes = (typed["size"], sizes[1])
                content = spans.resolved(styled.content, *sizes)
        placed.settings = settings
        placed._sizes = sizes
        placed._scope, placed._matched, placed._styled, placed.rules = scope, matched, styled, matched.rules
        placed._context = context
        self._take(placed, before, typed, own, content, held)

    def _take(self, placed: Placed, before: Element | None, typed: dict, own: dict, content, held: tuple) -> None:
        """Has a placed element show these, its settings being set, and tells the layout and what is kept of it.

        ``held`` is what it held before: its own paint, its type, what it
        shows and its settings. The layout is told once the element holds
        all it was stated with, so what it reads of it then is what is in
        force.
        """
        if typed is not placed.inherited and typed is not placed._context[0] and _equal(typed, placed.inherited):
            typed = placed.inherited
        placed.inherited, placed.own, placed.shows = typed, own, content
        if self.layout.stated(placed, before) is not False or own is not held[0] and _reshaped(placed, held[0]):
            self._stale = True
        kind = placed.element.kind
        if kind.measured:
            self._measured(placed, before is None)
            if kind.volatile(placed):
                self._watched.add(placed)
            else:
                self._watched.discard(placed)
        if before is not None:
            clean.restated(placed, before, *held)

    # -- what changes over time ----------------------------------------------------

    def _changed(self, placed: Placed, before: Element | None, element: Element, styled: Element,
                 matched: sheets.Matched, inherited: dict, sizes: tuple, target: Values) -> Values:
        """What an element that states ``target``, and how it changes, shows until the tree is next told the time."""
        plan = self._checked(target.own, element.kind)
        self._pins = self._pins or styled._own.get("ending_style", {}).get("position") in ("absolute", "fixed")
        changing = placed._changing
        if changing is None:
            changing = placed._changing = Changing()
        shown = None
        if before is not None:
            shown = Values(placed.inherited, placed.own, placed.settings)
        else:
            for name in ("ending_style", "starting_style"):
                # Read as it is mounted, so one that cannot be is refused where it was written.
                if name in styled._own:
                    over = styled._overlaid(styled._own[name])
                    self._checked(over._own, element.kind)
                    typed, own, _, *_ = self._resolution(placed, over, inherited)
                    settings = (target.settings if over._settings == styled._settings
                                else _read(self.layout, element, over, matched, sizes))
                    shown = Values(typed, own, settings) if name == "starting_style" else None
        shown = self._at_size(changing.state(plan, target, shown, self._following, placed._pinned), target, styled)
        if changing.under_way:
            self._moving[placed] = None
            self._waiting = self._waiting or not self._following
        elif not placed._leaving:
            self._moving.pop(placed, None)
        return shown

    def _checked(self, own: dict, kind) -> transitions.Plan | None:
        """How the declarations beside ``own`` change, naming only what an element of ``kind`` may declare."""
        plan = transitions.plan(own)
        if plan is not None:
            transitions.check(plan, kind.declares | INHERITED | self.layout.settings().keys(), kind.name)
        return plan

    def _at_size(self, shown: Values, target: Values, styled: Element) -> Values:
        """What an element shows, with the ems it states times the size its type has come to on the way to ``target``'s."""
        size = shown.inherited["size"]
        if size == target.inherited["size"] or not (styled._unresolved or _relative(styled)):
            return shown
        # What it comes to under the type in force has every one it states but those times its size.
        stated = style.resolved({name: value for name, value in styled._inherited.items() if name not in ("size", "ink")},
                                size, self._rem)
        resized = Values({**target.inherited, **stated}, style.resolved(styled._own, size, self._rem),
                         self.layout.read(styled, size, self._rem))
        return resized.replaced({name: shown.get(name) for name in shown.differing(target)})

    def update(self, seconds: float) -> None:
        """Shows the transitions under way as they are at ``seconds``, and begins those stated since the last time.

        A sketch's frame does this with its own time as it paints the
        tree, so a sketch calls it only to ask where something stands
        before then, or to paint a tree itself. What a description changes
        begins to change at the next time told, and shows what it changes
        from until then. The time need not move forward evenly.
        """
        self._refuse_while_busy("Tree.update")
        self._advance(float(seconds))

    def _advance(self, now: float | None) -> None:
        """Has everything under way show what it does ``now``, each element after those it is in."""
        if self._moving and (self._waiting or now != self._time):
            self._waiting = False
            for placed in sorted(self._moving, key=depth):
                if placed in self._moving:
                    self._advanced(placed, now)
        self._time = now

    def _advanced(self, placed: Placed, now: float | None) -> None:
        changing = placed._changing
        held = (placed.own, placed.inherited, placed.shows, placed.settings)
        typed, own, placed.settings = self._at_size(changing.at(now), changing.target, placed._styled)
        content = placed.shows
        if placed._styled._unresolved and typed["size"] != placed._sizes[0]:
            content = spans.resolved(placed._styled.content, typed["size"], self._rem)
        placed._sizes = (typed["size"], placed._sizes[1])
        self._take(placed, placed.element, typed, own, content, held)
        if placed.inherited is not held[1]:
            self._following = True
            try:
                self._state_inside(placed)
            finally:
                self._following = False
        if not changing.under_way:
            del self._moving[placed]
            if placed._leaving:
                self._take_out(placed)

    def _take_out(self, placed: Placed) -> None:
        """Lets go of an element that has left."""
        parent = placed.parent
        parent.children = [child for child in parent.children if child is not placed]
        self._release(placed)
        clean.unclean(parent)
        self.layout.ordered(parent)
        self._by_key, self._stale = None, True

    def _watch(self) -> None:
        """Asks again what the content of each element whose kind says it is volatile depends on."""
        for placed in self._watched:
            self._measured(placed, False)

    def _measured(self, placed: Placed, mounted: bool) -> None:
        """Asks a measured element's kind what its content's size depends on, and has it measured anew if that changed."""
        depends = placed.element.kind.depends(placed)
        if mounted or not (depends is placed.depends or clean.same(depends, placed.depends)):
            placed.depends, placed.state = depends, {}
            self.layout.remeasure(placed)
            self._stale = True

    def _release(self, placed: Placed) -> None:
        for child in placed.children:
            self._release(child)
        self._mounted.pop(id(placed), None)
        self._watched.discard(placed)
        self._moving.pop(placed, None)
        self._unlocated.pop(placed, None)
        self._offsets.discard(placed)
        placed._clean, placed._released, placed._leaving = False, True, False
        placed._kept = placed._part = placed._past = None
        self.layout.released(placed)
        placed.parent = None

    def _walk(self, placed: Placed) -> Iterator[Placed]:
        """An element and everything described in it, those leaving passed over."""
        yield placed
        for child in placed.children:
            if not child._leaving:
                yield from self._walk(child)

    # -- what is mounted to places -------------------------------------------

    def lay_out(self) -> None:
        """Gives every element its rectangle, if something the layout reads changed since they were last given.

        That is an element mounted, let go or stated anew in a way its
        layout says may move something, children reordered, content to be
        measured anew, or the surface resized. Where elements stand on the
        surface is worked out again for those the layout answers it placed
        otherwise, for those mounted since it last arranged, and for what
        is in them; or for every element when the layout does not say. An
        arrange that raises, or that gives or answers what is no place and
        no placed element, is asked again by the next question.
        """
        if not self._stale or self._root is None:
            return
        self._counts.arranged += 1
        # Done while it arranges, so a question asked from inside the layout is not an arrange of its own.
        self._stale = False
        busy, self._busy = self._busy, "laying out"
        try:
            changed = self.layout.arrange(self._root, self.width, self.height)
            if type(self.layout) is not BoxLayout:
                # The boxes are laid out in finite numbers, and are not looked through for others.
                changed = self._placings(changed)
            if changed is None:
                self._locate(self._root, 0.0, 0.0)
            else:
                # An element mounted since is worked out whether answered or not: it had no place to differ from.
                self._relocate([*changed, *self._unlocated])
        except BaseException:
            # Some may have been given their places and never been worked out there. The layout need not answer
            # those again, so every element is worked out once it has arranged them.
            self._stale, self._unlocated = True, dict.fromkeys(self._mounted.values())
            raise
        finally:
            self._busy = busy
        self._unlocated = {}

    def _placings(self, changed) -> list | None:
        """What an arrange answered, refused where it holds what is no placed element or one whose place is none."""
        if changed is None:
            placings = answered = None
        else:
            try:
                answered = list(changed)
            except TypeError:
                answered = [changed]
            for placed in answered:
                if placed.__class__ is not Placed:
                    raise TypeError(f"{type(self.layout).__name__}.arrange answers the placed elements it gave another "
                                    f"place, or None where any may have one, and {placed!r} is not a placed element")
            placings = [*answered, *self._unlocated]
        for placed in self._mounted.values() if placings is None else placings:
            # One worked out where it stands was looked at then.
            if placed.place is None or placed.place is not placed._located:
                _refuse_no_place(self.layout, placed)
        return answered

    def _locate(self, placed: Placed, left: float, top: float) -> None:
        """Works out where each place is on the surface, from where it is in the box it is in."""
        place = placed.place
        before = placed._located
        if before is not place:
            placed._located = place
            clean.located(placed, before)
        placed._origin = (left + place.x, top + place.y)
        for child in placed.children:
            self._locate(child, *placed._origin)

    def _relocate(self, changed) -> None:
        """Works out where the elements a layout placed otherwise stand on the surface, and what is in them.

        An element is worked out after the elements it is in, so each
        starts from where the one it is in stands now; what an element
        holds moves with it only when it stands elsewhere on the surface.
        """
        for placed in sorted({id(placed): placed for placed in changed}.values(), key=depth):
            if id(placed) not in self._mounted:
                continue
            place, before = placed.place, placed._located
            if before is not place:
                placed._located = place
                clean.located(placed, before)
            left, top = (0.0, 0.0) if placed.parent is None else placed.parent._origin
            origin = (left + place.x, top + place.y)
            if origin != placed._origin:
                placed._origin = origin
                for child in placed.children:
                    self._shift(child, *origin)

    def _shift(self, placed: Placed, left: float, top: float) -> None:
        """Works out where an element and what is in it stand on the surface, the one it is in standing at ``left``, ``top``."""
        place = placed.place
        placed._origin = (left + place.x, top + place.y)
        for child in placed.children:
            self._shift(child, *placed._origin)

    # -- places to a picture ---------------------------------------

    def _paint(self, painter) -> _native.Picture:
        return self._painting(painter, False)[0]

    def _paint_apart(self, painter) -> tuple[_native.Picture, dict]:
        """What is mounted as the surface of its own a painter shows in a frame painted live, and its parts.

        The parts the tree kept are shown from textures the device keeps,
        where :mod:`~sigil.elements.textures` says they may be: the
        picture shows each as a surface, by the name it has among the
        parts answered beside the picture.
        """
        return self._painting(painter, True)

    def _painting(self, painter, live: bool) -> tuple[_native.Picture, dict]:
        if self._busy == "painting":
            raise ValueError("a tree is shown inside itself, through the makers that show it: "
                             "a maker cannot be its own input")
        busy, self._busy = self._busy, "painting"
        try:
            return self._painted_now(painter, live)
        finally:
            self._busy = busy

    def _painted_now(self, painter, live: bool) -> tuple[_native.Picture, dict]:
        root = self._root
        if root is not None:
            self._advance(self._time if painter is None else painter.time)
            self._watch()
            self.lay_out()
            painted = self._painted
            # A picture that shows no part from a texture serves however it
            # is painted, and one that does while the device keeps them.
            if (painted is not None and root._clean and painted[1:3] == (self.width, self.height)
                    and (not painted[3] or live and self._run.follows(painter))):
                self._counts.kept += 1
                self._counts.textured += len(painted[3])
                if live:
                    self._run.shown(painter)
                return painted[0], painted[3]
            # The surface is recorded into the frame itself, never kept apart.
            clean.unclean(root)
        graphics = Graphics(self.width, self.height)
        showing = self._showing = self._run.paint(painter, self.width, self.height) if live else None
        try:
            if root is not None:
                painting.subtree(graphics, root)
        finally:
            self._showing = None
        picture = graphics._paint(painter)
        parts = {}
        if showing is not None:
            showing.finish(picture)
            parts = showing.parts
        kept = root is not None and root._clean
        self._painted = (picture, self.width, self.height, parts) if kept else None
        return picture, parts

    def paint(self) -> _native.Picture:
        """What is mounted as a picture, every element painted where it stands.

        While nothing the picture shows changed since the last, and the
        surface is the same size, it is the very picture answered before;
        otherwise what did not change is painted from recordings kept of
        it. So the picture is the tree's own and may be answered again: a
        sketch that draws onto it draws onto ``picture.copy()``. A
        composition an element shows is composed by the painter at work,
        which is the frame's while a frame is painted. With none at work
        the picture names it and nothing makes it: show the tree itself,
        in what ``draw`` returns or in another maker.
        """
        return self._paint(Painter.at_work())

    def picture(self, description=None) -> _native.Picture:
        """Renders a description if one is given, and paints what is mounted."""
        if description is not None:
            self.render(description)
        return self.paint()

    # -- asking where things are ---------------------------------------

    @property
    def root(self) -> Placed | None:
        """The surface itself as a placed element, whose children are what was described."""
        return self._root

    def find(self, key) -> Placed | None:
        """The element with a key, the first in the tree's order when several have it."""
        if self._by_key is None:
            self._by_key = {}
            if self._root is not None:
                for placed in self._walk(self._root):
                    if placed.key is not None:
                        self._by_key.setdefault(placed.key, placed)
        return self._by_key.get(key)

    def bounds(self, key) -> tuple[float, float, float, float] | None:
        """``(x, y, width, height)`` of the element with a key."""
        placed = self.find(key)
        return None if placed is None else placed.bounds

    def measure(self, element: Element, width: float | None = None) -> tuple[float, float]:
        """``(width, height)`` of the box an element would have on this surface, before it is described there.

        It is laid out by itself, in the type, ink and sheets the tree was
        made with, as the only child of a box ``width`` wide, or with none
        of one as wide as the element wants and no wider than the
        surface. What it changes to over time, it is measured as having
        come to. Nothing mounted is touched. Only a tree laid out in boxes
        measures: another layout places its elements by one another.
        """
        if type(self.layout) is not BoxLayout:
            raise TypeError(f"a tree measures an element under BoxLayout, not under {type(self.layout).__name__}, "
                            f"which gives an element its size where it places it")
        if self._measuring is None:
            self._measuring = Tree(self.width, self.height, **self._declared)
        alone = self._measuring
        alone.resize(self.width, self.height)
        # Out of the flow, so that what the surface states of its padding and its children says nothing of it, and
        # with everything a rule for every box may state taken back.
        alone.render(box(element, **{**_BARE, "position": "absolute", "left": 0, "top": 0, "width": width}))
        # With no time told, what changes is what it changes to.
        alone._advance(None)
        measured = alone._root.children[0].children
        if len(measured) != 1:
            raise TypeError(f"a tree measures one element, not {element!r}")
        return measured[0].bounds[2:]

    def hit(self, x: float, y: float) -> Placed | None:
        """The topmost element with a key whose box holds a point, as the elements are painted.

        An element is hit where its offset and its transform paint it, and
        what it holds is not hit outside the room inside the border of a box
        that cuts it off.
        """
        if self._root is None:
            return None
        self.lay_out()
        return self._hit(self._root, x, y)

    @staticmethod
    def _text_of(placed: Placed) -> typesetting.Layout | None:
        """What :attr:`Placed.text` answers: a text element's text as it is set, and ``None`` for any other element."""
        return TEXT.placed(placed)[0] if placed.element.kind is TEXT else None

    @staticmethod
    def _paint_own(placed: Placed, graphics: Graphics) -> None:
        """Paints what :meth:`Placed.paint_own` does, each usual step with the graphics as it was given."""
        for step in painting.USUAL:
            with graphics.state():
                step(graphics, placed)

    def _hit(self, placed: Placed, x: float, y: float) -> Placed | None:
        if placed._leaving or not painting.shown(placed):
            return None
        x, y = x - placed.offset[0], y - placed.offset[1]
        left, top = placed._origin
        moved = transforming.matrix(placed.own, placed.place.width, placed.place.height, placed.place.x, placed.place.y)
        if moved is not None:
            # The point is taken back through the transform, to where it
            # falls on the element as layout placed it.
            try:
                x, y = moved.inverse().apply(x - left, y - top)
            except ValueError:
                # A transform that flattens the element paints nothing of it.
                return None
            x, y = x + left, y + top
        width, height = placed.place.width, placed.place.height
        inside = left <= x < left + width and top <= y < top + height
        # What the element holds is hit only in the room inside its border,
        # in each direction it is cut off in.
        across, down = painting.clips(placed)
        if across or down:
            border_top, border_right, border_bottom, border_left = placed.place.border
            held = ((not across or left + border_left <= x < left + width - border_right)
                    and (not down or top + border_top <= y < top + height - border_bottom))
        else:
            held = True
        if held:
            children = placed.children
            if any(child.place.z for child in children):
                children = sorted(children, key=lambda child: child.place.z)
            for child in reversed(children):
                found = self._hit(child, x, y)
                if found is not None:
                    return found
        return placed if inside and placed.key is not None else None

    def __len__(self) -> int:
        """How many elements are mounted, the surface among them."""
        return len(self._mounted)


# Every setting of the box layout, taken back.
_BARE = dict.fromkeys(BoxLayout.settings())

# What a tree is in the middle of, and from where a call made there comes.
_INSIDE = {
    "rendering": "the tree's render (its layout's or a kind's methods)",
    "laying out": "the tree's layout (its layout's arrange or a kind's measure)",
    "painting": "the tree's painting (a paint step, a canvas's function or a kind's paint)",
}


def _pinned(placed: Placed, ending, taken) -> dict:
    """The settings that keep an element an ``ending_style`` takes out of the flow where it stands, as large as it is.

    They are those of the box layout that are among ``taken``, the names
    of the settings its own layout takes. Where a layout with other words
    puts an element on its way out is that layout's to say.
    """
    within = placed.parent
    if ending["position"] == "fixed":
        while within.parent is not None:
            within = within.parent
    while within.parent is not None and getattr(within.settings, "position", None) in (None, "static"):
        within = within.parent
    left, top = (one - other for one, other in zip(placed._origin, within._origin))
    top_edge, _, _, left_edge = within.place.border
    stands = {"left": left - left_edge, "top": top - top_edge, "width": placed.place.width,
              "height": placed.place.height, "box_sizing": "border-box",
              **{f"margin_{side}": 0.0 for side in SIDES}}
    return {name: value for name, value in stands.items() if name not in ending and name in taken}


def _reshaped(placed: Placed, own: dict) -> bool:
    """Whether the outline text runs round an element by is another than ``own``, its own paint before, gave it.

    It is the one way what an element paints says where others stand.
    """
    return (getattr(placed.settings, "shape_outside", None) is not None
            and not all(clean.same(own.get(name), placed.own.get(name)) for name in ("border_radius", "shape")))


def _refuse_no_place(layout: Layout, placed: Placed) -> None:
    """Refuses what ``layout`` gave an element for its place where that is not a :class:`Place` of finite numbers."""
    place, wrong = placed.place, TypeError
    if isinstance(place, Place):
        x, y, width, height, padding, border, z = place
        with suppress(TypeError):
            if len(padding) == len(border) == 4 and all(map(math.isfinite, (x, y, width, height, z, *padding, *border))):
                return
            wrong = ValueError
    raise wrong(f"{type(layout).__name__} gives {placed.element!r} the place {place!r}: a place is a Place of finite "
                f"numbers, such as Place(x, y, width, height)")


def _refuse_released(asked: str) -> None:
    """Refuses what is asked of an element its tree let go, which layout no longer places."""
    raise ValueError(f"'{asked}' is asked of an element no longer mounted: a later description left it out, "
                     f"or a render that raised let everything go")


def _read(layout: Layout, element: Element, styled: Element, matched: sheets.Matched, sizes: tuple):
    """An element's settings as ``layout`` reads them, with a refusal of what a rule states naming the rule.

    ``styled`` is ``element`` as the rules that match it and its own
    keywords state it, and is what the layout reads. When the layout
    refuses it, each rule's settings that nothing over it states are read
    alone, the strongest rule first, and the first refused is refused
    again naming the rule's selector.
    """
    try:
        return layout.read(styled, *sizes)
    except (TypeError, ValueError):
        for rule, decided in matched.deciding(element):
            if element.kind is TEXT:
                style.refuse_options(decided.keys() - layout.settings().keys(), f"in the rule '{rule.selector}'")
            try:
                layout.read(element._stated(decided, {}, {}, False), *sizes)
            except (TypeError, ValueError) as refused:
                raise type(refused)(f"in the rule '{rule.selector}': {refused}") from None
        raise


def _relative(element: Element) -> bool:
    """Whether an element's layout settings, or those its kind starts it from, hold an em or a rem."""
    return (any(lengths.unresolved(value) for value in element._settings.values())
            or any(lengths.unresolved(value) for value in element.kind.layout.values()))


def _resolved(element: Element, inherited: dict, rem: float | None) -> tuple:
    """An element's declarations with every em and rem in units, and the sizes an em and a rem are times.

    This is where the sizes an em and a rem are times are worked out, and
    where every em and rem but those of the layout settings becomes units.
    ``inherited`` is the type of the element it is in, already in units,
    and ``rem`` the size of the tree's root, or ``None`` for the root
    itself. Type comes first: ``size`` in ems is times the size of the
    element it is in, and in rems times the root's, which for the root's
    own ``size`` is ``ROOT``'s. Every other em is times the element's own
    size, so a ``letter_spacing``, a ``word_spacing`` or a ``text_shadow``
    in ems becomes units here and is inherited as units. The element's own
    paint and the spans of what it shows follow. The layout settings are
    the layout's to read, and it is handed the two sizes to read them with.

    Answers ``(type, own, content, size, rem)``: the type merged over
    ``inherited``, as ``placed.inherited`` holds it, then the size of the
    element's own type and of the root's.
    """
    stated = element._inherited
    around = inherited["size"]
    if "size" in stated:
        size = lengths.resolved(stated["size"], around, ROOT["size"] if rem is None else rem)
        stated = {**stated, "size": size}
    else:
        size = around
    if rem is None:
        rem = size
    stated = style.resolved(stated, size, rem)
    return (_typed(inherited, stated),
            style.resolved(element._own, size, rem),
            spans.resolved(element.content, size, rem),
            size, rem)


def _typed(inherited: dict, stated: dict) -> dict:
    """The type and ink in force at an element that states ``stated`` in one where ``inherited`` is: the same dict where it states none."""
    if not stated:
        return inherited
    typed = {**inherited, **stated}
    if stated.get("ink") == CURRENT:
        # As CSS has ``color: currentcolor``, the ink of the element it is in.
        typed["ink"] = inherited["ink"]
    return typed


def _unchanged(before: tuple | None, context: tuple) -> bool:
    """Whether what reaches an element is what reached it when it was last stated.

    The type and the sheets are the same objects, which a stated element
    keeps while they are equal, and the rem is equal.
    """
    return before is not None and before[0] is context[0] and before[1] is context[1] and before[2] == context[2]


def _described_as(placed: Placed, element: Element, whole: bool) -> bool:
    """Whether an element and everything in it is what is mounted here, so that nothing of it need be looked into.

    It is where it is the very element described or last given here, or
    equals it in all it holds, which is asked only when ``whole`` is true.
    One that cannot be compared is not, and is left to be compared a piece
    at a time.
    """
    given = placed._given
    if element is given or element is placed.element:
        return True
    if not whole:
        return False
    try:
        # What was last given shares most with what is given next: whatever a sketch keeps and hands over again.
        if element._whole != (placed.element if given is None else given)._whole:
            return False
    except Exception:
        return False
    placed._given = element
    return True


def _equal(one: dict, other: dict) -> bool:
    """Whether two dicts of type are equal; one whose values cannot be compared is not."""
    try:
        return bool(one == other)
    except Exception:
        return False


def _identity(element: Element) -> tuple[bool, object]:
    """Who a described child is: its kind and key, or its kind alone."""
    return (False, element.kind) if element.key is None else (True, (element.kind, element.key))
