"""Elements: descriptions of what a tree mounts.

An element is a value. It holds what was declared and nothing that was
computed, so two built from the same arguments are equal, and a function
from data to an element is all a component is. It is not changed after
it is made, and refuses to be: a tree takes an element equal to the one
it mounted as saying nothing new, of itself or of anything in it.
"""

from __future__ import annotations

import dataclasses
from types import MappingProxyType, MethodType
from typing import Any, Callable, Iterable, Iterator, Literal, Mapping, Sequence

from sigil.glyphs import Move, Piece
from sigil.signals import Computed, Signal
from sigil.signals import owner as owners
from . import border, covering, following, style, transition, variable
from . import span as spans
from . import stylesheet as stylesheets
from .asked import live, told
from .held import held, typed, without
from .kept import Kept
from .kind import BOX, CANVAS, GRID, IMAGE, ROW, TEXT, Kind, _text_options
from .paint import Step
from .selector import _CLASSES, _NONE as _NO_CLASSES, classes as class_names
from .span import _UNORDERED, Span, _unordered, flat

__all__ = ["Element", "box", "canvas", "column", "grid", "image", "row", "text"]

# The options of an element whose kind is given none, shared by all of them.
_NO_OPTIONS = MappingProxyType({})


class Element:
    """One node of a description: a kind, its children and its declarations.

    ``children`` are elements, text (a string, a number or a
    :class:`~sigil.elements.Span`) and iterables of them in order, such as
    lists and generators, which are opened; ``None``, ``True`` and ``False``
    are nothing, so ``condition and child`` is a child or nothing. A dict,
    a set and bytes are refused: the first two are not children in an
    order, and bytes are not text. A signal or a computed is a child too,
    held as it is, and stands for whatever its value is of all these: a
    tree has the present ones there, and brings those alone up to date when
    the value changes.

    ``key`` names the element among its siblings: across descriptions the
    element with a key is the same one wherever it moves, and a tree
    answers questions by it. It is any value a dict can hold as a key.
    ``paint`` replaces how this one element is painted, what it holds
    apart: a function of a graphics, whose origin is the box's top left
    corner, and the :class:`~sigil.elements.Placed` being painted, or a
    list of such functions, each painted over the one before. What the element holds is painted after them, unless the list
    says where. :mod:`sigil.elements.paint` has the steps an element is
    painted by when it states none.
    ``content`` is whatever the kind shows: a text's string or
    :class:`~sigil.elements.Span`, a canvas's function, an image's source,
    whatever a kind of a sketch's own reads. ``options`` are the kind's own settings
    that are not declarations, such as how a text wraps.

    ``classes`` are the names a rule's selector matches the element by:
    names in one text separated by spaces, or an iterable of names. A
    dictionary, alone or among the names, has a condition for each name,
    which the element carries while that is true. ``stylesheet`` is a
    :class:`~sigil.elements.Stylesheet`, or rules and stylesheets in order,
    ``None`` among them being none, that applies to this element and
    everything in it.
    A rule that matches states its declarations beneath the element's own.

    ``None`` for a declaration says nothing, as if it had not been
    written, so what a rule or the element it is in states shows.

    A signal or a computed of :mod:`sigil.signals` may be given for a
    declaration or a part of one, for ``classes``, a name among them or the
    condition of one, for ``stylesheet`` or a part of a list that is, and for
    ``content`` or a part of a list or a dictionary that is: a tree has
    its present value there, and states the element again when that changes.
    The element itself holds the signal.

    A declaration that is neither the kind's own nor type and colour is a
    setting of the layout that will place the element, kept in
    ``settings`` as written, a list as a tuple. ``layout`` takes the same
    settings as one object of the layout's own ``Settings`` class, for an
    author who wants them named and completed as they type; a keyword
    beside it wins.

    Once made, an element refuses to have anything set on it, or written
    into ``settings``, ``own``, ``inherited``, ``declared`` or ``options``:
    another is described, or a mounted one restated with ``placed.set``. A
    list or a dictionary given to it is copied, so editing it afterwards
    changes nothing here; ``content`` is held as it is given, but for a
    list or a dictionary with a signal in it, which is copied too.
    """

    __slots__ = ("kind", "children", "key", "classes", "stylesheet", "content", "options", "painters",
                 "_settings", "_own", "_inherited", "_declared", "_typed", "_unresolved", "_varies", "_asked", "_whole",
                 "_opens")

    kind: Kind
    children: tuple[Element | Signal | Computed, ...]
    key: Any
    classes: frozenset[str]
    stylesheet: stylesheets.Stylesheet | tuple | None
    content: Any
    options: Mapping[str, Any]
    painters: tuple[Step, ...] | None

    def __init__(self, kind: Kind, children: Iterable = (), *, key=None,
                 paint: Step | Sequence[Step] | None = None,
                 content=None, options: dict | None = None, layout=None, classes=None, stylesheet=None, **declared):
        if owners._place is not None:
            owners._place.making(type(self).__name__)
        follows = content is not None and _is_live(content)
        if follows:
            content = held(content)
        elif content is not None:
            kind.check_content(content)
        # Children given as one value, a list or a string among them, are that one child.
        _described(self, kind, children if children.__class__ is tuple else (children,), content, options, declared,
                   paint, key, layout, classes, stylesheet)
        if follows:
            _following(self)

    # What the element states is held in dicts of its own that the package
    # reads and never writes, and is answered in a copy that refuses to be
    # written to, made when it is asked for: most elements never are.

    @property
    def settings(self) -> dict[str, Any]:
        """What the element states for the layout that places it, as written, a list as a tuple. Read, never written."""
        return style.Stated(self._settings)

    @property
    def own(self) -> dict[str, Any]:
        """What the element states of its own paint, as painting takes it. Read, never written."""
        return style.Stated(self._own)

    @property
    def inherited(self) -> dict[str, Any]:
        """What the element states of the type and colour it hands down, as painting takes it. Read, never written."""
        return style.Stated(self._inherited)

    @property
    def declared(self) -> dict[str, Any]:
        """Every declaration as written, one that states three named by the three. Read, never written."""
        return style.Stated(self._declared)

    def replace(self, *, content=None, **declared) -> "Element":
        """This element with some declarations stated anew, and without those given as ``None``.

        So it is the element described with what it stated and these over
        it. A name of every side takes the place of each side's, and with
        ``None`` takes each back too. ``content`` replaces what the
        element shows, and is refused of one that shows nothing: one
        described with none, of a kind that paints nothing of its own, such
        as a box. ``classes`` and ``stylesheet`` replace the element's,
        ``None`` taking them away. The children, the key and the rest stay,
        and are refused here: each is given where the element is described.
        """
        for name in declared:
            if name in style._GIVEN and name not in ("classes", "stylesheet"):
                raise TypeError(f"'{name}' is given to an element where it is described, not set: "
                                f"{style._GIVEN[name]}")
            if name in self.options:
                raise TypeError(f"'{name}' is given to {self.kind.name}(...) where it is described, not set: "
                                f"it is one of its kind's own settings that are not declarations")
        if content is not None:
            if self.content is None and type(self.kind).paint is Kind.paint:
                raise TypeError(f"'content' is what an element shows, and a {self.kind.name} shows nothing of its own: "
                                f"what is in it is its children, which are given where it is described, or changed "
                                f"one by one with their own placed.set")
            if not _is_live(content):
                self.kind.check_content(content)
        classes = declared.pop("classes", self.classes)
        stylesheet = declared.pop("stylesheet", self.stylesheet)
        if _SEVERAL.isdisjoint(declared) or not any(map(following.holds, declared.values())):
            declared = transition.expanded(border.expanded(declared))
        else:
            declared = _spread(declared, True)
        layout = self._typed
        if layout is not None:
            layout = without(layout, {each for name, value in declared.items() if value is None
                                      for each in covering.covered(name)})
        # What it showed before was checked where it was given.
        shows = self.content if content is None else content
        follows = shows is not None and _is_live(shows)
        replaced = _described(_new(Element), self.kind, self.children, held(shows) if follows else shows, self.options,
                              {**covering.without(self._declared, declared), **declared}, self.painters, self.key,
                              layout, classes, stylesheet)
        if follows:
            _following(replaced)
        # The very options, unchanged, so they are known unchanged without a comparison.
        object.__setattr__(replaced, "options", self.options)
        return replaced

    def _stated(self, settings: dict, own: dict, inherited: dict, relative: bool, varies: bool = False,
                asked: list | None = None) -> "Element":
        """This element with its declarations as given, such as with the rules that match it beneath its own.

        ``asked`` is what tells apart the makers and functions among them that are not the element's own.
        """
        # Every slot is named, not gone through: this is done for each element a rule matches, whenever it is stated.
        stated = _new(Element)
        stated.kind, stated.children, stated.key = self.kind, self.children, self.key
        stated.classes, stated.stylesheet, stated.painters = self.classes, self.stylesheet, self.painters
        stated.content, stated.options = self.content, self.options
        stated._settings, stated._own, stated._inherited = settings, own, inherited
        stated._declared, stated._typed, stated._whole = self._declared, self._typed, self._whole
        stated._opens = self._opens
        stated._unresolved = self._unresolved or relative
        stated._varies = varies
        stated._asked = [*(self._asked or ()), *asked] if asked else self._asked
        stated.__class__ = _Made
        return stated

    def _bound(self, around) -> "Element":
        """This element with the value of each variable its declarations take, itself where they take none.

        ``around`` are the variables in force in the element it is in, and
        those it states itself stand over them.
        """
        if not self._varies:
            return self
        inherited = self._inherited
        if "variables" in inherited:
            around = variable.in_force(around, inherited["variables"])
            inherited = {**inherited, "variables": around}
        inherited, typed = style.bound(inherited, around.get)
        own, painted = style.bound(self._own, around.get)
        settings, _ = style.bound(self._settings, around.get)
        # What an element that states a variable gives it is told apart there, and here where it is taken.
        asked = [each for stated, taken in ((self._settings, settings), (self._own, own), (self._inherited, inherited))
                 for each in live({name: value for name, value in taken.items()
                                   if name != "variables" and value is not stated[name]})]
        return self._stated(border.settled(settings, own), own, inherited, typed or painted, asked=asked)

    def _overlaid(self, given: dict) -> "Element":
        """This element with declarations already read, such as its ``ending_style``, laid over what it states."""
        taken = [name for name, value in given.items() if value is variable.UNSET]
        if taken:
            given = {name: value for name, value in given.items() if value is not variable.UNSET}
        settings, own, inherited, relative, _, varies = style.declarations(self.kind, given, reading=False)
        own = covering.overlaid(covering.without(self._own, taken), own)
        settings = covering.overlaid(covering.without(self._settings, taken), settings)
        return self._stated(border.settled(settings, own), own,
                            {**covering.without(self._inherited, taken), **inherited}, relative, self._varies or varies)

    def _alike(self, other: "Element", showing: bool = True) -> bool:
        """Whether ``other`` states what this element does and shows it from then on, whatever children each holds.

        A function that may answer otherwise than one equal to it makes the
        two differ here, where a tree would keep what the one before
        painted; with ``showing`` false it is only what they state that is
        compared. The cheaper parts are compared first, and each by
        identity before equality. Declarations written alike are read
        alike, so those are compared as written first, and as read only
        where they were written otherwise. Parts that cannot be compared
        are taken to differ.
        """
        if self is other:
            return True
        try:
            return bool(
                self.kind is other.kind
                and (self.key is other.key or self.key == other.key)
                and (self.painters is other.painters or self.painters == other.painters)
                and (self.classes is other.classes or self.classes == other.classes)
                and (self.stylesheet is other.stylesheet or self.stylesheet == other.stylesheet)
                and (self.content is other.content or self.content == other.content)
                and (self.options is other.options or self.options == other.options)
                and ((self._declared == other._declared and self._typed == other._typed)
                     or (self._own == other._own and self._inherited == other._inherited
                         and self._settings == other._settings))
                and (self._asked is other._asked or not showing or self._asked == other._asked))
        except Exception:
            return False

    def __eq__(self, other) -> bool:
        """Whether ``other`` states what this element does, and holds equal children: the two paint alike under any stylesheet."""
        if self is other:
            return True
        return (isinstance(other, Element) and len(self.children) == len(other.children)
                and self._alike(other, False) and self.children == other.children)

    __hash__ = None

    def __copy__(self) -> "Element":
        return self

    def __deepcopy__(self, memo: dict) -> "Element":
        return self

    def __repr__(self) -> str:
        named = "".join(f".{name}" for name in sorted(self.classes))
        key = "" if self.key is None else f" key={self.key!r}"
        return f"<{self.kind.name}{named}{key} with {len(self.children)} children>"


