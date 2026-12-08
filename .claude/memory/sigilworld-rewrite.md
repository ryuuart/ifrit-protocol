---
name: sigilworld-rewrite
description: "First-principles redesign of SigilWorld agreed in outline 2026-08-29 — one Compose-style Element model over Diligent, seams not enums, kit catalogs, shared GpuDevice for zero-copy Compose textures; two decisions pending"
metadata: 
  node_type: memory
  type: project
  originSessionId: a4a607cf-2ea4-43a9-a67d-6085fd385c4a
  modified: 2026-08-29T21:44:30.307Z
---

Audit (2026-08-29) of SigilWorld (src/common/world, ~14.5k lines,
World.cpp 3,183 with render() at 530, WorldTest.cpp one 4,298-line TU):
- Four write paths onto the same EnTT components — imperative
  `World::place`, `Scene.h` reconciler (key-path strings), `Easel.h`
  fluent (FNV byte hashes), `Animation.h` (six Animated* components) —
  and a public raw `entt::registry`; conflicts handled by a runtime
  warning (`Scene.h warnIfOutranked`). Three identity schemes.
- No seam grammar: Mask is a closed 5-value enum, Material a fixed PBR
  struct, pop::Op a variant whose index order is ABI against a pipeline
  table; the HLSL shader is a 660-line string literal in World.cpp;
  Diligent is PRIVATE with no escape hatch.
- Re-owns lower libraries: second Pop executor (pop.slang, 19 kernels),
  third material vocabulary, own animation resolver, own Vulkan bring-up
  + vendored volk (ignores common/skia), TextureSet filename classifier,
  no image decoder. Compose→World textures are a full CPU round trip
  (snapshot → raster → readPixels → CreateTexture) and readback the same.

Design the user endorsed in outline (first principles: Compose grammar +
React-Three-Fiber feel, declared escape hatches, GPU-mapped Compose
textures):
1. One authoring model: `world::Element` description values (mesh,
   stamps, chain, light, camera, group — NO panel: a quad is
   geometry::mesh::plane with an ordinary material), keyed, comparable, COW,
   reconciled; EnTT internal like Yoga is to Compose; animation via
   `bind()` paint-only. Animation.h/Scene.h/Easel.h go away.
2. Seams not enums: Recipe (materials — no MaterialModel type), Operator, Light, Camera,
   Generator as concept + type-erased comparable values; PBR, the mask
   catalog, the pop kernels, sweep, stamps live in SigilWorldKit.
3. One GPU device (SigilSkia `GpuDevice`) shared by Graphite and
   Diligent. Compose textures are a **material::Texture** value =
   TextureSource seam (image | TextureSet role | compose element via
   `compose::texture(element, size)` | custom) + sampling (repeat,
   atlas().cell(bind(i)), uv matrix). The compose source owns a Graphite
   surface on the shared device and bumps a version only when its
   reconcile painted; renderers rebind on version change; fence/
   MTLSharedEvent ordering inside SigilSkia. Same value replaces
   Compose's image()/snapshot-tile round trip and Instances' Atlas.
   User (2026-08-29): "treat compose like a texture"; no API branching.
