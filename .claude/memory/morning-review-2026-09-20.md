---
name: morning-review-2026-09-20
description: "Overnight 2026-09-20 mandate (\"keep going, don't stop, take recommended approaches, review in the morning\") — what ran, the forks I took on the user's behalf, and what waits for their word — read FIRST in the morning"
metadata: 
  node_type: memory
  type: project
  originSessionId: 1b414adc-4f51-4daa-8d77-51c98d3a3bad
  modified: 2026-09-20T08:41:40.329Z
---

User, ~03:45 on 2026-09-20, going to sleep: "Remember to keep on going don't stop and take
recommended approaches with a review in the morning. Don't stop. I'm going to sleep. Try to
weave these things in between as you prioritize and work this through." → overnight I take the
recommended default of every open decision, record it here, and weave the three campaigns
together: Python parity ([[python-parity-campaign-2026-09-19]]), the architecture and
conciseness pass ([[architecture-conciseness-pass]]) and the CSS and vocabulary design
([[css-selectors-and-verbs-request]]). Standing rules hold: subagents on `model: opus`
([[agents-on-opus]]); build the one target, no per-change gates ([[code-fast-verify-once]]);
commit by explicit file paths, never push, never run the refinement pass on my own; another
hand's uncommitted sketch edits and mise.toml are never staged.

## READ THIS FIRST — your usage budget
At 08:21 on 2026-09-20 the plan limits read: **Weekly · all models 47% used**, six days before it
resets (the week began about five hours before this session did, so nearly all of that is this
session: roughly 30M subagent tokens across waves 1–3, the audit and Stages 0–2). The 5-hour window
ran out at ~08:10 and killed four workflows mid-flight (wave 3, the Compose reshape, the prose pass,
findings round 2); it reset at 08:20. What is LEFT of the three campaigns is roughly 70–80M tokens —
MORE than the remaining weekly quota. So it cannot all run this week, and you must choose.
What I did after the reset (a fork, amend it): resumed at a deliberately lower pace and only what is
worth most — (1) finish wave 3's interrupted FOUNDATION packages and integrate them so the tree is
coherent (material/relocate was left half-written and uncommitted; four Python declaration checks were
red), (2) FINDINGS round 2, (3) the EIGHT binding packages that unblock the most sketches
(geometry silhouettes 62, skia surfaces 32, skia fonts 26, motion schedule 23, standalone pen 22,
frames 13, polylines 12, skia paths 11), four authors at a time, (4) the FIRST FIVE links of the Compose
reshape only (baseline plates, header split, free sugar, the libclang migration engine, the box
renames) — one agent at a time. Held back: the prose pass, the other ~73 bind-now packages, reshape
links 4c-text onward, the kit fold, Stage 6. The heartbeat now reads the plan limits first and launches
nothing new once the weekly figure reaches 65%.
YOUR CALL: how much of the week to spend here (or enable extra usage), and the order: the rest of the
reshape (the CSS and vocabulary design, ~20M), the rest of Python parity (~30M+), or the prose pass (~4M).

**Order decided by the user before sleeping:** reshape the C++ first and bind Compose to Python
LAST; bind now only the packages the reshape does not touch; briefs in headers, prose in the
reference; no tracked text file of 1000+ lines.

## Forks taken overnight (amend any of these)
(appended as the night goes; each entry: what I chose, the alternative, why, how to undo)

- 05:35 — SKETCHES WITH ANOTHER HAND'S UNCOMMITTED EDITS (100 paths, listed in scratchpad
  `plan/foreign-dirty-paths.txt`): every rename reaches them, and `git commit --only` would sweep that
  hand's work into my commits. I wrote `tools/commit_transformed.py`: a migration is a script; the
  commit takes each such file AS AT HEAD with the script applied (private index → write-tree →
  commit-tree → compare-and-swap of the branch → shared index refreshed for those paths), so only the
  scripted change is committed and the other hand's edits stay uncommitted in the working tree with the
  rename applied on top. Tested in a throwaway repository. Alternative not taken: committing that
  hand's three-day-old work on their behalf.
