## Pages: `sigil.page`

A page is a tree of elements styled by CSS. An element is a function
call: `div(...)`, `p(...)`, `h1(...)`, `row(...)`, `column(...)` and the
other HTML tags. Children are positional: lists and generators among
them are opened in order, a string or a number is text, `None`, `True`
and `False` are nothing, and a dict, a set and bytes are refused, as
`sigil.elements` takes children. Keyword arguments are CSS declarations
with underscores for hyphens, and a bare number is pixels where the
property takes a length:

```python
column(h2("Title", font_size=26), p("Body"), gap=14, padding=24, border_radius=16,
       background="linear-gradient(135deg, #356c69, #172b36)")
```

A value CSS does not accept is refused where it was written, naming the
element, the value and the property. `classes`, `id`, `key`, `attrs`,
`style` and `ref` are the element's own. A `key` is any value a dict
can hold as a key, and another is refused where it is written. A
`sigil.page.Ref` passed as `ref` answers `bounds`, which is
`(x, y, width, height)`, and `style(property)` after layout. `element.replace(width=60, padding=None)`
is a copy of an element with some of its declarations stated anew and those
given as `None` taken back, and leaves the element as it was.

`sigil.page.Page` is the document and a maker. A sketch makes one in
`setup`, `Page(width, height, stylesheet=...)`, hands it the whole tree
with `page.render(tree)` in every `draw`, and shows it by returning it or
stacking it. A sketch that is a function makes one in its body and returns an
element that shows it, `box(image(page))`, by the `image` of `sigil.elements`. The page changes only where the tree does. Children keep
their identity by `key`, then by position, so CSS transitions run across
frames on the sketch's clock, from the frame the tree changed in.

- `sigil.page.canvas(draw, **style)` is an element drawn by
  `draw(graphics)` on a `sigil.Graphics` the size layout gave it.
- `sigil.page.image(source, **style)` shows an `Image`, or a maker (a
  graphics, another page, a world) painted at the page's time.
- `sigil.page.html(markup)` takes a fragment of HTML as written.
- A page answers questions about the tree it was last handed:
  `bounds(selector)`, `style(selector, property)` and `count(selector)`.
  `Page.picture(tree, seconds)` paints one on its own, and
  `Page.from_html` reads markup.

A page is a whole number of units each way, from 0 to 2³² − 1: a
fraction of one is left out, and a width or height that is not a number
in that range is refused naming it. On a described page a box's width
includes its padding and border. A page made from HTML keeps CSS's own
rule.

A page is laid out by the page engine, a library built apart from the
extension and carried beside it in the package's wheel.
`sigil.has_page_engine()` says whether it can be loaded. Without it, making a `sigil.page.Page`
raises `RuntimeError` with where
the engine was looked for and how to build it. It is looked for at the
file `SIGIL_PAGE_ENGINE` names, then beside the package's extension, then
where `cargo build --release` in `sigil/engines/blitz` puts it in a
checkout.