class _Made(Element):
    """An element once it is made, which refuses to change."""

    __slots__ = ()

    def __setattr__(self, name, value):
        raise AttributeError(f"an element is a value and does not change, so '{name}' is not set on it: describe "
                             f"another, or restate a mounted one with placed.set")

    def __delattr__(self, name):
        raise AttributeError(f"an element is a value and does not change, so '{name}' is not taken from it: "
                             f"describe another, or restate a mounted one with placed.set")


class _Following(_Made):
    """An element once it is made that is given a signal or a computed, which is held where its value goes.

    A tree never mounts one: it mounts what :meth:`_present` answers, and
    knows by this class that there is something to follow.
    """

    __slots__ = ()

    def _followed(self) -> dict:
        """Each signal and computed the element is given, with the names it is given for, as they were written."""
        given = [(value.name if value.__class__ is following.Part else name, following.sources(value))
                 for name, value in self._declared.items()]
        given.append(("classes", following.sources(self.classes)))
        given.append(("stylesheet", following.sources(self.stylesheet)))
        given.append(("content", spans.sources(self.content) if isinstance(self.content, Span)
                      else following.sources(self.content)))
        found: dict = {}
        for name, followed in given:
            for source in followed:
                found.setdefault(source, {})[name] = None
        return found

    def _present(self, values: Mapping) -> Element:
        """The element that is described with what ``values`` has for each signal and computed in its place.

        It is told apart from one that was described so by what it stands
        for, and equals, as a whole, whatever equals this one.
        """
        content = self.content
        if content is not None and _is_live(content):
            content = (spans if isinstance(content, Span) else following).bound(content, values)
            if self.kind is TEXT:
                content = _worded(content if isinstance(content, Span) else Span(content))
            self.kind.check_content(content)
        present = _described(_new(Element), self.kind, self.children, content, self.options,
                             {name: following.bound(value, values) for name, value in self._declared.items()},
                             self.painters, self.key, self._typed, _named(self.classes, values),
                             stylesheets.present(self.stylesheet, values) if self.stylesheet.__class__ is tuple
                             else self.stylesheet)
        object.__setattr__(present, "_whole", self._whole)
        object.__setattr__(present, "_asked", [*(present._asked or ()), self._asked])
        return present

    def __repr__(self) -> str:
        if isinstance(self.classes, frozenset):
            return super().__repr__()
        key = "" if self.key is None else f" key={self.key!r}"
        classes = [dict(each) if each.__class__ is MappingProxyType else each for each in self.classes]
        return f"<{self.kind.name} classes={classes!r}{key} with {len(self.children)} children>"


