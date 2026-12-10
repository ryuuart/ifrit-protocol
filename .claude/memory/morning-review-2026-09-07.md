---
name: morning-review-2026-09-07
description: "Morning review for the 2026-09-06→07 overnight Opus run — creative-coding coverage (streams, fields, stats, SigilData scales/tables/decoders, geometry algorithms, colour ramps, physics), CSS-informed layout (initial letter, one exclusion seam, grid areas, tether, spanners), Glyphs-style path ops, Slang 2026.17; the forks taken and the rulings waiting"
metadata: 
  node_type: memory
  type: project
  originSessionId: 1e72944e-6cad-4df9-a4a6-e0b4d5162196
  modified: 2026-09-06T12:26:13.759Z
---

Branch sigil/library-campaigns, everything pushed. Full detail per item in
memory/reports/2026-09-04-polish/*.md; the running record with every
fork is [[overnight-queue-2026-09-06]]. The standing rule from last
night: [[kits-generalise-not-enumerate]] (one general value with props;
tokens through the theme; growth must shorten sketches).

**Landed overnight (in order):** adoption of arrange:: and theme colours
(house colours gone from 31 sketches); rota library half (inked-tile
blit) — still over budget, entry corrected; Slang 2026.17 via a registry
port (NoContraction native, Spirv.cpp deleted, Debug rpath cycle gone);
core chance::Stream + noise::Field + measure stats (batch A); NEW
SigilData: Scale/Table/CSV-JSON decoders on the sketch host's hub (B);
geometry Neighbours, sample(Region, Distribution), pop Relax/Cluster/
Transfer, connectAdjacent sink, delaunay/voronoi/hull over cdt,
streamlines, Symmetry, Cells<T> (C); material Ramp + stock colormaps +
palette(image) + harmony + Dither, SigilMotionPhysics + Oscillator/
Sequence (D/E); PositionedRun borrowed word (−10..−17%) and the bloom
halo at reduced resolution (decisions 1); comparable Router/RailRouter,
the headless promotion lane (134/160 within one code value, 26
outside → filed), daemon_console grade back (decisions 2); weave
InitialLetter + one Silhouette exclusion seam with a disc margin via
new SigilImageField (CSS-1); layouts::Grid with areas/fr/minmax, kit
verbs over it byte-neutral, core Tether, balanced chains + spanners
(CSS-2); Glyphs-style path ops: Segments, compatible, direction, ONE
offset, ONE roundCorners, extremes, tidy, fitCurve, interpolate,
Roughen, hatchOutline; the promotion-defect pass and the sketch
adoption pass (in flight at drafting — see the queue record's tail).

**RULINGS WAITING (recommended answer first):**
1. Names proposed, not picked: balanceChain, ColumnSet, Spanner, Tether,
   Element::area; Cells<T> (collides with a reserved lattice name);
   geometry::path::Spread vs motion::Spread (rename geometry's — e.g.
   Scatter); 2D extrude name (collides with mesh::extrude); TypeScale::
   mono; deviceGraphite(); setBakeDensity.
2. twoadvanced_v4 on the grid: regularise its 4-px-off panels and
   rebase, or leave it (recommended: leave; spend the grid on
   black_watch and chevreul).
3. fr is a pure share; a content floor is spelled minmax(content(),
   fr()). Keep (recommended).
4. Does the 60 FPS gate bind rota_convocationis at every moment? (Its
   twenty emissive fills are the look.) Recommended: no — mark the
   late moments as a plate.
5. A shared comparable-curve leaf in SigilCore so Ramp::easing and
   ease::Curve unify (recommended yes).
6. The plate ledger keeps hashes only; keeping rendered plates beside
   the manifest lets a mover be diffed (recommended yes, small).
7. Skia RSXform-bounds bug: keep the text-blob workaround or patch the
   port (recommended keep until the next Skia bump).
8. Still open from before: SDK archives to stage (Ultralight,
   Substance); bench baseline retake (idle window); io hub mutex;
   Mac bridge dylib; sanitized triplet; grained materials.

**Forks taken without asking (each in its report):** SigilData as a new
library; connectAdjacent as a sink, not Cloud edges; pop::Relax renamed
Smooth; insetOutline now simplified; Roughen's bytes changed (seeded
stream); the kit's grounds take a material; kit::dropCap deleted for
InitialLetter; the exclusion switch deleted for Silhouette; the promoter
held off in deterministic sessions; material textures bake once at the
screen density (user's rule); rapidcsv not used; cdt added to vcpkg.

**Latent items filed or noted:** the inked-tile local bake lacks the
perspective guard; slang_portable prints a process-wide compile serial;
web_script differs build to build (web engine); the promotion lane's
26 scenes (being fixed); eva_magi's OCIO-dependent plate.

**CLOSING STATE (2026-09-07 morning):** branch sigil/library-campaigns
at b5624da9, all pushed, tree clean, no agent or shell running. 82
commits since last night's start. Full Release build clean (after one
gallery-scene fix for the exclusion seam), ctest 2990/2990 (entries are
per case now), plate manifest complete at 161 scenes with every mover
of the night rebased with its cause; the stale Slang 2026.7.1 dylibs
removed. Later-landed items to add to the rulings list above: an EAGER
promotion mode on Composer (the promotion tier reads 0 on an idle
machine — recommended yes); the 23 promotion scenes still outside one
code value (spacejam attributed to whole-subtree promotion of a partly
transparent tile); the ten header comments the docs pass could not edit
(nine remain; the two compose ones are fixed); the bench baseline
retake (still an idle-window item); the six draw sketches with no
cpu-tier baseline. Reports for everything: memory/reports/
2026-09-04-polish/ (batch-a/b/c/de, decisions-1/2, css-1/2,
geometry-ops, adoption-2, promotion-fixes, docs-recheck-2, slang-bump,
creative-coverage, css-layout-study, geometry-ops-audit).

**USER RULINGS (2026-09-07 morning):** eager promotion mode + fix the 23
scenes YES; names KEPT as landed (Tether/Spanner/ColumnSet/balanceChain/
area/Cells/path::Spread/setBakeDensity/deviceGraphite/TypeScale::mono);
fr pure share (not explicitly picked — kept); twoadvanced_v4:
REGULARISE and rebase; shared curve leaf in SigilCore YES; keep rendered
plates beside the manifest YES; mark rota's late moments as a plate YES;
Skia RSXform port patch NO (keep the workaround). Two agents launched.
- Scripts audit (reports/scripts-audit.md; user asked to consolidate):
  not mostly outdated — 11 front doors over 4 mechanisms + ~550 lines of
  module prose; six stale decisions (setup.py discovers only Substance;
  two help defaults say Debug; presets need --force to regenerate;
  check.py scope misses committed work; app_fps empty tolerance table;
  bench --jobs>1 lane). DESIGN (recommended answers taken): scripts/
  sigil.py <verb> over scripts/sigil/ (tree.py, baseline.py); fps→bench,
  coverage→sanitize; regen_flatbuffers/stage_asset/ledger/testtree
  dissolve; extract_sketch_flags → src/sketch; prose → README; plate
  ledger stays a script (file work in Sketchbook). 3,834 → ~1,690 lines,
  19 → 12 mise tasks. Launch after the rulings-2 agent (editing
  plate_ledger.py) lands.
- ✓ Rulings 2 (5abac05f, 0d871bec, 119998c6, 69ec15f8): core::curve::
  Curve (motion::ease aliases it; Ramp::easing and Step::curve take it;
  bit-parity 0 mismatches); plates kept under build/plates_<config>/
  {baseline,cpu,device,promotion}; twoadvanced_v4 on a Grid areas
  picture (mean 1.94 / p99 64 / max 229, masthead and nav widths; a
  non-stretched child sizes from the measured, not declared, height —
  exact rows with stretch is the statement); rota ctx.plate() → PLATE
  verdict, entry deleted.
- ✓ Promotion 2 (e38d01f3, 7a3ed160, f8b2ac3c, 2d5299f0): PromotionPolicy
  {Off, ByCost, Eager}; --promotion opens sessions Eager (Session::
  Promotion seam); CAUSE 1: custom()/picture() leaves drawing through a
  blend mode were baked against transparent black (115 code values) →
  such nodes read the backdrop (48 → 77 of 161 within one code value);
  CAUSE 2: Decoration::blends() declared by Wash/Scanlines/Overlay/
  blended LayeredBrush/PaintProgram. RULINGS: the bar is TWO where a
  bake lands on content (nine scenes at exactly 2; plates tier ceiling
  still 1); 84 remaining scenes are almost all glyph-edge type — next
  probe named in FINDINGS; chaucer needs --timeout-seconds 600 under
  eager; a `plates --binary` flag would help concurrent relinks.
- ✓ Scripts consolidated (5 commits through da30c189): scripts/sigil.py
  <verb> over scripts/sigil/{tree,baseline}; fps a lane of bench,
  coverage of sanitize; four files dissolved; SketchFlags.py under
  src/sketch/cmake; FindSubstance.cmake under substance/cmake (version
  compare bug fixed); check scope = branch since merge base; mise 19 →
  14. Then 73869e4d formatted 478 files the week's passes left.

**MERGE PREP (2026-09-06 midday, user: "full polish run, Fable agents",
"start from a fresh build directory, test end to end"):** the closing
chain's build had failed on a missing `<span>` include in
draw/brush/format/Load.h (fixed c5900811 with the two eva_magi
dangling-reference warnings), so its reload-test failures and the
routes_probe plate move were against a stale Sketchbook — both to be
re-checked on the fresh tree. build/ was moved to build-prev/ (delete
once the fresh tree is verified; plates_Release/ baseline copied over);
`sigil.py setup --config Release` configured in 30 s from the vcpkg
binary cache, then failed: geometry is added before material, and the
Slang shader directories were CACHE INTERNAL variables set by material —
fixed by defining them in material/cmake/Slang.cmake, which every Slang
user includes. Six read-only Fable reviews run over main..HEAD:
compose+skia+scry, sketch framework, sketches, geometry+material+world,
weave+draw, core+io+build; reports land in reports/2026-09-04-polish/
review-*.md. Then: fix lanes, ctest, plates (cpu + device + promotion),
bench/fps baseline retake on an idle machine, hygiene, merge summary.

**REVIEW-ONLY RULING (user, 2026-09-06 midday): "we are burning budget
pretty quickly … treat this round as a review and analyze round and
commit that to findings … whenever our budget frees up again, then we
can start deploying other agents to act on the documents."** State at
4cae883d (pushed): fresh tree verified (Release build 0 errors 0
warnings after c5900811/b5108ce0/bf04e551/bf8427ea; ctest 3000/3000 once
`sigil.py assets` fetched build/assets; cpu plates 160/161 identical,
routes_probe moved by 7a3ed160 and not rebased — filed). build-prev
deleted; build/plate_baseline_Release.sha256 restored to the old
manifest so routes_probe stays flagged. FINDINGS.md = the merge queue
(every blocker/should-fix from the six reviews + verification state +
rewritten standing entries); full reports in apps/spell-circle-canvas/
findings/review-*.md (also memory/reports/2026-09-04-polish/). Blockers:
thumbnail worker on the device + skew guard (sketch framework); Chance
normal() hang on stratified(<2) (core); Realise.cpp coverage overwrite
(world); roundCorners fill type, path::Edge redefinition, Geometry.h
umbrella (geometry). ALL NINE reports landed (0bab094a): +material (4 blockers:
unitRamp one pixel tall, Material.cpp null leaf, two SkSL mask bodies
coverage-in-alpha), +geometry mesh/pop/kit/device (7 blockers: negative
parallelogram, stale device lanes exported, superellipsoid poles,
MeshResidency key ignores prim lane, Geometry.h umbrella, two README
claims), +compose/skia/scry (4 blockers: double CFRelease on refused
Metal wraps ×2, Grid.h flow search hangs on an over-wide child,
Brushes.cpp PaintContext initialisers drop stamps/toRoot/rootSize).
Totals: 22 blockers, ~330 should-fix, ~250 nits. No agent running. Not run: device/promotion tiers, bench/fps
retakes, sanitizers, manual Sketchbook launch. NEXT (when budget frees):
fix lanes per FINDINGS.md section, Opus agents, one library group each;
material review first.

**FIX-PASS RULINGS (user, 2026-09-06 evening; NOT committed to the repo
by request — start from these when the budget resets):**
- Merge bar: EVERYTHING including nits, EXCEPT the two deferrals below.
- Deferred to their own post-merge campaigns: (a) the library
  extractions named in review-sketches.md §3 (sprites+atlas packer, HTML
  auto-table layout, icosahedron+face-up pose, conic, projections,
  tartan, pentagrid, Reeves particles); (b) the big file splits
  (Paint.cpp, Pop.h, main.cpp, SketchbookView.cpp, StackingPainter's
  1380-line paint(), the >680-line test files). Test files: one file per
  subject, one binary per library — split only the over-~700-line ones.
- rota_convocationis: REMOVE the ctx.plate() mark, keep the look, let
  --bench fail, file the emissive stack's cost against the compositor
  (supersedes the earlier "mark late moments as a plate" ruling).
- Plate ledger: add "draw" to KINDS and take the 34 draw baselines.
- Split SigilGeometryMeshPopDevice like render.
- Device mesh painter: implement IBL/metal/roughness parity + a
  conformance case.
- Zip reader → SigilIO archive ByteSource. Hub::probe → generic byte
  probe + registered probe<T>() (image case registered by SigilImage).
- Weave exclusion margin: exact Skia path ops for path/ellipse
  silhouettes; distance field only for coverage silhouettes (plates
  with exclusions move; rebase with cause).
- Kit names: swatchSide, optional Fill for every ink, column on the
  scrollbar.
- Merge lanes required: device tier, promotion tier (reports, does not
  gate until the glyph-edge cause is found), ASan+TSan over the suite,
  bench + app-FPS retake on an idle machine.
- routes_probe: rebase with cause 7a3ed160 named.
- README chapters beside the three long READMEs (material: COLOUR.md,
  PAINT.md; core and motion: a chapter per feature).
- Staffing: Opus, one agent per FINDINGS.md section, blockers first,
  commits by explicit path, each builds only its own targets; one
  closing chain at the end. Standing rules still apply: no per-change
  gates, sketches last, `workaround:` marker only, no history in
  comments.

**FIX PASS STARTED (2026-09-06 evening, budget reset; rulings committed
dc2709f5).** Opus agents, three at a time (two on build/, one on
build-2/ — a second Release tree configured over the shared
vcpkg_installed; delete build-2/ when the pass ends). Wave 1 (running):
compose+skia+scry (build/), geometry mesh/pop/kit/device (build/),
material (build-2/). Wave 2 planned: sketch framework, geometry path
ops (owns Geometry.h umbrella + Edge→Boundary rename), core/io/data/
motion/measure/video/build (owns zip→SigilIO + Hub::probe; weave/draw
agent skips those). Wave 3: world/usd/substance/image, weave/draw,
sketches LAST (kit vocabulary, rota mark removal, draw KINDS in the
ledger, routes_probe rebase). Closing chain after: full build, ctest,
cpu/device/promotion tiers with rebases from the agents' named movers,
ASan+TSan, bench+fps retake on an idle machine, README chapters check.
Agent reports: memory/reports/2026-09-04-polish/fix-<group>.md.
- ✓ Wave 1 geometry mesh/pop (e2f944f1, 1af8ff50): all queue items;
  SigilGeometryMeshPopDevice split (world/diligent fixed; usd_test freed
  of the device); device painter parity (metal split, cosine ambient,
  split-sum reflection from material's Shading module; conformance case
  with tolerances; sky crossfade read at the first panorama — stated in
  Painter.h). FORKS: Device.cpp fprintf kept (reportOnce would add a
  material edge); path::profile::wave DELETED (shapers::wave equals it)
  and two compose files edited for it. SKETCH PASS TODO:
  formation_bands.cpp:134,186 profile::wave → shapers::wave. Movers:
  device tier broadly, superellipsoid under light, negative-skew
  parallelograms. Wave 2 started: geometry path ops (build/).
- ✓ Wave 1 material (e585c2ff … 38a9336c, 6 commits): all 62 items bar
  the deferred source splits; unitRamp via linearUnit; masks rgb@1;
  one Slang noise crossed into SkSL by material::skSLFromSlang (byte-
  identical); terms parity test vs geometry's C++; four test files
  split; COLOUR.md + PAINT.md; the README probe generator moved to
  src/test/docs/ and parameterised (compose should adopt it). MOVERS:
  over_under (masks alone now grey), text_paints, paragraph_paints,
  y2k_chrome (chrome fills spread the whole ramp). Wave 2 core/io/build
  started on build-2 (owns zip→SigilIO, Hub::probe, README chapters
  for core+motion, stray files).
- ✓ Wave 2 geometry path (916b2ef8, 15c8654c): all bar the deferred
  Ops.cpp split; fill type seeded on every rebuilding operator; Cells'
  edge rule → Boundary; Geometry.h lists all 57 public headers;
  PathBench split six ways; 479/479. No sketch edits. MOVERS: even-odd
  sources through rebuilding ops (path_booleans, shapeworks_lab,
  rota_convocationis, formation_bands, onEdges users y2k_chrome/
  flourish/stroke_atlas/bg3_dice_roll/dunhuang_star_chart);
  crossing_rule, sigillum_aemeth (crossing rescale); symmetry users at
  ulp. Note: core/io agent's Docs.cmake broke script-mode includes for
  an hour, fixed b38ae8de. Wave 2 sketch framework started (build/).
- ✓ Wave 2 core/io/build (22 commits incl. b5a7362a e697c469 8077ea2d
  bc634002; the agent spawned seven sub-hands despite the plan): all
  items; normal() terminates; Hub::probe → bytes + probe<T>() via a
  `Probable` ADL seam SigilImage declares; zip → io::ArchiveSource with
  size cap; HubTest/BindTest split; core/motion README chapters; ARC +
  FRAMEWORKS on sigil_library; Docs.cmake into cmake/; strays deleted.
  LEFT: sigil_bench(GPU) still names SigilSkia — needs GPU_LIBRARIES at
  two compose call sites (compose agent / closing pass). SKETCH PASS
  TODO: gif_frames.cpp uses the removed ResourceInfo::Kind. MOVERS:
  pcgUnitNext + Chance seed fixes change drawn numbers (pop scatter
  clouds, PCG path scatter, seven sketches holding a stream); noise::
  hash divisor may move antialiased jitter pixels. Wave 3 world/usd/
  substance/image started (build-2, told: no sub-agents).
- ✓ Wave 1 compose/skia/scry (4888d9c9 e22762f7 0e88d5aa 8c1e21e2
  d0b15282 0959ac01…cecedfab 226ff2d1 ac3cb6a3 c3a0550d 64314560
  05188bc5 b9c58652 d291d664 4990eeda; delegated hands again): all four
  blockers with failing-first cases; cache keys name what they hold;
  README guard catches bare names; Router/RailRouter on core::Erased;
  test files split (kernel test 4191 → ten). compose_test 961/961.
  LEFT: paint() split (deferred); hex/hexColor + colour-vocabulary
  NAMING (user's pick); Ribbon::band→bandRegion declined; four test-gap
  nits. SKETCH PASS TODO: `.reach`→`.bleedPx` on Scatter/Pattern/Art
  (~9 sketches); kit::marquee options struct in src/sketch/kit/
  Ticker.cpp (sketch-framework agent's file!). FORKS: b38ae8de configure
  fix; SigilVideo's call renamed to wrapPlanarImage. MOVERS: coverage
  boundaries inside a bake, threshold(0), one-axis lattices,
  Border{.inset} (astral_tome, thaumonomicon, shipping_forecast,
  cosmati, vertigo_titles), multi-contour span seams, starburstOutline.
  Wave 3 weave/draw started (build/).
- ✓ Wave 3 world/usd/substance/image (384808ab f0df3760 06cdf8d4
  64c3800a 40210b69 9b3298df): all items; coverage as a vector of
  (name, selector); WAR edge from the version a read sees; KTX caps;
  io::readBytes added in Source.h; world 138/138, image 32/32, usd
  25/25, substance 14/14. No movers expected (check glow_trail first).
  FORKS: world-local reportOnce; stamped confirmed by value; render()
  true when nothing to compute. Remaining: sketch framework + weave/
  draw (running), then the sketches pass, then the closing chain.
- ✓ Wave 2 sketch framework: both blockers (per-session set runtime,
  thumbnails on CPU, fill ended before releaseDevice; skew stamp
  captured once, Host::Options::hostStamp); kit ruling applied
  (swatchSide, Fill via Theme::style(Register, Fill), column; spacing
  tokens at today's values; columns() folded into panelGrid);
  ThumbnailQueue Qt-free with nine cases; SketchKitTest → 12 files;
  Host.cpp → BuildDir + SkewGuard; core/Fit.h; sketch_test 190 pass.
  LEFT: device()/painterRuntime() still process-wide (filed);
  Sketchbook NOT linked (SigilSketches broken until the sketch pass) —
  closing pass must launch it once. SKETCH PASS TODO: loot_grid (5),
  volatility_cost (3), vertigo_titles (1) kit renames. No movers.
  Bench helper GPU_LIBRARIES done by me (010f7e64, 1ee99b00).
- ✓ Wave 3 weave/draw (13 commits 1eb63d07…380a22b8): .abr bounds,
  native format carries every Tool scalar at %.9g, hostile-bytes tests,
  exact Skia-path-ops exclusion margin (field only for coverage), three
  InitialLetter defects + seven cases, setMinimumIntervalWidth, PARITY.md
  and draw/brush/README.md, eight files split; 371 weave + 139 draw
  cases. LEFT (user's naming): Selector::Kind::Words merge; Unit vs
  unit::; Knuth-Plass prefix tables stay inline. MOVERS: every scene
  with a path/ellipse exclusion, initials on later blocks/columns,
  kGlyph notches, lineMetrics() under a drop cap. No sketch edits.
- SKETCHES PASS launched (build/, may use build-2 for one helper; ≤2
  helpers): vocabulary first, Sketchbook launch proof, then the queue
  (extractions deferred), rota mark removal + compose entry, "draw" in
  plates KINDS. Closing chain after its report: full build, ctest, cpu
  plates with rebases from all movers lists (material, geometry path,
  compose, core/io, weave, sketches), device + promotion tiers, ASan/
  TSan, bench+fps retake, delete build-2/, Sketchbook manual launch.
  Naming questions parked for the user: compose hex/hexColor + colour
  vocabulary; weave Selector::Kind::Words and Unit vs unit::.
- NAMING RULINGS (user, committed in FINDINGS.md rulings): hexColor
  only (hex deleted, all sketches rewritten); compose colour verbs
  UNIFY onto material's linear-light vocabulary, made performant (no
  conversion when already linear, constexpr for palette constants),
  ramped plates rebased with cause; Selector::Kind::Words → Word (+
  compose TextFx switches); Unit::Word only, unit:: namespace deleted.
  → one follow-up Opus agent AFTER the sketches pass (touches compose,
  weave, material and every sketch spelling hex).
- ✓ SKETCHES PASS (25 commits 78525462…fd4c18d5): build restored
  (21 .reach→.bleedPx, layouts::Scatter→Jittered, MarqueeOptions,
  gif_frames on the probes, kit renames); Sketchbook --frame proven on
  canvas/set/draw; rota mark removed + compose entry filed; "draw" in
  KINDS; determinism fixes; audit dumps → measure::Table/kit::table;
  growths: kit::houseFace, physics::stick, Well::Recess, Meter keyline/
  inset, noise::xorshift64Next, image::embeddedPngs; Meter column
  defect fixed. LEFT: stroke_atlas absolute placement (thesis), hitman
  integrator, deferred extractions. MOVERS (13 + 34 draw baselines):
  formation_bands ui_particles horizontal_flow geo_groups pop_deform
  pop_order bound_lane vagrant_story_target minard_1869
  chaucer_astrolabe black_watch chevreul_circle penrose_paving.
  NAMING FOLLOW-UP launched (hexColor, colour verbs → material,
  Words→Word, Unit only). Closing chain after it.
- ✓ NAMING (b89bbcaa hexColor 1,926 sites; b603fa6e Unit only;
  a62e5bc3 Words→Word; 1e23e368 colour verbs onto material: withAlpha,
  scale(keep alpha), lighten, mixLinear; rgb constexpr; RampSample
  faster). MOVERS: winamp_base (equaliser ramps), lain_navi only if
  ground changes. CLOSING CHAIN RUNNING (build-2 deleted): build →
  ctest → plates cpu --stability 1 (logs close-*.log in scratchpad).
- CLOSING: build 0/0, ctest 3230/3230, cpu 119 identical + 42 moved
  (all attributed, all self-stable; table in reports/closing-cpu-
  plates.md) + 34 draw new. Rebase + device tier + promotion tier
  running as one background chain (close-plates-*.log). Then: FINDINGS
  rewrite (delete done sections, update verification state), ASan,
  TSan, bench+fps retake, final push, user's manual Sketchbook launch.
- CLOSING (cont.): cpu baseline REBASED (195 scenes); device tier
  190/195 within, OVER aero desktop / winamp_base / chevreul_circle /
  nine slice + brushwork_currents GPU CRASH → FINDINGS entry + Opus
  device-tier agent running; promotion 111/195 within (reports only).
  FINDINGS.md rewritten to what is left (075e1153, pushed); the rota
  compose entry the sketch pass had deleted by mistake was restored.
  ASan lane running in build-asan/ (close-asan.log); TSan next, then
  bench+fps retake on an idle machine, then the user's manual
  Sketchbook launch.
- ASan+UBSan lane CLEAN: 3230/3230 (build-asan/ removed by the verb;
  the stale main-xcode entry had to be dropped from the uncommitted
  CMakeUserPresets.json first — setup.py no longer writes it). TSan
  lane running (close-tsan.log). Device-tier agent still running.
- ✓ DEVICE TIER agent (a10deeb4 7b1f42f1 33e2479a + one more): fibre
  stroke composited once (crash fixed, DepositTest), aero desktop
  pow(x,2)→x*x (CPU moves a lot, toward the intent), nine slice named
  DEVICE_DIVERGENT (FORK: an exclusion-by-name list in plates.py —
  user to review), winamp_base+chevreul_circle OPEN: on Graphite a
  later draw loses to an earlier one where they overlap (repro in
  FINDINGS). CPU REBASE NEEDED: brushwork_currents, brush_rain,
  p5_liquid_layers, aero desktop — after TSan.
- TSan lane: 24 reports / 15 failing cases, 36 top frames in oneTBB's
  parallel_for via schedule::detail::overChunks (uninstrumented TBB →
  missing join edge, likely false), four in pop Sweep.cpp:215 + Slang
  host kernels, one boost map, one variant dispatch; MaterialStock
  warms + sketch_reload also failed. Opus TSan agent running (model
  fork/join in SigilCoreSchedule under __has_feature, workaround:
  marker; fix real races; filtered lane then full lane; delete
  build-tsan). Four CPU plates rebased (brushwork_currents, brush_rain,
  p5_liquid_layers, aero desktop). AFTER TSan agent: bench + fps
  retake (idle machine), FINDINGS verification block update, final
  push, user's Sketchbook launch.
- ✓ TSan CLEAN (cd290ca5): all 24 reports were the missing join edge
  through uninstrumented oneTBB; Parallel.cpp states fork/join with
  __tsan_release/acquire and builds with -fno-sanitize=thread under the
  lane (two workaround: lines); full lane 3232/3232 zero warnings.
  build-tsan removed. Bench retake running (close-bench.log); fps lane
  next (takes the screen); then FINDINGS verification block, final
  push, user's Sketchbook launch.
- ✓ CLOSING COMPLETE (2026-09-07 ~02:00): bench baseline retaken
  (212f405d, 957 arms), app-FPS baseline retaken (195 sketches incl.
  draw). Every lane the rulings required has run; FINDINGS.md holds
  the verification state and what is left. Tree clean, all pushed.
  USER'S TURN: manual Sketchbook launch, review of the two forks (nine
  slice DEVICE_DIVERGENT; TSan compensation on Parallel.cpp), then
  merge main themselves. Post-merge campaigns: extractions, file
  splits, Graphite draw-order defect, promotion's glyph-edge cause.
- FPS LANE PROBLEM: first sweep (committed b37ce7e8, WRONG for 37 rows)
  recorded 37 heavy sketches at fps 0.0 with one identical bogus row
  (canvas 1440x1052, work 453.37) — they never presented inside the
  lane's 2.5 s slot in the sweep, though each presents at ~120 fps
  alone (chaucer 4.5 s total). Rerunning the full lane (close-fps-2.
  log) to see whether a warm run presents them; if the same set is
  zero again it is a lane defect (the clock must start at the host's
  first presented frame) → file + fix, recommit the ledger. pop_math
  58.5 fps is a real gate miss to file.
- FPS LANE, second sweep: no zeros but 33 sketches under 60 (matrix_rain
  12, pop_math 7.6, kumiko 16) while each reads ~120 alone right after
  (pop_math 59.1 alone = real miss, filed). Not the startup fill (the
  lane already opens without it); not display sleep. Cause is in-sweep
  only (one process, 195 hosts through the residency). Ledgers of both
  sweeps kept in scratchpad (app_fps_first_sweep.json, _second_);
  bench/app_fps_Release.json reverted to the committed (wrong, 37 zero
  rows) b37ce7e8 version — MUST be recommitted from a sound sweep.
  Opus agent launched on the window lane's measurement.
- PRE-MERGE RULINGS (user, 2026-09-07 ~03:30, committed in FINDINGS):
  nine slice: sketch changes, DEVICE_DIVERGENT list deleted; TSan
  annotations stay; Graphite draw-order defect fixed before merge;
  per-session painter runtime (key table stays); Track::over/
  Annotation::unit rename now, declined compose items dropped; ALL
  standing entries before merge (pop_math + 4 arrange sites; slang
  serial + chaucer ceiling; promotion glyph edges + blend callables;
  rota emissive coalescing); post-merge: extractions then splits; the
  MERGE IS MINE: a merge commit on main once the chain is green with a
  sound FPS lane. Agents held until the FPS-lane agent's sweep is done
  (its measurement needs the machine idle).
- ✓ FPS LANE fixed (d854c06b; ledger 34f6ed79): BenchCadence state
  machine (warm-up from the selection's first presented frame, 30 s
  ceiling → SKIPPED), presentedFrames/resetMetrics, thumbnails out of
  the lane's reach, oneSessionAtATime; sweep 195 presented, no zeros;
  real misses pop_math + kumiko_asanoha (filed).
- PRE-MERGE AGENTS RUNNING (2026-09-07 ~04:00): A build/ (Graphite
  draw order, nine slice sketch + list deleted, per-session painter
  runtime); B build/ (promotion glyph edges, blend callables, rota
  coalescing, Track/Annotation rename, test nits); C build-2 (pop_math,
  kumiko, four arrange sites, slang serial, chaucer ceiling; deletes
  build-2 at the end). After: closing chain (build, ctest, cpu plates
  with named movers rebased, device + promotion tiers, ASan/TSan, bench
  + fps), merge commit on main by me, memory update.
- ✓ PRE-MERGE C (6 commits): pop_math cells take a cloud cooked once
  with Cache::Texture (58→120 fps); kumiko strips cached (bench p99
  125→15 ms); four arrange sites (rota byte-identical; lain_navi,
  dunhuang, blend_options sub-pixel movers); slang diagnostic module
  name cut to its stem + material_test case (slang_portable moves once);
  chaucer NOT fixed: no hot spot, 1326 painted frames to captureAt 22.1
  s — entry rewritten as a measurement; asked agent A to make the sweep
  skip painting discarded frames only if byte-identical. Track::over →
  Track::unit done in 8 sketches. build-2 removed. MOVERS from C:
  pop_math, kumiko_asanoha, lain_navi, dunhuang_star_chart,
  blend_options, slang_portable.
- ✓ PRE-MERGE A (4 commits): Graphite draw order = MoltenVK dropping
  the depth attachment on a render-pass restart for Skia's dst-read
  barrier (Vulkan only; Metal never); skia::PaintOrderCanvas closes the
  recording after any draw whose blend the hardware cannot express
  (winamp 20.58→0.27, chevreul 7.81→2.76; test in geometry_test on the
  Vulkan context); nine slice via skia::draw::drawLattice, list gone
  (mover 19b35386→d7e7accf); per-session painter runtime (sketch::
  device() still process-wide, set-only); sweep paints discarded frames
  onto SkNoDrawCanvas (byte-identical over 18 temporal scenes; chaucer
  259 s → 3.6 s; entry deleted). LEFT: a Vulkan feature under-promise to
  Skia / upstream MoltenVK patch (not before merge). MOVERS: nine slice.
- ✓ PRE-MERGE B: glyph edges = text leaf's paint bounds cut ink outside
  the line band (efd92cff; promotion 111→120/195 within, remaining head
  flourish/beethoven/eva_magi/dunhuang is a SECOND cause, filed);
  additive stroke pass baked against black fixed (41c8a38d); Silhouette/
  Material declined (they reach the canvas only via the node's blend);
  rota measured not changed (118.6 fps in the window; bench fails on
  raster: additive disc blits + a static-glow layer; bench arm
  7dcbb756; entry rewritten 28d5450c); Track::unit (3feea525); four
  test gaps (9ce2558d). B REBASED five plates itself (flourish,
  crt_bloom, persona menu, thunder_fulu, sigillum_aemeth).
- FINAL CHAIN part 1 running (final-build/ctest/plates-cpu.log). Then:
  rebase movers (C: pop_math kumiko lain_navi dunhuang blend_options
  slang_portable; A: nine slice), part 2 = device, promotion, ASan,
  TSan, bench, fps; then merge commit on main.
- FINAL CHAIN part 1 GREEN (build 0/0, ctest 3247/3247, cpu 188
  identical + the 7 named movers). Part 2 running (final-rebase/
  device/promotion/asan/tsan/bench/fps.log; ~5 h with TSan). After:
  FINDINGS.md → drop the executed pre-merge rulings, fill the
  verification block; commit; merge commit on main (user's ruling: I
  merge directly); push main; memory closing note.
- FINAL CHAIN part 2: rebase ok; ASan 3247/3247; TSan 3247/3247 zero
  reports; promotion 121/195 within; DEVICE TIER REGRESSED — 11 chrome/
  type scenes far over (chrome_type mean 45, loot grid 41, y2k chrome
  43, lain_navi, slitscan, vertigo, twoadvanced v3/v4, chaucer, persona,
  thaumonomicon) → Opus regression agent running (suspects: A's
  PaintOrderCanvas / NoDraw sweep; B's text paint bounds). FPS lane
  read 34 under 60 again: cause = corespotlightd at 53% CPU indexing
  the churned build trees (load avg 4 on an "idle" machine); lone runs
  fine. Both hot ledgers set aside in scratchpad (app_fps_final_hot,
  bench_final_hot), working tree reverted. Fps log also shows a libvpx
  stderr line parsed as "FAILED" (lane parser nit). TODO after agent +
  Spotlight quiet: rerun bench + fps, commit ledgers, FINDINGS, merge.
- ✓ DEVICE REGRESSION fixed (9307ce99): Vulkan Graphite internal
  multisampling cannot reload the target after a pass fence, so a
  fenced pass resolved over earlier work; GraphiteContextVulkan sets
  fInternalMultisampleCount = k1 (workaround:), Metal untouched; test
  AdoptedGraphite.AFencedPassKeepsWhatThePassBeforeItDrew; full device
  tier 195/195 WITHIN. Spotlight quiet; bench + fps retakes running
  (final-bench-2.log, final-fps-2.log). Then FINDINGS final block,
  commit, merge to main, push.
- WINDOW REGRESSION (not the lane, not Spotlight): the fps sweep on an
  idle machine reads 27 sketches under 60 with per-frame work up 5-10×
  vs the clean sweep at 34f6ed79 (matrix_rain 5.5→57.8 ms, pop_
  billboards 10.9→74 ms), while each is fine ALONE → something
  accumulates across sessions in one process since 34f6ed79. Suspects:
  bcaf1380 per-session mesh painter runtime (set kinds over-
  represented), f9458a94 PaintOrderCanvas in the live path, 8d8cbd63.
  Opus agent launched to bisect + fix. Ledgers of every sweep kept in
  scratchpad (app_fps_lane_fixed = the clean one; _alone_sweep = now).
  bench baseline committed 6193cf40. Then: fps rerun, commit, FINDINGS
  final block, merge.
- ✓ FPS "regression" = LOCKED SCREEN (macOS throttles an invisible
  window's GPU ~6× after ~29 s); nothing accumulates. Lane now refuses
  a locked screen (85a0c04b); per-sketch verification at HEAD: nothing
  under 60. Ledger left at 34f6ed79's sweep; pop_math + kumiko rows
  stale → one `bench --lane fps --rebase` at an UNLOCKED screen owed.
- ✓✓ MERGED TO MAIN: 134b90b6 (merge --no-ff, message in scratchpad/
  merge-message.txt), pushed. Checkout now on main. FINDINGS.md (b56e07e3)
  holds: verification state, the two deferred campaigns (extractions
  first, then splits), promotion's second cause (74 scenes, head:
  flourish/beethoven/eva_magi/dunhuang), rota's raster cost. Post-
  merge: fps rebase at unlocked screen; extractions campaign; splits.
- POST-MERGE RULINGS (user, on main): promotion head researched now
  (one agent, pins); volatility_cost MADE TO AGREE (no exclusion); rota:
  library question (static layer effect at the blit for settled nodes),
  look kept; fps retake NOW at the unlocked screen (main-fps.log
  running) → agents launch after it lands (measurement needs idle).
- ✓ FPS ledger retaken at the unlocked screen and committed on main:
  195 rows, none under 60 (dunhuang stood down in the sweep, merged
  alone at 119). Two post-merge compose agents launched on main:
  promotion head + volatility_cost agreement; rota static layer effect
  at the blit. After them: closing checks (build, compose_test,
  promotion tier, cpu plates for movers), commit, push main.
- ✓ POST-MERGE static effect (e6e8cab5 on main): a settled Texture
  node's static effect is run over its bake as one image draw (filter-
  at-blit refused: Skia's filter cache breaks under a turn, 12.4 vs
  1.0 ms); identity 0 code values; re-bake 20.8→10.9 ms; rota --bench
  passes at its moment, still fails at the lit crest (ring re-bakes
  every frame; the halo's drop shadow ~72 ms/re-bake is the cost; the
  additive run ~15% = author's look). One accident: a baseline copy let
  the other agent's commit revert it; re-applied. eva_magi_defense/
  deliberation moved from the promotion agent's device-bake-margin fix
  (1f9d6a4c) — rebase with cause at the close.
- ✓ POST-MERGE promotion (1f9d6a4c device bakes carry a margin —
  Skia's clipped-route choice off the control hull; 167ed942 a
  promotion bake drops the stale recording; 35ea90cc volatility_cost +
  tile map read a composer the sheet owns, no exclusion): full tier
  126/195 within (20 movers at exactly 2 = the allowed second value;
  the tier's ceiling of 1 is plates.py's call). Head left: dunhuang,
  eva_magi_interior, spacejam, lain_navi, minard — all whole-subtree
  bakes; two are the clip the bake carries (dropping whole marks), next
  probe getDeviceClipBounds under an open saveLayer / clipContent;
  lain_navi loses a glow's reach. MOVERS: volatility_cost (929fbbff→
  0f3a52fa), eva_magi_defense, eva_magi_deliberation. CLOSING CHECK on
  main running (main-build/ctest/plates.log); then rebase the named
  movers, verify FINDINGS, push.
- ✓ CLOSED ON MAIN: build 0/0, ctest 3252/3252, cpu six movers rebased
  (volatility_cost + five bake-margin sub-4-value moves), promotion
  126/195, device 195/195, fps ledger at the gate. FINDINGS.md holds:
  the two deferred campaigns (extractions first, then splits), the
  promotion head (five scenes: whole-subtree bake clip dropping marks —
  next probe getDeviceClipBounds under an open saveLayer; lain_navi's
  glow reach), rota's raster crest (the halo it re-bakes; look is the
  user's). Tree clean, everything pushed. NEXT SESSION: the extractions
  campaign.
- RULINGS (user, 2026-09-07): promotion head — one more research agent
  (named probe); tier ceiling = 2 where the bake lands on content (as
  the contract says); rota entry DELETED (look is the user's);
  EXTRACTIONS: one Opus agent per seam, sequenced — geometry (solids+
  pose, conic+silhouettes) → projections → lattice (pentagrid+joinery)
  → tartan (material) → particles (motion) → sprites+atlas (compose
  kit) → HTML table (compose layouts) → Motif bevels (chrome). Launched:
  promotion agent (compose) + geometry seam 1 concurrently (disjoint
  libraries); compose seams after the promotion agent.
- ✓ EXTRACTIONS seam 1 geometry (8c0f5211 c22db393 d7fb42a9):
  mesh::platonic over a corner table + mesh/Faces.h faceUp; path/
  Conic.h; silhouette props (Circle::uniform, ring, Arrow::headSpan,
  chevron); ksp_mapview −109 lines byte-identical; bg3_dice_roll −55
  lines, PLATE MOVER (named face pose; rebase with cause at the close).
  Left for the material seam: ksp navball SkSL + bright pass (in
  FINDINGS). Seam 2 (projections: chaucer + dunhuang) launched;
  promotion-head agent still running. Remaining seams in order: lattice
  (pentagrid + kumiko joinery), tartan + navball (material), particles
  (motion), sprites+atlas (compose kit), HTML table (compose layouts),
  Motif bevels (chrome) — the compose ones after the promotion agent.
- ✓ PROMOTION research 2 (e7ab6738 3ca5a801 a909d6f3 7fca8a9a): bakes
  stamped with their clip and remade when it differs (minard 163→31,
  dunhuang 216→38, chaucer 108→9); text paints declare backdrop reads
  (lain_navi 176→6); --compare reports clear/content and plates.py
  judges clear≤1 content≤2; FULL TIER 146/195 within, all 49 movers
  over content. Remainder: spacejam's view transform + eva's bloom gate
  (scene nonlinearity, not the promoter); a sub-pixel graze (minard,
  dunhuang) — next probe: rasterisation route layer vs opaque surface
  in plain Skia. No CPU plate moved. Seam 6 (sprites+atlas, compose
  kit) launched beside seam 2.
- ✓ EXTRACTIONS seam 2 projections (82553225 + 3): path/Projection.h
  (Spherical, Projection with five schemes as a field, circleOf,
  Rotation zyz); chaucer 17 closed forms gone (PLATE MOVER: hairline
  ring one px over, max 169); dunhuang precession → Rotation::zyz
  (within 1). MOVERS to rebase at the campaign close: bg3_dice_roll,
  chaucer_astrolabe. Seam 3 lattice (pentagrid multigrid + strips
  joinery) launched; sprites seam still running (Shelf.cpp in flight).
- ✓ EXTRACTIONS sprites seam (04185af1 1d1c9732 14c7e52d 306b099b
  9cdae250): core/Shelf.h shelve(); kit/Sprites.h PixelInk/Sprite/
  pixelMap/SpriteSheet/indexImage; cde_motif −72, thaumonomicon +2,
  xcom 0, all byte-identical, no movers. HTML table seam (spacejam)
  launched beside the lattice seam. Remaining: tartan + navball
  (material) after lattice; particles (motion); Motif bevels (chrome)
  after the table. Then the campaign close: cpu sweep, rebase movers
  (bg3_dice_roll, chaucer_astrolabe + whatever the seams name), build/
  ctest, FINDINGS, push.
- ✓ EXTRACTIONS table seam (b83cf48a c8be5136): compose::Table
  (core/Table.h) already carried spacejam (−126 earlier); the pass
  completed the auto rule's tight-room half (min/max widths,
  declaredWidths, fit), five cases vs Chrome's numbers; byte-identical.
  Bevels seam (Chrome.h Bevel + era tokens; cde_motif, twoadvanced_v4,
  winamp_base, fallout2) launched beside the lattice seam. Remaining:
  tartan + navball (material), particles (motion). New bench row
  BM_Layout_Table_Resolve not yet in the baseline — rebase bench at
  the campaign close.
- ✓ EXTRACTIONS lattice seam (627d4685 … 5d7ca7e3): path/Multigrid.cpp
  (multigrid + multigridRing: 5 Penrose, 4 Ammann–Beenker, 3
  rhombille), path/Strips.cpp (Strip, stripOutlines, strips,
  stripLaps); penrose −46, kumiko −9, both byte-identical; 531/531.
  Material seam (tartan weave generator + navball sphere/bright pass)
  launched beside the bevels seam. Remaining: particles (motion), then
  the campaign close.
- ✓ EXTRACTIONS bevels seam (7 commits, clause 544f038f): styles::
  BevelCorner/Stipple (bits)/dither in brush/PixelStyles.h; kit::Bevel +
  BevelInner + era token sets (motif, motifEtched, flash, skin, plate)
  via ambientBevel(); cde_motif −106, all four byte-identical; 1006/
  1006. LEFT: winamp's doubled button edge (wants an edge mask on the
  pair); CDE pinStripeTile stays. Particles seam (motion) launched
  beside the material seam — the last two. Then the campaign close.
- ✓ EXTRACTIONS material seam (6 commits): pattern/Weave.h (one woven-
  cloth generator: tartan/gingham/houndstooth = setts+weaves), kit/
  Globe.h + Globe.sksl (orthographic sphere), Effect::brightPass;
  black_watch −37 byte-identical; ksp_mapview −98, 2 px mover (agent
  rebased it narrowly). Left: no Slang twin for the globe (atan2 not in
  skSLFromSlang's table). Particles seam still running — the last.
- ✓ EXTRACTIONS particles seam (2edb057d 6741ee6b d0b23815): physics/
  Particles.h (Particles, Emitter, Roughly, Attribute lanes); motion
  147/147; genesis_fire +53 lines (mechanism out, by-name plumbing in),
  18 px mover (FMA in the library TU) → rebase. FOR THE USER: Verlet::
  step clears the force lane Points.h says a caller may pre-load
  (comment/code defect, unfiled). ALL EIGHT SEAMS DONE. CAMPAIGN CLOSE
  running (campaign-build/ctest/plates.log); then rebase movers
  (bg3_dice_roll, chaucer, genesis_fire), bench --rebase (new arms:
  table, particles, tilings, strips, weave, globe, chrome, sprites),
  FINDINGS (extractions bullet gone; splits campaign remains), push.
- CAMPAIGN CLOSE: build 0/0, ctest 3370/3370, cpu 190 identical + 5
  movers (bg3, cde_motif mitre corner, chaucer, dunhuang, genesis_fire)
  all self-stable → rebasing; bench --rebase running for the new arms;
  FINDINGS rewritten (verification refreshed; rulings section dropped;
  only the splits campaign deferred + the promotion entry remain).
  Commit + push after the bench lands.
- ✓ EXTRACTIONS CAMPAIGN CLOSED on main (eb088c6c). RULINGS (user):
  Verlet force lane = caller pre-loads, step accumulates then clears;
  SPLITS NOW, one agent per library sequenced (material → geometry →
  sketch/book → compose; compose after the promotion probe); promotion:
  last probe on the graze (plain-Skia route) + spacejam/eva declare
  nonlinearity; unused growths KEPT. Launched: promotion probe (compose)
  + material splits. Next: geometry splits + Verlet fix (motion), then
  book splits, then compose splits; close with build/ctest/cpu sweep.
- ✓ SPLITS material (b14fa4cb 3cf97f7d 1265e9eb 22a3bfbc): Paint.h →
  3, Paint.cpp → 7 + PaintInternal.h, Effect.cpp → 4 + EffectInternal.h;
  listing identical, nm additions only. Geometry splits + Verlet fix
  launched beside the promotion probe agent. Next: book splits (main.
  cpp, SketchbookView.cpp, Main.qml), then compose splits after the
  promotion agent; close: build/ctest/cpu sweep byte-identical.
- ✓ PROMOTION 3 (3a048f81 5cdc8c96 b1e5534d 95d6976d fddedb7b): routes
  agree; the graze = float rounding of the integer device offset (not
  removable at the bake; README states it); CanvasSpec::nonlinearPicture
  declaration (spacejam + three eva_magi); tier 147/195. LEFT: five
  un-ablated heads (sigillum_aemeth 122, coverage_boundary 118, kumiko
  89, paragraph_sheet 83, material_child 66); a third contract clause
  or origin-anchored allocation for the graze = user's call. Compose
  splits launched beside geometry splits. Then book splits, then close.
- ✓ SPLITS geometry (6 commits): Pop.h → Ops/Runtime/Sinks/Builder.h +
  umbrella; Cook.cpp → Cook/Lanes/Neighbourhood + CookInternal.h;
  Geo.cpp → Geo/GeoLanes; path/Ops.cpp → Ops/Corners/Distorts; 531/531
  identical listing. Verlet: step accumulates onto the lane, clears
  after; motion 148/148; genesis_fire byte-identical (it integrates by
  hand, not via Verlet::step). Book splits launched beside compose
  splits — the last two. Close after: build, ctest, cpu sweep
  byte-identical, FINDINGS, push.
- ✓ SPLITS book (10 commits 40c80127…015cea55): main.cpp 1432→468
  (Arguments, Startup, FrameLane, WindowBench, ThumbnailWarm,
  VideoLane, SweepLane), SketchbookView 930→193 (+ SketchbookRenderer,
  Keys), Main.qml 850→534 (+ Browser.qml); listing identical; app
  opens (182 fps hello). Only the compose splits remain; then close.
- ✓ SPLITS compose (11 commits): paint() → StackingPainter (walk +
  dispatch) + PromotionTier/SplitBake/GroupBake/TextureBake/PictureTier
  /PaintContent over PaintPass.h; Reconcile/Composer/Volatility/Layout/
  Derive split by subject; Element.h stays (one class); six scenes
  byte-identical four ways; 1007/1007. Deferred section DELETED — the
  review's queue is closed but for the promotion entry. NOTE: three
  git stashes exist in the checkout (an agent's stash pop mishap,
  recovered; stashes {1},{2} predate it) — leave them to the user.
  SPLITS CLOSE running (splits-build/ctest/plates.log) → FINDINGS
  final verification, commit, push.
- ✓✓ SPLITS CLOSED on main: build 0 compiler warnings (one ninja log
  recovery line only), ctest 3372/3372, cpu 195/195 byte-identical.
  FINDINGS.md now holds ONLY the promotion entry (147/195; five un-
  ablated heads; the graze's third-clause-or-origin-anchor decision is
  the user's). Everything pushed. Stashes {0..2} left for the user.
- RULINGS (user): graze → THIRD CONTRACT CLAUSE (one float step of the
  device coordinate where a curve grazes the grid); five heads → one
  more research agent; stashes LEFT for the user. Promotion agent 4
  launched (compose + plates.py). After it: FINDINGS final, push. Then
  the session's work is complete; NEXT big items are the user's call.
- ✓ PROMOTION 4 (5 commits): third clause in the README; --compare
  reports graze (edge-confined differences) beside clear/content, bar
  40 measured off minard/dunhuang; coverage_boundary retraces at a new
  scale (118→4, CPU rebased); sigillum's declared shape joins the bake
  (122→25); material_child declares nonlinearity; TIER 183/195. LEFT:
  kumiko 89 + paragraph_sheet 83 (graze-shaped, over the bar); ten
  movers over content (black_watch 65 …); USER DECISION: recordBounds
  (group-opacity/effect/lifted-filter layers) does not hold a node's
  declared shape — joining it moves kumiko by 132 and sigillum by 107.
  Everything pushed; tree clean. Session's queue otherwise empty.
- RULINGS (user, 2026-09-08): recordBounds JOINS the declared shape
  (kumiko + sigillum rebased with cause; agent launched); promotion
  research STOPS at 183/195 (entry stays as the measurement). After
  the agent: final FINDINGS, push; the session's queue is then empty.
- ✓ recordBounds join (2d6dc3cf): declaredShapeBounds joins
  ownPaintBounds (one sizing rule); pin; EIGHT movers (same cause) —
  two rebased by the agent, six by me (eva_magi_defense, lain_navi,
  thunder_fulu, thaumonomicon, rota, ksp_mapview) per ruling.
  COVERAGE TRACE ruling: join it too, movers named, user rules before
  rebase → agent launched. Promotion research stopped at 183/195.
- ✓ COVERAGE TRACE joins ownPaintBounds (a9cf853b 72eb65a7; two
  pins; 1012/1012); the one mover coverage_boundary shown to the user
  and REBASED per ruling. FINDINGS.md now: verification state, rulings
  (promotion research stopped; stashes are the user's), the promotion
  entry (183/195, twelve remaining with probes). Tree clean, all
  pushed. THE SESSION'S QUEUE IS EMPTY.
- 2026-09-09 "Continue": hygiene pass from the reports' left items. Two
  agents on main: (A) sigil_doc_probes helper in Sigil.cmake, compose
  adopts the shared probe script, every library README gets a probe and
  its drift fixed, CLAUDE.md sentence updated; (B) multigrid singular
  offsets guarded + cases; Combine cache-key test. PathBench already
  split (the split-geometry note was stale); kernel test already split.
  Remaining non-ruling leftovers after these: winamp doubled button
  edge (edge mask on the bevel pair), Emitter per-particle mass, a
  neighbour index for flocks, percentage table widths — features, not
  defects.
- ✓ two defects (fd2d69d8 multigrid singular sets refused, rule
  corrected: sum decides only for three families; e187655c Combine
  cache test). Docs-probe helper committed (38ae6952: sigil_doc_probes;
  the in-flight state broke configure for ~15 min — user hit it);
  tree configures again; the agent is adding the per-library probes.
- ✓ DOCS PROBES done (38ae6952 … df379b6b): sigil_doc_probes helper, 19
  libraries, four generator defects fixed, geometry README drift fixed.
  Hygiene close: build clean (two nodiscard warnings in RampTest fixed
  a3a11db3), ctest 3395/3395, cpu 193 identical + the two twoadvanced
  scenes SKIPPED because macOS purged the IO hub's network cache under
  the temp dir (sigilio-net-cache); a live --frame render re-fetches
  and they read identical. NOTE for later: a network cache under the
  temp dir is purged by the OS after days — a finding if it recurs.
- RULINGS (user, 2026-09-09): net cache → platform cache location; ALL
  FIVE growths now (neighbour index, per-particle mass, percentage
  table widths, winamp edge mask, globe Slang twin via atan2); then
  CLOSE the session (record, launch nothing more). Agents: io+material
  (cache, atan2/globe), motion (index, mass), then compose (table
  widths, edge mask) after one frees; final close: build/ctest/cpu
  sweep, FINDINGS, push.
- ✓ io cache → platform location (a93ba182: ~/Library/Caches/SigilIO/
  network; two scenes warmed, identical); atan2 in skSLFromSlang, globe
  written once in Slang (1b1ec957). Compose growths agent launched
  (table Dim percentages, bevel edge mask); motion agent still running.
  Then final close + session close.
- ✓ motion growths (e1f45bae Neighbourhood grid + Flock over it, motion
  grows its own — geometry path publishes Skia; 1bcc54bb Roughly mass).
  genesis_fire byte-identical (it has no flock). Bench ledger needs a
  rebase at the close (FlockStep fixture changed; new arms). Only the
  compose growths agent remains.
- ✓ compose growths (74a86ad6 Table Dim percentages; 533df62c BevelPair
  edges/ends mask; ec2ec63c). spacejam byte-identical (no percentages
  in the live page). winamp_base MOVES (6111 px, darker face edge): the
  old onEdges(Align::Inner) on a sliced outline painted NOTHING —
  filed as an entry: 17 more sites in fallout2/twoadvanced ×3 stand
  unmeasured (user's call). Growth close running (growth-build/ctest/
  plates.log + growth-bench.log); then rebase winamp_base with cause,
  commit bench ledger + FINDINGS, push, CLOSE THE SESSION.
- ✓✓ SESSION CLOSED (2026-09-09): growth close green (build 0/0, ctest
  3415/3415, cpu 195 identical after winamp rebase; five network scenes
  warmed into ~/Library/Caches/SigilIO/network; bench rebased).
  FINDINGS.md holds: verification state, two rulings (promotion
  research paused; stashes are the user's), the promotion entry
  (183/195), and the onEdges(Align::Inner)-on-a-sliced-outline entry
  (17 sites in fallout2/twoadvanced ×3 stand unmeasured — user's call).
  Tree clean, all pushed. Nothing running.
- RULINGS (user, 2026-09-09 late): sliced-edge stroke FIXED in the
  library, 17 sites swept + rebased with cause (agent launched); the
  three stashes DROPPED; promotion stays paused; then CLOSE FOR GOOD.
- ✓✓✓ CLOSED FOR GOOD (2026-09-09): sliced inner-aligned stroke paints
  (4d7f9270; PaintContext::silhouette), 17 sites in four sketches
  rebased with cause; final close build 0/0, ctest 3418/3418, cpu
  195/195 identical. FINDINGS.md holds: verification state; rulings
  (promotion paused); the promotion entry (183/195, twelve remaining
  with probes); ONE new entry — a span-revealed outline drops an
  aligned stroke the same way (15 sketches spell span + alignment; a
  sweep of its own; user's call). Stashes dropped. Tree clean, all
  pushed, nothing running. NEXT SESSION: user's call — the span-
  revealed entry, the promotion twelve, or new work.
- REOPENED (user, 2026-09-09 "Continue"): span-revealed outlines fixed
  like the slice (silhouette carried), fifteen sketches swept +
  rebased with cause; promotion research RESUMES on the ten content
  movers (black_watch 65 head). Two compose agents launched (brush/
  span pass + sketches; core cache/bake + tier). Then final close.
- CLOSE-OUT of findings/ (user, 2026-09-09): three read-only agents
  reconcile the nine review reports against HEAD (DONE / FILED /
  DECLINED / OPEN) → closeout-*.md in memory/reports. Then: file OPEN
  items into FINDINGS.md, prompt the user on DECLINED ones, delete
  findings/ (copies stay in memory/reports). Two compose fix agents
  still running (span reveal; promotion ten).
- ✓ close-out geometry/world (closeout-geometry-world.md): 132 of 134
  DONE, 2 DECLINED (Sampled lerp is Blend.cpp's interpolator, untested
  by name; Device.cpp fprintf — design call: a core-owned reportOnce),
  1 OPEN fixed by me (df28184f: Geometry.h lists Faces/Conic/Projection
  + the four pop headers; Umbrella.ListsEveryPublicHeader walks the
  tree). Waiting: closeout-compose-sketch, closeout-material-weave-
  core; span-reveal fix; promotion ten.
- ✓ close-out material/weave/core (closeout-material-weave-core.md):
  224 DONE, 1 FILED, 5 DECLINED (Quilez attribution; (void)fontContext;
  Procreate lowered(); KnuthPlass unsplit; Env.h Provide report), 3
  OPEN: Effect.h assert file name (fixed a936ce02), video Decode.cpp
  736 + SCKEngine.mm 669 unsplit (splits agent launched). Waiting:
  closeout-compose-sketch; span reveal; promotion ten; video/mac splits.
- 2026-09-10: video/mac splits (f6729aa1 c28846e8); span reveal fixed
  (c2123ac7: gateSilhouette; one site, vertigo mid-reveal; new entry:
  bevel under a span gate); PROMOTION 191/195 (bakes on the canvas
  origin grid shared per depth; skirt of a blurred child; no bake
  inside a bake; black_watch/material_child undeclared; six CPU plates
  rebased; new entry: graze bar rests on one scene). Close-out
  compose/sketch: 255 DONE, 12 DECLINED, 13 OPEN. RULINGS: declines
  accepted bar three (pan predicate, Ribbon/turnedArea, KnuthPlass);
  open items done now; findings/ deleted after. Two agents launched.
- ✓ sketch/weave close-out fixes (d57292f1 33b9fd9a f729fc92 68e130df
  aeb043d2): chevreul onto material Lab; brassRamp → kit::lattenTone;
  crtOverlay grew beam/beat/grain (lain_navi 10 px rebased); KnuthPlass
  split MEASURED (caller-owned tables 9–11% faster; the inlining claim
  was wrong); world_hud onto kit well relief (+5 lines — the one item
  arguably to reverse). LEFT (user): lain_navi plateEffect stays in the
  sketch; chevreul lerpLinear; weave bench ledger ~10% conservative;
  chaucer's plate moved by the compose/geometry commits (not rebased).
  Compose close-out agent still running.
- ✓ compose close-out fixes (11 commits 517c25cf…8a6c7f33: TYPOGRAPHY
  names, one channel, radians, Anchor variant, SpriteBatch, four
  splits, three knob cases, bevel under span, routers::Stamp,
  Paint::boundOffsetOnly, sweptRegion in geometry + signedArea).
  CLOSE-OUT CHAIN: build 0/0, ctest 3438/3438, cpu 194 + chaucer (94
  graze px from the radians spelling) rebased. findings/ DELETED from
  the repo (copies + closeout ledgers in memory/reports). FINDINGS.md:
  verification, one ruling pending (lain_navi plate preset), promotion
  191/195, graze-bar entry. World_hud came out +5 lines (reversal is
  the user's call). Tree clean, all pushed, nothing running.
- ✓✓✓ RECORD CLOSED (2026-09-10): lain_navi plate stays in the sketch;
  world_hud kept. FINDINGS.md = verification state + promotion entry
  (191/195, four scenes over content by 1–4: lain_navi, winamp_base,
  ksp_mapview, fallout2 — one shape, one probe named) + the graze-bar
  entry. Tree clean, all pushed, nothing running. Anything next is the
  user's call.
- 2026-09-10 "continue until FINDINGS is clear, recommended path at
  every fork": one Opus agent on the two entries (composite-count probe
  for the four content movers → fix or a fourth clause measured;
  minard's 31 explained → bar derived from the rasteriser's quantum,
  no scene). After it: close chain, FINDINGS final (empty → delete the
  file per CLAUDE.md), push.
- ✓✓✓✓ FINDINGS CLEAR (2026-09-10, bbaaa550 0988b6e4 12f8e1fc
  9e4d4897): composite-count plane (Composer::setCompositeCounting,
  Sketchbook --composites; --compare reports `composited`); a recording
  holds a window of host scales (lain_navi CRT overlay was blitted at
  half res in the REFERENCE); every device bake stamps its matrix
  (minard's stamps); second clause priced per composite (one raster =
  exactly one code value); graze bar = rasteriser's quantum (64), no
  scene. PROMOTION 195/195. Five CPU plates rebased. FINDINGS.md
  DELETED per CLAUDE.md. Final close: see below.
  Final close on main 9e4d4897: build 0/0, ctest 3442/3442, cpu
  195/195 byte-identical, promotion 195/195, no FINDINGS.md, no
  findings/. Tree clean, all pushed, nothing running. DONE.
