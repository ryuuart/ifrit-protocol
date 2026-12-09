# Stage 5b: a layout drawn, measured and read out

You are building one stage of a text engine in Rust: the crate `sigil-text` in the workspace under `sigil/`. Before you: Unicode analysis, flows, styles, faces, the shaper, hyphenation, `Paragraph` (words, shaped lazily), and the layout core (blocks, the interval sequence, the greedy breaker, placement, `Layout`). Your stage is everything that reads a finished `Layout`: drawing it into a `sigil_picture::Picture`, line and column metrics, placeholder rectangles, outlines, and the per-glyph read-out that animation and the Python surface take. Two other stages run beside you from the same commit, each in its own worktree: justification with the ellipsis (`place/`, `overflow/`; it also teaches the layout's glyph walk to read a run's fit) and the optimizing breaker (`breaking/optimal/`). Stay out of their files. You should need to change no existing file except `lib.rs`, `layout/mod.rs` and, for an accessor, `paragraph/`; say in your hand-back every line you changed outside your own files.

## Where you work

- Worktree: `/home/user/wt/paint`, branch `text/paint`. Work only there. Use absolute paths; the shell's directory drifts between calls.
- Crate: `/home/user/wt/paint/sigil/crates/sigil-text`. From `/home/user/wt/paint/sigil`: `SIGIL_NO_GPU=1 cargo +1.97.1 test -p sigil-text` and `cargo +1.97.1 clippy -p sigil-text --all-targets -- -D warnings`. Always `cargo +1.97.1`. docs.rs is blocked; read a dependency's source under `~/.cargo/registry/src/*/`.
- Commit early and often by explicit path: `git -C /home/user/wt/paint commit --only -m "<message>" -- <paths>` (`git add` new files first). Never amend, reset or rebase. Do not push. End each message with `Co-Authored-By: Claude <noreply@anthropic.com>`. Your session can be cut off without warning and uncommitted work is lost: commit each file group as soon as it builds and its tests pass.

## Read first, in this order

1. `/home/user/wt/paint/.claude/memory/text-engine-design.md`: the design of the whole engine and the rules every implementing agent follows. Binding: the pipeline rules, units (byte offsets into UTF-8, `f32` lengths, kurbo points), one idea a file, the documentation conventions, where tests go, the hand-back format.
2. `/home/user/wt/paint/.claude/memory/text-engine-consumers.md`: who reads a layout today (the Python binding, `sigil.text`, the sketches) and what each asks of it. Everything it lists under "What this asks of the new engine" that reads a finished layout is yours.
3. `/home/user/wt/paint/CLAUDE.md` (documentation conventions), `/home/user/wt/paint/sigil/README.md`, and `/home/user/wt/paint/sigil/crates/sigil-picture/` (`Picture`, `Op`, `GlyphRun`, `Glyph`, `Paint`, how a glyph run is replayed on the CPU, so you know what one run costs and what its transform and glyph transform mean).
4. What exists in the crate and you build on: all of `src/layout/` (`Layout`, `Line`, `Run`, the glyph walk), `src/flow/interval.rs` and `src/flow/contour.rs`, `src/paragraph/` (`style_at`, `spans`, `placeholders`, `strut_at`), `src/style/paint.rs`, `src/fonts/` (`Face`, metrics, how an outline is read through `skrifa`), `src/shape/shaped.rs`.
5. The old engine, `src/over_parley/` (do not edit it or build on it): how it draws (`draw`, batching, a turned or curved run), numbers words and clusters for the caller (`units.rs`), gives outlines, places a set line along a path (`along`), and what `crates/sigil-python/src/text.rs` re-implements on top of it (a draw with a paint or stroke override, one glyph drawn alone, glyphs drawn under their own transforms): that logic belongs in this crate now.
6. The specification, SigilWeave (C++), under `/home/user/wt/paint/apps/spell-circle-canvas/src/sigilweave/`:
   - `paint/Paint.cpp` and `include/sigilweave/paint/Paint.h` (the plain draw, the batched draw and its buckets, what a turned run does), `include/sigilweave/kit/GlyphBuckets.h`
   - `layout/LayoutMetrics.cpp` (line metrics, column metrics, placeholder rectangles), `layout/GlyphOutline.cpp`, `include/sigilweave/layout/{ParagraphLayout,PositionedRun,GlyphOutline}.h`
   - `choreograph/Choreograph.cpp` with `include/sigilweave/choreograph/{PlacedGlyph,GlyphBatches}.h` (the per-glyph walk a choreography reads: rest position, cluster, word, line)
   - `decoration/Decoration.cpp`, `include/sigilweave/{style,decoration}/Decoration.h`, `include/sigilweave/advanced/DecorationRects.h` (only if you reach decorations, below)
   - tests `layout/test/LayoutTest.cpp` (`LineMetricsQuery`), `PlaceholderTest.cpp` (the rectangle cases), `paint/test/*`, `choreograph/test/*`, `decoration/test/*`: port every deterministic case on the instrument faces that reads what you build; a case that compares pixels through Skia is not ported, its promise is restated over the `Picture`'s operations.

The C++ is the specification of behaviour. It is not the specification of the interface. The owner of this code said so directly: do not lean into C++ conventions, make ergonomic choices, share the workspace's types.

