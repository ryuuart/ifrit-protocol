---
name: overnight-queue-2026-09-06
description: "Overnight 2026-09-06→07 Opus run — finish queued decisions, then widen the libraries for generative/creative coding (distributions, statistics, data in, noise, geometry algorithms) and layout (CSS-informed: drop caps, alpha-shape exclusions, grid areas, composition layouts); morning-review record"
metadata: 
  node_type: memory
  type: project
  originSessionId: 1e72944e-6cad-4df9-a4a6-e0b4d5162196
  modified: 2026-09-06T07:54:01.984Z
---

User (2026-09-06 night, going to sleep): "continue your extraction,
framework building, computation logic extracted and expand any missing
common holes that are generally required to build creative expressions,
creative algorithms, distribution, statistics, data stuff … when people
do generative art or creative coding. … input data and positions are
pre-baked and hard coded in … our layout capabilities could use some
improvement to create composition layouts. … study modern CSS … drop
caps were solved in CSS using floats … flow layouts can take in images
and compare their alpha channels + some degree of tolerance to allow
words in and out."

Rules as before: Opus agents; two builders per tree; commit by path with
the session trailers; plates byte-identical or declared movers with the
cause; sketches last; reports to <scratchpad>/reports and copied to
memory/reports/2026-09-04-polish/; every fork taken goes into
[[morning-review-2026-09-07]] (create it).

**Phase 0 (queued, in order):** adoption (running) + rota (running) →
Slang bump ALONE (registry port 2026.17, delete Spirv.cpp post-pass when
parity tests agree, Debug targets mapping) → two agents: (weave
PositionedRun borrowed pointer + material lower-res bloom halo as
declared movers) and (compose kit comparable RailRouter + sketch host
headless promotion lane + daemon_console OCIO grade).

**Phase 1 audits (read-only, parallel with builders):**
- creative-coding coverage: per library what exists (core noise/hash,
  geometry arrange/path/lattice/CellIndex, measure lineFit/stats, motion
  ease/Spread, material sdf/field/pattern/ocio/OKLab/Palette, draw
  fields/brush, compose instances/kit layouts, io decoders) vs what
  generative work needs: random distributions (uniform/gaussian/poisson-
  disc/blue noise/halton/sobol/weighted), noise (value/perlin/simplex/
  fbm/curl/worley/domain warp), statistics (histogram, running moments,
  quantiles, KDE, regression), scales (d3-style linear/log/pow/ordinal/
  band/time + colormaps), interpolation (bezier/spline/smoothstep), data
  in (CSV/JSON/table decoders on the hub, normalisation, binning),
  algorithms (voronoi/delaunay, hull, packing, flow fields, L-systems,
  cellular automata, marching squares, tilings, symmetry, boids,
  quadtree/spatial hash, physics steppers); catalogue what the studies
  hand-roll (extraction-audit's "not extractions" list: astronomy,
  isometric, CA, slit-scan, tilings — as creative primitives they ARE
  holes); placements per CLAUDE.md seams; ranked list.
- CSS layout study: WebFetch the specs/MDN for initial-letter,
  shape-outside/shape-image-threshold/shape-margin, float, grid-template-
  areas, multi-column, anchor positioning, text-wrap balance/pretty,
  line-clamp, writing-mode, container queries, aspect-ratio/gap/place-*;
  map each onto weave (exclusions seam, Balance, hyphenation, drop caps),
  compose (Yoga flexbox, Anchor, kit layouts/panelGrid), the sketch kit;
  design: (a) drop caps in weave; (b) image-alpha exclusions with
  threshold + margin; (c) grid template areas + composition layout verbs;
  (d) data-driven placement (scales + arrange + areas) replacing hard-
  coded positions; report with recommended designs and the sketches
  that would adopt each.

**Phase 2 implementation (by library, two builders):** weave (drop caps,
alpha exclusions), compose kit (grid areas, composition verbs), core/
geometry/measure (distributions, statistics, scales, noise, algorithms),
io (table decoders), material (colormaps) — tests, READMEs, one coverage
sketch per feature (sketches last), then 3–5 studies rewritten to read
data from files and place by layout.

**Record of forks taken:** append below.

