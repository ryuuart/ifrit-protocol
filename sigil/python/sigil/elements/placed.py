"""Placed elements: what a tree keeps of each element it mounted, and what a kind, a layout and a paint step are given.

A :class:`Placed` is an element where it is mounted and a :class:`Place`
is where a layout put it. Both stand below the kinds, the layouts and the
steps of painting, so each of those names them for what it is handed.
"""

from __future__ import annotations

from typing import Any, Callable, Mapping, NamedTuple, Protocol

from sigil import _native
from sigil import text as typesetting
from sigil.draw import Graphics
from sigil.geometry import IDENTITY, Transform
from . import clean
from . import outline as outlines
from . import sheet as sheets
from . import transform as transforming
from .changing import Changing
from .following import Following

__all__ = ["Place", "Placed"]

_NO_EDGES = (0.0, 0.0, 0.0, 0.0)


class Place(NamedTuple):
    """Where a layout put an element: its box from the corner of the box it is in.

    ``padding`` and ``border`` are how far the element's content stands in
    from each side, as ``(top, right, bottom, left)``. A layout with no
    such notion leaves them zero. ``z`` is how near the element stands
    among the others in the same box: of two, the one with the greater
    ``z`` is painted over the other and is the one a point hits, and equal
    ones keep the tree's order. A layout that places in the plane leaves
    it zero.

    A place is a tuple with names: two are equal when every field is, and
    ``place._replace(z=1)`` is another with one field changed.
    """

    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    padding: tuple[float, float, float, float] = _NO_EDGES
    border: tuple[float, float, float, float] = _NO_EDGES
    z: float = 0.0


class _Element(Protocol):
    """What a placed element's description says: the :class:`~sigil.elements.Element`, as those below it read one."""

    @property
    def kind(self) -> Any: ...
    @property
    def children(self) -> tuple[_Element, ...]: ...
    @property
    def key(self) -> Any: ...
    @property
    def classes(self) -> frozenset[str]: ...
    @property
    def sheet(self) -> sheets.Sheet | None: ...
    @property
    def content(self) -> Any: ...
    @property
    def options(self) -> Mapping[str, Any]: ...
    @property
    def painters(self) -> tuple[Callable[..., object], ...] | None: ...
    @property
    def settings(self) -> dict[str, Any]: ...
    @property
    def own(self) -> dict[str, Any]: ...
    @property
    def inherited(self) -> dict[str, Any]: ...
    @property
    def declared(self) -> dict[str, Any]: ...
    def restated(self, *, content: Any = None, **declared: Any) -> _Element: ...


