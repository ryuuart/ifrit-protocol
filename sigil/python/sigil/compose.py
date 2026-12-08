"""Pages described as trees of elements.

An :class:`Element` is a description: a tag, children, attributes and CSS
declarations. It draws nothing. A :class:`Page` is where descriptions
become a laid out, styled document: each call to :meth:`Page.render`
changes the document only where the new description differs from the last
one, so a function that returns the whole tree at a time ``t`` can be
called every frame.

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

import os
from typing import Callable, Iterable, Iterator

from . import _native
from . import text as typesetting
from .color import css as color_text
from .draw import Pen
from .geometry import Transform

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


def _number(value: float) -> str:
    rounded = round(float(value), 4)
    return str(int(rounded)) if rounded == int(rounded) else repr(rounded)


def declaration(name: str, value) -> tuple[str, str]:
    """A keyword argument as a CSS property and its value text."""
    name = name if name.startswith("--") else name.rstrip("_").replace("_", "-")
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
        return _box(self._page.bounds(self._node))

    def style(self, property: str) -> str:
        """What a CSS property resolved to on the element, as CSS text."""
        if self._node is None:
            raise RuntimeError("the element is not on a page yet")
        return self._page.style(self._node, property)


class Element:
    """A description of one element of a page."""

    __slots__ = ("tag", "children", "key", "attributes", "style", "draw", "markup", "ref")

    def __init__(self, tag: str, *children, key=None, class_: str | Iterable[str] | None = None,
                 id: str | None = None, attrs: dict | None = None, style: dict | None = None,
                 ref: Ref | None = None, **properties):
        self.tag = tag
        self.children: tuple = tuple(_flatten(children))
        self.key = key
        self.attributes: dict[str, str] = {}
        if attrs:
            self.attributes.update((str(name), str(value)) for name, value in attrs.items())
        if class_:
            self.attributes["class"] = class_ if isinstance(class_, str) else " ".join(class_)
        if id is not None:
            self.attributes["id"] = id
        self.style: dict[str, str] = {}
        if style:
            for name, value in style.items():
                if value is not None:
                    self.style[name] = _value(name, value)
        for name, value in properties.items():
            if value is not None:
                name, value = declaration(name, value)
                self.style[name] = value
        self.draw: Callable[[Pen], None] | None = None
        self.markup: str | None = None
        self.ref = ref

    def styled(self, **properties) -> "Element":
        """This element with more declarations, for kits that restyle what they are given."""
        for name, value in properties.items():
            name, value = declaration(name, value)
            self.style[name] = value
        return self

    def __repr__(self) -> str:
        return f"<{self.tag} {len(self.children)} children>"


def _flatten(children) -> Iterator:
    for child in children:
        if child is None or child is False:
            continue
        if isinstance(child, Element):
            yield child
        elif isinstance(child, (str, int, float)):
            yield str(child)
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


def text(content, **properties) -> Element:
    """A run of text with its own style."""
    return Element("span", str(content), **properties)


def canvas(draw: Callable[[Pen], None], **properties) -> Element:
    """A box drawn by a pen.

    ``draw(pen)`` is called each frame with a pen as large as the box
    layout gave the element, and what it draws sits in the page's paint
    order where the element does.
    """
    element = Element("div", **properties)
    element.draw = draw
    return element


def image(source: _native.Image, **properties) -> Element:
    """An image stretched over a box that is the image's own size unless styled otherwise."""

    def draw(pen: Pen) -> None:
        pen.image(source, 0, 0, pen.width, pen.height)

    return canvas(draw, **{"width": source.width, "height": source.height, **properties})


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


def _box(edges) -> tuple[float, float, float, float] | None:
    """Left, top, right and bottom edges as ``(x, y, width, height)``."""
    if edges is None:
        return None
    left, top, right, bottom = edges
    return (left, top, right - left, bottom - top)


def _kind(source) -> str:
    return "#text" if isinstance(source, str) else source.tag


# A described page measures every box to its border, so that a width is
# the width that is seen whatever the padding. A page made from HTML is
# left as CSS has it.
_DESCRIBED = "*, *::before, *::after { box-sizing: border-box; }"


