# Stage 6: justification, and the ellipsis

You are building one stage of a text engine in Rust: the crate `sigil-text` in the workspace under `sigil/`. Before you: Unicode analysis, flows, styles, faces, the shaper, hyphenation, `Paragraph` (words, shaped lazily), and the layout core (blocks, the interval sequence, the greedy breaker, placement, `Layout`). Your stage fills a justified line to its measure and ends an overflowing text with a marker. Two other stages run beside you from the same commit, each in its own worktree: the optimizing breaker (`breaking/optimal/`, and the driver's choice of breaker) and drawing with metrics and read-outs (`paint/`, new files under `layout/`). Stay out of their files; where you must touch a shared file (`layout/driver.rs`, `layout/layout.rs`), change as few lines as the work needs and say which in your hand-back.

## Where you work

- Worktree: `/home/user/wt/justify`, branch `text/justify`. Work only there. Use absolute paths; the shell's directory drifts between calls.
- Crate: `/home/user/wt/justify/sigil/crates/sigil-text`. From `/home/user/wt/justify/sigil`: `SIGIL_NO_GPU=1 cargo +1.97.1 test -p sigil-text` and `cargo +1.97.1 clippy -p sigil-text --all-targets -- -D warnings`. Always `cargo +1.97.1`. docs.rs is blocked; read a dependency's source under `~/.cargo/registry/src/*/`.
- Commit early and often by explicit path: `git -C /home/user/wt/justify commit --only -m "<message>" -- <paths>` (`git add` new files first). Never amend, reset or rebase. Do not push. End each message with `Co-Authored-By: Claude <noreply@anthropic.com>`. Your session can be cut off without warning and uncommitted work is lost: commit each file group as soon as it builds and its tests pass.

## Read first, in this order

1. `/home/user/wt/justify/.claude/memory/text-engine-design.md`: the design of the whole engine and the rules every implementing agent follows. Binding: the pipeline rules, units (byte offsets into UTF-8, `f32` lengths, kurbo points), one idea a file, the documentation conventions, where tests go, the hand-back format, the section on departures from SigilWeave.
2. `/home/user/wt/justify/CLAUDE.md` (documentation conventions) and `/home/user/wt/justify/sigil/README.md`.
3. What exists in the crate and you build on: all of `src/place/`, `src/layout/`, `src/block/`, `src/breaking/`, and enough of `src/paragraph/` and `src/shape/` to know `Word`, `ShapedWord`, `Segment`, `Shaped`.
4. The specification, SigilWeave (C++), under `/home/user/wt/justify/apps/spell-circle-canvas/src/sigilweave/`:
   - `layout/Placement.cpp` (`placeWords`: the census of a line, the seating, the justified arm with its three passes, the pen walk under a fit), `layout/PlacementSegments.cpp` (how a segment is emitted under a `GlyphFit`), `include/sigilweave/layout/PositionedRun.h` (`GlyphFit` and what it answers), `include/sigilweave/layout/Justification.h` (every option, documented), `layout/ParagraphLayoutInternal.h` (`justifies`, `gapKind`, `clustersOn` and the helpers the passes call)
   - `layout/Ellipsis.cpp`, `include/sigilweave/layout/Overflow.h`, and the part of `layout/LineBreak.cpp` that calls the ellipsis
   - `reference/` chapters on justification and overflow, `README.md`, `FEATURES.md`
   - tests `layout/test/JustificationTest.cpp`, `layout/test/OverflowTest.cpp`, and the justified cases of `LayoutTest.cpp` and `PlaceholderTest.cpp`

The C++ is the specification of behaviour: every rule, constant and tolerance. It is not the specification of the interface. The owner of this code said so directly: do not lean into C++ conventions, make ergonomic choices, share the workspace's types.

## What the layout stage built, which you extend

<<LAYOUT>>

## The data already declared for you (do not reshape without saying why)

`block::Justification`, a field of `BlockStyle`, read when `align` is `Align::Justify`:

- `method: JustifyMethod` (`Auto | InterWord | InterCharacter | Off`), as SigilWeave's `JustificationMethod` (`Off` is its `kNone`).
- Three passes, each one `Elastic { minimum, desired, maximum }`:
  - `word_spacing`, in multiples of each gap's own space width; default `0.667 / 1.0 / 1.5`. SigilWeave's `wordSpacing` is `desired`, its `spaceStretch` is `(maximum − desired) / desired`, its `spaceShrink` is `(desired − minimum) / desired`. A gap whose space is `w` wide is aimed at `w·desired`, may open by `w·(maximum − desired)` and close by `w·(desired − minimum)`; `Justification` has the three accessors both breakers and you call, so the breaker weighs exactly what placement sets.
  - `letter_spacing`, in em; default all zero (the pass is closed).
  - `glyph_scale`; default all one (the pass is closed).
- `ideographic_expansion: Option<f32>` in em, default `Some(0.5)`: SigilWeave's `expandIdeographicGaps` and `maximumIdeographicExpansion` as one value; `None` leaves ideographic gaps rigid.
- `inter_character_limit: f32` in em, default `0.5`.
- `last_line: Align`, default `Align::Start`: SigilWeave's `lastLineAlignment` and `justifyLastLine` as one value (`Align::Justify` justifies the last line).
- `single_word: SingleWord` (`Align | Justify`).

`layout::Overflow { max_lines: Option<NonZeroUsize>, ellipsis: String }` (an empty marker is none) is `LayoutOptions::overflow`; the line clamp already reads `max_lines`. `Layout::ellipsized: bool`, `RunKind::Ellipsis` and `Run::fit: GlyphFit` (declared with the four fields SigilWeave's has and nothing that reads them) are declared and unused: you give them their meaning.

## What to build

### Justification, as steps of the placement pipeline

Placement is a pipeline over a line plan. Add your work as steps between seating and emission, one idea a file under `src/place/` (suggested: `census.rs` for what a line holds that a fit can move, `justify/gaps.rs`, `justify/letters.rs`, `justify/scale.rs`, `justify/inter_character.rs`, `justify/mod.rs` for the order of the passes and what returns to the gaps, `fit.rs` for `GlyphFit`'s arithmetic). Port exactly:

1. **The census of a line**: space gaps, ideographic gaps, rigid gaps, the stretchable glue, the letter opportunities, the shaped width a scale acts on, what the line's end does not count. State once what kind a gap is; the optimizing breaker asks the same question.
2. **What a justified line is aimed at**: every pass's desired value widens the line before anything is fitted.
3. **Pass one, the gaps**: equal shares; the ideographic ceiling; the stretch limit that holds only when a later pass has room; shrink in proportion and never past the limits, ideographic gaps closing a little too.
4. **Pass two, letter spacing**, and **pass three, glyph scale**, each spending what the pass before left, each bounded by its own two limits; the lone word that justifies when asked.
5. **What no pass could spend goes back to the space gaps**; the ideographic gaps take none of it.
6. **The inter-character method**: every cluster and every separator one opportunity, the cap, what the cap holds back.
7. **Which method `Auto` is** for a line, exactly as the C++ resolves it.
8. **The last line of a block** takes `last_line`; **`Off`** sets a justified line at its start; a line that ends at a mandatory break is a last line.
9. **The pen walk under a fit**: a segment is as wide as the fit makes it; the last segment holding glyphs in the visually last word closes the line; the hyphen a break drew follows its word and the line ends on the measure.

`GlyphFit` answers where a glyph of a run sits and how far it moves the pen (`offset_of`, `advance_of`, `spacing_after`, `ends_cluster`, `plain`), and the one glyph walk `Layout` already has must read it, so every consumer (drawing, read-outs, outlines) sees fitted positions with no code of its own. A glyph scale is drawn too: say in your hand-back what the drawing stage must read to draw a scaled run (it reads `Run::fit` and `Shaped::scale_x`).

### The ellipsis (`src/overflow/`)

Port `Ellipsis.cpp` with one deliberate difference, already recorded in the design note: **the marker is fitted to the interval of the last placed line**, not to the flow's last interval. Otherwise exactly: when a marker is set at all (text overflowed, a marker is given, the last line stands on a straight interval); the marker shaped in the style of the text it cuts, as a segment the layout owns (`RunKind::Ellipsis`, whose text range is empty at the cut point); words dropped from the line's end until line and marker fit (`start + length − marker + 0.25`); how the cut line is seated again; a column's foot in vertical text; a contour reports its overflow with no marker; `Layout::ellipsized`.

## Tests to port (instrument faces only; offsets in bytes; a table is one test; under `src/<module>/tests/`)

- `JustificationTest.cpp`: all seventeen cases (`Justification.*`, `JustificationMethod.*`). Two weigh a break against the width a gap is aimed at under the optimizing breaker; port their greedy arm and name what you left.
- `OverflowTest.cpp`: all that need no optimizing breaker (`LineClamp.WorksUnderKnuthPlassAndExclusions`: the greedy arm; name what you left).
- `LayoutTest.cpp`: the justified case and the auxiliary-glyph case the layout stage left. `PlaceholderTest.cpp`: the justified case it left.
- Your own, one promise a test: a justified line's last glyph ends on the measure under each method; the residual returning to the gaps when both later passes stand at their limits; the walk's positions agreeing with `GlyphFit::advance_of` summed; the marker's cut point.

## Hand back (your final message)

As the design note says: files and what each is; every public name with one line on why it is shaped so; each ported test and whether it passes; every place results differ from SigilWeave and why; every limit, probed; anything in SigilWeave that reads like a defect (file and line); the lines you changed in files other stages share; commit hashes. State plainly what you did not verify.
