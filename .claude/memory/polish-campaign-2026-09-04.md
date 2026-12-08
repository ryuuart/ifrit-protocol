---
name: polish-campaign-2026-09-04
description: "Polish/extraction/consolidation campaign 2026-09-04 — audits done (12 reports saved), Boost refactor COMMITTED dd2ddc8f, phase 2 round 1 LANDED and PUSHED (b94cc092): perf fixes, ledgers cleanup, docs+naming; next: CMake helper trio (user leaning yes), test consolidation (tests.md), SigilDraw brush subdirectory (draw.md), io/video bugs, Findings library fixes"
metadata: 
  node_type: memory
  type: project
  originSessionId: 1e72944e-6cad-4df9-a4a6-e0b4d5162196
  modified: 2026-09-04T22:30:04.820Z
---

Session 2026-09-04 (Fable agents, user instruction) on branch
sigil/library-campaigns. The user cut the session short ("about to hit a
limit") after the audit phase. Nothing from phase 2 has been done.

**State of the tree at cut-off**
- The Boost refactor (absl + std map/set → Boost.Container/Unordered) is
  in the WORKING TREE, UNCOMMITTED, 159 files, builds Release clean,
  ctest 105/105. An agent fixed: quadratic flat_map dedup in
  geometry/mesh/codec Obj.cpp + Alembic.cpp (→ unordered_flat_map), a
  missed std::multiset in sigilweave paragraph CorrectnessTest, and added
  `sigil::core::KeyHash` + `Reconciler::KeyIndex` (transparent
  string_view lookups) in sigilcore/reconcile/Reconciler.h; README.md and
  scripts/README.md Abseil prose rewritten. AGENTS.md is now a symlink to
  CLAUDE.md (untracked). Commit all of it with `git commit --only -- <paths>`
  (path list: `git status --short`).
- The user says there is a PERFORMANCE REGRESSION after the Boost
  refactor. `scripts/bench_ledger.py --config Release` was running against
  bench/baseline_Release.json (baseline predates the refactor, taken in
  829bf85d); result unknown at cut-off — RERUN IT FIRST. Known non-Boost
  regression: eva_magi_defense p50 785 ms from Codex commit 947e9229
  (full-canvas phosphorBloom). Suspects on the Boost side: remaining
  boost::container::flat_set/flat_map with per-frame inserts, and the
  Codex shader loading through a runtime io::Hub (see codex-range.md).

**Reports (durable copies):**
`~/.claude/projects/-Users-long-REI-ifrit-protocol/memory/reports/2026-09-04-polish/`
BRIEF.md (rules given to agents), boost.md, cmake.md, ledgers.md,
io-video.md, codex-range.md, naming-kit-1.md, naming-kit-2.md,
findings-triage.md, docs.md. Possibly missing (agents still running at
cut-off): draw.md (SigilDraw deep review — brush library to one
subdirectory/namespace), tests.md (unit-test sprawl consolidation).
If absent, re-run those two audits (prompts are summarised in the brief;
the user asked specifically for SigilVideo, SigilDraw, SigilIO scrutiny
and for consolidating the test explosion: 94 binaries, ~64k lines,
~2,100 cases, compose alone 45 files/899 cases).

**Headline findings to act on in phase 2** (details in the reports):
- codex-range: shader .sksl/.slang text read at RUN TIME through a
  function-local static io::Hub with the source-tree path baked in (ten
  copies across material/compose/draw/world); deployed app loses stock
  materials; SigilMaterialCore now links Skia/OIIO/curl transitively.
  Fix: one cmake/ShaderSources.cmake compile-time embed. pop::Noise
  samples at lane value not position (Cook.cpp:517). Third hand-rolled
  TBB parallel-for. SigilDrawKit is not a kit (~4k lines of primitives).
- io-video: data race in Playback::add; Hub::poll decodes under the cache
  lock; network cache persist unchecked; BT.601 vs BT.709 mismatch;
  DeviceMetal.mm without ARC leaks; retention API dead in tree.
- cmake: proposal for cmake/Sigil.cmake (sigil_library/sigil_test/
  sigil_bench), drop boundary probes, install/export machinery and
  SPELLCIRCLE_ENABLE_SKIA_CANVAS; ~2,500 of 7,300 lines removable.
- ledgers: delete gate.py + buildtree.py, two-tier plate ledger, merge the
  two timing ledgers; no baseline is current; plate_ledger passes a
  `--study` flag main.cpp rejects.
- findings-triage: 9 library fixes, 6 sketch fixes, 3 obsolete entries,
  2 owner decisions; five entries carry false claims to correct.
- docs: CLAUDE.md index stale (loader→io; missing measure/video/io);
  stale sketch stems in geometry/material/world READMEs; delete archive/.
- naming-kit-2: pop is a struct not a namespace; ReflectivePrelude.sksl
  envUv flipped vs equirectUv; seven identical shader caches in material;
  Metal texture wrap re-spelled in four places.

**Phase 2 plan (not started):** commit Boost → fix perf regression →
owner decisions (collected at the end of each report) → parallel fix
agents partitioned by library (io/video, draw brush subdirectory, cmake
helpers, ledgers, findings library fixes, docs) → tests consolidation →
sketches last → one refinement pass (check.py needs
/opt/homebrew/opt/llvm/bin on PATH; plate quick tier; ctest).

Related: [[code-fast-verify-once]], [[campaign-branch]],
[[agents-on-opus]] (Fable exception for that session only),
[[debug-builds-permission]].

**Bench ledger result (run at cut-off, log saved beside the reports as
bench-ledger-after-boost.log; three audit agents were running on the
machine during the sweep, so uniform +10-25% drifts may be partly
noise):** 61 SLOWER, 67 FASTER, 496 IDENTICAL, 132 NEW. Clear regressions
to chase first, in order:
- material_core_bench BM_Over_Build/1 +701%, /4 +1196% (834 ns → 6.7 us,
  5.1 us → 66.6 us) — Material over-composition build; suspect the Codex
  runtime shader loading through io::Hub per build, or a node map where
  a flat/vector fit.
- io_hub_bench BM_Blob_CacheHit/1 +92% (13 → 26 ns), BM_Resolve/1 +41%,
  /8 +23% — hub entry lookup; check flat_map<string> lookup with
  string construction and the mount table.
- geometry_device_bench BM_Adopted_Wrap_Handle +160%.
- compose_brush_bench BM_Draw_ProfiledRibbon_Live/* +80% (all sizes),
  DecoratedBoard +18%.
- material_kit_bench PbrBuild/1 +70%; world_element_bench LanesOf +38%;
  world_graph OrderFan/256 +19%; geometry_mesh_pop PopOperator +15-22%.
- weave_layout_bench every arm +12-26% (Word grew 48→56 bytes for
  small_vector; re-measure on a quiet machine before acting).
- video_device_bench FAILED (VideoToolbox hwaccel init error).
Rerun on a quiet machine: `python3 scripts/bench_ledger.py --config
Release --benches material_core_bench io_hub_bench compose_brush_bench
geometry_device_bench weave_layout_bench`.

**Phase 2 started (same session, user approved items 1-4 with "tread
carefully; not much budget"):** Boost refactor committed dd2ddc8f. Three
Fable agents launched: perf-fix (bench regressions, builds Release,
commits its paths), ledgers-fix (delete gate.py/buildtree.py, two-tier
plate ledger, merge timing ledgers, drop tidy from check.py, mise.toml),
docs-fix (docs.md edit list + low-risk naming: IFRIT_ prefixes,
material::textures→texture, kBudget, envUv flip, SigilWeaveShaders
re-export deletion, archive/ deletion). Reports land as
<scratchpad>/reports/{perf-fix,ledgers-fix,docs-fix}.md — copy to
memory/reports/2026-09-04-polish/ when they arrive. draw.md is saved
there now; tests.md (test-sprawl audit) was still running.
CMake helper trio (sigil_library/sigil_test/sigil_bench): user asked
"is this how we want it?" — recommended yes, Abseil-style declarative
calls with explicit PUBLIC/PRIVATE kept; NOT implemented pending the
user's confirmation. After the agents: build Release, ctest, check.py,
plate cpu tier, then commit/push.

**Round 1 landed (2026-09-04 evening), all pushed to origin:**
dd2ddc8f Boost; 552947de docs; 2af50851 ledgers (gate.py/buildtree.py
deleted, plate_ledger two tiers cpu|device, ledger.py shared core,
check.py without tidy, setup.py writes coverage/asan/tsan presets,
mise defaults Release); 165e2211 low-risk naming (IFRIT_ prefixes,
material::texture, envUv fix — reflective plates WILL MOVE,
SigilWeaveShaders deleted); b94cc092 perf (Recipe::readsField per-field
flag; world graph back to node map). Full Release build + ctest 105/105
green after all of it. Bench baseline is STALE (taken 2026-09-01):
retake it once the owner accepts the pass (`bench_ledger.py --rebase`),
and rebase plates (`plate_ledger.py --rebase`, both kinds now in one
manifest). Remaining regressions attributed to feature commits, not
Boost: io_hub +12-16 ns per call from the Codex mutex (owner decision),
weave_layout +10-26% from the Sept-3 justification commits.
Owner decisions still open (see docs-fix.md, findings-triage.md,
io-video.md, draw.md, cmake.md ends): the seven public renames,
CMake helper trio, KTX door, Cache::Texture veto, chaucer/nightingale
split, retention API, Playback sync mode, SpellCircleMacBridge dylib.

**Owner decisions (2026-09-04 evening, via prompt):** CMake helper trio
YES, all of it (probes, install/export, SKIA_CANVAS option dropped).
Renames YES: compose::measure()/draw() collisions, Desc→Description,
pop struct→namespace; NO for now: diligent/ and choreograph/ directory
names. Next round: io/video bug fixes + SigilDraw brush subdirectory
(tests consolidation and Findings library fixes DEFERRED). Baselines:
retake both (bench + plates) at the end of the round.
Wave 1 launched: cmake-fix agent (all CMake except io/video/draw/
compose-video) + io-video-fix agent. Wave 2 (after wave 1 commits):
draw brush restructure + the three renames. Then: full build, ctest,
check.py, bench+plate rebase, push.

**Round 2 landed and pushed (through 0ceebff1):** io/video fixes
957d0d01 + TextCatalog 24e1eef0 (Playback race, hub lock, BT.709, ARC,
TextCatalog replaces ten shader statics, synchronous Playback mode,
video plates will move); CMake helper trio cf375aa2 (cmake/Sigil.cmake,
probes/install/SKIA_CANVAS gone, 7,258→5,529 lines); renames be12c8f8
Desc→Description, e9adf01d compose measure()→intrinsicSize() and
draw(PenProgram)→pen(), 57bbe193 pop namespace + sweep in pop; draw
brush restructure 2eb862f2 (src/common/draw/brush, SigilDrawBrush,
sigil::draw::brush, pen's angle convention, B1–B17 fixed; seven brush
plates will move); sketch lines 0ceebff1. Full Release build clean,
ctest 103/103. Baselines being retaken (plate manifest is machine-local
in build/; bench/baseline_Release.json is committed). Follow-ups in the
fix reports: draw E1–E4 extraction into SigilGeometryPath, io Q3 TBB
fan-out, kernel namespace unification, cmake audit items 8/9, tests
consolidation (tests.md), Findings library fixes (findings-triage.md),
directory renames (diligent/, choreograph/) declined for now.

**2026-09-05 round 3 (Findings + thumbnails), owner decisions:**
thumbnails = Sketchbook owns them: in-app lazy render on a background
raster session, cache keyed by sketch source hash + host build, plus a
`--thumbnails` warm command; plate_ledger.py stops writing them.
eva_magi_defense bloom: KEEP the full-canvas phosphor look (user likes
it, "like the anime"), make it cheap (bounded glow-source layer), and
make it glow harder with hue-shifted falloff (yellow-orange→red,
blue→cyan-green) — a material Effect::phosphorBloom feature.
Cache::Texture veto (finding 1): user asked for an explanation; OPEN.
chaucer/nightingale: split (chaucer gets "plate, not live" mark).
Wave A launched: findings-fix-1 (compose/material/image: 18, 7, 6, 11,
phosphor feature, FINDINGS text edits) + findings-fix-2 (world/geometry:
13, 12). Wave B next: thumbnails+book (17, 20, 10 mark) and the sketch
fixes (9 eva, 8, 2, 19, 5, 15, blur kMaxSigma) using the host's --frame,
never a tree build.
Finding 1 resolution agreed in principle (2026-09-05): NOT a Cache::Texture
veto. Make the recording rule precise: a recording whose ancestors are
all static at one capture scale may hold device-space bakes, invalidated
when the total matrix changes; recordings under a live transform keep
the restriction. Medium change in compose core StackingPainter.cpp
(recordingDepth gate) — queued for wave B after findings-fix-1 commits.
Agents: wave B is the LAST Fable wave; Opus after.

**2026-09-05 later:** Opus agent "vcpkg-native" launched: move Slang
modules to material/cmake, SketchLinkSurface to sketch/cmake; earcut
override (3.2.3 config); FFmpeg via pkg-config; drop stb/cgltf markers;
cmake_minimum_required 3.31 (policies NEW); registry ports syphon (from
master via xcodebuild), ultralight-sdk, substance-sdk (asset cache via
setup.py X_VCPKG_ASSET_SOURCES + scripts/stage_asset.py). Sanitized
triplet NOT in scope (user did not answer). Also pending: add FINDINGS
entry "rota_convocationis lags more with each generated sub-circle"
(user report) once the sketch agent releases FINDINGS.md; delete
entries 17, 20 (done by thumbnails agent) and 16's README half.
Findings round (Opus agent "findings-fix-3", 2026-09-05): all seven
approved with decisions — measured() stays OFF the pen (draw frames
receive the sketch context, canvas-style ctx); the live-effect tier is
general (any bound layer effect; backdrop effects excepted); OCIO 1-D
views lower to a table on 8-bit surfaces, program on float; nightingale
ladder bakes once at the declared destination scale; README stem check
test; video_device_bench VideoToolbox investigation; rota profiling.
Expected end state: FINDINGS.md deleted (empty).