def _following(element: Element) -> Element:
    """An element just made, as one that is given something to follow."""
    object.__setattr__(element, "__class__", _Following)
    return element


def _is_live(content) -> bool:
    """Whether what an element shows is a signal or a computed, or text, a list or a dictionary with one in it."""
    return content._follows if content.__class__ is Span else following.holds(content)


def _named(classes, values: Mapping):
    """An element's classes with what is live as it is now: a signal names any number of them, or with ``None`` none."""
    if isinstance(classes, frozenset):
        return classes
    present = [each if each.__class__ is str else following.bound(each, values) for each in classes]
    for each in present:
        if isinstance(each, Iterator):
            raise TypeError(f"a signal or a computed that names classes holds names that can be read again, not "
                            f"{each!r}: answer a list, such as [*names]")
    return frozenset().union(*map(class_names, present))


def _followed_classes(classes) -> tuple:
    """Classes with something to follow among them: names, signals, and dictionaries of the conditions that are live.

    What is not live is read, and refused, here: a name whose condition is
    plain is among the names where that is true.
    """
    found: list = []
    for each in (classes,) if classes.__class__ in following.LIVE or isinstance(classes, Mapping) else classes:
        if each.__class__ in following.LIVE:
            found.append(each)
        elif isinstance(each, Mapping):
            conditions = {name: condition for name, condition in each.items() if condition.__class__ in following.LIVE}
            class_names(tuple(conditions))
            found += sorted(class_names({name: condition for name, condition in each.items() if name not in conditions}))
            if conditions:
                found.append(MappingProxyType(conditions))
        else:
            class_names((each,))
            found.append(each)
    return tuple(found)


