---
name: text-engine-progress
description: "PROGRESS of the sigil-text rebuild after SigilWeave: the stage list, what has landed on sigil/text-port, what each stage matched and did not, and the running list of public names for the owner's end review"
metadata:
  type: project
---

Design: [[text-engine-design]]. Direction: [[text-engine-after-sigilweave-2026-12-09]]. Branch `sigil/text-port`; push only there.

How a stage runs: I brief one Opus agent (effort high) per stage in a side worktree under `/home/user/wt/<stage>` on branch `text/<stage>`, with its own target directory (the default `sigil/target` inside the worktree); it commits there; I read its diff, probe what it claims, merge into `sigil/text-port`, run the one verification pass (clippy, Rust tests, Python tests, plates when the surface moved) and push. At most three agents at once. The plan-usage tool is not available in the cloud session, so width stays modest.

## Stages

| # | Stage | Status |
|---|---|---|
| 0 | Old engine moved to `src/over_parley/`; base crates added | landed 730d113 |
| 1 | `unicode/`: line breaks with mandatory flag and strictness, graphemes, words, sentences, script runs, bidirectional levels and visual order, vertical orientation, full width, case mapping, character classes | landed 9241f68; every ported `UnicodeTest` case agrees under ICU4X; bidi classes read from ICU; the fourth base direction (automatic, right to left when no strong character) added with the hyphenation follow-ups; a line feed after a carriage return takes the carriage return's level |
| 2 | `flow/`: Band, Interval, Contour, Flow, Rect, Columns, LineSet, Outline, Exclusions with shapes and margins | landed 1029247 (merge of 4fc32c6); `FlowTest` 12 of 13 (the last needs layout: no run sits inside an exclusion), `FlowShapeTest` 7 of 7, the 3 `placeAt` cases; a path's margin is exact for the flattened polygon (a disc swept along each edge) where SigilWeave unions a stroke |
| 3 | `style/`, `fonts/`, `shape/`: styles, Fonts and Face, matching, fallback, metrics, the shaper over harfrust, Shaped, the cache | landed 1a9cdfb (merge of 7090145); shaper cases on the instrument faces agree (Arabic joining and lam-alef, Devanagari conjuncts, cuneiform clusters, variable axis, horizontal scale, letter spacing a cluster, cache identity); left for later: emoji (machine faces), vertical features (the face is only in the C++ tree: copy `VerticalFeatures.ttf` and its generator into `sigil/assets/fonts` at the vertical stage), optical kerning, the caller's fallback resolver made public |
| 3b | `hyphenation/`: the Hyphenator seam, limits, Liang's method over a TeX table, the embedded dictionaries, soft-hyphen insertion | landed a1b6347 (merge of a81dd47); `KitTest` pattern cases agree on SigilWeave's own table; follow-ups landed with it (3c85bb9): a TeX table loads with its unmatchable entries left out and counted (every table of the `hyphenation` crate parses; Indic and Thai tables mostly skip, their patterns hold combining marks), one language type across the crate, the fourth base direction |
| 4 | `paragraph/`: Paragraph, spans, Word and ShapedWord, the seven analysis passes, lazy shaping into segments, glue and hyphen, kinsoku, placeholders, edits and the edit log, the builder; `transform` and `vertical_form` on `ShapingStyle`; the fallback resolver made public | landed (merge of b7906bd); ported `ShapingTest`, `CorrectnessTest`, `ParagraphTest`, `TypographyTest`, the kinsoku and word-list cases of `KitTest` and `HyphenationTest` agree; not ported: emoji and other machine-face cases; not verified: vertical forms on a real vertical face (the vertical stage) |
| 5 | `block/`, `layout/` (options, blocks, interval sequence, glue, `Layout`/`Line`/`Run`, the glyph walk, the driver), `breaking/greedy` with the hyphen rules, `place/` (visual order, seating, emission) | running in `/home/user/wt/layout` (branch `text/layout`), brief `scratchpad/brief-layout.md`. When it lands, three stages start in parallel from it (6, 7, 5b below); before launching them I add `block::Justification` (data only) myself, since 6 and 7 both read it |
| 6 | Justification and the ellipsis (worktree `justify`): `Justification { last_line: Align, justify_last_line, method: Auto/InterWord/InterCharacter/Off, word gap aimed-at with stretch and shrink, letter spacing and glyph scale each as minimum/desired/maximum, ideographic expansion as Option<f32>, inter-character limit, single_word }`; the three passes as steps of the placement pipeline; `GlyphFit` on a run and in the glyph walk; `overflow: Overflow { max_lines, ellipsis }`, the marker fitted to the last placed line's interval, its run's text position the cut point; tests `JustificationTest`, `OverflowTest`, the justified cases left by stage 5 | |
| 7 | Knuth and Plass (worktree `optimal`): `Breaking::Optimal(KnuthPlass { tolerance, minimum_interval, candidates })`, `live`, `BlockStyle::balance`, hyphen penalty, `Line::score`, `degraded_blocks`/`reused_blocks`; kept breaks private in the paragraph (bounded, cleared when words go stale, keyed on first/end word, whole-pixel measure, a hash of everything a break reads; stored relative to the block's first interval; decided at the whole pixel); the departures of the design note; tests `KnuthPlassTest`, `BalanceTest`, `LiveComposerTest` and the optimizing arms of the others | |
| 5b | Drawing, metrics and read-outs (worktree `paint`): `Layout::draw` into a `Picture` with paint looked up by text position (runs split by cluster at paint boundaries), batched into one `GlyphRun` a (face, size, paint) bucket in order of first appearance, a turned straight run as one run under a rotation, a curved one glyph by glyph; paint or stroke override; one glyph or a list of placed glyphs drawn under their own transforms; line and column metrics, placeholder rectangles, glyph and layout outlines, width and height; the per-glyph read-out (run, index, line, text position, cluster number, the caller's word number as `over_parley/units.rs` counts it, point, tangent, advance) also as flat arrays; then decorations (underline, strike-out; the strike-out metric names the top of the stroke) if room | |
| 8 | Tab stops and leaders; kinsoku, hanging, mojikumi, tsume | |
| 9 | Vertical text: orientation segments, tate-chu-yoko, column metrics, vertical feature presets | |
| 10 | The flip: Python binding and `sigil.text` on the new engine, sketches, plates; `over_parley/` and Parley removed; READMEs | |
| 11 | Frames and story: resume, keeps, first baseline, distribution; initial letters; placeholders; beside and warichu | |
| 12 | Decorations, paint layers, choreography read-outs, queries and selectors, rich text and type sheets, text transform, optical kerning, paragraph retention, incremental edits | |
| 13 | Second reading done and merged (ac2f345): 15 entries in `apps/spell-circle-canvas/FINDINGS.md` (10 of 13 suspects confirmed, 3 more found beside them, 2 refuted, the strike-out one undetermined); the verdicts are in the design note's departures section. Still to do at the end: `PARITY.md` for the crate; the API list for the owner | partly |

## Slang (reported to the owner as found, 2026-12-09)

No stage of line breaking is a kernel: analysis, shaping and both breakers are recurrences where each step depends on the last, and a line holds tens of items whose result the CPU needs back. The one place a kernel fits is per-glyph work on thousands of independent glyphs (placement along a contour, a declared per-glyph deviation), drawn as instanced quads from a glyph atlas so nothing is read back; the Rust tree has no such draw path yet (glyphs are filled as paths on the CPU each frame, the atlas is off and excludes rotation). No Slang compiler can be installed in the cloud container (release downloads are refused, the vendored build needs a newer Rust, calling generated C++ needs `unsafe`). The engine therefore exposes per-glyph results as flat parallel arrays and contours as arc-length tables, which is the form a kernel would take; the kernel and the atlas draw path are work for a session with the toolchain.

## Public names for the owner's review

(filled as stages land: name, what it is, why it is shaped so)

**`unicode`** (a leaf; positions are byte offsets)
- `LineBreak { offset, mandatory }`, `LineBreakRules { strictness, word_break, language }`, `line_breaks(text, &rules)`: an iterator; the rules use ICU's own enums and are owned so a paragraph stores and compares them, in place of SigilWeave's locale string (`"ja@lb=strict"`).
- `grapheme_boundaries`, `word_boundaries`, `sentence_starts`: iterators of offsets.
- `ScriptRun { range, script }`, `script_runs`, `script_of`, `is_specific`, `shaper_script`: scripts are ICU's type, never an integer code.
- `BaseDirection { Auto, AutoRightToLeft, LeftToRight, RightToLeft }`, `levels(text, base) -> Levels` (`Uniform { level, length } | Mixed(Vec<Level>)`), `visual_order(&levels) -> VisualOrder` (`Logical | Reordered`): the common all-left-to-right answers allocate nothing.
- `Orientation { Upright, Sideways }`, `orientation(char)`; `is_full_width(char)`.
- `TextTransform { None, Uppercase, Lowercase, Capitalize }` with `apply(text, language, opens_word) -> Cow<str>`.
- `is_white_space`, `is_hard_line_break`, `inherits_face`, `is_letter`, `is_upper_case`, `TAB`, `SOFT_HYPHEN`, `OBJECT_REPLACEMENT`; `line_start_prohibited()`, `line_end_prohibited()` (the listings a kinsoku table is made from).

**`flow`** (page geometry in kurbo's f64; lengths in f32)
- `Band { index, start, depth, ascent, block, line_in_block }`, `Band::uniform(index, depth, ascent)`: the request as a plain value.
- `trait Flow { fn band(&self, &Band) -> Option<Vec<Interval>>; fn uniform(&self) -> bool }`: `&self` is what makes a flow answer from the request alone; `None` ends the flow, an empty list is a band with no room.
- `Interval::{Straight { origin, direction, length }, Curved { contour, start, wrap, scale, length }}` with `line`, `column`, `along`, `length`, `place(pen, phase, rotation_steps) -> Placement`, `place_within(..) -> Option<Placement>`; `Placement { point, tangent }`.
- `Contour::of(&BezPath) -> Vec<Contour>`, `length`, `closed`, `at(distance)`: an arc-length table, a lookup is a binary search.
- Flows: `impl Flow for kurbo::Rect`, `Columns(Rect)`, `LineSet(Vec<Vec<Interval>>)`, `Outline::new(&BezPath).with(..)`, `Exclusions::new(bounds)` / `::columns(bounds)` with `.exclude(Exclusion)` and `.minimum_interval(..)`; `Axis { Lines, Columns }`.
- `Exclusion::new(shape).margin(..).offset(..)`; `trait FlowShape { occupied(&self, axis, band, margin) -> Vec<Range<f64>>; bounds() }` implemented for `kurbo::Rect`, `kurbo::Circle`, `Filled` (a path with its fill rule; `Filled::oval`), `Coverage` (an image's alpha above a threshold); `ellipse(Rect)`.

**`hyphenation`**
- `trait Hyphenator { fn break_points(&self, word, language) -> Vec<usize> }`: the seam; a paragraph holds an `Arc<dyn Hyphenator>`.
- `Limits { minimum_word_length, minimum_letters_before, minimum_letters_after, capitalized_words }` with `admits_word`, `keeps_point`: the two decisions analysis makes; lengths count characters.
- `Patterns::parse(language, tex_table) -> Result<Patterns>`: Liang's method over a table in TeX's format; `pattern_count()`, `skipped()` (entries left out because they hold a character no word can match). `Dictionaries::new()`: the embedded tables of the `hyphenation` crate, read on first use. `soften(text, &hyphenator, language, &limits) -> String`.

**crate root**: `LanguageIdentifier` (ICU's, re-exported): the one language type in every public signature; it can say `de-1901`, which fontique's cannot. `Fonts` works out the tags its crates read once for each identifier.

**`paragraph`**
- `Paragraph`: `new(text, style)`, `builder(style)`; readers by `&self` (`text`, `spans`, `style_at(offset)`, `placeholders`, `settings`, `words`, `shaped`, `sentence_starts`, `revision`, `words_revision`, `edits_since`), work by `&mut self` returning nothing borrowed (`analyse`, `shape_to(fonts, count)`, `shape(fonts)`, `natural_width`), so a breaker holds words, shaped words and text together; edits `push`, `push_placeholder`, `set_placeholder`, `replace(range, text)`, `set_style`, `set_paint`, `apply(range, &Partial)`, `set_settings`, `clear`; `strut(fonts)` / `strut_at(fonts, offset) -> Option<FaceMetrics>` (no `Strut` type: `FaceMetrics` gained `size`). `Clone`; `==` compares content, never caches. "Not shaped yet" is the length of `shaped()`.
- `Settings { writing_mode, base_direction, line_breaks, soft_hyphens, hyphenator, hyphenation_limits, kinsoku }`: everything that decides where the text may break, one struct with struct-update syntax in place of a setter a field; the hyphenator compares by identity. `WritingMode { Horizontal, Vertical }`.
- `Word { text, end, level, mandatory_break, tab, hyphen, ideographic, placeholder: Option<usize> }` with `range()`; `ShapedWord { width, space_width, hyphen: Option<Arc<Shaped>> }` with `segments()`; `Segment { shaped, text, offset, form }` (no span index: its style is `style_at(segment.text.start)`); `SegmentForm { Flow, Upright, Sideways, TateChuYoko }`.
- `Span { range, style }`, `Placeholder { width, height, baseline_drop }`, `TextEdit { start, removed, inserted }`, `Kinsoku` (`new(starts, ends)`, `japanese()`, `forbids_start`, `forbids_end`, `is_empty`; no basic-plane limit), `ParagraphBuilder` (`.text`, `.push(Partial)`, `.pop`, `.placeholder`, `.settings`, `.build`).
- Choices made: `set_placeholder` and `replace` panic on an index out of range or a range off a character boundary, as slices do; text put into an emptied paragraph takes the style the text was last set in; an empty edit is no edit.

**`style`** additions: `VerticalForm { Auto, Upright, Sideways, TateChuYoko }`; `ShapingStyle::transform`, `::vertical_form`. **`fonts`** additions: `trait FallbackResolver` (any `FnMut(&Face, char, Script, Option<&LanguageIdentifier>) -> Option<Face>` is one; `None` lets the stock search run), `Fonts::set_fallback_resolver`, `clear_fallback_resolver`.

**`style`**, **`fonts`**, **`shape`**
- `Style { shaping: ShapingStyle, paint: PaintStyle }` with chained setters; `Partial`; `Family { Default, Named, Generic }`; `parse_features`, `parse_variations`, `feature`, `variation`; `Decoration` and its kinds.
- `Fonts` (`new`, `system`, `register`, `set_default`, `families`, `sources`, `identity`, `revision`, `purge`, `face(&ShapingStyle) -> Option<Face>`, `resolve(primary, char, script, language) -> Face`, `face_runs`, `shape(&ShapeRequest) -> Arc<Shaped>`, `shape_counts`, `purge_shapes`), `Face` / `FaceId`, `FaceMetrics::of(&face, size)`, `DecorationLine`, `FontSources`.
- `ShapeRequest::new(text, &face, &style, script, direction)`, `Direction { LeftToRight, RightToLeft, TopToBottom }`, `Shaped { face, size, scale_x, vertical, glyphs, advances, clusters, advance }`.

## Corrections to what I said earlier
- I told the owner the stock English hyphenation "can find more points, never different ones" than SigilWeave's table. That repeated SigilWeave's own comment unprobed; the hyphenation stage measured it and it is false (see the design note). Say so in the next report.

## Who consumes the old surface (inventory 2026-12-09, for the flip)
See [[text-engine-consumers]].

## Briefs drafted ahead, and what I decided from their hand-backs (2026-12-09)

Briefs live in `.claude/memory/briefs/text-engine/`. Each later brief leaves a `<<LAYOUT>>` (and for stage F a `<<PAINT>>`) section and its worktree path to fill in when its stage launches.

**Stage F (`brief-layers-queries-choreography.md`) and stage G (`brief-frames-keeps-initials-beside.md`, cut into G1 frames, first baseline, distribution, reserved band, keeps, the chain; G2 initial letters and ruby/warichu, which needs only G1's resumed pass).** Decided:
- Python side (authoring model, arithmetic over arrays Rust returns): queries by regex, word ranges, marker sets, selectors, the per-glyph fade/tint/angle maths, shadow/glow/outline presets, the layout guard and labels, the story and cascading block styles. SigilWeave has no hit testing, carets or selection rectangles. Rust owes it: a batch `set_paints`, and read-out fields for sentence, span, interval and pen, the cluster's text range, the bidi level.
- One draw that takes a style index and a transform a glyph, in place of SigilWeave's three paths (style-per-glyph draw, choreography batches, placed-glyph draw).
- Frames: a `layout_frames` chain that measures the next frame itself (no `nextMeasure` option); distribution reads which way lines stack from the flow.
- A story in Rust is one `Paragraph` with many blocks through a chain of frames; several paragraphs through one chain is Python's threading.
- The highlight's default fill follows SigilWeave's code (alpha set to a quarter of full, whatever the text's alpha); the Rust doc in `style/paint.rs` is corrected at the decoration stage.
- One initial letter a pass, as SigilWeave, at first; a block's style carrying its own is for the owner's list.
- For the owner's list: whether `sigil_picture::GlyphRun` takes a transform a glyph (today every turned glyph is a run of its own); it changes the picture crate's CPU and GPU executors and the GPU side cannot be checked in the container.
- Not ported: the material resolver and the Skia atlas details.

**Suspected defects in SigilWeave from that reading, NOT yet read a second time and NOT in the findings queue**: `distributeInFrame` moves intervals by interval number but runs by band (`Blocks.cpp` ~391); distribution assumes columns stack right to left (~361); `PARITY.md` line 37 against `InitialLetter.cpp:191` on a negative sink; `axisIsAdvanceInvariant` samples two positions of 1024 glyphs (`FontContext.cpp` ~490); the tint on shader paints skips a clamp and `alphaScale` above 1 applies only when tinted (`Choreograph.cpp` 124-133, 257-260); warichu breaks again greedily where `warichuSplit` chose a word (`Beside.cpp` 95-122); a reading's baseline ignores descent (`Beside.cpp` 51-53, low confidence); the glyph wrap may miss an outline's closing segment (`InitialLetter.cpp` ~256, unverified). One refuting read settles these together with whatever the other digest reports.

**Stage D (`brief-tabs-hanging-mojikumi.md`) and stage E (`brief-vertical.md`); both leave `<<WORKTREE>>` and `<<BRANCH>>` to fill.** Decided:
- Mojikumi, tsume and the hanging table are `LayoutOptions`, layout-wide as in SigilWeave; the room is worked out at each gap from the two characters and the span's size (nothing about them is settled at shaping).
- A tab takes the nearest stop ahead (SigilWeave takes the first in list order; the two agree on every ascending list).
- Hanging is placement only: no breaker lets a mark hang to win a line. A limit shared with SigilWeave.
- `vertical-lr`: column order is the flow's (`Columns` and `Exclusions::columns`, right to left by default); `WritingMode` stays two-valued. SigilWeave has no left-to-right columns and no test of them.
- Tate-chu-yoko metrics stay `FaceMetrics`; they differ from Skia's only on a face that sets the typographic-metrics flag with typographic and horizontal-header metrics unequal, has a zero horizontal header, or is moved by variations or hinting. No instrument face does.
- The vertical stage copies `VerticalFeatures.ttf` and `make_vertical_features_font.py` from SigilWeave's test assets into `sigil/assets/fonts/`; no vertical test needs a machine's face.

**More suspected defects from that reading, with the eight above handed to one refuting read (2026-12-09)**; its confirmed entries are appended to the findings queue after the layout branch merges.

