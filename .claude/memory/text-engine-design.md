---
name: text-engine-design
description: "DESIGN of the new sigil-text engine (2026-12-09): base crates, module map, core types and names, rules every implementing agent follows; read with text-engine-progress before briefing or continuing a stage"
metadata:
  type: project
---

The design I settled for the engine the owner asked for in [[text-engine-after-sigilweave-2026-12-09]]. Status of each stage is in [[text-engine-progress]]. An implementing agent is handed this file and one stage.

## What is being built

`sigil/crates/sigil-text` becomes a text engine of our own, after the pipeline of SigilWeave (C++, `apps/spell-circle-canvas/src/sigilweave`; its `README.md`, `FEATURES.md` and `reference/*.md` are canon, its sources are the specification of behaviour, its tests are what "one to one" is held against). The results must match SigilWeave's: the same words, widths, breaks, positions and features. The interface must not: it is designed fresh in Rust.

The engine over Parley still stands in `src/over_parley/` and the crate root re-exports it, so the Python surface and the sketches keep working while the new modules grow beside it as `pub mod`s. When the new engine carries everything the Python surface uses, the root switches over, the binding is rewritten and `over_parley/` and the Parley dependency are deleted. Do not edit `over_parley/` and do not build on it; copy what is useful out of it.

## The pipeline, one stage a directory

```
text + spans ─ paragraph::analysis ─► words (no font touched)
words        ─ shape (lazy, to a frontier) ─► shaped words, kept by content
flow         ─ layout::sequence ─► one indexed list of line intervals, fetched lazily
words+intervals ─ breaking (greedy | Knuth and Plass) ─► which words each interval takes
breaks       ─ place ─► runs positioned in their intervals
runs         ─ overflow (clamp, ellipsis) ─► Layout ─ paint ─► sigil_picture::GlyphRun
```

Rules of the pipeline, all taken from SigilWeave:

- **Analysis never touches a font.** Line-break opportunities, script runs, bidirectional levels and the word list come from the text and its settings alone.
- **Words are shaped apart, lazily, and kept by content.** A word is the text between two line-break opportunities that survive filtering; its trailing white space is measured apart; every hyphenation point makes a word of its own. A word is shaped only when a breaker first needs its width, so words past what the flow takes are never shaped. The shaper sees one segment at a time with no context across its edges. Shaped segments are shared (`Arc`) and kept in a cache keyed by everything the shaper read.
- **A line is not a rectangle.** A flow hands out, band by band, the intervals text may fill; each interval is one line slot. Both breakers and placement read geometry only through the flattened interval sequence.
- **A flow answers from the request alone.** It may be asked for the same band twice with different pitch. The trait takes `&self`, which is how that rule is enforced.
- **Everything a break decision needs is settled when a word is shaped**: advance, trailing glue, the shaped hyphen. A frame of the live composer is then arithmetic over the word list.
- **Paint never reshapes.** What the shaper reads (`ShapingStyle`) and what only the painter reads (`PaintStyle`) are separate types; the cache key is the first.

## Base crates (decided)

- Shaping: `harfrust` called directly, one segment a call (buffer, direction including top to bottom, script, language, features, a kept `ShapePlan`). Parley's engine cannot shape one word with chosen script and direction, and its reshaper works only against a whole shaped paragraph.
- Faces: `fontique` (released crate, not the fork) for the collection, family and attribute matching, fallback families and system fonts; `skrifa` for metrics and outlines; vertical metrics through `harfrust`/`read-fonts`.
- Unicode: `icu_segmenter` (line, grapheme, word, sentence; the dictionary line segmenter), `icu_properties` (script, script extensions, vertical orientation, East Asian width, general category, line-break class), `icu_casemap`, `icu_locale_core`; `unicode-bidi` for levels and visual order.
- Hyphenation patterns: the `hyphenation` crate behind our own `Hyphenator` trait.
- Shared values: `sigil_core::{Color, Error, Result}`, `sigil_picture::{Paint, Font, Glyph, GlyphRun, Picture, kurbo, peniko}`. `Font` is `peniko::FontData`. No type of ours stands beside one of these without its reason written next to it; where a shared type lacks something text needs, the shared crate grows.
- All are already in `sigil/Cargo.toml` and `crates/sigil-text/Cargo.toml`. An agent that needs another crate says so in its hand-back and adds it.
- The Parley fork is needed by nothing once `over_parley/` goes. It stays in the owner's repositories untouched.

## Values and units

