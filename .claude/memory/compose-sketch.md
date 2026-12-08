---
name: compose-sketch
description: "ComposeSketch — p5-style hot-reload C++ sketch host for SigilCompose (dylib live-reload, Assets loader); the user's preferred way to explore the framework"
metadata: 
  node_type: memory
  type: project
  originSessionId: 00defbc6-5a14-4620-9de3-d3cc5935ffa7
  modified: 2026-07-26T01:11:35.620Z
---

ComposeSketch (2026-07-19, commit 56d148a, src/common/compose/sketch/):
the user found agent-authored demos hard to steer and wants to explore
[[ifritcompose-design]] themselves, p5.js-style. Answer = the game-dev
live-reload pattern (cr.h / RuntimeCompiledC++ / jet-live), NOT an
embedded scripting language: sketches are real C++ over the full API.

- Run: `ComposeSketch <sketch.cpp>` (starter: sketch/sketches/hello.cpp);
  save → ~2s hot swap; errors overlay, last good build keeps running;
  `--frame out.png` headless = compose_sketch_smoke ctest.
- Status/metrics (commit 810b710): SketchHost::State
  waiting/compiling/live/failed (Compiling wins while old build still
  renders); status carries compile seconds ("live · build 2 · compiled
  in 1.3s"); honest metrics = full frame body avg+p99 over 120 frames +
  presented fps (view reports markPresented); QML bar shows pulsing
  state dot + readout. rsp is an OUTPUT-tracked custom command (28ba27e)
  — POST_BUILD would go stale; compile_commands.json exists from
  GENERATE time (Ninja/Makefiles only, guarded).
- Sketch = struct : sketch::Sketch { setup(ctx)/update(elapsed,ctx) } +
  IFRIT_SKETCH(Type). ctx: composer/ticker/assets/size + ctx.canvas(w,h)
  / ctx.background(color) (p5 createCanvas — declare in setup, visible
  in ctx.size immediately, later calls = live resize; spec resets per
  reload; ABI v2, commit 4a235d3). setup re-runs on reload AND asset
  change; clock continuous; fresh Composer per load. Three motion
  paths (a97a94e): declared bindings in setup / Cache::None custom
  leaves / update() re-render on data change. Sketch dylibs link with
  -dead_strip (unused skia codec objects otherwise demand
  hidden-visibility deps like libavif at dlopen).
- Assets (ifritsketch/Assets.h): hot-reloading IfritImage loader,
  magenta-checker placeholder heals when file appears.
- HOW (commit 648848a): flags are DERIVED, not hand-listed —
  IfritSketchKit's PUBLIC deps define the sketch surface,
  SketchAnchor.cpp compiles the prelude in the real target graph, and
  cmake/ExtractSketchFlags.cmake lifts that TU's command from
  compile_commands.json into sketch_flags.rsp POST_BUILD (config
  matched via the entry's output path). Adding a dep to the kit
  automatically reaches sketches. Host:
  -export_dynamic + -force_load of our archives; sketch links with
  -undefined dynamic_lookup. SUPERSEDED (was: sketch dylibs linked
  their own skia copy): skia now builds via the `skia[default-visibility]`
  overlay so the host re-exports ONE skia image and sketches resolve
  against it — single-Skia is why the SkSL/static-cache rules in
  Patterns.h exist (see sketch/README.md). Never dlclose old sketch
  libs. ABI guard kAbiVersion; restart host after framework rebuilds.

**Why:** user: "I should figure out some approach to play with my own
framework in a way I can hot reload like a P5 JS canvas."
**How to apply:** when the user wants new visual explorations, write
them as sketches under sketch/sketches/ (or point them at one) rather
than baking more gallery scenes; extend the gallery only for the
measured stress catalog.
- Renames (994fd38): IFRIT_SKETCH → SIGIL_SKETCH, <sigilsketch/...>; Assets now wraps sigil::loader::Hub (assets dir at res://); ctx.assets.hub() gives text/blob/probe/EXR-layer loads in sketches.
- Asset pipeline (ce3099d): --frame gained --at/--scale/--frames/--fps (scale default 1 = exact declared-canvas pixels; sequences out_0001.png…); SketchHost::capture(path,scale) renders current state; windowed Cmd+S/button → <sketch>/captures/<name>-NNN.png. Asset sketches (sketches/frame_asset.cpp template) are THE way to generate tilemaps/flourishes/nine-slice PNGs for demos — user prefers this over more gallery scenes. SigilImage::ChannelData (raw named float planes; makeImage(layer)) + Hub::channels(uri) for raw color data.
- NUANCE (2026-07-20): the user DOES ask the agent to author sketches when the goal is a stress test / API-coverage exercise (distinct from their own exploratory play). Delivered `sketches/flourish_border.cpp` ("Aurelia" — a gilt-on-oxblood flourish frame around a parchment cartouche) that deliberately fans across nearly the whole [[ifritcompose-design]] surface in one scene: 3 PathFormat rule weights + bead stamps, ContourWalk element-stamp vine (recursion L2) + animatedWalk glow, Slice nine-slice, onEdges crests, AlongPath/Radial/Scatter layouts, arc+orthogonal connectors, flowAround, Blur/backdrop effects + SkSL Fill (hatch/engraved-metal), image().region() frieze, timeline draw-on entrance, with() transitions, Cache Texture/Picture/None partition. Validate loop: `ComposeSketch <sketch> --frame out.png --at <t>` then Read the PNG (host build already present in build/bin/Release).
- GALLERY EXTRACTION (2026-07-20): extracted Aurelia into the ComposeGallery as `gallery/ScenesFlourish.h` (FlourishScene, scaled to kSceneSize 900×640, registered in GalleryScenes.h kScenes+makeScene) — reuses OrnamentKit (makeCarvedFrame/scallopOutline/taperedStroke/appendSpiral/drawDiamond) so it's far shorter than the sketch. Factored the reusable STATIC border into `gallery/FlourishKit.h` (FlourishStyle palette, acanthusLeaf/flourishVine element-stamp, beadChain/giltDash PathFormats, flourishParchment [muted-noise], flourishCard chainable panel) shared by BOTH the scene and the particle posts. Also upgraded `gallery/ScenesScale.h` UiParticleScene: now TWO instanced tiers (820 small chips + 30 big multi-paragraph POSTS in three border languages — flourish/carved-nine-slice/plain-dark), each tier ONE drawAtlas over its own EnTT SoA registry (~9ms, 106fps; still instances 3 / 1 picture). Verify: `cmake --build build --config Release --target ComposeGallery` then `./build/bin/Release/ComposeGallery --headless <dir>` writes gallery_<name>.png + FPS table. GALLERY-ONLY GOTCHA: the Qt app defines `emit` as a macro (signal syntax) → a method named `emit(...)` mangles to `void (...)` and fails to parse; name draw/particle methods anything else (used `drawTier`). SkSize::width()/height() are NOT constexpr (can't init `constexpr float kW = kSceneSize.width()`).
- SKETCHES **ARE** GALLERY SCENES (2026-07-22, commit b1137f2). A sketch
  compiled with `SIGIL_SKETCH_STATIC="<file stem>"` registers a factory
  (`sketch::findStaticSketch(key)`) instead of exporting the dylib entry
  points; `SigilSketchStudies` (sketch/CMakeLists.txt) builds every study
  that way and ComposeGallery links it, so the registry is 22 catalog
  scenes + 23 sketches = 45, in collapsible folders with a filter. Must
  be an OBJECT library — a STATIC archive drops a registration nothing
  references. Add a sketch to the gallery = one line in
  `SIGIL_SKETCH_STUDIES` + one row in `gallery/GalleryStudies.h`
  (a test asserts those two agree BOTH ways). Consequences: (1)
  `Scene::canvasSize()/background()` are now per-scene and only valid
  AFTER setup(), so nothing downstream of makeScene() may assume
  kSceneSize; (2) a statically linked sketch shares the HOST's Skia, so
  the gallery does not exercise the split-Skia rule —
  `compose_sketch_stock` (the dylib path) is still the only guard.
- `ComposeGallery --shot <png> [--scene ...]` captures the APP (sidebar,
  folders, metrics), vs `--headless` which captures the scene. Gotcha
  worth keeping: `QQuickWindow::grabWindow()` re-renders the EXISTING
  scene-graph node — call `QQuickItem::update()` on the view first or
  `synchronize()` never runs and the metrics panel reports pre-activation
  values forever.
- SKETCH GOTCHAS learned authoring it: gallery headers (OrnamentKit.h etc.) are NOT on the sketch include path (they pull gallery/GalleryCore.h) — port their free fns inline over public Skia; `<sigilcompose/Shapes.h|Layouts.h|Routers.h>` are NOT auto-included by Sketch.h. `stack()` children are absolute-by-default → a bare stack measures 0 and won't flex-center; wrap each overlapped child in its own inset(0) column w/ alignItems+justify Center. A custom() leaf reading a bound Output must compute from `output.value()` INSIDE the paint program (Cache::None) — capturing the value at describe() time freezes it. choreograph `easeOutBack` is 2-arg (t,s) → NOT a valid single-arg EaseFn; use `&ch::easeOutQuint`. `with(value,{ms})` wraps the Fill for `.fill()`, not the color inside Fill::color. SkShaders::MakeFractalNoise is COLORED (rainbow speckle) — mute toward gray before soft-light for parchment.

2026-08-31: ComposeSketch is GONE — replaced by Sketchbook (src/sketch/, SigilSketch). `Sketchbook --list`, `--sketch <substr>`, `--headless <outdir> [--gpu]`, `<file.cpp>` for live editing; 2D = Sketch (canvas prelude), 3D = Set (set prelude), sketches live in src/sketch/sketches/ one file per scene and are globbed.

DIRECTORY SKETCHES (user 2026-09-02): sketches/<stem>/ with <stem>.cpp
as the entry plus any .cpp/.h beside it, compiled as ONE dylib and
watched as a directory; a bare <stem>.cpp stays valid; data tables go
to assets/ or generated headers. Shared non-library modules live in
sketches/shared/ (on the sketch include path, not globbed); anything a
library should own is promoted from there. Sibling headers already
work (quoted include; edits trigger a rebuild since ed02eb7f). Host
change brief: scratchpad/sketch-modules/BRIEF.md; runs after the
measure/encode agent (it touches sketch/live/Host.cpp).

2026-09-02 (user): "help me identify extraction potential and also
think of sketches we should implement. I am ok with you implementing
sketches that show library capabilities and brevity. We should have
every feature demo-ed somehow." → CURATION.md gains (A) extraction
candidates from sketches against the current libraries and (B) a
feature→sketch coverage matrix with a proposed brief capability sketch
per uncovered feature (†names). Agents MAY write capability sketches
(brief, one capability each); visual/taste sketches remain the user's.
User (same message thread): 'That implementation isn't now. We are planning.' → CURATION.md is a PLAN; no sketch is written until the user calls the sketch pass.
