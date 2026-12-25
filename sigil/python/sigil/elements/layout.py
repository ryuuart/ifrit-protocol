"""Layouts: where mounted elements go.

A tree reconciles descriptions and paints; it does not decide where
anything stands. That is a :class:`Layout`'s work, and the set is open:
:class:`BoxLayout`, CSS's flex, grid and block boxes over Taffy, is one
written against the interface, and a layout that places by another rule
(a ring, a packing, a solver of constraints, positions read from data) is
another. A tree is given the layout it uses when it is made.

A layout is told what the tree mounts, restates, reorders and lets
go, and when asked to :meth:`~Layout.arrange` gives every mounted element
a :class:`Place`: a rectangle, because that is what painting on a surface
reads, and a depth, which orders what is painted over what. It may answer
which elements it gave a different place, so that the tree works out
again only where those stand.

What an element says to its layout is the layout's own vocabulary, not
this package's. An element keeps every declaration that is not paint or
type as a setting, as written; the layout of the tree it is mounted on
states the settings it takes as a ``Settings`` class, reads an element's
into one, and refuses the rest by name. :class:`BoxLayout` takes CSS's box
properties, and writes every pt, em and rem in them as px; a layout that
places on a ring takes an angle.
"""

from __future__ import annotations

import dataclasses
import math
import operator
import re
from typing import Any, ClassVar, Collection, Iterable, TypeAlias
from weakref import WeakSet

from sigil import _native
from sigil import text as typesetting
from sigil import _length as lengths
from sigil._bound import bind
from . import baseline as baselines
from . import clean, covering
from . import flowing
from .asked import changeable
from .containing import Containing
from .element import Element
from .flows import Flows
from .kept import Kept
from .kind import TEXT
from .placed import Place, Placed
from .style import INHERITED, ROOT

__all__ = ["BoxLayout", "BoxSettings", "LAYOUT", "Layout"]


