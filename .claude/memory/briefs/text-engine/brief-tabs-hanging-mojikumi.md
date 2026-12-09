# Stage 8: tab stops, hanging punctuation, mojikumi and tsume

You are building one stage of a text engine in Rust: the crate `sigil-text` in the workspace under `sigil/`. Before you: Unicode analysis, flows, styles, faces, the shaper, hyphenation, `Paragraph` (words, shaped lazily, kinsoku already applied at analysis), the layout core (blocks, the interval sequence, the greedy breaker, placement as a pipeline over a line plan, `Layout`), justification and the ellipsis, the optimizing breaker, and paint with its metrics and read-outs. Your stage settles what happens at a tab and at the two edges of a line: a tab pushes the pen to a stop and may draw a leader across the gap it opened; a mark at a line's edge may stand outside the measure (hanging punctuation, burasagari); and the gap between two full-width characters takes the room a table names for their classes (mojikumi), less a uniform tightening (tsume). Each of these changes widths that both the breakers and placement read, so the one rule of the stage is that **a breaker fits a line against exactly the widths placement spends**.

## Where you work

- Worktree: `<<WORKTREE>>`, branch `<<BRANCH>>`. Work only there; use absolute paths.
- Crate: `<<WORKTREE>>/sigil/crates/sigil-text`. From `<<WORKTREE>>/sigil`: `SIGIL_NO_GPU=1 cargo +1.97.1 test -p sigil-text` and `cargo +1.97.1 clippy -p sigil-text --all-targets -- -D warnings`. Always `cargo +1.97.1`.
- Commit by explicit path, `git -C <<WORKTREE>> commit --only -m "<message>" -- <paths>`, as soon as a file group builds and its tests pass. Never amend, reset or rebase. Do not push.

## Read first, in this order

