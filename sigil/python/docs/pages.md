# Pages: `sigil.page`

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

## Known limits

- `page.bounds(...)` of a `sigil.page.Page`, asked after `page.stylesheet(...)` or
  `page.resize(...)`, answers where the element was before, until the page is next drawn or
  updated. It was meant to lay the page out first, as it does after `page.render(...)`. A
  test should assert that the bounds asked straight after each are the new ones. Until then
  call `page.update(0)` between.
- The `bounds` of a `sigil.page.Ref`, asked straight after `page.render(...)`, are those of before, and `(0, 0, 0, 0)` the first time,
  until the page is next laid out, where `page.bounds(...)` lays it out and answers the new ones. The two were meant to agree. A test should
  assert that after each `render` they do, whichever is asked first. Until then call `page.update(0)` between.
- `Page.from_html("pages/one.html", ...)` where no such file is answers a page that shows
  those words, since what is no file is taken for markup. A name that was misspelt was meant
  to be refused, with where it was looked for. A test should assert that text with no `<` in
  it which names no file raises. Until then give a `pathlib.Path`, which is refused.
- `classes={"lit": False}` of an element of `sigil.page` is the class `lit`, since a dict is
  read as the list of its names. It was meant to be none, as for an element of `sigil.elements`. A test should
  assert that `page.div("a", classes={"lit": False})` has no class. Until then write
  `classes=["lit"] if lit else []`.
- A picture that a page names by an address is not drawn, and nothing is said: an `<img>` in `sigil.page.html(...)` or
  `Page.from_html(...)` keeps its room and is empty, and a `background` of `url(...)` shows nothing, be the address a path, one of `file:` or one of
  `data:`. It was meant to be drawn where the picture is on this machine, or to be reported, as a `backdrop-filter` is. A test should
  assert that a page with such an `<img>` shows the picture, or that the report names it. Until then show it by
  `sigil.page.image(io.image("harbour.png"))`, or draw it over the place that `page.bounds("img")` answers.
- In a page, CSS `backdrop-filter`, masks and filters other than blur and
  drop shadow are not drawn; see `crates/sigil-page`. An element of
  `sigil.elements` takes all three.