class Layout:
    """What a tree asks of whatever places its elements.

    A layout states what an element may say to it as :attr:`Settings`, and
    the tree has it :meth:`read` every element's settings before anything
    else. The tree then calls the next five as the mounted tree changes,
    so a layout that keeps a structure of its own keeps it in step, and
    one that works the tree out afresh each time ignores them. Each is
    given the :class:`~sigil.elements.Placed` concerned: its ``settings``
    are what :meth:`read` answered for it; its ``element`` is the
    description; its ``children`` and ``parent`` are the mounted tree;
    ``placed.handle`` is the layout's to keep whatever it needs there.

    One that places by something no element states, such as a gap it is made
    with that may be a signal, says when that changed with :meth:`rearrange`.
    """

    #: A dataclass whose fields are the settings an element may state for
    #: this layout, each with the value it has when unstated. ``None`` for
    #: a layout that takes no settings. One the class works out for itself,
    #: with ``init=False``, is no setting. A field cannot have a name every
    #: element takes for itself, for its painting (``rotate``), its text
    #: (``font_size``) or what it is given (``key``).
    Settings: ClassVar[type | None] = None

    @classmethod
    def settings(cls) -> dict[str, str]:
        """The settings an element may state for this layout: each name, and the type it is given as."""
        if cls.Settings is None:
            return {}
        return {field.name: field.type if isinstance(field.type, str) else getattr(field.type, "__name__", str(field.type))
                for field in dataclasses.fields(cls.Settings) if field.init}

    @classmethod
    def _unstated(cls) -> dict[str, Any]:
        """What each setting that has a value when an element does not state it then is."""
        found = {}
        for field in () if cls.Settings is None else dataclasses.fields(cls.Settings):
            if field.init and field.default is not dataclasses.MISSING:
                found[field.name] = field.default
            elif field.init and field.default_factory is not dataclasses.MISSING:
                found[field.name] = field.default_factory()
        return found

    def read(self, element: Element, em: float = ROOT["font_size"], rem: float = ROOT["font_size"]) -> Any:
        """An element's settings as this layout's :attr:`Settings`, or a refusal naming what it does not take.

        The settings a kind starts its elements from are taken where the
        layout has them and passed over where it has not; the ones the
        element itself states must all be this layout's. ``em`` and
        ``rem`` are what an em and a rem in them are times: the size of
        the element's own type and of the tree's root. This reads every
        setting as it was written; a layout whose settings hold lengths
        written as text brings them to units with these, as
        :class:`BoxLayout` does. ``element`` is the element as the rules
        that match it and its own keywords state it, so its ``settings``
        hold the rules' beneath its own.
        """
        names = self.settings()
        self.refuse(element, element._settings.keys() - names.keys())
        if self.Settings is None:
            return None
        stated = {name: value for name, value in element.kind.layout.items() if name in names}
        stated.update(element._settings)
        return self.Settings(**stated)

    def refuse(self, element: Element, unknown: Collection[str]) -> None:
        """Raises for settings this layout does not take, naming the layout and everything the element may declare."""
        if not unknown:
            return
        layout, kind = type(self).__name__, element.kind
        for name in typesetting.SPAN_STYLE:
            if name in unknown:
                raise TypeError(f"'{name}' is of a span and the text it is in, and a {kind.name} does not state it under "
                                f"{layout}: a span among the parts of a text does, such as text(span('a', {name}=...), 'b')")
        names = sorted(self.settings())
        takes = f"{layout} takes {', '.join(names)}" if names else f"{layout} takes no settings"
        raise TypeError(f"{', '.join(repr(name) for name in sorted(unknown))} is not something a {kind.name} "
                        f"declares under {layout}. {takes}; a {kind.name} itself declares "
                        f"{', '.join(sorted(kind.declares)) or 'nothing'}; and any element may state what it "
                        f"hands down ({', '.join(sorted(INHERITED))})")

    def mounted(self, placed: Placed) -> None:
        """An element was mounted. Its description is stated next."""

    def stated(self, placed: Placed, before: Element | None) -> bool | None:
        """An element was stated anew from ``before``, which is ``None`` for one just mounted.

        ``False`` says that what it was stated with moves nothing: every
        place stands as it was, and the tree does not ask for an arrange
        on its account. Anything else, as this answers, says places may
        have changed. An element whose description, and what reaches it
        from the elements it is in, did not change is not stated at all.
        """

    def ordered(self, placed: Placed) -> None:
        """An element's children are now ``placed.children``, in that order."""

    def remeasure(self, placed: Placed) -> None:
        """The size of an element's own content changed: what its kind's ``measure`` answers is not what it was."""

    def released(self, placed: Placed) -> None:
        """An element was let go. Everything in it was let go before it."""

    def rearrange(self) -> None:
        """Has every tree this layout is given to ask it for an arrange before anything's place is next asked.

        The tree asks by itself where what is mounted changed. This is how
        a layout says that something else it places by did. It only marks,
        and runs nothing, so it may be what a
        :class:`~sigil.signals.Watcher` tells::

            def __init__(self, gap):
                self.gap = Watcher(gap, self.rearrange)     # a signal, read with self.gap.read() in arrange
        """
        for tree in vars(self).get("_serves", ()):
            tree._stale = True

    def _serve(self, tree) -> None:
        """Takes a tree this layout is given to as one that :meth:`rearrange` is told to, and does not hold it."""
        vars(self).setdefault("_serves", WeakSet()).add(tree)

    def arrange(self, root: Placed, width: float, height: float) -> Iterable[Placed] | None:
        """Gives ``root`` and every element in it a :class:`Place`, as ``placed.place``, on a surface this size.

        The root is the surface itself and states no size: it is ``width``
        by ``height`` at the surface's corner, whatever its settings say of
        its size and where it stands. The size of an element's own content is its kind's
        to say: ``placed.element.kind.measure(placed, ...)``, for a kind
        that is ``measured``.

        It may answer the placed elements whose place it changed, in any
        order: every element whose place is not the one it had must be
        among them, and one whose place is the same may be. An element
        mounted since the last arrange need not be: it had no place. The
        tree then works out where elements stand on the surface, and what
        must be painted again, only for those, the elements mounted since
        and what is in them. Answering ``None`` says any place may have
        changed, and is always right: the tree then compares every
        element's place with the one it had.
        """
        raise NotImplementedError


