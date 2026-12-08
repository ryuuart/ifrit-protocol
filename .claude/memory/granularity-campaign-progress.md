---
name: granularity-campaign-progress
description: "Where the library-granularity refactor stands — branch sigil/library-granularity, what is committed, what is in flight, what comes next"
metadata: 
  node_type: memory
  type: project
  originSessionId: a4a607cf-2ea4-43a9-a67d-6085fd385c4a
  modified: 2026-08-29T19:59:15.101Z
---

Branch `sigil/library-granularity` (off main at 233f5b3), started 2026-08-29.

Committed:
- 5c57b16 — SigilShape → SigilGeometry rename (dirs, include prefix
  `sigilgeometry/`, namespace `sigil::geometry`, targets `geometry_*`,
  `Geometry.h` → `Polyline.h`). All tests green.

- 75267fa — step 1, the SigilGeometryPath leaf; 55 files; all 22
  ctest suites green; ledger byte-neutral (five glm scenes rebased).

Step 1 detail: leaf built, three migrations landed, fx::axis → TextEffect::axis
in core (fx::axisSweep is the kit preset), corner diagnostic in the
kernel (Compose.cpp no longer includes Lines.h/TextFx.h). Ledger: quick
and full tiers byte-neutral after rebasing the five geometry sketches
(approved). Two hard-won rounding rules now in the code: (1) dot
products and lerps must be written as ONE scalar expression so clang
contracts them to FMA exactly as the original code did (glm's vector ops
never contract) — see Contour.cpp `dot`; (2) kRadToDeg/kDegToRad are
the correctly rounded literals, not 180/kPi (one ulp low). Bisect method
that found them: restore old headers → ledger; then a probe test
comparing old vs new bodies point by point.