def _several(name: str, value) -> dict:
    """What one declaration that states several states each of them as; each ``None`` where it is ``None``."""
    return transition.expanded(border.expanded({name: value}))


def _spread(declared: dict, taking: bool = False) -> dict:
    """Declarations with something to follow among them, with each that states several named by those it states.

    What a signal comes to is not known here, and ``None`` would say
    nothing, so no side's is left out for one of every side stated after it:
    the declarations stand in the order they were written, and are read so
    once each has its value. With ``taking`` a ``None`` among them, which
    takes a declaration back, is kept.
    """
    stated: dict = {}
    for name, value in declared.items():
        if value is None and not taking:
            continue
        if name not in _SEVERAL:
            each = {name: value}
        elif following.holds(value):
            value = held(value)
            each = {one: following.Part(_several, name, value, index) for index, one in enumerate(_several(name, None))}
        else:
            each = _several(name, value)
        for one, part in each.items():
            # Taken out first, since the last to state it says where it stands.
            stated.pop(one, None)
            stated[one] = part
    return stated


# An element is made empty by this, so that a maker's keywords are gathered in one dict and not in a second.
_new = object.__new__

# The classes of content that a whole compares as values: what each shows is
# in the value. What any other shows, such as a maker or a function, is
# asked of it whenever it is painted, so one that equals another as it is
# described may show otherwise later, and is told apart by which it is.
_COMPARED = frozenset({str, Span, MethodType, type(None)})

# What a maker gives an element itself, which its keywords seldom name.
_HELD = frozenset({"self", "kind", "children", "content", "options"})
# Those, and the declarations that state others or say something of them.
_ASIDE = _HELD | border.JOINED | {"transition"}
# The declarations that state several others in one value.
_SEVERAL = border._WHOLE.keys() | {"transition"}


# The declarations that say something of one another: which of these stand, and as what, is known of them together.
# What any other is read as depends on none of them.
_JOINED = border.JOINED | border._OVER | {"transition"} | transition.READ.keys()

# What the joined declarations of an element were read as, by what :func:`_read_joined` finds them by. That is all they
# were read from and cannot change, so an entry is never stale, and is let go only as the store makes room. Elements
# share the dicts in it, which nobody writes to.
_READ_AS = Kept(4096)
_FIXED = frozenset({str, int, float, bool, type(None)})


def _read_joined(kind: Kind, joined: dict) -> tuple | None:
    """What :data:`_JOINED` declarations are read as, once for each way they are written; ``None`` where that is not kept.

    Answered are the declarations, each that states several named by
    those, the layout settings, own and inherited declarations they come
    to, and whether one holds an em or a rem. They are found by the names
    the kind declares, the names given in their order, the values, and the
    class of each, since ``1``, ``1.0`` and ``True`` are equal and are not
    read alike. Only text, numbers and ``None`` cannot change, so a set
    with any other value is not kept; nor is one with a zero that has a
    point, which equals the zero below nothing.
    """
    values = tuple(joined.values())
    given = tuple([value.__class__ for value in values])
    if (not _FIXED.issuperset(given) or kind.declares.__class__ is not frozenset
            or 0.0 in values and any(value == 0.0 and value.__class__ is float for value in values)):
        return None
    written_as = (kind.declares, tuple(joined), values, given)
    found = _READ_AS[written_as]
    if found is None:
        declared = transition.expanded(border.expanded(joined, False), False)
        settings, own, inherited, relative = style.declarations(kind, declared)[:4]
        found = (declared, border.settled(settings, own), own, inherited, relative)
        _READ_AS.put(written_as, found)
    return found