# The box settings that are the layout's own to read: the boxes laid out know nothing of them.
_DEPTH = "z_index"
_OWN = flowing.NAMES | {_DEPTH}

# How many times the boxes are laid out at most while text finds its room.
_PASSES = 12

#: The settings :class:`BoxLayout` takes: CSS's box properties, with
#: underscores for hyphens, ``z_index``, how near an element stands among
#: the others in its box, and what :mod:`~sigil.elements.flowing` reads of
#: text that flows.
LAYOUT = frozenset(name.replace("-", "_") for name in _native.Boxes.properties()) | _OWN

# What a setting of a box is given as: a number, CSS text, or its parts in
# order. It has a name because :class:`BoxSettings` has a field called
# ``float``, which is what that word means inside it.
_Setting: TypeAlias = float | str | tuple | None


@dataclasses.dataclass(frozen=True)
class BoxSettings:
    """What an element states for a :class:`BoxLayout`: CSS's box properties, one field each.

    A number is a length in the surface's units, or a bare number where the
    property takes one; text is CSS as written, such as ``"50%"`` or
    ``"1fr 2fr"``, whose lengths may be in ``px``, ``pt``, ``em`` or ``rem``;
    a tuple is its parts in order, as ``padding=(8, 16)``. A field left
    ``None`` is unstated. On a placed element every stated field is the CSS
    text the layout read, every length in it in px, the settings its kind
    starts it from among them.

    ``z_index`` is a number: of two elements in one box the one with the
    greater is painted over the other and is the one a point hits, and equal
    ones keep the order they were described in. It moves nothing.

    ``float``, ``clear``, ``shape_outside``, ``shape_margin`` and
    ``wrap_flow`` say how text runs round an element, and ``column_count``,
    ``column_width``, ``column_fill``, ``column_rule``, ``orphans``,
    ``widows``, ``flow_into`` and ``flow_from`` how a text is set in columns
    and goes on in other elements.
    On a placed element each is as :mod:`~sigil.elements.flowing` reads it.

    Every number in a setting, as written or in its text, is no further from
    zero than :data:`sigil._length.FURTHEST`; in sizes, padding,
    borders, gaps, flex factors and grid tracks it is zero or more, as CSS
    has it, and an ``aspect_ratio`` is above zero.
    """

    align_content: _Setting = None
    align_items: _Setting = None
    align_self: _Setting = None
    aspect_ratio: _Setting = None
    border_bottom_width: _Setting = None
    border_left_width: _Setting = None
    border_right_width: _Setting = None
    border_top_width: _Setting = None
    border_width: _Setting = None
    bottom: _Setting = None
    box_sizing: _Setting = None
    clear: _Setting = None
    column_count: _Setting = None
    column_fill: _Setting = None
    column_gap: _Setting = None
    column_rule: _Setting = None
    column_width: _Setting = None
    display: _Setting = None
    flex_basis: _Setting = None
    flex_direction: _Setting = None
    flex_grow: _Setting = None
    flex_shrink: _Setting = None
    flex_wrap: _Setting = None
    float: _Setting = None
    flow_from: _Setting = None
    flow_into: _Setting = None
    gap: _Setting = None
    grid_auto_columns: _Setting = None
    grid_auto_flow: _Setting = None
    grid_auto_rows: _Setting = None
    grid_column: _Setting = None
    grid_column_end: _Setting = None
    grid_column_start: _Setting = None
    grid_row: _Setting = None
    grid_row_end: _Setting = None
    grid_row_start: _Setting = None
    grid_template_columns: _Setting = None
    grid_template_rows: _Setting = None
    height: _Setting = None
    inset: _Setting = None
    justify_content: _Setting = None
    justify_items: _Setting = None
    justify_self: _Setting = None
    left: _Setting = None
    margin: _Setting = None
    margin_bottom: _Setting = None
    margin_left: _Setting = None
    margin_right: _Setting = None
    margin_top: _Setting = None
    max_height: _Setting = None
    max_width: _Setting = None
    min_height: _Setting = None
    min_width: _Setting = None
    orphans: _Setting = None
    overflow: _Setting = None
    overflow_x: _Setting = None
    overflow_y: _Setting = None
    padding: _Setting = None
    padding_bottom: _Setting = None
    padding_left: _Setting = None
    padding_right: _Setting = None
    padding_top: _Setting = None
    position: _Setting = None
    right: _Setting = None
    row_gap: _Setting = None
    shape_margin: _Setting = None
    shape_outside: _Setting = None
    top: _Setting = None
    widows: _Setting = None
    width: _Setting = None
    wrap_flow: _Setting = None
    z_index: _Setting = None