4. Two declarative values per frame: `world::Frame` = scene Element
   tree (spatial things only) + an ordered pass list + readbacks. Passes
   are NEVER scene children (user found that confusing; correct — a pass
   is a stage of making the frame, the 3D analogue of Compose's
   Composer::setView stack). `world::pass(name).reads/.writes/.body(
   GpuPass&)`: declared resources → the frame graph orders passes,
   inserts per-backend barriers, aliases transients; the body gets
   Diligent's context, the frame's targets and a read-only extracted
   scene view. Other hatches: a `Generator` seam value with `cook(
   GpuGenerate&)` (GPU-built geometry, identity-forming fields);
   `importNative` foreign textures; declared `readback` with a next-frame
   callback; `shader`/recipe bodies via SigilMaterial. Render-to-texture
   of a subtree is a TextureSource (`world::texture(subtree, cam, size)`),
   not a pass. Selection: elements carry tags; `pass(...).only(sel)`
   (sel::tag/key/under/material, composable like Compose's Selector)
   filters what a pass sees and paints — realised as an id-buffer mask,
   or a second tag-culled scene pass into its own target, or a re-draw
   of the selection with a variant material, chosen by what the pass
   declared. Cross-frame effects = a pass declaring it reads its own
   previous output. (User's "some passes influence some objects".)
Keep as mechanisms: GPU pop cook + head/span window slide,
`Material::over(material, mask, blend)`, variant↔pipeline static_assert
discipline, Stack px-per-unit, device-free animation resolve, Stats cost
assertion, volk/MoltenVK shim (→ SigilSkia).

**Decided 2026-08-29:** World is a REWRITE (not a refactor); its sound
principles lift into SigilMaterial / SigilMotion / SigilGeometry first.
GPU backends: NOT a single choice — SigilSkia exposes a backend-
independent interface (device/queue/texture/buffer/pipeline + native
handle export) with Vulkan (MoltenVK) and Metal as parallel paths;
"we use Vulkan where we want Vulkan, Metal where we want Metal". Study
other declarative engines/scene graphs (R3F reconciler, Bevy render
phases, frame graphs, Diligent/wgpu/sokol handle models, material-as-
value systems) before designing — research delegated 2026-08-29.
CORRECTION 2026-08-30: Skia IS built with Vulkan (registry port);
Diligent vcpkg has no Metal backend and cannot attach to an existing
VkDevice → Diligent creates the Vulkan device, Graphite attaches; the
SigilSkia plan (task adbe3be9…) has the 7-commit sequence.
Machine facts: molten-vk 1.4.2 + vulkan-loader/headers installed via
brew (/opt/homebrew/lib/libMoltenVK.dylib); world_test's 88 device
tests RUN (no skips). vcpkg skia is built with features
graphite+metal(osx) only — Graphite-on-Vulkan needs the skia `vulkan`
feature added to vcpkg.json (a Skia rebuild, vcpkg handles it). The user
offered to install anything vcpkg cannot.

Research (2026-08-29) — strategies to adopt, ranked:
1. R3F's args-vs-props boundary: each Element declares which fields are
   identity-forming (rebuild) vs mutable in place (reconciler.tsx,
   r3f docs "objects").
2. Bevy's extract: ONE crossing from the value tree to retained GPU
   state each frame; render code never reads the scene.
3. Pass = declared reads/writes + lambda body; a small frame graph of
   ours (Diligent has none) owns barriers/aliasing on Vulkan AND Metal
   (Frostbite FrameGraph GDC17, Granite blog). This is the escape-hatch
   shape.
4. Material = definition + params value with the params struct as the
   published ABI; pipeline cache keyed by (definition, mesh layout,
   variant) (Filament .mat, Bevy AsBindGroup); custom HLSL for a fixed
   material() slot, cross-compiled once by Diligent to SPIR-V/MSL.
5. Index+generation value handles with importNative/exportNative per
   backend (sokol; Diligent IRenderDeviceVk::CreateTextureFromVulkanImage,
   IRenderDeviceMtl::CreateTextureFromMtlResource; NVRHI).
6. Skia interop: Graphite BackendTexture (MakeVulkan/MakeMetal,
   SkSurfaces::WrapBackendTexture) ↔ Diligent CreateTextureFrom*, synced
   by a shared timeline fence (CreateFenceFromVulkanResource) /
   MTLSharedEvent. Same code on both paths; only import fns differ.
7. R3F `attach` slot-children so materials/uniforms/geometry live in the
   one tree (non-node values as children by slot).
8. Animation as property bindings sampled at reconcile (Godot NodePath
   tracks/Tween, Bevy animated_field) — no second write path.
Anti-patterns: any imperative write path outside reconcile; backend-
specific shader/barrier code in user seams; subclass-per-node/material.
Also: Godot's RenderingServer/RenderingDevice split (drop one level, not
out); TouchDesigner's typed operator families + CHOP exports as the
creative-coding surface model; Cinder's geom::Source lazy pipelines.

Compose disciplines to carry into World (2026-08-29): declared
volatility → cache tiers (bake static subtrees); phase order with a
derive phase after layout/extract (relationships read resolved
transforms); env::Provide for inherited render state; memo over
comparable props; relationships as elements (light tracks mesh, camera
orbits group, ribbon spans props); "silent no-op is the largest trap" →
describe-time warnings naming the key for every seam mismatch; exactly
two write paths (describe, bind — bind never changes structure); Stats
cost assertions extended to uploads/dispatches/pipeline switches; kit
boundary proven by a public-include-only build + negative-control TU;
a readback-based plate ledger from day one; capstone/stress studies
written first as acceptance sketches; README compile-checked. Most are
properties of a reconciled tree, not of 2D → shared core candidate.

Shared reconciler core (agreed in outline 2026-08-29): extract Compose's
reconciler (Reconcile.cpp/ComposeInternal.h ElementNode) into a
policy-parameterised core — keyed comparable COW description values
with declared identity fields, keyed reconcile + retained store, the
two write paths with bind sampling motion lanes, host-declared phases
with convergence, memo, env::Provide, selectors, volatility → cache
hints, Stats, seam machinery. NO Node base class, NO virtual draw — the
host supplies payload type + phase functions (react-reconciler host
config shape). Deps: core → SigilMotion only; Compose and World → core.
Extract with Compose as first host, prove with World as second; do it
after compose's own library split (step 6). Name pending (candidates:
SigilReconcile, SigilTree, SigilScribe).

