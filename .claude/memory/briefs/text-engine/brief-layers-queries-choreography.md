# Stage F: what is drawn and asked beyond the plain draw

You are building one stage of a text engine in Rust: the crate `sigil-text` in the workspace under `sigil/`. Before you: the whole layout pipeline, justification, the optimizing breaker, and the paint stage (a `Layout` drawn into a `sigil_picture::Picture` with paint looked up by text position, the per-glyph read-out as flat arrays, line and column metrics, outlines, placed-glyph draws). Your stage is what is drawn and asked beyond that plain draw: decorations, paint layers under and over the type, one style per glyph, axes driven at draw time, and the read-outs choreography and queries stand on. Much of what SigilWeave ships here is authoring vocabulary and belongs in Python, not in this crate: the rule is that Python holds the authoring model and Rust only what must be native. This brief says, for each piece, which side it is on and what Rust must expose so Python never needs logic Rust already has.

## Where you work

- Worktree: `/home/user/wt/layers`, branch `text/layers`. Work only there. Use absolute paths; the shell's directory drifts between calls.
- Crate: `/home/user/wt/layers/sigil/crates/sigil-text`. From `/home/user/wt/layers/sigil`: `SIGIL_NO_GPU=1 cargo +1.97.1 test -p sigil-text` and `cargo +1.97.1 clippy -p sigil-text --all-targets -- -D warnings`. Always `cargo +1.97.1`. docs.rs is blocked; read a dependency's source under `~/.cargo/registry/src/*/`.
- Commit early and often by explicit path: `git -C /home/user/wt/layers commit --only -m "<message>" -- <paths>` (`git add` new files first). Never amend, reset or rebase. Do not push. End each message with `Co-Authored-By: Claude <noreply@anthropic.com>`. Commit each file group as soon as it builds and its tests pass.

## Read first, in this order

1. `.claude/memory/text-engine-design.md` (binding: units, one idea a file, `PaintStyle`, the departure on the strike-out band), `.claude/memory/text-engine-consumers.md` (what the sketches `letters` and `entrances` do per glyph), `CLAUDE.md`, `sigil/README.md` (Python is the authoring language; a crate grows only when Python cannot express what is needed), `sigil/crates/sigil-picture/` (`GlyphRun` has one transform per run plus an optional glyph transform; `Layer` carries `Filter::Blur` and `Filter::DropShadow`).
2. What the paint stage built: `src/paint/`, the per-glyph read-out, `src/style/paint.rs` (`PaintStyle`, `Decoration` and its kinds, spans, sides), `src/fonts/metrics.rs` (`FaceMetrics`, `DecorationLine`).
3. SigilWeave under `apps/spell-circle-canvas/src/sigilweave/`, in this order:
   - `decoration/Decoration.cpp`: `resolveDecorationBand` (colour, thickness, anchor per kind and side and axis), `decorationSegments` (skip-ink gaps), `forEachDecorationRect` (grouping runs into one band, the two phases).
   - `include/sigilweave/style/{PaintLayer,PaintStyle}.h`, `kit/PaintLayers.cpp` (drop shadow, glow, outline presets).
   - `paint/Paint.cpp`: the pass order (below-decorations, underlays, foregrounds, overlays, above-decorations), the batched draw's buckets, `LiveVariations`, the `GlyphStyles` overload.
   - `include/sigilweave/layout/ParagraphLayout.h` for `LiveVariations` and `GlyphStyles`; `fonts/FontContext.cpp` `axisIsAdvanceInvariant`.
   - `choreograph/Choreograph.cpp` with `include/sigilweave/choreograph/{PlacedGlyph,GlyphDress,GlyphBatches}.h`: the per-glyph walk, the dress (tint, fade, screen, centre offset), the buckets of a choreographed draw.
   - `query/Query.cpp`, `include/sigilweave/query/{Query,Selector}.h`, `include/sigilweave/paragraph/Unit.h`.
   - Tests: `decoration/test/DecorationTest.cpp`, `paint/test/{DecorationPaintTest,PaintTest,PaintMaterialTest}.cpp`, `choreograph/test/{ChoreographTest,GlyphBatchesTest}.cpp`, `query/test/{QueryTest,SelectorTest}.cpp`, `kit/test/KitTest.cpp`.

