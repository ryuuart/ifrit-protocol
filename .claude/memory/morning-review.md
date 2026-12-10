---
name: morning-review
description: "Decisions made autonomously overnight (2026-08-30) while the user slept — each with the choice taken, the alternative, and where it landed; the user reviews these first thing"
metadata: 
  node_type: memory
  type: project
  originSessionId: a4a607cf-2ea4-43a9-a67d-6085fd385c4a
  modified: 2026-08-30T07:46:20.284Z
---

Standing instruction (user, 2026-08-30 night): "Keep on going and don't
stop. Don't wait for me to make a decision; keep a list going then when
I wake up, I'll go over them as we patch things. After you finish the
campaign, you can go ahead and finish the SigilWorld rewrite too."

Decisions taken without the user (newest last; each: what, why, where):

1. Atlas packer = `stb_rect_pack` from vcpkg's `stb` port — rectpack2d
   does not exist as a vcpkg port. (material/texture)
2. `Boost::pfr` linked PUBLIC on SigilMaterialCore — Params.h instantiates
   reflection in consumer TUs; header-only, no ABI. (material/core)
3. Frame inputs keep compose's uniform spellings uTime/uResolution/
   uContentScale/uWorld, appended after the params. (material/core)

4. `material::Leaf` — a seam in SigilMaterialCore for backend-bound
   children (a material slot holds a Material OR a Leaf; `Texture` is the
   one Leaf type; the Skia backend binds it as an image shader). Added
   by the agent because textures need a child that is not a recipe.
   Alternative: textures as recipes with an image param. (material/core)
5. `bevelNormals()` returns a Texture already placed at its bounds (the
   old origin argument is gone); glass's `reflect` param renamed
   `reflection` (shadowed an SkSL builtin). (material/texture, kit)
6. Params field names double as uniform names by convention; a
   declared uniform a body never reads is dropped silently by SkSL and
   skipped on upload (documented, not guarded). (material/core)
7. Easel deleted; easel_playground / shapeworks_lab / geometry_demo
   rewritten over geometry + material kit + compose — pixels unchanged.

8. `ShaderLeaf` (abstract leaf yielding an SkShader; Texture derives)
   and `Material::set(name, span<const float>)` as a raw uniform door —
   agent additions to make field::noise (Skia's Perlin behind a pass-
   through recipe) and callers that fill one slot themselves work.
   (material/texture, core)
9. `SIGILCOMPOSE_ENABLE_OCIO` → `SIGILMATERIAL_ENABLE_OCIO`, PUBLIC from
   SigilMaterialColor. (material/color)
10. `SigilWeaveShaders` dropped from weave's install/export set because
    it now depends on the material kit — a weave-only package cannot
    carry it. Alternative: keep weave's presets independent (duplicate
    bodies). (sigilweave/shaders)
11. compose keeps `Material::sksl(effect/source)` beside the new
    `Material::recipe(material::Material)` route because fx::pass still
    builds on the raw form — two doors until the text-fx pass becomes a
    recipe too. (compose/core)
12. Compose children of a recipe-backed material that need a paint
    context are snapshotted once (documented at the seam). (compose/core)

13. weave `PaintLayer` holds `std::shared_ptr<const material::Material>`
    compared by pointer identity, and paint shades a material pass
    through a resolver seam (`paint::setMaterialResolver`) that
    SigilWeaveShaders installs from SigilMaterialSkia — keeps style
    header-only and the paint archive renderer-free. Alternative: weave
    links SigilMaterialSkia directly. (sigilweave/style, paint)

14. Seam-extraction plan calls: (a) masks fold into brush — no `mask/`
    feature (Mask.h includes Stroke.h/Shape.h; paint-time work is span
    intersection + a coverage material); (b) `Element` stays a compose
    type over `core::Description<ElementNode>` (renaming would break
    the doc-probe and 700 lines of fluent API for nothing); (c) seams
    (TextPainter, StrokeResolver, MaskResolver) are VALUES carried on
    the description, like `Shape`, not static registrars — a static
    archive drops unreferenced registrars; the resolver slot is excluded
    from equality; (d) DerivePhase is the phase-list registration of
    Derive.cpp, which stays in core; (e) `TextAtRest.cpp` stays in core
    (Yoga measure needs it). (compose/core, sigilcore)

15. SigilSkia facts + defaults (plan, not yet implemented): Skia is
    ALREADY built with Vulkan (registry port: graphite depends on
    vulkan) — memory was stale; Diligent's vcpkg build has NO Metal
    backend (DILIGENT_NO_METAL=ON) and no attach-to-existing-VkDevice
    path → on Apple the one-device design is "Diligent creates the
    Vulkan device (MoltenVK), Graphite attaches"; Graphite-Metal remains
    for compose/scry/apps; Diligent-on-Metal unsupported. Defaults
    taken: namespace sigil::skia, include root sigilskia/; cross-
    consumer sync = queue order (same VkQueue via LockCommandQueue),
    fences only for CPU readback and Metal (MTLSharedEvent / timeline
    semaphore); deferred destroy at 3 frames in flight; vcpkg lists
    skia `vulkan` explicitly (no rebuild); scry keeps its recorder but
    uses the shared GraphiteContext options (fixes a missing image
    provider). Alternative to weigh: rebuild Diligent with Metal via a
    registry port change (would restore a Metal-only single device).