def _read_apart(kind: Kind, declared: dict) -> tuple | None:
    """Declarations some of which say something of one another, read as those and the others beside them.

    Answered are the five :func:`_read_joined` answers, of all of them,
    with what :func:`~sigil.elements.style.declarations` says of when they
    are known and what tells apart the makers and functions among them; or
    ``None``, for them to be read together as they were written, where the
    joined are not kept, where one follows a signal, which is held as it
    was written, and where one is wrong, so that the first is the one
    refused.
    """
    joined: dict = {}
    others: dict = {}
    for name, value in declared.items():
        if name in _JOINED:
            joined[name] = value
        else:
            others[name] = value
    try:
        read = _read_joined(kind, joined)
        if read is None or not others:
            return read and (*read, 0, None)
        settings, own, inherited, relative, simple, varies = style.declarations(kind, others)
    except (TypeError, ValueError):
        return None
    if varies == variable.FOLLOWS:
        return None
    return (_together(read[0], others), _together(read[1], settings), _together(read[2], own),
            _together(read[3], inherited), read[4] or relative, varies, None if simple else live(others))


def _together(some: dict, others: dict) -> dict:
    """Two groups of declarations that share no name as one: the very dict of one where the other has none."""
    return {**some, **others} if some and others else some or others


def _described(element: Element, kind: Kind, children: tuple | None, content, options, declared: dict,
               paint=None, key=None, layout=None, classes=None, stylesheet=None) -> Element:
    """Fills in ``element``, made and still empty, from what it was given, and answers it as it stays.

    ``children`` is what was given, not yet opened. ``declared`` is the
    dict the keywords were gathered in for this one element, and becomes
    the element's; a maker leaves a layout, a stylesheet and steps of paint in
    it, which are no declarations, to be taken out here. A maker gives
    ``None`` for ``children``, ``content`` and ``options`` where it says
    nothing of them, and its keywords may then name them.
    """
    # Whether every keyword left is a declaration that says nothing of another.
    plain = True
    if declared:
        if "layout" in declared:
            layout = declared.pop("layout")
        if "stylesheet" in declared:
            stylesheet = declared.pop("stylesheet")
        if "paint" in declared:
            paint = declared.pop("paint")
        plain = _ASIDE.isdisjoint(declared)
    # What it becomes once it is made.
    made = _Made
    if not plain and not _HELD.isdisjoint(declared):
        given = {name: value for name, value in (("content", content), ("options", options)) if value is not None}
        # Said twice, by the maker and by a keyword, a name is refused as Python refuses it of any call.
        return Element(kind, *(() if children is None else (children,)), key=key, paint=paint, layout=layout,
                       classes=classes, stylesheet=stylesheet, **given, **declared)
    element.kind = kind
    # Children that are all elements are held in the tuple they were given in.
    opens = False
    if children:
        for child in children:
            if child.__class__ is not _Made and child.__class__ is not _Following:
                gathered: list = []
                _gather(children, gathered)
                children = tuple(gathered)
                opens = not following.FOLLOWED.isdisjoint(map(type, gathered))
                break
    element.children = children or ()
    # Whether one of them is a signal or a computed, which a tree opens.
    element._opens = opens
    if key is not None:
        try:
            hash(key)
        except TypeError:
            raise TypeError(f"'key' takes a value a dict can hold as a key, such as a number or text, "
                            f"not {key!r}") from None
    element.key = key
    # The class names the element carries, as a set.
    if classes is None:
        element.classes = _NO_CLASSES
    else:
        try:
            element.classes = class_names(classes)
        except (TypeError, ValueError):
            if isinstance(classes, (set, frozenset)):
                classes = tuple(classes)
            if not following.holds(classes):
                raise
            element.classes, made = _followed_classes(classes), _Following
    # What tells apart the makers and functions the element is given.
    asked = None
    # The stylesheet given to the element, or ``None``.
    if stylesheet is not None:
        stylesheet = stylesheets.given(stylesheet)
        if stylesheet.__class__ is tuple:
            made = _Following
            asked = [each for part in stylesheet if part.__class__ is stylesheets.Stylesheet for each in part._live()] or None
        elif stylesheet._changeable:
            asked = stylesheet._live()
    element.stylesheet = stylesheet
    # The steps that paint the element, or ``None`` for the usual ones.
    element.painters = None if paint is None else _steps(paint)
    element.content = content
    if options is _TEXT_AS_UNASKED:
        element.options = options
    elif not options:
        element.options = _NO_OPTIONS
    else:
        # Options given read only are held as they are; others are copied.
        element.options = options if options.__class__ is MappingProxyType else held(dict(options))
        given = live(options)
        if given:
            _refuse_live(options, f"is given to {kind.name}(...) where it is described, and stays as it is")
            asked = [*(asked or ()), *given]
    if layout is not None:
        layout = typed(layout)
    element._typed = layout
    # What the element states for the layout that places it, as written,
    # its own paint and its type; and whether its own paint, its type or
    # a span of what it shows holds an em or a rem, which the tree brings
    # to units where it places the element. Its layout settings are the
    # layout's to read, with the sizes the tree hands it. What takes a
    # variable is bound to its value there too.
    #
    # Those that say something of one another take the most reading, and
    # are seldom written anew where others change, so they are read apart,
    # once for each way they are written, and the others beside them.
    read = None if plain or layout is not None else _read_apart(kind, declared)
    if read is not None:
        element._declared, element._settings, element._own, element._inherited, relative, element._varies, given = read
        if given:
            asked = [*(asked or ()), *given]
        element._unresolved = (relative or content is not None and content.__class__ is not str
                               and isinstance(content, Span) and content._unresolved)
    elif declared or layout is not None:
        if not plain:
            written = declared
            try:
                declared = transition.expanded(border.expanded(declared, False), False)
            except (TypeError, ValueError):
                if not any(map(following.holds, written.values())):
                    raise
                declared = _spread(written)
        # Every declaration as it was written, one that states three named by the three.
        element._declared = declared
        settings, own, inherited, relative, simple, element._varies = style.declarations(kind, declared, layout)
        if not simple:
            if element._varies == variable.FOLLOWS:
                made = _Following
                if not plain:
                    element._declared = declared = _spread(written)
                    settings, own, inherited = style.declarations(kind, declared, layout)[:3]
            asked = [*(asked or ()), *live(declared)] or None
            if element._varies == variable.FOLLOWS and not plain:
                # Of these the order says which stands.
                asked = [*(asked or ()), tuple(declared)]
        if layout is not None:
            asked = [*(asked or ()), *live(settings)] or None
            if element._varies == variable.FOLLOWS:
                _refuse_live({each.name: getattr(layout, each.name) for each in dataclasses.fields(layout) if each.init},
                             f"is a setting of a {type(layout).__name__}, which stays as it is")
        # A layout given as an object may state one side's border beside every side's.
        if not plain or layout is not None:
            settings = border.settled(settings, own)
        element._settings, element._own, element._inherited = settings, own, inherited
        element._unresolved = (relative or content is not None and content.__class__ is not str
                               and isinstance(content, Span) and content._unresolved)
    else:
        # The one empty dict stands for every group, so an element that declares nothing makes none.
        element._declared = element._settings = element._own = element._inherited = style.NOTHING
        element._unresolved = (content is not None and content.__class__ is not str
                               and isinstance(content, Span) and content._unresolved)
        element._varies = 0
    element._asked = asked
    # Everything the element states, as it was written, and the same of each
    # of its children. Two elements whose wholes are equal are alike, as
    # ``_alike`` has it of the same parts, and so is all they hold; and
    # wholes are compared by the interpreter alone, each part by identity
    # before equality, so a child that is the same element is not looked
    # into. What is told apart by ``id`` is held by the element for as long
    # as the whole is. A child that is live is told by which it is.
    element._whole = (kind, key, content if content.__class__ in _COMPARED else id(content), element.classes,
                      element.stylesheet, element.options, element._declared, asked, layout,
                      element.painters and [told(step) for step in element.painters],
                      None if not children else [child._whole for child in children] if not opens else
                      [child if child.__class__ in following.FOLLOWED else child._whole for child in children])
    # Made: from here on it refuses to change.
    element.__class__ = made
    return element


