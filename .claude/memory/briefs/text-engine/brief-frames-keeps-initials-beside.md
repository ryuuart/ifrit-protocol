# Stage G: a story through frames, keeps, initial letters, readings beside

You are building one stage of a text engine in Rust: the crate `sigil-text` in the workspace under `sigil/`. Before you: the whole layout pipeline (blocks, the interval sequence, both breakers, justification, the ellipsis), the paint stage and the per-glyph read-out. Your stage takes one paragraph through more than one frame and finishes the block-level typography that needs to know where a frame ends: where the first baseline sits, how leftover room is shared, which lines a block keeps together, an initial letter sunk into its opening lines, and readings set beside a base (ruby and warichu). It is cut in two: **G1** (frames, first baseline, distribution, reserved bands, keeps, the chain through frames) and **G2** (initial letters, readings beside). G2 needs only G1's resumed pass; if the work is given to two agents, G1 lands first and G2 starts from its commit. The authoring layer above this (a story as rich text with block styles, partial block styles that cascade, labels, a layout guard) is Python's.

## Where you work

- Worktree: `/home/user/wt/frames`, branch `text/frames`. Work only there; absolute paths.
- Crate: `/home/user/wt/frames/sigil/crates/sigil-text`. From `/home/user/wt/frames/sigil`: `SIGIL_NO_GPU=1 cargo +1.97.1 test -p sigil-text` and `cargo +1.97.1 clippy -p sigil-text --all-targets -- -D warnings`. Always `cargo +1.97.1`.
- Commit by explicit path: `git -C /home/user/wt/frames commit --only -m "<message>" -- <paths>`. Never amend, reset or rebase. Do not push. End each message with `Co-Authored-By: Claude <noreply@anthropic.com>`. Commit each file group as soon as it builds and its tests pass.

## Read first, in this order