- Agents sign commits with the attribution line their own session gives them (some say Opus 5): left
  as is, because it is the truthful author.
- 08:20 — In Stage 4m I included the CSS longhands (`fontSize`, `fontWeight`, `lineHeight`, `textAlign`…
  writing the same font/block lanes, `font(...)`/`block(...)` kept as shorthands): you leaned that way
  ("Font and block are confusing where there are existing verbs") but never gave a final word. It is
  the last link of the chain, so it is cheap to drop.
- 04:25 — ARCHITECTURE PLAN: took every recommended default of the synthesis (plan/architecture-plan.md).
  The twelve it says are yours, with what I am proceeding on: (1) sketch::kit FOLDS into compose::kit
  after the cascade lands; (2) colours in Compose signatures become material::Color inside the reshape;
  (3) library umbrella headers go, one-feature shelves stay; (4) the padding/margin/inset order swap is
  done in two steps through `Edges` for the 363 order-sensitive sites only; (5) the custom-property
  table moves DOWN to SigilWeave so one inherited value serves Compose, the Pen and the paragraph layer;
  (6) the 5.1k-line Qt gallery in sigilweave/examples is lifted into Sketchbook and deleted, but only
  after Sketchbook has declared parameters (so: not tonight); (7) a chapter lives in ONE home,
  <library>/reference/; (8) a header brief is capped at 6 lines (10 for a class), `@trap` and `@silent`
  mandatory where they apply; (9) PARITY.md becomes generated with ~150 editorial lines; (10) weave's
  and world's `Selector` keep their names, only Compose's is qualified (`ElementSelector`); (11) the
  1000-line ceiling does not cover generated ledgers and data assets; (12) `compose::kit::formatted`
  moves to SigilMeasure and `compose::document::` to compose/core. Element-level: text properties sit
  in Declarations but the text verb mixin is inherited by Rule and Text only; declared state is plain
  fields plus two 64-bit masks with a rare keyword table; `stroke` and `foreground` both stay (one
  slot, said once); `at` and `rect` stay and widen to Dimension; `flexDirection(Direction)` and a
  `Wrap` enum are added with row()/column() kept; the cascade pass owns transition retargets; grid
  verbs become gridCells / gridCellAlign; C++20 with CRTP stays.

- 03:20 — merged the three comment-only header branches by taking the branch side of every
  Element.h conflict and keeping main's `varDefaults` (code proven identical with comments
  stripped). NOTE the tension with the later "briefs in headers" decision: those merges ADDED
  about 4,000 comment lines tree-wide (Element.h 1402 → 1703); the header-prose audit decides
  which of them move to reference pages. Undo: none needed; the trimming pass supersedes.
- Generated declarations become build products; `apps/python/sigil/stubs/` is deleted from the
  repository (user asked; recorded here because it removes 39 tracked files).

## What ran
(appended as waves finish)
- 03:22–03:40 — WHOLE-TREE BUILD after wave 1 and the header merges (`cmake --build build
  --config Release -- -k 0`, 1,759 steps): exit 0. Every target builds, the sketches included,
  with another hand's uncommitted sketch edits in place.
- 03:26 → wave 2 (wf_de8163f4-212): packaging with declarations as build products, binding
  skeleton + manifest, the CRT as three recipes, Sketchbook's pipeline precompile, then ledgers.
- 03:40 → architecture and conciseness audit (wf_65e38c29-0e9), read-only, nine readers + synthesis;
  DONE 04:20. Reports: scratchpad `plan/architecture-*.md`, the ordered plan in
  `plan/architecture-plan.md` (Stages 0–6), digest `plan/architecture-result.json`. Headlines:
  Element.h is 79% prose, 25 of its 152 declarations are pure forwarders; the two kits are 12.8k lines
  behind ~394 names and every sketch::kit twin is a theme-defaulting forwarder (merged ≈6.2k lines,
  ≈230 names); 29 forbidden umbrella headers (nine with no user); public headers are 57% comment and
  the brief rule moves 12.4k lines to reference pages; 89 duplicated type names (the survey's `State`
  case is NOT a collision; the real one is sketch::kit rewriting compose::kit, and five spellings of
  `Fit`); the heaviest SDK in a sketch translation unit is Boost then glm then Skia — closing six
  private doors cuts a sketch TU's header lines 47% with no signature change; 83 of 115 Python packages
  BIND NOW, 7 split, 25 wait. Net estimate: −8,300 lines, ≈22,400 relocated, every hand-written file
  under 1000 lines.
