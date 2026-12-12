# sigil-page-interface

The one definition of what crosses between a page engine built as its own
dynamic library and the program that loads it, its taker. Two separately
built Rust binaries share no Rust types, so everything here is C-layout
data and C-ABI function pointers. Both halves compile this crate from the
same source; a disagreement about a field is a compile error.

- **`Engine`** is the table an engine returns from its one exported symbol,
  `ENTRY` (`ENTRY_SYMBOL` for a symbol lookup), typed `Entry`: fonts, pages,
  the edits a page takes, the questions it answers, its paint, and
  `check_declaration`.
- **`Sink`** is what an engine calls while it paints: fills, strokes, glyph
  runs, blurred rectangles, layers, the place a canvas element's picture
  goes, and reports of what it does not draw.
- **`Reply`** is how an engine hands back text and node lists: it calls the
  taker with its own memory, and the taker copies what it keeps.
- The values those carry: `Bytes`, `Transform`, `Color`, `Path`, `Paint`,
  `Gradient`, `Stop`, `Image`, `Stroke`, `Font`, `Glyph`, `GlyphRun`,
  `Layer`, `Filter`, `BlurredRectangle`, and the named numbers of every
  enumeration among them. `Fonts` and `Page` are opaque, held only as
  pointers.

It owns the layout and the meaning of what crosses, and nothing else. It
has no dependencies, holds no unsafe code and reads through no pointer:
each half reads what it is handed and converts it into its own types.

## The rules both halves follow

- **Borrowed for the length of the call.** A pointer handed across is
  valid only until the call it was handed to returns. A receiver that keeps
  something copies it.
- **Neither side frees the other's memory.** The engine releases `Fonts`
  and `Page` through its own `fonts_release` and `page_release`; the
  taker's `Sink` and `Reply` see only the engine's borrowed memory.
- **A pointer paired with a length is never null**, even when empty. A
  pointer that stands alone is null only where its field says what null
  means.
- **Enumerations cross as numbers** with the names this crate gives them.
  The numbers are this crate's own: each half converts with an explicit
  `match`, never by casting another crate's discriminant, and an unknown
  number is reported, not used.
- **Identities.** An `Image` or `Font` carries a number that is the same on
  every call for the same bytes, so the taker converts each once. The
  numbers are the engine's own.
- **Failure is reported, not unwound.** A function that fails returns false
  or null after calling `reply.text` once with the reason. No function
  unwinds across the boundary: an engine catches a panic and reports it,
  and fails every later call on that page with the same reason.
- **The version is checked first.** The table's `version` must equal
  `VERSION`; a taker refuses any other and reads nothing past it.
  `VERSION` is a fingerprint of every declaration in this crate's
  source, comments and spacing aside, so an engine built from any other
  state of the interface carries another number and nothing is bumped by
  hand.
- **One symbol.** An engine library exports `ENTRY` and nothing else the
  taker looks up.