- A position in text is a **byte offset into the paragraph's UTF-8 text** (`usize`; ranges are `Range<usize>`, end exclusive). SigilWeave counts UTF-16 units; translate when porting a test.
- A length the engine computes (advance, pen, measure, line height) is `f32`. A place on the page (an interval's origin and direction, a run's origin) is `kurbo::Point` / `kurbo::Vec2`. Shapes, transforms and strokes are kurbo's. y grows downward.
- A glyph inside a shaped segment is `sigil_picture::Glyph { id, x, y }`, its origin relative to the segment's start.

## Module map (the crate root reads as an outline, in pipeline order)

```
src/
  lib.rs            what each module is, in order
  unicode/          what Unicode says of a text; no font, no style
  style/            ShapingStyle, PaintStyle, Style, Partial, features and variations
  fonts/            Fonts: the faces, matching, fallback, metrics; FontSources
  shape/            one segment through the shaper; Shaped; the cache
  paragraph/        Paragraph: text, spans, settings; Word; analysis; lazy shaping; hyphenation and kinsoku seams
  flow/             Band, Interval, the Flow trait, the ready-made flows, Contour
  block/            a block's style: leading, spacing, indents, alignment, tabs, keeps
  breaking/         greedy; Knuth and Plass; balance; scores; kept break decisions
  place/            visual order, alignment, justification, emission of runs
  layout/           LayoutOptions, the interval sequence, the driver, Layout and its read-outs
  overflow/         line clamp, ellipsis
  frames/           a story threaded through frames, keeps, first baseline, distribution
  paint/            a layout drawn into a Picture; decorations; layers
  …                 initial letters, beside (ruby, warichu), queries, choreography: one directory each when their stage comes
  testing.rs        (tests only) the instrument faces and their known advances
```

One file holds one idea and is named for it: `flow/rectangle.rs`, `breaking/greedy.rs`, `place/justify.rs`. A file past roughly three hundred lines is two ideas. `mod.rs` holds the module's opening description and its `pub use` list, nothing else.

## Names and shapes (decided; an agent may refine a signature, never the vocabulary, and reports what it refined)

- **`Fonts`**: owns the collection and every cache that keys on a face. `new()`, `system()`, `register(bytes) -> Result<Vec<String>>`, `set_default(family) -> Result<()>`, `sources() -> &FontSources`. It has an identity and a revision that moves when a face is registered, so a paragraph shaped against other faces knows to start again.
- **`Face`**: a font file's face with its variation instance and a small id the caches key on (the reason it stands beside `Font`). Cheap to clone.
- **`Style { shaping: ShapingStyle, paint: PaintStyle }`**, **`Partial`** (every field optional; `Style::with(&Partial)`), **`Span { range, style: Partial }`**.
  - `ShapingStyle`: `family: Family` (`Default | Named(Arc<str>) | Generic(GenericFamily)`), weight, width and slant as fontique's attribute types, `size`, `letter_spacing`, `word_spacing`, `scale_x`, `language`, `features`, `variations`, `transform: TextTransform`, `vertical_form: VerticalForm`, `optical_kerning`.
  - `PaintStyle`: `fill: Paint`, `baseline_shift`, `decorations`, later `underlays`/`overlays`.
- **`Shaped`**: what the shaper made of one segment: `face`, `size`, `glyphs: Vec<Glyph>`, `advances`, `clusters` (byte offset in the shaped text), `advance`, `vertical`. Immutable, shared as `Arc<Shaped>`.
- **`Paragraph`**: owns its text, spans and settings (writing mode, base direction, line-break rules, kinsoku, hyphenator and limits, placeholders) and, privately, its words. Edits go through methods that mark what must be redone. Equality compares content. `words() -> &[Word]` is public. Break decisions kept for the live composer live in the paragraph too, so no global store and no identity counter is needed.
- **`Word`** is what analysis knows: `text: Range<usize>`, `space: Range<usize>` (trailing white space), `level`, what follows it (a mandatory break, a tab, a hyphen it would take if broken), `ideographic`, a placeholder index. **`ShapedWord`** is what shaping adds: `width`, `space_width`, its segments, its shaped hyphen. A paragraph holds them as two parallel lists; the second is as long as the shaped frontier, so "not shaped yet" is the slice's length and never a zero or an `Option`. `paragraph.shape_to(&mut fonts, count) -> &[ShapedWord]`.
- Everything that decides where a text may break belongs to the `Paragraph` (line-break rules, soft hyphens on or off, the hyphenator and its limits, kinsoku), never to the layout options; a layout's hyphenation options are only the rules a breaker applies (penalty, zone, consecutive limit, last word, on or off for a block). `WritingMode` on a paragraph is `Horizontal | Vertical`; which way columns stack is the flow's business.
- One language type in every public signature: `icu_locale_core::LanguageIdentifier`, re-exported at the crate root. `Fonts` turns it into what its crates need, once.
- **`flow::Band`** (the request: `index`, `start`, `depth`, `ascent`, `block`, `line_in_block`), **`flow::Interval`** (an enum: `Straight { origin, direction, length }` or `Curved { contour, start, wrap, scale, length }`, with `length()` and `place(pen, …) -> point and tangent`), **`trait Flow { fn band(&self, &Band) -> Option<Vec<Interval>>; fn uniform(&self) -> bool }`** where `None` is the end of the flow and an empty list is a band with no room.
  - Ready-made: `impl Flow for kurbo::Rect` (lines stacked down a rectangle; an unbounded column is a rectangle with an infinite bottom), `Columns(Rect)` (vertical columns right to left), `Exclusions` (a rectangle with shapes cut out, along `Axis::Lines` or `Axis::Columns`), `LineSet` (intervals given outright), `Outline` (band *i* is contour *i* of a path).
