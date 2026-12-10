---
name: overnight-queue-2026-09-05
description: "Overnight Opus-agent queue approved 2026-09-05 evening — pairs partitioned by library, plus the custom-brush feature; morning-review record of forks taken"
metadata: 
  node_type: memory
  type: project
  originSessionId: 1e72944e-6cad-4df9-a4a6-e0b4d5162196
  modified: 2026-09-05T07:36:12.294Z
---

User (2026-09-05): "Sounds like a good plan honestly … Keep on going;
don't stop. Remember to take the recommended approach … let me know
what our options and decisions are when we eventually come back."
All agents run `model: opus`. Two builders per tree; pairs partitioned
by library; each agent commits by path; the lead runs full build +
ctest between pairs, pushes on green, rebases plates only for changes
meant to move them (cause in the commit). Reports go to
<scratchpad>/reports/ and are copied to
memory/reports/2026-09-04-polish/.

**Queue (in order; ★ = launched, ✓ = landed):**
1. Shader embedding (cmake ShaderSources embed lane; material/compose/
   draw/world; SigilMaterialCore stops linking Skia/OIIO/curl) — after
   the vcpkg-native agent finishes (it owns material/cmake).
2. Parallel-for home: SigilCoreSchedule replacing the three TBB loops
   (io/hub preload, material/core, geometry/mesh/pop Parallel.h);
   blocking preload I/O off TBB.
3. Compose test consolidation (tests.md plan, compose first).
4. Brush engine extraction E1–E4 into SigilGeometryPath; value noise to
   core (draw-fix.md section 5).
5. Custom brushes feature (see below).
6. Weave + geometry + world test consolidation.
7. Kit/core moves + duplicates sweep (naming-kit-1/2 lists).
8. Executors beside seams (world/diligent Gpu.cpp → geometry::device;
   mesh-render device executor; camera math → geometry::mesh::camera);
   SigilSkia image wrap; kernel namespace unification.
9. Sketchbook/scripts items (Story vs Sweep, --video/--gpu, --story
   aliases, dead signal, warm-up into material, plate --compare in C++,
   CMake audit items 8/9).
10. Public-header hygiene + conventions (enumerator prefix, diagnostics).

**Custom brushes (user feature request, 2026-09-05):** "custom brushes
like Photoshop or Procreate by importing images and building up a brush"
for the brush library (SigilDrawBrush, sigil::draw::brush).
Recommended approach (taken unless the morning review overturns it):
- A brush is a value: `Tool` gains a `Tip` (shape source: a grayscale
  image → alpha stamp, with spacing, scatter, size/angle/opacity jitter,
  rotation-follows-heading) and a `Grain` (texture image applied in
  dab space or stroke space, with scale/depth/blend). Images arrive as
  SkImage through SigilIO (access) + SigilImage (meaning); the brush
  library never opens files.
- Dynamics: pressure/velocity/tilt curves on size, opacity, flow,
  already partly in Pressure.h — grow that, one curve type.
- Native format: a directory `<name>.sigilbrush/` holding shape.png,
  grain.png and brush.json; loaded as `hub.load<Tool>()` via a
  registered decoder in the brush library (SigilIO decoder pattern).
- Importers as SigilIO decoders, phase 2: Photoshop .abr (documented
  format: sampled tips + spacing/dynamics), Procreate .brush (zip with
  Shape/Grain PNGs + Brush.archive plist; read the images and the basic
  numbers). Stamping on the GPU through compose's instanced leaf is the
  existing device path; CPU path first.
Open decisions to present in the morning: native format shape (dir vs
zip); grain in dab space vs stroke space default; GPU stamping via the
instanced leaf now or later; which .abr/.brush fields to honour.

**Morning review record (forks taken autonomously):** append below as
they happen.

**11. Sketch kit (user, 2026-09-05, "if you ever run out of work"):** the
sketches carry their own title cards, text loading, panel layouts,
distributions, palettes/themes, readouts — "files all over the place".
Wanted: a React-like pseudo framework so a sketch shows only its own
algorithm. Recommended approach: a `SigilSketchKit` feature under
src/sketch/kit (stock values over the sketch seam; kit composes compose
kit + weave kit + material kit, never decides), with components as
functions taking a props struct and returning Elements: titleCard,
caption, legend, panelGrid/columns (over compose kit layouts), readout
(over ctx.measured), theme (palette + type scale) delivered through
compose's env::Provide the way React context works, text/asset loading
through one TextCatalog/hub helper. Steps: (a) an audit agent catalogues
the shared patterns across the 198 sketches and counts the duplicated
lines; (b) design + implement the kit with tests and a README; (c)
migrate sketches in batches, plates byte-identical where the kit
reproduces the look, else rebase with the cause; sketches last, as
always. Morning decisions: the kit's name, the theme mechanism, whether
bespoke title cards survive, batch order.

