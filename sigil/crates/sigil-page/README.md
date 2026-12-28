# sigil-page

A document styled by CSS, laid out, set, and painted into a picture.

The document lives in a **page engine**: a dynamic library built apart
from this workspace, with its own lock file, and reached only through the
C-layout tables of `sigil-page-interface`. The engine in this tree is
`sigil-page-blitz`, under `engines/blitz`: Blitz, in which Stylo parses
and cascades the CSS, Taffy lays out blocks, flex and grid, and Parley
sets the text. Nothing the engine depends on is part of a build of this
crate. This crate loads the engine and makes a document one more source
of a `sigil_picture::Picture`, so one rasteriser serves a page and a graphics,
and a page is verified the way any picture is.

A **`Page`** is built and changed node by node (`create_element`,
`create_text`, `append`, `insert_before`, `remove`, `set_attribute`,
`set_style`, `set_text`), or made whole `from_html`. `add_stylesheet`
adds CSS. `update(seconds)` resolves style and layout at a time on the
caller's clock, which is what CSS transitions and animations run on;
`is_animating` says whether another moment would differ. `paint()`
returns the picture. A **`Node`** is the number the engine gave an
element or a run of text.

`set_canvas` gives an element a picture of its own, drawn inside its
content box: this is how a graphics sits in the flow of a page. The
engine lays out the box and says where it is painted; the picture stays
on this side, and goes when the element is removed. `query`, `bounds`
and `style` ask the laid-out document where an element is and what a
property resolved to.

`check_declaration` validates one property and value with the parser
that will later cascade it, so a caller can refuse a mistake where it was
written.

## The engine

`Page::new`, `Page::from_html` and `check_declaration` fail with a
sentence saying where the engine was looked for and how to build it when
it cannot be loaded; `available()` says beforehand whether it can. The
library is loaded once per process and never unloaded, since an engine
keeps thread-local and static state. It is looked for, in order:

1. at the file `SIGIL_PAGE_ENGINE` names; when the variable is set, a file
   there that cannot be loaded is the error and nothing else is tried;
2. in the directory a host named with `set_engine_directory`, which the
   Python package sets to its own;
3. in `engines/blitz/target/release` of this source tree, where
   `cargo build --release` in `sigil/engines/blitz` puts it.

The file is the platform's name for a library called `sigil_page_blitz`.
A library built against another version of the interface is refused with
both version numbers.

A verb that can refuse what it is given relays the engine's reason as its
error, word for word. A verb that cannot refuse, `paint` among them, fails
only when the engine is defective, and then panics with the engine's
reason.

## Painting

`paint` hands the engine a sink whose calls are recorded into a picture:
fills, strokes, glyph runs, blurred rectangles and layers, each value
converted by name from the interface's numbers, a number this side does
not know being a failure. A canvas element's place in the paint order is
where its picture is appended. Images are converted to straight RGBA once
per identity and kept for 120 paints after they were last drawn. A font
file the engine drew with is copied once per identity and kept by the
same rule, counting the paints of every page on the thread.

## Fonts

A page's text is set in the fonts installed on this machine, which the
engine finds by its own search. A style sheet names a family, which
finds the face `sigil-text` finds by that name; nothing hands a page a
font file. Pages made on one thread share one engine-side
set of fonts, made with the first and released after the last, so the
same text on two pages paints as pictures that compare equal.

A `Page` stays on the thread that made it.

## Boundary

A page holds no authoring model. What an element is, which keyword
arguments become which declarations, and how a description of a tree is
reconciled into node changes belong to the caller (`sigil.page`).

The crate's `unsafe` code is confined to the modules that cross into the
engine: the loader, the safe wrapper over the engine's table, and the
sink and reply functions the engine calls. Each of those functions
catches its own panics, so nothing unwinds into the engine.

## Known limits

Each is reported once when a page meets it, and the rest of the page is
drawn.

- `backdrop-filter` is not drawn.
- A CSS mask is not drawn; what it would mask is drawn whole.
- A bold in a family with no bold face is drawn in the regular one: the
  engine asks for no emboldening, though its font matching says where one is
  wanted, and `sigil-picture` can draw it.
- Of CSS filters, `blur()` and `drop-shadow()` are applied.
- A paint only one renderer can supply (a registered texture, a custom
  paint or a pattern) is not drawn.

Not reported: there is no scripting and no network. A page is its nodes and its
style sheets, a script is passed over, and nothing named by a URL is fetched, one of
`file:` or `data:` neither, so an `<img>` keeps its room and is empty.

Not reported, where it was meant to be: the engine draws no `<select>` and no
`<progress>`, and of an `<input type="range">` an empty frame, while a button, a
check box and a line of text are drawn. A test should assert that a page with
each of the three has something drawn for it or a report that names it. Until
then a slider is built of `<div>`s.

A limit that belongs to Blitz is fixed in a fork of Blitz pinned by the
engine, never in a pull request to Blitz's own repository, and not
worked around here.