- **`Breaking`**: `Greedy | Optimal(KnuthPlass { tolerance, minimum_interval, candidates })`. **`LayoutOptions`** groups by concern (`breaking`, `live`, `block` and per-block overrides, `overflow`, `frame`, line edges); it is built with struct update syntax over `Default`.
- **`BlockStyle`** is the style of one block (the words between two mandatory breaks): `align: Align`, `line_height: LineHeight` (`Face | Multiple(f32) | Absolute(f32) | Grid(f32) | SizeMultiple(f32)`), spacing before and after, `Indent`, `Justification`, `Hyphenation`, tab stops, `Keeps`, balance.
- **`Layout`**: plain data, comparable with `==`: `lines` (each with its interval, word and text ranges, natural width, score, whether it ends in a hyphen), `runs` (each with its `Arc<Shaped>`, origin, text range, word, line, pen, advance, fit, and what kind of run it is), `overflow: Option<usize>` (first word not placed), whether an ellipsis was set, how many blocks were degraded or reused. Tests read it directly; there is no separate reading type.
- Entry points: `paragraph.layout(&mut fonts, &flow, &options) -> Layout` and `paragraph.layout_from(word, …)` to resume in the next frame.
- A run names the text it covers, and paint is looked up by text position when drawn, so a layout never holds an index into a span list that can move. A boundary between spans that differ only in paint does not cut a shaped segment.
- Per-glyph read-outs (rest position, advance, cluster, word, line, tangent) are also given as flat parallel arrays, so numpy takes them without an object a glyph and a device kernel could take them unchanged.
- `Result` (`sigil_core::Result`) where something can fail: a face that does not parse, a family that is not registered, a language with no patterns. A layout does not fail; it reports what did not fit.

Names follow the repository: full words, no invented abbreviations, a name says what it acts on. No `get_` prefixes, no out-parameters, no boolean pairs where an enum says it.

## Where this engine departs from SigilWeave on purpose

Results match except where SigilWeave's code contradicts its own documentation; there the documented intent is built and the difference is written into the crate's `PARITY.md`. Each of these was confirmed by a second reading of the C++ (2026-12-09) and is entered in `apps/spell-circle-canvas/FINDINGS.md` with the test that would show it; none is covered by a SigilWeave test:

- a hyphen break a block's rules refuse (the consecutive limit, the last word of a block) is not taken: the whole word goes to the next line, as with the zone; SigilWeave hides the hyphen and still ends the line inside the word, under both breakers;
- "the last word of a block may not be broken" protects every hyphenation point of that word, not only its last;
- a block whose hyphenation is off, and a block degraded to the greedy breaker, break at no hyphenation point (SigilWeave decides the opportunities from the layout-wide setting only);
- Knuth and Plass scores a block's last line against the measure less the last-line indent;
- the last line a frame holds of a block that continues is not the block's last line (SigilWeave's settled optimizing breaker sets it as one);
- a block resumed in the next frame does not take the first-line indent again (its bands are asked for as lines after the first);
- kept breaks are decided at the whole pixel below the measure, so they are never reused at a measure narrower than they were made for; a kept list is placed from the interval the block starts at now (SigilWeave keeps absolute interval indices); the key holds everything a break decision reads, the mojikumi table and tsume included;
- the ellipsis is fitted to the interval of the last placed line, not the flow's last interval;
- hanging at a line's end asks about the drawn hyphen when the line ends in one;
- a word exactly as long as its two letter limits together is offered to the hyphenator (built in `hyphenation::Limits`);
- a character no script claims answers Common (built in `unicode::script_of`);
- a typed soft hyphen is no glue: word spacing adds nothing between two pieces of one word (SigilWeave shapes the soft hyphen as the glue's text and adds the style's word spacing to it; read by me in `ParagraphShaping.cpp`, entered in the findings);
- an exclusion's margin covers the edge that closes an open sub-path (built in `flow`).

