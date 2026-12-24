"""Pages described as trees of elements.

An :class:`Element` is a description: a tag, children, attributes and CSS
declarations. It draws nothing. A :class:`Page` is where descriptions
become a laid out, styled document, and a maker: each call to
:meth:`Page.render` changes the document only where the new description
differs from the last one, so a sketch hands its page the whole tree in
every ``draw``, and whoever paints the page lays it out at the clock's
time.

Layout and style are CSS. A keyword argument of an element is a CSS
property with its dashes written as underscores, and its value is CSS
text, or a number, which is a length in pixels unless the property takes
a bare number (``opacity``, ``flex_grow``, ``line_height``), a time
(seconds) or an angle (radians)::

    row(
        h2("Describe", font_size=26),
        p("A function returns the tree.", color="#dce6e9"),
        gap=14, padding=(16, 24), border_radius=16, background="#356c69",
    )
"""

from __future__ import annotations

import copy
import numbers
import os
from collections.abc import Mapping, Set
from typing import Callable, Iterable, Iterator

from . import _files, _native
from ._bound import bind
from .color import css as color_text
from .compositor import is_maker
from .draw import Graphics
from .geometry import Transform
from .painter import Painter, extent
from .reconcile import pair

__all__ = [
    "Element", "Page", "Ref", "canvas", "column", "html", "image", "row", "text",
    "a", "article", "aside", "blockquote", "br", "code", "div", "em", "figcaption", "figure",
    "footer", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr", "li", "main", "nav", "ol",
    "p", "pre", "section", "small", "span", "strong", "sub", "sup", "table", "tbody", "td",
    "th", "thead", "tr", "ul",
]

# Properties whose numbers are numbers, not lengths.
_BARE = frozenset({
    "opacity", "z-index", "flex", "flex-grow", "flex-shrink", "order", "font-weight",
    "line-height", "aspect-ratio", "column-count", "tab-size", "orphans", "widows", "zoom",
    "scale", "grid-row", "grid-column", "grid-row-start", "grid-row-end", "grid-column-start",
    "grid-column-end", "fill-opacity", "stroke-opacity", "animation-iteration-count",
    "font-size-adjust",
})
_TIMES = frozenset({
    "transition-duration", "transition-delay", "animation-duration", "animation-delay",
})
_ANGLES = frozenset({"rotate"})

# What an element is given beside its declarations.
_GIVEN = frozenset({"key", "classes", "id", "attrs", "style", "ref"})


def _number(value: float) -> str:
    rounded = round(float(value), 4)
    return str(int(rounded)) if rounded == int(rounded) else repr(rounded)


def _property(name: str) -> str:
    """The CSS property a keyword argument names."""
    return name if name.startswith("--") else name.rstrip("_").replace("_", "-")


def _declaration(name: str, value) -> tuple[str, str]:
    """A keyword argument as a CSS property and its value text."""
    name = _property(name)
    return name, _value(name, value)


