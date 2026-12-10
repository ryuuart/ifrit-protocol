# Stage 7: the optimizing breaker (Knuth and Plass), balance, scores, kept breaks

You are building one stage of a text engine in Rust: the crate `sigil-text` in the workspace under `sigil/`. Before you: Unicode analysis, flows, styles, faces, the shaper, hyphenation, `Paragraph` (words, shaped lazily), and the layout core (blocks, the interval sequence, the greedy breaker, placement, `Layout`). Your stage chooses a block's breaks by total fit: the dynamic program, its emergency pass, balanced ragged lines, the score each line was chosen at, the candidate floor that hands a block to the greedy breaker, and break decisions kept between frames for text that moves. Two other stages run beside you from the same commit, each in its own worktree: justification with the ellipsis (`place/`, `overflow/`) and drawing with metrics and read-outs (`paint/`, new files under `layout/`). Stay out of their files; where you must touch a shared file (`layout/driver.rs`), change as few lines as the work needs and say which in your hand-back.

## Where you work

- Worktree: `/home/user/wt/optimal`, branch `text/optimal`. Work only there. Use absolute paths; the shell's directory drifts between calls.
- Crate: `/home/user/wt/optimal/sigil/crates/sigil-text`. From `/home/user/wt/optimal/sigil`: `SIGIL_NO_GPU=1 cargo +1.97.1 test -p sigil-text` and `cargo +1.97.1 clippy -p sigil-text --all-targets -- -D warnings`. Always `cargo +1.97.1`. docs.rs is blocked; read a dependency's source under `~/.cargo/registry/src/*/`.
- Commit early and often by explicit path: `git -C /home/user/wt/optimal commit --only -m "<message>" -- <paths>` (`git add` new files first). Never amend, reset or rebase. Do not push. End each message with `Co-Authored-By: Claude <noreply@anthropic.com>`. Your session can be cut off without warning and uncommitted work is lost: commit each file group as soon as it builds and its tests pass.

## Read first, in this order

1. `/home/user/wt/optimal/.claude/memory/text-engine-design.md`: the design of the whole engine and the rules every implementing agent follows. Binding: the pipeline rules, units, one idea a file, the documentation conventions, where tests go, the hand-back format, and the section on departures from SigilWeave, most of which are yours to build.
2. `/home/user/wt/optimal/CLAUDE.md` (documentation conventions) and `/home/user/wt/optimal/sigil/README.md`.
3. What exists in the crate and you build on: all of `src/breaking/`, `src/layout/`, `src/block/`, `src/place/`, and `src/paragraph/` (`Paragraph`, `Word`, `ShapedWord`, `shape_to`, `words_revision`, how shaping starts again when the faces change).
4. The specification, SigilWeave (C++), under `/home/user/wt/optimal/apps/spell-circle-canvas/src/sigilweave/`:
   - `layout/KnuthPlass.cpp` (all of it: `knuthPlassBlock`, `placeBreaks`, `breakSetting`, `quantisedMeasure`), `layout/KnuthPlassPrefix.h`, `layout/ParagraphLayoutInternal.h` (`BreakKey`, `BreakStore`, `ChosenBreak`, `glueAfter`, `hyphenTakenAt`, `justifies`, the fit slack), the part of `layout/LineBreak.cpp` that chooses a breaker, reuses kept breaks, and degrades a block, `layout/Greedy.cpp` for what the two breakers share
   - headers `include/sigilweave/layout/{Breaking,LayoutOptions,ParagraphLayout,ParagraphStyle,Justification}.h` (`LineScore` and its documented traps are in `ParagraphLayout.h`)
   - `reference/` chapters on line breaking and the live composer, `README.md`, `FEATURES.md`
   - tests `layout/test/{KnuthPlassTest,BalanceTest,LiveComposerTest}.cpp`, and the optimizing arms of `LayoutTest.cpp`, `LeadingTest.cpp`, `HyphenationTest.cpp`, `OverflowTest.cpp`, `JustificationTest.cpp`, `IncrementalTest.cpp`

The C++ is the specification of behaviour: every rule, constant and tolerance. It is not the specification of the interface. The owner of this code said so directly: do not lean into C++ conventions, make ergonomic choices, share the workspace's types.

## What the layout stage built, which you extend

<<LAYOUT>>

## The data already declared for you (do not reshape without saying why)