def _undeclared(kind: Kind, children: tuple, content: str | None, options, key, classes: str | None) -> Element:
    """An element given nothing but a key, class names in one text, and plain text or finished children.

    Most elements are given no more, and are filled in straight: each slot
    holds what :func:`_described` has there of the same.
    """
    element = _new(Element)
    element.kind, element.children, element.content, element.options = kind, children, content, options
    element.key = key
    element.classes = named = _NO_CLASSES if classes is None else _CLASSES[classes] or class_names(classes)
    element.stylesheet = element.painters = element._typed = element._asked = None
    element._declared = element._settings = element._own = element._inherited = style.NOTHING
    element._unresolved, element._varies, element._opens = False, 0, False
    element._whole = (kind, key, content, named, None, options, style.NOTHING, None, None, None,
                      [child._whole for child in children] if children else None)
    element.__class__ = _Made
    return element


def _refuse_live(given: Mapping, why: str) -> None:
    """Refuses a signal or a computed among values nothing follows, naming it and saying ``why``."""
    for name, value in given.items():
        if following.holds(value):
            raise TypeError(f"'{name}' {why}, not {value!r}: a signal is given for a declaration by its own name, for "
                            f"'classes', for 'stylesheet' or for what the element shows")


def _steps(paint) -> tuple[Step, ...] | None:
    """What ``paint`` was given, as the steps it states in order."""
    if paint is None:
        return None
    steps = (paint,) if callable(paint) else tuple(paint) if isinstance(paint, (tuple, list)) else None
    if steps is None or not all(callable(step) for step in steps):
        raise TypeError(f"'paint' takes a function of a graphics and the placed element, or a list of them, "
                        f"not {paint!r}")
    if any(step.__class__ in following.LIVE for step in steps):
        raise TypeError(f"'paint' takes the steps an element is painted by, which stay as they are, not {paint!r}: a "
                        f"step reads what the element states")
    return steps