- 04:22 — a Sketchbook `--shot` capture launched by the precompile agent had held the build slot for
  29 minutes (the display is asleep, so window captures never return). Killed it; `buildslot.py` now
  stops any job past its limit (5400 s build, 1500 s run) with everything it launched. WINDOW-LANE
  CHECKS CANNOT RUN OVERNIGHT: they are owed in the morning (see "Waiting").
- 04:30 → Stage 0 lanes that rename nothing (wf_bc4fd4d1-e21): verbatim README chapter splits
  (compose + TYPOGRAPHY; geometry, world and the other unowned long files) and long test/source splits
  (the nine Compose grab-bag tests; io, data, geometry, core bench, api_doc_probes.py).

- 05:27 — STAGE 0 rename-free lanes DONE (wf_bc4fd4d1-e21, 20 commits): compose README 2365 → 804 and
  TYPOGRAPHY.md 1264 → 44 (an index) with eleven verbatim chapters under compose/reference/, probes
  at 0 unresolved; geometry, world and io READMEs split into eleven registered chapters; the nine
  Compose grab-bag test files split by subject (1,165 cases byte-identical before and after); the quic
  transport, the data schema generator, weave placement helpers, the compose bench, the material
  effect cases and `api_doc_probes.py` (now a package) split by subject, 4,175 ctest names unchanged.
  Left over: README targets of 300–500 lines need Stage 0d and Stage 6 rewrites; sketch, python and
  material READMEs wait for their owners; Element.h and PaintContent.cpp wait for Stages 4 and 6.
- 05:40 → Stage 0a SDK doors + Stage 0d shared testing page + STAGE 1 decided renames outside Compose
  in four lanes + a closing whole-tree build and straggler sweep (wf_485bb017-53a).

- 06:42 — STAGE 0a + 0d + STAGE 1 DONE (wf_485bb017-53a, 65 commits), whole tree builds, 4,054 of
  4,056 tests pass. 0a: glm narrowed, four private Boost containers off public headers, 34 dead Skia
  includes gone, SkCanvas forward-declared (a sketch's Session.h glm cost 22,500 → 5,505 lines; Hub.h
  Boost 34,898 → 0). 0d: the build-and-test contract once in docs/overview/testing.md (net only −160
  lines: most of each section was library-specific after all). Stage 1 renames landed:
  Formation::{Center, Inner, Outer}; path::Frame → PolarFrame; Grid's one-letter members spelled out;
  compose::Fit and VideoFit folded onto material::skia::Fit; Table::Fit → ColumnSizing; sketch::Fit →
  sketch::Placement; ONE `material::Backface`; draw::Silhouette deleted; material::Kind →
  ParameterType; sdf::Kind → SdfShape; world graph/light Kind → ResourceKind / LightKind;
  weave::Silhouette → **FlowShape** (NOT Exclusion: `weave::Exclusion` already exists in the same
  header) with namespace `weave::flowshape`; measure::Table → CheckTable; compose::Table →
  compose::layouts::Table; pop::Lane → Attribute; pop::Atlas → AtlasCell; sketch::Lane → LaneCost;
  instancing::Atlas → CellSheet; Hub::blob deleted (fetch); io::Blob deleted (Bytes);
  selectors::lines / sentence deleted; alternatingAlong → alternateAlong; one angle constant owner
  (core::angle); the arithmetic constructor on motion::Animatable<float>.
- 06:50 → STAGE 2 (wf_adc8d235-397): umbrella headers go (feature shelves stay), SigilDraw's mirrored
  brush verbs, the geometry kit's doubled factories, Placers; closing whole-tree sweep.