# :meth:`Layout.settings` says of each the types it takes, not the name they go by here.
for _field in dataclasses.fields(BoxSettings):
    _field.type = "float | str | tuple | None"
del _field

# The settings the boxes laid out are given, in the order they are given in, what answers them all of a settings object,
# and what CSS calls each. One that states several sides writes the fields each side's does, and what is written later
# stands, so these come first and one side's stands over every side's.
_BOXES = tuple(sorted((field.name for field in dataclasses.fields(BoxSettings) if field.name not in _OWN),
                      key=lambda name: name not in covering.SIDES))
_boxed = operator.attrgetter(*_BOXES)
_CSS = {name: name.replace("_", "-") for name in _BOXES}


# Box properties whose numbers are numbers, not lengths.
_BARE = frozenset({
    "flex_grow", "flex_shrink", "aspect_ratio", "grid_row", "grid_column", "grid_row_start",
    "grid_row_end", "grid_column_start", "grid_column_end", _DEPTH,
})

# Box properties that take one length or more, so a number written as px is always one of their values.
_LENGTHS = frozenset({
    "width", "height", "min_width", "min_height", "max_width", "max_height", "flex_basis",
    "inset", "top", "right", "bottom", "left",
    "margin", "margin_top", "margin_right", "margin_bottom", "margin_left",
    "padding", "padding_top", "padding_right", "padding_bottom", "padding_left",
    "border_width", "border_top_width", "border_right_width", "border_bottom_width", "border_left_width",
    "gap", "row_gap", "column_gap",
    "grid_template_columns", "grid_template_rows", "grid_auto_columns", "grid_auto_rows",
})
# Box properties that take one number of any size within their range, written bare.
_NUMBERS = frozenset({"flex_grow", "flex_shrink", "aspect_ratio"})

# Box properties whose every number is zero or more, as CSS has them.
_UNSIGNED = frozenset({
    "width", "height", "min_width", "min_height", "max_width", "max_height", "flex_basis",
    "padding", "padding_top", "padding_right", "padding_bottom", "padding_left",
    "border_width", "border_top_width", "border_right_width", "border_bottom_width", "border_left_width",
    "gap", "row_gap", "column_gap", "flex_grow", "flex_shrink",
    "grid_template_columns", "grid_template_rows", "grid_auto_columns", "grid_auto_rows",
})
# A number above zero: the ratio of a box's width to its height.
_RATIO = "aspect_ratio"

# The settings that size the surface or place it in the room round it. The
# surface is the tree's size at its corner, so its own are not applied.
_SURFACE = frozenset({
    "width", "height", "min_width", "min_height", "max_width", "max_height", "aspect_ratio", "box_sizing",
    "flex_basis", "position", "inset", "top", "right", "bottom", "left",
    "margin", "margin_top", "margin_right", "margin_bottom", "margin_left",
})

