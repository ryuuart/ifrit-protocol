# sigil-text

Fonts, and text set into lines of positioned glyphs.

Shaping, bidirectional reordering, font matching and line breaking are
Parley's. This crate is the adapter that makes text one more thing a
picture records:

- **`Fonts`** holds the faces a caller registered from bytes, and the
  machine's own when made with `Fonts::system`. `set_default` names the
  family text falls back to. One collection is shared with `sigil-page`,
  so a paragraph and a page resolve a family to the same face.
- A **`Paragraph`** is the comparable description: text, a `Style`, and
  `Span`s that restyle byte ranges with a `Partial`.
- A **`Layout`** is the result: `Line`s with their baselines, `Run`s the
  picture records as glyph runs, and `glyphs()`, each glyph's position
  and advance, so an author can draw them one at a time and move each.

`Layout::draw` records the whole layout into a picture under a transform.

## Boundary

The crate sets text; it does not decide what a heading is or where a
paragraph sits. Text inside a CSS page is set by the page's engine with
the same fonts, not through this crate.

## Known limits

- A span that starts or ends inside a character is not applied, and is
  reported once.
- A font file's bytes are the caller's to load.