class Page:
    """A document laid out and styled as CSS says, ``width`` by ``height`` units.

    On a page that is described, a box's ``width`` and ``height`` include
    its padding and border; a page made from HTML markup keeps CSS's own
    rule, where they do not.
    """

    def __init__(self, width: float, height: float, *, fonts: typesetting.Fonts | None = None,
                 stylesheet: str | None = None, markup: str | None = None):
        self.fonts = fonts or typesetting.default_fonts()
        self._sheets: dict[str, int] = {}
        if markup is None:
            self.native = _native.Page(int(width), int(height), self.fonts)
            self.stylesheet(_DESCRIBED)
        else:
            self.native = _native.Page.from_html(markup, int(width), int(height), self.fonts)
        self.width, self.height = self.native.size
        self._mounted: list[_Mounted] = []
        self._time = 0.0
        self._frame = 0
        if stylesheet:
            self.stylesheet(stylesheet)

    @classmethod
    def from_html(cls, markup: str | os.PathLike, width: float, height: float, *,
                  fonts: typesetting.Fonts | None = None) -> "Page":
        """A page from HTML markup, or from the HTML file at a path."""
        if not isinstance(markup, str) or (not markup.lstrip().startswith("<") and os.path.exists(markup)):
            with open(markup, encoding="utf-8") as file:
                markup = file.read()
        return cls(width, height, fonts=fonts, markup=markup)

    def stylesheet(self, css: str) -> None:
        """Adds a style sheet; adding the same text again changes nothing."""
        if css not in self._sheets:
            self._sheets[css] = self.native.add_stylesheet(css)

    def resize(self, width: float, height: float) -> None:
        self.native.resize(int(width), int(height))
        self.width, self.height = self.native.size

    # -- description to document ----------------------------------------

    def render(self, tree) -> None:
        """Makes the page's body match a description, changing only what differs."""
        described = list(_flatten([tree]))
        self._mounted = self._reconcile(self.native.root(), self._mounted, described)

    def _reconcile(self, parent: int, old: list[_Mounted], new: list) -> list[_Mounted]:
        keyed: dict = {}
        loose: dict[str, list[_Mounted]] = {}
        for mounted in old:
            key = None if isinstance(mounted.source, str) else mounted.source.key
            if key is not None:
                keyed[(mounted.source.tag, key)] = mounted
            else:
                loose.setdefault(_kind(mounted.source), []).append(mounted)
        for queue in loose.values():
            queue.reverse()

        result: list[_Mounted] = []
        kept: set[int] = set()
        created: set[int] = set()
        for source in new:
            key = None if isinstance(source, str) else source.key
            if key is not None:
                mounted = keyed.pop((source.tag, key), None)
            else:
                queue = loose.get(_kind(source))
                mounted = queue.pop() if queue else None
            if mounted is None:
                mounted = self._create(source)
                created.add(mounted.node)
            else:
                self._update(mounted, source)
                kept.add(mounted.node)
            result.append(mounted)

        for mounted in old:
            if mounted.node not in kept:
                self._release(mounted)
                self.native.remove(mounted.node)

        survivors = [mounted.node for mounted in old if mounted.node in kept]
        if survivors == [mounted.node for mounted in result if mounted.node in kept]:
            # Nothing kept changed places, so only what is new is put in:
            # each before the node that follows it, from the end backwards.
            following = None
            for mounted in reversed(result):
                if mounted.node in created:
                    if following is None:
                        self.native.append(parent, mounted.node)
                    else:
                        self.native.insert_before(following, mounted.node)
                following = mounted.node
        else:
            for mounted in result:
                self.native.append(parent, mounted.node)
        return result

    def _create(self, source) -> _Mounted:
        if isinstance(source, str):
            return _Mounted(self.native.create_text(source), source)
        mounted = _Mounted(self.native.create_element(source.tag), source)
        for name, value in source.attributes.items():
            self.native.set_attribute(mounted.node, name, value)
        for name, value in source.style.items():
            self._set_style(mounted.node, source, name, value)
        if source.markup is not None:
            self.native.set_inner_html(mounted.node, source.markup)
        else:
            mounted.children = self._reconcile(mounted.node, [], list(source.children))
        if source.ref is not None:
            source.ref._page, source.ref._node = self.native, mounted.node
        return mounted

    def _update(self, mounted: _Mounted, source) -> None:
        before = mounted.source
        mounted.source = source
        if isinstance(source, str):
            if source != before:
                self.native.set_text(mounted.node, source)
            return
        for name in before.attributes.keys() - source.attributes.keys():
            self.native.remove_attribute(mounted.node, name)
        for name, value in source.attributes.items():
            if before.attributes.get(name) != value:
                self.native.set_attribute(mounted.node, name, value)
        for name in before.style.keys() - source.style.keys():
            self.native.remove_style(mounted.node, name)
        for name, value in source.style.items():
            if before.style.get(name) != value:
                self._set_style(mounted.node, source, name, value)
        if source.markup is not None:
            if source.markup != before.markup:
                self._release_children(mounted)
                self.native.set_inner_html(mounted.node, source.markup)
        else:
            if before.markup is not None:
                self.native.set_inner_html(mounted.node, "")
            mounted.children = self._reconcile(mounted.node, mounted.children, list(source.children))
        if before.ref is not None and before.ref is not source.ref:
            before.ref._page = before.ref._node = None
        if source.ref is not None:
            source.ref._page, source.ref._node = self.native, mounted.node

    def _set_style(self, node: int, source: Element, name: str, value: str) -> None:
        try:
            self.native.set_style(node, name, value)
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

    def update(self, seconds: float = 0.0, frame: int = 0) -> None:
        """Resolves style and layout as of a time, then draws every canvas.

        CSS transitions and animations are sampled at ``seconds``, which
        is the caller's clock and need not move forward evenly.
        """
        self._time, self._frame = float(seconds), frame
        self.native.update(self._time)
        for mounted in self._canvases(self._mounted):
            bounds = _box(self.native.bounds(mounted.node))
            if bounds is None or bounds[2] <= 0 or bounds[3] <= 0:
                continue
            pen = Pen(bounds[2], bounds[3], time=self._time, frame=frame, fonts=self.fonts)
            mounted.source.draw(pen)
            self.native.set_canvas(mounted.node, pen.finish())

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
        return self.native.is_animating()

    def paint(self) -> _native.Picture:
        """The page as a picture, as of the last :meth:`update`."""
        return self.native.paint()

    def picture(self, tree=None, seconds: float = 0.0) -> _native.Picture:
        """Renders a description if one is given, updates, and paints."""
        if tree is not None:
            self.render(tree)
        self.update(seconds)
        return self.paint()

    # -- asking the document --------------------------------------------

    def bounds(self, selector: str) -> tuple[float, float, float, float] | None:
        """``(x, y, width, height)`` of the first element a CSS selector matches."""
        node = self.native.query(selector)
        return None if node is None else _box(self.native.bounds(node))

    def style(self, selector: str, property: str) -> str | None:
        """What a property resolved to on the first element a selector matches."""
        node = self.native.query(selector)
        return None if node is None else self.native.style(node, property)

    def count(self, selector: str) -> int:
        return len(self.native.query_all(selector))