- 06:15 — BINDING SKELETON landed green (7aec4f97): one directory per library under
  src/common/python and src/sketch/python, 118 packages (115 + 3 seams) each with its own source file
  and an EMPTY bind function already declared and called in the one registration order, a helper to
  extend a class another file registered, CMake lists and link libraries complete, public-surface rows
  and refinement fragments in place, `plan/manifest.json` (10 dependency levels, 13 foundation packages,
  nativeChanges by library) checked by `plan/check_manifest.py`; 193 Python tests still pass.
- 07:00 → WAVE 3, bind-now (wf_1388bffd-40a): planner (writes `plan/wave3-plan.json`) → one native-change
  agent per library → foundation packages in file-disjoint chains → binding authors level by level
  (they only syntax-check) with ONE integrator per batch of up to 16 (build, import, suite, fix forward).
  Expect this to run through the day.
- 08:05 — STAGE 2 DONE (wf_adc8d235-397, 16 commits): nineteen umbrella headers deleted (their
  @defgroup blocks moved to per-library docs/Groups.dox; ten one-feature shelves kept; 73 sketch files
  had their includes rewritten to leaves), SigilDraw's mirrored Polygon brush verbs gone (Python names
  removed with them), the geometry kit's seven doubled shaper factories gone; whole tree builds, 4,219
  tests with 6 red, none Stage 2's (two long-red sketch-host cases + four Python declaration checks that
  wave 3's foundation agents broke in passing and its integrator owns). Left for later stages:
  sigilcompose/Compose.h (Stage 4a) and the two Kit.h shelves (Stage 5).
