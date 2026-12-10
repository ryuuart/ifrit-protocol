---
name: morning-review-2026-09-14
description: "Overnight 2026-09-13→14 on branch claude/compose-css-parity-ad88b8: paragraph lane + verbs-cascade + image sampling landed (ebe66df0), SQL data sources beside sketches landed (d41cc0e7), two findings queued; the forks taken for the user to revisit — read FIRST when resuming"
metadata: 
  node_type: memory
  type: project
  originSessionId: d2b22f1b-1c0a-4ffb-a3d2-1ff59feb9b23
  modified: 2026-09-13T09:12:46.817Z
---

Branch `claude/compose-css-parity-ad88b8`, night of 2026-09-13 → 14.
Full fork list with reasoning: the session scratchpad's `morning-notes.md`
(11 items); this is the durable summary.

**Landed (each verified: weave/draw/compose/data/sketch tests green,
plate sweep byte-identical, README probes compile):**
- `ebe66df0` the paragraph lane: `weave::Block` partial (leading,
  alignment + last line, justification, hyphenation, tab stops, indents,
  widows/orphans, ragging, breaking strategy, writing mode, locale, the
  CJK line tables), `Element::block()`, `ParagraphStyleSheet` in its own
  header holding partials, a class = one name in TWO sheets (Type in
  `StyleSheet`, Block in `ParagraphStyleSheet`, because rich text reads
  the text sheet and layout sits above both). Every text leaf shaped once
  in the cascade pass. The eleven text verbs and `sampling` now write the
  lane ([[cascade-verbs-are-the-lane]]); their leaf-only options deleted.
- `d41cc0e7` SQL data sources: `SigilDataQuery` — `data::Database` over
  SQLite + DuckDB (`open` by extension, `memory(engine)`, `fromBytes`
  SQLite-only, `query()`→Table, `insert`, `execute`), `DatabaseDecoder`
  on the hub; the sketches folder mounts at `sketch://`, `ctx.local(name)`
  names a sketch's own files, a directory sketch's directory is its own;
  `Assets::database()`; `data_sources` sketch + `cities.csv`/`cities.sqlite`
  beside it (198th plate). vcpkg `sqlite3`, `duckdb`.
- `88fd5794` FINDINGS: sketch_test dies ~1 run in 3 on WebCore's
  `ResourceUsageThread` after `shutdownSharedEngine()` — pre-existing
  scry teardown defect, only the timing is new.

**Forks the user may want to revisit:**
1. bousen's margin callout (a `mark()` child of a vertical column)
   inherited the writing mode; the sketch now states horizontal on the
   callout box so the plate stands. Alternative: exempt marks from the
   block lane by design.
2. `hitTestable` stays per-node (CSS pointer-events would disable
   children); `textFill`/`textStroke` stay leaf-own (carry a
   material/Fill). `lh` still measures the face's line height, not the
   block's leading — follow-up.
3. Names to bless or rename: `ctx.local`, `Assets::database`,
   `sketch://`, `data::Engine::{Sqlite,Duck}`; no `.duckdb` file is
   committed (format is version-bound), a `.sqlite` is.
4. Line count is NOT reduced by the cascade (wave 2: +3851/−3189); the
   win is one statement per style, named — the artifact says so.

**Not done:** S9's live inherited bind (withheld by design); the sanitizer
run; psx_doom_fire's rebuild drift (FINDINGS).

**Afternoon 2026-09-14, build-all verification:** two whole-tree failures
traced to the contraction-off flag (9b8e8fd8), not to the day's sweeps:
`Field.TheWholeLook…` (a bit-exact pin, re-pinned to the value the tree now
computes) and `Blend.DistanceSpacingCountsSpineLength` (a span of exactly
six slots floored to five by the last bit; the count now takes its floor a
ten-thousandth of a slot up). Fixed in 16967a43. The Mac app's Swift target
and the registry bench broke on the same night's commits; fixed in 4b884d50.
Rule written to [[code-fast-verify-once]]: the pre-push pass builds EVERY
target and runs ctest over the whole tree.
