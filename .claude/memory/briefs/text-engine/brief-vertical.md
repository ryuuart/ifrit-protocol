# Stage 9: vertical text

You are building one stage of a text engine in Rust: the crate `sigil-text` in the workspace under `sigil/`. Before you: Unicode analysis (vertical orientation, full width), flows (`Columns`, `Exclusions::columns`, `Axis`), styles (`VerticalForm`), faces and the shaper (top-to-bottom shaping, `FaceMetrics`), `Paragraph` (a vertical paragraph cuts each word into `Upright`, `Sideways` and `TateChuYoko` segments and shapes them), the layout core (which already places the three forms down a column, untested), justification and the ellipsis (with its arm for a column's foot), the optimizing breaker, paint with column metrics and placeholder rectangles, and tab stops, hanging and mojikumi. Most of vertical text is therefore written; it has never been tested end to end, because every vertical case in SigilWeave is set in the machine's Japanese faces. Your stage:

- restates those cases on the instrument faces and makes them pass;
- copies in the one face built to test the vertical OpenType features, and ports its suite;
- adds the vertical feature presets;
- gives a column flow the order its columns advance in, so `vertical-lr` has somewhere to live.

## Where you work

- Worktree: `<<WORKTREE>>`, branch `<<BRANCH>>`. Work only there; use absolute paths.
- Crate: `<<WORKTREE>>/sigil/crates/sigil-text`. From `<<WORKTREE>>/sigil`:
  - `SIGIL_NO_GPU=1 cargo +1.97.1 test -p sigil-text`
  - `cargo +1.97.1 clippy -p sigil-text --all-targets -- -D warnings`
- Commit by explicit path, `git -C <<WORKTREE>> commit --only -m "<message>" -- <paths>`, as soon as a file group builds and its tests pass. Never amend, reset or rebase. Do not push.

## Read first, in this order

1. `.claude/memory/text-engine-design.md`. It is binding, and it already says: `WritingMode` is `Horizontal | Vertical`, and which way columns stack is the flow's business.
2. The crate:
   - `src/paragraph/shaping.rs`: `vertical_form`, the tate-chu-yoko offset and width (`FaceMetrics` ascent and descent), glue shaped top to bottom, the hyphen shaped left to right.
   - `src/paragraph/tests/typography.rs`: the two column cases already there.
   - `src/shape/` (top-to-bottom shaping; `shape/tests/scripts.rs`, `a_column_steps_each_glyph...`).
   - `src/fonts/` (`FaceMetrics::of`).
   - `src/flow/axis.rs`, `rectangle.rs`, `exclusions.rs`.
   - `src/layout/` (block resolution with placeholders, emission of the forms, `Run`).
   - The ellipsis's column arm.
   - Paint's column metrics and placeholder rectangles.
   - `src/testing.rs`.
3. SigilWeave, under `apps/spell-circle-canvas/src/sigilweave/`:
   - `paragraph/ParagraphShaping.cpp`: the form a character takes under `kAuto`; the tate-chu-yoko segment's offset and width; which pieces are shaped down the column.
   - `layout/PlacementSegments.cpp`, `emitSegment`: its three arms for a column.
   - `layout/Blobs.cpp`, `buildTransformedBlob`: where a sideways glyph sits.
   - `layout/Flow.cpp`: `VerticalBlockFlow`, and `ExclusionFlow` along `FlowAxis::kColumns`.
   - `layout/Blocks.cpp`, `resolveBlocks`: a placeholder in a vertical paragraph.
   - `layout/LayoutMetrics.cpp`: `columnMetrics`, the vertical arm of `placeholderRects`.
   - `layout/Ellipsis.cpp`: the column arm.
   - `include/sigilweave/kit/Features.h`: the vertical presets.
   - `test/assets/make_vertical_features_font.py`: what each glyph and feature of the instrument face does.
   - Tests:
     - `layout/test/VerticalTest.cpp`
     - the three `Vertical…` cases of `layout/test/PlaceholderTest.cpp`
     - `fonts/test/VerticalFeaturesTest.cpp`

The C++ is the specification of behaviour; it is not the specification of the interface.

## What to build

### The instrument face

Copy two files, and nothing else, from `apps/spell-circle-canvas/src/sigilweave/test/assets/` into `sigil/assets/fonts/`:

- `VerticalFeatures.ttf`
- `make_vertical_features_font.py`

The generator writes beside itself, so it runs unchanged there. It needs fontTools, which is not installed; do not regenerate.

Add to `src/testing.rs`, written in its style:

- `VERTICAL_FEATURES`, with a doc line saying what the face carries;
- its family constant, `"Vertical Features Test"`;
- registration in the test collection.

What the face is:

- upem 1000, ascent 800, descent −200; `vhea` ±500; `vmtx` vertical advances of 1000;
- only the letters A B S P Q T R and the space are reachable from text;
- each feature has one consequence:

| Feature | What it does |
|---|---|
| `vert` | A → A.vert |
| `vrt2` | B → B.vrt2 |
| `vkna` | S → S.vkna |
| `valt` | moves P's ink 200 units down, advance kept |
| `vpal` | takes 300 units off Q's advance |
| `vhal` | halves T's advance |
| `vkrn` | takes 200 units off the first advance of R R |

At 100 px, one unit is a tenth of a pixel.

It is the only instrument face with `vhea`/`vmtx`. HanSans and HanSerif have none: a column steps them by their line, ascent to descent, one em.

### Vertical feature presets (beside the crate's feature parsing in `src/style/`)

Seven named values, under the CSS-style names `Features.h` gives:

| Name | Feature |
|---|---|
| `VERTICAL_FORMS_OFF` | `vert` 0 |
| `VERTICAL_ROTATED_FORMS` | `vrt2` 1 |
| `VERTICAL_ALTERNATES` | `valt` 1 |
| `PROPORTIONAL_VERTICAL_METRICS` | `vpal` 1 |
| `HALF_WIDTH_VERTICAL_METRICS` | `vhal` 1 |
| `VERTICAL_KANA` | `vkna` 1 |
| `VERTICAL_KERNING` | `vkrn` 1 |

Top-to-bottom shaping applies `vert` unasked; the rest are what a style names. The non-vertical presets of `Features.h` are not this stage's.

### The column order

SigilWeave's columns only advance right to left: `VerticalBlockFlow`, and `ExclusionFlow` along `kColumns`. `vertical-lr`, which the Python surface already accepts, needs columns that advance left to right, and nothing else. In CSS, `vertical-lr` changes only the direction the columns progress: glyph orientation, upright and sideways forms, and the reading order down a column are the same as in `vertical-rl`.

Settled here, subject to the owner:

- the paragraph keeps its two writing modes;
- the order belongs to the flow;
- `Columns` and `Exclusions::columns` take it, right to left by default.

Choose the spelling: an order field with a constructor for each, or `Axis::Columns` carrying it. Say which you chose and why. A column's band and axis, the interval each column hands out, and column metrics then follow from the flow with no change downstream. Name in the hand-back every place that still assumes right to left. SigilWeave's frame distribution stacks columns leftwards and belongs to stage 11.

### What is already written, to verify and fix where it disagrees

- **The form a character takes**, `ParagraphShaping.cpp`:
  - `Upright`, `Sideways` and `TateChuYoko` as the style says.
  - Under `Auto`, only Unicode's Rotated (R) characters lie on their side.
  - Transformed-rotated (Tr), transformed-upright (Tu) and upright (U) characters stand upright and are shaped down the column, where the face's `vert` substitutes. With no `vert` form, a Tr character stands upright unturned. The Rust does the same; keep it.
- **Tate-chu-yoko**:
  - The segment is shaped across, left to right.
  - It takes `ascent + descent` of column length, not its horizontal advance.
  - Its baseline sits `ascent` below the pen.
  - It is centred across the axis at origin `(−advance / 2, pen)`.
- **Where each run is emitted.** On a column interval (direction exactly (0, 1)):
  - an upright segment is at `origin + (0, pen)`, the shaper having centred each glyph across the axis;
  - a tate-chu-yoko segment is at `origin + (−advance / 2, pen)`.
  - Everything else, every form on a turned or curved interval included, is placed glyph by glyph along the interval, a quarter turn to its tangent. Each glyph's advance centre sits on the interval at `pen + local + advance / 2`, and its alphabetic baseline lies on the column axis.
  - The drawn hyphen in a column is shaped across and emitted on its side.
- **Blocks.** A placeholder in a vertical paragraph:
  - widens the face height to its cross size (`max(face_height, box.height)`) with no baseline drop;
  - so its cross size opens the column pitch (`pitch(face_height, size)`);
  - and travels down the column by its width.
- **Column metrics**, `columnMetrics`:
  - one entry a column interval, ascending;
  - the axis;
  - the band, `pitch` wide, centred on the axis;
  - the top, the column's first run's travel;
  - the bottom, the furthest travel. That is `top + advance` for an upright or sideways run; the tate-chu-yoko run's extent by the face's ascent and descent; a placeholder's width.
  - Line metrics of a vertical layout are empty.
- **Placeholder rectangles** in a column: `(x − height / 2, y, height, width)`, so the width is across the column and the height runs down it, centred on the axis.
- **The ellipsis at a column's foot**, which stage 6 ported:
  - the marker stands upright when the last run is upright, and lies on its side when it is sideways;
  - its foot is fitted to `start + length − marker + 0.25`.

The tate-chu-yoko height and column metrics read `FaceMetrics`, where SigilWeave reads Skia's font metrics. On every instrument face the two agree: each has hhea and typo lines both 800 / −200 / 0, and `USE_TYPO_METRICS` clear. They can differ only on a face where:

- `USE_TYPO_METRICS` is set and the typographic line differs from hhea;
- hhea is zero;
- variation deltas or hinting move the metrics.

Keep `FaceMetrics`, the one source the strut and the pitch read, and record it as a difference. No instrument face can show it, so state it as a limit and do not build a face for it.

## The data to declare

- The column order on the column flows, as above. It is data on the flow, because a paragraph never sees a geometry.
- The seven presets, as constants of the crate's feature type. They are stock values, not a new type.
- Nothing else. Every vertical type the stage reads already exists. If you find a missing one, say why.

## Tests to port (instrument faces; offsets in bytes; a table is one test)

- `VerticalFeaturesTest.cpp`, 10 cases, into `src/shape/tests/vertical_features.rs`. They shape the face at 100 px, in Latin script, `TopToBottom` against `LeftToRight`; no paragraph is needed.
  - `ColumnShapingTakesTheVerticalFormsUnasked`
  - `TheVerticalFormsCanBeDeclined`
  - `TheRotationSetReachesWhatTheFormsDoNot`
  - `KanaFormsAreSubstitutedWhenAsked`
  - `AlternatesMoveTheInkAndNotThePen`: 20 px down the column, within 0.5; x unchanged; read the glyph's `y`.
  - `ProportionalMetricsTightenTheColumnStep`: 30 px.
  - `HalfWidthMetricsHalveTheColumnStep`
  - `VerticalKerningIsAskedForLikeAnyOtherFeature`: 20 px off the first advance only.
  - `AnAskedFeatureRunsInEitherDirection`
  - `TheFeatureListIsPartOfShapingIdentity`: through the shape cache.
- `VerticalTest.cpp`, 9 cases, into `src/layout/tests/vertical.rs`. They are restated on the instrument faces:
  - text of 中 and あ in HanSans at 20 px, repeated to the length each case needs;
  - Latin and digits in Sans;
  - the marker `…`, which Sans alone covers, reached by fallback.

  No case needs a machine face. The cases:
  - `UprightCjkStacksDownColumns`: 200 × 220, pitch 30; more than one column; no run on its side; every shaped run vertical; travel increasing down the first column; the second column left of the first.
  - `AutoRotatesLatinMixedIntoCjk`: HanSans, then "HTTP" in Sans, then HanSans; both an upright and a sideways run placed.
  - `TateChuYokoSetsRunUprightAcrossColumn`: 200 × 400, pitch 30; "31" in Sans as tate-chu-yoko; its origin x within 0.5 of `185 − advance / 2`; the column shorter than with the digits upright.
  - `ColumnMetricsReportTheBandAndTheExtent`: 200 × 200, pitch 30; every assertion as written.
  - `TateChuYokoCountsItsFontHeightDownTheColumn`: 120 × 400, pitch 28; "31" and "312" give the same column extent within 0.5.
  - `ColumnsFlowAroundAFlowShape`:
    - 300 × 400 columns with a circle (90, 140, 120 × 120) cut out with margin 6, pitch 30;
    - no run sideways; no run outside the intervals its column offered; some column split;
    - more columns than the same text unobstructed.
    - Use the containment helper the flow and layout stages wrote, or write it once in `src/testing.rs`.
  - `ClampedColumn.TheMarkerStandsUprightAtTheFootOfTheColumnItCuts` and `ClampedColumn.TheCutMovesUpTheColumnToMakeRoomForTheMarker`: 200 × 220, pitch 30, one line, marker `…`. The marker reaches the foot by fallback to Sans, which has no vertical metrics, so assert the relations as written and no widths taken from the machine face.
  - `ARotatedRunTakesARotatedMarker`: Sans Latin at 18 px, 160 × 200, pitch 26, one line. SigilWeave reads the marker blob's ink bounds; assert instead that the marker run is sideways and its travel ends within the column (≤ 202) and starts after 0. Use ink bounds if paint already answers them.
- `PlaceholderTest.cpp`, 3 cases, all on Sans, unless paint's hand-back says it ported them:
  - `VerticalSlotsReserveLogicalAdvanceAndReportPhysicalRects`: 26 × 72 physical, centred on the axis.
  - `VerticalCrossSizeOpensColumnsWithoutHorizontalDrop`: pitch 54 at drops 0 and 200.
  - `VerticalSlotsWrapByTheirLogicalAdvance`: under both breakers, as one test.
- Add for the column order:
  - one flow test: bands advance left to right, axis by pitch, first band at the left edge;
  - one layout test: the second column right of the first, and the reading order unchanged.
- Left to later stages:
  - `InitialLetterTest` `AColumnFlowGetsTheNotchTheSameWrapperCuts` and `AColumnsInitialStandsUprightAtTheHeadOfItsColumn` (stage 11);
  - `BesideTest` `AColumnReadsItsFurnitureOnTheRight` and `Warichu.AColumnSetsItsTwoLinesSideBySideAcrossTheSlot` (stage 11);
  - `DecorationTest.DecorationBand.AColumnBandRunsUncutDownItsRun` (stage 12);
  - the column identity case in `TextContextTest`.
- Not ported, because they compare pixels:
  - `DecorationPaintTest.ColumnDecorationInk.AColumnDrawsItsBandBesideTheType`;
  - `CjkColumnsPlateTest`.

## What this stage needs from earlier stages

- **Layout.** Does `emit.rs` tell a column interval from a turned straight one by its direction exactly (0, 1), as SigilWeave does? A flow that hands out a column a hair off vertical gets the transformed arm.
- **Justification.** Does a run's fit apply in a column? In SigilWeave, under a non-plain fit the pen advances by the fitted advance, but upright and tate-chu-yoko segments are drawn unfitted. The owner is asked what is intended; until then, report what the Rust does, and do not change it.
- **The ellipsis.** Does its column arm use `FaceMetrics` for a tate-chu-yoko last run, as column metrics now do?
- **Paint.** Do column metrics read the pitch of the column's own block, or one pitch for the layout as SigilWeave does?
- **Flows.** Does any code outside `flow/` read `Axis::Columns` as "right to left"? Each such place is one this stage changes.

## Hand back

Follow the design note's format:

- files and public names, with why each is shaped as it is;
- the tests you ported and that pass, by name, and which restatements changed an assertion;
- every difference from SigilWeave, the metrics source included;
- every place that assumes columns advance right to left;
- every limit you probed;
- anything that read like a defect, ported as written and listed;
- the shared files you touched;
- what you did not verify.