# A number in CSS text, standing on its own: not part of a name, such as ``col-2``.
_NUMBER = re.compile(r"(?<![\w.\-])[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?")
# One length in px, as a number is written for the layout.
_PIXELS = re.compile(r"-?\d+(?:\.\d+)?px")

# How many pieces of CSS text a box layout keeps as tried.
_KEPT = 16384


def length(name: str, value) -> str:
    """A box setting as the CSS text the layout reads.

    A number is a length in the surface's units, or a bare number where
    the property takes one; text is CSS as written; a tuple is its parts
    in order, each a number or text. A number is refused, naming the
    setting, where it is out of the setting's range.
    """
    if isinstance(value, str):
        return value
    if isinstance(value, (tuple, list)):
        if lengths.one_of(value):
            raise TypeError(f"'{name}' takes a number or CSS text, not {value!r}{lengths.one_of(value)}")
        parts = []
        for part in value:
            if isinstance(part, (tuple, list)):
                raise TypeError(f"'{name}' takes a number or CSS text, not {part!r}")
            parts.append(length(name, part))
        return " ".join(parts)
    amount = lengths.number(name, value, "a number or CSS text")
    _signed(name, amount, value)
    return lengths.written(amount) if name in _BARE else lengths.written(amount) + "px"


def _signed(name: str, amount: float, written) -> None:
    """Refuses a number below what the setting ``name`` takes, quoting it as ``written``."""
    if name in _UNSIGNED:
        if amount < 0.0:
            what = "numbers" if name in _BARE else "lengths"
            raise ValueError(f"'{name}' takes {what} of zero or more, not {written!r}")
    elif name == _RATIO and amount <= 0.0:
        raise ValueError(f"'{name}' takes a ratio above zero, not {written!r}")


def _ranged(name: str, text: str, written) -> None:
    """Refuses CSS text for ``name`` that holds a number out of the setting's range, quoting it as ``written``."""
    for found in _NUMBER.finditer(text):
        amount = float(found[0])
        if not -lengths.FURTHEST <= amount <= lengths.FURTHEST:
            raise ValueError(f"'{name}' takes numbers no further than {lengths.FURTHEST:.0f} from zero, "
                             f"not {written!r}")
        _signed(name, amount, written)