**Phase 3 (user, 2026-09-06 night): SigilGeometry.** "Developing
SigilGeometry further, completing important path operations (like those
used in Glyphs 3) and POPs." Audit first (read-only, launched): Glyphs
3's path operations — remove overlap, offset curve/outline, round
corners, add extremes, tidy up paths, correct path direction, reverse,
harmonise handles, fit curve, interpolation between masters, roughen,
hatch outline, transformations — and a point-operator vocabulary
(scatter in shape, copy to points, jitter, relax/poisson, cluster, sort,
delete by rule, connect adjacent, resample, attribute transfer, noise
displace) mapped against sigilgeometry/path and mesh/pop; then
implement by generality × lines saved, one general op with props per
seam (the kits-generalise rule), tests + bench arms + README + one
coverage sketch each.

- ✓ Creative-coverage audit (reports/creative-coverage.md): primitives
  exist; MISSING LAYER between number and picture: (1) no Scale value
  (nice ticks nowhere; 19 files spell lerp, 8 spell norm, 4 hand-roll
  log axes); (2) no Table and no CSV/JSON decoder on the hub (3,467
  literal lines in 35 sketches, ~2,400 honest targets; dunhuang's
  Catalogue.cpp 1,167 lines from a frozen CSV); (3) no random Stream a
  compose sketch can hold (Pen::randomGaussian has zero callers; six
  verbatim lowbias32 copies) → distributions never written; every
  neighbour query O(n²) (no spatial index outside compose/testing).
  Designs: Stream+Shape, Field{kind,octaves,fold,warp,period},
  Scale{domain,range,transform,overflow} folding map/norm/constrain/
  wrap/pingPong/Plot/step/Palette::nearest; tokens Theme::ramps/grain/
  chance/axis/projection (materialised values, never lambdas). vcpkg
  already has rapidcsv, delaunator-cpp, cdt, nanoflann, clipper2,
  boost-geometry; simdjson is a dependency. Batches: A core/compute +
  measure/stats (chance, statistics); B NEW common/data (scale, table,
  decoders) — FORK: a new SigilData library; C geometry (field,
  neighbours, streamlines, hull/voronoi/lattice/symmetry/grid/
  projection); D material colour; E motion verbs. Disagreements with
  the 09-04 audit noted (projections: extract the seam; CA: take the
  ping-pong Grid<T>).