- `breaking::Breaking` (`Greedy | Optimal(KnuthPlass)`), `KnuthPlass { tolerance: f32 = 4000, minimum_interval: f32 = 0, candidates: Option<NonZeroU32> = None }`; `LayoutOptions::breaking`, `LayoutOptions::live: bool`.
- `block::HyphenRules` gains `enabled: bool = true` (a block that turns it off breaks at no hyphenation point: the rules refuse every one) and `penalty: f32 = 50`; `BlockStyle::balance: bool`.
- `block::Justification`, a field of `BlockStyle`, with what both breakers read of it: a gap whose space is `w` wide is aimed at `w·desired`, may open by `w·(maximum − desired)` and close by `w·(desired − minimum)` (three accessors on `Justification`; SigilWeave's `wordSpacing`, `spaceStretch`, `spaceShrink` in one `Elastic`), `ideographic_expansion: Option<f32>` (`None` leaves ideographic gaps rigid, SigilWeave's `expandIdeographicGaps = false`), `last_line: Align` (`Align::Justify` is SigilWeave's `justifyLastLine`), `method`. The stage beside you builds the passes that set a justified line; until it merges, a justified line is seated at its start, so your tests of justified text assert breaks and scores, never positions.
- `layout::Score { natural: f32, ratio: Option<f32>, badness: f32 }` as `Line::score: Option<Score>` (a line the greedy breaker set has none), `Layout::degraded_blocks`, `Layout::reused_blocks`.

All of these are declared and nothing reads them yet: you give them their meaning.

## What to build

### `breaking/optimal/`, one idea a file

`knuthPlassBlock` is one function of five hundred lines over thread-local scratch. Here it is a directory, and a reader should be able to open any one file and understand it alone. Suggested (refine and say what you chose):

- `line_sums.rs`: the running totals one block is broken against (content width a word, glue width, stretch and shrink a gap, extended lazily behind the frontier) and the readings a candidate line takes off them. Tab stops and the room a mojikumi table puts after a word are later stages: leave the one place each will enter, no stub.
- `score.rs`: a candidate line's adjustment ratio (every arm, in the order the C++ tests them: the last line that fits, underfull, overfull with and without shrink, the half pixel of grace), badness, demerits, the hyphen penalty.
- `node.rs`: a break node, the arena, the chain read back as chosen breaks.
- `pass.rs`: one pass over a block: shaping pulled as the frontier advances, the active list and its window, paths that end when the flow does, the lifeline when no feasible break survives (loose before overfull), the first word that found no room. Label the steps in line.
- `block.rs`: the block: the pass, the second pass with emergency stretch when the first forced an overfull line, the candidate floor counted across passes, what is returned when the flow ends first.
- `balance.rs`: the bisection over the fraction every interval narrows by, bounded, keeping the line count.
- `kept.rs`: break decisions kept between frames (below).
- `scratch.rs`: the working memory (arena, active lists, totals), cleared and refilled, never freed.

**No thread-local and no global.** The working memory and the kept decisions live in the `Paragraph`, in one private field of a type this module defines, reached through one `pub(crate)` accessor; the paragraph clears the kept decisions whenever its words or their widths go stale (`words_revision` moves, shaping starts again for new faces), which is why no key needs the paragraph's identity or revision.

The chosen breaks are placed through the same line placement the greedy breaker calls, so a line means the same thing under both, and the hyphen questions are asked through `breaking/hyphen_rules.rs`, never restated.

### The driver's choice (`layout/driver.rs`)

For each block: under `Breaking::Optimal`, when `live` and the sequence is uniform, look for kept breaks and place them (`reused_blocks`); otherwise run the optimizing breaker; when it runs out of candidates, hand the block to the greedy breaker (`degraded_blocks`). Port the order exactly.

### Deliberate differences from the C++ (each confirmed by a second reading against its documentation; build these as stated)

- **A hyphen break the block's rules refuse is not taken** (consecutive limit, last word of the block, a block with hyphenation off): a candidate line that ends at such a point is no candidate. The greedy breaker already does this through `hyphen_rules.rs`.
- **A block degraded to the greedy breaker breaks at no hyphenation point.**
- **The last line of a block is scored against its measure less the last-line indent**, as the greedy breaker fits it.
- **The last line a frame holds of a block that continues is not the block's last line**: it is scored and set as an interior line (it justifies, it takes no last-line indent or alignment).
- **A resumed block takes no first-line indent** (the layout stage built this in the sequence; do not undo it).
- **Kept breaks**: decided at the whole pixel below the measure (the dynamic program is run against `floor(measure)`, so a kept list is never set in a measure narrower than it was made for); stored as line ends relative to the block, and placed from the interval the block starts at now; the key is the block's first and end word, the whole-pixel measure, and a hash of everything a break decision reads: the alignment, the justification fields a break reads, every hyphen rule, tolerance and minimum interval, balance, the last-line indent, and (when their stages come) tab stops, the mojikumi table and tsume. Write the hash as one function over the block's style so a later stage adds its fields in one place. Bounded at 256 entries as the C++ bounds it.

## Tests to port (instrument faces only; offsets in bytes; a table is one test; under `src/breaking/tests/` or `src/layout/tests/`)

- `KnuthPlassTest.cpp` (4), `BalanceTest.cpp` (4), `LiveComposerTest.cpp` (6): all. `reused_blocks` and `degraded_blocks` are how the live cases are read.
- The optimizing arm of every parameterised case the layout stage ported with the greedy arm only (`LayoutTest`, `LeadingTest`, `HyphenationTest`, `OverflowTest.LineClamp.WorksUnderKnuthPlassAndExclusions`, `IncrementalTest`), and `JustificationTest.TheWidthAGapIsAimedAtIsWhatABreakIsWeighedAgainst` as breaks only.
- Your own, one promise a test, for each deliberate difference above (the findings queue at `apps/spell-circle-canvas/FINDINGS.md` states the test for each), and: a block whose first pass forces an overfull line is set by the emergency pass; the window never drops the best path on a uniform measure; a kept list placed after the block moved down the flow lands in the block's new intervals.

## Hand back (your final message)

As the design note says: files and what each is; every public name with one line on why it is shaped so; each ported test and whether it passes; every place results differ from SigilWeave and why; every limit, probed; anything in SigilWeave that reads like a defect (file and line); the lines you changed in files other stages share; commit hashes. State plainly what you did not verify.