## What the layout stage built, which you read

<<LAYOUT>>

## Rules of this stage

- **Every glyph position comes from the layout's one glyph walk.** Do not compute where a glyph stands anywhere else: the stage beside you is teaching that walk to read a run's fit (letter spacing, glyph scale, cluster spacing), and everything you build must follow it with no change. A run with a glyph scale other than one draws its glyphs scaled along the line: read `Run::fit` for it where you build a `GlyphRun` (the field is declared; treat a plain fit as today).
- **Paint is looked up by text position when drawn**, from the paragraph handed to the draw, never stored in the layout: a paint-only edit (`Paragraph::set_paint`) shows in the next draw with no layout. A boundary between two paints can fall inside a run; split there by cluster (a glyph takes the paint of the text position its cluster starts at; a ligature that straddles a boundary takes the paint of its first character). If the paragraph lacks a cheap way to walk the paint changes over a text range, add a small accessor beside `Paragraph` and say so.
- **A layout does not fail and holds no reference**: everything you add is a method on `Layout` (or a free function over `&Layout` and `&Paragraph`) returning plain data.
- **The Python surface must not need logic of its own**: whatever `crates/sigil-python/src/text.rs` computes today beyond converting types has a method here.

## What to build

### `paint/`: a layout into a `Picture`

- `Layout::draw(&self, paragraph: &Paragraph, picture: &mut Picture, draw: &Draw)` with `Draw { transform: Affine, fill: Option<Paint>, stroke: Option<Stroke> }` over `Default` (an override replaces every span's fill; a stroke strokes the outlines). Refine the shape if a better one reads more plainly; say what you chose.
- **Batched as SigilWeave's batched draw is**: straight, unturned runs merge into one `GlyphRun` a bucket of (face with its variation coordinates, size, scale, paint, stroke), buckets in the order they first appear; a run on a turned straight interval is one `GlyphRun` under a rotation; a run on a curved interval is a `GlyphRun` a glyph under that glyph's own rotation. A placeholder draws nothing. Baseline shift moves a run's glyphs off the baseline at draw time (it is paint).
- **One glyph, and glyphs under their own transforms**: `draw_glyph` (one glyph of one run under a transform, with a paint override) and a draw of a list of placed glyphs (`run`, `index`, an `Affine` that takes the glyph from its own origin to the page, an optional paint), plus the read-out that gives each glyph's rest transform, so that drawing every glyph at its rest transform paints what `draw` paints. This is what per-glyph animation is built on.
- **Outlines**: the outline of one glyph at its place, and of the whole layout, as `kurbo::BezPath` in the layout's coordinates, turned and curved runs included; a glyph with no outline (bitmap, colour) is absent.
- **Along a path after layout**: given a set line and a `flow::Contour` with a start offset, the transform of every glyph set along that contour (what `along` gives today).

### `layout/`: what a finished layout says of itself (new files; one idea each)

- **Line metrics**: for every line, its text range, baseline, top, bottom, left edge and width in page coordinates, the tallest ascent and deepest descent of what it holds; **column metrics** for vertical text. Port `LayoutMetrics.cpp` exactly, including what it leaves out (turned and curved lines) and say whether `Line` as data lets you answer more than the C++ does; answer more where it is free.
- **Extent**: the width and height of what was placed (what the Python surface reports as `width` and `height`), and the first baseline.
- **Placeholder rectangles**: where each inline slot landed, by its index, with its line.
- **The per-glyph read-out**, as one table of flat parallel arrays (one entry a glyph in draw order; `numpy` takes each array whole and a device kernel could take them unchanged): run, index within the run, line, the byte offset its cluster starts at, the cluster's number, the word's number, x, y, the tangent, the advance. **Cluster and word numbers are the caller's**: clusters count in text order across the layout; words are the text's words as a reader counts them (`over_parley/units.rs` is the behaviour to keep: white space separates, a hyphenation point does not), not the engine's break units. Also give the same as an iterator of small structs for Rust callers.

### Decorations (only when everything above is done, tested and committed)

Underline, strike-through, overline and highlight bands from `PaintStyle::decorations`: port `decoration/Decoration.cpp` (the band rectangles a line of runs gives, thickness and offset from the face, continuous across runs of one decoration, skip-ink left as a named gap unless it is short). The face's strike-out metric names the top of the stroke. Drawn beneath (highlight) and above (the others) the glyphs by `draw`.

## Tests

Ported cases as named above, and your own, one promise a test, on the instrument faces: one bucket for a layout of one face and paint, two for two paints, in order of first appearance; a paint boundary inside a run splits it at a cluster; a paint-only edit changes the next draw and not the layout; drawing every glyph at its rest transform gives the operations' glyphs where `draw` puts them; the read-out's arrays are parallel and its positions equal the walk's; word numbers over a hyphenated word; line metrics of a two-size line; a turned and a curved run draw with the rotation the walk gives.

## Hand back (your final message)

As the design note says: files and what each is; every public name with one line on why it is shaped so; each ported test and whether it passes; every place results differ from SigilWeave and why; every limit, probed; anything in SigilWeave that reads like a defect (file and line); the lines you changed outside your own files; commit hashes. Then, for the flip of the Python binding: which method serves each thing `crates/sigil-python/src/text.rs` does today. State plainly what you did not verify.
