---
name: morning-review-2026-09-06
description: "Morning review for the 2026-09-05→06 overnight Opus run — what landed, forks taken autonomously, and the decisions the user must make (Slang bump, SDK archives, plate/bench rebases, canvas device, sketch batch 5 churn, RailRouter)"
metadata: 
  node_type: memory
  type: project
  originSessionId: 1e72944e-6cad-4df9-a4a6-e0b4d5162196
  modified: 2026-09-05T17:50:23.495Z
---

Branch sigil/library-campaigns, all pushed (through 316924ef at the time
of drafting; the framework rewrite agent was still running). Full detail
per item in memory/reports/2026-09-04-polish/*.md and the running log in
[[overnight-queue-2026-09-05]].

**Landed overnight (in order):** shader embedding (deployed app has its
stock shaders; Release no longer links debug archives); SigilCoreSchedule
(one parallel-for, TBB private); compose test consolidation; brush
primitives into SigilGeometryPath; custom image brushes (Shape/Grain/
Dynamics, .sigilbrush, .abr/.brush importers, brush_custom plate);
library test consolidation; SigilSketchKit (Theme via env::Provide,
components) + 67 then 88 more sketches migrated byte-identical; sweep
nondeterminism found (unstable sort in Composer::profile; web settle)
and fixed; Sketchbook --compare, one selection, --video requires device;
SigilMaterialStock; CMake modules Toolchain/Dependencies/OptionalSdks;
kit/core moves (SigilMaterialMask, 22 commits); executors beside seams
(residency, render device executor, camera math, skia::wrapImage, one
kernel namespace); instrument fonts (28 skips → 0); geometry hygiene (no
engine header public, one device for plate and set); weave layout −24%
(bit-identical); Slang probe; ports/sketch tests; rich text into
SigilWeave; extraction audit; library growth (heldPath/keyedShape/
picture/Anchor, ease::Curve, Grid::yScale…); ten more single homes
(mesh::box, Camera::extentAt, colour helpers, fitRun…); docs re-check;
rpath fix; the framework component vocabulary + rewrites (in flight).

**DECISIONS FOR THE USER (recommended answer first):**
1. Slang: bump to 2026.17 via a shader-slang port in sigil-vcpkg-registry
   (binary downloader; needs you to allow running the new compiler) —
   retires the SPIR-V NoContraction post-pass; same port also gets a
   Debug targets mapping (the last rpath warning). Recommended: yes.
2. SDK ports (Ultralight, Substance): stage the two archives once with
   `scripts/stage_asset.py <archive>`, hand over FILENAME + SHA512, and
   the ports are short work. Blocked on you.
3. Rebases: plates for the declared movers (volatility_cost, env_faces,
   over_under, mesh_normal_bridge, brush_custom new, rich_slot_reserve,
   bousen, the video and reflective sketches, compute_variant device
   tier, framework batches' declared movers) and the bench baseline
   (renamed core_/skia_ keys, new arms, weave layout −24%, pop grain
   rule). The closing pass does both; confirm or veto any mover.
4. Headless --gpu canvas now renders off the Vulkan-adopted device, not
   native Metal Graphite (one device for plate and set). Keep, or give
   the canvas native Metal back?
5. Sketch-kit batch 5 measured +48 lines (clang-format), not the −800
   predicted; revertible in three commits. Recommended: keep (the point
   is composition, not lines).
6. Comparable RailRouter (public type change; passive_tree mints 43
   unprunable routers per describe). Recommended: yes, next pass.
7. daemon_console OCIO grade re-enable (now ~2.3 ms). Recommended yes.
8. Does the 60 FPS gate bind rota_convocationis at every moment of its
   sequence (twenty full-canvas emissive fills)? Owner's taste.
9. TypeScale::mono rename (it holds a book serif in one sketch);
   PositionedRun::shaped as a borrowed pointer (public weave type, ~15%);
   io hub mutex cost (~13 ns/call) — keep or lock-free read path;
   sanitized vcpkg triplet (never decided); SpellCircleMacBridge dylib
   now that its reason is gone; deviceGraphite() name; grained materials
   (audit 1.4) as a design call; dir renames diligent/ and choreograph/.

**Forks taken without asking (all reversible, each in its report):**
FFmpeg stays on find_package (pkg-config proven broken); TBB triplet
comment reverted (ABI hash); value-noise pair stays two; compose's
brush walk not moved onto path::lattice; Tip::Grain→Dust, Tool::grain→
density; Shape supersedes imageTip/imageMask; SigilVideoDevice folded
into Decode; TextCatalog then compile-time embedding for stock shaders;
pop serial rule = one grain (4,096); env::Entry key = FNV hash of
__PRETTY_FUNCTION__ (public sigilcore header); sel::style/inFrame stay in
compose; Kind::Named/Scope seam; "no consumer, no component" rule
REVERSED per user; batch 6 (arrange adoption) and every pixel-moving
extraction deferred.

**Still open (queued):** framework rewrites of the remaining heavy
sketches (Family B); arrange adoption + crtOverlay + RNG (pixel-moving,
per sketch); PixelType.h rewrite (text() taking an animatable); weave
flows; scry pump turn-bounded loop; retiring the fonts label fully;
sel::style follow; kinetic-type Phase F and text-annotation design
(older campaigns).

**Incident (2026-09-06 morning): Sketchbook would not launch.** Cause:
the thumbnails pass hand-registered SketchCatalog into the module's own
URI ("Sigil.Sketchbook") before the engine imported it; Qt then saw an
existing type module and never ran the module's generated registration,
so "SketchbookView is not a type" and the window never opened; the early
return then destroyed the process device in static teardown (glslang
mutex abort). Fixed in df4481c4: main calls
qml_register_types_Sigil_Sketchbook() first, and a DeviceScope guard
releases the device on every return path. RULE: never qmlRegisterType
into an app module's URI before the module's own registration has run.
Also: the closing plate rebase timed out on chaucer_astrolabe (300 s)
while a build ran concurrently — re-rendered alone afterwards; the
timing case for the parameter blur was a load-sensitive elapsed-time
pin and became a filterBounds claim (a490325a).

**CMake simplification (2026-09-06, a839bde8..224a4d27, user-driven):**
cmake/ is ONE file (Sigil.cmake) + triplets + SkiaSanitizerAbi.h; top
level 85 lines; every directory finds what it links (Qt in exactly six
directories); Dependencies/Toolchain/OptionalSdks/Instrumentation
modules deleted (instrumentation flags live in the coverage/asan/tsan
presets; Swift gating four lines in spellcircle/mac); SPELLCIRCLE_ENABLE_*
options gone; ONE test + ONE bench binary per library (94+72 → 18+17)
under bin/<config>/tests and /benches, ctest discovers per case (109 →
2609 entries; labels per suite); tier-boundary link proof dropped on
purpose. DEFECT FOUND: resolveOutline cached by description ADDRESS
(fixed: keyed on Shape value). REMAINING ONE LINE FOR THE USER:
`set(VCPKG_BUILD_TYPE release)` in cmake/triplets/arm64-osx.cmake —
deletes the six-line vcpkg prefix reordering (full dependency rebuild
once; halves vcpkg disk/time). Note: io_hub's network case is now a
discovered entry (skips offline).

**User decision (2026-09-06):** keep the dependencies' debug tree (do
NOT flip VCPKG_BUILD_TYPE); the six-line vcpkg prefix reorder stays as
its price. Our own code builds Debug only when a debugging session asks:
4cdd33b7 sets CMAKE_DEFAULT_BUILD_TYPE=Release on the main presets,
"configuration": Release on every main build/test preset,
RelWithDebInfo on the coverage/asan/tsan presets and scripts. The
triplet-flip item in the decisions list above is withdrawn.
- vcpkg prefix reorder DELETED from CMakeLists (user: no CMake
  workarounds beyond the helper + shader workflow): the main presets set
  CMAKE_BUILD_TYPE=Release so vcpkg's own toolchain orders release first
  (fresh configure: 0 debug/lib on the Release line). Remaining: the ld64
  duplicate-library flag (one linker option). Sketchbook consolidation
  audit (10 targets → ~6) running read-only; last Fable hour: snprintf→
  formatted adoption, self-differing sketches, fonts label retirement.
- Sketchbook consolidation audit (reports/sketchbook-consolidation.md):
  15 targets → 7 (one SigilSketch archive over core/canvas/set/draw/live/
  plate with scry conditional; kit kept; SigilSketches OBJECT kept;
  SigilSketchBook folded into Sketchbook, Thumbnails → plate/, catalog
  test → a Python entry); include paths unchanged. Also: delete PIC on 12
  targets (no-op on Darwin), replace the cmake_language(DEFER) link-
  surface walk with a finalize hook, move header self-test to check.py;
  spellcircle/mac Swift linker-flag stripping lacks its workaround marker.
  IMPLEMENT when a Sketchbook builder slot is free (next).
- ✓ Sketch consolidation (3715cf09, 9ac80dc4, bd2ab790): SigilSketch one
  archive; SigilSketchBook folded into Sketchbook (Thumbnails → plate/,
  catalog test → `Sketchbook --catalog` + Python entry); PIC dropped;
  link surface via a finalize hook. 15 → 7 targets. Also landed:
  snprintf→formatted (32a0382b), over_under 853→239 lines (22388674).
- ✓ Self-differing sketches: ONE cause — the composer's stopwatch-driven
  automatic texture promotion (kPromoteMs/kPromoteFrames) bakes a node
  under load and its AA edges land 1 LSB off; deterministic sessions now
  hold promotion off (4d0e45ea). VERIFIED on the rebuilt host: chladni_
  tab1, chevreul_circle, ksp_mapview, eva_magi_deliberation each one
  digest over three renders. NEW FINDING (c3198e1d): spacejam_1996's
  promoted plate is SHIFTED (up to 213 levels on every outline) vs
  unpromoted — a composer promotion defect, not edge rounding.
- ✓ fonts label retired (2bf8d3b0): instrument default for basicStyle/
  whiteStyle, 31 cases re-derived from known advances; labelled entries
  1332 → 181 (131 of them draw_test — whole-binary label, follow-up: per
  suite). NEW FINDING: a text() leaf with Cache::Texture AND an fx track
  paints nothing for a file-loaded typeface. FINDINGS.md now 6 entries.
  Last Fable hour closed; tree clean, everything pushed.
- ✓ Thumbnails 2 (6 commits): quit stall was ~SketchCatalog joining a
  worker with no interruption point (240 s → 0.03 s); open lag was the
  worker competing with the render thread (first frames 15.1 → 6.4 ms);
  Host::sweepAbandonedBuildDirs hoisted off the render thread. Flow:
  startup fill with progress (8 s budget per still, plate() sketches
  skipped with a .note), opening a sketch cancels the fill, on-open
  refresh photographs the live session at its moment, nothing renders in
  the background while a session is live. DECISIONS: 8 s budget default;
  thumbnail key folds the HOST BUILD IDENTITY → every rebuild invalidates
  all 195 stills (~4 min fill) — recommend keying by sketch source only
  and letting on-open refresh heal staleness; minard_1869 spends 8.9 s in
  its own setup() (sketch's own).
- User decisions (2026-09-06): thumbnail key = sketch SOURCE hash only;
  minard's setup cost goes to its framework rewrite. Framework status:
  vocabulary complete (18 components), 155 sketches on theme/stage/page,
  Tier 0 adoption done, only FOUR heavy sketches rewritten by composition
  — Opus agent "framework-2" launched on the 32 heavy files in audit
  order (minard, eva_magi_interior, ksp, chaucer, dunhuang, …), one
  commit per sketch with a byte proof or a declared move.
- ✓ framework-2 (7 commits): thumbnail key = source only (b48e7249);
  minard, eva_magi_interior, ksp, chaucer (one-ulp mover), dunhuang
  rewritten onto the seams (byte-identical); measure::lineFit grown.
  FINDINGS: minard's 8.9 s setup = quadratic test::coverage raycasts
  (5.0 s) + test::widthAlong (3.1 s) in compose testing — fix at origin;
  Effect::phosphorBloom 3× a hand bright-pass on a full-canvas layer.
  Next: reconstruction batch (fallout2, winamp, cde_motif, xcom,
  thaumonomicon, persona, black_watch, bg3, lain, loot_grid, world_hud,
  twoadvanced) + the two library items.
- ✓ Read-backs fixed (compose/testing/Index.h RowIndex + CellIndex):
  coverage 2107 → 8.9 ms, widthAlong 1498 → 131 ms; minard setup ~8.5 s
  → ~0.35 s; answers pinned sample-for-sample. phosphorBloom NOT made
  cheaper: one pass, 24 offset taps at ~12 ms/Mpx; the only real win
  (lower-res halo gather or an exact dark-neighbourhood early-out)
  MOVES PIXELS → OWNER DECISION; bench arms own the number. NEW
  FINDING: over.mix compiles to 28 image samplers vs Metal's 16 (fails
  in a one-process run; ctest green per-case).
- ✓ framework-3 (17 commits a138ef80..c8c6b2cb): fallout2, winamp, cde,
  xcom, thaumonomicon (now a directory sketch with alchemy.json),
  persona, black_watch, bg3, lain, loot_grid, world_hud, twoadvanced
  v4/v3, thunder_fulu, sigillum, rota; 15/17 byte-identical; MOVERS:
  world_hud (extentAt — new plate CORRECT), bg3 (max 6, reciprocal
  rounding). Kit growth: Legend keyline/ink/labelGap. Ten dylib statics
  moved onto sketches. Audit corrections: mesh::box/icosahedron do NOT
  exist; polygon(3) ≠ full-box triangle; Jitter ≠ torn edge; meter is
  stacked; stretchFill ≠ Fit::Stretch. Next growth: kit::scrollbar (4
  consumers). PLATE REBASE PENDING for world_hud, bg3_dice_roll,
  chaucer_astrolabe (declared movers).
- ✓ Samplers (4e92490f): a composed recipe declared its Slang per-slot
  children as SkSL shader uniforms too (28 for over.mix); now a slot is
  declared only to the target whose body samples it (over.mix 28 → 4);
  skia::kSamplerLimit(16) + samplerCount(); a tree over budget is
  refused by name. FINDINGS: 5 entries.
- ✓ Compose defects (836adf07, f6b97f65): promotion "shift" was AA edges
  rasterised against the bake's full bounds instead of the canvas clip
  (235 px, worst 47) — every bake layer now takes the device clip; the
  vanishing fx-track text was a SKIA BUG (glyphrun_source_bounds RSXform
  branch stores translation where scale/rotate belong → quick-reject) —
  worked around in sigilweave/choreograph by sending an SkTextBlob
  (workaround: marker). DECISIONS: the headless sweep hardcodes
  deterministic=true so NO headless run exercises the promoter; a Skia
  port patch in sigil-vcpkg-registry would fix the bug at source (Skia
  rebuild + baseline bump). FINDINGS: 3 entries (rota budget, weave kit
  corpus, house colours / ring placement adoption).
- ✓ Weave kit corpus entry was STALE (consumers in examples/demo/gallery
  and twoadvanced_v4) — closed (21ecbeef); draw_test fonts label 131 → 1
  via an instrument default in Paper.h (7b66f9df). FINDINGS: 2 entries
  (rota budget — owner; ring/grid placement respelled — pixel-moving
  adoption, deferred) plus whatever framework-4 adds.
- ✓ framework-4 (24 commits 49b88bba..29da2194): kit::scrollbar (4
  consumers); slitscan, hitman, chevreul (live capture-by-reference
  defect fixed), genesis_fire, spacejam, eva_magi_defense, ds2_bench,
  penrose, stroke_atlas, astral_tome, kumiko, daemon_console; raw shape
  callables tree-wide = 0; 13 face memos and 40 dylib statics moved;
  55/56 byte-identical; MOVER twoadvanced_v4 (correct thumb). Seven
  more audit claims corrected in the files. Left: 12 statics (11 files),
  35 keyless custom() sites, the 500–1000-line band (mostly composition
  that needs reading).
- Plate manifest complete (161): movers bg3_dice_roll, twoadvanced_v4,
  chaucer_astrolabe (canvas) and "world hud" (set; its registry name
  has a space) rebased. Bench baseline retake still pending an idle
  window. framework-5 launched: last 12 statics, 35 keyless custom()
  sites, the 500–1000-line band.
- ✓ framework-5 (6d155d9f..4d3363d4): dylib statics = 0 (three more in
  shared/TwoAdvanced.h memoising pickTypeface instead of ports::face —
  sweep shared headers for that shape); 36 custom() sites read: 22
  keyed, 11 keyless with the reason at the site; Well::corners/keyline/
  paddingY, Frame::keyline Fill::none(); y2k_chrome ticker, passive_tree
  titleCard; 36/36 byte-identical. FORK TAKEN (recommended): the kit's
  grounds (Frame/Well/Page/Console/Backdrop) accept a MATERIAL recipe as
  well as a Fill — cosmati's pavement is the one true kit::frame and its
  shell is a recipe. framework-6 launched: that seam + TitleCard::key/
  notes + LegendEntry::mark as an Element + cosmati adoption.
- ✓ framework-6 (75d00659, eef8e63b, fecc1eb5, 97cd65fa): kit::Ground
  (Fill or material) on every area-painting kit field; cosmati = kit
  frame; TitleCard::key/notes with kit::Line (Line::ink, Register::face);
  LegendEntry::mark as Element; last static gone; no plate moved.
  FINDINGS: +1 (timeline ink colours ticks, not words). Note: a stopped
  headless sweep leaves an incomplete plate dir — check file existence
  before cmp.
- USER DECISION (2026-09-06): a material texture bakes ONCE at the
  sketch's declared resolution × dpr, like an image, and is drawn through
  any view transform thereafter — no scale-ladder re-bake for a change of
  view scale (re-bake only when content changes; a declared bakeScale >1
  bakes once at that scale). Passed to the zoom agent (compose core +
  compose_test + README caching section). Zoom lag on loot_grid = per-
  step re-bake of its generated materials.
- ✓ Zoom (ea10f358, 825d09e5, 6c52bc0b): each wheel step resized the
  RhiItem texture → device matrix moved → bake ladder + device/local bake
  thrash; now the view pins its render size (180 ms settle, last scale
  wins) and Composer::setBakeDensity() bakes once at the screen's density
  (image semantics; 0 = old ladder so plates unchanged; Capture raises
  it). loot_grid burst: 1435 → 83 ms total, worst frame 260 → 5.2 ms,
  bakes 14 → 0. Naming to confirm: setBakeDensity/bakeDensity vs
  Element::bakeScale.

**USER DECISIONS (2026-09-06, second prompt):** Slang bump to 2026.17
via registry port YES (retire Spirv.cpp post-pass; Debug targets
mapping in the port); comparable RailRouter YES; PositionedRun borrows
its shaped word YES; lower-resolution bloom halo YES (declared movers,
three sketches); a headless promotion lane YES; keep ONE device; re-
enable daemon_console's OCIO grade; keep batch 5; keep the 8 s thumbnail
budget. Still open (prose later): Skia RSXform port patch (recommend keep
workaround), sanitized triplet (leave), io hub mutex (keep), Mac bridge
dylib (keep), names (TypeScale::mono, deviceGraphite, setBakeDensity,
diligent/, choreograph/), grained materials (not now), SDK archives
(blocked on user staging), bench retake (idle window).
Execution order: after adoption + rota land → Slang bump ALONE (touches
vcpkg_installed) → two agents: (weave PositionedRun + material bloom
halo) and (compose RailRouter + sketch promotion lane + daemon_console
grade).
