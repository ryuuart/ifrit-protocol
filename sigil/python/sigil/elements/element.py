"""Elements: descriptions of what a tree mounts.

An element is a value. It holds what was declared and nothing that was
computed, so two built from the same arguments are equal, and a function
from data to an element is all a component is. It is not changed after
it is made, and refuses to be: a tree takes an element equal to the one
it mounted as saying nothing new, of itself or of anything in it.
"""

from __future__ import annotations

from types import MappingProxyType, MethodType
from typing import Any, Callable, Iterable, Literal, Mapping, Sequence

from sigil.glyphs import Move, Piece
from . import border, covering, style, transition, variable
from .asked import live, told
from .clean import same
from .held import held, typed, without
from .kind import BOX, CANVAS, GRID, IMAGE, ROW, TEXT, Kind, _text_options
from .paint import Step
from .selector import _NONE as _NO_CLASSES, classes as class_names
from .sheet import Sheet
from .span import _UNORDERED, Span, _unordered, flat

__all__ = ["Element", "box", "canvas", "column", "each", "grid", "image", "row", "text"]

# The options of an element whose kind is given none, shared by all of them.
_NO_OPTIONS = MappingProxyType({})


class Element:
    """One node of a description: a kind, its children and its declarations.

    ``children`` are elements, text (a string, a number or a
    :class:`~sigil.elements.Span`) and iterables of them in order, such as
    lists and generators, which are opened; ``None``, ``True`` and ``False``
    are nothing, so ``condition and child`` is a child or nothing. A dict,
    a set and bytes are refused: the first two are not children in an
    order, and bytes are not text.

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
    :class:`~sigil.elements.Span`, a canvas's function, an image's source. ``options`` are the kind's own settings
    that are not declarations, such as how a text wraps.

    ``classes`` are the names a rule's selector matches the element by:
    names in one text separated by spaces, or an iterable of names.
    ``sheet`` is a :class:`~sigil.elements.Sheet`, or rules and sheets in
    order, that applies to this element and everything in it. A rule
    that matches states its declarations beneath the element's own.

    ``None`` for a declaration says nothing, as if it had not been
    written, so what a rule or the element it is in states shows.

    A declaration that is neither the kind's own nor type and ink is a
    setting of the layout that will place the element, kept in
    ``settings`` as written, a list as a tuple. ``layout`` takes the same
    settings as one object of the layout's own ``Settings`` class, for an
    author who wants them named and completed as they type; a keyword
    beside it wins.

    Once made, an element refuses to have anything set on it, or written
    into ``settings``, ``own``, ``inherited``, ``declared`` or ``options``:
    another is described, or a mounted one restated with ``placed.set``. A
    list or a dictionary given to it is copied, so editing it afterwards
    changes nothing here; ``content`` is held as it is given.
    """

    __slots__ = ("kind", "children", "key", "classes", "sheet", "content", "options", "painters",
                 "_settings", "_own", "_inherited", "_declared", "_typed", "_unresolved", "_varies", "_asked", "_whole")

    kind: Kind
    children: tuple[Element, ...]
    key: Any
    classes: frozenset[str]
    sheet: Sheet | None
    content: Any
    options: Mapping[str, Any]
    painters: tuple[Step, ...] | None

    def __init__(self, kind: Kind, children: Iterable = (), *, key=None,
                 paint: Step | Sequence[Step] | None = None,
                 content=None, options: dict | None = None, layout=None, classes=None, sheet=None, **declared):
        # Children given as one value, a list or a string among them, are that one child.
        _described(self, kind, children if children.__class__ is tuple else (children,), content, options, declared,
                   key, paint, layout, classes, sheet)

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
        """What the element states of the type and ink it hands down, as painting takes it. Read, never written."""
        return style.Stated(self._inherited)

    @property
    def declared(self) -> dict[str, Any]:
        """Every declaration as written, one that states three named by the three. Read, never written."""
        return style.Stated(self._declared)

    def restated(self, *, content=None, **declared) -> "Element":
        """This element with some declarations stated anew, and without those given as ``None``.

        So it is the element described with what it stated and these over
        it. A name of every side takes the place of each side's, and with
        ``None`` takes each back too. ``content`` replaces what the
        element shows, and is refused of one that shows nothing: one
        described with none, of a kind that paints nothing of its own, such
        as a box. ``classes`` and ``sheet`` replace the element's, ``None``
        taking them away. The children, the key and the rest stay, and are
        refused here: each is given where the element is described.
        """
        for name in declared:
            if name in style._GIVEN and name not in ("classes", "sheet"):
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
            if self.kind is IMAGE:
                IMAGE.natural(content)
        classes = declared.pop("classes", self.classes)
        sheet = declared.pop("sheet", self.sheet)
        declared = transition.expanded(border.expanded(declared))
        layout = self._typed
        if layout is not None:
            layout = without(layout, {each for name, value in declared.items() if value is None
                                      for each in covering.covered(name)})
        restated = Element(self.kind, self.children, key=self.key, paint=self.painters,
                           content=self.content if content is None else content, layout=layout,
                           classes=classes, sheet=sheet, options=self.options,
                           **{**covering.without(self._declared, declared), **declared})
        # The very options, unchanged, so they are known unchanged without a comparison.
        object.__setattr__(restated, "options", self.options)
        return restated

    def _stated(self, settings: dict, own: dict, inherited: dict, relative: bool, varies: bool = False,
                asked: list | None = None) -> "Element":
        """This element with its declarations as given, such as with the rules that match it beneath its own.

        ``asked`` is what tells apart the makers and functions among them that are not the element's own.
        """
        stated = object.__new__(Element)
        for name in Element.__slots__:
            setattr(stated, name, getattr(self, name))
        stated._settings, stated._own, stated._inherited = settings, own, inherited
        stated._unresolved = self._unresolved or relative
        stated._varies = varies
        if asked:
            stated._asked = [*(self._asked or ()), *asked]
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

    def _alike(self, other: "Element") -> bool:
        """Whether ``other`` states what this element does and shows it from then on, whatever children each holds.

        A function that may answer otherwise than one equal to it makes the
        two differ here, where a tree would keep what the one before painted.
        """
        return self is other or ((self._asked is other._asked or same(self._asked, other._asked))
                                 and self._states_as(other))

    def _states_as(self, other: "Element") -> bool:
        """Whether ``other`` states what this element does, whatever children each holds.

        The cheaper parts are compared first, and each by identity before
        equality. Declarations written alike are read alike, so those are
        compared as written first, and as read only where they were
        written otherwise. Parts that cannot be compared are taken to
        differ.
        """
        if self is other:
            return True
        try:
            return bool(
                self.kind is other.kind
                and (self.key is other.key or self.key == other.key)
                and (self.painters is other.painters or self.painters == other.painters)
                and (self.classes is other.classes or self.classes == other.classes)
                and (self.sheet is other.sheet or self.sheet == other.sheet)
                and (self.content is other.content or self.content == other.content)
                and (self.options is other.options or self.options == other.options)
                and ((self._declared == other._declared and self._typed == other._typed)
                     or (self._own == other._own and self._inherited == other._inherited
                         and self._settings == other._settings)))
        except Exception:
            return False

    def __eq__(self, other) -> bool:
        """Whether ``other`` states what this element does, and holds equal children: the two paint alike under any sheet."""
        if self is other:
            return True
        return (isinstance(other, Element) and len(self.children) == len(other.children) and self._states_as(other)
                and self.children == other.children)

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


