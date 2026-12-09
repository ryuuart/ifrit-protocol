# sigil-text

Fonts, and text set into lines of positioned glyphs.

Shaping, bidirectional reordering, font matching and line breaking are
Parley's. This crate is the adapter that makes text one more thing a
picture records:

- **`Fonts`** is the fonts installed on this machine, searched when it
  is made. `families` lists them and `has` asks about one. A style names
  a family, and a generic name such as `sans-serif` resolves the way the
  machine resolves it.
- A **`Paragraph`** is the comparable description: text, a `Style`, and
  `Span`s that restyle byte ranges with a `Partial`.
- A **`Layout`** is the result: `Line`s with their baselines, `Run`s the
  picture records as glyph runs, and `glyphs()`, each glyph's position
  and advance, so an author can draw them one at a time and move each.

`Layout::draw` records the whole layout into a picture under a transform.

## Boundary

The crate sets text; it does not decide what a heading is or where a
paragraph sits. Text inside a CSS page is set by the page's engine with
the same machine's fonts, found by that engine's own search, not through
this crate.

## Known limits

- A span that starts or ends inside a character is not applied, and is
  reported once.
- A font is found only when it is installed on the machine; nothing
  registers a font file.
- The tests name the family `Sigil Instrument Sans`, which the
  workspace's `assets/fonts/install.py` installs.