1. `.claude/memory/text-engine-design.md`: binding. The departures that fall in this stage are the hanging hyphen and the kept-break key; the shared limit is tab stops on straight left-to-right horizontal intervals only.
2. The crate: `src/block/` (`BlockStyle`), `src/layout/` (the driver, glue, the line plan and its steps, `Run` and its kinds), `src/breaking/` (greedy; `optimal/line_sums.rs`, which left one place for tab gaps and room; the kept-break key function), the justification step, and `src/paragraph/` for `Word.tab`, `Word.ideographic`, `ShapedWord.space_width`, `style_at`, and how the hyphen is shaped apart (`"-"`, left to right, in the style of the word's last run).
3. SigilWeave, under `apps/spell-circle-canvas/src/sigilweave/`:
   - `include/sigilweave/layout/TabStops.h`: the stop, its four alignments, the repeat interval.
   - `include/sigilweave/layout/Mojikumi.h`: the classes and the room table; what `empty()` and `classOf` answer.
   - `include/sigilweave/paragraph/Hyphenation.h`, `HangingTable` and `HangingEdge`: the hanging table.
   - `include/sigilweave/layout/LayoutOptions.h`: kinsoku, hanging, mojikumi and tsume are layout-wide; tab stops are per block (`ParagraphStyle`).
   - `layout/ParagraphLayoutInternal.h`: `tabStopsActive`, `ResolvedTabStop`, `tabStopAhead`, `glueAfter`, `mojikumiAfter`, `kFitEpsilon`.
   - `layout/Placement.cpp`, `placeWords`: the tab pre-walk, `cellAfter`, the gap census past the last tab, the hanging amounts, the tab gap in the pen walk.
   - `layout/PlacementTabs.cpp`: `widthBeforeAlignCharacter`, `emitLeader`.
   - `layout/PlacementMojikumi.cpp`, `resolveMojikumi`: the room of every gap.
   - `layout/Greedy.cpp`: the glue a fit adds (tab and room).
   - `layout/KnuthPlassPrefix.h` (`LinePrefixSums`: tab gaps, room, `tabGapsIn`, `tabResolvedNatural`) and `layout/KnuthPlass.cpp` near the tab-resolved natural width and `breakSetting`.
   - `kit/LineTables.cpp` with `include/sigilweave/kit/LineTables.h`: the stock hanging tables.
   - Tests: `layout/test/TabStopTest.cpp`, `layout/test/MojikumiTest.cpp`, `layout/test/LineEdgesTest.cpp`.

The C++ is the specification of behaviour, every rule, constant and tolerance; it is not the specification of the interface.

## What to build

### Tab stops (`src/block/tab_stops.rs`, a step of placement, the glue function, both breakers)

- `tabStopsActive`: tabs resolve when the block's stop list is non-empty or a repeat interval is set. Otherwise a tab gap measures as the word's space width, in breaking and in placement (`UnconfiguredTabsStillMeasureAsSpaces`).
- The stop ahead of a pen, in line-local travel (the pen less the line's start offset):
  1. `kMinTabAdvance = 0.5`: a stop counts only at `position >= pen + 0.5`.
  2. The first explicit stop that counts. SigilWeave takes the first in list order on a list it documents as ascending; take the nearest that counts, which is the same on every ascending list.
  3. Otherwise, with a repeat interval: `base` is the greatest explicit position, or 0; `repeats = floor(max(pen − base, 0) / interval) + 1`; `position = base + repeats × interval`; if that is still below `pen + 0.5`, add one interval. A repeat stop has start alignment and no leader.
  4. Otherwise no stop: the gap is the word's space width.
- The glue after a tab word is `stop − pen` when a stop resolves; that is the width both breakers fit with (greedy adds it at its pen, plus the room after the word; the fit slack `kFitEpsilon = 0.25` is unchanged).
- Placement, a step of the line plan, in this order:
  1. Pre-walk the visual words from pen 0: add each word's width; between words, record the last visual word that ends in a tab, and add its glue at the pen plus the room after it. The tab-resolved natural width is that pen plus the drawn hyphen's width.
  2. `cellAfter`: walk the visual words backwards, summing each word's width plus its space width (none after the last word); the sum restarts at a word that ends in a tab. A tab's cell is the sum after it.
  3. The natural width of a tabbed line is the tab-resolved width; the justification census counts only the gaps after the last tab, and a tab gap is rigid.
  4. In the pen walk, at a tab word: resolve the stop at `pen − start`; `stop_pen = position + start`; the target is the stop for start, `stop_pen − cell` for end, `stop_pen − cell × 0.5` for center, `stop_pen − width_before_character` for a character stop; `pen = max(pen, target)`, so a cell too wide for its stop runs on and the pen never moves back. No room and no justification adjustment is added at a tab gap.
  5. The width before the align character: walk the visual words after the tab; in the first word whose content holds the character, sum glyph advances up to the cluster where it starts and return; otherwise add the word's width, stop at the next tab word, add its space width if not last. If the character never appears, the answer is the whole cell, so the stop behaves as an end stop.
- The leader (`emitLeader`):
  1. Nothing when the gap is not positive, the interval is a contour, or its direction is not exactly (1, 0).
  2. Shape the leader string apart, in the style of the last run of the word before the tab, in the common script, left to right; its face is the one that covers its first character, else the default face. Nothing if it shapes to no glyphs or a non-positive advance.
  3. `repeats = floor(gap / advance)`; the first copy starts at `gap_end − repeats × advance`, so the copies butt against the stop and any remainder is left at the gap's start.
  4. One run a copy, of a leader kind, belonging to the word before the tab, at `interval.origin + (pen, 0)`. The layout holds the shaped leader.
- Breaking:
  - Greedy: the glue at a tab is the stop at the current pen.
  - Optimal: a tab gap enters the line sums with glue 0, no stretch and no shrink, and is listed. A line that contains a tab takes its natural width from a tab-resolved walk of its words (the same glue placement walks), and its stretch and shrink from the gaps after its last tab only. The badness zone reads the plain natural width.
- The kept-break key gains: every stop's position, alignment and align character; the repeat interval. Not the leader: it moves no break.

### Hanging punctuation (`src/layout/hanging.rs` for the table, a placement step)

- `HangingEdge { character, start, end }`: the fraction of the character's own advance that may stand outside the measure at a line's start and at its end. The table is looked up by character; a linear scan is fine, the stock tables are short.
- Stock values, as (start, end):
  - `latin()`:

    | Characters | Start | End |
    |---|---|---|
    | “ ” | 0.85 | 0.85 |
    | ‘ ’ | 0.9 | 0.9 |
    | " | 0.8 | 0.8 |
    | ' | 0.85 | 0.85 |
    | — | 0.4 | 0.4 |
    | – | 0.45 | 0.45 |
    | - | 0.55 | 0.55 |
    | . , | 0 | 0.35 |
    | ; : | 0 | 0.25 |
    | ( [ | 0.3 | 0 |
    | ) ] | 0 | 0.3 |

  - `japanese()`: 、 。 ， ． ｡ ､, each (0, 1.0).
- The step, in placement only, skipped when the table is empty or the interval is a contour:
  - The start amount is the table's start fraction for the first character of the logical first word, times the advance of the first glyph of that word's first segment with glyphs (`leadingAdvanceOf`).
  - The end amount is the end fraction for the last content character of the logical last word, times the advance of the last glyph of its last segment with glyphs (`trailingAdvanceOf`).
  - When the line ends in a drawn hyphen, the end asks about the hyphen (`-`) and its advance. This is the design note's departure.
  - Each needs a non-empty word.
  - The extra width an alignment spends becomes `length − natural + start_amount + end_amount`, and the pen starts at `start − start_amount`. A justified line therefore stretches into its hang.
- Hanging never changes a break.

### Mojikumi and tsume (`src/layout/mojikumi.rs`, a function both breakers and placement call)

- `MojikumiClass`: Ideograph, Opening, Closing, FullStop, Comma, MiddleDot. SigilWeave's Other is the absence of a class.
- `class_at(character)`:
  - the class the table names for it;
  - else Ideograph when the character is full width (`unicode::is_full_width`);
  - else none.
- The room after word *i*, for each gap between word *i* and word *i + 1*:
  1. Nothing unless the table names some character or tsume is non-zero.
  2. Nothing when word *i* ends in whitespace (its glue is the face's) or is empty.
  3. `before` is the class of word *i*'s last character; `after` is the class of word *i + 1*'s first. Nothing if either has none.
  4. `fraction = room[before][after]`. If tsume is non-zero and both are Ideograph, `fraction −= tsume`.
  5. The room is `fraction × em`, where the em is the font size of the style at word *i*'s first byte. Negative closes the gap.
- Room is rigid. It is added after the glue everywhere a gap is measured:
  - in the greedy fit;
  - in the optimal line sums (added to the glue, no stretch or shrink);
  - in the tab pre-walk;
  - in placement's natural width and pen walk.
- It is a pure function of two characters and a size. Compute it at the gap; do not keep a per-word vector unless measurement says so.
- The kept-break key gains the table and tsume.

## The data to declare

- `TabStops { stops: Vec<TabStop>, repeat: Option<f32> }`, a field of `BlockStyle`, empty by default. `Option` because zero is SigilWeave's "none".
- `TabStop { position: f32, align: TabAlign, leader: Option<String> }`.
- `TabAlign { Start, Center, End, On(char) }`. The align character lives only where it means something; SigilWeave's default `.` is `On('.')`.
- `Hanging { edges: Vec<HangingEdge> }` with `latin()`, `japanese()`, `edge(char)`, default empty.
- `HangingEdge { character: char, start: f32, end: f32 }`. A `char`, not a UTF-16 unit, so any plane can hang.
- `Mojikumi`:
  - holds `classes`, a char-to-class lookup, and `room: [[f32; 6]; 6]`;
  - built with a builder that names the characters of a class and the room between two classes;
  - answers `class_of(char)` and `room(before, after)`;
  - is empty by default.
- `tsume: f32`, where 0 is neutral arithmetic, so no `Option`.
- Hanging, mojikumi and tsume live in `LayoutOptions`, layout-wide as in SigilWeave, unless the owner moves them (see the hand-back question).
- The run kind `Leader`: it names the word before the tab and carries the shaped leader. Paint draws it like text in that word's style. Read-outs report it under that word, with an empty text range at the word's content end, as the ellipsis is reported.

## Tests to port (instrument faces; offsets in bytes; a table is one test)

- `TabStopTest.cpp`, 10 cases, 13 instances. All are on Sans, through a layout at the default size.
  - Under `src/layout/tests/tab_stops.rs`, run once under each breaker:
    - `EveryPostTabRunStartsAtItsStop`
    - `AWordThatCannotFitAfterItsStopWrapsInsteadOfLeaking`
    - `JustificationStretchesOnlyTheGapsPastTheStop`
  - Single cases:
    - `RepeatingIntervalAfterExplicitStops`
    - `ContentPastStopAdvancesToNext`
    - `EndAlignedStopPinsTheCellsEnd`
    - `CharacterAlignedStopPinsTheDecimalPoint`: Sans has the digits and `.`.
    - `LeaderFillsTheGapItOpened`
    - `CenterAlignmentShiftsTheResolvedLine`
    - `UnconfiguredTabsStillMeasureAsSpaces`
- `MojikumiTest.cpp`, 3 cases. They are set in machine Japanese in SigilWeave; restate them on HanSans (中, あ) at 20 px. Classes are data, so a table that names 中 Closing and あ Opening tests exactly what the brackets did. Check the face's advance of each before writing widths.
  - `ATableClosesTheGapItNamesAndLeavesEveryOtherGapAlone`: 中あ; room −0.5 closes 10 px within 0.5; the same table with room 0 changes nothing within 0.01.
  - `TsumeClosesTheGapBetweenTwoPlainFullWidthCharacters`: 中あ中 with tsume 0.05 is narrower than with 0.
  - `TheBreakerFitsAgainstTheRoomTheTableAsked`: four characters at a measure that holds them only once tsume 0.2 closes the gaps. More than one line at tsume 0; no more lines at 0.2. Under both breakers, as one test.
- `LineEdgesTest.cpp`, 4 cases.
  - `HangingPunctuationPullsALineBackPastItsStart` and `ATextWithNoTableIsSquaredOnItsAdvances`: Sans, curly quotes, ported as written.
  - `KinsokuNeverOpensALineWithAProhibitedCharacter` and `KinsokuDropsTheBoundaryBeforeAProhibitedCharacter`: machine Japanese. The paragraph's `breaks.rs` already holds two kinsoku cases. Port only what they do not cover, on HanSans with a table naming あ, and say which.
- Add, since SigilWeave has none:
  - a hanging end case with the Japanese table (a line ending in 。 stands one advance past the measure);
  - a hung hyphen case (the departure);
  - the stock hanging tables as one table test.
- Not ported:
  - `LayoutTest.CopiesAndMovesKeepAuxiliaryGlyphsAliveAfterCachePurge` needs an initial letter; it is stage 11.
  - `RunDressingPlateTest`'s tab plate compares pixels.
  - `ParagraphBlockTest` is the CSS partial, out of scope.
  - The stock kinsoku test is already ported.

## What this stage needs from earlier stages

- Placement: a line plan whose steps can read each gap's kind and pen, and can mark a gap rigid. Questions:
  - Does the plan hold the line's start offset?
  - Does it hold whether the interval is straight and its direction?
- Justification: the census must take "only gaps after this visual index" and a rigid kind. Does the justify step read the natural width from the plan, so a tab-resolved width or a hang reaches it?
- The optimal breaker: the slot in `line_sums.rs` for listed tab gaps and room, and the one kept-break key function.
- The paragraph: a way to shape a short string apart in the style of a given run, as the hyphen is. Is `shape_apart` reachable from the layout, or does the ellipsis already expose a path?
- Paint and read-outs: a run kind with no text of its own. Does the ellipsis already settle how such a run is reported and drawn?

## Hand back

Follow the design note's format:

- files and public names, with why each is shaped as it is;
- tests ported and passing, by name;
- every difference from SigilWeave;
- every limit you probed;
- anything that read like a defect in SigilWeave, ported as written and listed;
- which shared files you touched, and how many lines;
- what you did not verify.
