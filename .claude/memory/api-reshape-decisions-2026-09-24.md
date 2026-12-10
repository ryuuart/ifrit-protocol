---
name: api-reshape-decisions-2026-09-24
description: "The owner's DECISIONS so far on the IO/Material/Motion/Data/Media/Measure/Substance/Geometry API reshape (2026-09-24→25): three-tier shape approved; Media (merge shape B), Data and Measure documents stand as the direction; Substance parameters as generated headers accepted; physics = 2D first over Box2D v3 behind a Bodies seam, 3D later through Geometry + POPs; Geometry tier 1 must be re-derived as general operations — later rounds win; read with api-reshape-exploration-2026-09-24"
metadata:
  node_type: memory
  type: project
  originSessionId: ba591369-1bbd-4387-ad69-5a7935bba924
  modified: 2026-09-25T04:32:31.050Z
---

Chronological; a later line supersedes an earlier one. Reports live under
`reports/2026-09-24-api-reshape/`. Background: [[api-reshape-exploration-2026-09-24]].

1. **Shape (2026-09-24, IO samples v1 rejected):** every library surface is THREE TIERS —
   [[three-tier-api-shape]]. The IO tier-1 screen (`hub.listen/read/text/load<T>/replay/publish/
   subscribe`, `feed.latest/receive/send/record/state`) was approved verbatim; the hub stays
   spelled at the call site.
2. **anime.js v4 is the front-end model for Motion** (owner named it); the owner then asked whether
   the SOURCE had been read (it had not) → `animejs-study.md` (source-level) amends the proposal.
3. **Scope additions (owner):** SigilImage + SigilVideo MERGE as **SigilMedia** with the two as
   sub-libraries; SigilMeasure audited for practical sketch use; SigilSubstance integrated into
   Material's reshape; SigilGeometry added.
4. **Approved as the direction ("look good"):** `media-audit.md` + `media-samples-v2.md` (merge shape
   B: one flat `media::` vocabulary over two sub-library targets), `data-samples-v2.md`,
   `measure-audit.md` (keep Measure and grow it; statistics live there, Data keeps scales),
   `substance-audit.md` including §4b Parameters (a generated `<stem>.substance.h` per `.sbsar` as
   tier 1, keyed form + enumerable description + a kit::controls slider piece as tier 2, `bind` to an
   Animatable for animation).
5. **Physics (owner, after `physics-study.md`):** "if we do 3D, we have to consider SigilGeometry and
   POPs. We should start with the 2D case and be open minded to a potential 3D case." → keep the
   hand-rolled particles/Verlet for the two studies that use them; the 2D bodies case is **Box2D v3**
   (MIT, in the vcpkg baseline, deterministic with FMA off) behind a `Bodies` seam in Motion; a 3D
   case, if it comes, is designed with Geometry's mesh/POP (GPU point operators) rather than as a
   Motion-only feature, Jolt via a registry port being the candidate engine.
6. **Geometry (owner):** the v2 tier 1 has "specific and one-off" points that imply "generalized
   holes" → v3 re-derives tier 1 as ≤ 12 general operations (radial arrangement of a primitive, one
   conic, one path constructor, profile-along-path, a Projection seam, arrange/sampling,
   extrude/revolve/loft, the path algebra) with stock presets where the common line would get longer.

7. **Material (owner, on the v2 samples): "pretty egregious. There's way too many unique materials
   that honestly belong to the study sketches themselves and it's the most confusing considering fills,
   layerstyles, paints, materials, and more. Plus, us wanting to somehow compose and build the material
   up."** → the v3 is a MODEL change: the named looks (chrome, gold, glass, latten, board, CRT, palettes,
   environments…) move into the sketches that use them (a look shared by several unrelated sketches is
   listed for the owner to keep as stock); the library keeps ONE composition model — a material BUILT
   UP from a base (colour/gradient/texture/field/recipe/substance/material) plus a stack of layers
   (source, blend, opacity, mask), a filter stage, decorations, and for World a surface response —
   and Fill/SurfacePaint/skia::Paint/LayerStyle/LayerLook/Effect/TextPaint become pieces of it or go.
   The builder is shown in C++ (designated initialisers and a fluent chain) and Python; Compose's
   fill/ink/layerStyle/filter take pieces of the one model. Reference models: CSS background layers +
   blend modes + filter, Photoshop layer styles, Substance Designer/Blender/MaterialX node graphs,
   Unreal material layers.