Read and found not to be defects, so nothing departs: case mapping passes the span's language (only an untagged span differs: the process's locale there, the root locale here); the bidirectional fast path agrees with the full algorithm when the text holds explicit left-to-right controls. Undetermined: whether the strike-out metric names the band's top or bottom (the face's table says the top of the stroke; build that in the decoration stage).

Accepted and shared with SigilWeave: no kerning or ligature across a word's edge, including an untaken hyphenation point; bidirectional reordering is by word, with the glue of the visually left word; tab stops on straight left-to-right horizontal intervals only. A word that carries punctuation ("hyphenation,") gets no pattern points, in SigilWeave's hyphenator and in both of ours; nothing in SigilWeave documents another intent, so it is kept for parity and listed for the owner to decide (TeX hyphenates the run of letters).

Different by design: a boundary between spans that differ only in paint does not cut a shaped segment, where SigilWeave cuts at every span boundary and so loses the kerning pair or ligature under a colour change. In realtime work a paint boundary moves through the text frame by frame; were it to cut, a word's width, and with it the line breaks, would move with the colour. A ligature that straddles a paint boundary takes the paint of its first character. On the instrument faces the results are the same unless a boundary splits a ligature.

Different by choice of crate: the stock hyphenation tables are the `hyphenation` crate's (SigilWeave ships an English table of its own that it calls a subset of the TeX one; it is not, about one word in twelve of a sample breaks at a point the full table does not give, so stock English points differ; SigilWeave's table still loads through `hyphenation::Patterns` and gives SigilWeave's points); segmentation is ICU4X where SigilWeave uses ICU4C.

## Rules for an implementing agent

- **Read first**: this file, `sigil/README.md` (the rules new work follows), the repository `CLAUDE.md` (documentation conventions), then the SigilWeave sources and tests your stage names. The C++ is the specification; port behaviour, constants and tolerances exactly, and port every deterministic test of your stage (those on the instrument faces), translating offsets to bytes. A test that needs a machine's own face is not ported.
- **Instrument faces** are `sigil/assets/fonts/*.ttf`, byte-identical to SigilWeave's. `Sans.ttf`: 1000 units an em, letters 600, punctuation 400, space 300, hyphen 400, ascent 800, descent 200, x-height 500, capitals 700, an `ffi` ligature and tabular figures. At 16 px a letter is 9.6, a space 4.8, a hyphen 6.4.
- **Write Rust, not C++ in Rust**: enums that carry data, `Option` and `Result`, iterators and slices, ownership in place of identity keys, traits for seams, `impl` blocks beside the type. No `unsafe` (the workspace denies it).
- **One idea a file**, opening with `//!` lines that say what the file is to someone who has read nothing else. Every public item documented. A complicated algorithm is labelled in line as numbered steps, each saying what it does and why in plain words.
- **Comments describe the code beside them**: no citations (no section numbers, no "as SigilWeave does"), no measurements, no history, no mention of this campaign. The one marker allowed is `workaround:` above a place that compensates for a defect in a dependency.
- **Tests**: a small test of one file's idea sits in that file; a ported suite for a module goes in `src/<module>/tests/<name>.rs` behind `#[cfg(test)] mod tests;`. A test states one promise in its name. A table is one test. No timing in tests.
- **Build only your crate**: from `sigil/`, `cargo +1.97.1 test -p sigil-text` (with `SIGIL_NO_GPU=1`) and `cargo +1.97.1 clippy -p sigil-text --all-targets -- -D warnings`. Do not build Python, sketches or other crates unless your stage says so. Use the default target directory inside your worktree.
- **Commit early and often** on your branch in your worktree, by explicit path (`git commit --only -m <message> -- <paths>`), never amend, reset or rebase. Your session can be cut off without warning; uncommitted work is lost. Do not push.
- **Hand back**: what was built (files, public names with one line of why each is shaped as it is), which SigilWeave tests were ported and pass, every place results differ from SigilWeave and why, every limit, and anything in SigilWeave that looked like a defect. State plainly what you did not verify. Do not claim a limit you did not probe.