def opened(value) -> tuple:
    """The children that the value of a live child is, as an element holds them: a further live child as it is."""
    gathered: list = []
    _gather((value,), gathered, True)
    return tuple(gathered)


def _gather(children, gathered: list, read: bool = False) -> None:
    """Adds children as given to ``gathered``: lists and generators opened, ``None``, ``True`` and ``False`` dropped,
    text made a text. With ``read`` they are the value of a live child, where a generator would run too late."""
    for child in children:
        if child.__class__ is _Made or child.__class__ in following.FOLLOWED or child.__class__ is _Following:
            gathered.append(child)
        elif child is None or child is True or child is False:
            continue
        elif isinstance(child, (str, int, float, Span)):
            gathered.append(_undeclared(TEXT, (), child, _TEXT_AS_UNASKED, None, None) if child.__class__ is str
                            else _spanned(Span(child), _TEXT_AS_UNASKED, {}))
        elif isinstance(child, _UNORDERED):
            raise TypeError(f"a child is an element, text or a list of them, not {child!r}: {_unordered(child)}")
        elif isinstance(child, Iterable):
            if read and isinstance(child, Iterator):
                raise TypeError(f"a signal or a computed that is a child answers an element, text or a list of them, "
                                f"not {child!r}, which runs after the function has finished, so that nothing it reads "
                                f"is followed: answer a list, such as [text(name) for name in names]")
            _gather(child, gathered, read)
        elif callable(child):
            raise TypeError(f"a child is an element, text or a list of them, not {child!r}: call it, or to have what it "
                            f"answers followed wrap it, computed(...)")
        else:
            raise TypeError(f"a child is an element, text or a list of them, not {child!r}")


def box(*children, key=None, classes=None, paint: Step | Sequence[Step] | None = None, **declared) -> Element:
    """A box whose children stack downward."""
    if owners._place is not None:
        owners._place.making("box")
    if (not declared and paint is None and (classes is None or classes.__class__ is str)
            and (key is None or key.__class__ is str or key.__class__ is int)):
        for child in children:
            if child.__class__ is not _Made:
                break
        else:
            return _undeclared(BOX, children, None, _NO_OPTIONS, key, classes)
    return _described(_new(Element), BOX, children, None, None, declared, paint, key, None, classes)


def _box(*children, **declared) -> Element:
    """A box a tree makes for itself, as its surface is: it is no component's, so it is made wherever the tree is asked."""
    return _described(_new(Element), BOX, children, None, None, declared)


#: A box whose children stack downward, named for what it does.
column = box


def row(*children, key=None, classes=None, paint: Step | Sequence[Step] | None = None, **declared) -> Element:
    """A box whose children run across."""
    if owners._place is not None:
        owners._place.making("row")
    return _described(_new(Element), ROW, children, None, None, declared, paint, key, None, classes)


def grid(*children, key=None, classes=None, paint: Step | Sequence[Step] | None = None, **declared) -> Element:
    """A box whose children fill the tracks ``grid_template_columns`` and ``grid_template_rows`` state."""
    if owners._place is not None:
        owners._place.making("grid")
    return _described(_new(Element), GRID, children, None, None, declared, paint, key, None, classes)