8. **Material v3 APPROVED as the start (owner, Fri ~03:40): "That is much more consistent and now I
   feel more confident that this is a good start."** → `material-samples-v3.md` Direction A is the
   working model: one `Material` = base + layers + surface + effects; looks move into their sketches;
   Paint/SurfacePaint/layerStyle go; Fill = a material or a cascade reference. Its decisions N10–N22
   are still individually open but the model stands.

9. **THE CROSS-LIBRARY NOUNS — DECIDED by the owner 2026-09-25 ~04:00 (plan §4 1–15; 5–7 were settled
   by the Material model):**
   - a value that changes over time = **`Animatable<T>`** (the 361 `ch::Output` sites move onto it once);
   - attaching it = **`bind`** everywhere (Material, Filter, Motion's follow); `uniform` goes;
   - time unit = **`std::chrono` durations** at every call site (`380ms`, `1.2s`); `Ms` fields and int casts go;
   - colour from hex = **`hexColor`, owned by Material**; Compose's re-export goes; `rgb` goes;
   - change counter = **`revision()`**;
   - time advance = **`advance(to absolute time)`**; `dispatch`/`onDispatch` → `advance`/`onAdvance`;
   - staggered start = **`Stagger`**; Motion's `Cascade` → **`Schedule`**;
   - filter/effect noun = **`Filter`**;
   - stillness = **`isRunning()`** (declared) + **`isSettled()`** (proven);
   - gradients = **one set** (`linearGradient`/`radialGradient`/`conicGradient`) over **`ColorStop{offset, color}`**, box units by default;
   - pixel sources = **SigilMedia's `PixelSource`** (Material's TextureSource family, IO's frames-in, Compose's SceneSource, the host's Guest converge on it);
   - register = **web platform first, the domain's word where the web has none**.

10. **Per-library forks — DECIDED 2026-09-25 ~04:15:**
   - Motion mid-flight change = **Replace by default, Blend opt-in** (tier-2 field; no plate moves);
   - Motion entrance = **one `Tween`**: `.from` named → plays on mount; `.to` alone → eases on change; `transition(320ms)` whole-node;
   - IO producer-side handle = **`Inlet`**; IO frames-both-ways namespace = **`io::frames`**;
   - Material stock looks = **NONE stay** — every look (vignette, grained, board, latten, stone, crtOverlay
     included) moves into the sketches that use it, copied where several use it; the library ships only the builder;
   - Geometry general radial arrangement = **`radial(count, {...})`**, old names as stock presets over it;
   - Data door = **`data::connect(hub, uri)`** free function, `on()` takes address patterns;
   - Measure **stays a library and grows**; statistics live there, Data keeps scales.

**DEFAULTS for everything not asked (owner may veto any):** the audits' recommendations stand — IO
16–22, 24–26, 28–29, 37–40; Material N10–N15, N17–N22 (N16 = move each look's shader body unchanged first);
Motion 34–36, A, C, D and the anime study's 12 (afterEnd default position, spring params without mass,
keyframe duration rule, `Stagger::valueOf`, `alternate()`, `revert()`, a Motion-defined seek rule, fixed-step
and frame-skip rates under separate names); Data D2–D7; Media M1–M17 (shape B); Substance 1–16 (direction C,
generated headers, `Input` as the word); Geometry G1–G22 minus the radial name; Measure 1–11.

11. **Stagger is a VALUE, not a verb (owner, 2026-09-25 ~01:00):** "the .stagger and .staggerChildren
   feel so awkward when it's really a description on animating children as a collective … the effect
   doesn't seem to be customizable and is uniform across all children" → `stagger(each | {a, b}, {.from,
   .grid, .axis, .ease, .start, .reverse})` is a per-child distribution ANY tween field can take (delay,
   duration, to/from values), anime.js's `stagger()` semantics; the parent verb is
   **`animateChildren(tween)`** (owner's pick) and carries no interval; `Stagger{Duration}` and
   `staggerChildren(40ms)` go; the one-line case is `.delay = stagger(40ms)`. Supersedes item 9's
   "Stagger" noun as a struct; `Schedule` (ex-Cascade) still names Motion's resolved timing.

12. **SigilCore gains a `math` feature (owner, 2026-09-25 ~11:20: "SigilCoreMath kind of makes sense"),**
   prompted by pmndrs/math. Boundary so it is a domain, not a util bucket ([[library-granularity-campaign]]):
   `core/math` holds scalar helpers glm lacks (`remap`, `inverseLerp`, `wrap`, `pingPong`, `deltaAngle`,
   plus core's existing `mix`, `smoothstep`), angle/polar/spherical helpers over glm's types (glm stays the
   vector/matrix type, unwrapped), and ONE seeded `Random(seed)` value with plain distributions (uniform,
   normal, unit vector, pick, shuffle). NOT in it: easing/springs (Motion), scatters in/on shapes
   (Geometry `points`), noise (Material fields; a CPU seam via FastNoiseLite/fastnoise2 from vcpkg using
   core's Random), spatial queries (Geometry outline; Boost.Geometry behind them), colour (Material),
   IK (none until a sketch asks). Dependencies before code: `pcg` (vcpkg) or std::mt19937 behind Random.
   A small link, can ride with the "Compose returns what it borrowed" link.

13. **Item 12 WITHDRAWN (owner, minutes later): "that does sound too one off and messy considering our
   other libraries."** No `core/math` feature. Scalar helpers come from glm at the call site (`glm::mix`,
   `clamp`, `smoothstep`, `repeat`, `mirrorRepeat` = pingPong, `angle`, the polar helpers); a seed is a
   plain `uint32_t seed` option on the verb that scatters or generates (as `flakes({.seed})` and the paving
   already spell it), no shared Random type; anything else lives in the one library that is its domain or
   is not written. The pmndrs/math comparison stands as a coverage check only.

14. **The sketch pass goes to a Codex agent (owner, 2026-09-25 ~11:50): "We can have a codex agent
   eventually do the proper cleanup of the sketches."** My agents stay on the libraries; the hand-off for
   Codex is `reports/2026-09-24-api-reshape/SKETCH-PASS-BRIEF.md` (the old→new vocabulary map per library,
   the 94-file list `l14-sketches-open.txt`, the known plate movers and their causes, the rules of the pass).
   Refresh that brief at the end of every further library link.

15. **Media framing (owner, 2026-09-26 ~21:00):** "SigilMedia contains SigilImage and SigilVideo so it's
   partially correct." → SigilMedia is the library; SigilImage and SigilVideo are its two halves (the merge's
   targets SigilMediaImage/SigilMediaVideo stand for them). CLAUDE.md's "SigilImage owns image meaning" stays
   true and is NOT to be reworded; docs and the Codex brief name the half that owns the meaning, within
   SigilMedia.

16. **Close-out decisions (owner, 2026-09-27 ~06:40):** Compose's Ornament/Flourish shader bodies MOVE into
   the sketches that use them (no library looks; bodies unchanged first); Substance's vocabulary namespace is
   **`material::sbsar`**; Motion's rule STANDS: a motion ends when the last copy of its Animatable goes (unmount
   cancels; Python holds what it animates); Compose's remaining Skia gets ONE more pass over the "not yet
   moved" list only (kit/Placers.h, kit/Layouts.h, tiles::sliceable, TextEffect::rest, web sampling, Strokes.h
   groove ramp, Draw's paintRetained guest protocol, the 33 material::Paint spellings); host entrances,
   painter seams, escape hatches, bakes, the atlas leaf and SkSL docs are the FINAL boundary as the Compose
   README's "Where Skia still shows" states.

17. **Motion unification (owner, 2026-09-27 ~07:00): "shouldn't we try to unify interfaces instead of
   having things be one off?"** → `Engine::animate`/`Timeline::add` are templates over the whole
   `Animatable<T>` family with one interpolation seam per T; a text track and the kinetic kit's `Entrance`
   take the same `Tween<T>` with `stagger()`/`cues()` distributions over glyph/word/line as the sibling unit
   (`motion::Timing` shrinks to Schedule's resolved timing or goes; the `Entrance` struct goes; presets are
   stock Tween values); Motion's `Vec2` → `glm::vec2` (no `Vector2`). Link launched.

18. **Two follow-ups from the owner's questions (2026-09-27 ~07:15):**
   - **Geometry `Places` (owner: "Geometry not being able to represent radial indicates missing
     vocabulary"):** Compose's `layouts::Radial` kept its own frame because Geometry's `radial` answers a
     SHAPE and `points()` answers bare points; the shared thing is a set of places — `Place{position,
     heading, index, total}` / `Places` — produced by `radial`, `along(path)`, `grid`, consumed by
     `shapes::radial` (marks at places), Compose's radial/along layouts (children at places), the kit's
     PolarFrame. Queue a Geometry link after the Compose close-out leaves kit/Layouts.h.
   - **IO `load<T>` keyed by a stable name, not type identity:** the host keeps `Assets::image/video`
     only because a live-compiled sketch's `load<media::Image>` can miss the host's registration across
     the dylib boundary; key decoders by a name trait so sketches call the same door and the two host verbs
     go (a FINDINGS entry, then a small IO link).
   - **`compose::image` default = CONTAIN** (owner, 2026-09-27 ~14:40: "we should use contain… considering the
     sketches will all move anyways"); a pixel-exact sketch spells `Fit::Native` itself.

19. **Completion (owner, 2026-09-27 ~14:30: "Material and measure seem incomplete then. Shouldn't we support
   gpu rendering for substance materials?")** → YES: Substance cooks on the SDK's Metal engine when present
   (CPU fallback via an Engine option), outputs as device textures → media::PixelSource → Texture with no
   readback; the 2D lit surface (N20) with an inherited Compose `lighting(...)` property (studio light,
   environment, both bindable; colour stack stays baked, only the lit pass re-runs); model loose ends
   (designated form, Scanlines/Stipple as layers, Filter::blur(Material), field::noise under noise). Measure/
   kit: `kit::verdict(table)` and `kit::controls(...)` built; chart takes a Window directly. Links launched.

20. **Places in 3D (owner, 2026-09-27 ~15:20: "I wonder if there could be a 3D variant for layouts that are in
   3D")** → the Geometry `Places` link defines `Place<Vector>` (2D: position + heading; 3D: position +
   orientation quat; index/total/parameter shared), `Places` / `Places3`, and `.lifted(Plane)` from 2D to 3D NOW;
   3D producers (sphere/Fibonacci, helix, along(curve) with a tangent frame, onSurface(mesh, poisson), grid3)
   are built when a World sketch asks; World's `layout(place(Places3))` mirrors Compose's `layout(place(Places))`;
   large counts are POPs (`pop::scatter`, `pop::sphere`) with a Places3 ↔ instance-buffer seam, per the POP rule.

21. **Places amended (owner, 2026-09-27 ~16:40: Compose already supports CSS 3D transforms — "I figured we'd
   be comprehensive"):** ONE `Place{vec3 position, quat orientation, index, total, parameter}`, `Places`; the
   flat case is z = 0 with orientation = rotateZ(heading). Compose's `layout(place(places))` fills the node's
   existing transform lanes (translateX/Y/Z, rotateX/Y/Z; perspective/transformOrigin from the parent as CSS
   does) — no new transform model. Producers built in the same link: `radial(count, {.radius|.radii, .plane
   (XY default), .tilt, .facing = Outward|Center|Tangent, .fromDegrees, .skip})`, `grid` (2D and 3D counts),
   `along(outline | curve3, {.count, .facing})`, `points(region, pattern)`, `sphere(count)` (Fibonacci),
   `helix({.turns, .count, .radius, .pitch})`; World consumes the same Places for meshes/lights; large counts
   are POPs with a Places ↔ instance-buffer seam. Supersedes item 20's deferral of the 3D producers.

22. **Places through the operator door (owner, 2026-09-27 ~17:00: "I thought we said layouts are external
   and attributes"):** NO `layout()` verb. Per the Compose operators model ([[derive-generalisation-2026-09-21]]:
   facts on elements, operators via `.operators({…})`, arranging operators place/turn direct children during
   layout), Geometry's `Places` is consumed by ONE general arranging operator `arrange::at(Places)` that writes
   the children's existing transform lanes (translateX/Y/Z, rotateX/Y/Z); `layouts::Radial` and `AlongPath`
   become thin spellings over it (no private frames); a child steers its place through a fact
   (`attribute(place::index(n))`); stagger on a child's verb reads the arrangement's index. Corrects the
   `.layout(place(...))` spelling in items 20–21.

**Still open:** only vetoes of the defaults above, and WHEN to start links 1–6. Nothing in the tree has
moved for this reshape except FINDINGS entries.

23. **Placement: CONVERGE ONLY, no Places noun (owner, 2026-09-27 ~10:00, supersedes 18/20–22's
    producer list).** The arranging operators (`layouts::Radial`, `AlongPath`, `Jittered`, `Diagonal`,
    `BaselineGrid`, Grid) ARE the mechanism and stay. The work is one Skia-free `geometry::arrange`
    (glm types; `onEllipse`/`onRing`/`step`/`along`/cells) that is the ONE trigonometry: kit layouts,
    `PolarFrame::at`, `path::radialPoints`, `points::radial` and `kit/Placers.h` call it; Python binds
    the glm form. No 3D producers (World's POPs scatter; a World operator door only when a sketch asks),
    no `attribute(place::index)`. Positions must stay byte-identical: repeat `layouts::Radial`'s exact
    multiply order (`cx·r, cy·r`, `radiusAt`, facing = angle + 90). ~25 sketches with 23 `onEllipse` +
    9 `onRing` sites move in the sketch pass (type change, not a rename).
24. **Style marks fold into Material (owner, 2026-09-27 ~10:00).** `compose/brush/LayerStyles.h`
    (InnerShadow, OuterGlow, BevelEmboss; Color-typed; 24 sketches) is DELETED in favour of Material
    effects (`Filter`/surface); `PixelStyles.h`'s Scanlines and Stipple become Material LAYERS;
    BevelPair/Brackets/TickRail and every remaining decoration primitive (Decorations.h, Lines.h,
    Hatches.h) take a `Material` for their ink, never a Color or a Skia paint. `Decoration` itself
    STAYS: it is Compose's mark seam (background/overlay/foreground slots following the outline), a
    placement word, not a look. After this "decoration" means only where a mark sits.

25. **textFx: one keyframe grammar (owner, 2026-09-27 ~10:30).** `textFx::keys(table, ease)` and its
    `Key{at, modifier, ease}` are DELETED in favour of a `motion::Tween<GlyphModifier>` with Motion's
    `Keyframe<T>{to, duration, ease}`: `GlyphModifier` joins `Interpolable` (componentwise; codepoint and a
    differing axis tag CUT at the middle of the segment, never lerp), and `textFx::enter`/the track take it.
    The presets leave `kit/Kinetic.h` for `typography/` and ALL return `Tween<Displaced>` (rise, slide, pop,
    scatter, typeOn, variableAxisSweep); `tint(from, to)` becomes a `Tween<material::Color>`. `Track::within`
    (the inner stagger over words then letters) STAYS. The stale TextFx.h sample (`.delay =` on the track)
    moves inside `.tween = {…}`. Sketch sites moving in the Codex pass: 13 `keys`, 8 `tint`, presets by name.
    Unified already and untouched: Track::tween is Motion's Tween<float>, progress is Animatable<float>,
    enter(Tween<Displaced>), timingOf → Schedule.

26. **Skia boundary EVERYWHERE (owner, 2026-09-27 ~11:00).** The Compose pass repeats for Weave (362 Skia names
    in 32/58 headers), Geometry (343 in 32/77, 155 SkPath in path/), Media (53: SkImage/SkPixmap behind
    PixelSource), World (47), Material (128; its skia/ executor stays tier 3), Draw (146; the Skia painter keeps
    what it must). Material grows the words sketches reach for material::skia for: a solid ink override
    (64 sketches spell material::skia::, toSkColor ×70, shader ×16, image ×13, sksl ×11, paint ×11, filter ×10).
    ESCAPE HATCHES STAY as tier 3 (owner confirmed 2026-09-27): every Skia-typed entrance moves under an
    `advanced/` or `skia/` header a consumer includes BY NAME; no default include of a library reaches Skia.
    Draw's painter keeps Skia in tier 1 because a Skia canvas is what it draws on.
27. **One shader entrance (owner, 2026-09-27).** `material::shader(sksl, Params{})` (name provisional) is tier 1;
    Recipe/Program/Leaf/Bank/Terms/Combine/UniformBlock/FrameData move behind material/advanced/. 26 sketches
    spell Recipe::of<…>().body(Target::SkSL, …) today.
28. **Delete the duplicates (owner, 2026-09-27).** One Rows kit (Reading/Row/Column/Table/Bars defined in
    compose kit AND sketch kit); one Hatch (compose, draw, geometry), one Line, Wash, Shape across Compose/Draw;
    World and Geometry consume Material's Light/Environment and Geometry's Transform; motion::Transition folds
    into Tween (transition(Tween)). NOT taken: renaming the clashes Decoration/Selector/Mask/Frame (owner left it).

29. **Geometry blend colour = glm::vec4 (owner, 2026-09-27 ~22:35Z).** `path/blend::Step`/`blend::draw` take `glm::vec4`, never a
    Skia colour and never `material::Color`: Geometry stays below Material in the dependency order. Goes with the camera → glm
    step (World-side: diligent/Geometry.cpp, render/Runtime.cpp, render/device/Painter.cpp, Python MeshCamera.cpp; `toSkM44` into
    advanced/Skia.h) in the Geometry close-out link after MEDIAWORLD reports.

30. **Weave's paint stays the renderer's paint (owner + agent, 2026-09-28 ~02:05Z).** `PaintStyle::foreground`,
    `PaintLayer::paint`, `Decoration::paint` remain complete Skia paints: Weave's painter is the boundary, like Draw's pen. The
    material-driven text look (gold foil, lit relief, moving light) is COMPOSE's: `ink(material)` + inherited `lighting()`; Compose's
    Skia executor lowers the Material and hands Weave the paint. No Weave paint value, no Material in Weave's paint model.
    Guardrails: a sketch never builds a text paint (ink(material) or the cascade only — sketch pass enforces); Weave README states
    the seam in one line. Owner's reason: keep the libraries separated; Material already handles a lot.

31. **Assets veneer collapses onto the hub (owner, 2026-09-28 ~03:00Z: "unify the entrances to SigilIO").** `Assets::table/json/
    database` (pure `m_hub.load<data::X>("res://"+name)` wrappers) and `Assets::shader` (Skia `sk_sp<SkRuntimeEffect>` on a host
    header) are DELETED; a sketch spells `hub().load<data::Table>("res://x.csv")` and `material::shader(hub(), "res://x.sksl",
    Params{})`. The host keeps only the pump and the mount (`mountSketch`, `hub()`, `poll`, `problems`, `beginDeclaration`, `root`).
    Sketch sites: table 6, json 8, database 1, shader 11 files (sketch pass). Same link rewrites FINDINGS entries still in retired names.

32. **Shader live-coding behaviours live in Material (owner, 2026-09-28 ~03:50Z).** `material::shader(hub, uri, …)` keeps the LAST
    GOOD program while a reloaded source fails to compile; paints a magenta-checker diagnostic placeholder when nothing ever compiled
    (a diagnostic, not a look — "NO stock looks" is about aesthetics); and publishes compile failures through SigilIO's problem
    channel on the hub (existing or a new general `hub.problems()` door), which the Sketchbook host reads each poll and shows as a
    failed build. Never a host-side veneer.
