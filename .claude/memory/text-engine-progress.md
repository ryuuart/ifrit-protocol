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
| 1 | `unicode/`: line breaks with mandatory flag and strictness, graphemes, words, sentences, script runs, bidirectional levels and visual order, vertical orientation, full width, case mapping, character classes | landed 9241f68; every ported `UnicodeTest` case agrees under ICU4X; bidi classes read from ICU; open: SigilWeave's fourth base direction (automatic, right to left when no strong character) is not there yet |
| 2 | `flow/`: Band, Interval, Contour, Flow, Rect, Columns, LineSet, Outline, Exclusions with shapes and margins | running |
| 3 | `style/`, `fonts/`, `shape/`: styles, Fonts and Face, matching, fallback, metrics, the shaper over harfrust, Shaped, the cache | running |
| 3b | `hyphenation/`: the Hyphenator seam, limits, Liang's method over a TeX table, the embedded dictionaries, soft-hyphen insertion | running |
| 4 | `paragraph/`: Paragraph, spans, Word, analysis, lazy shaping into segments, hyphenation seam and patterns, kinsoku filter, placeholders | |
| 5 | `block/`, `layout/`, `breaking/greedy`, `place/`, `paint/`: blocks and their styles, interval sequence, greedy breaker, placement and alignment, Layout, line metrics, draw into a Picture | |
| 6 | `overflow/` and justification: line clamp, ellipsis, the three justification passes, hyphen rules | |
| 7 | `breaking/` Knuth and Plass, balance, scores, kept breaks and the live composer, candidate floor and degrade | |
| 8 | Tab stops and leaders; kinsoku, hanging, mojikumi, tsume | |
| 9 | Vertical text: orientation segments, tate-chu-yoko, column metrics, vertical feature presets | |
| 10 | The flip: Python binding and `sigil.text` on the new engine, sketches, plates; `over_parley/` and Parley removed; READMEs | |
| 11 | Frames and story: resume, keeps, first baseline, distribution; initial letters; placeholders; beside and warichu | |
| 12 | Decorations, paint layers, choreography read-outs, queries and selectors, rich text and type sheets, text transform, optical kerning, paragraph retention, incremental edits | |
| 13 | SigilWeave defects confirmed by a second reading and entered in `apps/spell-circle-canvas/FINDINGS.md`; `PARITY.md` for the crate; the API list for the owner | |

## Slang (reported to the owner as found, 2026-12-09)

No stage of line breaking is a kernel: analysis, shaping and both breakers are recurrences where each step depends on the last, and a line holds tens of items whose result the CPU needs back. The one place a kernel fits is per-glyph work on thousands of independent glyphs (placement along a contour, a declared per-glyph deviation), drawn as instanced quads from a glyph atlas so nothing is read back; the Rust tree has no such draw path yet (glyphs are filled as paths on the CPU each frame, the atlas is off and excludes rotation). No Slang compiler can be installed in the cloud container (release downloads are refused, the vendored build needs a newer Rust, calling generated C++ needs `unsafe`). The engine therefore exposes per-glyph results as flat parallel arrays and contours as arc-length tables, which is the form a kernel would take; the kernel and the atlas draw path are work for a session with the toolchain.

## Public names for the owner's review

(filled as stages land: name, what it is, why it is shaped so)

**`unicode`** (a leaf; positions are byte offsets)
- `LineBreak { offset, mandatory }`, `LineBreakRules { strictness, word_break, language }`, `line_breaks(text, &rules)`: an iterator; the rules use ICU's own enums and are owned so a paragraph stores and compares them, in place of SigilWeave's locale string (`"ja@lb=strict"`).
- `grapheme_boundaries`, `word_boundaries`, `sentence_starts`: iterators of offsets.
- `ScriptRun { range, script }`, `script_runs`, `script_of`, `is_specific`, `shaper_script`: scripts are ICU's type, never an integer code.
- `BaseDirection { Auto, LeftToRight, RightToLeft }`, `levels(text, base) -> Levels` (`Uniform { level, length } | Mixed(Vec<Level>)`), `visual_order(&levels) -> VisualOrder` (`Logical | Reordered`): the common all-left-to-right answers allocate nothing.
- `Orientation { Upright, Sideways }`, `orientation(char)`; `is_full_width(char)`.
- `TextTransform { None, Uppercase, Lowercase, Capitalize }` with `apply(text, language, opens_word) -> Cow<str>`.
- `is_white_space`, `is_hard_line_break`, `inherits_face`, `is_letter`, `is_upper_case`, `TAB`, `SOFT_HYPHEN`, `OBJECT_REPLACEMENT`; `line_start_prohibited()`, `line_end_prohibited()` (the listings a kinsoku table is made from).