- 08:10 — WAVE 2 DONE (wf_de8163f4-212): packaging with declarations as build products (c7f96251 +
  repairs; `apps/python/sigil/stubs/` is gone; `typing/generate.py --declarations` writes
  build/python/sigil/**.pyi when sigil_python links; bound classes report `sigil.*`; `sigil.native` gone;
  material.Paint / Effect lifted); skeleton (above); the CRT as three recipes composed by kit::crt
  (Crt.sksl deleted); Sketchbook warms and records pipeline keys off the render thread; LEDGERS:
  FINDINGS.md went from 21 headings to 12 (17 removed as resolved, 8 new or narrowed), PARITY.md rows
  corrected. `check_wheel.py` was updated but NOT run (it needs a uv wheel build).
- 08:20 → STAGE 4, THE COMPOSE RESHAPE (wf_3302394a-095), serial: baseline plates of a ~20-sketch
  sample → 4a header split → 4b free sugar + display/boxSizing/flexDirection → the libclang migration
  engine → 4c renames (box, then text) → 4d argument-order swap via Edges → 4e appear deleted → 4f typed
  Text/Image/Band → 4g material::Color in signatures → 4h house Cap/Join → 4i computed style → 4j
  declarations + inherit/initial/unset → 4k triggers on computed values (plates may move) → 4l selectors,
  applyStyleSheet, operators, calc → 4m rule scope, span(where, declarations), HTML-shaped paragraphs and
  the font/block longhands. Risky links are reviewed and repaired. Expect a day or more.
- 08:25 → STAGE 3 prose pass outside Compose (wf_51d2e8ae-1a4), four comment-only WORKTREE lanes; their
  branches need merging at a quiet point (one full rebuild).
- 08:35 → FINDINGS round 2 (wf_f37d5170-379): the three geometry rail/strand entries, the live host's
  compiler command + the two long-red tests, the pipeline/sink entries, SurfaceParameters colour space.
- ~08:10 — THE 5-HOUR USAGE LIMIT stopped everything: wave 3 had finished its plan, all seven native
  lanes and six of twelve foundation packages (value-split, camera, host-context-surface,
  value-copy-protocol, canvas-seam, optional-library-presence); Stage 4, Stage 3 and findings round 2
  had not got past their first agent. No worktree was left behind. 209 commits on the branch.
- 08:30 → resumed (see READ THIS FIRST): wave 3 from its cache (wf_1388bffd-40a, args: skip the two
  Compose foundation packages, only the eight top packages, width 4), findings round 2
  (wf_e1f7cd38-f3e), the Compose reshape's first five links (wf_ef10f6c3-bb7). Every agent now carries
  a rule: commit early, and treat uncommitted files in its own paths as a predecessor's interrupted work.
- 08:45–10:20 — THE USER IS AWAKE and steering: (1) "Should do prose and css pass" → those come first;
  (2) stop launching at **80% weekly all-models** (it read 56% at 09:25); (3) "You can use fable now…
  Change to opus once you reach 80% usage" → new agents run on Fable until Weekly·Fable reaches 80%;
  (4) Python is incremental in the order **Compose, Weave, Motion, IO, Data, Image, Video**; (5) "commit
  what we have and bring the worktree here. We have little disk space" → NO MORE WORKTREES.
- PROSE PASS: all four lanes finished on Opus (wf_1b10975d-e46); two had been cut from the stale `main`
  branch (277 commits behind) and conflicted everywhere, so their work was re-applied onto the current
  tree. Merged into the checkout as 8135dade (geometry, core, skia, material, image, scry, io, data,
  world, draw, video, seer; weave's pages). Every worktree is removed. Measure and weave's header briefs
  were carried over uncommitted and a finishing agent completes them in the main checkout
  (wf_82ae2354-185), then deletes the two stale branches. LESSON: `isolation: 'worktree'` may branch
  from `main`, not from HEAD — check the merge base before trusting a worktree.
- Wave 3 foundation is complete (all twelve). Resumed on Fable (wf_1388bffd-40a, width 3): the two
  Compose foundation packages → integrate → increment 1 Compose's eight bind-now packages → increment 2
  Weave's eight. Motion, IO, Data, Image, Video follow in later resumes (lists in scratchpad
  plan/python-increments.json).
- The reshape resumed on Fable for six links (wf_ef10f6c3-bb7): baseline done; 4a the header split had
  one commit in when it was switched over; then 4b, the migration engine, 4c box, 4c text.
- FINDINGS round 2: the live host's compiler command and both long-red tests fixed; the shader-error
  sink fixed; SurfaceParameters settled (its colours are held as typed, in the encoding the maps beside
  them are in — the first fix's sRGB-to-linear conversion was reversed in repair); geometry rails and
  strands in repair.
- 10:09 — FINDINGS ROUND 2 DONE (wf_e1f7cd38-f3e, ~2.0M tokens): the three geometry entries fixed at the
  root (corner search keeps the near side so a join is struck AT the vertex; a join answers for its
  place once; a miter's window is its own reach; the chord between a strand's contours is never
  offered to the crossing test), both long-red sketch-host cases green, the shader-error sink locked,
  the recorded-key replay narrowed. FINDINGS.md now holds EIGHT entries: three sketch follow-ups
  (ruby_kenten, ksp_mapview, the MAGI study), `Element::fill` refusing a material (the reshape's colour
  link closes it), and four deeper ones the round uncovered and did not chase — a surface is lit in
  linear light and presented with no transfer function on either path; a stack's programs cannot be
  warmed before the sketch wearing it is read; replaying a recorded pipeline key walks a null name; a
  varying rail's fold is struck at one width and met at another. PLATES THE REFINEMENT PASS MUST
  REBASE: every scene with a constant rail, inset outline, bevel, lane or band (sub-pixel, the join now
  sits on the vertex), `formation_bands` certainly, `border_weave` likely, `sigillum_aemeth`, and the
  three splat/PBR scenes the second group names (scratchpad plan/findings2-result.json).
  Usage at 10:10: weekly all-models 60%, 5-hour 54%, weekly Fable 13%.
- 10:35 — PROSE PASS OUTSIDE COMPOSE COMPLETE (finisher wf_82ae2354-185 on Fable, 0.28M tokens): measure
  (8 pages; header comments 500 → 398) and weave (50 headers; 3,758 → 2,587 comment lines; 48 @trap,
  18 @silent) committed; io's two publish headers trimmed; docs/README.md gained "What a comment in a
  header says"; all eight probe targets build with 0 unresolved; the two stale branches are deleted
  (tips 91603f08 and bc5e871e recoverable until garbage collection). Left: about sixty briefs in io,
  data, world, draw, video and seer run one to three lines over the 6/10-line cap (their prose is
  already on pages; re-touching Hub.h, Transport.h, Connection.h would force wide rebuilds), and
  data/decode/FlatBuffer.h keeps a 20-line banner. Compose's and sketch's headers ride Stage 6.
- ~11:20 — the 5-hour window ran out AGAIN (Fable agents spend it faster than Opus did); it reset at
  13:20 and the heartbeat picked up at 14:34 with weekly all-models 71%, weekly Fable 35%, 336 commits.
  Landed before the cut: reshape 4a THE HEADER SPLIT (Element's verbs are CRTP mixins under
  core/verbs/, reviewed and repaired, plates byte-identical against a 28-sketch baseline); wave 3's
  foundation integrated (all fourteen), Compose `feed` and `masks` bound, `derive` committed, `instancing`
  half-written. Cut mid-flight: 4b (uncommitted edits in verbs/Depth.h, Effects.h, Transform.h).
- 14:36 → with nine points left under the 80% ceiling: reshape resumed for 4b, the migration engine and
  the box-side renames (wf_ef10f6c3-bb7, links 4, Fable); wave 3 resumed only to finish `derive` and
  `instancing` and INTEGRATE the four Compose packages so the tree is coherent (width 2, Fable). Nothing
  else launches; the ceiling will be reached during these.
- 14:35–15:10 — the user: "Alright, continue"; then, by prompt: KEEP the flex-column model with NO new
  inline authoring (no paragraph({...}) / inlineBox; an element in a line stays a rich-text slot) and
  flex keeps row/column (physical, @trap) while text columns become `textColumns`; then: "Once we
  get to 90% weekly use, try to stabilize whatever we have and … focus in documenting remaining
  steps for future passes." Usage at 14:57: weekly 76%, Fable 45%. The reshape script is now
  restartable from any link (`args.from`), a standalone `bind-increment.js` exists for new sessions,
  the plate baseline and all scripts are copied to memory/reports/…, and the hand-off is written:
  [[next-passes-2026-09-20]]. The heartbeat launches no new feature work from 84% and runs the
  stabilisation pass at 88–90%.
- 15:35 — the Compose binding increment finished GREEN (feed, masks, derive, instancing: 200 new cases;
  the whole Python suite 645 OK, 4 skipped; 357 commits). Usage: weekly all-models 80%, Fable 52%,
  5-hour 36%. Only the reshape chain is running (4b landed FlexDirection/FlexWrap; the migration
  engine and the box renames follow in this run). Nothing new is launched: the chain and the
  stabilisation pass will use what is left under 90%.
- 20:17 — THE RESHAPE RUN ENDED at the 90% mark (weekly all-models 90%, Fable 73%; 376 commits): 4b
  free sugar, the libclang migration engine (reviewed: two blockers repaired), and 4c THE BOX-SIDE
  RENAMES in 17 commits (borderRadius, justifyContent, flexGrow/Shrink/Basis, aspectRatio, gridArea/
  gridCells/gridCellAlign, filter, backdropFilter, blendMode, imageRendering, cacheScale, layerStyle,
  overflow, decorationOutline, the echo preset, at/rect in any unit) — whole tree builds, Compose/kit/
  sketch/Python suites 1398/1398, Python package 646 OK, all 28 plates byte-identical. Per the user's
  rule the pass STOPS here: heartbeat deleted, an interrupted agent's correct PARITY.md fix committed
  (88fe8b58), the engine, road scripts and the run's digest copied to memory/reports/…, a whole-tree
  build and one full ctest run by hand as the stabilisation check, and the hand-off refreshed:
  [[next-passes-2026-09-20]]. During the evening the user also decided: selectors keep their place in
  the order (link 13); the of-type family, `nth-child(… of S)` and `:has()` are IN.
- 20:50 — STABILISATION CHECK GREEN: whole tree builds (exit 0) and the full ctest passes 4,114 of 4,114
  (gpu and window labels excluded, one WebRTC helper skipped) at 88fe8b58. The pass is closed at 90%
  weekly usage; nothing is running, no heartbeat is scheduled.
- 20:55–22:11 — BY THE USER'S WORD ("Scoped core on Opus, but branched out from this branch and remember to
  merge it"): the SELECTORS CORE was built on `claude/css-selectors-core` in this checkout (no worktree)
  by two Opus runs of ~0.3M tokens each — the value, parser, specificity and chapter; one review
  (four should-fix, no blocker); then the repairs, `compose::Rule`/`StyleSheet`, `applyStyleSheet` and
  matching inside the cascade pass in four committed steps — and MERGED as 29290b36 with a merge
  commit; the side branch is deleted. Compose suites 1026/1026, whole tree builds, additive. An
  illustration of `aero_desktop` against the completed API was sent to the user and kept under
  memory/reports/…/examples/. 383 commits, none pushed. The pass is closed.
- 22:45 — STRICT SCOPING merged (65a1e010 on a side branch, merged with a merge commit): the user expected
  `.page .swatch` to work only inside the subtree a sheet was applied to; MDN's @scope page agrees
  (a bare selector behaves as if `:where(:scope)` were prepended; scoped rules cannot escape the
  subtree), so my earlier "ancestors may match above" was wrong and is fixed. Compose suites 1028/1028.
- 23:30 — the user asked to port the selectors to PYTHON: done on a side branch by one Opus agent (0.23M
  tokens), merged as 5107d107; PARITY.md credited (54841c32). 388 commits, none pushed. Also decided
  tonight: ONE STYLESHEET (weave::StyleSheet/Rule and Element::styleSheet are retired in reshape link
  13; Weave keeps TypeSheet, filled by Compose from the one sheet). The standing rule "a feature lands
  with a sketch that uses it" is UNMET for selectors: no sketch applies a sheet yet (sketches are the
  other hand's dirty files and the sketch pass comes last).

## Waiting for the user's word
- Selectors: inside a deeply applied sheet `:root` now matches the APPLYING node (the agent's call, one
  rule with `:only-child`); CSS's letter would keep `:root` for the tree's own root. Keep or change?
- Selectors: `:empty` currently means "no children" (a text leaf with words matches it; CSS would not) —
  keep or follow CSS? `select::notAnyOf` is a provisional name for the spelled-out `:not()` builder.
- TWO TEST FAILURES THAT PREDATE TONIGHT (both from your own 2026-09-16 commits, left alone):
  `sketch_reload_runs_the_file` (its matcher expects `sketch::kit::Theme <name> = sketch::…houseTheme`
  wording that ca9f4fe9 changed) and `SketchHostBuildDirectory.TwoHostsInOneProcessNeverLinkOverEachOther`
  (`/bin/sh <tmp>/compiler.sh: No such file`, from 7b09e09c's persistent build directories).
- `apps/python/.venv` holds an editable install whose redirect map predates the package's new layout;
  it needs `mise run python` (a uv sync, which I do not run: disk and your environment).
- Window-lane checks (`--shot`, `--window-bench`) could not run overnight with the display asleep:
  the OpenGL-flip regression, the thumbnail and the pipeline precompile window tests want one run.
- Doors the audit did not list, left for a decision: `material/core/Bank.h` keeps a public
  `boost::container::map` (callers hold references across inserts, so it needs a node-based
  container); `material/core/FrameData.h` holds a `glm::mat3` member, which now dominates a sketch's
  glm cost; seven more public headers hold private Boost hash maps (draw Retained/Engine/Catalogue,
  measure Counters, world Targets, core Reconciler, spellcircle SceneLabels).
- Names worth your eye: `weave::FlowShape` / `weave::flowshape::`, `sketch::Placement` (a fourth
  holder of that word), `material::sdf::SdfShape` beside `sdf::Shape`, the home of `material::Backface`.
(appended: only what a recommended default could not settle)