def _described(element: Element, kind: Kind, children: tuple | None, content, options, declared: dict,
               key=None, paint=None, layout=None, classes=None, sheet=None) -> Element:
    """Fills in ``element``, made and still empty, from what it was given, and answers it as it stays.

    ``children`` is what was given, not yet opened. ``declared`` is the
    dict the keywords were gathered in for this one element, and becomes
    the element's; a maker leaves the key, the classes and the rest of
    what is no declaration in it, to be taken out here. A maker gives
    ``None`` for ``children``, ``content`` and ``options`` where it says
    nothing of them, and its keywords may then name them.
    """
    if declared:
        if "key" in declared:
            key = declared.pop("key")
        if "classes" in declared:
            classes = declared.pop("classes")
        if "layout" in declared:
            layout = declared.pop("layout")
        if "sheet" in declared:
            sheet = declared.pop("sheet")
    # Whether every keyword left is a declaration that says nothing of another.
    plain = not declared or _ASIDE.isdisjoint(declared)
    if not plain and not _HELD.isdisjoint(declared):
        given = {name: value for name, value in (("content", content), ("options", options)) if value is not None}
        # Said twice, by the maker and by a keyword, a name is refused as Python refuses it of any call.
        return Element(kind, *(() if children is None else (children,)), key=key, paint=paint, layout=layout,
                       classes=classes, sheet=sheet, **given, **declared)
    element.kind = kind
    # Children that are all elements are held in the tuple they were given in.
    if children:
        for child in children:
            if child.__class__ is not _Made:
                gathered: list = []
                _gather(children, gathered)
                children = tuple(gathered)
                break
    element.children = children or ()
    if key is not None:
        try:
            hash(key)
        except TypeError:
            raise TypeError(f"'key' takes a value a dict can hold as a key, such as a number or text, "
                            f"not {key!r}") from None
    element.key = key
    # The class names the element carries, as a set.
    element.classes = _NO_CLASSES if classes is None else class_names(classes)
    # The sheet given to the element, or ``None``.
    element.sheet = None if sheet is None else Sheet.of(sheet)
    # The steps that paint the element, or ``None`` for the usual ones.
    element.painters = None if paint is None else _steps(paint)
    element.content = content
    # Options given read only are held as they are; others are copied.
    element.options = (_NO_OPTIONS if not options else options if options.__class__ is MappingProxyType
                       else held(dict(options)))
    if layout is not None:
        layout = typed(layout)
    element._typed = layout
    # What the element states for the layout that places it, as written,
    # its own paint and its type; and whether its own paint, its type or
    # a span of what it shows holds an em or a rem, which the tree brings
    # to units where it places the element. Its layout settings are the
    # layout's to read, with the sizes the tree hands it. What takes a
    # variable is bound to its value there too.
    # What tells apart the makers and functions among the declarations.
    asked = None
    if declared or layout is not None:
        if not plain:
            declared = transition.expanded(border.expanded(declared, False), False)
        # Every declaration as it was written, one that states three named by the three.
        element._declared = declared
        settings, own, inherited, relative, simple, element._varies = style.declarations(kind, declared, layout)
        if not simple:
            asked = live(declared) or None
        if layout is not None:
            asked = [*(asked or ()), *live(settings)] or None
        # A layout given as an object may state one side's border beside every side's.
        if not plain or layout is not None:
            settings = border.settled(settings, own)
        element._settings, element._own, element._inherited = settings, own, inherited
        element._unresolved = relative or (isinstance(content, Span) and content._unresolved)
    else:
        # The one empty dict stands for every group, so an element that declares nothing makes none.
        element._declared = element._settings = element._own = element._inherited = style.NOTHING
        element._unresolved, element._varies = isinstance(content, Span) and content._unresolved, False
    if options is not None and options is not _TEXT_AS_UNASKED:
        asked = [*(asked or ()), *live(options)] or None
    if element.sheet is not None and element.sheet._changeable:
        asked = [*(asked or ()), *element.sheet._live()]
    element._asked = asked
    # Everything the element states, as it was written, and the same of each
    # of its children. Two elements whose wholes are equal are alike, as
    # ``_alike`` has it of the same parts, and so is all they hold; and
    # wholes are compared by the interpreter alone, each part by identity
    # before equality, so a child that is the same element is not looked
    # into. What is told apart by ``id`` is held by the element for as long
    # as the whole is.
    element._whole = (kind, key, content if content.__class__ in _COMPARED else id(content), element.classes,
                      element.sheet, element.options, element._declared, asked, layout,
                      element.painters and [told(step) for step in element.painters],
                      [child._whole for child in children] if children else None)
    # Made: from here on it refuses to change.
    element.__class__ = _Made
    return element