SigilCoreReconcile feasibility (code-checked 2026-08-29): GOOD GLUE with
caveats. Moves verbatim: COW handle (Compose.cpp:39), patchChildren
keyed+positional (Reconcile.cpp:933-1040), memo (642-669), env (Env.h),
lane resolve/retarget (Transitions.cpp:29-108), comparators, reconcile
Stats. Entangled (the work): patch() (Reconcile.cpp:763-931) mixes core
with Yoga/text/zIndex; patchChildren knows Yoga; mount() allocs Yoga;
prune calls markPaintDirtyUp (Skia caches); transitions enumerate lanes
via kSlotSpecs. Host ops: identityEqual/propsEqual, create, patch,
rebuild (identity change keeps handle+lanes — World lacks this today:
Scene.cpp destroys entity+lanes on mesh change), destroy(handle, frame)
(host retire queue), reorder, remountRequired, invalidate, lanes(desc),
phases() (name, fn→changed, maxRounds; Compose's runner is hard-coded
today). Caveats: (1) split patch() inside Compose first as pure
refactor, oracle = stats().patchedNodes + field-pin tests; (2) Compose
answers identityEqual = always; (3) core owns tree skeleton + key
index, hosts hold handles (Instance*/entt::entity), invalidate is the
only upward signal; (4) volatility roles, scalar-release memo, cache
tiers, text Selector stay in Compose.

