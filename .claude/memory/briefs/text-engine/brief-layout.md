# Stage 5: blocks, the interval sequence, the greedy breaker, placement, `Layout`

You are building one stage of a text engine in Rust: the crate `sigil-text` in the workspace under `sigil/`. Before you: Unicode analysis, flows, styles, faces, the shaper, hyphenation, and `Paragraph` (text and spans into words, words shaped lazily). Your stage is the first that sets text: it resolves a paragraph's blocks, asks a flow for line intervals, breaks each block greedily, places each line's words in its interval, and returns a `Layout` of plain data. After you come, in parallel and on top of what you build: justification and the ellipsis; the optimizing breaker; drawing and line metrics. So the seams you leave matter as much as the code you write.

## Where you work

- Worktree: `/home/user/wt/layout`, branch `text/layout`. Work only there. Use absolute paths; the shell's directory drifts between calls.
- Crate: `/home/user/wt/layout/sigil/crates/sigil-text`. From `/home/user/wt/layout/sigil`: `SIGIL_NO_GPU=1 cargo +1.97.1 test -p sigil-text` and `cargo +1.97.1 clippy -p sigil-text --all-targets -- -D warnings`. Always `cargo +1.97.1`. docs.rs is blocked; read a dependency's source under `~/.cargo/registry/src/*/`.
- Commit early and often by explicit path: `git -C /home/user/wt/layout commit --only -m "<message>" -- <paths>` (`git add` new files first). Never amend, reset or rebase. Do not push. End each message with `Co-Authored-By: Claude <noreply@anthropic.com>`. Your session can be cut off without warning and uncommitted work is lost: commit each file group as soon as it builds and its tests pass.

## Read first, in this order

1. `/home/user/wt/layout/.claude/memory/text-engine-design.md`: the design of the whole engine and the rules every implementing agent follows. Binding: the pipeline rules, units (byte offsets into UTF-8, `f32` lengths, kurbo points), one idea a file, the documentation conventions, where tests go, the hand-back format.
2. `/home/user/wt/layout/CLAUDE.md` (documentation conventions) and `/home/user/wt/layout/sigil/README.md`.
3. What exists in the crate and you build on: `src/paragraph/` (all of it: `Paragraph`, `Word`, `ShapedWord`, `Segment`, `Settings`), `src/flow/` (`Flow`, `Band`, `Interval`, the stock flows), `src/fonts/`, `src/shape/`, `src/style/`, `src/unicode/` (`visual_order`), `src/testing.rs`. `src/over_parley/` is the old engine: do not edit it or build on it, but read how it turns glyphs on a turned or curved line into positions, since your `Layout` must serve the same consumers.
4. The specification, SigilWeave (C++), under `/home/user/wt/layout/apps/spell-circle-canvas/src/sigilweave/`:
   - `layout/ParagraphLayoutInternal.h` (the interval sequence, `Block`, glue arithmetic, the fit slack, hyphen-taken rule), `layout/LineBreak.cpp` (the driver), `layout/Blocks.cpp` (`resolveBlocks`, `firstBandStart`; the keeps and distribution in it belong to a later stage), `layout/Greedy.cpp`, `layout/Placement.cpp` (visual order, natural width, how a line is seated; its tab cells, optical margins and the three justification passes belong to later stages), `layout/PlacementSegments.cpp` (emitting a segment, straight or along a turned or curved interval), `layout/Blobs.cpp`
   - headers `include/sigilweave/layout/{ParagraphLayout,PositionedRun,LayoutOptions,ParagraphStyle,Breaking,Overflow,Frame}.h`
   - `reference/` chapters on layout, leading and blocks, and `README.md`
   - tests `layout/test/{LayoutTest,LeadingTest,PathTextTest,PlaceholderTest,IncrementalTest,HyphenationTest,FlowTest}.cpp`