1. `.claude/memory/text-engine-design.md` (binding; the three departures this stage builds: a resumed block takes no first-line indent, the last line a frame holds of a continuing block is not the block's last line, kept breaks are placed from the interval the block starts at now), `.claude/memory/text-engine-consumers.md` (`Flow.frames([(flow, x, y)])` in the Python binding today), `CLAUDE.md`, `sigil/README.md`.
2. What exists: `src/layout/` (the driver, blocks, `Band`, the interval sequence, resume from a word, how `Layout` records where it stopped), `src/style/block.rs` (`BlockStyle`, its `Keeps` placeholder if the layout stage declared one), `src/layout/options.rs` (`LayoutOptions` and its `frame` group).
3. SigilWeave under `apps/spell-circle-canvas/src/sigilweave/`:
   - G1: `include/sigilweave/layout/Frame.h` (`FrameOptions`, `ReservedBand`), `include/sigilweave/layout/LayoutOptions.h` (`nextMeasure`, `reserved`), `include/sigilweave/style/ParagraphStyle.h` (`KeepOptions`), `layout/Blocks.cpp` (`resolveBlocks` for the reserved band, `remainderLines`, `enforceKeeps`, `retractFrom`, `firstBandStart`, `distributeInFrame`), `layout/LineBreak.cpp` (the driver order: resume, `startInNextFrame`, overflow, keeps, distribution), `layout/ParagraphLayoutInternal.h` `IntervalSequence` (`seatFirstBand`, `openBlock`, `rewindTo`, `bandCursor`), `FEATURES.md` lines 484–549, `reference/LAYOUT.md` lines 380–405.
   - G2: `include/sigilweave/layout/InitialLetter.h`, `layout/InitialLetter.cpp` (`initialLetterSize`, `planInitialLetter`, the glyph wrap), `layout/ParagraphLayoutInternal.h` lines 601–690 (`InitialLetterGeometry`, the notch cut from each band), `placeInitialLetter` in `layout/LineBreak.cpp`; `include/sigilweave/layout/Beside.h`, `layout/Beside.cpp` (`bandBeside`, `layoutBeside`, `warichuSplit`, `layoutWarichu`, `shareOfReading`).
   - Tests: `layout/test/{FrameTest,InitialLetterTest,BesideTest}.cpp`, `LayoutSupport.h` (`twoBlocks()`), `paint/test/PaintTest.cpp` (the two initial-letter cases).
   - Python's side, read only to know what not to build: `include/sigilweave/text/Story.h`, `include/sigilweave/style/ParagraphBlock.h`, `kit/LayoutGuard`, `kit/Labels`.

## What the earlier stages built, which you read

<<LAYOUT>>

## G1: frames, first baseline, distribution, keeps

### `frames/seat.rs`: where the first band starts

`FirstBaseline { Ascent, CapHeight, XHeight, Leading, Fixed(f32) }` plus an `offset: f32` that the non-fixed kinds add. The first baseline is the opening strut's ascent, cap height, x-height or full leading (half-leading above plus ascent) below the frame's near edge, plus offset; `Fixed` states the baseline itself. The first band starts at that baseline minus the opening block's ascent. Seat the interval sequence there before any band is asked for. On a resumed pass the opening block's lead (space before) is zero.

### `frames/distribute.rs`: leftover room

`Distribute { Start, Center, End, Justify { maximum_gap: Option<f32> } }`, and the frame's `extent: Option<f32>` (unknown: nothing is distributed). After the fill: leftover = extent − used depth (the band cursor minus any depth keeps freed). Skip when the extent is unknown, there are no runs, `Start`, leftover ≤ 0, or any run is turned or curved. Stacking direction from the flow's own geometry (the direction successive bands advance; do not assume columns run right to left, this engine writes vertical left to right too). `Center` moves everything by leftover / 2, `End` by leftover, `Justify` needs two or more lines and adds leftover / (lines − 1) per band, capped by `maximum_gap`. Runs and intervals both move by their **band** number (see the hand-back: SigilWeave moves intervals by interval number).

### `frames/reserved.rs`: a band reserved before or after each line

`ReservedBand { before: f32, after: f32 }` on the layout options and on the block style; the two add. Both open the pitch; `before` also moves the baseline down by itself (above the line, or right of a column). This is the room a reading beside the line takes; G2 asks for it.

### `frames/keeps.rs`: which lines a block keeps together

On `BlockStyle`: `Keeps { widows: Option<NonZeroU32>, orphans: Option<NonZeroU32>, with_next: bool, together: bool, start_in_next_frame: bool }`. Rules, only when the frame overflowed, on the last block that placed lines, in this order:

1. The block is split when the first unplaced word lies strictly inside it.
2. Split and `together`: the whole block leaves.
3. Split, `orphans` set, and the block placed fewer lines than that: the whole block leaves.
4. Split and `widows` set: count the lines the rest would set in the next frame (`remainder_lines`: greedy at one measure, glue = the previous word's space width, break when the pen is past zero and pen + glue + width > measure + 0.25, stop at the widow count). Retract = widows − carried. If retract > 0 and the placed lines minus retract < max(orphans, 1), the whole block leaves; else retract that many lines.
5. Not split, `with_next`, and the block ended at or before the first unplaced word: the whole block leaves.
6. Cascade backwards: while the block before the one that left has `with_next`, it leaves too.

Retracting never empties a frame (a retraction down to the first run is refused). It sets the first unplaced word, drops the retracted runs and their line scores, and clears the ellipsis. Freed depth is pitch × lines, plus the block's lead when the whole block leaves. The measure the remainder is counted at is the next frame's (below), else this frame's last line's measure. `start_in_next_frame`: a block with that flag that is not the first to place ends the fill before it.

Both breakers enforce the same keeps after the fill, without re-deciding any break.

### `frames/chain.rs`: one paragraph through a list of frames

`paragraph.layout_frames(&mut fonts, &[&dyn Flow], &options) -> Vec<Layout>`: lay out in the first frame, resume from the first unplaced word in the next, until the words or the frames run out. This folds `nextMeasure`: the chain knows the next frame and measures its first band itself; a single `layout` call with no next frame counts at its own last measure. Each resumed block asks its bands as lines after the first (no first-line indent) and the last line a frame holds of a block that continues is not that block's last line (no last-line alignment, no last-line indent from the optimizing breaker). Every `Layout` records the word it stopped before.

## G2: initial letters and readings beside

### `initial/plan.rs`: the cap and its size

On `BlockStyle`: `initial: Option<InitialLetter>` with `InitialLetter { lines: f32 (above zero; fractional allowed), sink: Option<u32> (none: floor(lines) − 1), graphemes: NonZeroU32 (default 1), align: InitialAlign { Alphabetic, Ideographic, Hanging }, wrap: InitialWrap { Box, Glyph }, margin: f32, style: Option<Partial> }`. A negative sink does not exist in this type (SigilWeave clamps it to zero).

- Reference per align: `Alphabetic` the opening strut's cap height, `Hanging` its ascent, `Ideographic` the opening span's font size (the block's ascent if there are no spans). The cap's ratio of that reference to its own size comes from the cap face at size 16; a face reporting none takes 0.7.
- Size = span / ratio, span = (lines − 1) × pitch + the reference measured on the first line.
- Shape the opening word; skip when it is a placeholder or empty. Take min(graphemes, the word's clusters) graphemes, never past the word. The cap's style is the opening span's with the initial's partial over it; shape it with the common script, vertical when the flow is vertical. The remainder of the word is shaped in the body style; its tail is its advance plus the opening word's space width.
- Bands = max(1, sink + 1); notch = cap advance + margin; sink offset = sink × pitch. The cap carries its own paint only when it differs from the opening span's.
- `Glyph` wrap: flatten the cap's outline at tolerance 0.5; per band (top = band × pitch − ascent − sink offset, bottom = top + pitch), reach = the greatest x of the points inside the band and of both ends of each segment that crosses its top or bottom (include the closing segment); per-band notch = reach + margin, or 0 when nothing reaches.

### `initial/notch.rs`: a flow with the notch cut out

A `Flow` wrapper (not uniform): the seat is the first interval of the block's first band; an initial on a straight seat not aligned to an axis is inert. A band's number is its line in the block for the initial's own block, else floor((band start − seat start) / pitch + 0.001) for the blocks after it. Cut the notch from the head of each band's first interval (on a contour, as arc length). On band 0 the remainder of the split word stands right after the notch.

### `initial/place.rs`: placing the cap and the remainder

On a contour: the cap stands upright at the interval's entry. Down a column: x moves by −sink offset × 0.5. On a line: y moves down by the sink offset. The cap run goes before the first run of its word, on that run's line. The remainder run stands where band 0's notch ends, never on the contour. The layout reports `initial: Option<PlacedInitial>` with `{ rectangle, baseline, size, bands, notch, text_end }`. One initial per pass; a resumed pass whose opening block is resumed does not open it again. A block shorter than the sink keeps the next block's lines clear of the notch; an initial that takes its whole block opens the next block in the cap's band.

### `beside/`: readings beside a base

- `band.rs`: the band a reading needs is its strut height plus the gap; this is what the base's `ReservedBand` asks for.
- `reading.rs`: lay the reading out as one line of its natural width (nothing when that is zero or less). Above a line, its baseline stands gap above the base's top; below, gap plus strut height under the base's bottom. Down a column, centred on the base's length, its axis gap plus half its depth right of the base (`before`) or left of it (`after`). The interval is the reading's width plus 1 of room.
- `warichu.rs`: two lines in the band of one. Band = strut height × 2. The cut is the word boundary minimising |first − second| (first without its trailing space); both lines are the longer's advance plus 1. Lines: stacked inside the slot the base reserved (on a line at the slot's top plus ascent plus pitch × line; down a column side by side from the slot's right edge, pitch × (0.5 + line) in). Set each line from the chosen cut, not by breaking again.
- `share.rs`: a reading shared across a base broken over two lines: cut the reading at round(here / total × length), moved back to the last grapheme boundary at or before it; nothing to share (total ≤ 0 or an empty reading) keeps it whole. Pairing a reading with its base is Python's.

## The data to declare

`FirstBaseline`, `Distribute`, `FrameOptions { first_baseline, first_baseline_offset, distribute, extent: Option<f32> }`, `ReservedBand`, `Keeps`, `InitialLetter`, `InitialAlign`, `InitialWrap`, `PlacedInitial`, a `RunKind::Initial` and `RunKind::InitialRemainder` (or whatever the layout stage named run kinds); all `Clone, Debug, PartialEq`, built by struct update.

## Deliberate differences

- A resumed block asks its bands as lines after the first and takes no first-line indent.
- The last line a frame holds of a block that continues is not the block's last line.
- Kept breaks of the optimizing breaker are placed from the interval the block starts at now.
- `nextMeasure` is not an option: the chain measures the next frame.
- Distribution stacks by the flow's geometry and moves intervals by band.
- Warichu sets its two lines at the chosen cut.

## Tests to port

- G1, `FrameTest.cpp` (9): `FrameSeating.{FixedFirstBaselineMovesTheWholePassage (offset 60, 120 by 600), CentredDistributionHalvesTheLeftoverRoom (extent 400, shift above 100)}`, `Keeps.{AnOrphanTooShortToStandMovesItsWholeBlockOver, BothBreakersEnforceTheSameKeepBecauseNoBreakIsReDecided, WithNextTakesTheBlockThatEndedAtTheBoundaryWithIt, StartInNextFrameEndsTheFillBeforeTheBlock, AKeepNeverEmptiesAFrame, AWidowIsCountedInTheLinesTheNextFrameWouldGet, AWidowIsCountedAtTheMeasureTheNextFrameSetsIn}` (frames by a line cap, 150 by 600, `twoBlocks()`, Sans 16; the last one through the chain with a 600-wide second frame). Add one case for each deliberate difference and one for distribution with an exclusion splitting a band under `Justify`.
- G2, `InitialLetterTest.cpp` (19): every case, Sans, passages "Whale roads…" and "When the first words…": notch depth equals sink bands; one-line initial sized to the cap height; three lines reach from first cap top to third baseline; sink of one; column and contour notches; an initial on a later block; a block shorter than the sink; glyph wrap measures the outline; negative sink (restated: a sink of zero leaves the cap on the first baseline); graphemes asked and no more than the word; a resumed pass does not open it again; a column's cap stands upright; the cap's line keeps its band; the space after the split word survives; laid out twice gives the same first line; the remainder sets as an ordinary paragraph; the cap takes its own word's style; `InitialTakingItsBlock.TheBlockAfterItOpensInTheCapsBand` with both breakers. `PaintTest.cpp`: `PaintPasses.{AnInitialLettersOwnColourPaintsTheCapAndNothingElse, AnInitialThatStatesNoPaintTakesTheOpeningsColour}` over `Picture` ops.
- G2, `BesideTest.cpp` (7): `Beside.{TheBandAReadingNeedsIsItsOwnStrutPlusTheGap, AReadingStandsCentredOnItsBaseAndClearOfIt (baseline top − 3 ± 0.5), AColumnReadsItsFurnitureOnTheRight, ABrokenBaseSharesItsReadingByAdvance (abcd: 1:1 ab, 3:1 abc, 1:0 abcd, 0:0 abcd)}`, `Warichu.{TheCutLeavesTwoLinesAsCloseInLengthAsTheBreaksAllow, TheTwoLinesStackInsideTheSlotTheBaseReserved, AColumnSetsItsTwoLinesSideBySideAcrossTheSlot}`.
- Python, not here: `StoryTest.cpp` (3), `ParagraphBlockTest.cpp` (6), `KitTest.cpp` `LayoutGuard.*` and `Labels.*`.
- Deferred: `ParagraphLayout.CopiesAndMovesKeepAuxiliaryGlyphsAliveAfterCachePurge` (needs tab leaders).

## What this stage needs from earlier stages

- A layout that resumes from a word and reports the word it stopped before; the opening block's lead zeroed on resume.
- The interval sequence's band cursor (depth used), a way to seat the first band, and run retraction from a run index.
- Each block's pitch and ascent as resolved, the line scores of the optimizing breaker by line, and which breaker placed the block.
- Run kinds that can name a cap and a remainder; a `Flow` that can be wrapped.
- Question for the owner: is one initial a pass enough, and does a story's block styling live on the paragraph (one `Paragraph`, many blocks) or does Python thread several paragraphs through the chain?

## Hand back

Your final message: what you built and committed (paths, commits), which tests you ported, deferred or restated and why, every line you changed outside your own files, how distribution finds the stacking direction, and anything in SigilWeave that disagrees with its own documentation.