def text(*parts, key=None, classes=None, text_wrap: str = "wrap", max_lines: int | None = None,
         text_overflow: str = "clip", text_indent: float | str = 0.0, writing_mode: str = "horizontal-tb",
         paragraph_spacing: float | str = 0.0, move: Callable[[Piece], Move | Mapping[str, object] | None] | None = None,
         by: Literal["characters", "words", "lines"] = "characters", **declared) -> Element:
    """Text, set in the type and colour of the element it is in unless it states its own.

    ``parts`` are strings, numbers and what :func:`~sigil.elements.span`
    makes, read one after the other as one paragraph: a span sets its
    stretch in the type and colour it states. The text breaks into lines at
    the width layout gives it. ``text_wrap``, ``max_lines``,
    ``text_overflow``, ``text_indent``, ``writing_mode`` and
    ``paragraph_spacing`` are those of :func:`sigil.text.layout`, and are
    refused here when that would refuse them. ``text_align``,
    ``text_align_last``, ``text_justify`` and ``text_box_edge`` are its too,
    stated by the text or by any element it is in, and ``text_box_trim`` by
    the text, whose box is then as tall as its letters.

    Set in a vertical ``writing_mode`` the text stands in columns that
    break at the height layout gives it, and is as wide as its columns
    come to: an element that states a ``height`` is how such text is told
    where to break.

    ``move`` paints the text piece by piece. It is a function given each
    :class:`sigil.glyphs.Piece` of it, and answers the
    :class:`sigil.glyphs.Move` that one makes from where it is set, a
    dictionary of what a piece's ``draw`` takes (``move``, ``fill``,
    ``tint``, ``stroke``, ``paint_order``, ``transform_origin``), or
    ``None`` for one that is left as it is set::

        text("arriving", move=lambda piece: glyphs.enter(piece.index, time))

    ``by`` says what a piece is: one of the ``"characters"``, of the
    ``"words"`` or of the ``"lines"``, as :func:`sigil.glyphs.split` parts
    a text. The text is set, measured and laid out as it stands still, and
    only its painting asks the function; the lines of a ``text_decoration``
    belong to no piece, and are not painted. A function is told from
    another by which it is, as a shape's is, so a text that moves is given
    a new one for each frame, such as a ``lambda`` written where the text
    is described: the same function, or the same method, is taken to
    answer what it did, and is not asked again.
    """
    if owners._place is not None:
        owners._place.making("text")
    # Made here, so held as they are, read only; text set as it is unasked shares one set of them.
    options = (_TEXT_AS_UNASKED if (text_wrap == "wrap" and max_lines is None and text_overflow == "clip"
                                    and text_indent == 0.0 and text_indent is not False
                                    and writing_mode == "horizontal-tb"
                                    and paragraph_spacing == 0.0 and paragraph_spacing is not False
                                    and move is None and by == "characters")
               else MappingProxyType(_text_options(text_wrap, max_lines, text_overflow, text_indent, writing_mode,
                                                  paragraph_spacing, move, by)))
    if len(parts) == 1 and parts[0].__class__ is str:
        if (not declared and options is _TEXT_AS_UNASKED and (classes is None or classes.__class__ is str)
                and (key is None or key.__class__ is str or key.__class__ is int)):
            return _undeclared(TEXT, (), parts[0], options, key, classes)
        return _described(_new(Element), TEXT, None, parts[0], options, declared, None, key, None, classes)
    return _spanned(Span(*parts), options, declared, key, classes)


def _spanned(content: Span, options, declared: dict, key=None, classes=None) -> Element:
    """A text of what a span gathers."""
    if content._follows:
        return _following(_described(_new(Element), TEXT, None, content, options, declared, None, key, None, classes))
    return _described(_new(Element), TEXT, None, _worded(content), options, declared, None, key, None, classes)


def _worded(spanned: Span) -> str | Span:
    """What a text shows of parts gathered in a span: their string, however many they are, where no span sets one apart."""
    string, stretches = flat(spanned)
    return spanned if stretches else string


# What a text is set by when its call states nothing of how.
_TEXT_AS_UNASKED = MappingProxyType({"text_wrap": "wrap", "max_lines": None, "text_overflow": "clip",
                                     "text_indent": 0.0, "writing_mode": "horizontal-tb", "paragraph_spacing": 0.0,
                                     "move": None, "by": "characters"})


def canvas(draw: Callable, *, key=None, classes=None, paint: Step | Sequence[Step] | None = None,
           **declared) -> Element:
    """An element drawn by ``draw(graphics)``, on a graphics the size layout gave its content.

    The graphics starts in the type and colour of the element: its fill is
    that colour, and it sets text in the family, the size and the rest that a
    text there would have. Everything else is as a new graphics has it.

    In a sketch that is a function, ``draw`` is called before the first
    picture and then only when a signal, a computed or the time it called
    has changed, or its size or that colour or type has. In one that is a
    class, and in a tree of your own, it is called for every picture.
    """
    if owners._place is not None:
        owners._place.making("canvas")
    if draw.__class__ in following.LIVE:
        return _following(_described(_new(Element), CANVAS, None, draw, None, declared, paint, key, None, classes))
    CANVAS.check_content(draw)
    return _described(_new(Element), CANVAS, None, draw, None, declared, paint, key, None, classes)


def image(source, *, key=None, classes=None, paint: Step | Sequence[Step] | None = None, **declared) -> Element:
    """An image, or what a maker makes, stretched over the element's content.

    With no size declared the element is as large as the source: an
    image's pixels, or the ``width`` and ``height`` a maker has; but
    where the box it is in stretches what it holds, as a box does across
    itself unless it says otherwise, the element is stretched to it, and
    keeps the source's shape. ``align_self="flex-start"`` on it, or
    ``align_items="flex-start"`` on the box, leaves it at the source's
    size. A composition has no size, and is made at that of the room the
    element declares. A file or an array is read with
    :func:`sigil.io.image`, and anything else is refused here.
    """
    if owners._place is not None:
        owners._place.making("image")
    if source.__class__ in following.LIVE:
        return _following(_described(_new(Element), IMAGE, None, source, None, declared, paint, key, None, classes))
    IMAGE.check_content(source)
    return _described(_new(Element), IMAGE, None, source, None, declared, paint, key, None, classes)