## What the earlier stages built, which you read

<<PAINT>>

## Which side each piece is on

- **Native, this crate**: decoration bands (they read face metrics and ink intercepts at draw); paint layers drawn in pass order; one glyph draw that takes a per-glyph style and transform (it is the bucketing that makes a choreographed draw cheap, and it must follow the one glyph walk); axes driven at draw time (needs the font's tables); the read-out fields choreography needs that only the layout knows (sentence number, interval number and pen along it, the text range of a cluster, the bidi level).
- **Python, the authoring model**: the search and regex queries, word ranges, marker sets that follow edits, the `Selector` vocabulary and its resolution, hit testing, carets and selection rectangles, the glyph dress arithmetic (fade, tint, add, screen, angle quantising, pivot), the shadow, glow and outline presets, a layout guard. Each is arithmetic over arrays the crate already returns or over Python's own string tools. SigilWeave has no hit testing, carets or selection rectangles at all; it offers line rectangles from line metrics and leaves the rest to the caller. Python builds them over line metrics and the glyph read-out; this crate owes it only the fields listed under "What Python needs from this crate".
- **Not ported**: the material resolver (`PaintMaterialTest`, `drawMaterialPaint`; there is no material library in the Rust tree), Skia atlas concerns in `GlyphRSXformBatches` (driven faces above `kDrivenPathEmPixels` 128 drawn as outlines, the subpixel flag, `replayScale`, the bounds workaround, keeping at most 256 buckets on clear). A `Picture` carries glyph runs and outlines are the executor's business.

## What to build

### `decoration/`: bands beside the type

- `band.rs`: resolve one decoration against one face's metrics into a band `{ position, thickness, fill }`, position the near edge from the baseline, y down. Rules in order, from `resolveDecorationBand`:
  - Fill: the decoration's own fill wins; else a highlight's default is the text's fill with its alpha set (see the owner's decision in the hand-back: SigilWeave sets alpha to the absolute 0x40, the Rust doc says a quarter of the text's alpha; a gradient text fill has no one colour, so say what a highlight under a gradient takes); else the text's fill.
  - Thickness: the decoration's own if set and positive; else a highlight's is ascent plus descent (the whole em box of the face); else strike-through takes the face's strike-out thickness and the others its underline thickness, each only if the face states it and it is positive, else 1; then never less than 1.
  - An explicit offset is the near edge itself and no side moves it; return.
  - `DecorationSide::Opposite` swaps underline and overline anchors only; thickness and fill stay the kind's own.
  - Down a column (vertical writing): half the em is `(ascent + descent) / 2`; underline at `+half`, overline at `-half - thickness`, strike-through at `-thickness / 2`, highlight at `-half`.
  - On a line: underline at the face's underline offset if stated, else at `thickness`; strike-through at the face's strike-out top (the design note's decision: the table states the top of the stroke; build it so), else `-x_height * 0.5 - thickness * 0.5`; overline and highlight at the ascent's top (`-ascent`).
- `ink.rs`: skip-ink gaps. Only for an underline, on a line, with `skip_ink`. Ask where the glyphs' outlines cross the band window `[position, position + thickness]` (read the outlines through `skrifa` from what the paint stage built for outlines; flatten at a tolerance you state), widen every crossing by a standoff equal to the band's thickness, and emit the spans between. Fewer than two crossings: one span. Memoise per (face, size, glyph, band window) if the cost shows; SigilWeave memoises with a cap of 4096 entries.
- `rects.rs`: walk the layout's runs into band rectangles, in two phases: below the glyphs (highlights only) and above (every other kind). Group contiguous runs while every one of these holds: decoratable (not turned or curved, shaped, not a placeholder), same line, same span of style, same paint, same axis, same face and size, same driven coordinates, and each run's entry not before the previous one's (reading order). A group's band spans the first entry to the last entry plus advance. Per decoration in the phase: `DecorationSpan::Word` gives one rectangle per run, gaps between words left open; a skip-ink underline gives the group's band minus each member run's crossings (the space between words never interrupts it); otherwise one rectangle. Down a column the rectangle is `(near, start, near + thickness, end)`, on a line `(start, near, end, near + thickness)`, near = the run's baseline (or column axis) plus position.
- Draw: highlights before the underlays, the other decorations after the overlays, each band a `Picture::fill` of a rectangle in its fill. A decoration declared after the layout was made still draws (it is paint, read at draw).

### `paint/layers.rs` and the pass order

- `PaintStyle` grows `underlays: Vec<PaintLayer>` and `overlays: Vec<PaintLayer>`. A `PaintLayer` is `{ fill: Option<Paint>, offset: Vec2, stroke: Option<Stroke>, blur: Option<f32> }`: `None` fill means the text's own fill (SigilWeave spells this as a fully transparent colour; fold it into `None`).
- Pass order for the whole layout, never interleaved per run: below-decorations, every underlay of every run, every foreground, every overlay, above-decorations. Within a pass, buckets in first appearance as the paint stage made them.
- An offset is a translation on the run's transform; a stroke is `GlyphRun::stroke`; a blur wraps that pass's runs in a `Picture` layer with `Filter::Blur { sigma }` (one layer a pass, not one a glyph). A pass with nothing to draw (no fill, fully transparent) is dropped.
- The presets (`drop_shadow`: colour black at alpha 0x66, offset (2, 2), blur 2, spread draws as a stroke of that width; `glow`: a drop shadow with no offset; `outline`: a stroke, round join) are Python's; if the owner wants them native, they are three constructors returning `PaintLayer`, nothing more.

### `paint/styled.rs`: one draw for per-glyph styles and transforms

SigilWeave says this three ways: the `GlyphStyles` overload of the draw, `GlyphRSXformBatches` for choreography, and the paint stage's draw of placed glyphs. Fold them into one: a draw that takes the layout, the paragraph, and an optional per-glyph table of `{ style: Option<u32> (index into a caller's `&[PaintStyle]`), transform: Option<Affine> }`, indexed in the read-out's glyph order.

- A glyph with no style takes its span's paint; an index past the table takes its span's paint.
- A turned or curved run takes the style its first glyph names.
- Buckets key on (style, face, size, glyph scale, driven coordinates) and keep first appearance; every pass of every style is drawn band by band (all underlays of all buckets, then foregrounds, then overlays), so two overlapping styles never interleave their passes.
- A glyph with its own transform: `GlyphRun` has one transform a run, so either emit one run a transformed glyph or grow `sigil_picture::GlyphRun` with a per-glyph transform. That is the owner's call; ask before changing `sigil-picture`.
- Decorations still read the span's paint and the run grouping above; per-glyph styles do not move them.
- Tint, fade and screen are not modes of this draw: Python computes each glyph's `PaintStyle` (or picks from a small table of them) and hands it in. The one limit: a tint on an image paint cannot be written as a `Paint`; say so in a doc comment.

### `fonts/variation.rs`: axes driven at draw

- `Fonts::axis_keeps_advances(face, axis) -> bool`: false if the face lacks the axis; else compare every glyph's advance at the axis's minimum, default and maximum (SigilWeave samples only minimum and maximum of the first 1024 glyphs at size 64 with tolerance 0.001; include the default and all glyphs, the doc promises the whole range). Read advances through `skrifa` with the axis set.
- A draw option `driven: Vec<(Tag, f32)>` (or per style) overrides those axes in every bucket's `GlyphRun::coords` without reshaping. Refuse (debug assert and ignore) an axis that moves advances: the layout would no longer match the draw. Nothing is cached per value.

### Read-out additions (extend the paint stage's arrays, one array a field)

From `forEachPlacedGlyph`: `sentence` (the sentence a glyph's text offset falls in, by `sentence_starts`, upper bound minus one), `span` (the style span at that offset), `interval` (the interval number the run sits on) and `pen` (the distance along that interval to the glyph's advance centre: the run's pen offset plus the glyph's local pen plus half its advance, never the shaped x position), `cluster_range` (the cluster's text range, clamped to the word: a glyph's text offset is the smaller of its cluster start and the word's last byte), `level` (bidi level). A hyphen or ellipsis glyph names the word it ends.

## The data to declare

- `PaintLayer { fill: Option<Paint>, offset: kurbo::Vec2, stroke: Option<kurbo::Stroke>, blur: Option<f32> }`: one pass under or over the type; `None` fill is the text's own.
- `PaintStyle` gains `underlays: Vec<PaintLayer>, overlays: Vec<PaintLayer>`; build with struct update.
- `DecorationBand { position: f32, thickness: f32, fill: Paint }`; `DecorationRect { rect: kurbo::Rect, fill: Paint, below: bool }` if the walk is exposed for tests and Python.
- `GlyphDraw { style: Option<u32>, transform: Option<kurbo::Affine> }`: one glyph's override in the folded draw.
- All `Clone, Debug, PartialEq`.

## Deliberate differences

- The strike-out band's position is the face's strike-out offset read as the top of the stroke, as the design note decided, not SigilWeave's comment's reading.
- `GlyphStyles`, `GlyphRSXformBatches` and the placed-glyph draw are one draw.
- A pass whose fill is "the text's" is `None`, not a transparent colour.
- No material resolver, no driven-outline threshold, no subpixel or replay scale.

## Tests to port

Ported cases go in `tests/` beside the module, named after the SigilWeave case in snake case. Pixel tests are restated over the `Picture`'s operations.

- `DecorationTest.cpp` (13 cases plus one table): `DecorationBand.{AFaceThatReportsNoBandMetricsGetsAOnePixelFloor, AFacesOwnBandMetricsWinOverTheFloor, AnExplicitThicknessAndOffsetOverrideTheMetricsEntirely, AnUnsetColourIsTheForegroundAndAnExplicitOneWins, BandPaintOverrideAppliesVerbatim, HighlightDefaultColorIsTranslucentForeground, ABandThatCrossesTheTypeHasNoSecondSideToTakeUp, AnExplicitOffsetNamesTheNearEdgeAndNoSideMovesIt}`: over a `FaceMetrics` value, no font. `DecorationAnchor.ABandLandsOnTheAnchorItsKindAndSideName`: one table case, nine rows over metrics ascent 20, descent 6, x-height 10, underline thickness 2 offset 4 (line: underline 4, flipped −20, overline −20, flipped 4; column: underline 13, flipped −15, overline −15, flipped 13, highlight −13 thickness 26). `SkipInkBreaksAroundDescenders` (Sans "gjpqy" at 48: more than one segment, every gap at a descender). `AColumnBandRunsUncutDownItsRun` needs a vertical run: port over `HanSans` once vertical writing exists, else defer and say so. `DecorationRects.{ASpanningBandIsOneRectangleAcrossEveryRunItCovers, APerWordBandIsOneRectanglePerRunWithTheGapLeftOpen}` ("mono nano" at 32 in 400 by 80, thickness 3, offset 6, no skip-ink).
- `DecorationPaintTest.cpp` (4): `DecorationInk.{ADecorationDeclaredAfterTheLayoutStillReachesTheCanvas, AHighlightCoversTheGapAndTheGlyphsDrawOverIt, AShadedBandFillsTheGapWhileTheGlyphsKeepTheirOwnPaint}`, `ColumnDecorationInk.AColumnDrawsItsBandBesideTheType` (vertical; defer as above): assert op order and rectangles.
- `PaintTest.cpp`: `PaintPasses.{ShadowAndShaderDrawWithoutRelayout, APassWhoseColourIsTransparentDrawsInTheForegrounds, ASelectionBandBehindALineCoversItsInterior, AStylePerGlyphDrawsEachGlyphInTheStyleItNames}` ("HH" at 60: two shadow runs then two fills); `LiveVariations.ADrivenAxisAcrossSizesKeepsNoCloneInTheFontContext` restated: driving GRAD on Variable leaves advances and line breaks unchanged and caches nothing per value; `FittedPaint.BatchedDrawingKeepsThePositionsAndScaleOfTheFittedBlobs` if the paint stage did not port it. The two initial-letter cases go to stage G.
- `PaintMaterialTest.cpp`: not ported. Restate one promise: `MixedPaintBands.OverlappingStylesShareBandsAcrossEveryDrawPath`, the pass order across overlapping styles is the same for the plain draw and the folded draw, straight and turned.
- `ChoreographTest.cpp` (10): every case not already ported by the paint stage, over the read-out arrays, fixture 18 px in 240 by 400: ordinal counts every glyph; word and span by text offset; lines in flow order, never revisited; every glyph on its line's baseline; order survives relayout; colour of the covering span; sentence index; clusters stay inside their word across a combining mark (Marks); on a contour, interval and pen (tolerance 0.75, tangent 1e-4, radius 200 ± 1) and pen as accumulated advance (1e-3).
- `GlyphBatchesTest.cpp` (19): port the promises that the folded draw keeps: `EveryPaintPassOfTheSpanDraws`, `BucketsSplitOnPassAndFontButNotOnGlyph`, `UnderlaysDrawBeneathForegroundsAcrossFadeClasses`, `OneTintIsOneBucketHoweverManyGlyphsWearIt` (one style index, one bucket), `ADrivenFaceIsItsOwnBucket`, `AMatrixGlyphRidesItsOwnLaneInsideItsBucket`, `AReusedBatchKeepsTheNewFramesOverlappingPassOrder`, `ACentreOffsetMovesThePivotOffTheAdvanceAxis` (restated: the transform Python hands in is applied about the glyph's advance centre on the baseline). The rest test Skia atlas, image-shader lifetime, materials or Python's dress arithmetic: not ported; list them in the hand-back.
- `QueryTest.cpp` (14) and `SelectorTest.cpp` (8): Python. Port none here. Two promises are this crate's and get a test each: `BatchPaintMatchesSequentialPaint` (a batch `set_paint` over many ranges equals the ranges set one by one) and `PaintOnlyRestyleSkipsReanalysis` (paint moves neither `words_revision` nor the words). `PaintBoundaryMidWordSplitsSegments` contradicts this engine's rule that paint never cuts shaping: do not port it.
- `KitTest.cpp`: `LayoutGuard.*` and `Labels.*` are Python. `GlyphBuckets.GlyphsGroupByKeyAndAnEmptyBucketIssuesNoDraw` if the paint stage did not port it.

## What Python needs from this crate

- A batch `Paragraph::set_paints(&[(Range<usize>, PaintStyle)])` that rebuilds the spans once; marker sets restyle many ranges per frame.
- `words_revision` and `edits_since` (exist) are the whole of what a layout guard and a marker set need.
- The read-out fields above, line metrics with each line's text range and rectangle, and each run's direction, so hit testing, carets and selection rectangles are Python over arrays.
- The folded draw, so a choreography hands per-glyph styles and transforms and never builds `GlyphRun`s itself.

## Hand back

Your final message: what you built and committed (paths, commits), which tests you ported and which you deferred or restated and why, every line you changed outside your own files, what you decided on the highlight's default fill and on per-glyph transforms in `GlyphRun`, and anything in SigilWeave you found that disagrees with its own documentation.