- vcpkg-native landed (7 commits through a4bb4395). FORKS: FFmpeg kept on
  find_package(FFMPEG) — pkg-config .pc files split "-framework
  VideoToolbox" and carry no debug/release split (proven link failure);
  TBB triplet comment reword REVERTED (triplet bytes are part of every
  port's ABI hash → full rebuild); Ultralight/Substance ports NOT written:
  no stable URL and no archives on disk — USER must stage the two SDK
  archives with `scripts/stage_asset.py <archive>` (prints FILENAME +
  SHA512), then the ports are short work. Small follow-ups queued: earcut
  linked by SigilGeometryMesh but unused; FindUltralight duplicate -rpath;
  RELEASE LINKS CARRY DEBUG ARCHIVES tree-wide (skia debug/libdav1d.a
  ×284, curl, ffmpeg) — investigate; scripts/README note on triplet ABI.
- sketch-kit-audit landed (reports/sketch-kit-audit.md). Findings: 74
  specimen sheets carry 68 byte-identical label(), 47 mono(), a house
  palette retyped 479 times; env::Provide<T> (sigilcore reconcile Env.h)
  IS React context and only 2 sketches use it; compose kit sheet/cell/
  well already used by ~70 sketches → what is missing is ONE Theme
  value, not components. Design: SigilSketchKit at src/sketch/kit,
  sigil::sketch::kit, Theme seam + kit::houseTheme() stock value,
  components stage/page/caption/cells/well/readout/legend/backdrop; four
  ancestor growths (ctx.canvas(CanvasSpec) in SigilSketchCanvas,
  memoised weave::ports::face() in SigilWeave, arrange::scatter/
  phyllotaxis/poisson in SigilGeometry, entrances in compose/kit/
  Kinetic.h). Migration: 8 batches ≈4,700 lines removed; batch 1 = 33
  house-palette sketches byte-identical; batch 6 (distributions) moves
  pixels → DEFER past the campaign. shared/ shrinks, does not fold.
  RECOMMENDED answers taken: name SigilSketchKit; theme via env::Provide;
  bespoke title cards survive as Theme overrides; batches 1-3, 5 first.
- ✓ 1. Shader embedding landed (cmake/ShaderSources.cmake +
  ShaderEmbed.cmake, 9 sites, SlangEmbed.cmake deleted, SigilMaterialCore
  closure 55→11 archives). FIND: Release links carried debug archives
  because vcpkg.cmake orders debug/ first when CMAKE_BUILD_TYPE is unset
  (multi-config); fixed by re-ordering prefix lists in top-level
  CMakeLists before the first find_package (516→0 refs). Leftover
  Sketchbook rpath cycle warning (debug/lib vs lib for slang/USD dylibs).
  Two leftovers (StackingPainter LumaCoverage, material/ocio) handed to
  the findings-3 agent.
- ✓ 2. Parallel home landed: SigilCoreSchedule (schedule/Parallel.h
  parallelFor/parallelForEach with a caller grain that is also the
  small-range rule; ConcurrentIo.h per-call std::thread fan-out, width
  2×hardware_concurrency); TBB private to one .cpp; io preload off the
  compute arena; pop::Runtime::cpu(itemGrain). FORK: pop's serial rule
  went from "below 16,384" to "at or below one grain (4,096)" → the pop
  bench may move (cause). Left: src/sketch/live/Host.cpp:512 hand-rolled
  thread pool (sketch host) — queue for the Sketchbook items.
- ✓ Findings round done (8 commits through a75390df): draw frames get
  their context (measured off the pen); deferred-effect tier + blur mix
  cropped to its reach (blur_falloff 21.8→4.2 ms); OCIO 1-D views → table;
  nightingale ladder; README stem test; video_device_bench fixed; rota
  39.8→11.4 ms p99 (bound-opacity leaf no longer gets a saveLayer).
  FINDINGS.md keeps ONE entry (rota mid-sequence over budget from twenty
  full-canvas kPlus fills + three live-rotated text rings; library half
  named). MORNING DECISIONS: re-enable the OCIO grade in daemon_console
  (recommended yes, ~2.3 ms now); does the 60 FPS gate bind rota at every
  moment; rebase bench for the two new video_device_bench arms.
- ✓ 4. Brush extraction landed (4 commits): Polyline::lane, subdivide,
  catmullRom, Stride, contains/containsEvenOdd/edgeCrossings, lattice in
  SigilGeometryPath; draw/brush −239 lines. FORKS: compose/brush keeps its
  own SkContourMeasure walk (different mechanism: phase, no debt, no
  channel) — moving compose's Hatch onto path::lattice is a follow-up
  that moves plates; E4 value-noise unification NOT done (three
  arithmetic differences; recommended they stay two). Risk: hypot →
  glm::distance may shift one sample at an exact step boundary.
- ✓ 5. Custom brushes landed (4 commits): Shape/Grain/Dynamics values on
  Tool; SigilDrawBrushFormat (.sigilbrush dir + brush.json, BrushDecoder,
  encodeBrush; .abr sampled bitmaps; .brush shape/grain pictures); 16
  tests; brush_custom plate (needs plate rebase). FORKS: Tip::Grain →
  Tip::Dust and Tool::grain → Tool::density (so "grain" means one thing);
  Shape supersedes imageTip/imageMask. Morning decisions: keep renames
  (yes), format dir vs zip (dir), grain default Stroke (keep), GPU
  stamping later, parse Photoshop descriptor / Procreate binary plist
  (no unless real files matter).
- ✓ 3. Compose tests consolidated (11 commits): 45→37 files, 16→12 ctest
  entries, 910→887 cases, 6 TEST_P groups, tree-wide src/test/Fonts.h,
  labels gpu/fonts/ultralight. ~110 foreign-library cases (geometry,
  weave, motion, scry) stay in compose until those binaries take them.
- ✓ 11b/c. SigilSketchKit landed (8 commits e9c9072c..27e5f452): Theme
  (Palette/TypeScale/Spacing) via env::Provide, houseTheme(), stage/page/
  well/caption; growths ctx.canvas(CanvasSpec), weave::ports::face() memo
  (replaced 169 static memos), weave::kit::tracked(); batches 1-3: 67
  sketches −1,066 lines, 145/146 plates byte-identical. FORK: did NOT
  ship cells/columns/titleCard/readout/legend (no consumer yet — batches
  4/5). Rule learned: bind the theme where the tree is DESCRIBED (update
  vs setup). Left: 5 divergent sheets by hand (chrome_type,
  paragraph_sheet, kinetic_card, tile_map, nine_slice); batches 4-7.
  Decision: rename TypeScale::mono? NEW FINDING: four sketches differ
  between two sweeps of one binary (set rotates) — nondeterminism;
  byte-identity sweeps cannot separate a mover from it until found.
- ✓ 6. Library tests consolidated (16 commits f4554f7d..54ed0bdc): 72→69
  ctest entries, 7 binaries merged, 12 unlabelled-skip binaries → 0,
  ~120 foreign cases moved home; binaries renamed sigilcore_*→core_*,
  sigilskia_*→skia_* (BENCH KEYS TOO → bench rebase needed at the end).
  Left: sketch tests, sigilweave/ports, scry pump deadline loops,
  instrument fonts (would retire 26 skips), noise parity instrument.
- ✓ 9. Sketchbook items landed: NONDETERMINISM = Composer::profile()
  unstable std::sort with no tie-break (fixed; volatility_cost plate
  moved → rebase) + web engine leaf draws the last published frame, not
  the settled one (NEW FINDINGS entry, fix stated: latch the settled
  frame; changes scry settle seam + 3 sketches). Sketchbook --compare;
  plate_ledger 735→634 lines; one sketch::selection(); KindOps
  retainsPixels()/needsDevice(); --video requires the device; --story
  aliases gone; SigilMaterialStock (stock::everyRecipe/warmup); Host pool
  → concurrentIo; CMake Toolchain/Dependencies/OptionalSdks modules (top
  level 229→103 lines). Rebase: volatility_cost, env_faces, over_under.
  No material_stock_bench yet.
- ✓ 7. Kit/core moves + duplicates (22 commits): studio/sunset → kit;
  termsSource/Shading.slang/Bank → material core; masks → NEW
  SigilMaterialMask (fitMask/invertMask); profile::circle/line →
  geometry::sections; Table → core; weave Features/PaintLayer presets →
  kit; compose brush factories → lines::presets/brush::presets;
  Stopwatch → measure; toUtf16 → weave unicode (ill-formed → empty);
  Intervals → core/compute; kit::format → formatted; executablePath →
  io; one NoisePrelude.sksl; hash-combine rule in core README; header
  hygiene done. SKIPPED (reasons): PixelType.h (474-line rewrite), weave
  flows, Q11 RichText/Story/Unit/sel:: → SigilWeave (L, do when quiet),
  PixelStyles, Resources.h pimpl.
- ✓ 8. Executors (6 commits): one mesh::kernel namespace; camera Orbit/
  clipProjection → geometry::mesh::camera (SigilSketchCore links it);
  skia::wrapImage (+planar); geometry::device MeshResidency/
  TextureResidency/PipelineCache (world Gpu.cpp 703→200); mesh-render
  device executor → SigilGeometryMeshRenderDevice. FORKS: task 6 (emit
  C++ shading terms from material) LEFT — needs a build-time Slang→C++
  emitter, more than a day; SigilGeometryDevice now links
  SigilMaterialTexture/Slang PUBLIC (pop reaches material on its link
  line) — reversible by splitting residency into a sibling target;
  plate/GraphiteMetal.mm is device creation, not a wrap (separate).
- ✓ Instrument fonts (12c68e10): 9 generated faces in src/test/assets
  (27 KB, make_instruments.py --self-test), SIGIL_TEST_INSTRUMENT_DIR
  for every test/bench binary; 28 font skips → 0; rule: a fixture more
  than one library reads is the tree's. Left: retiring the `fonts` label
  entirely needs an instrument default for basicStyle() (moves widths).
- ✓ Geometry hygiene (4 commits): device engine headers private behind
  one door (world/diligent, mesh/render/device); SigilGeometryDevice-
  Residency sibling (device links no material); plate/GraphiteMetal.mm
  deleted → sketch::deviceGraphite() = the installed device's context;
  fsBackdrop comment. FORK TO REVIEW: the headless --gpu CANVAS surface
  now comes off the Vulkan-adopted device instead of native Metal
  Graphite (device plates move a few AA edges: flourish max 129 within
  tolerance). Decide: one device (as landed) vs native Metal for canvas.
  Decisions: deviceGraphite() name; PipelineCache in residency; Device.h
  stays non-opaque (recommended).
- ✓ Weave layout perf (e7bc89f9): cause was vector<PositionedRun> growth
  (run 64→72 bytes), fixed with reserve + in-place emit + per-line work
  gated by alignment; median arm −24%, bit-identical output. BENCH
  REBASE needed with this cause. Owner call: PositionedRun::shaped as a
  borrowed pointer (public type change, ~15% more). Word small_vector is
  NOT the cost — keep.
- ✓ Slang probe (bead1eaf, feae00cc, ded0a6bd): 2026.7.1 emits ZERO
  NoContraction under every fp-mode (byte-identical output) — constraint
  now stated in Spirv.h and Slang.cmake. MORNING DECISION: upstream fixed
  it in v2026.13 (PR #11935, global -fp-mode precise; per-variable
  `precise` still broken #12198); vcpkg's port stops at 2026.7.1 and is a
  binary downloader → a shader-slang port in sigil-vcpkg-registry at
  2026.17 (version + SHA512s) would retire Spirv.cpp; needs the user to
  allow running the new compiler binary (sandbox refused). Weave
  resolveBlocks copy removed (−9.5% on the 12-block arm, quadratic term
  gone).
- ✓ Sketch kit batches 4-5 + web settle (7 commits through 13f0219d):
  five sheets by hand (byte-identical); kit::passage over the sketch's
  hub (15 KB out); batch 5 88 sketches (85 byte-identical; mesh_normal_
  bridge MUST REBASE — captions name the recipe calls); web settle
  latched (no web plate moved; sketch_settled_test). BUG FOUND+FIXED:
  env::Entry::type keyed by a static's ADDRESS → hot-loaded sketches
  (-fvisibility=hidden) never saw their own Provide<Theme>; now an FNV
  hash of __PRETTY_FUNCTION__ (public sigilcore Env.h edit — review).
  FORKS: batch 5 measured +48 lines (clang-format), not −800 — revertible
  in 3 commits if not wanted; stage() for draw/set runtimes not done.
  Self-differing sketches: chladni_tab1, ksp_mapview (FINDINGS entry).

**USER CORRECTION (2026-09-05 night):** the sketch kit's "no consumer, no
component" rule is WRONG for a framework. "The whole point was to
extract and write the framework so those sketches rewrite themselves to
re-use components instead of having 1000-line files … a React webpage
gets its power through composition and re-use." Direction from here:
build the FULL component vocabulary in SigilSketchKit first (titleCard,
caption, legend, readout, cells/columns/panelGrid, console/ticker/table/
timeline, backdrop, section headers, label rows, swatch strips — every
scaffold the audit catalogued plus what the heavy reconstructions need),
each with a props struct, theme-driven, tested against the hand-spelled
equivalent; THEN rewrite sketches by composition, heavy Family B
reconstructions included (their measured palettes stay as Theme
overrides; their layouts and chrome compose from components), in
batches with byte-identity where the kit reproduces the look and a
declared rebase where the rewrite changes it. Line count is not the
metric; the metric is that a sketch reads as its algorithm plus
component calls.
- ✓ Test leftovers (8d95138d, 1122b605, 58275888): weave_ports_test new
  (6 cases); sketch tests share test/support/Sessions.h typed claims;
  noise parity already pinned (DevicePop bit-for-bit); material_stock_
  bench. Notes: CanvasDoors case cannot move to core (painterRuntime in
  canvas header); sketch_scry_test lacks the ultralight label.

**USER DIRECTIVE (2026-09-05 night):** "If any sketch has 1000s of lines
of code, we should really think about what generalized problem it's
solving and see if we can extract it out. I notice so many manual hacks
across the study sketches." 32 sketches ≥1000 lines (chaucer 3199,
dunhuang 2953, minard 2921, twoadvanced_v4 2641, rota 2429, thunder_fulu
2309, sigillum 2152, slitscan 2127, hitman 2064, ksp 1991, cde 1979,
xcom 1967, fallout2 1884, thaumonomicon 1873, chevreul 1839, …), 49 ≥500.
Queue: (1) read-only extraction audit per big sketch: the general
problem, which library grows (extraction is a REWRITE to the seam),
the hacks catalogue; (2) extraction agents per library; (3) the sketches
rewrite as algorithm + library + components.
- ✓ Extraction audit (reports/extraction-audit.md + parts/extraction/):
  of 57k lines in the 32 heavy sketches, 37k are code and ~2/3 of that
  is the study itself; verbatim copy-paste is only 114 lines. The disease
  is NON-ADOPTION: geometry::arrange used by 2 sketches while 95 hand-
  roll ring/grid trig (643 sites); kDegToRad 0 users; FOURTEEN kit
  components have zero users (readout, meter, gauge, legend, backdrop,
  titleCard, sectionHeader, labelRow, chip, swatchStrip, ticker,
  timeline, frame, panelGrid); 100 .shape([…]) + 47 keyless custom([…])
  callables can never compare equal → re-record every describe (rota
  and eva each invented a `Baked` fix → lift into core/Shape.h). Tier 0
  = adoption, ~4,000 lines, no header (fed to the framework agent).
  Tier 1-2 growth ~1,500 lines plate-neutral: Baked comparable callable
  in core, kit::Meter taking a bound bar, formatted/face/Ticker::elapsed
  adoption, custom(key). Pixel-moving (deferred, per-sketch): arrange
  adoption, field::crtOverlay growth, RNG switch. NOT extractions:
  astronomy, isometric, CA, slit-scan (analytic), tilings, stroke
  catalogue. Rewrite order: minard, eva_magi_interior, ksp, chaucer,
  dunhuang. over_under.cpp: 600 of 853 lines are clang-format shattering
  a string (real size 253).
- ✓ Q11 rich text → SigilWeave (through e73d9f0b): paragraph/RichText.h,
  Unit.h, layout/Story.h, query/Selector.h; Kind::Named/Scope seam;
  sel::style/inFrame + TextUnit stay in compose; 16 sketches respelled;
  23/25 plates identical (rich_slot_reserve, bousen draw API labels →
  rebase). Fixed compose_docs_test (missing src/test include). Note:
  sel::style could follow if rich-text materialisation moves to weave.
- ✓ Library growth (eea010a8, a723d35b, 4d97a24e): heldPath/keyedShape/
  pathFigure/picture()/Anchor in compose core; ease::Curve comparable,
  flash, Spread::rankBy in motion; profile::taper/spans, Grid::yScale,
  radians()/degrees() in geometry path. Meter::level already bound
  (audit item stale). OWNER CALL: comparable RailRouter (public type
  change; passive_tree mints 43 unprunable routers per describe).
- ✓ Duplications 2 (10 commits 605faa2c..5959c91d): mesh::box,
  Camera::extentAt/project (FOUND: both overlayQuad copies used
  2·d·tan(fov/2) but SkM44::Perspective puts the projection centre one
  unit behind the eye → 1.6% resample; adopting extentAt moves plates
  WITH CAUSE), PathFormat::antiAlias, shapes::shaped, skia::Fit,
  colour helpers (CIELAB, deltaE, sampleRamp), Ticks::markPx, Palette
  images, atCapHeight/fitRun (affine solve), kit::curvePlot. Both
  "verbatim duplications" were sketch copies (world_hud, twoadvanced_v4,
  vagrant_story_target, yarn_marquee) → adoption for the rewrite agent.
  Disagreed with audit 1.4 (grained materials = design call).
- ✓ Docs re-check (8 commits): CLAUDE.md index/layout, src/CMakeLists
  layout comment, scripts/sketch/world/geometry/material/skia/video/
  weave READMEs true again; sketch_scry_test + sketch_settled_test get
  the ultralight label. FINDINGS: Sketchbook rpath warning = video's
  target_link_directories(FFMPEG_LIBRARY_DIRS both prefixes) + cached
  pkg-config FILEPATHs (pkgcfg_lib_*) naming debug openh264/vpx.
- ✓ rpath fix (316924ef): video no longer link_directories both prefixes;
  PkgConfig:: entries filtered from FFMPEG_LIBRARIES (the vcpkg wrapper
  re-adds openh264/vpx as single-config imported targets on every
  reconfigure); Toolchain.cmake unquoted-variable bug fixed; Release
  ninja has 0 debug/lib. Remaining cycle warning is DEBUG-only: the
  slang port ships slangTargets-release.cmake and no debug file →
  MORNING: fix in sigil-vcpkg-registry together with the 2026.17 bump.
- ✓ Framework (12 commits dc753da3..905b95cc): 18 components (titleCard,
  sectionHeader, labelRow, readout, table, legend, swatchStrip, chip,
  meter, gauge, backdrop, frame, console, ticker, timeline, cells,
  columns, panelGrid) pixel-tested; compose::kit vignette/grained
  growth; 4 sketches rewritten by composition; Tier 0: Ticker::elapsed
  ×33 files, ports::face ×20, heldPath/keyedShape in rota+eva,
  kit::formatted for the fmt() wrappers, six stale comments. STOPPED:
  snprintf→formatted over 42 sites written+reverted (needs a quiet-
  machine plate proof: scratchpad snprintf-to-formatted.py, fmtranges.py
  — SCRATCHPAD IS SESSION-LOCAL, copy if wanted); custom(key) over 47
  keyless sites needs each site's captures read. FINDING: chevreul_
  circle, eva_magi_deliberation, ksp_mapview, spacejam_1996 self-differ
  across renders of one binary (extend the FINDINGS stability entry).

**USER (2026-09-06 morning): the CMake is over-engineered/obfuscated.**
Agreed diagnosis: (1) multi-config + vcpkg debug/release trees → the
Toolchain.cmake prefix reordering; native fix = `VCPKG_BUILD_TYPE
release` in the triplet (full dependency rebuild once, then half the
disk/time) — LEFT FOR THE USER TO FLIP when idle; (2) every dependency
found at the top in one scope → paths cross (Qt's FindFFmpeg vs vcpkg's);
fix = each directory finds what it links, Qt only in the four Qt
directories. Fallout: delete Dependencies/OptionalSdks/Instrumentation/
Toolchain modules (instrumentation flags into the presets), fold
QtTarget/HeaderSelfTest/ShaderEmbed into Sigil.cmake; cmake/ = Sigil +
Docs + triplets; top level ~40 lines. Also: tests → bin/<config>/tests/,
benches → bin/<config>/benches/ (user request; bench_ledger + docs
follow). Opus agent "cmake-simplify" launched.