The C++ is the specification of behaviour: every rule, constant and tolerance. It is not the specification of the interface. The owner of this code said so directly: do not lean into C++ conventions, make ergonomic choices, share the workspace's types.

## What the paragraph stage built, which you read and do not rewrite

- Readers take `&self` (`text`, `words`, `shaped`, `spans`, `style_at`, `placeholders`, `settings`); the methods that work take `&mut self` and return nothing borrowed (`analyse`, `shape_to(fonts, count)`). A breaker therefore alternates: `paragraph.shape_to(fonts, index + 1)`, then read `paragraph.words()` and `paragraph.shaped()` with no borrow held across the next `shape_to`. "Not shaped yet" is the length of `shaped()`.
- `Word { text, end, level, mandatory_break, tab, hyphen, ideographic, placeholder }`; `ShapedWord { width, space_width, hyphen }` with `segments()`; `Segment { shaped, text, offset, form }`. A segment's style is `paragraph.style_at(segment.text.start)`. A tate-chu-yoko segment's `offset` is already on its baseline.
- `strut_at(fonts, offset)` returns `Option<FaceMetrics>`: `None` only when the collection holds no face at all. A layout against such a collection places nothing and reports its first word as the overflow.
- The paragraph's `settings().soft_hyphens` is this engine's "hyphenation enabled" for the whole text: a line draws a hyphen only when it is on, the word that ends the line has `hyphen` and a shaped hyphen, the line is not its block's last, and no mandatory break follows the word. (A word can carry `hyphen` with soft hyphens off: a typed soft hyphen followed by a space.)
- If a breaker or placement wants something from `Paragraph`, `Word` or `ShapedWord` that is not there (for instance the range of a word's glue without its typed soft hyphen), add a small accessor beside the type and say so in your hand-back; do not reach into private state from another module.

## What differs from the C++ by design, so do not port these shapes

- **Where a text may break belongs to the `Paragraph`** (`paragraph::Settings`: soft hyphens, hyphenator and limits, kinsoku, line-break rules). The layout does not push settings into the paragraph. A block's hyphenation options here are only the rules a breaker applies to opportunities that exist.
- **A block's style is whole, not a set of optional overrides.** `LayoutOptions { block: BlockStyle, blocks: Vec<BlockStyle>, … }`: every block is set in `blocks[i]` when the list reaches it and in `block` otherwise. Alignment, hyphenation rules (and later justification and tab stops) are fields of `BlockStyle`. A resolved block borrows its style from the options; nothing is copied per block and no optional is resolved in a loop.
- **A run shares its glyphs** (`Arc<Shaped>`), so a `Layout` owns everything it needs to be read and drawn except paint, which is looked up in the paragraph by text position when drawn. A run carries no index into the span list and no baked blob.
- **No global state**: no thread-local scratch, no process-wide store, no identity counter. Scratch that is worth keeping lives in a value the caller holds or in the paragraph.
- **Options are plain data built with struct-update syntax over `Default`**, `PartialEq`, `Clone`, `Debug`. No option exists in this stage unless code in this stage reads it; later stages add their fields.

## What to build

### `block/` — the style of one block and what it resolves to

`BlockStyle` with, for now: `align: Align` (`Start | Center | End | Left | Right | Justify`; start and end follow the paragraph's base direction, left and right do not, which the Python surface already offers; in this stage a justified block's lines are seated at the start, the passes that fill the measure come next stage), `line_height: LineHeight` (an enum that carries its value: `Face | Multiple(f32) | Absolute(f32) | Grid(f32) | SizeMultiple(f32)`, with `pitch(face_height, size)`), `half_leading: bool`, `space_before`, `space_after`, `indent: Indent { start, end, first_line, last_line }`, `hyphenation: HyphenRules { zone, consecutive_limit: Option<NonZeroU32>, last_word_of_block: bool }`. One file a type.

### `layout/`

- `options.rs`: `LayoutOptions { block, blocks, line_metrics: LineMetricsOverride { height: Option<f32>, ascent: Option<f32> }, max_lines: Option<NonZeroUsize>, rotation_steps: Option<NonZeroU32> (the tangent snapping `Interval::place` takes), first_baseline: FirstBaseline }` where `FirstBaseline` is an enum that carries its offset or a pair as you find cleanest (`Ascent | CapHeight | XHeight | Leading | Fixed`, each with the offset SigilWeave adds). Group as reads best; say what you chose.
- `blocks.rs`: the blocks of a text (the words between mandatory breaks), each with its style borrowed, its pitch, ascent, lead before it (the larger of the block before's space after and its own space before, the head of the flow included) and grid step, resolved from the strut at its first word, the line-metric overrides and its placeholders (a slot taller than the type opens the block's lines). Port `resolveBlocks` exactly; the reserved band is a later stage's.
- `sequence.rs`: the interval sequence: a flow's bands flattened into one indexed list of intervals fetched lazily, with the band cursor, `open_block` (and its rewind of bands fetched ahead), the hold, indents applied to the outermost ends of a band's intervals, the grid snap, the minimum width, `uniform`, `past_band`. Port its logic exactly, including the tolerance of the grid snap; it is subtle and both breakers and placement rely on its numbering.
- `glue.rs`: the glue after a word, the natural width of a word range, the fit slack. Tab stops are a later stage: leave the one function where a tab's glue will be resolved.
- `layout.rs` (split as needed): `Layout`, `Line`, `Run`.
  - `Layout { lines: Vec<Line>, runs: Vec<Run>, intervals: Vec<Interval>, overflow: Option<usize> (first word not placed), line_pitch, rotation_steps, … }`, `PartialEq`, `Clone`, `Debug`.
  - `Line { interval: usize, band: usize, words: Range<usize>, text: Range<usize>, runs: Range<usize>, natural_width: f32, hyphenated: bool, block: usize, last_of_block: bool }`: one a placed line, in order. (SigilWeave derives lines from runs on demand; a line as data is what tests and callers read.)
  - `Run { shaped: Option<Arc<Shaped>> or an enum, kind (text, the hyphen a break drew, a placeholder with its index; later stages add the leader, the ellipsis, the initial), text: Range<usize>, word, line, interval, pen (travel at the run's start), advance, origin: Point, form: SegmentForm, level }`. Prefer one enum that makes a placeholder run without glyphs unrepresentable as a glyph run over an `Option` plus a flag.
  - Where a glyph of a run stands: on a straight interval, `origin` plus the glyph's offset along the interval's direction; on a turned or curved interval, `intervals[run.interval].place(pen + offset, …)`. Give `Layout` one walk that yields every placed glyph with its point and tangent (the walk drawing and every per-glyph read-out will use), computed on demand, nothing baked.
- `driver.rs`: `impl Paragraph { pub fn layout(&mut self, fonts: &mut Fonts, flow: &dyn Flow, options: &LayoutOptions) -> Layout; pub fn layout_from(&mut self, fonts, flow, options, first_word: usize) -> Layout; }` and `layout_line(&mut self, fonts, origin: Point) -> Layout` for a single unconstrained line. Port the driver's order of work exactly: analyse; resolve blocks; on a resume drop the blocks already placed and open the resumed block with no lead; seat the first band by the first-baseline rule; for each block open it in the sequence, break it, record what it used; a block never shares a band with the one before; report the first word that found no room. The line clamp is a flow that ends after `max_lines` bands, wrapped round the caller's. Initial letters, keeps, the kept breaks and frame distribution are later stages; leave no stub for them, only a driver whose steps are separate functions a later stage can add to.

### `breaking/greedy.rs` and the hyphen rules beside it

Port `greedyBlock` exactly: shaping pulled one word ahead of the frontier, the glue, the reserve for a hyphen, the last line's own measure, the fit slack, the skip of intervals that reject a word (the count, the widest skipped interval, the forced placement), the zone. Label the steps in line.

Deliberate differences from the C++, each confirmed by a second reading of it against its own documentation and listed in the design note's section on departures. Build these as stated, and state each rule once (`breaking/hyphen_rules.rs`) so the optimizing breaker asks the same questions:

- **A hyphen break a block's rules refuse is not taken.** In the C++ the consecutive limit and "not the last word of a block" only decide whether the hyphen is drawn, and the line still ends inside the word. Here a refused hyphen break hands the whole word to the next line, exactly as a break the zone refuses does.
- **"The last word of a block may not be broken" protects every hyphenation point of that word**, not only its last one.
- **A block resumed part-way (a `layout_from` that starts inside a block) does not take the first-line indent again**, and its bands are asked of the flow as lines after the block's first (`Band::line_in_block` starts at 1 for it; the true count is not known and no flow needs more than "not the first").

### `place/` — a line's words into its interval

Design it as a small pipeline over one value (a line plan: the words in visual order, where the first starts, what each gap is), so that later stages add steps without rewriting yours: tab cells, optical margins and the three justification passes will each be a step between seating and emitting.

- `visual_order.rs`: the words of a line in visual order from their levels (reordering is by word).
- `seat.rs`: where the line starts in its interval by the block's alignment, the last line's alignment, the base direction (start is the right end of a right-to-left paragraph), a curved interval's own rule. Port exactly what `placeWords` does for an unjustified line.
- `emit.rs`: one run a segment (and one for the hyphen when the break took it, one for a placeholder), with its pen, advance and origin; right-to-left words; vertical forms placed as `PlacementSegments.cpp` places them (upright, sideways, tate-chu-yoko offsets), tested later by the vertical stage.
- Paint boundaries do not cut segments in this engine, so a run can span text of two paints; emit one run a segment regardless (drawing splits by cluster at paint boundaries, later).

## Tests to port (instrument faces only; offsets in bytes; a table is one test; under `src/<module>/tests/`)

- `LayoutTest.cpp`: `LinesNeverExceedTheMeasure` (greedy arm), `MandatoryBreakStartsNewLine`, `CentringHalvesTheSlackAndEndAlignmentTakesItAll`, `ExclusionShapeSplitsText`, `WordSpacingReachesTheBreakerAndTheNaturalWidth`, `AContinuousSpanOfEmphasisFollowsItsWordsOntoEveryLine`, `BidiOrder.*`, `EditSafety.*` (as the same promise over a multi-byte character). Left for later stages: the justified case, `LineMetricsQuery`, the auxiliary-glyph case.
- `LeadingTest.cpp`: everything that needs no justification and no optimizing breaker (parameterised cases: the greedy arm).
- `PathTextTest.cpp`: all, reading glyph placement through your walk.
- `PlaceholderTest.cpp`: the horizontal cases that need no justification and no rectangles read-out; say which you left.
- `IncrementalTest.cpp`: all three.
- `HyphenationTest.cpp`: the soft-hyphen cases and the zone cases, greedy arm; note any that pass only because of the deliberate difference above.
- `FlowTest.cpp`: `NoRunEverSitsInsideAnExclusionShape`, the one case the flow stage left for want of a layout.
- Your own, one promise a test: the rewind when a block opens on bands fetched ahead; a resumed block opening with no lead; the forced placement into the widest skipped interval; the line clamp; `Line` records agreeing with the runs.

## Hand back (your final message)

As the design note says: files and what each is; every public name with one line on why it is shaped so; each ported test and whether it passes; every place results differ from SigilWeave and why; every limit, probed; anything in SigilWeave that reads like a defect (file and line); commit hashes. Then, for the three stages that start from your work in parallel: where justification adds its passes, where the optimizing breaker plugs in beside the greedy one (what it must call to place the lines it chose), and what drawing and line metrics read. State plainly what you did not verify.