class Placed:
    """An element where the tree mounted it, and after layout where it stands.

    A placed element outlives the description it came from: the next
    description that has the same child at the same place, or with the same
    key, changes this one and makes no other.
    """

    __slots__ = ("element", "_given", "parent", "children", "inherited", "own", "shows", "rules", "depends", "state",
                 "handle", "settings", "place", "_tree", "_origin", "_offset", "_sizes", "_scope", "_matched",
                 "_styled", "_context", "_altered", "_clean", "_kept", "_kept_under", "_part", "_past", "_box",
                 "_located", "_released", "_changing", "_leaving", "_pinned", "_following", "__weakref__")

    #: The description this was last given, or an earlier one that equals
    #: it in all it holds. One given a signal or a computed stands here with
    #: the value each held when the element was last stated.
    element: _Element
    parent: Placed | None
    children: list[Placed]
    #: The type and ink in force here: what the element and the rules
    #: that match it state, over what the element it is in has, every
    #: length in units.
    inherited: dict[str, Any]
    #: The element's own paint declarations over those of the rules
    #: that match it, every length in units. It is the very dict the
    #: element holds when no rule matches and it states no em or rem,
    #: so it is read and never written, as :attr:`inherited`, which the
    #: elements in it share, and :attr:`shows` are: :meth:`set` is how
    #: a declaration is changed.
    own: dict[str, Any]
    #: What the element shows, ``element.content``, with every length
    #: its spans state in units. It is ``element.content`` itself when
    #: no span in it states an em or a rem.
    shows: Any
    #: The rules of the sheets in force that match the element, weakest
    #: first: where what it was not given itself came from.
    rules: tuple[sheets.Rule, ...]
    #: What the element's kind last said its content's size depends on.
    depends: Any
    #: The kind's own workings for this element, emptied when
    #: :attr:`depends` changes and when :meth:`remeasure` is asked for.
    state: dict[Any, Any]
    #: The layout's own: whatever it keeps for this element.
    handle: Any
    #: The element's layout settings, over those of the rules that
    #: match it, as the tree's layout read them: an object of the
    #: layout's ``Settings`` class. The box layout's hold every length
    #: in px.
    settings: Any
    #: Where the layout last put the element, from the corner of the
    #: box it is in. A sketch reads :attr:`bounds`, which is this on
    #: the surface and is brought up to date first.
    place: Place

    def __init__(self, tree: Any, element: _Element, parent: Placed | None):
        self.element = element
        # The description last given that equals ``element`` in all it
        # holds, while what is mounted here is what both describe; else
        # ``None``. Given again, it is known without being compared. It is
        # let go when another is given, or when anything here is described
        # or stated otherwise. Each part of a tree keeps its own two, given
        # when it was last gone into and when it was last passed over, so
        # parts one in another may keep elements of as many descriptions.
        self._given: _Element | None = None
        self.parent = parent
        self.children = []
        self._offset = (0.0, 0.0)
        self.inherited = {}
        self.own = element._own
        self.shows = element.content
        self.rules = ()
        self.depends = None
        self.state = {}
        self.handle = None
        self.settings = None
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
        self._styled: _Element | None = None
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
        # What its own box was last painted from, and once it was painted
        # so twice the recording of the box alone: see :mod:`~sigil.elements.paint`.
        self._box: tuple | None = None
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
        # What keeps it as its live values are now, where the element was
        # described with any: ``element`` is then the element with their
        # present values.
        self._following: Following | None = None

    @property
    def key(self) -> Any:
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
    def ink(self) -> Any:
        """What the element's text is painted in: its own ink, or that of the element it is in."""
        return self.inherited["ink"]

    @property
    def text(self) -> typesetting.Layout | None:
        """A text element's text as it is set in the room layout gave it: its lines and every glyph."""
        if self._released:
            _refuse_released("text")
        return self._tree._text_of(self)

    def set(self, *, content: Any = None, **declared: Any) -> None:
        """States declarations of this element anew where it is mounted, with no new description.

        The element keeps its children and its place. ``None`` takes a
        declaration back, so that the element is what it would be described
        without it: what a rule or the element it is in states shows again.
        ``content`` replaces what the element shows, such as a text's
        string, and is refused of one that shows nothing of its own, such
        as a box, whose children are given where it is described. This is how what was described once is
        changed afterwards. What the element holds is stated again only
        where what the element passes down to it changed, and nothing else
        in the tree is visited. A later description given to the tree
        brings the element back to what that description says.

        A signal or a computed given here is followed as one described is,
        and any other value takes the place of one followed until then.
        """
        if self._released:
            _refuse_released("set")
        self._tree._refuse_while_busy("placed.set")
        described = self.element if self._following is None else self._following.described
        self._tree._restate(self, described.restated(content=content, **declared))

    def paint_own(self, graphics: Graphics) -> None:
        """Paints the element's box and what it shows, with the box's top left corner at the origin.

        This is what an element with no ``paint`` of its own is painted
        by, so a ``paint`` function calls it to add to the usual painting
        and leaves it out to replace it.
        """
        self._tree._paint_own(self, graphics)

    def repaint(self) -> None:
        """Has the element painted anew the next time the tree is painted, and what it is in with it.

        A tree paints again what it recorded of an element while nothing the
        element states or holds changes. This is how whatever its painting
        reads besides says that it is another now, such as a kind, or a
        layout that has it set its content otherwise. It only marks, and
        runs nothing, so it may be what a :class:`~sigil.signals.Watcher`
        tells. Asked while the tree is painted, it is of the next painting.
        Of an element no longer mounted it is nothing.
        """
        self._box = None
        if self._tree._recording:
            # Whether the one being recorded is clean is settled once it is.
            if not self._released:
                self._tree._marked.setdefault(self, False)
        else:
            clean.unclean(self)

    def remeasure(self) -> None:
        """Has the size of the element's content asked of its kind anew before the tree next lays out, and it painted anew.

        :attr:`state` is emptied first, as when what the kind's ``depends``
        answers changed. As :meth:`repaint` it only marks, and is nothing of
        an element no longer mounted.
        """
        if not self._released:
            self._tree._remeasure(self)

    def __repr__(self) -> str:
        return f"<placed {self.element!r}>"


def _refuse_released(asked: str) -> None:
    """Refuses what is asked of an element its tree let go, which layout no longer places."""
    raise ValueError(f"'{asked}' is asked of an element no longer mounted: a later description left it out, "
                     f"or a render that raised let everything go")