Original in-flight note: step 1 — the `SigilGeometryPath`
leaf (Skia+glm only) at src/common/geometry: Polyline (glm::vec2),
Contour (arc-length sampling, corners, `parallel`/`displace`/
`cornerWindows` — bit-identical ports of compose's old
lines::offsetAcross/displace/cornerWindows), Noise (`noise::hash` ==
compose's old splitmix hashNoise; PCG family ex detail/Hash.h; value3),
Numeric (bisect, kPi…), Ops, Skia.h conversions; test/PathTest.cpp;
CMake split done. Three consumer migrations were delegated in parallel:
geometry internals + 6 geometry sketches; compose (links Path, drops its
detail:: helpers, renames call sites to geometry names); weave (Flow's
LineInterval holds geometry::Contour, SigilWeave links Path PUBLIC).

- fcbab35 — step 2, one test binary per feature (compose 6, weave 6,
  geometry 7 + path); 38 suites green. Finding: per-TU compile time is
  flat because the library header graphs dominate (compose: Util.h →
  Decorations.h → Lines/Material/GpuImage and Debug.h → Feed.h → Studio.h
  reach 14/14 test TUs; weave: ParagraphLayout.h's chain). Step 3 is
  where compile seconds come from. Geometry: max TU 6.3s → 3.96s.

Step 2 detail: test-binary splits delegated in parallel —
compose_test → core/content/brush/text/docs/studio; weave_test →
container/shaping/layout/query/choreograph/kit; geometry_test →
blend/mesh/curves/points/pop/easel/import. Each agent measures isolated
single-TU compile times before/after (`ninja -t commands` + `time`).
world_test is left alone (World is being redesigned, see
[[sigilworld-rewrite]]; user: "refactor everything first, World is
designed in the background"). - 2bba1a7 — step 3 committed.

Step 3 detail: Compose.h is a 38-line
umbrella over Motion/Paint/Text/Shape/Stroke/Mask/Layout/Element/Derive/
Env/Composer.h (+ Typography.h, kit/Instruments.h, SigilComposeTesting
testing/Checks.h, sketch Stage.h); Util/Studio/Debug deleted; ramp/phase
→ motion::; fmt deleted; ~150 inline bodies moved to nine new .cpp files
(Shapes/Lines/Brushes/Routers/LayerStyles/Instances/Patterns/Sdf/
Decorations). Test-support namespaces unified on `sigil::<lib>::test`
(user decision). Spans stay named "span" (stroke grammar, in Stroke.h).
Measured: ComposeGalleryView 11.7→3.4s, ComposeTestBrushes 4.1→3.5,
ComposeTestLines 4.8→4.1, TextData 4.5→3.9, Kernel 6.9→6.4. 38/38
suites green; ledger byte-neutral after rebasing chevreul_circle (its
caption spelled the renamed checks API). Pending design change agreed:
fold spanAxis into spanStyle (kernel picks draw-time axis vs reshape by
advance-invariance) — schedule with the Typography split.

- e8461a8 — step 4 (weave): SigilWeaveUnicode leaf (ICU only, 24 tests),
  ParagraphLayout.cpp → LineBreak/LayoutMetrics/Decoration/Paint TUs,
  InlineVector gone (absl private behind a span accessor).
- d3e1a10 — step 5: SigilMotion Clock/Values/Bind; SigilImage Asset/
  Decode (ImageAsset::load removed); SigilLoaderSource (Bytes,
  ByteSource, Decoder<T>) + Hub registerDecoder<T>/load<T>(uri).
  41/41 suites; ledger neutral (chevreul_circle rebased twice — its
  caption spells the checks API; note: a rename that only rebuilds test
  binaries leaves ComposeGallery stale, so rebase AFTER rebuilding it).
  Bisect lesson: stashing a library whose new targets other CMake files
  reference breaks configure — the ledger then runs a stale binary;
  check for FAILED before trusting a bisect render.

- 71afb61 — benchmark suite: scripts/bench_ledger.py (median of
  repetitions vs bench/baseline_<config>.json, ±10% band, --rebase),
  `benches` target, 12 per-target bench binaries (geometry path/mesh/pop/
  import, weave unicode/shaping/layout/paint, motion bind/values, image
  decode, loader), mise `bench`; motion wiggle helpers made linkable.
  compose/scry/world benches still monolithic (compose split in phase 2).
- INCIDENT 2026-08-30 night: the Material agent ran `git checkout --` on
  ~80 files another agent (tidy fixes) was editing, wiping its work; the
  tidy agent is reapplying from its own logs. RULE for every future
  brief: an agent never reverts, checks out or formats files outside its
  owned paths; if it sees foreign modifications it reports them.
- 095595b — seam extraction commit 1: patch→onPatched/create/reorder/
  remountRequired/invalidate host ops, LayoutPhase runner (converge
  group keeps the settle resolveDerived), Lanes.h; 17/17, quick tier
  neutral, 26 derived scenes full-tier identical, core bench in band.
  In flight (parallel, explicit ownership): commit 2 (four seams;
  text engine → typography, stroke grammar + masks → brush; core/ = 16
  kernel TUs) and SigilSkia phases 1–2 (rename SpellCircleSkia →
  SigilSkia with graphite/qt features; device feature with GpuDevice,
  handles, MTLSharedEvent fences, deferred destroy). Then: seam commit
  3 (src/common/core/reconcile), SigilSkia phases 3–7 (graphite wrap/
  submit + compat draws, scry on GpuDevice, Vulkan path + Diligent-
  created device, World injection), then World.
- 97338e7/1f4bb92 — tidy compose/material + format; batch FINALISED:
  full tier rebased the 3 deliberate rewrites (easel_playground,
  shapeworks_lab, geo_groups full-tier caption); sanitizers fail only on
  the two known vendor items (FINDINGS.md). Seam extraction commit 1
  (compose-internal reconcile split) in flight; SigilSkia plan next.
- (tidy compose/material commit) — 956 → 0 findings; 76 NOLINT markers
  with reasons; Composer::render/snapshot/measure now take const&.
  Batch finalisation (material + tidy) running: full ledger, check.py
  --all, sanitize asan + tsan. Then seam extraction commit 1.
- Seam/SigilCore plan landed (agent report in task ab5f88a…): commit 1
  compose-internal split (patch→onPatched, create/reorder/remount/
  invalidate host ops, Phases.h runner with converge group keeping the
  post-relayout resolveDerived, Lanes.h host lanes; renderSlot must go
  through create+reorder; kFillLerp row stays hand-written); commit 2
  seams TextPainter/StrokeResolver/MaskResolver/DerivePhase as Erased
  values on the description, moves TextFx/TextFxPainting/TextMarks/
  PathText/RichText/AxisGate → typography, StrokePainting/SpanNormalForm/
  Band/SpanContours → brush, Masks → brush; core/ ends at 13 kernel TUs;
  commit 3 src/common/core/reconcile (Description, Host concept, Tree,
  Reconcile, Env, Selectors algebra, Phases, Lanes, Erased, Stats) with
  FakeHost tests. Oracle: stats().patchedNodes/memoHits asserts + both
  plate tiers. Starts after the compose/material tidy pass.
- 629d9dd — weave Style.h split (6 subjects + umbrella),
  paint/Paint.h face + material resolver seam; 56/56; plates identical.
  SigilMaterial step 7 COMPLETE. Compose+material tidy pass in flight.
- 2d6cfa6 — tidy fixes outside compose/material: 287 → 0 (real leak in
  WindowChrome.mm; WordSegmentList noexcept move; SceneRegistry factory
  list; NOLINTs with reasons). In flight: Material phase 2C (weave
  Style.h split + paint/Paint.h) and the compose+material tidy pass, in
  parallel on disjoint paths with the ownership rule stated.
  After both: batch finalisation (full ledger, check.py, sanitize.py);
  then the seam extraction (core seams + SigilCore Reconcile); then
  SigilSkia; then World.
- 6ec0a4b — SigilMaterial phase 2B: color/ (Color moved from core; OCIO
  LUT recipe), sdf/, pattern/ (Tile mechanism + 6 primitives), field/
  (halftoneRamp/noise/grain/ripple), kit Patterns(girih8)/LayerStyles
  presets/TextPaint; compose consumes recipes (Material::recipe,
  Effect::recipe/glow, setView(Material)); compose/paint DELETED;
  LayerStyles mechanisms → brush; weave PaintShaders forwards to kit;
  56/56, all plates identical. Phase 2C (weave Style.h split) WAITS for
  the tidy-fix agent (it owns weave except style/shaders).
- 426d8bd — SigilMaterial phase 2A: texture/ (Texture with TextureSource
  seam + sampling, TextureSet from world, Surface from geometry, Atlas
  grid/TexturePacker/Aseprite/stb_rect_pack), kit/Surfaces (gold/chrome/
  glass), core Leaf seam, skia::fill; geometry/material + easel DELETED;
  easel_playground/shapeworks_lab/geometry_demo rewritten byte-identical;
  52/52. Phase 2B (sdf/pattern/field/color+OCIO, kit presets, compose
  Material re-route, SigilComposePaint deleted) in flight; 2C (weave
  Style.h split) after.
- f91e726 — SigilMaterial phase 1: Core (Target, Params via Boost.PFR —
  get_name works on Apple clang 21, compile-time; schema static-asserts
  padding-free byte mirror; Recipe; Program + ProgramCache + registered
  compilers; Material; UniformBlock moved from compose Paint.h; FrameData
  with uTime/uResolution/uContentScale/uWorld; Color/OKLab from geometry
  blend) + SigilMaterialSkia (SkSL compiler, byte-identical to hand
  compile); 52/52; quick tier neutral. rectpack2d is NOT in vcpkg → use
  stb_rect_pack (stb port). Boost::pfr PUBLIC (header instantiation).
  Phase 2 in flight (3 gated phases): A texture/TextureSet/Surface/Atlas
  + geometry/material → kit Surfaces + EASEL DELETED (easel_playground,
  shapeworks_lab, geometry_demo rewritten as acceptance sketches; their
  plates rebased deliberately); B sdf/pattern/field/color(OCIO)
  features + kit (Patterns girih8, LayerStyles presets, TextPaint) +
  compose Material re-routed + SigilComposePaint DELETED; C weave
  Style.h split + paint/Paint.h face. Whole-tree clang-tidy died
  silently mid-run twice; rerunning unbuffered with a Monitor.
- 0a6c3cc — geometry pop merge (pop/ owns Cloud+Generators+Modifiers+
  Billboards+Fields+Cook+Sinks; pop::cook/setField static members;
  decode::/encode:: namespaces; PlyDecode/PlyEncode; basisFor/normalized
  public); 50/50; geo_groups caption rebased (quick). Bench rows for
  mesh flagged SLOWER under load — re-baseline benches on a quiet
  machine at batch end.
  In flight: SigilMaterial phase 1 (Core: Target/Params(PFR)/Recipe/
  Program/Material/UniformBlock/FrameData/Color; SigilMaterialSkia
  compiler; vcpkg boost-pfr/simdjson/rectpack2d); detached clang-tidy
  --tidy-all with a Monitor.
- 7fa57a8 — SigilMeasure (time/Stopwatch+Laps+FrameTimer, stats/Samples+
  Counters+FrameSample, check/Check; 22 tests; users migrated; gallery
  JSON byte-identical; one quantile definition — linear interpolation);
  check.py --tidy-all skips build-tree TUs; FINDINGS: global AUTOMOC.
  In flight: geometry pop merge + renames (its own gate nearly done; one
  caption mover geo_groups to rebase); clang-tidy --tidy-all rerun.
  Next: SigilMaterial commits 1–2 (after geometry lands — a vcpkg
  reconfigure would break its builds). THEN (user 2026-08-30): compose
  core/ still hides three libraries — text engine (RichText, PathText,
  TextAtRest, TextFx, TextFxPainting, TextMarks, AxisGate.h →
  typography), stroke grammar+painter (StrokePainting, SpanNormalForm,
  SpanContours.h, Band → brush), masks (Masks.cpp → mask), Material.cpp
  (→ SigilMaterial). They stay only because the painter/reconciler call
  them directly; the move needs the four seams (TextPainter,
  StrokeResolver, MaskResolver, DerivePhase) = same surgery as the
  SigilCore Reconcile extraction → do both together as one step after
  SigilMaterial. End state: core/ lists only Composer, Reconcile,
  Layout, Derive, Transitions, Volatility, Bounds, StackingPainter,
  Element, Env, Query, Effects, Diagnostics + internal headers.
- 4ae1898 — layout batch FINALISED: both configs build; Rails.h/
  Hatches.h includes fixed in 30 files; Legibility.h includes Factories;
  shipping_forecast full-tier mover was the SKETCH (spanStyle declared
  after spanPaint on the same numerals → whole-style compare not
  variation-only → reshape + later-wins overwrote amber; reordered) —
  kernel fold reproduces the old track bit-exactly; FINDINGS.md holds
  the spanStyle-drops-spanPaint trap + 3 vendor sanitizer races
  (Ultralight, OIIO, USD); a weave stress ceiling widened under
  sanitizers. Rules learned: gates build BOTH configs; quick tier can
  miss declared-moment differences — full tier per batch stays.
  Step 7 plan landed 2026-08-30 (see agent report; key: SigilMaterial =
  Core[Target/Params(PFR)/Recipe/Program(cache+registered compilers)/
  Material/ParamBlock/Color] + Texture[Texture/TextureSet/Surface/Atlas]
  + Kit[Surfaces/Fields/Sdf/TextPaint]; compose Material becomes a thin
  consumer, pixel-identical; Ocio stays compose; LayerStyles decorations
  stay; weave PaintShaders forwards to kit. SigilMeasure = one target,
  time/Stopwatch+FrameTimer, stats/Window+Counters+FrameSample(json),
  check/Check; typed Stats structs stay in their libs). Names pending
  the user (proposed): SkSL compiler in SigilSkia (not SigilMaterialSkia);
  ParamBlock; Easel links the material kit; FrameInputs; sigil::measure,
  Window, Stopwatch, json line in Measure. Starting Measure then
  Material commits 1–2. Risk: boost::pfr::get_name on Xcode clang.
  Earlier note — user: weave's
  Style.h split (ShapingStyle vs PaintLayer/PaintStyle/Decoration) and
  a paint/Paint.h face happen WITH SigilMaterial in step 7; clang-tidy
  --tidy-all pass; then SigilCore Reconcile, SigilSkia, World.
- bb992fe — compose Phase D committed. Batch finalisation findings
  (2026-08-30): full ledger — shipping_forecast MOVED (the spanAxis→
  spanStyle fold is not bit-identical at the declared moment; quick tier
  missed it) → diagnosis agent building pre-fold worktree 4ff4337 to
  pixel-diff; sanitizer lanes could not BUILD: Debug sketches use
  lines::Rails/Hatch/radialHatch which moved to brush/Rails.h+Hatches.h
  while sketches include only Lines.h (Release objects were stale) →
  include-fix agent + both sanitize lanes; check.py --all running.
  Lesson: a phase gate must build BOTH configs (Debug + Release).
- (was) compose Phase D: every in-tree consumer links its feature
  targets (sketch kit now also links Kit); SigilCompose umbrella kept
  only for external consumers. Compose split COMPLETE (steps 6 phases
  1–3 + A–D). Batch finalisation running: full plate tier, check.py,
  sanitize.py (asan, then --thread). After it: step 7 (SigilMaterial +
  SigilMeasure), SigilCore Reconcile extraction, SigilSkia interface,
  then World.
- d0fec21 — compose Phase C: feature dirs core/shape/brush/paint/
  typography/instances/web/kit/testing, headers <sigilcompose/<feature>/
  X.h> with per-feature umbrellas (root Compose.h == core/Core.h,
  transitional); Paint.cpp → 7 TUs (+PaintInternal.h), Compose.cpp → 8,
  Element.h → 4, ComposeRuntime.h → 5, Shapes/Brushes/Lines catalogs
  split; 233 files; 19/19; benches identical/faster; 782 names. Same-
  name pairs core/Shape.h vs shape/Shape.h, core/Paint.h vs paint/
  Paint.h documented. Phase D (umbrella removal + README) in flight —
  the LAST step of the compose split.
- 84b737e — compose Phase B: Instances → transitional
  SigilComposeInstances (instances/), placers → kit/Placers.h,
  compose_instances_test (16 tests moved by name); 19/19. Phase C
  (feature-dir layout + big-file splits) in flight.
- 4676a6f — compose Phase A: spanAxis folded into spanStyle (foldable
  restyle → instance-side variableAxis tracks via axisGateProbe; later
  reshaping declaration wins; advance-variant axis reshapes silently);
  shipping_forecast byte-identical. Phase B (Instances) in flight.
- 4ff4337 — motion/image/loader layout: motion clock/values/bind (Values
  split into Transition/Keyframes/Animatable/Time; Bind into Bound/
  BoundFloat/WiggleNoise); image asset/decode (routing/SkiaCodec/Oiio/
  Svg/ChannelData); loader source/hub (Mounts/Cache/Network/Decoders;
  SigilLoader is now the INTERFACE umbrella, archive SigilLoaderHub;
  loader_hub_test/bench + new loader_source_test). 49/49.
  Compose finish in flight (fresh agent, 4 gated phases: A spanAxis →
  spanStyle fold; B Instances → kit/Placers.h + transitional
  SigilComposeInstances; C feature-dir layout + splits of Paint.cpp,
  Compose.cpp, Element.h, ComposeRuntime.h, catalogs; D umbrella removal
  + README).
- dc397c8 — weave layout: unicode/style/fonts/paragraph/layout/
  decoration/paint/choreograph/query/cache/shaders/ports/kit/qt dirs,
  headers <sigilweave/<feature>/X.h>, transitional SigilWeave.h; 48/48
  tests, 196 names preserved; bench rows renamed shaping → fonts +
  paragraph. Candidates: Style.h per-subject split; paint/Paint.h free
  functions; ParagraphLayoutInternal.h → LayoutInternal.h. Motion/
  image/loader layout sweep in flight.
- f85ce32 — geometry layout: ten feature dirs (path/blend/mesh/space/
  curves/points/pop/codec/material/easel) each with CMake+test+bench,
  headers <sigilgeometry/<feature>/X.h>, transitional Geometry.h
  umbrella, files split by subject (Import → per format; Points, Pop,
  Materials, Mesh split); 44/44 tests; bench baseline rows rebased
  (import bench renamed codec). Rename candidates noted: detail:: in
  public mesh/Vec.h; import::/save:: vs decode/encode; popops:: vs pop;
  PlyWriter vs Ply. Weave layout sweep in flight next; then motion/
  image/loader; then compose phases 4–6 + layout.
- b0bb5e9 — step 6 phase 3: tests re-cut by suite name into 12 binaries
  (core test links Core alone; 783 names preserved; crossing discovery →
  Brushes.cpp, verified by nm). Compose phases 4–6 (spanAxis fold,
  Instances, umbrella removal + README + compose directory layout)
  PAUSED while the layout sweeps run: geometry sweep in flight (feature
  dirs path/blend/mesh/space/curves/points/pop/codec/material/easel,
  files split by subject, includes <sigilgeometry/<feature>/X.h>,
  transitional Geometry.h umbrella); then weave, motion/image/loader,
  then compose phases 4–6 with its own layout.
- 29e7263 — step 6 phase 2: SigilComposeCore/Shape/Brush/Paint/
  Typography(INTERFACE)/Web(INTERFACE) targets, SigilCompose = INTERFACE
  umbrella; kit links Shape+Typography only, boundary probe still fails;
  kit/Plate.h lives in Brush (needs PathFormat), Instances in Core until
  phase 5; compose benches split per target + baselined. Phase 3 (tests
  re-cut by suite name) in flight.
- 4d6d343 — step 6 phase 1 (header hygiene; variableAxis names; kit::plate
  in kit/Plate.h, namespace sigil::compose::kit). Phase 2 (CMake split +
  compose benches per target) in flight.

Step 6 plan (2026-08-29), six gated phases (agent works one phase,
I gate + commit): 1 header hygiene (Patterns.h dead include; fx
combinator decls → Text.h; feed::tinted/Plate → kit/Plate.h; axis →
variableAxis, axisSweep → variableAxisSweep; axisGate → ComposeRuntime.h);
2 CMake split: SigilComposeCore (kernel + Mask + Material value + Feed
primitive + GpuImage; only target with source-root include), Shape
(Shapes, Layouts, Routers), Brush (Decorations, Lines, Brushes,
kit/Strokes), Paint (Patterns, Sdf, LayerStyles, Ocio — above Brush
because LayerStyles keylines use PathFormat), Typography (INTERFACE:
Typography.h, TextFx presets, Legibility, Plate), Web (INTERFACE), Kit
→ Shape + Typography, Testing; SigilCompose = INTERFACE umbrella; sketch
force_load list gains each archive; 3 tests re-cut by suite name into
core/shape/brush/paint/text/studio/docs/kit binaries + compose benches
split per target; 4 spanAxis → spanStyle fold (axisGate at reconcile,
instance-side track list); 5 Instances → transitional
SigilComposeInstances + kit/Placers.h; 6 umbrella removed, README header
map + Boundaries rewritten. Findings: Mask cannot leave core (painter
consumes Gate/Spans); TextFx.cpp is kernel (only presets are typography).
Benches: a parallel agent is adding bench_ledger.py + per-target benches
for geometry/weave/motion/image/loader. Steps 4+5 detail: weave
(SigilWeaveUnicode leaf on ICU only; ParagraphLayout.cpp → LineBreak/
LayoutMetrics/Decoration/Paint TUs; InlineVector → absl::InlinedVector
PRIVATE behind a span accessor); motion (Clock/Values/Bind targets),
loader (SigilLoaderSource: Bytes, ByteSource, Decoder<T>; Hub fetch/
load<T>), image (Asset/Decode targets; ImageAsset::load(path) removed).
World design decisions so far live in [[sigilworld-rewrite]].

Compile-time baseline (Release, per target, from .ninja_log) saved at the
session scratchpad `compile_baseline_release.txt`; re-measure after each
split — the user wants every split to show a compile-time gain.

Open decisions flagged to the user, not yet answered: unify noise MATH
(one PCG everywhere) requires a plate-ledger rebase; ops::Roughen/Zigzag
vs kit::brush::shapers Wave/Jitter/Zigzag are the same distortions in
two libraries (fold later in the kit pass); `spanAxis` rename to
"variation".

See [[library-granularity-campaign]] for the decisions and target tree.


Commits 2026-08-30: f6575fa seam commit 2 (four seams; typography/brush are static engines; core = 16 kernel TUs). 377482c SigilSkia phases 1–2 (sigilskia/graphite + qt paths, SigilSkiaDevice). In flight: seam commit 3 = SigilCore extraction (src/common/core/reconcile); 611bed7 SigilSkia phase 4 (scry on GpuDevice, recorder per thread + lockContext). In flight: skia phase 5 Vulkan device backend (skia/ only); then phases 3 (graphite wrap/submit + GpuImage compat draws, after core extraction lands), 6 (World injection — folded into the rewrite), 7 (tests/bench sweep). Process rule: `git commit -- <paths>` ignores UNTRACKED files — `git add` the owned paths first, and after every commit check `git status --short <paths>` shows nothing (`??` = left out; happened twice on 2026-08-30, fixed by 9c22219 and an amend). Before every commit run `git status --short` and check no OTHER agent has STAGED changes (D /M in column 1) — stage by explicit path and `git restore --staged` anything foreign.

Queued (2026-08-30): geometry tiering agent in flight (path/ vs mesh/, singular Curve); NEXT after it lands: sweep consolidation (one sweep + profiles; plate-relevant).

Step 3 (uncommitted, 2026-08-30): SigilCore extracted — `src/common/core/`,
one target `SigilCoreReconcile`, namespace `sigil::core`. Compose is a host:
`Composer::Impl` holds `core::Reconciler<Impl, Instance, shared_ptr<ElementNode>>`
and implements the ReconcileHost ops (ReconcileHost.cpp); `Instance` derives
from `core::Node`. Gate green except two things owned by the other agent
(world_demo/usd, sigilskia_device_test SEGFAULT). Bench arm
`BM_Draw_VaryingBlur_Naive` reads SLOWER inside the ledger but A/B of
pre/post binaries under the ledger's flags is identical (171 ms / 2.6 s =
baseline) — a harness artifact of that arm, not code.
180db5b SigilCore (seam commit 3) committed 2026-08-30. Seam plan complete. Remaining: skia phases 3 (after Vulkan agent frees skia/), 7; geometry tiering + sweep; scry/usd/substance sweep; batch finalisation; World rewrite.
e538276 Vulkan device backend committed. In flight (all Opus): skia phase 3 (graphite handle forms, GpuImage over TextureHandle, shims deleted); geometry tiering; scry/usd/substance sweep (gate running). Bench baseline: uncommitted rows for the in-flight benches ride with their commits.
1ecce92 skia phase 3 committed; SigilSkia campaign phases done except World injection (part of the rewrite). In flight: geometry tiering (Opus), scry/usd/substance sweep (gate), Slang CPU-target spike (scratchpad).
4ae2810 scry/usd/substance sweep; 9c22219 skia sources left out of e538276/1ecce92. Remaining in flight: geometry tiering (Opus), Slang spike. Uncommitted foreign-looking files (world/, sigilweave/, material/Patterns.cpp, spellcircle SceneLabels*) are the geometry agent's consumer edits — verify in its report.
8a42395 geometry tiering committed (batch = f6575fa..8a42395, ten commits). In flight (Opus): batch finalisation agent (full plate tier, check --all --tidy-all, asan/ubsan + tsan, whole bench ledger under the lock, probe, docs); sweep consolidation agent (curve::sweep + profiles, pop sink forwards, World CPU call sites). Forwarders to delete later: geometry path/Untiered.h, mesh/Untiered.h, old-path pop/Points.h, space/Space.h, codec/Model.h, five ALIAS targets (all for usd/). pop::Runtime not done (five sinks want an Executor interface). After sweep lands: World migration step 1 (over/mask catalog/texture-set classifier → SigilMaterial; SigilUsdWrite retargeted; usd forwarders deleted).
93e28c3 sweep consolidation committed (curve::sweep + profiles + hangFrames; pop one cookSweep sink; World placeSweep untouched — GPU-only). In flight (Opus): finalisation (batch f6575fa..8a42395, + rebake BM_Sweep arms), SigilCoreCache, World migration step 1 (catalog → material kit, Material::over, textures classify/discover, SigilWorldLight value target, SigilUsdWrite off SigilWorld, geometry forwarders deleted).
ea9fb40 SigilCoreCache committed (Policy/Volatility/Settle/Bake; compose first host; only the picture tier implements BakeOps — the three pixel tiers share one textureImage slot with placement-dependent staleness, split later). compose_core_bench read slower under load (control sigilcore_reconcile_bench ColdMount +29% with zero edits) — re-take on a quiet machine; finalisation agent runs the whole suite quiet.
52b572c World migration step 1 committed (kit::surface/unlit/masks, core over/under/stackDepth, SigilWorldLight, SigilUsdWrite off SigilWorld, geometry forwarders deleted). In flight (Opus): finalisation (batch gate), step 2 geometry half (pop::Runtime + pose-along-curve), step 3 (Diligent creates the Vulkan device, GpuDevice::adopt, volk out of World). Process: `git add <lib dir>` swept another agent's untracked files into a commit once (fixed by rm --cached + amend) — add by explicit FILE list when another agent shares the directory.
World step 3 committed (AdoptDevice; volk stays with the device-creating feature — DiligentCore dispatches through volk's table and the stock search misses Homebrew MoltenVK; QueueLock rule; NativeFence OPTIONAL; adoption failure non-fatal). Two tidy static_cast diffs in skia left for the finalisation commit. Steps 2-geometry (bench pending, machine busy) and finalisation still in flight; then step 4 (delete old World).
8aa91da pop::Runtime + poseAlong committed (executor surface = cook alone — device replaces sweep-over-rail, not the sinks; Runtime nested in Pop.h because Op/Chain are members; no Pose3 — Frame3 IS the 3D pose; compose motion path walks through poseAlong, ledger byte-identical incl. travel_path full tier). In flight: finalisation (still gating), World step 4 (delete old World; keep light/ and AdoptDevice+volk as the seed of diligent/).
Batch finalisation PASSED (full plate tier byte-neutral; asan/ubsan clean after 2 scry packed fixes; tsan = 3 documented vendor races; whole bench ledger 526 identical/41 faster/5 slower of which 2 reproduce and are logged in FINDINGS — compose_shape RawCallable +14%, motion BM_Apply_Envelope +11%, likely lost cross-header inlining, unattributable while cache edits shared TUs; probe + docs green; 149 tidy findings: defect-shaped fixed, stylistic queue in FINDINGS). Curve.cpp frame-resampler heap overflow fixed by coordinator (cursor+2 guard, ASan-verified). All committed.
4d4e943 gate fixes; 12e1986 World step 4 — old SigilWorld deleted (13k lines); world/ = light/ + diligent/ (Device::create, QueueLock, volk); no umbrella target yet; old Slang kernels went with shaders/ (recoverable at 8aa91da; step 7 re-earns from material recipe bodies). Next in flight: step 5 (element/scene on SigilCoreReconcile, CPU tier), tidy queue.
Tidy queue closed and committed (check.py -idirafter fix — the isysroot extra-arg had been shadowing /usr/local/include and wrecking 15 scry TU parses into phantom findings; 0 findings across the nine swept libraries; open: world during rewrite, compose partial with one named false positive at ReconcileHost.cpp:106 needing an in-place answer). Awaiting World step 5.
World step 5 committed (element/ scene/ testing/; --tier world in the plate ledger; first_light study; plate baselines per tier live in build/ by the script's design). Step-5 decisions in morning-review 29. Next: step 6 (frame/ + graph/, CPU).
World step 6 committed (frame/ graph/; Frame implicit from Element; PassWork in frame/ to keep arrows down; coverage as ordinary resources; readbacks handed over during the next render; glow_trail study; world tier = 2 scenes). Next: step 7 (diligent GPU runtime, Slang recipe bodies, GPU tier within tolerance), then step 8 (compose::texture, light growth, kit, remaining studies).
World step 7 committed 88de294 (device runtime; Slang compiler registered at run time via libslang with reflection offsets — build-time slangc validates + embeds text; one variant bit kVariantLit; world-gpu tier mean/p99 ceilings per study, no own baseline; compute cooks stay host-side and are held EQUAL to CPU; four device bugs fixed incl. address-keyed mesh cache → never-reused artefact id; BM_DeviceBringUp flap logged in FINDINGS). Next: step 8 (compose::texture, light growth, world kit, material-lab study, README) — the last.

World step 8 committed 5e951cd — THE MIGRATION AND THE CAMPAIGN ARE COMPLETE (51 commits on sigil/library-granularity since 233f5b3). All eight design steps done; five studies; two ledger tiers (world byte-identity, world-gpu ceilings); every library split, seamed, tested, benched. Open follow-ups live in FINDINGS.md (Sampling::filter unread, kit::unlit reaches no body, BM_DeviceBringUp band) and morning-review.md (32 entries).

Morning review round (user, 2026-08-31): scry benches seeded + two regressed rows adopted + USD spots as ShapingAPI (c434d79); weave export stays kit-dependent. In flight (Opus): agent A = unread-params warn-once + text-fx pass onto recipes closing Material::sksl; agent B = device pop executor (Slang single-source, conformance vs CPU) + Sampling::filter restored to both tiers + kit::unlit real per-pass. Remaining FINDINGS: spanStyle trap, OIIO/USD vendor races, AUTOMOC scoping, BM_DeviceBringUp band, partial static analysis (world/compose).
Review round 3 (user): AUTOMOC scoped to Qt targets; BM_DeviceBringUp narrowed into owned arms (driver part reported unjudged); spanStyle over an earlier spanPaint COMPOSES (merge, not replace), plate-gated. All three queued behind agents A (compose) and B (world/diligent) — execute when they land.
Review round 4 (user): MERGE to main when agents A/B land and a final full gate passes; then one quiet full-suite bench re-baseline; then finish the static-analysis sweep (compose 105 TUs + new world); then RESUME the kinetic campaign Phase F (vertical CJK) per [[kinetic-campaign-progress]]. Order: A/B → three queued review fixes (spanStyle compose-merge, BM_DeviceBringUp narrowing, AUTOMOC scoping) → final gate → merge → re-baseline → tidy sweep → kinetic.
Review round 5 (user): restore the SigilWorld umbrella (INTERFACE over the eight features + World.h) — queued behind agent B; BUILD a unified sketch host and remove the old — lift sketching to a top-level SigilSketch library beside common/ and sigilweave/ ("should be able to handle all sketch cases"): the hot-reload engine generalized over what a sketch renders, ComposeSketch and world_studies become clients, 3D studies are upgraded INTO sketches (world/testing dissolves; the plate ledger world tier drives the unified host headless, keeping live+headless duality like compose sketches); world::testing naming resolved by that move. Erased-copies question answered with an XY flag — user wants the real library identified, not a one-type wrapper; proposal pending.
Round 5 resolution: SigilCoreComparable (user-named) — queued behind agent B (owns geometry Runtime.h files). Registry switched to GitHub (dda3b38). Queue when A+B land: SigilCoreComparable extraction; spanStyle compose-merge (A paths); BM_DeviceBringUp narrowing (B paths); AUTOMOC scoping; SigilWorld umbrella restore (B paths); SigilSketch lift (compose/sketch = A paths, world/testing = B paths); then final gate → merge → re-baseline → tidy sweep → kinetic Phase F.
Agent B committed (device pop kernel bit-identical via NoContraction pass + fast-math pin; filter + unlit closed; pop_lanes/material_lab plates rebased with proof; BM_FrameOnDevice 360→785 µs = the fast-math pin, accepted for tier parity). Awaiting agent A (warn-once + one door; material README/SkiaCompiler.h edits in its tree). Then: SigilCoreComparable, spanStyle merge, bench narrowing, AUTOMOC, umbrella, SigilSketch, final gate, merge.
Round 6 (user): merge commit with narrative (kinetic precedent); SigilSketch owns the WHOLE pipeline — registry + live host + headless plates for 2D and 3D, ComposeGallery and world_studies become thin clients, all plate tiers drive SigilSketch; product (spellcircle) stays as-is; libraries stay in-tree (extraction later, mechanical).
Round 7 (user): kit boundary probes for material AND world kits (queued — kit dirs owned by the Compute agent right now); docs audit with WARN_UNDOCUMENTED over the new libraries, fill flags (queued behind running agents — comment edits collide); coverage pass skipped (discipline suffices); USD reader completed (lights incl. shaping cones + cameras; launching now — usd/ is free).
Round 8 (user): pixel cache tiers stay compose-local — "Picture is a Skia framing for the term"; a core seam must not grow vocabulary shaped by one host's renderer (generalises: host-renderer terms never name core concepts). USD reader completion in flight.
Round 9 (user): the live app is SKETCHBOOK (library SigilSketch at src/sketch/, beside common/ and sigilweave/); the 3D lane gains the same fps gate once SigilSketch hosts everything (its headless renderer emits timing lines for every kind). DECISION QUEUE DRAINED — remaining work is execution: agents in flight (A: warn-once+one-door; Comparable/Compute; USD read), then compose compute-copy collapse, SigilSketch+Sketchbook build, kit probes ×2, docs audit, spanStyle merge, BM narrowing, AUTOMOC, world umbrella, final full gate, merge commit with narrative, quiet re-baseline, tidy sweep (compose+world), kinetic Phase F.
SigilCoreComparable + SigilCoreCompute committed (INTERFACE leaves; world Equal.cpp third pin copy found+folded; kFnvOffset mislabel documented; compose follow-up list recorded in the agent report incl. mix64 extraction and the last pin-machinery copy in ComposeInternal.h:571). Awaiting: agent A, USD read. Compose compute collapse queued behind A.
USD reader committed (readLights/readCameras; focusDistance carries the target; foreign-stage tolerance; spot = authored cone, not HasAPI). Only agent A still in flight; everything else queues behind it.
2e5695e agent A landed (one door, warn-once). Unblocked and launching: compose compute collapse + spanStyle merge (one agent); docs audit (non-compose). Then: AUTOMOC, SigilSketch+Sketchbook, final gate, merge, re-baseline, tidy sweep, kinetic F.
SigilSketch scope extension (user 2026-08-31): EVERYTHING in the gallery becomes a sketch on lift — the multi-scene Scenes*.h headers dissolve into one sketch file per scene (one subject per file, at last), addressed by file stem, live in Sketchbook and headless for the ledger; scene names + declared moments keep plate identity so baselines do not move. ComposeGallery the app is retired with world_studies; SigilSketch registry serves 2D and 3D uniformly.
SigilSketch lift rule (user 2026-08-31): the lift is also a HARVEST — as each gallery scene becomes a sketch file, dispense what the libraries now own out of its body (local mixers → core::compute; hand-rolled sweeps/rails → curve::sweep/hangFrames; camera rigs → world::kit; ad-hoc paint stacks → material recipes), leaving the sketch as pure declaration of its scene; per-scene plate gate on every harvested body (sketch bodies feed plates). Applies [[upgrade-ancestors]] to the sketch tier. EXTENDED (user): the existing compose sketches get the same harvest pass too — every sketch body audited and dispensed, per-scene plate gate, not only the gallery lifts.
2dddd89 docs audit committed (816→714 warnings; 0 type/namespace/xref; remainder = members of documented types). Awaiting the compose collapse + spanStyle agent; then AUTOMOC → SigilSketch/Sketchbook (+harvest of gallery AND existing sketches) → final gate → merge.
9817185 compose collapse + spanStyle merge committed (mix64/kMix64Gamma; PFR pins; later-wins per dimension). Tree clean. Launching SigilSketch + Sketchbook (whole pipeline, gallery→sketches, harvest of all sketch bodies). AUTOMOC after it (Qt targets settle). Then final gate → merge → re-baseline → tidy sweep → kinetic F.
c8e2d78 SigilSketch + Sketchbook committed (src/sketch/: core/canvas/set/live/plate/book/sketches; Kind = Erased<KindOps>; 84 sketches; gallery/sketch/world-testing hosts deleted; harvest table in agent report; kumiko grain revert documented; baseline adoptions attributed incl. 4 already-stale-at-HEAD plates; device tier not bit-reproducible across executables — FINDINGS). New FINDINGS from the lift: sweep renders with setDeterministic OFF (the slitscan flapper cause), duplicated conveniences across sketch files, 8 local text-style helpers compose::type nearly owns. Agent deleted ~/.local/share/vcpkg/buildtrees (12 GB regenerable) to free disk. Next: AUTOMOC → final gate → merge → re-baseline → tidy → kinetic F.
AUTOMOC scoped and committed (sigil_qt_target helper; 219→11 autogen; ~1 s off configure). Round 10 (user): sweep renders with setDeterministic ON (rebase stabilised plates with cause); sketch duplicates upstream BY SUBJECT (text-style helpers → compose::type resolving the two pixel differences per case; place/disc → compose kit as parameterised primitives; crtEffect → a material recipe; fmt() stays per-sketch). Launching both; then final full gate → merge.
1dad3a3 deterministic plates + harvest committed (FLAPPERS deleted — all four tiers 79/79; 34 sketches harvested, 6 colour-quantising ones kept local pending a user look-decision in FINDINGS; bench baseline machine mismatch noted: committed rows taken on MacBookPro.control, this is sigil.local — the queued quiet re-baseline resolves it wholesale). Launching the FINAL GATE (check --all --tidy-all closing compose+world analysis, asan/ubsan, tsan, probes, docs, ledger confirmation); merge follows it.

MERGED TO MAIN: dbfcf16 (2026-08-31), narrative merge commit per the kinetic precedent. Final gate GO: 535 TUs tidy-clean, ASan/UBSan 83/83, TSan 80/83 (the two restored vendor-race findings), four tiers zero movers, probes 3/3, docs clean, both configs 83/83; two tooling defects fixed in the gate itself (Swift TUs aborting --tidy-all; the ledger leaking temp plates — 8.3 GB). Disk 178 MiB → 42 GiB (sanitizer trees deleted after verdicts, Debug cleaned, stale build-xcode/coverage flagged). Post-merge: quiet full-suite bench re-baseline running; then kinetic Phase F.
Post-merge re-baseline: whole suite re-seeded quiet on sigil.local; verify flagged six rows, five were noise, one real — BM_GpuCook_MaskedAndDeformed/1000000 seeds unstably (4.7 vs reproducible 12.5 ms; FINDINGS entry; re-seeded to the reproducible number). PAUSED after the re-baseline per the user; kinetic Phase F awaits their go.

Round 11 (user, post-merge, on main): quick-tier GPU lane judged within ceilings (CPU full tier stays byte identity); sanitize.py auto-cleans its tree and lanes never coexist; GPU-cook bench split; build ALL three idle seams now (GPU mesh painter value, GPU sweep over a rail, 3D texture slots + importNative); OIIO: user thought it lived in compose — it does NOT (SigilImage decode backend + SigilLoader hub link only); fix the OIIO thread-pool race and the OpenUSD registry race on OUR side if possible (single-threaded pool / registry warmed on the main thread before TBB), else file GitHub issues upstream; kinetic Phase F resumed. mise sketch tasks switched to Release; build-coverage/ deleted. Four agents in flight (tooling, seams, kinetic, races).
Races resolved: USD = mixed-instrumentation artefact (VtValue template coalesced; suppression race:pxrInternal_*::VtValue with the argument in the file; ignorelist approach tried and rejected — residue moves into libc++ atomics); OIIO race does not reproduce in Release (67 runs) — entry deleted, analysis in scratchpad/tsan-investigation.md. Suppressions file committed; sanitize.py/FINDINGS/CLAUDE.md edits ride with the tooling agent commit.
c619780 three device seams committed (painterRuntime readback version — zero-copy needs a caller holding surface+device; SweepRuntime in SweepOptions, bit-identical rings; all seven slots bound, white = no map; optional per-pixel half of the Slang contract — Blinn + metallic split, explicitly not a BRDF; importNative → material::Texture with no host image; Spirv no-contraction pass shared at mesh/Spirv.h; Curve.h split into Frame/Sweep/Curve). Ledger defect (--rebase --filter drops unmeasured arms) handed to the tooling agent. In flight: tooling, decoration-side/rest-band.
d67c6d3 tooling committed (quick tier QUICK_TOLERANCE=(0.005 mean, 0 p99) with stored reference plates in build/plate_baseline_quick_<cfg>.plates/; sanitize.py auto-clean + lane exclusion; BM_ChainOnDevice pinned 9 reps + counters + /1000000 arm, 20k arm ±35% band; filtered rebase merges per arm; BM_ProgramFromRecipeBody re-seeded with cause = the per-pixel body growth; stale world_bench/shape_bench binaries deleted). FINDINGS is down to one compose entry. Baseline host field now reads MacBookPro.control (same machine, hostname flipped). In flight: decoration side + rest band (last).
009e734 last agent landed; all four post-merge threads done. Seeding the NEW kinetic bench arms (background). Remaining: Side naming call; then idle.

231d2a0: FINDINGS.md EMPTY AND DELETED. main is clean; nothing in flight. Everything decided is built: campaign, World rewrite, SigilSketch, post-merge tooling, three device seams, races resolved, kinetic Phase F closed (features, decorations, side, rest band, column flowAround, vertical ellipsis). Parked: [[text-annotation-design]] (paragraph styling + ruby/kenten); library extraction to own repos; product sweep.

2026-08-31 late: user-reported aqua orb "blurry splotch" (y2k chrome) = latent pre-campaign defect in compose styles::GlossContour — the ring table indexed coverage×colour-alpha, so alpha 0.5 at ring centre 0.48 washed the whole disc; fixed edb9c18 (opaque coverage → blur → table → alpha after); twoadvanced_v4 moved too (same trigger); both plates rebased with cause. Lesson: a plate that has been byte-identical all along can still be wrong — the baseline was seeded with the defect.

2026-09-01 visual audit: 7 defects fixed (9fbbc59, incl. library Slice::density). Eight taste calls decided by the user — ALL toward polish: tune aquaGel toward the hand-built reference pill (all users re-judged); tile map squeeze + canvas fixed; loot grid drop lands on the board + socket labels fit; ds2 label clear of the burst; ksp HUD over the body; pop_deform panels clip; matrix caption on top. Agent executing.
9047b9d taste decisions landed (aquaGel defaults: recess 0.72/0.36 + topBand 0.55 weight + lensFadeEnd 0.82, old edges via AquaGelOptions; tile map canvas 944×257; loot grid pocket at cols 7–8 rows 1–3; ds2 count at rule end; ksp TGT over bodies; matrix scrim; pop_deform already clipped — no change). main clean.

2026-09-01: flakes committed (first_light/glow_trail). User: the world demo → five sets (done e93dc1d); material demo lives on as stock_materials/easel_playground/shapeworks_lab/material_child; REMAINING standalone demos being dissolved into sketches: geometry_demo (12 panels) + compose_demo (agent), scry_demo/scry_gpu_demo/substance_demo as sketches that SKIP without their SDK (user decision; agent). material_lab agent in flight (orbit from declared camera; over Slang body; lab rewritten around device-real materials).
geometry_demo + compose_demo dissolved into 13 sketches (committed). END-OF-ROUND full sweep must (re)seed: the 13 (seeded pre-format — verify), plus whatever the material_lab and SDK-demo agents list. Deferred: material/README.md:478 still names geometry_demo (fix after the mlab agent lands).

PAUSED 2026-09-01 (user: budget). main is clean locally at b7d4ac9f with 9 commits NOT yet pushed (flakes 49b3eb5e; demo dissolution 26ae1447; SDK sketches 186afaab; material lab 69edb3bc; README b7d4ac9f; + earlier e93dc1d 9047b9d 9fbbc59 edb9c18 — check `git log origin/main..main`). RESUME STEPS: (1) run ONE full-tier sweep `python3 scripts/plate_ledger.py` (no rebase) — expect: the 13 demo sketches seeded pre-format (verify identical), `web_panel` + `substance_swatches` NOT IN BASELINE; (2) `--rebase --scenes web_panel substance_swatches <any mover with a stated cause>` and re-verify; (3) push main. World tiers already rebased (material_lab, first_light, glow_trail); quick tier already seeded for everything. No agents running.