def _steps(paint) -> tuple[Step, ...] | None:
    """What ``paint`` was given, as the steps it states in order."""
    if paint is None:
        return None
    steps = (paint,) if callable(paint) else tuple(paint) if isinstance(paint, (tuple, list)) else None
    if steps is None or not all(callable(step) for step in steps):
        raise TypeError(f"'paint' takes a function of a graphics and the placed element, or a list of them, "
                        f"not {paint!r}")
    return steps


def _gather(children, gathered: list) -> None:
    """Adds children as given to ``gathered``: lists and generators opened, ``None``, ``True`` and ``False`` dropped,
    text made a text."""
    for child in children:
        if child.__class__ is _Made:
            gathered.append(child)
        elif child is None or child is True or child is False:
            continue
        elif isinstance(child, (str, int, float, Span)):
            gathered.append(text(child))
        elif isinstance(child, _UNORDERED):
            raise TypeError(f"a child is an element, text or a list of them, not {child!r}: {_unordered(child)}")
        elif isinstance(child, Iterable):
            _gather(child, gathered)
        else:
            raise TypeError(f"a child is an element, text or a list of them, not {child!r}")


def box(*children, paint: Step | Sequence[Step] | None = None, **declared) -> Element:
    """A box whose children stack downward."""
    return _described(_new(Element), BOX, children, None, None, declared, paint=paint)


#: A box whose children stack downward, named for what it does.
column = box


def row(*children, paint: Step | Sequence[Step] | None = None, **declared) -> Element:
    """A box whose children run across."""
    return _described(_new(Element), ROW, children, None, None, declared, paint=paint)


def grid(*children, paint: Step | Sequence[Step] | None = None, **declared) -> Element:
    """A box whose children fill the tracks ``grid_template_columns`` and ``grid_template_rows`` state."""
    return _described(_new(Element), GRID, children, None, None, declared, paint=paint)