def _value(name: str, value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        raise TypeError(f"'{name}' takes CSS text or a number, not {value!r}")
    if isinstance(value, (int, float)):
        if name in _BARE or name.startswith("--"):
            return _number(value)
        if name in _TIMES:
            return _number(value) + "s"
        if name in _ANGLES:
            return _number(value) + "rad"
        return _number(value) + "px"
    if isinstance(value, Transform):
        return "matrix(" + ", ".join(_number(part) for part in value.coefficients) + ")"
    if isinstance(value, (tuple, list)):
        if name.endswith("color"):
            return color_text(value)
        return " ".join(_value(name, part) for part in value)
    raise TypeError(f"'{name}' takes CSS text, a number or a sequence of them, not {type(value).__name__}")


class Ref:
    """A handle on the element a description became, to ask where layout put it."""

    __slots__ = ("_page", "_node")

    def __init__(self) -> None:
        self._page = None
        self._node = None

    @property
    def mounted(self) -> bool:
        return self._node is not None

    @property
    def bounds(self) -> tuple[float, float, float, float] | None:
        """``(x, y, width, height)`` of the element's border box on the page, once laid out."""
        if self._node is None:
            return None
        return self._page.bounds(self._node)

    def style(self, property: str) -> str:
        """What a CSS property resolved to on the element, as CSS text."""
        if self._node is None:
            raise RuntimeError("the element is not on a page yet")
        return self._page.style(self._node, property)


class Element:
    """A description of one element of a page."""

    __slots__ = ("tag", "children", "key", "attributes", "style", "draw", "markup", "ref")

    def __init__(self, tag: str, *children, key=None, classes: str | Iterable[str] | None = None,
                 id: str | None = None, attrs: dict | None = None, style: dict | None = None,
                 ref: Ref | None = None, **properties):
        self.tag = tag
        self.children: tuple = tuple(_flatten(children))
        if key is not None:
            try:
                hash(key)
            except TypeError:
                raise TypeError(f"'key' takes a value a dict can hold as a key, such as a number or text, "
                                f"not {key!r}") from None
        self.key = key
        self.attributes: dict[str, str] = {}
        if attrs:
            self.attributes.update((str(name), str(value)) for name, value in attrs.items())
        if classes:
            self.attributes["class"] = classes if isinstance(classes, str) else " ".join(classes)
        if id is not None:
            self.attributes["id"] = id
        self.style: dict[str, str] = {}
        if style:
            for name, value in style.items():
                if value is not None:
                    self.style[name] = _value(name, value)
        for name, value in properties.items():
            if value is not None:
                name, value = _declaration(name, value)
                self.style[name] = value
        self.draw: Callable[[Graphics], None] | None = None
        self.markup: str | None = None
        self.ref = ref

    def replace(self, **declared) -> "Element":
        """This element with some declarations stated anew, and without those given as ``None``.

        For a kit that restyles what it is given: the element itself is
        left as it was, and the one answered shares its children and its
        ``ref``. Only declarations are stated anew. The key, the classes
        and the rest are given where the element is described.
        """
        for name in declared:
            if name in _GIVEN:
                raise TypeError(f"'{name}' is given to an element where it is described, not stated anew: replace() "
                                f"takes CSS declarations")
        replaced = copy.copy(self)
        replaced.attributes, replaced.style = dict(self.attributes), dict(self.style)
        for name, value in declared.items():
            if value is None:
                replaced.style.pop(_property(name), None)
            else:
                name, value = _declaration(name, value)
                replaced.style[name] = value
        return replaced

    def __repr__(self) -> str:
        return f"<{self.tag} {len(self.children)} children>"


def _flatten(children) -> Iterator:
    """Children as given, with lists and generators opened, ``None``, ``True`` and ``False`` dropped and numbers written out."""
    for child in children:
        if isinstance(child, Element):
            yield child
        elif child is None or child is True or child is False:
            continue
        elif isinstance(child, (str, int, float)):
            yield str(child)
        elif isinstance(child, (bytes, bytearray, memoryview, Mapping, Set)):
            raise TypeError(f"a child is an Element, text or a sequence of them, not {type(child).__name__}: "
                            + ("bytes are not text until they are decoded"
                               if isinstance(child, (bytes, bytearray, memoryview)) else
                               "a dict or a set holds no children in an order, so a list of its keys or values "
                               "is given instead"))
        elif isinstance(child, Iterable):
            yield from _flatten(child)
        else:
            raise TypeError(f"a child is an Element, text or a sequence of them, not {type(child).__name__}")


def _tag(tag: str) -> Callable[..., Element]:
    def make(*children, **properties) -> Element:
        return Element(tag, *children, **properties)

    make.__name__ = make.__qualname__ = tag
    make.__doc__ = f"A ``<{tag}>`` element."
    return make


a, article, aside, blockquote, br = map(_tag, ("a", "article", "aside", "blockquote", "br"))
code, div, em, figcaption, figure = map(_tag, ("code", "div", "em", "figcaption", "figure"))
footer, h1, h2, h3, h4, h5, h6 = map(_tag, ("footer", "h1", "h2", "h3", "h4", "h5", "h6"))
header, hr, li, main, nav, ol = map(_tag, ("header", "hr", "li", "main", "nav", "ol"))
p, pre, section, small, span, strong = map(_tag, ("p", "pre", "section", "small", "span", "strong"))
sub, sup, table, tbody, td, th, thead, tr, ul = map(
    _tag, ("sub", "sup", "table", "tbody", "td", "th", "thead", "tr", "ul"))


def row(*children, **properties) -> Element:
    """A box whose children sit side by side."""
    return Element("div", *children, **{"display": "flex", "flex_direction": "row", **properties})


def column(*children, **properties) -> Element:
    """A box whose children sit one under another."""
    return Element("div", *children, **{"display": "flex", "flex_direction": "column", **properties})


def text(text, **properties) -> Element:
    """A run of text with its own style."""
    return Element("span", str(text), **properties)


def canvas(draw: Callable[[Graphics], None], **properties) -> Element:
    """A box drawn on a graphics.

    ``draw(graphics)`` is called whenever the page is painted, with a
    graphics as large as the box layout gave the element, and what it
    draws sits in the page's paint order where the element does.
    """
    element = Element("div", **properties)
    element.draw = draw
    return element


def image(source, **properties) -> Element:
    """An image or a maker, stretched over a box that is its own size unless styled otherwise.

    A maker (a graphics, another page, a world) is painted whenever this
    page is, at the same time on the clock.
    """
    if not isinstance(source, _native.Image) and not is_maker(source):
        raise TypeError(f"image() shows an Image or a maker, not {source!r}")
    width, height = extent(source)
    return canvas(_Showing(source), **{"width": width, "height": height, **properties})


class _Showing:
    """Draws an image or what a maker makes over the whole of a graphics, the maker painted by ``painter``."""

    __slots__ = ("source",)

    def __init__(self, source):
        self.source = source

    def __call__(self, graphics: Graphics, painter: Painter) -> None:
        source = self.source
        shown = source if isinstance(source, _native.Image) else painter.content(source)
        if not isinstance(shown, _native.Picture):
            graphics.image(shown, 0, 0, graphics.width, graphics.height)
        else:
            graphics._stretch(shown, extent(source), graphics.width, graphics.height)


def html(markup: str, tag: str = "div", **properties) -> Element:
    """An element whose content is HTML markup, for prose with inline styling."""
    element = Element(tag, **properties)
    element.markup = markup
    return element


class _Mounted:
    """One node of the document and the description it was last given."""

    __slots__ = ("node", "source", "children")

    def __init__(self, node: int, source):
        self.node = node
        self.source = source
        self.children: list[_Mounted] = []


def _identity(source) -> tuple[bool, object]:
    """Who a described child is: its tag and key, or the kind of child it is."""
    key = None if isinstance(source, str) else source.key
    return (False, _kind(source)) if key is None else (True, (source.tag, key))


def _kind(source) -> str:
    return "#text" if isinstance(source, str) else source.tag


# The most whole units a page is wide or high: what the page engine takes.
_LARGEST = 2 ** 32 - 1


def _extent(name: str, value) -> int:
    """A page's width or height as the whole units it is laid out at, or a refusal naming it.

    A number is anything Python counts as one (a :class:`numbers.Number`),
    numpy's among them, but not a truth value.
    """
    refusal = f"a page's {name} is a number of units from 0 to {_LARGEST}, not {value!r}"
    if isinstance(value, bool) or not isinstance(value, numbers.Number):
        raise TypeError(refusal)
    try:
        amount = float(value)
    except OverflowError:
        raise ValueError(refusal) from None
    except (TypeError, ValueError):
        raise TypeError(refusal) from None
    if not 0.0 <= amount <= _LARGEST:
        raise ValueError(refusal)
    return int(amount)


# A described page measures every box to its border, so that a width is
# the width that is seen whatever the padding. A page made from HTML is
# left as CSS has it.
_DESCRIBED = "*, *::before, *::after { box-sizing: border-box; }"


class Page:
    """A document laid out and styled as CSS says, ``width`` by ``height`` units: a maker.

    Each is a whole number of units from 0 to 2³² − 1, a fraction of one
    left out; any other is refused naming it.

    On a page that is described, a box's ``width`` and ``height`` include
    its padding and border; a page made from HTML markup keeps CSS's own
    rule, where they do not.
    """

    def __init__(self, width: float, height: float, *, stylesheet: str | None = None,
                 markup: str | None = None):
        self._sheets: dict[str, int] = {}
        width, height = _extent("width", width), _extent("height", height)
        if markup is None:
            self._native = _native.Page(width, height)
            self.stylesheet(_DESCRIBED)
        else:
            self._native = _native.Page.from_html(markup, width, height)
        bind(self, self._native)
        self.width, self.height = self._native.size
        self._mounted: list[_Mounted] = []
        self._time = 0.0
        # Whether style and layout are as of the last description handed over.
        self._laid_out = False
        # Whether something was said of the page since it was last painted.
        self._altered = True
        if stylesheet:
            self.stylesheet(stylesheet)

    @classmethod
    def from_html(cls, markup: str | os.PathLike, width: float, height: float) -> "Page":
        """A page from HTML markup, or from the HTML file at a path, a relative one looked for beside the sketch's file first."""
        if not isinstance(markup, str) or not markup.lstrip().startswith("<"):
            try:
                path = _files.find(markup)
            except FileNotFoundError:
                path = markup
            if not isinstance(markup, str) or os.path.exists(path):
                with open(path, encoding="utf-8") as file:
                    markup = file.read()
        return cls(width, height, markup=markup)

    def stylesheet(self, css: str) -> None:
        """Adds a stylesheet; adding the same text again changes nothing."""
        if css not in self._sheets:
            self._sheets[css] = self._native.add_stylesheet(css)
            self._altered = True

    def resize(self, width: float, height: float) -> None:
        """Lays the page out at another size, of whole units: a fraction of one is left out."""
        self._native.resize(_extent("width", width), _extent("height", height))
        self.width, self.height = self._native.size
        self._altered = True

    # -- description to document ----------------------------------------

    def render(self, tree) -> None:
        """Makes the page's body match a description, changing only what differs."""
        described = list(_flatten([tree]))
        self._mounted = self._reconcile(self._native.root(), self._mounted, described)
        self._laid_out, self._altered = False, True

    def _reconcile(self, parent: int, old: list[_Mounted], new: list) -> list[_Mounted]:
        was, left = pair(old, new, lambda mounted: _identity(mounted.source), _identity)
        result: list[_Mounted] = []
        kept: set[int] = set()
        created: set[int] = set()
        for source, mounted in zip(new, was):
            if mounted is None:
                mounted = self._create(source)
                created.add(mounted.node)
            else:
                self._update(mounted, source)
                kept.add(mounted.node)
            result.append(mounted)

        for mounted in left:
            self._release(mounted)
            self._native.remove(mounted.node)

        survivors = [mounted.node for mounted in old if mounted.node in kept]
        if survivors == [mounted.node for mounted in result if mounted.node in kept]:
            # Nothing kept changed places, so only what is new is put in:
            # each before the node that follows it, from the end backwards.
            following = None
            for mounted in reversed(result):
                if mounted.node in created:
                    if following is None:
                        self._native.append(parent, mounted.node)
                    else:
                        self._native.insert_before(following, mounted.node)
                following = mounted.node
        else:
            for mounted in result:
                self._native.append(parent, mounted.node)
        return result

    def _create(self, source) -> _Mounted:
        if isinstance(source, str):
            return _Mounted(self._native.create_text(source), source)
        mounted = _Mounted(self._native.create_element(source.tag), source)
        for name, value in source.attributes.items():
            self._native.set_attribute(mounted.node, name, value)
        for name, value in source.style.items():
            self._set_style(mounted.node, source, name, value)
        if source.markup is not None:
            self._native.set_inner_html(mounted.node, source.markup)
        else:
            mounted.children = self._reconcile(mounted.node, [], list(source.children))
        if source.ref is not None:
            source.ref._page, source.ref._node = self._native, mounted.node
        return mounted

    def _update(self, mounted: _Mounted, source) -> None:
        before = mounted.source
        mounted.source = source
        if isinstance(source, str):
            if source != before:
                self._native.set_text(mounted.node, source)
            return
        for name in before.attributes.keys() - source.attributes.keys():
            self._native.remove_attribute(mounted.node, name)
        for name, value in source.attributes.items():
            if before.attributes.get(name) != value:
                self._native.set_attribute(mounted.node, name, value)
        for name in before.style.keys() - source.style.keys():
            self._native.remove_style(mounted.node, name)
        for name, value in source.style.items():
            if before.style.get(name) != value:
                self._set_style(mounted.node, source, name, value)
        if source.markup is not None:
            if source.markup != before.markup:
                self._release_children(mounted)
                self._native.set_inner_html(mounted.node, source.markup)
        else:
            if before.markup is not None:
                self._native.set_inner_html(mounted.node, "")
            mounted.children = self._reconcile(mounted.node, mounted.children, list(source.children))
        if before.ref is not None and before.ref is not source.ref:
            before.ref._page = before.ref._node = None
        if source.ref is not None:
            source.ref._page, source.ref._node = self._native, mounted.node

    def _set_style(self, node: int, source: Element, name: str, value: str) -> None:
        try:
            self._native.set_style(node, name, value)
        except ValueError as problem:
            raise ValueError(f"on <{source.tag}>: {problem}") from None

    def _release(self, mounted: _Mounted) -> None:
        if not isinstance(mounted.source, str) and mounted.source.ref is not None:
            mounted.source.ref._page = mounted.source.ref._node = None
        self._release_children(mounted)

    def _release_children(self, mounted: _Mounted) -> None:
        for child in mounted.children:
            self._release(child)
        mounted.children = []

    # -- document to picture --------------------------------------------

    def update(self, time: float = 0.0) -> None:
        """Resolves style and layout as of a time, then draws every canvas.

        CSS transitions and animations are sampled at ``time``, in seconds,
        which is the caller's clock and need not move forward evenly.
        """
        self._time = float(time)
        self._native.update(self._time)
        self._laid_out = True
        # What a maker the page shows is painted by: the frame at work, or with none one at the page's own time.
        painter = Painter.current(self._time)
        for mounted in self._canvases(self._mounted):
            bounds = self._native.bounds(mounted.node)
            if bounds is None or bounds[2] <= 0 or bounds[3] <= 0:
                continue
            graphics = Graphics(bounds[2], bounds[3])
            draw = mounted.source.draw
            if isinstance(draw, _Showing):
                draw(graphics, painter)
            else:
                draw(graphics)
            self._native.set_canvas(mounted.node, graphics._paint(Painter.at_work()))

    def _lay_out(self) -> None:
        """Brings style and layout up to the last description, at the time last painted, for a question."""
        if not self._laid_out:
            self._native.update(self._time)
            self._laid_out = True

    def _paint(self, painter) -> _native.Picture:
        self.update(painter.time if painter.told else self._time)
        self._altered = False
        return self.paint()

    def _wants(self, time: float) -> bool:
        # What a canvas of the page draws is not known before it has.
        return (self._altered or self.animating or time < self._time
                or next(self._canvases(self._mounted), None) is not None)

    def _canvases(self, mounted: list[_Mounted]) -> Iterator[_Mounted]:
        for item in mounted:
            if isinstance(item.source, str):
                continue
            if item.source.draw is not None:
                yield item
            yield from self._canvases(item.children)

    @property
    def animating(self) -> bool:
        """Whether the page will look different later with no change made to it."""
        return self._native.is_animating()

    def paint(self) -> _native.Picture:
        """The page as a picture, as of the last :meth:`update`."""
        return self._native.paint()

    def picture(self, tree=None, time: float = 0.0) -> _native.Picture:
        """Renders a description if one is given, and paints the page at ``time``, in seconds."""
        if tree is not None:
            self.render(tree)
        return Painter(time).content(self)

    # -- asking the document --------------------------------------------

    def bounds(self, selector: str) -> tuple[float, float, float, float] | None:
        """``(x, y, width, height)`` of the first element a CSS selector matches."""
        self._lay_out()
        node = self._native.query(selector)
        return None if node is None else self._native.bounds(node)

    def style(self, selector: str, property: str) -> str | None:
        """What a property resolved to on the first element a selector matches."""
        self._lay_out()
        node = self._native.query(selector)
        return None if node is None else self._native.style(node, property)

    def count(self, selector: str) -> int:
        self._lay_out()
        return len(self._native.query_all(selector))
