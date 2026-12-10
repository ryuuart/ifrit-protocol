---
name: library-granularity-campaign
description: Decided 2026-08-29 — split every Sigil library (except SigilWorld) into small one-feature targets with downward-only deps and one test binary each; SigilShape becomes SigilGeometry; kit/studio/util/prelude/host/verify naming rules
metadata: 
  node_type: memory
  type: project
  originSessionId: a4a607cf-2ea4-43a9-a67d-6085fd385c4a
  modified: 2026-08-29T18:46:51.063Z
---

Campaign agreed 2026-08-29 (nothing implemented yet): restructure all Sigil
libraries except SigilWorld (handled separately) into granular, independently
linkable targets, each with its own test binary. SigilCompose was the worked
example; the same audit lens applies to Shape, Motion, Weave, Image, Loader,
Skia, Scry, Substance, Usd.

Decisions the user made:
- **SigilShape is renamed SigilGeometry.** A Skia-only `path` target inside it
  (resample, offset, simplify, corner detection, bisection, noise hash,
  Manhattan routing) is the leaf that compose core and the compose plug-in
  libraries link, replacing the `detail::` helpers hidden in compose's
  Shapes.h/Lines.h. Shape/Geometry never learns about compose.
- Compose splits: core (Element/Composer/Material-as-the-fill/Spans/Region/
  Track+Beat/seam interfaces/connector-rail-band sockets + the axis effect),
  silhouettes, brush, material (incl. LayerStyles, Shadow, gradients, Ocio),
  typography (fx presets, RichText, TextMetrics, marquee, type(), pickFace,
  toU8), components (Feed, Instances), web (own target linking scry),
  kit, testing.
- **Kit rule: kit composes elements, nothing in kit decides a look.** Kit
  sub-libraries: layouts (the six schemes + centred), routers, instruments
  (Frame, Grid, ticks, chords, disc, trackMeter, restGhost — grows into
  axes/gauges/plots), strokes, pixel, typography (halo/shade/scrim).
  Layouts are verified true plug-ins (LayoutScheme concept; kernel has zero
  references).
- Gallery's OrnamentKit/FlourishKit are a *style*, not kit — stay local to
  their scenes. Anything specific to one sketch belongs to that sketch.
- **No prelude / util / studio / types.h bucket** — each helper goes to the
  library it serves; ramp/phase go to SigilMotion; fmt is deleted.
- Names must be self-descriptive of the feature: not "host" (that is the
  app loop → SigilSketchKit's Stage), not "verify" (that is test support →
  a testing target), not "ornament"/"marks"/"paint values".
- GpuImage.h (Graphite lattice/atlas workaround, no compose dep) moves to
  the skia library.
- Build-time driver: header-only inline bodies (Shapes/Lines/Brushes ~150
  inline fns) recompiled in ~120 TUs; move bodies to .cpp when promoting.

Decisions 2026-08-29 (second round):
- Third-party where proven: **simdjson** replaces shape's hand-written JSON
  reader; entt::meta for Pop field reflection; concurrentqueue/asio for
  scry's task queue; glm::vec2 replaces scene's Vec2; spdlog as the logger.
  **No absl in public headers** — InlineVector stays ours as its own
  dependency-free target (user prefers independence over absl).
- **glm is the numeric currency at every library boundary; Skia only for
  paths and pixels.**
- **Library = seams + engine; kit = catalogs of worked examples.** One kit
  target per library (SigilGeometryKit, SigilComposeKit, SigilWeaveKit),
  namespaced by feature. Gold/chrome/glass, pattern generators, sdf and
  layer-style presets, fx presets, brush archetypes, Lines vocabulary,
  silhouette catalog, Easel facade, weave SkSL presets → kits.