def text(*parts, wrap: str = "wrap", max_lines: int | None = None, ellipsis: str | None = None,
         indent: float | str = 0.0, hanging: bool = False, writing_mode: str = "horizontal-tb",
         paragraph_spacing: float | str = 0.0, move: Callable[[Piece], Move | Mapping[str, object] | None] | None = None,
         by: Literal["glyphs", "words", "lines"] = "glyphs", **declared) -> Element:
    """Text, set in the type and ink of the element it is in unless it states its own.

    ``parts`` are strings, numbers and what :func:`~sigil.elements.span`
    makes, read one after the other as one paragraph: a span sets its
    stretch in the type and ink it states. The text breaks into lines at
    the width layout gives it. ``wrap``, ``max_lines``, ``ellipsis``,
    ``indent``, ``hanging``, ``writing_mode`` and ``paragraph_spacing``
    are those of :func:`sigil.text.layout`, and are refused here when
    that would refuse them. ``align``, ``text_align_last``,
    ``text_justify`` and ``text_box_edge`` are its too, stated by the text
    or by any element it is in, and ``text_box_trim`` by the text, whose
    box is then as tall as its letters.

    Set in a vertical ``writing_mode`` the text stands in columns that
    break at the height layout gives it, and is as wide as its columns
    come to: an element that states a ``height`` is how such text is told
    where to break.

    ``move`` paints the text piece by piece. It is a function given each
    :class:`sigil.glyphs.Piece` of it, and answers the
    :class:`sigil.glyphs.Move` that one makes from where it is set, a
    dictionary of what a piece's ``draw`` takes (``move``, ``paint``,
    ``tint``, ``stroke``, ``paint_order``, ``transform_origin``), or
    ``None`` for one that is left as it is set::

        text("arriving", move=lambda piece: glyphs.enter(piece.index, time))

    ``by`` says what a piece is: one of the ``"glyphs"``, of the
    ``"words"`` or of the ``"lines"``, as :func:`sigil.glyphs.split` parts
    a text. The text is set, measured and laid out as it stands still, and
    only its painting asks the function; an underline and a strikethrough
    belong to no piece, and are not painted. A function is told from
    another by which it is, as a shape's is, so a text that moves is given
    a new one for each frame, such as a ``lambda`` written where the text
    is described: the same function, or the same method, is taken to
    answer what it did, and is not asked again.
    """
    if len(parts) == 1 and parts[0].__class__ is str:
        content = parts[0]
    else:
        spanned = Span(*parts)
        string, stretches = flat(spanned)
        # Text no span sets apart is its string, however many parts it was written in.
        content = spanned if stretches else string
    # Made here, so held as they are, read only; text set as it is unasked shares one set of them.
    options = (_TEXT_AS_UNASKED if (wrap == "wrap" and max_lines is None and ellipsis is None and indent == 0.0
                                    and indent is not False and hanging is False and writing_mode == "horizontal-tb"
                                    and paragraph_spacing == 0.0 and paragraph_spacing is not False
                                    and move is None and by == "glyphs")
               else MappingProxyType(_text_options(wrap, max_lines, ellipsis, indent, hanging, writing_mode,
                                                  paragraph_spacing, move, by)))
    return _described(_new(Element), TEXT, None, content, options, declared,
                      paint=declared.pop("paint", None))


# What a text is set by when its call states nothing of how.
_TEXT_AS_UNASKED = MappingProxyType({"wrap": "wrap", "max_lines": None, "ellipsis": None, "indent": 0.0,
                                     "hanging": False, "writing_mode": "horizontal-tb", "paragraph_spacing": 0.0,
                                     "move": None, "by": "glyphs"})


def canvas(draw: Callable, *, paint: Step | Sequence[Step] | None = None, **declared) -> Element:
    """An element drawn by ``draw(graphics)``, on a graphics the size layout gave its content.

    The graphics starts in the type and ink of the element: its fill is
    the ink, and it sets text in the family, the size and the rest that a
    text there would have. Everything else is as a new graphics has it.
    """
    if not callable(draw):
        raise TypeError("canvas takes a function of a graphics")
    return _described(_new(Element), CANVAS, None, draw, None, declared, paint=paint)


def image(source, *, paint: Step | Sequence[Step] | None = None, **declared) -> Element:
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
    IMAGE.natural(source)
    return _described(_new(Element), IMAGE, None, source, None, declared, paint=paint)


def each(items: Iterable, component: Callable) -> list[Element]:
    """``component(item)`` for every item: a list of children from a list of data."""
    return [component(item) for item in items]
