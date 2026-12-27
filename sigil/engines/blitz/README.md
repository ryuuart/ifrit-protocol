# sigil-page-blitz

A page engine built on Blitz, as a dynamic library a program loads at run
time. Stylo parses and cascades the CSS, Taffy lays out blocks, flex and
grid, html5ever parses the markup, and Parley sets the text. The library
answers through the contract in `sigil-page-interface` and nothing else:
no Blitz type crosses, only that crate's C-layout values and function
tables.

It is built apart from the workspace because Cargo resolves one release
of `icu_segmenter` per build, and Blitz's Parley would otherwise fix the
Parley release of every crate in the workspace. Here it is its own
workspace root with its own `Cargo.lock` and `target/`, and nothing it
depends on reaches the workspace.

## Building

```sh
cargo build --release
```

from `sigil/engines/blitz`. The library lands at
`target/release/libsigil_page_blitz.so` on Linux
(`libsigil_page_blitz.dylib` on macOS, `sigil_page_blitz.dll` on Windows).
`cargo test --release` drives the exported table as a taker would. The
library is built again after a change here, to `sigil-page-interface` or
to `sigil-text`'s `src/installed.rs`.

## The export

One symbol a taker looks up, `sigil_page_engine`, the interface's `ENTRY`:
an `extern "C"` function returning a pointer to a static `Engine` whose
`version` is the interface's `VERSION`. The table lives as long as the
library stays loaded. Stylo exports a few `Servo_*` functions of its own;
no taker looks them up.

Every function in the table checks the pointers it is handed, reads text
arguments as UTF-8 (bytes that are not UTF-8 are a failure with a
reason), runs its body under `catch_unwind`, and on failure calls
`reply.text` once with the reason and returns false or null. A page whose
function panicked keeps the first reason: every later call on it fails
with it, and only `page_release` is honoured. Failures of a node verb
carry the same sentences on every call: "node N is not in this page",
"node N is text, not an element", "'S' is not a CSS selector", "the
document has no head to hold a style sheet", and the two of
`check_declaration`: "'P' is not a CSS property a page styles" and "'V'
is not a value 'P' takes".

## What crosses and what stays

The engine keeps the document, its fonts, the layout and the paint order.
The taker keeps everything drawn: the engine paints by calling the
taker's `Sink`, one call per fill, stroke, glyph run, blurred rectangle
and layer, and the taker records what it is told in its own vocabulary.

- **Fonts.** `fonts_create` makes a shared collection over the fonts
  installed on the machine; no font file is handed to the engine. A page
  is set with a clone of that collection, and pages share one source
  cache, so an installed font's file is loaded once while any page holds
  it. The face list markers are drawn in is added to the collection. A
  family name finds the same face in every process, the one `sigil-text`
  finds: that crate's own source, `src/installed.rs`, is
  compiled here against this build's Parley. On macOS the files of a family
  in which several faces share a width, a style and a weight stay mapped
  while the collection lives.
- **Glyph runs** name their font by its file's blob id. `file` is always
  the whole file, borrowed for the call.
- **Images** cross as Blitz holds them: RGBA or BGRA bytes, straight or
  premultiplied, named by the interface's constants, with the image blob's
  id as `identity`. The engine converts no pixels and keeps no cache; that
  is the taker's.
- **Canvases.** `page_set_canvas` gives an element a widget that paints a
  one-pixel marker image. When the painter meets the marker it calls
  `sink.canvas` with the element's node and the transform the marker was
  filled under, and the taker draws that canvas's picture there. The
  picture never crosses. `page_remove` reports, through one `reply.nodes`
  call, the canvases that went with the removed subtree, even when there
  were none.
- **Colours** cross in sRGB with straight alpha. A gradient's stops cross
  in the colour space they were written in, with their missing components
  as bits, and the gradient names the space it interpolates in.

## Limits

Each is reported through `sink.report` when a paint meets it, and the
rest of the page is drawn.

- `backdrop-filter` is not drawn.
- A CSS mask is not drawn; what it would mask is drawn whole, clipped to
  the shape the mask layer is given.
- Of CSS filters, `blur()` and `drop-shadow()` are applied, each as a
  layer; the others are not.
- A paint only one renderer can supply (a registered texture, a custom
  paint or a pattern) is not drawn.
- An image in a pixel format other than RGBA or BGRA is not drawn.

And without a report:

- On macOS a character no named family has can be drawn in another face
  from one process to the next, as `sigil-text`'s README says of its own
  text.
- An image paint continues past its edges as its horizontal extend says,
  along both axes; a differing vertical extend is not carried. Its
  sampling quality is not carried, and neither its sampler's alpha nor a
  glyph run's brush alpha fades it. A solid or gradient paint does fold a
  glyph run's brush alpha into its colours.
- An image whose bytes do not fill its width and height is not drawn.
- The fill rule of a clip or a layer's clip is not carried.
- There is no scripting and no network: a page is its nodes and its style
  sheets, and nothing named by URL is fetched.
- What Stylo reads and the layout or the painter has nothing for is taken and does nothing: `column-count: 2` is
  answered as `2` for a paragraph that stands in one column. It was meant to be reported, as a filter that
  is not drawn is. A test should assert that the page reports it. Until then look at the page
  and not at the style it answers.
- A transform in three dimensions leaves a box where it stood, flat and
  whole: `rotateY(60deg)`, with `perspective(300px)` before it or without,
  and `translateZ(100px)`, where `rotate(20deg)` turns it. Each was meant to
  be drawn, or to be reported as what the painter cannot do. A test should
  assert that a box under `rotateY(60deg)` is half as wide, or that the page
  reports the transform. Until then lay out the page flat and have a plane
  of a scene wear it.

## Threads and loading

A taker calls one page's functions, and those of the fonts it was made
with, from one thread at a time. Blitz keeps a Parley layout context in a
thread-local, one per thread that has laid out a page; Stylo keeps its
atoms and preferences in process-wide statics and its style sharing and
Bloom filters in thread-locals, and the SVG parser loads the machine's
fonts into a process-wide database the first time a page parses SVG,
and sets SVG text from those fonts. A
thread-local's destructor keeps the library mapped until that thread
exits.

## Fixing Blitz

A fix to Blitz, Stylo or Parley goes into a fork that this manifest pins,
never a copy of its source here and never a pull request to the
dependency's own repository.