- Names: **SigilMaterial** (shared SkSL ShaderRecipe library under compose,
  geometry, weave), **SigilSkia** (ex SpellCircleSkia; gains GpuImage,
  scry's Metal driver, a typed GpuDevice handle).
- New interface points: ByteSource (loader), Contour and Noise (geometry
  path), ShaderRecipe (material), GpuDevice (skia), TextRun/unicode (weave).
- io boundary: loader owns access (ByteSource), geometry io owns format
  decoding one target per vendor dep; POP load op takes ByteSource+decoder.
- Do not preserve current classes; redesign with new interfaces; rename
  moved code into the destination library's conventions; verify existing
  modules' tests after each extraction.

- Third round (2026-08-29): TextMotion folds into SigilComposeTypography;
  Relationships → **SigilComposeDerive**; `spanAxis` lane to be renamed
  "variation" (word pending); layout/paint/choreograph name collisions are
  accepted (namespaces disambiguate). InlineVector → absl::InlinedVector
  PRIVATE once Paragraph.h stops exposing it (span accessor). Weave fonts
  load faces through the loader's ByteSource. Colour belongs in
  **SigilMaterial** (Color, Recipe, Surface, TextureSet); SigilSubstance is
  a provider filling a Material TextureSet; world's TextureSet.h filename
  classifier becomes a loader set decoder. GeometryIo is named
  **SigilGeometryDecode/Encode** (mirrors SigilImageDecode) registered
  into the loader's `load<T>(uri)`; the ByteSource + Decoder<T> interface
  lives in a foundation target below weave (SigilLoaderSource). Feed →
  core as a sequence-keyed collection primitive; Instances dissolved
  (atlas draw → SigilSkiaCompat, placers → kit::pixel). Core gains seams
  TextPainter, MaskResolver, StrokeResolver, DerivePhase so text motion,
  masks, strokes and derive leave it.
- **SigilUsd** = the geometry interchange codec: UsdDecode (stage →
  geometry Model/Cloud + world components, loader-registered) and
  UsdEncode (geometry + world → stage; textures via Image encode + Loader).
- **IlluGen VFX** (jangafx.com/software/illugen) exports are conventions
  over ordinary images and meshes: textures/flipbooks/flowmaps → Image
  decode + an atlas-layout value + Material texture roles; meshes/VAT/
  mesh flipbooks → Geometry decoders (VAT beside Alembic as "mesh over
  time"; FBX would need ufbx). A loader SET decoder classifies the export
  folder. No IlluGen library. Verified on the JangaFX Discord (read-only,
  2026-08-29): PNG/TGA/EXR-sequence images, flowmaps; FBX mesh import and
  export (sequence = one FBX per frame; no FBX animation export); mesh
  accumulation (frame id 0..1 in vertex-colour alpha); a dedicated VAT
  export node; no JSON sidecar seen. Needs: FBX decoder (ufbx), VAT
  decoder, TGA via OIIO.
- Byte identity across the glm switch is NOT achievable (scalar FMA
  contraction vs glm vector ops); the user approved rebasing the five
  geometry sketches. `geometry::length/distance` are written as Skia
  writes them so polyline lengths agree with SkContourMeasure.

- **SigilMaterial recipe shape (2026-08-29):** a Recipe = one reflected
  params struct (the ABI, generated into uniform declarations per
  language; Boost.PFR) + a map Target→body source (Target::SkSL,
  Target::Slang). Meaning is language-free (pbr is pbr); the branch is
  the body map. One ProgramCache keyed (recipe, target, variant);
  compilers registered per target by SigilSkia (SkSL) and World (Slang);
  SigilMaterial links neither renderer. Missing body for a target =
  describe-time error naming the recipe. MaterialInputs field names are
  shared; slot signatures are per language. Kit entries may ship one or
  both bodies (sdf/patterns/layerStyles SkSL-only until Slang bodies are
  written). User: "both are material concerns; they just have different
  backend programs".

- **material::Atlas (2026-08-29):** a value = Texture (any source) +
  region table (name/index → uv rect, size, pivot, trim, rotated) +
  sequences (frame lists with durations). Built three ways: grid
  (kit), loaded (loader decoders for TexturePacker/Aseprite/Unity/Godot
  JSON via simdjson), packed at runtime (stb_rect_pack or rectpack2D
  from vcpkg) — glyph caches, bundling many live compose textures into
  one sheet, IlluGen custom packs. Sampling verbs: region(name),
  frame(bind(i)), sequence(name).at(bind(t)) → a Texture. Replaces
  Instances.h's Atlas; a grid is one packing, not the model.

- **SigilGeometry tiers (user, 2026-08-30):** two tiers named in the
  target, directory and namespace: `path/` (2D: Path currency +
  `path/blend/` → SigilGeometryPathBlend) and `mesh/` (3D: Mesh currency
  + `mesh/{camera,render,curve,pop,codec}/` → SigilGeometryMeshCamera/Render/
  Curve/Pop/Codec; no "space": camera = Camera types + transforms
  (its own repertoire, user 2026-08-30), render = the mesh/panel painter; the runtime (cpu built in, gpu
  supplied later by a feature linking SigilSkia) is a comparable seam
  VALUE `render::Runtime` on the call, never a namespace/target split —
  user 2026-08-30: parallel cpu/gpu namespaces mean duplicate files kept
  in sync by hand; "we just have options to use a CPU or GPU backed
  runtime as a configuration option". Same rule for pop (no PopGpu
  target; `pop::Runtime`) and for World's executors.. Singular feature names (Curve, not Curves). Namespaces
  sigil::geometry::path::blend, sigil::geometry::mesh::curve, …
  Pose-along-a-curve value = a path feature over Contour plus a
  mesh/curve overload over Spline3.
- **Sweeps (user agreed 2026-08-30):** tube/ribbon are primitives, not
  kit (fully parameterised); the smell is four sweep implementations.
  ONE `sweep(spine, profile, SweepOptions)` in mesh/curve (spine =
  Spline3 or pop chain, profile = 2D Contour); tube/ribbon become
  profiles (`profile::circle(r)`, `profile::line(w)`), pop's tube/
  ribbon/sweep sinks forward to it, World's GPU kernel becomes its GPU
  executor later. Runs as its own task after the tiering lands.
  "Example of the API in use" → geometry/examples, never kit.
- **SigilCoreComparable (user 2026-08-31):** third SigilCore target,
  src/common/core/comparable/: Erased<Ops>, kFieldCount (Boost.PFR),
  the pin static_asserts, generic propEqual — std+PFR only, ZERO deps,
  so it sits below everything and geometry may link it (the below-core
  objection applied to the reconciler, not a leaf target).
  SigilCoreReconcile links it and keeps the motion comparators;
  geometry's two local Erased copies collapse onto it.
- **SigilCoreCompute (user proposal 2026-08-31):** lift shared
  numerical/computational helpers into a SigilCore leaf target. Survey:
  the hash/mix/unit-noise family recurs in ~10 files — geometry
  path/Noise.h is the canon (pcg/mix, 16 uses), duplicated in pop
  Generators/Modifiers/Cook, compose Transitions (mix64Value),
  typography TextFx, weave Decoration, world element Geometry (FNV-1a
  signature), loader Network, material kit Surfaces, sketches. Numeric
  constants (kPi, kDegToRad) already live once in geometry
  path/Numeric.h. Bodies must move VERBATIM (hashes feed plates:
  cascade order, noise, resource keys). Scope (user 2026-08-31): wider than hashes — also the hand-written non-animation interpolation helpers; EASING STAYS SigilMotion (the logic already lives there; outside hits are call sites); constants stay in geometry until a second library needs them.
- **SigilCoreCache (user 2026-08-30):** second SigilCore target: `core::Cache` policy (Auto/Always/Never) + the settled-subtree proof (from lanes/bindings/declared volatility) + a `Bake` seam (Erased<BakeOps>) hosts implement; compose keeps its volatility roles and picture tiers as its implementation; World bakes draw lists.
- **SigilCore (user's name, 2026-08-29):** ONE target for now,
  namespace sigil::core: SigilCoreReconcile (keyed comparable COW
  descriptions with identity fields, retained store, describe/bind write
  paths, host-declared phases, memo, selectors, env::Provide, Stats —
  extracted from compose's reconciler; deps → SigilMotion only), which
  also holds the comparable type-erasure helper (`core::Erased<…>`) every
  seam is built from — no "Seam" library (user: too vague what goes in;
  it is 30 lines of boilerplate, and each library declares its own seams). NOT core: ByteSource/Decoder stay the loader's own leaf
  (SigilLoaderSource); index+generation handles belong to SigilSkia.
  Admission rule: two libraries need it identically + stated contract +
  own test; no helpers. SigilComposeCore keeps its name (user: they are
  independent libraries).
- **SigilMeasure (2026-08-29):** std-only foundation: timers, rolling
  statistics, counters, Stats cost assertions, Check/report table; used
  by Composer stats, World stats, benches, plate ledger, SigilCore.
- **Motion path value** lives in SigilGeometry (pose along Contour/spline
  at arc length), shared by Compose MotionPath and World camera paths.
- **Material is a recipe instance (2026-08-29, XY correction):** NO
  MaterialModel type, NO layer type, NO mask enum. `Material` = Recipe
  (params ABI + Target→body) + param values + textures; renderers ask
  `program(target)` only. `over(a, mask, blend)` is a recipe combinator
  returning a Material (Compose's blend stacks are the same mechanism);
  a mask is a scalar-output material/Texture (constant, channel, vertex
  colour, slope, height are recipes). User: prefer the incorporated path
  over stitching old behaviours on; think XY.
- **Naming:** the variable-font mechanism is `TextEffect::variableAxis`,
  the preset `fx::variableAxisSweep` (user's word); spanAxis folds into
  spanStyle.
- **Directory layout (user request 2026-08-29):** files follow the
  target hierarchy. `src/common/<lib>/<feature>/{CMakeLists.txt, *.cpp,
  internal *.h, test/, bench/}` per target Sigil<Lib><Feature>;
  public headers at `include/sigil<lib>/<feature>/*.h` with an optional
  per-feature umbrella `<Feature>.h`; include spelling follows the path
  (`<sigilcompose/core/Element.h>`, `<sigilgeometry/path/Contour.h>`);
  kit/ and testing/ are features too; library-wide umbrellas are
  transitional. Namespaces unchanged. Apply library by library after
  compose phase 3 lands (include-line sweeps race concurrent editors);
  compose's move rides its remaining phases.
- **Ledger cadence (user, 2026-08-29):** per agent task: full build +
  full ctest + bench ledger, then ONE quick-tier plate ledger run; the
  agent diagnoses and fixes any non-attributed mover itself before
  reporting. The FULL tier runs only before finalising a batch of
  related steps. Same for lint/sanitize/format: per task only clang-format
  on touched files; per batch before finalising: full plate tier,
  scripts/check.py (clang-tidy, ruff, qmllint over the batch diff) and
  scripts/sanitize.py (ASan+UBSan, then --thread). "I don't want to
  stall prototyping and iteration" — walk back if regressions slip.
  Batch-finalisation checklist = full ledger + check.py + sanitize.py.
- **Step-7 scope corrections (user, 2026-08-30):** geometry `points` and
  `pop` merge into ONE feature `pop` — POPs own the point cloud (user:
  "points are POPs; POPs should be the owner"); popops:: folds into pop:: — they were split by dependency, not subject.
  OCIO moves to SigilMaterial as a `color` feature (OKLab/sRGB + an
  OCIO-backed view transform baked to a LUT Texture + trilinear recipe;
  OCIO PRIVATE, optional); compose setView takes a Material.
  SigilComposePaint is transitional and DISSOLVES at the end of step 7:
  CORRECTED (user pushback 2026-08-30): Sdf.cpp is ALL SigilMaterial
  CORE (an `sdf` feature: the one-pass shape/border/glow/shadow recipe,
  pad(), and the parametric primitives roundBox/circle/star — IQ's exact
  star). Patterns.cpp splits: parametric PRIMITIVES stripes/checker/
  gridLines/halftone/sequence/speckle + fields noise/grain/halftoneRamp
  → SigilMaterial core (`pattern` and `field` features); only girih8 (a
  fixed strapwork + GirihPalette) is a preset → kit. The Pattern
  mechanism (bake tile once, mapping, reseed) dissolves into
  material::Texture with a generated source + repeat sampling. RULE: a
  fully parameterised generator is a primitive (library); a function
  that fixes colours/proportions/a named style is a preset (kit).
  LayerStyles.cpp splits (user spotted
  it is mostly presets): mechanisms InnerShadow/OuterGlow/BevelEmboss/
  Overlay/GlossContour+glossRing → brush decorations, ripple → material
  recipe, textGlow → core Effect factory; PRESETS aquaGel/aquaOrb/Aqua*/
  y2kChrome/Chrome*/gloss() → SigilComposeKit kit/LayerStyles.h,
  sunsetChromeText/silverChromeText → SigilMaterialKit. Rule: a feature is a subject a reader holds
  whole, never a dependency edge.
- **Step-7 names (user, 2026-08-30):** SkSL compiler ownership =
  `SigilMaterialSkia` (material/skia feature; SigilSkia may add bridging
  helpers later); keep `UniformBlock` (a uniform is a uniform, CPU or
  GPU; "parameter" conflates); gold/chrome/glass are PRESETS in
  SigilMaterialKit, Easel consumes the kit; per-frame injected values =
  `FrameData`; Measure: namespace sigil::measure, `Stopwatch` + `Laps`
  (lap timer), rolling stats ring = `Samples` (not Window), FrameSample is
  NUMBERS ONLY in Measure — serialization belongs to a new
  **SigilExporter** library (first feature json/, nlohmann-json proposed
  for writing; simdjson stays read-only): users = gallery timing line,
  bench ledger JSON, future ledger outputs. Gallery keeps its formatter
  byte-identical until SigilExporter exists.
- **geometry/material → SigilMaterial (user 2026-08-30):** Environment +
  bevelNormals → material core `surface/`; gold/chrome/glass (+Params) →
  SigilMaterialKit kit/Surfaces.h; geometry/material feature deleted.
  Easel is DELETED (user 2026-08-30: it is a second composition layer
  inside geometry that drags material in; Compose Elements are the
  composition layer). easel_playground, shapeworks_lab and geometry_demo
  are rewritten to integrate geometry + material + compose directly and
  become SigilMaterial's acceptance sketches. Geometry stays Skia+glm
  only; no upward arrow.

**Why:** SigilCompose is 143k lines; Compose.h 4.8k lines / 9 domains;
Compose.h+Paint.cpp co-change in 34 of 150 commits; one 26k-line test
binary. The user wants small granular libraries that build up.

**How to apply:** when touching any Sigil library, keep arrows downward and
one feature per target; propose names, the user picks. Order: geometry
path leaf + fx::axis into core first, then split compose_test along
existing TUs, then split Compose.h in place, then promote to libraries.
Related: [[unified-vocabulary]], [[kinetic-typography-engine]].

DECISION 2026-09-01 — SigilComposeShape DISSOLVES. User's definition: a
primitive is irreducible; a stock value over a seam is reducible, hence
kit. Seams (ShapeScheme, LayoutScheme, Router) stay in SigilComposeCore;
silhouettes (Generators, Curves, Corners, arrow, edge arithmetic
onEdges/inset) move to SigilGeometry as a silhouette feature (name †);
layout schemes (Radial, AlongPath, ModularGrid, Diagonal, BaselineGrid,
Scatter) and stock routers move to SigilComposeKit — and kit Placers
(grid/ring/repeat over an instancing pool) are the same arithmetic on
another seam: consolidate. 57 sketches include shape headers; rewrite
includes in the review pass. Same rule applied to World: SigilWorldDiligent
holds four seams' device executors (frame Runtime, pop::Runtime,
SweepRuntime, render::Runtime) + device + Slang compiler; proposal: device
+ compiler become a feature below geometry, each geometry seam keeps its
device executor beside its CPU one, world/diligent keeps frame runtime,
post passes, importNative (user's SigilWorldPops name steered away from:
pops are geometry's).
Follow-up (user 2026-09-01): silhouettes moving to geometry ARE kit —
a GEOMETRY KIT is created (geometry is the only library without one):
shelf 1 = 2D silhouettes from compose/shape; shelf 2 = the 3D mesh
generators lifted out of mesh/Mesh.h (extrude, revolve, torus,
superellipsoid). Seams stay: path values in path/, mesh values in
mesh/, ShapeScheme concept in compose core.
LANES (user 2026-09-01): core/reconcile/Lanes.h mixes two things —
MOTION primitives (AnimatedFloat = Animatable<float> + running motion on
a ticker; resolveFloatAt, transitionFloatAt, mountEntrance) which belong
DOWN in SigilMotion, and RECONCILER concerns (LaneSlot/Lane<Family>
addressing, familyLanes, retargetSlots/retargetFamily across a patch
diff, resolveProp) which stay in core. Split, not relocate; do it with
the core declared-reads work from the text design.
DEVICE HOME (user 2026-09-02): NOT SigilSkia ("SigilWorld isn't
necessarily intertwined with Skia") → †SigilCoreDevice (core/device/):
GpuDevice value moves down from SigilSkia + Diligent bring-up/adoption +
Slang compiler/program cache + device-only plumbing; SigilSkia, world
and geometry's device executors link it. Order kept: lanes → shape →
Diligent.
LANDED 2026-09-02: c48b453c lanes split (motion/values/Animated.h holds
AnimatedFloat + resolve/transition/mountEntrance AND ResolvedProp/
resolveProp — forced, transitionFloatAt calls it; SigilMotionValues now
STATIC linking Clock); 53f8c583/6f65a897/8f3f3f77 SigilComposeShape
dissolved → SigilGeometryKit (geometry/kit/: Silhouettes.h over
Generators/Curves/Corners in sigil::geometry::shapes; Solids.h = mesh
generators, still sigil::geometry::mesh; quad() stays in Mesh.h because
pop calls it), path/Edges.h + ops::roundCorners, compose/kit/
Silhouettes.h (re-export + onEdges/inset), kit/Layouts.h, kit/Routers.h;
Rounded equality bug fixed (Silhouette concept). DIligent SPLIT NOT
DONE: GpuDevice (48 consumers) under concurrent skia/device edits;
world/diligent/Gpu.h is FRAME-shaped (includes frame/Pass, Targets,
View) → a real split of a 727-line file; PopGpu/SweepGpu need only
Device.h + compile cache; only PainterGpu reaches the frame runtime.
Layouts↔Placers consolidation also left (pixel-moving). Do the split
as its own pass AFTER the environment campaign, with the plan amended.
DECISIONS 2026-09-02 (user, awake): (1) †SigilCoreHardware (core/hardware/,
feature targets): the backend-independent device layer lifted from
SigilSkiaDevice — GpuDevice value, handles, fences, pixel upload/
readback, native import/export; SigilSkia keeps Graphite + Qt only
(SigilSkiaDevice goes away). (2) Diligent STAYS IN WORLD (bring-up,
adoption, frame runtime). (3) Slang compiler/program cache → SigilMaterial.
(4) POPS BECOME THEIR OWN LIBRARY (†SigilPop): chain ops + CPU executor +
Diligent executor together; links geometry, SigilCoreHardware,
SigilMaterial, DiligentCore; world links it; compose never; sweep's GPU
ring executor goes with it or stays in world (undecided). (5) ResolvedProp
stays in motion. (6) 5d73aee4/f948c6cc: ring/grid arithmetic → geometry
path/Arrange.h (arrange::); Silhouettes.cpp still spells the ring three
times (follow-up, moves shape plates).
FINAL (user 2026-09-02): the pop library is a GEOMETRY FEATURE TARGET
`SigilGeometryPop` (mesh/pop/ as today) that gains the Diligent
executors: PopGpu AND the sweep's GPU ring executor (SweepGpu) — GPU-
cooked geometry in general; links DiligentCore + SigilCoreHardware +
SigilMaterial (Slang). Compose never links it. PainterGpu stays in
world (reaches the frame runtime).
DILIGENT HOME REVISED (user 2026-09-02, after the mesh survey): Diligent
cannot attach to an existing VkDevice, so its creation must sit at or
below every Diligent consumer → a GEOMETRY DEVICE FEATURE
(`geometry/device/`, target †SigilGeometryDevice) creates the Diligent
device and adopts it into the hardware device value; world links
geometry for it and keeps only the frame runtime, passes, painter.
SigilCoreHardware stays Diligent-free (device value, handles, fences,
pixels, native import/export). POP MOVE also adds a GPU Copy/Instance
(stamping) kernel writing the device vertex buffer. Duplicates to fix in
that pass: ONE stamp lane table, ONE cloud/pop lane naming, ONE prim-
colour rule (linear float). Deferred: shading formula unification,
normal matrix/panel draw/light plumbing, depth sorts, noise twins.
Mesh survey: scratchpad/duplication/MESH-SURVEY.md.
2026-09-02 (user): "brush through SigilCompose headers and see if you
can extract — I see several points of extraction" → survey of every
compose public header classifying ELEMENT-BOUND / EXTRACTABLE (home:
geometry, material, motion, core, weave, image/loader, or a new lib †)
/ KIT-SHAPED: scratchpad/duplication/COMPOSE-EXTRACTION.md (agent
running). Text pass 3 (round out weave + compose path per control)
running in its own tree build-weave/.
HARDWARE/POP PASS LANDED 2026-09-02: f2f5d6d8 SigilCoreHardware
(core/hardware/: GpuDevice, Handle, Fence, VulkanHandles; SigilSkiaDevice
GONE, skia keeps graphite/ + qt/); 29bbdfab SigilMaterialSlang
(material/slang/SlangCompiler.h: compileModule, Compiled, SlangProgram,
Uniforms; Portable.slang; world keeps Programs.{h,cpp}); 5267c2ab
SigilGeometryDevice (geometry/device/: Device, AdoptDevice, VolkShim,
Resources; LINK-ORDER CONSTRAINT: nothing downstream names DiligentCore
on its own line or the engine's volk beats VolkShim); 79cd9bc4
executors → geometry/mesh/pop/device/{Cook,Sweep}.cpp as
pop::deviceRuntime(device)/curve::deviceRuntime(device); compose does
not link pop; 55aa6b8d one stamp table (bug fixed) / one lane
convention / one prim-colour domain; 650b77d9 owned-Vulkan deleted;
a2061294 simdjson .geo; 4d4a4ffa glm::inverseTranspose + NoContraction
walker kept (slangc 2026.7.1 -fp-mode precise emits none; workaround:
marker); mip chains on uploaded maps (create empty, UpdateTexture L0,
GenerateMips); ccc9aab1 painter 8 emitters. LEFT: GPU Copy/Instance
kernel (FINDINGS 7282c7cd); PLY via tinyply (upstream vcpkg, BSD-2;
deferred — port add mid-storm); curve/Sweep.* + Spirv.* NOT moved into
pop/ (renames ~25 sketch includes; owner's taste call).
USER 2026-09-02 (after the hardware pass): SWEEP and BILLBOARDS ARE
POPS — move curve/Sweep.* + Sweep.slang + Spirv.* into the pop feature
and make sweep (ring vertices along a curve's frames) and billboard (a
sink facing the eye) first-class ops with the family's shape; "make sure
our current pops support the creation of sweeps"; instance kernel = its
own pass NOW (agent launched); PLY via tinyply when the tree is quiet.
Weave README to COLLAPSE after the typography pass: real README +
src/sigilweave/FEATURES.md (†) holding the parity table and long
elaborations (user: "very verbose for being a readme").
USER 2026-09-02: "Some SigilCompose headers are basically wrapper
headers; some reimplement material models, patterns that are niche for
a sketch when it should be a kit." → extraction verdict classes:
WRAPPER (thin re-spelling of a lower type → delete, import the origin)
and NICHE PRESET (a one-sketch/one-era look implemented as its own
material model inside compose → material::kit recipe/preset, or the
sketch's directory / sketches/shared/). Sent to the extraction survey.
COMPOSE EXTRACTION DECISIONS (user 2026-09-02, case by case; survey
scratchpad/duplication/COMPOSE-EXTRACTION.md): WRAPPERS DELETED
(core/Patterns.h, core/Sdf.h conversions; the shapes using-namespace;
typography/Type.h re-spelling; core/Motion.h, Erased.h, Env.h re-exports;
the four SkColor4f↔material::Color conversions → ONE bridge in
SigilMaterial). STAY IN COMPOSE: the mark vocabulary (brush/), the
kinetic/cascade glyph values (typography), Shape + spans, the text
values (Selector, RichText, Story, Annotation, TextUnit, TextPath,
Type/pickTypeface), the layout schemes + routers. MOVE: crossings +
Profile/Shaper → geometry; compose::Material → SigilMaterial as its
Skia paint (ONE model; bound half over motion; compose keeps
Element::fill); kit geometry ARITHMETIC (Frame, Grid, Ticks/Chords,
shapers, placers' math) → geometry; era presets → kits BY KIND (shading
looks aqua/chrome/gloss/colourways → material::kit recipes; placing ones
ornament/flourish/PixelType/brush presets → compose::kit); layer-style
recipes → material::kit beside their options; Effect → material
(compose keeps effect()/backdrop() verbs); gpuimg → SigilSkia.
Sequence: after motion + text pass 3 (shared compose files) → extraction
pass → namespace pass → directory sketches → PLY port → final sketch
pass.
POP PASS LANDED 2026-09-02: 16689ad4/a8a79711 sweep + kernel + Spirv
into mesh/pop/ (forwarding header at curve/Sweep.h; NAMES kept in
namespace curve — owner's call), billboards = chain sink
pop::cookBillboards; 7a1e599e Stamp.slang kernel (device stamping bit-
identical to host; world::stampKey + Targets::stamped() form once);
a7e79fb9 jitter/noise one function per verb; 2d5c7f84 pop::Delete
(host-only) + pop::Normal (kernel); README pop-family table (22 ops).
Family: kernels both tiers — Jitter Ramp Vary LookAt Math Fill Atlas
Lookup Select Affine Peak Mix Normal; host-only — Noise Relax Sort
Promote Deform Delete; generators seeded on host; sinks cook/cookMesh
(device now)/cookSweep/cookBillboards. Not present: Ray Limit Trail
Particle TextureSampler. DEFECT: world_diligent_test SIGTRAP in
SurfaceSlots.AnEmissiveMapCarriesItsOwnColour (pre-existing, near the
tone-curve work) → fix agent.
Sweep naming (user 2026-09-02): KEEP curve:: (curve::sweep, curve::profile::circle, curve::SweepOptions) though it lives in mesh/pop/.
COMPOSE EXTRACTION LANDED 2026-09-02 (f41bdc73 wrappers gone +
material::skia::toColor bridge, core::noise::Mix64Stream, weave::Type/
type(), weave::ports::pickFace; 73032a18/b3313ef0 Profile/Shaper/
Formation/crossings → geometry path; b51910da compose::Material →
†material::skia::Paint with PaintFrame, compose keeps core/Fills.cpp
routing + Fill; ef589f9d Frame/Grid/ticks/chords/shapers → geometry
(path/Frame.h, kit/Divisions.h, kit/Shapers.h); 5ab158f6 era looks →
compose/kit/Gel.h, Chrome.h, Gloss.h + material::kit::contourRing
(chrome ramps answer a skia::Paint so they stay compose-side:
kit::sunsetChromeType/silverChromeType); 3a7143a5 Effect →
material::skia::Effect; df3b6263 gpuimg → skia::draw:: (SigilSkiaDraw,
unconditional); 339d58dd compose README). ITEM 6 (layer-style recipes →
material::kit) BLOCKED by design: they paint through Skia (material kit's
boundary probe forbids a renderer) and name compose's Decoration seam
(marks stay in compose) — they STAY in compose/brush/LayerStyles.h.
Compose now: core 13 headers, brush 9, kit 18, typography 2, instances/
texture/web 1 each. SKETCH REWRITE MAP in the agent report (Material→
material::skia::Paint 639 hits/61 files; motion:: 635/46; shapes:: →
geometry::shapes:: 523/53; type() → weave::type 216/44; patterns::,
sdf::, pickFace, Effect, env::, styles::, kit::Frame, Stop, Rng...).
COMPOSE FEATURE CONSISTENCY (user 2026-09-02): core/Text.h's text
values (TextEffect, Track, Beat, fx::, Phase, GlyphInfo, Selector/sel::,
RichText, Story, Annotation, TextUnit, TextPath) MOVE UP into
typography (public headers match its 2,869-line engine; core keeps the
text leaf + verbs); INSTANCES folds into core; TEXTURE stays a feature
(optional Graphite link); TextFx.h's presets are KIT-shaped → compose/
kit; and "do a similar check for the other compose libraries for
consistency" (brush, paint, kit, web: each feature's public headers
match its engine; kit-shaped values leave feature headers). Brief:
scratchpad/duplication/BRIEF-compose-consistency.md; runs after the
namespace and 3D passes (compose core).
User 2026-09-02: TextAtRest.cpp 'seems hacky and should be a kit yet relies on internals' → †Element::atRest() as the public seam; kit::restGhost over it; every other kit→detail:: door gets the same treatment (in the consistency brief, item 9).