Round 2026-08-29 (late): **SigilMeasure** — new std-only foundation for
frame timers, rolling stats/percentiles, named counters, the Stats cost-
assertion pattern, the Check/report table; benches and the ledger use
it. **Material::over and MaterialModel live in SigilMaterial** (Compose's
blend stacks are the same mechanism). **No shared shader source** (spike
dropped). **World's kit dissolves upstream**: pbr/unlit/mask catalog →
SigilMaterial kit; pop kernels, sweep, stamps → SigilGeometry (a
`SigilGeometryPopGpu` target linking SigilSkia + Diligent beside the CPU
executor; one chain language, two executors, parity static_assert);
cameras already geometry; only stock Lights stay in World. World =
engine + seams. **Camera motion path** = a shared "pose along a curve"
value in SigilGeometry (Contour 2D / Curves 3D, position+tangent+frame
at arc length) used by Compose's MotionPath and `world::camera.along(
spline, bind(t))` — World's CameraPath in Animation.h is retired.
**spanAxis/variation**: fold spanAxis into spanStyle (kernel picks draw-
time axis vs reshape by advance-invariance); user-facing verb goes away;
"variation" rename only concerns TextEffect::axis and fx::axisSweep now.

Consolidation map from the sketches (2026-08-29): sweeps/ribbons (4
impls) → one geometry sweep generator, CPU+GPU executors; stamps/
instancing (4) → one geometry instancing value (cloud + stamp + lanes),
rendered by Compose or World, atlas via material::Atlas; groups/masks/
selection (geo_groups, compose Region/Gate, World tags) → SigilCore
selection; lit 2D surfaces (LayerStyles bevel, geometry bevel-normals,
World PBR) → SigilMaterial recipes; motion along a loop (head/span,
marquee, MotionPath) → geometry pose-along-curve + motion window lane;
yarn marquee → compose::texture on a swept mesh, later glyph instances;
both Easels die; geometry::space stays as a CPU host of World's Frame
(3D plate ledger CPU tier, 2.5D compose without a device); compose
Scatter/Pattern brushes = instances along a contour.

CPU/GPU parity (2026-08-29): (1) grammar declared once (pop::Op +
reflected params; GPU uniform layout generated from the same struct),
executors registered against it; (2) SINGLE-SOURCE compute kernels in
Slang using its CPU (host-callable C++) target — spike early; if it
holds, the CPU Pop executor is generated, not hand-kept (materials
remain per-target; compute is ours on both sides); (3) executors
declare capability; unsupported op = describe-time error naming op +
target; (4) a conformance suite (chains/sweeps/instancing with expected
lanes, stated tolerances, bit-exact noise) run against every executor;
(5) 3D plate ledger with geometry::space as the CPU tier. Rule: no
backend-specific value types in any description.

Shader layout (2026-08-29): compute side follows practice (sigilspline
module + import; shared WorldShaderParams.h with __cplusplus branch;
offline SPIR-V). Divergences to fix in the rewrite: pop.slang is one
442-line file with 14 entries over 8 global buffers → one module per
concern + IOperator interface/generics so the C++ op table and kernel
set are one list; untyped PopParamsData float4 a..m → typed per-op
params (uniform / ParameterBlock<T>), same reflected-ABI discipline as
recipes; the 660-line HLSL string in World.cpp → surface/lighting/
material/vertex .slang modules, offline-compiled; hand-mirrored binding
structs → Slang reflection or the shared header; add a Metal target.

**Why:** the user finds World "stitched together and discordant" with
Compose; wants creative-coding declarative 3D with imperative escape
hatches and GPU-accelerated Compose textures.
**How to apply:** do not add to the current World APIs; any World work
goes through the Element model. Related: [[library-granularity-campaign]].

Runtime rule (user 2026-08-30): no `*Cpu`/`*Gpu` targets or namespaces anywhere; a runtime/executor is a seam VALUE (Erased<Ops>) configured on the operation; GPU executors are supplied by features that link SigilSkia and register the value, keeping deps downward. Applies to geometry render/pop and to World's passes/kernels.

DESIGN DRAFT (2026-08-30): scratchpad/world-rewrite/DESIGN.md (session a4a607cf; copy into src/common/world/README.md when the rewrite starts). Tree: element/ light/ frame/ graph/ scene/ diligent/ kit/ testing/ (namespaces: currency features in sigil::world; graph/diligent/light/kit sub-namespaced). Migration: (1) over/mask catalog/texture-set classifier → SigilMaterial + SigilUsdWrite retargeted (the ONLY library consumer of SigilWorld); (2) pop GPU kernels/sweep/stamps → geometry behind pop::Runtime + curve::sweep, camera path → pose-along-curve; (3) Vulkan bring-up + volk → SigilSkiaDevice, Diligent creates device, GpuDevice::adopt; (4) DELETE old World; (5) element/+scene/ on SigilCoreReconcile, CPU only via render::Runtime::cpu(); (6) frame/+graph/; (7) diligent/; (8) compose::texture, light/, kit/, studies, ledger. Open questions with recommended defaults (taken unless the user objects): delete at step 4; Diligent creates the device; Metal 3D unsupported (stated); kernels = build-time Slang→C++ pending the spike else hand-kept executor + conformance suite; remountRequired always false; selection realisation inferred with override; reuse compose Cache vocabulary; compose::texture lives in a compose feature linking SigilSkia.

SLANG SPIKE VERDICT (2026-08-30, scratchpad/slang-spike): FEASIBLE, 0-ulp parity CPU/Metal/SPIR-V for pop + SDF kernels. Decision taken: build-time generation (`slangc -target cpp/metal/spirv`, one invocation) from `shader-slang` vcpkg port 2026.7.1 (already installed at the baseline; strip libslang-llvm.dylib). Pin: clang `-ffp-contract=off`, metal `-fmetal-math-mode=safe -ffp-contract=off`, `MVK_CONFIG_FAST_MATH_ENABLED=0`. Kernels in a portable subset + shim module (sqrtP via precise::sqrt, dotP, mixP, smoothstepP, polynomial sinP). Gap: no NoContraction in Slang SPIR-V → post-pass. Runtime JIT unavailable on arm64 macOS. Also gives SigilMaterial a second Target (Slang) beside SkSL.

USER DECISIONS 2026-08-30 on the design's open questions: (1) delete old World at step 4 — yes; (2) Diligent creates the device — yes; (3) "we are gonna drive with Vulkan" — Metal 3D unsupported; (4) build-time Slang — approved, may revisit; (6) scene/ — yes; (9) reuse Cache vocabulary — yes, asked whether SigilCoreCache should exist (proposed: policy enum + settledness proof + Bake seam; awaiting confirmation); (5,7,8) elaborations sent (currency-in-library-namespace rule; no remounts, kind change keeps entity+lanes; selection realised cull/mask/variant inferred from pass kind with .realise override); (10) compose stays VISIBLE to the author (sketch links both, material::Texture is the meeting type); World never links compose — awaiting confirmation.

DECISIONS 2026-08-30 (round 2): (5) currency-in-library-namespace rule accepted (world::Element/Frame; graph/diligent/light/kit sub-namespaced) — "don't need to be strict". (7) REFRAMED after user called XY: World separates three lifetimes — node (key + lanes + entt::entity, ends when the key leaves the tree), GPU resources (content-keyed resource store: geometry shape / material variant, refcounted, deferred destroy), host handle (with the node). A geometry-slot change = re-resolve resource key, drop old ref; remount is meaningless, `kind` enum dissolves into the slot's value type; lanes on material params survive a recipe swap iff the param name exists in the new recipe. Ancestor note: core could carry node-owned vs slot-owned state so compose keeps lanes across Text→Box (later). (8) cull/mask/variant inference with .realise override — "good start". (9) SigilCoreCache — YES (policy enum + settledness proof + Bake seam; compose first host); (10) YES: compose::texture in a compose feature linking SigilSkia; World never links compose; author links both.

REWRITE COMPLETE 2026-08-31: steps 1–8 all committed (52b572c, f4d10f3, 12e1986, 5e908c6, 90c87f8, 88de294, 5e951cd). The design doc at scratchpad/world-rewrite/DESIGN.md matches what was built; world/README.md is the canon now.

2026-09-01 user report: Set sketches clip and are offset on HiDPI in the LIVE host (DPR handling of the Set kind), material_lab shows no materials in the app (device path differs from headless world-gpu), and the old world_demo content (avocado stamps, dart along a loop, panels, lights, deformed clouds, USD export) was never re-earned as sets. One agent on all three; demo content recoverable at 12e1986^.
e93dc1d: Set viewport = frame extent (was canvas base layer — window letterbox magnified sets off-screen); SetSession forms at canvas scale (DPR); Sketchbook brings up the device by default (--no-gpu escape); device geometry pass honoured filter but not tile (clamp smear = "no material"); five demo sets re-earned (scattered_model, dart_flight, panel_console, lantern_room, deformed_cloud); world tier = 10. Pre-existing: first_light/glow_trail fail the 60 fps gate on the CPU executor (stamped solids) — user: CONVERT to flakes (agent launched).
material_lab "still broken" (2026-09-01): TWO more causes — live orbit seeds from default yaw not the declared camera (cards edge-on); and the lab's looks (over stacks, glass, emissive) had SkSL bodies only, so the device tier drew flat colours and the CPU tier is albedo-only by design — the study asked for what 3D never had. Agent: orbit seeded from the declared camera; over gets a Slang body; lab rewritten around normal/rough-metal maps, emissive, stacked over, tiled floor; glass only with an honest environment slot.
69edb3bc: orbit seeded from the declared camera (Session::orbit, orbitOf/cameraAt inverse pair; host lens wins on the device path via a wrapping node); over() composes a recipe from its operands (prefix defines + namespaces; per-pixel terms mixed by coverage); kit masks gain Slang bodies; material_lab = plain/stacked/bumped/ORM-sweep/emissive on leaned shallow cylinders, ceiling (10,192) stated as the study whose tiers are meant to disagree; glass waits on an environment slot (world README "what is coming"). Round: full-tier sweep running once at the end; then push.

ENVIRONMENT (user 2026-09-01): "we need to support cube maps and hdris somehow. I feel like that's a given for 3d scenes. I'll need some help designing this with you." This is the one gap world/README "What is coming" names (no slot sampled by the reflected view vector; transmission/ior/thickness reach nothing). Ground truth gathered to scratchpad/env-ground-truth.md; DRAFT at scratchpad/world-environment/DESIGN.md (2026-09-01): material::Environment is the ancestor (exists 2D-only: equirect, 9 roughness buckets, wrap-aware blur); cube maps = a SOURCE resampled to equirect; buckets as mip levels of one RGBA16Float texture; environment() Element verb like light(), oriented by the node, intensity lane, one per frame; split-sum specular + glass via env refraction; CPU tier per-vertex same arithmetic; USD dome light. Decisions D1–D6 await the user. Also found: device binds 4 lights vs kBudget 8.

ENVIRONMENT CAMPAIGN LANDED 2026-09-02 (8 commits on
sigil/library-campaigns: 993bf6b3 EnvironmentMap [fromFaces, fromCubeMap
cross/row/column, irradiance 32x16, average, chain, prefilterSize,
withGround]; 69b85c77 Shading.slang terms module [lambert, blinn,
fresnel, environmentBrdf/Specular/Reflection, refraction, attenuate,
emission, occlusion] compiled once by slangc, imported by Surface.slang,
SkSL by stripping; SurfaceParams::chrome/gold/metal/dielectric/glass;
Reflection::SplitSum|Additive; fb869735 skia mipLevels + half-float
pixels; daeea9f4 USD dome light round trip; f5960fce/026b283d/5f70e884
world environmentMap() verb, lanes intensity/emission/diffuse/specular/
roughnessBias/crossfade/backdrop/backdropBlur, extraction, RGBA16Float
9-level binding with own sampler, light cap 8, both tiers shade, sky
pass). DiligentFX NOT used (agent's reasons: PrecomputeCubemaps outputs
cubes vs D1; PBR_Renderer replaces the recipe seam; GenerateMips is not
a prefilter) — USER CONFIRMED 2026-09-02: keep ours, comments state what DiligentFX offers and why it did not serve. FINDINGS: ground projection unread by
any tier; DDS/KTX cube files (DiligentTools TextureLoader). Sketches
reflection_lab written, not built (sketches last).

WORLD PASS LANDED 2026-09-02: 2aad7679 tone mapping = Reinhard on
luminance (DiligentFX ToneMapping.fxh's REINHARD at saturation 1, Rec.709
weights) as toneMap(radiance, exposure) in Shading.slang + the C++ twin;
exposure is a LANE on the environment-map node (Environment::exposure,
kEnvironmentExposure, uTone.x), authored, no auto-exposure; applied in
shade(), Painter.slang (imports Shading), the sky pass, and the host
tier; the unlit build keeps its clip; coverageStyle lit=false. 24d55f5f
DiligentCore Sam_* presets, CreateUniformBuffer, CopyTextureSubresource,
DynamicBuffer ×2, GraphicsPipelineStateCreateInfoX + BS_/RS_ presets;
kept on stated points: panorama sampler, SkBlendMode map, LESS_EQUAL
depth state, PipelineKey map; plate Distance helper de-duplicated (the
audit's ComputeImageDifference row was wrong). EVERY LIT PLATE MOVES
at the refinement pass. FINDINGS: variant re-draw lit on host / unlit
on device. Broken elsewhere at that moment (other agents): compose
typography 'TextSettling' from Composer.h; weave_unicode_bench
lineBreaks call.
