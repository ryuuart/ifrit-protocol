# sigil-page

A document styled by CSS, laid out, set, and painted into a picture.

The engine is Blitz: Stylo parses and cascades the CSS, Taffy lays out
blocks, flex and grid, Parley sets the text. This crate is the adapter
that makes a document one more source of a `sigil_picture::Picture`, so
one rasteriser serves a page and a pen, and a page is verified the way
any picture is.

A **`Page`** is built and changed node by node (`create_element`,
`create_text`, `append`, `insert_before`, `remove`, `set_attribute`,
`set_style`, `set_text`), or made whole `from_html`. `add_stylesheet`
adds CSS. `update(seconds)` resolves style and layout at a time on the
caller's clock, which is what CSS transitions and animations run on;
`is_animating` says whether another moment would differ. `paint()`
returns the picture.

`set_canvas` gives an element a picture of its own, drawn inside its
content box: this is how a pen's drawing sits in the flow of a page.
`query`, `bounds` and `style` ask the laid-out document where an element
is and what a property resolved to.

`check_declaration` validates one property and value with the parser
that will later cascade it, so a caller can refuse a mistake where it was
written.

A page's text is set in the fonts installed on this machine. Every page
made on one thread shares one collection over them, so the same text on
two pages paints as pictures that compare equal. A style sheet names a
family; nothing hands a page a font file.

## Boundary

A page holds no authoring model. What an element is, which keyword
arguments become which declarations, and how a description of a tree is
reconciled into node changes belong to the caller (`sigil.compose`).

## Known limits

Each is reported once when a page meets it, and the rest of the page is
drawn.

- `backdrop-filter` is not drawn.
- A CSS mask is not drawn; what it would mask is drawn whole.
- Of CSS filters, `blur()` and `drop-shadow()` are applied.
- A paint only one renderer can supply (a registered texture, a custom
  paint or a pattern) is not drawn.
- There is no scripting and no network: a page is its nodes and its
  style sheets.

A limit that belongs to Blitz is fixed in a fork of Blitz and offered
upstream, not worked around here.