class BoxLayout(Layout):
    """CSS's boxes: flex containers, grids and blocks, laid out by Taffy.

    Its settings are CSS's box properties, :class:`BoxSettings`. It keeps
    one Taffy box an element, and gives a box its style anew only when
    what the element states of it changed.

    A subclass takes settings of its own beside those by a ``Settings``
    that extends :class:`BoxSettings`. Each is on ``placed.settings`` as
    it was written, for the subclass's :meth:`arrange` to read, and the
    boxes know nothing of it. One that changed asks for an arrange. A field
    of a box that it gives a value of its own has that value, read as a
    stated one is, on every element that states no other.
    """

    Settings: ClassVar[type[BoxSettings]] = BoxSettings

    def __init__(self):
        names = frozenset(self.settings())
        if not names >= LAYOUT:
            raise TypeError(f"{type(self).__name__}.Settings leaves out settings of a box, such as "
                            f"'{min(LAYOUT - names)}': the settings of a BoxLayout extend BoxSettings")
        # The settings an element may state, and those among them a subclass added.
        self._names, self._added = names, names - LAYOUT
        # What a subclass has a box start from where neither it nor its kind states otherwise.
        self._started = {name: value for name, value in self._unstated().items() if name in LAYOUT and value is not None}
        self._boxes = _native.Boxes()
        bind(self, self._boxes)
        self._placed: dict[int, object] = {}
        # What each box was last given, by its handle: the settings object and its stated fields.
        self._applied: dict[int, tuple[object, dict]] = {}
        # What the boxes are to be given before they are next laid out, by handle: each box's whole style as CSS text.
        # A box that is let go of meanwhile is given nothing.
        self._styles: dict[int, tuple[tuple[str, str], ...]] = {}
        # The elements whose z_index was stated anew since the last arrange,
        # which the boxes know nothing of.
        self._deepened: set = set()
        # The texts to be given to the boxes anew before they are next laid
        # out, by handle, with None for one that was let go.
        self._texts: dict[int, object] = {}
        # What the elements out of the flow are measured against, and the
        # contents lined up by their baselines.
        self._containing = Containing()
        self._baselines = baselines.Baselines(self._boxes)
        # What text runs round, and on into.
        self._flows = Flows(self._boxes, self._mark, self._baselines.lining, self._baselines.parts)
        # A box no element has, on which CSS text is tried before an element is given it.
        self._scratch = self._boxes.create()
        # The CSS text tried and taken, by setting.
        self._accepted = Kept(_KEPT)

    def read(self, element: Element, em: float = ROOT["font_size"], rem: float = ROOT["font_size"]) -> BoxSettings:
        """An element's settings as :attr:`Settings`, each the CSS text Taffy takes, every length in px.

        A pt is 96/72 px, an em ``em`` px and a rem ``rem`` px, in what the
        element states and in what its kind starts it from alike. A setting
        a subclass added is answered as it was written.
        """
        self.refuse(element, element._settings.keys() - self._names)
        stated = {name: value for name, value in element.kind.layout.items() if name in self._names}
        stated.update(element._settings)
        if self._started:
            stated = covering.overlaid(self._started, stated)
        read = {name: self._flowing(element, name, value, em, rem) if name in flowing.NAMES
                else self._checked(element, name, value, em, rem) if name in LAYOUT
                else value for name, value in stated.items()}
        if read.get("flow_into") is not None and read.get("flow_from") is None:
            # Its text is shown elsewhere, and it takes no room where it stands.
            read["display"] = "none"
        if self._started:
            # One side's that every side's was stated over is not stated, whatever it starts as.
            read = {**dict.fromkeys(self._started), **read}
        return self.Settings(**read)

    def _flowing(self, element, name: str, written, em: float, rem: float):
        """A setting of text that flows, or a refusal naming the element."""
        try:
            return flowing.read(name, written, element.kind, em, rem)
        except (TypeError, ValueError) as problem:
            raise type(problem)(f"on a {element.kind.name} under {type(self).__name__}: {problem}") from None

    def _checked(self, element, name: str, written, em: float, rem: float) -> str:
        """A setting as written, as CSS text Taffy takes for ``name``, or a refusal naming the element.

        A number is written as one length, or one bare number, which the
        properties that take one always take, so it is given to the box
        alone, once. So is text that is one length once its ems and rems
        are px. Other text is tried on a box no element has first. Text
        read is kept as taken, up to a bound, and is not read again while
        it is kept.
        """
        try:
            text = length(name, written)
        except ValueError as problem:
            raise ValueError(f"on a {element.kind.name} under {type(self).__name__}: {problem}") from None
        if not isinstance(written, (str, tuple, list)) and (name in _LENGTHS or name in _NUMBERS or name == _DEPTH):
            return text
        value = lengths.rewritten(text, em, rem, zero=name in _LENGTHS)
        key = (name, value)
        if self._accepted[key] is not None:
            return value
        try:
            _ranged(name, value, written)
        except ValueError as problem:
            raise ValueError(f"on a {element.kind.name} under {type(self).__name__}: {problem}") from None
        if name == _DEPTH:
            try:
                float(value)
            except ValueError:
                raise ValueError(f"on a {element.kind.name} under {type(self).__name__}: '{value}' is not a value of "
                                 f"'z-index': write a number") from None
        elif not (name in _LENGTHS and _PIXELS.fullmatch(value)):
            try:
                self._boxes.set(self._scratch, name.replace("_", "-"), value)
            except ValueError as problem:
                if text != value:
                    problem = f"{problem}, which is {written!r} with its lengths in px"
                raise ValueError(f"on a {element.kind.name} under {type(self).__name__}: {problem}") from None
        self._accepted.put(key, True)
        return value

    def mounted(self, placed: Placed) -> None:
        placed.handle = self._boxes.create()
        self._placed[placed.handle] = placed
        if placed.element.kind.measured:
            self._boxes.set_content(placed.handle, placed.handle)

    def stated(self, placed: Placed, before: Element | None) -> bool:
        """Gives the element's box what its settings state; ``False`` when that is what it was last given."""
        settings, was = self._applied.get(placed.handle, (None, {}))
        flows = self._flows.stated(placed, settings)
        if settings is placed.settings:
            return flows
        self._containing.stated(placed, None if settings is None else settings.position, placed.settings.position)
        parted = self._baselines.stated(placed)
        for inside in parted:
            self._retext(inside)
        moved = self._give(placed)
        for inside in parted:
            if inside is not placed:
                self._give(inside)
        if settings is None or settings.z_index != placed.settings.z_index:
            self._deepened.add(placed)
            moved = True
        if self._added and not moved:
            # What a subclass reads of these is not known, so one that is another may move anything.
            moved = any(not clean.same(getattr(settings, name), value) or changeable(value)
                        for name, value in ((name, getattr(placed.settings, name)) for name in self._added))
        return moved or flows or bool(parted)

    def _give(self, placed: Placed) -> bool:
        """Has an element's box given what it states, where that is not what it was last given, and says whether it was.

        Settings overlap, as ``padding`` and ``padding_left`` do, so what one
        that changed or went would leave in the box depends on the others.
        The box is therefore given all it states, in the order any box is,
        and nothing else, and is what a new one would be.
        """
        was = self._applied.get(placed.handle, (None, {}))[1]
        declared = {name: value for name, value in zip(_BOXES, _boxed(placed.settings)) if value is not None}
        if placed.parent is None:
            # The surface is the tree's size at its corner: what would size or place it otherwise is not applied.
            declared = {name: value for name, value in declared.items() if name not in _SURFACE}
        declared = self._baselines.declared(placed, declared)
        moved = declared != was
        if moved:
            self._styles[placed.handle] = tuple([(_CSS[name], value) for name, value in declared.items()])
        self._applied[placed.handle] = (placed.settings, declared)
        return moved

    def _give_styles(self) -> None:
        """Gives the boxes the styles that changed, each once with every box that takes it.

        Should the boxes refuse any, all are given again before the next layout.
        """
        if self._styles:
            taking: dict[tuple, list[int]] = {}
            for handle, declared in self._styles.items():
                taking.setdefault(declared, []).append(handle)
            self._boxes.give([(handles, declared) for declared, handles in taking.items()])
            self._styles.clear()

    def ordered(self, placed: Placed) -> None:
        if not self._flows.ordered(placed):
            # An element with no children may have its content in two parts.
            self._boxes.set_children(placed.handle, [child.handle for child in placed.children]
                                     or self._baselines.parts(placed))

    def remeasure(self, placed: Placed) -> None:
        self._flows.remeasured(placed)
        self._mark(placed)

    def _mark(self, placed: Placed) -> None:
        """Has the boxes ask the size of an element's content anew."""
        self._retext(placed)
        if self._baselines.fit(placed):
            self._give(placed)
        for box in self._baselines.boxes(placed):
            self._boxes.mark(box)

    def _retext(self, placed: Placed) -> None:
        """Has an element that shows a text give it to the boxes anew, as it is when they are next laid out."""
        if placed.element.kind is TEXT:
            self._texts[placed.handle] = placed

    def _give_texts(self) -> None:
        """Gives the boxes the texts that changed.

        The boxes measure an element's text themselves, but for one that
        is more than its text set by itself and one parted at its
        baseline, which :meth:`_measure` answers for.
        """
        if self._texts:
            self._boxes.set_texts(
                [(handle, None if placed is None or self._baselines.boxes(placed) != (handle,) else TEXT.alone(placed))
                 for handle, placed in self._texts.items()], typesetting._fonts())
            self._texts.clear()

    def released(self, placed: Placed) -> None:
        if placed.element.kind is TEXT:
            self._texts[placed.handle] = None
        del self._placed[placed.handle]
        self._applied.pop(placed.handle, None)
        self._styles.pop(placed.handle, None)
        self._deepened.discard(placed)
        self._containing.released(placed)
        self._baselines.released(placed)
        self._flows.released(placed)
        self._boxes.remove(placed.handle)

    def arrange(self, root: Placed, width: float, height: float) -> list[Placed]:
        """Lays the boxes out and answers the elements it gave a different place.

        The boxes answer those whose box Taffy laid out otherwise than
        before, and only those are read; an element whose ``z_index``
        alone changed is answered too. Where text runs round an element or
        on into another, the boxes are laid out again until every text is
        set in the room it has.
        """
        self._give_styles()
        self._boxes.set(root.handle, "width", length("width", width))
        self._boxes.set(root.handle, "height", length("height", height))
        self._flows.before(root)
        changed = self._lay_out(root, width, height)
        for _ in range(_PASSES):
            if not self._flows.settle():
                break
            changed += self._lay_out(root, width, height)
        self._flows.settled()
        deepened, self._deepened = self._deepened, set()
        for placed in deepened:
            depth = _depth(placed)
            if placed._place.z_index != depth:
                placed._place = placed._place._replace(z_index=depth)
                changed.append(placed)
        return changed

    def _lay_out(self, root, width: float, height: float) -> list:
        """Lays the boxes out as they are and gives the elements their places, answering those that are others."""
        changed = self._computed(root, width, height)
        for _ in range(_PASSES):
            if not self._flows.place(changed):
                break
            changed += self._computed(root, width, height)
        changed += self._containing.settle()
        return changed

    def _computed(self, root, width: float, height: float) -> list:
        try:
            self._give_styles()
            self._give_texts()
            answered, texts = self._boxes.compute(root.handle, width, height, self._measure)
        except BaseException:
            # The content measured after a measure raised is given no size,
            # and Taffy keeps that: every content is measured anew next time.
            for placed in self._placed.values():
                if placed.element.kind.measured:
                    self.remeasure(placed)
            raise
        for handle, extent in texts:
            TEXT.laid_out(self._placed[handle], extent)
        changed = []
        for handle, (box, padding, border) in answered:
            placed = self._placed.get(handle)
            if placed is None:
                # A part of a content, which the element's own box holds.
                continue
            self._containing.answered(placed, box[0], box[1])
            placed._place = Place(*box, padding, border, _depth(placed))
            changed.append(placed)
        return changed

    def _measure(self, handle: int, known_width, known_height, width: float, height: float) -> tuple[float, float]:
        """The size of a content the boxes hold no text for: an element's, or the part of one on one side of its baseline."""
        placed = self._placed.get(handle)
        if placed is not None:
            return self._measured(placed, known_width, known_height, width, height)
        placed, below = self._baselines.whose(handle)
        return baselines.part(self._measured, placed, below, known_width, known_height, width, height)

    @staticmethod
    def _measured(placed: Placed, known_width, known_height, width: float, height: float) -> tuple[float, float]:
        """The size of an element's content as its kind measures it, refused where it is not two finite numbers.

        A length below zero is no room at all, and is taken as zero.
        """
        kind = placed.element.kind
        measured = kind.measure(placed, known_width, known_height, width, height)
        try:
            across, down = measured
            across, down = float(across), float(down)
        except (TypeError, ValueError):
            raise TypeError(f"a {kind.name} measured its content as {measured!r}: a size is two numbers") from None
        if not (math.isfinite(across) and math.isfinite(down)):
            raise ValueError(f"a {kind.name} measured its content as {measured!r}: a size is two finite numbers")
        return (max(across, 0.0), max(down, 0.0))


def _depth(placed: Placed) -> float:
    """How near an element stands among the others in its box, from the ``z_index`` it states."""
    depth = placed.settings.z_index
    return 0.0 if depth is None else float(depth)