16. SigilSkia phase 1 (uncommitted until the seam commit lands):
    headers at <sigilskia/graphite/…>, <sigilskia/qt/…> (feature
    paths, not flat); Qt entry points are free functions
    (createGraphiteContext(QRhi*), wrapTexture); the Vulkan Graphite
    path is now Qt-free and compiled on macOS (two latent errors fixed;
    no runtime host yet); two transitional global-name shim headers
    (SkiaGraphiteContext/SkiaOffscreenSurface as final subclasses)
    remain until four compose gallery/sketch files switch includes;
    vcpkg lists skia `vulkan` explicitly (no rebuild). (skia)

17. SigilSkia device feature: GraphiteContext::create(GpuDevice&) is
    defined in the device feature (graphite must not depend on device);
    backends behind a private virtual DeviceBackend interface;
    destroy() stales the handle at once and retires the native object at
    frame+3; waitCpu polls MTLSharedEvent.signaledValue at 50 µs (no
    listener queue); adopt() never frees, importNative(borrowed) is the
    default; Vulkan createOwned/adopt return null with a diagnostic
    until the Vulkan bring-up phase. (skia/device)

18. scry now REQUIRES SigilSkia (the directory returns with a status
    message without it; previously only the GPU targets were
    conditional); WebEngineConfig takes GpuDevice* + optional
    GraphiteContext*; textures are TextureHandle everywhere. scry_bench
    is still unseeded in the bench baseline (13 rows NEW; six read 0 in
    the ledger's CPU-mode run) — seed or exclude is your call. (scry)

19. SigilCore (180db5b): reconcile Stats are plain int64 fields with
    report(measure::Counters&) — a string-keyed counter per described
    node would cost the bench band; Reconciler<Host,Node,Desc> takes
    Node/Desc explicitly (host holds it while incomplete), the host
    concept is static_asserted inside members; Desc is a pointer-like
    handle by contract; Phase runner takes a settle callable and
    returns rounds; LaneFamily stays a compose enum (core lanes
    templated on it); compose Env.h/Erased.h kept as thin forwards
    because brush/shape/text headers include them. (core, compose)

20. Vulkan device backend (e538276): Vulkan entry points resolved at
    run time via vkGetInstanceProcAddr — nothing links Vulkan, volk NOT
    duplicated (it lives only in world/ for Diligent; consolidation is
    one file later); loader found by platform search or
    SIGILSKIA_VULKAN_LIBRARY, MoltenVK ICD hinted on macOS when the
    environment names none; createOwned/adopt report refusals through
    an optional std::string* instead of stderr; graphite's Vulkan wrap
    had a real bug (unset sample/mip state, missing input-attachment
    usage) — fixed. This machine has MoltenVK, so the Vulkan test arms
    run for real. (skia/device, skia/graphite)

21. Skia phase 3 (1ecce92): compose's GpuImage.h turned out to be
    canvas-level compatibility draws (lattice/atlas over Graphite) with
    no texture in it — left untouched; the device vocabulary landed in
    the compose GPU test/bench harnesses instead (Metal-specific bench
    support deleted, no framework link). OffscreenSurface's handle
    forms are defined in the device feature. No readback primitive was
    added to GpuDevice (none existed; not invented). (skia, compose)

22. World kernels = build-time Slang generation (spike: 0-ulp parity;
    vcpkg shader-slang 2026.7.1; three float flags pinned; portable
    subset + shim). World design draft at scratchpad/world-rewrite/
    DESIGN.md with 10 open questions, recommended defaults taken.

23. Geometry tiering (8a42395): `pop` stays a scope struct so
    mesh::pop:: spells the directory; toSkM44 went to camera; Light
    stayed with the painter; Camera links Mesh (faceCamera uses
    Vec.h's basis; view/projection built from SkM44 to keep bits);
    render feature = Painter.h + Runtime.h; Erased<Ops> duplicated
    locally in Runtime.h (geometry sits below core); pop::Runtime
    deferred. (geometry)

24. Sweep (93e28c3): profiles are UNIT-sized with SweepOptions::scale
    (a radius inside the profile changes rounding); profile::circle
    returns sides+1 points, open, because tube's seam vertex is
    sin(2π) ≠ 0; Normals::{Radial,Frame,Geometric} keep the three old
    behaviours reachable; banner = hangFrames rail; pop::cookSweep
    alone moves by one rounding step (offset assembled before the
    position; no ledger scene uses it). (geometry)

25. SigilCoreCache (ea9fb40): core policy = Auto/Always/Never; compose's
    Picture/Texture/Group tiers stay compose-side (same proof answer,
    different artefact), Group = Always + holdSubtree; only the picture
    tier implements BakeOps for now; worldUnderMotion folded into
    memoOpaque (equivalent). Gallery headless stats are NOT a valid
    oracle (time-budgeted frame counts) — test assertions + plate
    hashes were used instead. (core, compose)

26. World step 1 (52b572c): world::Material stays a struct behind a
    TRANSITIONAL adapter (Adapt.h) rather than a wrapper — deleted at
    step 4; the packed-ORM slot rule exists twice until then (kit canon
    + World's TextureSet::fill); every surface slot dressed with a
    neutral one-pixel fill (unbound SkSL child = paint colour) with
    kit::map as the door; Writer::sun(Lighting) removed (one light()
    door); spot lights write as UsdLuxSphereLight + sigil:cone attrs;
    world_bench left unseeded (no GPU rows in the baseline). (material,
    world, usd)

27. pop::Runtime + poseAlong (8aa91da): executor surface is cook
    alone (mesh/sweep sinks are CPU over the cooked cloud); runtime
    passed as trailing default, not Chain::runtime (Chain is a
    vector); capability check in the cook door so every runtime
    errors identically; no curve::Pose3 (Frame3 already is one);
    path::Pose fixes the 2D normal convention (tangent turned right
    of travel, y-down); World's Animation.h mapping line recorded in
    the agent report — CameraPath dies at step 4 anyway. (geometry,
    compose)

28. World step 4 (12e1986): no SigilWorld umbrella target until more
    than one feature is worth gathering; Device API minimal (no
    backendName); world_diligent_test links DiligentCore to prove
    Diligent still drives the device; the old GPU sweep/pop kernels
    were deleted with shaders/ (recoverable at 8aa91da) — step 7
    re-earns them from material recipe bodies; a mixed commit was
    re-cut into 4d4e943 + 12e1986 after staged deletions leaked.
    (world)

29. World step 5: ElementNode is public (a reconcile host reads
    descriptions; scene/ is a separate target); no light-intensity
    lane (plain float until light/ grows binding at step 8); world::
    Mesh/Cloud/… are type aliases, and mesh()/light()/camera() exist
    only as Element verbs; the bake asks volatileAbove (a moving
    node cannot replay its own placement — caught by test); one bake
    per settled root; along() takes spline-unit distance; windowed
    chains resolve a different resource key per frame (honest — it
    is different geometry); CPU-tier surface reads a recipe's
    baseColor field when declared, else the painter default. (world)

30. World step 6: Frame converts implicitly from Element (one render
    door); Scene::render(const Frame&) replaces the Element overload;
    Subject::ancestorKeys widened to span<const string>; the plan is
    rebuilt every render (256 passes ≈ 0.29 ms, benched); draw() with
    passes is a blit of the presented resource; readbacks delivered at
    the next render so code cannot depend on device-free timing.
    (world)

31. World step 7 (88de294): recipe bodies compile at RUN time through
    libslang (a body is a value in memory; the build-time slangc lane
    validates modules and embeds text); variant = one lit bit — vertex
    layout and blend are documented non-axes; no queue lock in the
    executor (Diligent takes it inside submissions); previous()
    rotates at BEGIN frame; --gpu studies fail rather than fall back;
    the agent once configured in-source via a bad preset (4 GB vcpkg
    install into the source tree — cleaned up, real build untouched).
    (world, material)

32. World step 8 (5e951cd): compose::texture takes a FontContext&
    (no process default exists); material_lab generates its texture
    set in-process (a plate is a function of the declaration, not the
    filesystem); Sampling::filter dropped (nobody read it — FINDINGS
    entry holds the closing test); kit::unlit reaches no body (lit is
    per pass; FINDINGS); deviceImage() is an optional TextureSource
    member SigilMaterial carries unexamined; a fifth study key_light
    added (bound light lanes). CAMPAIGN + REWRITE COMPLETE. (world,
    compose, material)

33. One door (2e5695e): Material::withRecipe and legal empty params
    structs added to material core for the pass conversion; pass
    compares by material value equality (was effect pointer);
    compile-error line-offset hint replaced by a stated constraint;
    a dead field on a pass recipe warns once per unit count
    (deliberate). Warn-once flushed nothing tree-wide. (compose,
    material)

34. Final gate + merge (dbfcf16): sanitizer trees must run ONE AT A
    TIME on this disk (each 10–13 GB); build-xcode/ (1.7 GB, stale)
    and build-coverage/ (484 MB, stale) are deletable; the ledger
    temp-leak and the Swift-TU tidy abort were real defects fixed in
    the gate. TSan's two vendor races remain the only accepted
    findings.

(The review is complete; the branch is merged.)

**How to apply:** review each entry, approve or ask for a change; the
commits are on `sigil/library-granularity` and each entry names its
library so it can be found. Related: [[granularity-campaign-progress]],
[[sigilworld-rewrite]].