NIGHT ORDER: adoption+rota → Slang ALONE → (A+B) → (C+D/E) → decision
agents (weave PositionedRun + material bloom | compose RailRouter +
promotion lane + daemon grade) → CSS phase (weave drop caps/alpha
exclusions | compose kit grid areas) → geometry ops phase → studies
rewritten data-driven (sketches last) → morning review 2026-09-07.
- ✓ Geometry-ops audit (reports/geometry-ops-audit.md): Skia src/ ships
  (SkGeometry.h extrema/inflections/max-curvature) → Add Extremes is a
  call under a name; path-op adoption ≈0 (chaucer:1088 and minard:836
  assert boolean ops don't exist — Ops.h:36/43 has them); offset spelled
  5 ways, corner rounding 4 → fold into one op with props (offset with a
  continuous 0–100% position, not a Side enum); `direction()` (winding
  by nesting + contour order + start point) is the top item, its
  arithmetic buried in kit/Solids.cpp:66-92; genuinely absent: tidy-up,
  harmonise (needs node types — DEFER, raise with owner), a segment-level
  path reader (prerequisite for four items). Pops: 22 operators; missing
  ONE uniform spatial grid (relax/cluster/transfer/connect/blue-noise);
  nothing fills an outline with points (3 sketches hand-roll rejection
  sampling); pop::Relax is chain smoothing → rename Smooth; pop::Noise
  host-only only because of library sines → a Noise::Kind with value
  noise gets a device lane. Batches P1 substrate+compat, P2 folds, P3 new
  arithmetic, O1 distributions+2D stamping, O2 grid+operators. OWNER
  CALLS: 2D extrude name (collides with mesh::extrude); Connect Adjacent
  (Cloud grows edges vs connection as a sink); harmonise deferred.
- ✓ CSS layout study (reports/css-layout-study.md): (1) ExclusionFlow
  Shape::padding is a SQUARE Minkowski sum, not shape-margin's disc (45°
  edges get padding·√2); (2) kit::dropCap IS the float technique
  initial-letter replaced (no sink, cap pinned at top) → InitialLetter
  {lines,sink,graphemes,align,wrap,margin} on ParagraphStyle as a
  geometry wrapper beside line clamp (LineBreak.cpp:1048) — delete
  kit::dropCap/DroppedCap; (3) no image/alpha exclusion, but Boundary::
  Coverage (compose/core/Coverage.cpp, kCovered=128 hard-coded = shape-
  image-threshold) → one Silhouette seam (rect/circle/path/coverage/
  caller's own), EDT margin in SigilImage (not material::sdf), compose
  exposes only .threshold(t); (4) five grid-ish arrangements, none with
  track sizing → layouts::Grid{columns,rows,areas,gap,dense} + Element::
  area("head") over LayoutScheme, needs LayoutInput::childMinSizes;
  column-span = a break in the Story chain; balancing = weave's
  bisection turned; Tether = kit::Anchored lifted to core with fallbacks.
  Savings: black_watch ~100, chevreul ~95, twoadvanced_v4 ~50 (writes
  grid areas by hand at :2403). THEME GAPS: chrome/glow/grain tokens
  missing; no layout tokens (gutter/columns/ratio); Ground never env-
  bound; env keyed by C++ type (no open vocabulary, no interpolation);
  no container-relative unit.
- ✓ Rota (b8755e3b + sketch half swept into 36a92ec7): a bake blits
  only its inked 16-px tiles via one clipRegion (nomina 7.28 → 1.97 ms,
  byte-identical); each glow's four grades stacked into one Cache::
  Texture (16 live kPlus fills → 4 blits). p50 at 9/12/15 s: 32.6/34.0/
  35.3 → 21.4/19.8/26.7 ms — STILL FAIL vs 16.6 ms p99. Premise
  corrected: a turning ring is resampled, not re-baked per rung; the
  device-pinned bake is impossible for a node that turns. PLATE MOVES
  (18.9% px, max 106, lit circuits cooler) → rebase rota with cause.
  OWNER: whether the 60 FPS gate binds rota at every moment (entry
  kept, corrected).
- ✓ Adoption (8 commits through 07250250): house colours read from
  theme() in 31 sketches (entry deleted); every ring + container-sized
  grid on arrange:: (~44 sketches; 10 plates rebased with cause; 7 sites
  left with reasons); entry rewritten: ~70 plain step/along runs in 51
  files remain. Reload fixture keys on the theme's ground. NOTES: five
  plates (dunhuang, eva_magi_defense, eva_magi_interior, sigillum,
  thunder_fulu) moved under b8755e3b (inked-tile blit) — characterise
  before rebasing; web_script differs build-to-build (web engine,
  pre-existing). FINDINGS: 2 entries (rota gate; remaining runs).
- ✓ Five tile-blit movers characterised (render-only): AA drift within
  tolerance on all five, rebased (cause: a bake blits only its inked
  tiles). LATENT GAP for the next compose pass: drawInkedImage on the
  LOCAL bake path lacks the !totalM.hasPerspective() guard the three
  device paths have (StackingPainter.cpp:1632/2097/2231) — under a z-
  bearing 4×4 the tile back-mapping could admit wrong tiles. NOTE: the
  plate ledger keeps HASHES ONLY (plates rendered into a tempdir deleted
  at exit) — keeping the rendered plates beside the manifest would let
  a mover be diffed; morning item.
- ✓ Slang bump (registry 4a9b01a; ef551bf3, 13157f55): shader-slang
  2026.17 port (release only, MAP_IMPORTED_CONFIG_* Release), -fp-mode
  precise per target → NoContraction 172/172; Spirv.h/.cpp DELETED;
  parity 12/12 on MoltenVK; rpath cycle gone (cause: the builtin port
  copied the dylib into debug/). CLEANUP: `rm build/vcpkg_installed/
  arm64-osx/lib/libslang-*2026.7.1*` once Sketchbook is next rebuilt.
Batches A (core/compute + measure/stats) and B (new common/data) launched.
- ✓ Batch A (4 commits): core chance::Stream (Source: Pcg/Mix64/
  Xorshift/Halton/Sobol/Golden/Stratified under one bits(); shapes
  Uniform/Gaussian/Exponential/Weighted/Reservoir/shuffle; Chance
  token); noise::Field value (Value at one octave bit-identical to
  geometry valueNoise); measure Moments/Histogram/Rescale/quantiles/
  correlation; README section on theme-carried tokens. CAVEATS: six
  lowbias32 sketch copies (+ motion WiggleNoise, weave TerminalScene) are
  a FOURTH mixer — swapping re-rolls plates (declared-mover pass later);
  Pen::randomGaussian has 7 callers (report wrong); 13 sketch files hand-
  roll a generator, not 19; ctest suites are named by subject, not
  library (use the binaries or real suite names).
- ✓ Batch B (4 commits): NEW SigilData (src/common/data, sigil::data):
  Scale{domain,range,transform×11,overflow×4,…} with apply/invert/ticks
  (rule: power of ten × 1/2/5/10 at √2/√10/√50)/nice/through(interp);
  Table (columns + missing bitmap, take-based select/filter/sort/group);
  CSV/TSV (RFC-4180, inference) + Json → Table; registerDecoders(hub)
  template (links SigilIOSource only); sketch host registers them on
  ctx.assets.hub(). No sketch converted (winamp's 25 baked into arrays =
  curation; black_watch/cosmati not data). Ranked targets led by
  nightingale_coxcomb (48 lines, Transform::Sqrt). rapidcsv NOT used.
- ✓ Batches D/E (87281873, ffa3e5eb, b12e79b6): material colour OKLCH,
  fitToSrgb (chroma reduction), Ramp value + stock maps as functions
  (viridis/magma/inferno/plasma/turbo/redBlue/brownTeal/cubehelix),
  harmony(), Dither, palette(pixels) k-means/median-cut deterministic,
  skia::palette(image); SigilMotionPhysics (Points lanes, one Force
  value: Uniform/Drag/Attract/Wind(noise::Field)/Flock/Body; one
  Constraint: Distance band + pin; Verlet{dt,damping,iterations});
  Oscillator + Sequence(Hold|Linear|CatmullRom) verbs. OPEN SEAM: a
  shared comparable-curve leaf in SigilCore so Ramp::easing (bare fn
  ptr) and ease::Curve unify. Flock is brute force until geometry's
  Neighbours lands (batch C).
- ✓ Batch C (6 commits): path::Neighbours (uniform grid; nearest(p,k)
  far-query bug fixed: BM_Transfer 1936→93 ms), relax(); sample(Region,
  Distribution) with Spread Random/Lattice/Poisson + stock uniform/
  poisson/blueNoise/grid/jittered (Region::contains scanline-bucketed:
  194→11 ms); pop::Relax→Smooth, new Relax/Cluster/Transfer; connect-
  Adjacent as a SINK (decision taken); delaunay/voronoi/hull(alpha) over
  cdt 1.4.4 (vcpkg.json); streamline/flow (RK4), Symmetry/wallpaper,
  Cells<T> CA sheet. NAMING CALL: Cells<T> vs the reserved periodic
  lattice name. No device lane for the new pops (they read points they
  don't own).
- ✓ Decisions 1 (bd87aef1, 90cacf14): PositionedRun::shaped borrowed
  (layout owns its own tab-leader/overflow words via shapedByTheLayout;
  bit-identical; placement arms −10..−17%); phosphorBloom halo gathered
  at reduced resolution (divisor = largest pow2 under 0.28·radius, cap
  4; defaults 302→144 ms, 24 px 304→43 ms; bench arms had been reading
  a Skia filter-cache hit — now purged off the clock); eva_magi_defense/
  interior/deliberation rebased. NOTES: ksp_mapview's bloom comment is
  stale ("379 vs 123"); halo through an 8-bit intermediate quantises to
  1/255.
- ✓ Decisions 2 (4df505af, 800b1d61, 2962028b, c6ee1bb8, 472f7bef):
  Router/RailRouter comparable values (schemes prune; raw callable is
  the escape hatch); `--promotion` flag + `plate_ledger --tier
  promotion` (max ≤ 1 code value): 134/160 within, 26 OUTSIDE — filed in
  FINDINGS (eva_magi_deliberation mean 31 = differs everywhere; spacejam
  213; eva_magi_interior 191; aero desktop 127; volatility_cost 228 is
  by design); daemon_console grade back (p99 10.2 ms, plate rebased).
  NOTES: geometry::path::Spread (batch C sampling) COLLIDES with
  motion::Spread in the docs probe — rename geometry's (morning naming
  call); routers_straight.cpp comment stale; daemon_console plate now
  depends on OCIO availability.
- ✓ CSS-1 (91ee8528, ed2c0805, 58d929e3, 4578752f): weave::InitialLetter
  on ParagraphStyle (geometry wrapper beside line clamp; cap sized by
  the two alignments; kit::dropCap DELETED; Element::initialLetter);
  one Silhouette seam (rectangle/circle/ellipse/path/coverage/own),
  three-kind switch gone, disc margin via new SigilImageField
  (coverageMask + distanceField, Felzenszwalb–Huttenlocher); compose
  flowAround reads Element::boundary, Element::threshold is the dial.
  Plates: 152 identical, 5 declared+rebased (bullets_dropcap,
  manuscript, horizontal_flow, mawarikomi, threaded_story); 4 movers
  from the bloom commit 90cacf14 NOT rebased (aero desktop, y2k chrome,
  slang_portable, web_script) — characterise. Left: a coverage sketch
  for the seam; Wrap::kGlyph untested; weave_bench not run.
- ✓ Four "bloom movers" were already in the 06:48 manifest, byte-
  identical; css-1's attribution by elimination was wrong. NEW FINDING
  (46c37eda): slang_portable prints the compiler's process-wide module
  serial (SlangCompiler.cpp:186 static) into its plate — stable only
  because the ledger runs one process per scene; route through
  ctx.measured or name modules by content.
- ✓ CSS-2 (41a23cec, 245bbe67, 58a6b2e6, bb552a46): layouts::Grid
  (px/content/fr/minmax/repeat tracks, areas, Element::area, spans,
  dense; LayoutInput::childMinSizes opt-in), kit cells/columns/panelGrid
  = track lists over Grid (160/160 byte-neutral); core Tether (on/at/
  offset/within/fallbacks) with kit::Anchored over it; balanceChain +
  kit::ColumnSet/Spanner (column-span by selector). RULINGS: fr is a
  pure share (minmax(content(),fr()) is the floored spelling); kit
  factories keep their flex direction/cross alignment (byte-neutrality
  depends on it); twoadvanced_v4 NOT adopted (16×7 areas vs 11 at()
  calls, its grid is 4 px off) — regularize+rebase or leave; names
  balanceChain/ColumnSet/Spanner/Tether/area proposed not picked.
- ✓ Geometry ops (dec79dc1, 5f19dd90, b40a2401): Segments reader,
  compatible()/StartPoint, reverse/startAt, nesting()/direction();
  ONE offset (join/cap/miterLimit/position 0..1/keepCompatible) and ONE
  roundCorners (old spellings = uses, byte-identical fixtures);
  extremes (Skia src SkGeometry.h), tidy, fitCurve (Schneider),
  interpolate, Roughen over chance::Stream (bytes CHANGE → roughened
  plates move), LatticeOptions::origin, hatchOutline. FORK: insetOutline
  now simplified (old was not); profileOffset left (a width law).
Adoption pass launched (sketches): streams, scales/tables/decoders,
ramps, path ops, sampling/neighbours, fields, physics, grid areas.
- ✓ Docs re-check 2 (13 commits): every index and README true for the
  new surface; doc probes green (109 stems). FOUND: nine READMEs
  narrowed ctest by TARGET regex — selects nothing since entries are
  per case (Suite.Case) — all rewritten. LEFT (code comments the docs
  agent may not edit): compose Shape.h Boundary block states a fixed
  trace step and half-coverage rule that Coverage.cpp contradicts
  (device scale with a cap; Element::threshold); Element::cells says
  layouts::Grid does not read it (it does); nine more in the report.
- ✓ Adoption 2 (7 commits): data to CSV under sketches/assets/data
  (dunhuang Catalogue 1,186→98, minard nine tables, thunder_fulu,
  nightingale) net −1,354 C++ lines, byte-identical except nightingale
  (Scale{Sqrt} in double: 9 radii one ulp — rebased); seven sketches on
  chance::Stream (declared movers; eva_magi_interior rebased; six draw
  sketches have no cpu-tier baseline). HOST DEFECTS FIXED: a hot-loaded
  sketch's hub().load<T>() returned null (decoders keyed by the asking
  image) → assets.table("data/x.csv") on the host; a directory sketch
  mounted res:// on its own directory (the reload_directory segfault).
  DECLINED with reasons: hatchOutline for flourish/spacejam, offset for
  kumiko, sample() for chladni, Ramp for eva, loot_grid CSV, theme grain
  tokens (no shared value). thunder_fulu's hash moved under the compose
  ink-clip commits (ad5e13b8/011c5eed) — rebase in the closing pass.
- ✓ Promotion fixes (ad5e13b8, e5d8831d, 011c5eed, 1823e0fb): the
  contract stated (one code value); CAUSE: an ink clip recorded inside
  a picture was applied in the replay space unchanged (clipRegion
  ignores the matrix) → at 1.875 view scale most of a bake was cut
  (167/177 lit blocks lost) — eva_magi_deliberation 253→0 and its
  baseline WAS the defect; spacejam attributed to whole-subtree
  promotion of a partially transparent tile (not fixed); the tier is
  LOAD-DEPENDENT (stopwatch) → RULING: an eager promotion mode on
  Composer (recommended yes). 23 scenes left in the entry. Plates to
  rebase: eva_magi_deliberation, aero desktop, path_booleans,
  thunder_fulu + two sketch-commit movers (closing sweep).
