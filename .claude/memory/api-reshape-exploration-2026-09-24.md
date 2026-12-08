---
name: api-reshape-exploration-2026-09-24
description: "STARTED 2026-09-24 11:50 (owner): explore reshaping the public APIs of SigilIO, SigilMaterial and SigilMotion the way Compose was reshaped against CSS — phase 1 is three READ-ONLY Opus audits (surface measured, rule breaks, survey of web-platform + domain standards, 2–3 directions, decisions list); brief and report paths inside — read FIRST when resuming API work on these three"
metadata:
  node_type: memory
  type: project
  originSessionId: ba591369-1bbd-4387-ad69-5a7935bba924
  modified: 2026-09-24T16:48:25.243Z
---

Owner (2026-09-24 11:45): "I'd like to start exploring reshaping the APIs for SigilIO and
SigilMaterial and SigilMotion." They declined the scoping dialog, so these routine calls were mine
and are stated here: phase 1 delivers **audits + an options report per library**, read-only; the
**reference model is not chosen** — each audit surveys the web platform's equivalent (Web Animations
/ CSS Animations; fetch/streams/WebSocket/EventSource; CSS paint/filter/gradient functions) AND the
domain's own standards (choreograph, Lottie; OSC/Syphon/NDI/Node streams; MaterialX, OpenPBR,
UsdPreviewSurface) and the owner picks per library.

**Surface sizes at start:** io 12 headers / 1,578 header lines / README 343; material 54 headers /
5,830 lines / README 1,107 + COLOUR.md, PAINT.md; motion 28 headers / 3,675 lines / README 178 +
BIND, CLOCK, PHYSICS, SCHEDULE, VALUES chapters.

**Brief:** scratchpad `BRIEF-api-audit.md` (durable copy to be placed in
`reports/2026-09-24-api-reshape/BRIEF-api-audit.md`). Report sections fixed: 0 surface measured,
1 rule breaks (with the cross-library duplicate words called out), 2 survey tables vs three systems,
3 two or three directions with five real before/after call sites each and sweep cost, 4 numbered
decisions with a recommendation each. Reports land in scratchpad `reshape/<lib>-audit.md` and
`reports/2026-09-24-api-reshape/`.

**Launch plan:** the 5-hour window stood at 91% at 11:50, so the three agents launch after the
12:20 reset (one-shot cron 870d79bd at 12:23, which re-reads usage first). Phase 2 (after the
owner reads the three reports): one synthesis plan like `architecture-plan.md` (claims
re-measured, one ordered plan), then the decisions go to the owner; naming is theirs
([[animation-grammar-priority]], [[unified-vocabulary]]). Nothing in the tree moves in phase 1.

Related: [[architecture-conciseness-pass]], [[css-selectors-and-verbs-request]] (how Compose's
decisions were framed), [[study-sketch-cleanup-2026-09-24]] (the night before; owner intends to
rewrite the sweep/verification flow, "too messy").

**Status (13:05): PHASE 1 DONE.** Four reports under `reports/2026-09-24-api-reshape/`: `io-audit.md`
(323 lines, 19 decisions), `material-audit.md` (382, 12), `motion-audit.md` (321, 12, +
`motion_measure.py`), and `reshape-plan.md` (223 lines: 12 claims re-measured, the cross-library
vocabulary table, 28 ordered links, 36 consolidated decisions). Headline facts: choreograph is
spelled at 618 sites / 162 files outside Motion (361 are `ch::Output`, 213 easing); `skia::Paint`
in 120–138 consumer files; `Paint::recipe(material)` bridge at 70 sites because `Element::fill`
refuses a Material; 20 of 27 `*Recipe()` accessors unused; three names for a staggered start;
`Hub.h` includes SigilImage against its README. All three audits put "conciseness only" (C) first.
**Links 1–6 need no decision** (zero-user deletions, `Element::fill(Material)`, `ch::ease*` →
`motion::ease::` with 30 curves, motion umbrellas, full-word aliases/parameters, `io::Bytes` span).
**Audits DISAGREE on:** the noun for a time-varying value (IO `Channel` / Material `Animatable` /
Motion `Output`) and the attach verb (`bind` vs `uniform`). Decisions were put to the owner in chat
13:05; nothing in the tree has moved. NEXT: owner answers decisions 1–15 (cross-library) → run links
1–6 as one Opus link each, then the structural links, then vocabulary links gated on the answers,
sketches last in one pass (link 28).

**Phase 1b (13:20, owner's follow-up):** "Have you studied how anime js handled their API? … We also
haven't explored the reshape of sigildata. Can you give samples of the reshape? All of it?" → anime.js
v4 is now THE front-end model for Motion (the audit had covered WAAPI/CSS/choreograph/AE only);
SigilData gets an audit (13 headers, README 871) AND samples; every library gets `<lib>-samples.md`:
the whole reshaped surface as a header sketch, before → after for EVERY feature directory from real
consumers, one whole sketch rewritten, what stays. Brief: `BRIEF-samples.md` (durable copy in the
reports dir) — it FIXES a provisional cross-library vocabulary for the samples so four parallel
agents spell shared concepts alike (Animatable<T>, bind, Source, material::Paint, revision, advance,
std::chrono, Stagger, Schedule, isRunning/isSettled, Filter, ColorStop, hexColor, Message/sender/
address, ease::outQuad…); the owner still decides each. Four Opus agents launched 13:20.

**Phase 1b DONE (13:55).** Under `reports/2026-09-24-api-reshape/`: `io-samples.md` (696),
`material-samples.md` (699), `motion-samples.md` (698, anime.js v4 model: one owned Engine, Tween<T>,
Animatable<T> as accepted-and-owned value, Stagger, full easing catalogue; new open names Engine,
Vector2), `data-audit.md` (234, 17 decisions) and `data-samples.md` (696). All seven documents were
sent to the owner in chat; none of the sample code has been compiled; nothing in the tree moved.
Placeholders the samples introduced and flagged: IO `Inlet` (decision 23), `io::frames` (27),
Material `mix()`, shared `BlendMode` enum, `Recipe::fromSource` (in material-samples §4 to accept
or strike). NEXT: the owner reads the samples and answers plan §4 decisions 1–15 (+ Data's 17) → a
decisions memory like css-selectors-and-verbs-request.md → links 1–6 first.

**Phase 1c (14:20):** owner found the IO samples unergonomic → THREE TIERS ([[three-tier-api-shape]],
`BRIEF-tiers.md`); approved the IO tier-1 screen (hub.listen/read/text/load<T>/replay/publish/
subscribe; feed.latest/receive/send/record/state; plumbing to sigilio/advanced/). Four Opus agents
rewriting `<lib>-samples-v2.md` for IO, Data, Material, Motion. Owner's message ended "We've
forgotten to include Sigil" (cut off) — ASK which library (Image? Draw? Geometry? Weave? World?
Video?) and give it the audit + tiered samples.

**Phase 1d (23:10 Thu, owner widened the scope):** "SigilImage and SigilVideo should honestly merge
as SigilMedia with SigilImage and SigilVideo as sub libraries. I wonder what SigilMeasure is for now
and how we can practically use it in sketches. SigilSubstance needs to be better integrated with
SigilMaterial since we are doing a comprehensive reshape. We forgot to also include SigilGeometry as
something practical to reshape." → four more Opus agents: media-audit + media-samples-v2 (merge
directions), measure-audit (what it is, practical sketch uses as code, stay/fold decision),
substance-audit (integration into Material's tiers; survey of Unreal/Unity/Houdini/TD/Blender),
geometry-audit + geometry-samples-v2. Sizes: image 7h/533/60 consumers, video 4h/372/10, measure
11h/1150/33, substance 4h/243/1, geometry 70h/9368/328. Budget at launch: weekly 52%, 5h 37%;
STOP launching at 90% weekly (standing rule) — after these eight agents, document and wait.

**Phase 1d status (Thu late / Fri early):** DONE and sent — io/data/material/motion `-samples-v2.md`
(tier-1 screens of 24/25/24/22 lines covering 76/96/85/79% of real call sites), substance-audit (+§4b
Parameters: generated `<stem>.substance.h` per .sbsar as tier 1, keyed form + enumerable description
+ proposed kit::controls sliders as tier 2, bind per-frame table A/B/C; three defects FILED in
FINDINGS.md), measure-audit (stopwatch + PASS/FAIL today; 8 sketch uses; tier 1 = 14 signatures;
keep and grow), media-audit + media-samples-v2 (merge shape B recommended: one flat media::
vocabulary over two sub-library targets; 17 decisions M1–M17). RUNNING: geometry-audit +
geometry-samples-v2; physics-study.md (owner: "might warrant a 3rd-party physics library used in
games" → Jolt/Box2D v3/Bullet/PhysX/Chipmunk/LiquidFun/ReactPhysics3D vs the hand-rolled feature,
determinism for plates, vcpkg/registry, seam as motion::physics::Simulation).

**Owner review (Fri early):** "SigilMedia, SigilData, and SigilMeasure look good" → those three documents
stand as the direction (media merge shape B, data tiers, measure kept and grown). "SigilGeometry looks
good for the most part but some API points are kind of specific and one-off which makes me believe
there are generalized holes missing" → geometry-samples-v3 in progress: every tier-1/2 entrance judged
general vs one-off, the general operation each recovers (radial(primitive), one conic, one path
constructor, one profile-along-path, a Projection seam, arrange/sampling, extrude/revolve/loft), the
holes (path algebra: offset/boolean/simplify/resample/split/nearest/tangent; transforms as values; a
Shape concept; tessellation with a strategy), tier 1 ≤ 12 general operations with stock presets where
the common line would get longer. Substance §4b parameters accepted ("looks good"). Still running:
physics-study.md, animejs-study.md (source-level, clones the repo).

**ALL AGENTS DONE (Fri ~02:30).** Final report set under `reports/2026-09-24-api-reshape/`: io/material/
motion/data audits, reshape-plan, four `-samples.md` (v1) + four `-samples-v2.md` (tiers),
substance-audit (+§4b), measure-audit, media-audit + media-samples-v2, geometry-audit +
geometry-samples-v2 + geometry-samples-v3 (generalised: 12 ops / 18 lines, holes H1–H12, decisions
G13–G22), physics-study, animejs-study (source-level; v2 errors: blend composition carries velocity,
seek semantics, default timeline position afterEnd, keyframe duration rule, staggered values, outIn,
alternate/revert, spring params, colour blend space; 12 decisions). Decisions taken so far:
[[api-reshape-decisions-2026-09-24]]. Nothing in the tree moved except FINDINGS. NEXT = the owner
answers the cross-library nouns (plan §4 1–15) → a decisions round like the Compose one → links 1–6.

**material-samples-v3.md landed (Fri ~03:30):** the model change — one `Material` = base + layers
{source, blend, opacity, mask} + surface response + effects (Filter chain reading coverage); Paint,
SurfacePaint, layerStyle deleted; Fill = a material or a cascade reference; looks census: 11 of 19
families move into their sketches, 6 stock candidates (vignette 6, grained 4, board 4, latten 3,
stone 3, crtOverlay 3), colormaps + everyRecipe deleted, kit/ and stock/ empty; directions A (rec)/B/C;
tier 1 = 18 lines; Substance = one more base; decisions N10–N22 (N16: move each look's shader body
into its sketch unchanged first so plates hold). Sent to the owner; awaiting reaction.

**PHASE 2 STARTED (Fri 2026-09-25 00:15).** Owner: "I'm not working tomorrow, so you can break the rules
here. You can start slowly too." → the 08:30 quiet rule is waived for Fri 2026-09-25; pace = one or two
links at a time. Link brief: `BRIEF-link.md` (durable copy in the reports dir): library + tests only,
sketches textual renames at most, Python in the same link, buildslot, suites once at the end, commit by
path, no push. LAUNCHED: link 1 (zero-user deletions: Feed::Policy, Hub::channels, empty IO Python stubs,
the unused *Recipe() accessors re-verified by grep). CRON 03:24: link 3 (ch::ease* → motion::ease:: with
30 curves) and link 4 (Motion umbrellas) after the 5-hour reset. Then links 2 (Element::fill(Material)),
5 (full-word aliases/parameters), 6 (io::Bytes span); then the structural links 7–13; then the vocabulary
links 14–27 in the decided words; sketches last (link 28). The tree was clean at start (1 dirty file).

**Link 1 DONE (00:35):** d559aab50 io (Feed::Policy, Hub::channels gone; load<image::ChannelData> in
tests/README), 854193757 python (two empty bind functions + their .cpp gone; bindIOPublish KEPT — the
generated publish.py/surface.py depend on the submodule until link 21), cbf45e534 material (20 zero-arg
*Recipe() accessors made file-local, stock::warmup + free warmup gone; SIX accessors KEPT because sketches
use them: stone, timber, latten, board, crtOverlay, ripple; README probe floor 97→96). Suites: io 198/1
skipped, material 332, python 8. WHOLE TREE BUILDS (exit 0, 0 errors). Agents wrote "Opus 5.5" in the
Co-Authored-By line; left as is (no amend). Next: cron 03:24 → links 3 + 4.

**Link 3 DONE (Fri ~03:45):** 76093e1b1 + 4e8ed2027 motion (new bottom target with `ease/Ease.h`:
`motion::Easing` type, 31 named curves + in/out/inOut(power), steps, back/elastic/bounce factories that
compare equal; `bind/Curve.h` deleted; a test matches every curve against choreograph at 65 points),
a666da153 compose (22 files, 4 public headers), 96e5a1ed4 python (`in_` for the reserved word;
generate.py run), 7977502dc sketches (55 files, textual), e72d92a78 findings (two Compose warning cases
are order-dependent when the whole binary runs in one process). Motion 181/181; Compose 1429/1431 (those
two). Four sketch lines left for the sketch pass (psx_doom_fire:491,691; winamp_base:176,266 — curve
CALLS, not names). Remaining choreograph outside Motion: 377 spellings, all link 14's (`Output` 351,
`RampTo` 20, `Hold` 2, `Outputs` 1). Link 4 (umbrellas) LAUNCHED ~03:47; whole-tree build after it.

**Link 4 DONE (Fri ~04:00):** 817acf29b kit test, bf7f67dfa compose (12 files; 10 hidden dependents now
include Spread/Cascade/Order directly), 24dea30f6 python, 63a510a68 sketches (20 files, textual;
bind/Bound.h moved into the files that call motion::bind in winamp_base, twoadvanced_v3/v4,
spacejam_1996), e776824d5 motion (Bind.h, Schedule.h, Physics.h deleted; README table, Groups.dox,
PHYSICS.md updated). Includers measured 12/4/1 outside Motion. Motion 181/181; sketch_test Channel 8/8;
25 sketch sources syntax-checked. Whole-tree build for links 3+4 RUNNING (job links3-4-whole-tree).
Next after green: links 5 (full-word aliases/parameters) and 6 (io::Bytes span) in parallel, then link 2
(Element::fill(Material)) as the first step of the Material model; dream-surface agent pending its cron.

**Link 6 DONE (Fri ~04:20):** `io::Bytes` is a class (private vector; explicit ctors from vector/span;
data/size/empty/begin/end/span/asText; implicit span conversion; operator==); ~200 sites in ~105 files
swept incl. sketches (textual) and the product's SCKEngine+Network.mm. 14 commits: 2df4542dc io,
75476c42c data, bce338716 protocol, 1742d5190 seer, 03de03637 draw, 3b597af32 geometry, 15ca72a49 usd,
235b1057c substance, f6a95ea9b python, 9353e270b video README, dc7663d86 weave, 67b48e548 sketch kit,
06318bba6 sketches, 38eebbe7e spellcircle. Suites: io 198/1 skipped, data 164, protocol 69, seer 34.
NOT yet built (blocked by link 5's in-progress Motion edit `kAnim` at Animatable.h:110): draw/geometry/
usd/substance/weave tests, sketch kit, sigil_python, product → the whole-tree build after link 5 covers
them. Two readers now copy where they moved the vector out (USD texture read, geometry sibling
resolver) — a move-out member is an option. Link 6 committed only its own Hub.h hunks via the index;
link 5 must commit the rest of Hub.h.

**dream-surface.md landed (Fri ~04:35, 699 lines)** under reports/2026-09-24-api-reshape/: mental model,
tier-1 screens ×7 (+ tier-2 structs), six whole sketches + Python, seams table, tier 3 + open items.
Gaps it found for the links: Tween must declare `from` before `to` (designated-initialiser order);
no frame source for `hub.publish` in a sketch (invented `ctx.composer.frame()`, marked); no
`lighting()` verb in Compose yet; `ease::spring`/`outIn` not yet landed; Compose `at()` cannot take an
`Animatable<vec2>`; a Filter's bindable parameter names unspecified. Under review with the owner:
stagger on the child verb vs `animateChildren`; bind stages as fields vs values; `lighting` inherited vs
per-material; `stroke(Material, {.width})`.

**Link 5 DONE (Fri ~04:50):** 719d75b80 motion (~45 params + 8 fields), e01b4ec40 material (~60 params,
RampStop/Stop::pos → position, kChromeHorizonFraction), 7146e3aa2 io (metalDevice, resourceBytes/Hint;
`ec` in source/Sink.h left — was link 6's area), 2db66ea0b python bindings, 297e04370 compose,
207128626 sketches (69 aliases / 75 files: mskia 35, patterns 8, mpattern 6, paint 4, mat 4, ptn 3,
mkit 3, msdf, stones, materialkit, fields), 5ff0b745b python test. Suites green (motion 181, material
332, io 198; compose 1429/1431 known). Left: `Vec2` (open name Vector2), `Ms` fields (link 17), shader
uniform field names, other libraries' aliases (gm, img, cd, vid, wkit, skit, ck, doc — a later link),
`python_protocol_routes` fails only against the stale Sketchbook app. LINKS 1–6 ALL DONE. Whole-tree
build RUNNING (job links5-6-whole-tree). Next: link 2 (Element::fill(Material)); then structural 7–13.

**04:30 Fri:** whole tree GREEN after links 1–6 (0 errors, tree clean at 5ff0b745b). LAUNCHED in parallel
on disjoint paths: link 2 (Element::fill(Material) + Paint::recipe sweep; Compose/Material/sketches
textual) and link 7 (Hub::image → load<image::ImageAsset>, SigilImage registers its decoders, SigilImage
leaves Hub.h; IO/Image/host/Seer). Budget: 5h 41%, weekly 64%.

**Link 2 DONE (Fri ~04:45):** 0af35cb27 compose (every surface-taking verb takes a Material; compile-time
case ComposeFill.EveryVerbThatTakesASurfaceTakesAMaterial; docs say the Paint wrap is only for a blend
layer or a bound uniform), d28a7f76a kit tests, b6bdbf0bf sketches (24 sites / 20 files). NOTE: an
earlier commit 8d3918cf5 (another hand) had already added fill(Material, PaintBox) + the pixel test and
deleted the FINDINGS entry. 35 bridge sites swept; 39 sketch sites + Draw Pen/textFx::pass/PaintEffect.cpp
STAY until the Material model links land (Paint::blend → .layer, Paint::uniform → Material::bind, wash/
taper/textFx::pass taking a Material, a Material with an empty value for late-assigned members).
Compose suite 1227/1227. Link 7 still running (its uncommitted Assets.cpp/Resources.cpp edits seen).

**Link 7 DONE (Fri ~05:05):** 524831cee image (`image::registerDecoders(hub)` template in
decode/Decoders.h; `loadOptions(type_identity<ImageAsset>)` → DecodeOptions), 9949b1125 io
(`Hub::load<T>(uri, options)` with Configurable/LoadOptions<T>; options key the cache and hot reload;
Hub::image gone; Hub.h no longer includes SigilImage; SigilIOHub no longer links it), 6105f96d1 host
(Assets ctor calls image::registerDecoders beside data's), 6cba262ad sketches (20 sites / 8 files; three
own-hub sketches register decoders; hub_reload + encode_write CAPTIONS changed → those two plates move by
text), 9897e3a30 python (`image.registerDecoders(hub)`; PARITY Image row), c6f6bc2de image doc floor
18→17. Suites: io+image 198 green, Assets/DataDecode 35, python owned-hub. RULE for later links: any code
building its own io::Hub must call image::/data::registerDecoders; tier-3 `sigilio/advanced/Decoding.h`
should take registerDecoder/probe<T>/Decoder/Probable/Configurable/LoadOptions. Whole-tree build RUNNING
(job links2-7-whole-tree). Done so far: links 1–7. Next candidates: 8 (replay/record verbs), 9 (Inlet),
10 (registerTransports), 11 (latest/TextCatalog/probe/write), 12 (Material doubled doors — now under the
v3 model: gradients one set over ColorStop), 13 (Motion ramp/Sequence/clocks fold).

**04:50 Fri:** whole tree GREEN after links 1–7 (0 errors, clean). LAUNCHED: IO links 8+10+11 as one agent
(replay/record verbs, registerTransports, one latest(), TextCatalog deleted, probe<ResourceInfo>, write span)
and Material link 12 under the v3 model (ColorStop{offset, color}; linear/radial/conicGradient with one
options struct, box units default; unit doors, verticalRamp/unitRamp and Compose's gradient helpers deleted;
crtOverlay struct form; one everyRecipe/warmup; PaintFrame→FrameData if simple). Budget: 5h 48%, weekly 65%.
Skipped for now: link 9 (Inlet — waits on 8), link 13 (Motion folds — superseded by the Tween/Engine design;
do it inside link 14 to avoid folding twice).

**Links 8+10+11 DONE (Fri ~05:20), 18 commits fc291c941…c2d8c028d:** `Hub::replay(uri, recording)`
(exact-URI match; the mount-a-recording trick's public path deleted), `Feed::record(path)` → move-only
`io::Recording` (`stop()`, `stopped()`; a second record() ends the first); ONE public
`registerTransports(hub, schemes = {})` (osc brings udp+artnet; ws+wss; webrtc brings its ws ends;
re-registering replaces; per-transport functions private in transport/Registration.h); `Feed::latest()`
returns the whole Arrival, `newest()` gone; `TextCatalog` deleted; `probe<ResourceInfo>`; one
`Hub::write(uri, span)`. Consumers: Seer (`Wires::replay`, Recorder holds a Recording), product
`registerTransports(_hub, {"udp"})`, protocol, host, tests; 11 replay sketches textual (artnet_lights,
channel_bind, feed_events, feed_sky, feed_vitals, grpc_watch, midi_pads, osc_desk, phone_sky,
serial_sensor, webrtc_sky) — THEIR PLATES are the sketch pass's check. Suites 381 green (+2 known skips),
host 61/61, python io 10. Python: Hub.replay, Feed.record (with-block), registerTransports, Hub.probe.
Left for link 9: Feed by value + FeedState, deliver/advance/opened → Inlet; `io::writeBytes` still
(pointer, size). Material link 12 still RUNNING.

**Link 12 DONE (Fri ~05:50):** 37a3d8c81 material (core/Gradient.h Skia-free: `ColorStop{offset,color}`,
`ColorStops` from stops/plain colours/a Ramp; `Paint::linearGradient/radialGradient/conicGradient(stops,
GradientOptions{.units = Box|Pixels (Box default), .extent, .repeat, .focus, .focusRadius,
.startDegrees/.endDegrees})`; 14 doors → 3: linear/radial/conical/sweep/linearUnit/radialUnit/glowUnit/
verticalRamp/unitRamp/Compose helpers/Stop/RampStop/positional crtOverlay deleted), 6b4f41e17 compose,
59d45ab04 draw, 99c0af583 python (Paint gradients, GradientOptions, ColorStop; compose.linearGradient gone),
f17789801 sketches (textual; 198 box-unit + 161 pixel sites), f12331224 doc floors, 4bd266db9 comments.
Suites: material 335, draw 158, compose 1430/1432 (known pair), python 67. Plates SHOULD hold (same
shader path); specimen labels printing old names wait for the sketch pass. SKIPPED (not simple): one
everyRecipe (layer ownership decision), one warmup (Skia compiler registration order), PaintFrame→FrameData
(63 sites, belongs to link 16). NOTE for link 16: constructors still take SkPoint; box-unit extents measure
from the BOX centre (CSS measures from the gradient centre — following CSS moves off-centre sites);
BoxGradient.sksl for repeat/focus/conic box gradients; skia/Ramp.h now palette crossings only.
PRE-EXISTING SKETCH BREAK: hitman_verlet/Stage.cpp fails on physics::Constraint (link 5's
Constraint::first/second rename) — sketch pass. Link 9 (Inlet) RUNNING.

**Link 9 DONE (Fri ~06:10):** 10f146372 io (`Feed` loses deliver×3/fail/opened(OpenedFeed)/replay/advance —
private, friends Inlet+Hub; NEW `sigilio/advanced/Transport.h`: Inlet{deliver×2, fail, open, close, expired},
OpenedFeed, `Transport = (uri, Inlet)`; NEW `sigilio/testing/Testing.h`: `testing::inletOf(feed)` the one test
door), 55c818960 data, 1bb029da1 seer, ca1678c83 sketch, 43d57c62f python (`sigil.io.testing` binds Inlet +
inletOf). deliver remains: 88 test sites via inletOf, 12 in transports, 4 forwarding; none outside the
library on Feed. Suites 497/497 (+2 skips); python test_io 10. RED: `python_typing` (bundled
python_live_signals.py still calls Feed.replay/advance — sketch pass ports it to Hub.replay/dispatch or
an Inlet); `python_declaration_surface` (material lines from link 12 — check after the whole-tree build).
Not done: OpenedFeed → TransportEnd (one-header rename, samples' word). LINKS 1–12 DONE. Whole-tree build
RUNNING (links8-12-whole-tree). 5h window 66%+ → hold new launches until the 08:20 reset; then the big
vocabulary links: 14 (Animatable/Tween/Engine + the folds of 13), 16 (Skia-free Paint + Filter + PaintFrame),
Media merge, Geometry.

**06:45 Fri — links 1–12 CLOSED and GREEN.** Whole tree builds (0 errors). Two red Python checks fixed by
the main session: `python_typing` (python_live_signals.py ported to `sigil.io.testing.inletOf` — delivers
its scripted frames as their moments pass; commit "sketches: python_live_signals delivers its scripted
replay through the inlet") and `python_declaration_surface` (refinement used `parameters(... value=)` on a
FIELD; now `attribute(...)` + `parameters(__init__, focus=)`; commit "python: a gradient focus is declared
as a point"). NOTE: the .pyi declarations are a POST_BUILD of sigil_python and do NOT regenerate on a no-op
build — run by hand: `cd apps/python/sigil && PYTHONPATH=<build>/python <build>/typing-tools/bin/python
typing/generate.py --declarations <build>/python/sigil`. Holding launches until the 08:20 reset (cron
0acad1a5 at 08:23 → links 14 + 16).

**06:55 Fri — owner: "You can start" (at 5h 75%).** LAUNCHED the two big vocabulary links on disjoint
paths, each told to commit every coherent step because the window may cut it: link 14 Motion (Animatable<T>
the one noun over 351 Output sites; bind with field stages; one Tween{from BEFORE to, keyframes, duration
250ms, ease outQuad, loop, alternate, composition Replace|Blend}; stagger() as a per-child VALUE on the
child's own verb, no parent verb, Spread/staggerChildren/Track::stagger go, Cascade → Schedule; one Engine
folding Ticker/FrameClock/PolicyClock with timelines (afterEnd default), timers, playback verbs; std::chrono
Durations incl. Verlet::timeStep; isRunning/isSettled) and link 16 Material (material::Paint in paint/,
Skia-free: glm::vec2 points, BlendMode, Repeat, PaintFrame→FrameData, executor only in skia/; skia::Effect →
Filter with CSS names + then() + bind; hexColor owned by Material, rgb gone; Compose: SurfacePaint deleted,
Fill = Paint/Material or cascade reference, Fill::shader retired, blendMode(BlendMode); the 39 bridge
sites onto Material+bind where a rename does it). Cron 0acad1a5 deleted. If either agent is cut: its
committed steps stand; resume from the first uncommitted step with the same prompt text.

**Link 16 MOSTLY DONE (Fri ~07:50), 12 commits 191890bb6…d0d2ee520:** `material::Paint` in `paint/Paint.h`
Skia-free (glm::vec2 points, `BlendMode`, `Repeat`; `uniform` → `set` (constants) + `bind` (live));
`material::Filter` in `filter/Filter.h` replaces skia::Effect (+dropShadow, brightness, contrast, saturate,
hueRotate, bloom, of, then, emit, set, bind); `hexColor` in color/Color.h, `rgb` gone, Compose re-export
gone; `PaintFrame` → `FrameData` (+rootResolution); Bloom.h + public Effect.h gone. Skia spellings left in
public headers outside skia/: paint/filter/core/color 0; texture 137, pattern 38, kit 12 (pixel-source and
looks links). paint/ is header-only inside SigilMaterialSkia (the paint builds its Skia shader at
construction) — not its own target. Compose filter/backdropFilter take Filter; blendMode(BlendMode). Python:
material.Paint/Filter/BlendMode/ShadowOptions/BloomOptions/hexColor, set/bind; `sigil/material/__init__.py`
HAND-EDITED (sigil_python could not link during link 14) — regenerate after link 14. 119 sketch files swept
textually; two non-rename sites (world_hud bands hold a BlendMode; over_under/material_slots labels keep
old text so plates hold). STEP 4 REMAINDER OPEN (held because it runs through Animatable<Fill> which link 14
rewrites): delete SurfacePaint, Fill = material::Paint or cascade reference, retire Fill::shader (shaderValue
read at 43 Compose sites). MIXED COMMIT: link 14's 107cd381b swept in link 16's uncommitted step-1 Compose
changes. Suites NOT run (material_test/compose/world fail on link 14's mid-edit Output lines; draw 93/93).
No tests yet for dropShadow/colour-function filters; dropShadow compares by pointer (no prune on
re-describe) — FINDINGS candidates. Link 14 RUNNING.

**Link 14 DONE (Fri ~09:10; 18 commits 6de3ef7ed…a5a9382d6):** Animatable<T> the one noun (animatable(T)
shared live value; bind(value, Binding{fields}); Bound/BoundFloat/Ticker::derive gone; choreograph out of
every public header, linked only by the ease test); one Tween<T> (from BEFORE to; keyframes split the
duration; Composition::Blend opt-in; transition(320ms)); from/to/through/ramp/Transitioned/Sequence gone;
stagger()/cues() as per-child values resolved from sibling place; Spread/staggerChildren (Compose+World)/
feed entrance/track .stagger gone; Cascade → Schedule via a Timing struct + Beat; one Engine (animate,
timeline with afterEnd default, timer with stepRate/frameRate, playback verbs, advance()/advance(to));
ClockPolicy + held motions in advanced/; ctx.engine replaces ctx.ticker; Composer::setClock gone;
std::chrono everywhere incl. Verlet::timeStep, springs, phase, particles; isRunning()/isSettled();
Engine::isPaused() for "a frame would move nothing". Deviations: engine.animate/Timeline::add float-only;
Timing struct not Stagger{}; number quantizeTime kept for shader seconds; held motions unbound in Python;
a motion ENDS when the last copy of its value dies (unmount cancels; a Python temporary stops early);
kit::Channel NOT moved into Motion. Suites: motion 223/223 (3 engine defects found+fixed), world 141,
draw 158; compose 1423/1431 (6 = link-16 Filter/Paint, in FINDINGS; 2 order-dependent); material 4 red
(link-16: doc-probe floors, two colorFilter lowerings, a live filter equal to itself); sketch 418/419
(SketchLoadingClock order-dependent); python 722 authoring −1 (Filter), declaration checks fail on 4
material lines; parity --check fails (Material ledger names removed APIs). SKETCH PASS: 94 C++ sketch
files do not compile (ticker.add/addFixed → timers with Duration; timeline phrases → engine; Spread →
stagger values; float seconds/pointers; Material names) — list in scratchpad/l14-sketches-open.txt
(copy it to the reports dir!); bare animate({...}) needs motion:: (no ADL on a braced argument);
chladni_tab1 + nightingale_coxcomb plates may move (ramp truncation). Whole-tree build RUNNING
(links14-16-whole-tree). NEXT: one SETTLING link — link 16 step 4 (SurfacePaint deleted, Fill = Paint or
reference, Fill::shader retired), the 4 material + 6 compose reds, regenerate Python declarations, parity
ledger; then STOP near 90% weekly and document.

**10:20 Fri — STATE AFTER LINKS 1–12, 14, 16.** Whole-tree build: every LIBRARY and TEST target builds; the
SigilSketches target does NOT (94 sketch files, expected during a library pass — CLAUDE.md: sketches come
last). Known reds: material 4 + compose 6 (link-16 Filter/Paint, in FINDINGS), two order-dependent compose
cases, SketchLoadingClock order-dependent, python declaration checks on 4 material lines, parity --check
(Material ledger). Budget: 5h 80%, weekly 81% → NO launches now (five-hour rule); cron 3-way guarded at
18:24 → the SETTLING link (link 16 step 4 + the reds + Python declarations + parity), only if weekly < 88%.
Then STOP at the 90% weekly ceiling and hand off. REMAINING FOR NEXT WEEK: the sketch pass (link 28: 94
files; l14-sketches-open.txt; plates rebased with causes), link 17 (std::chrono in IO/Compose beyond
Motion), 18–27 vocabulary links (Media merge + PixelSource, Geometry radial/general ops, IO Message/
sender/address/state enum, revision, advance rename in IO, Material looks → sketches + layer stack
(.layer/.surface/.effects builder), Substance base, Measure tiers, kit collisions), Python bindings for
Geometry shapes and held motions, OpenedFeed → TransportEnd, kit::Channel into Motion.

**10:45 Fri — keep-going build (`cmake --build build -- -k 0`):** 96 failing objects, ALL under the
SigilSketches target; every library, test, bench, Python and app target outside it builds. Two of the 96
are Compose's own reference examples compiled into SigilSketches
(`compose/reference/examples/filter_verb.cpp`, `backdropFilter_verb.cpp`) — they document the verbs that
now take `Filter`, so the SETTLING link fixes them (they are docs, not sketches); the other 94 are the
sketch pass's (`l14-sketches-open.txt`).

**11:20 Fri — (SigilCore `math` link WITHDRAWN by the owner minutes later, decisions item 13) and, from the owner's
"is Compose still handling stuff that ought to be in other libraries?" question, the "Compose returns what
it borrowed" link: 20 Compose files calling SkContourMeasure directly → Geometry's measuring; `spans::`/
`Across` → Geometry profile; `Hatch` ×3 (Compose brush, Geometry, Draw) → one; `GeometryOperation` (third
path→path wrapper) → Geometry's; `core/Feed.h` (arrivals → elements) → kit over data::connect; kit
`Kinetic.h` `Curve` enum → motion::Easing and `Entrance` → Tween; later links move `SceneSource` →
media::PixelSource and the LayerStyles' Overlay/Scanlines/Stipple (layers) and OuterGlow/Shadow/Bevel/
BevelEmboss (effects) into the Material model.

**~11:40 Fri — owner: "What are you still waiting for? Continue."** Budget windows overruled by the owner
for today. LAUNCHED: the SETTLING link (link 16 step 4: SurfacePaint deleted, Fill = Paint/Material or
cascade reference, Fill::shader retired; the 4 material + 6 compose reds incl. Filter value comparison;
the two Compose filter reference examples; Python declarations + parity) and, in parallel on disjoint
Compose files, "Compose returns what it borrowed" (SkContourMeasure ×20 files → Geometry outline verbs;
spans::/Across → Geometry profile; Hatch ×3 → Geometry; GeometryOperation → Geometry's; core/Feed.h →
kit over data::connect; Kinetic.h Curve → motion::Easing, Entrance → Tween). Cron 0e2f79a1 deleted.

**"Compose returns what it borrowed" DONE (Fri ~12:30), 7 commits 9b5b5ba42, 9b4b6856f, 3ec3b2004,
dd1fe73ca, 9950d0c58, e967e14f6, 37b09b444:** path::Contour gained appendSegment/split/nearest/lengthOf
with the Skia measure behind an opaque pointer; no SkContourMeasure in Compose (11 files + 9 tests + bench);
band takes geometry::path::Profile (number → constant width), Across deleted (12+1 sites), Geometry
profile::spans → profile::steps; ONE shapes::Hatch (+cross, hatchMarks), Draw brush::Hatch{pattern,
jitter, continuous}, gradientTaper(), Compose lines::Hatch{strokeFill, pattern, width, bindings};
GeometryOperation → Shaper::incomparable(callable, bleed); core/Feed.h → kit/Feed.h (Compose kit; not
over data::connect — the kit may not link Data/IO, the caller appends to the ring); Kinetic Entrance{.from
= Displaced, .ease = Easing, .fadeOver}, Curve enum + overshoot dial gone, overshootOf measured off the
curve (pop's reach 0.17 → ~0.10). Suites: geometry 583, draw 158, compose 1430/1432 (known pair), python
38. SKETCH-PASS-BRIEF and l14-sketches-open.txt refreshed (+4 sites). Settling link still RUNNING.

**SETTLING LINK DONE (Fri ~13:00), 5 commits 9d8aef97b, e9d22c9a9, 531fce172, 378a6c4c9, 12088bd61:**
Fill = nothing | colour | material::Paint | cascade reference; SurfacePaint/Fill::shader/shaderValue gone
(~43 reads via skia::staticShader + resolveFill); Filter value comparison (blur/dropShadow/glow/dilate,
static then/emit); the 10 reds fixed (a program filter with no content slot was treated as empty and lost
later set/bind; live filter equal to itself; warning texts; colorFilter tests used Filter::of with an
SkColorType that converts to a float radius → skia::lowered + FINDINGS entry); doc floors; the two filter
reference examples compile; Python: SurfacePaintLike → MotionFillLike, FillLike takes paint+material,
ledger fixed, parity --check passes. Suites: material 335, draw 158, world 147, compose 1432/1432 (the two
order-dependent cases now pass in-process too). Left: kit grained/parchment fills compare by pointer;
bloom by identity; Compose public headers still spell Skia at 911 sites / 140 includes in 58 of 105
headers (the Compose-Skia leakage is its own future pass).

**13:05 Fri — WEEKLY AT 88%: STOP LAUNCHING (standing 90% ceiling; resets Sat 17:00 CDT).** Keep-going
whole-tree build + python checks running as the last verification. Committed this campaign on main (not
pushed): links 1–12, 14, 16, settling, Compose-returns. HAND-OFF for next week (in order): (a) Codex: the
sketch pass per SKETCH-PASS-BRIEF.md (then Sketchbook rebuilds and python_protocol_routes turns green);
(b) IO vocabulary link 19/20/22: Arrival → Message, from → sender, address = OSC path (localAddress),
opened/closed/error → state() enum, generation → revision, dispatch/onDispatch → advance/onAdvance,
OpenedFeed → TransportEnd, io::publish → io::frames, Feed by value + FeedState, std::chrono in IO (17);
(c) Data door: data::connect(hub, uri) free function, data::Message, vitals() → state(), one decode/encode
(Dialect), address patterns in on(); (d) Media merge (shape B: media:: over image+video targets, ONE
PixelSource replacing TextureSource/SceneSource/Guest/Subscription frames, frameAt(elapsed), hub.load<media::
Image|Video>); (e) Material model: looks → their sketches (NONE stay), the layer-stack builder
from(base).layer(...).surface(...).effects(...), LayerStyles' Overlay/Scanlines/Stipple → layers and
OuterGlow/Shadow/Bevel → effects, Substance as a base with generated parameter headers (material/substance/),
skia words out of texture/pattern/kit; (f) Geometry v3: radial(count,{…}), ellipse({.sweep,.inner}),
through/offset/band/points/Projection seam, the holes H5–H12, Python shapes binding; (g) Measure tiers;
(h) Compose Skia leakage pass; (i) refinement pass by the owner (plates, sanitizers on the new
pointer-walking code).

**13:30 Fri — FINAL STATE, CAMPAIGN PAUSED.** Last keep-going build: 107 failing objects, ALL under
SigilSketches; the one outside it (compose_bench's ComposeChecksBench via testing/Checks.h, which lost
box()/feed::TextRing through the Feed move) FIXED and committed with the geometry Hatch.origin refinement
(commit "compose, python: the checks header names the factories and the feed ring it uses…"). Every
library/test/bench/python/app target builds; python_declaration_surface, python_type_declarations,
python_typing, python_package_drift, python_parity_drift PASS; python_protocol_routes waits for the sketch
pass to rebuild Sketchbook. Tree clean. 319 commits on main since fef85f7a0, none pushed (the owner pushes).

**~14:00 Fri — owner: "Can we get this partially complete for one library? I just want to make the most
of our budget" (weekly 90%, resets Sat 17:00 CDT).** LAUNCHED the IO VOCABULARY link (one agent): Arrival →
Message{payload, sender(), arrivedAt(), receivedAt(), revision()}; Feed::generation → revision; address =
OSC path, localAddress(); opened/closed/error → FeedState state() + ReadyState; sendTo → send(bytes, {.to});
dispatch/onDispatch/DispatchLease → advance(chrono)/onAdvance/Lease; float seconds → chrono in IO;
io::publish → io::frames, newestFrame → latest, OpenedFeed → TransportEnd; Feed/Publisher/Subscription by
value; Hub::feed → Hub::listen(uri, options) registering transports on first use; FeedPolicy → options.
After it: IO is complete except Media's PixelSource seam. If budget allows after it (< ~95%): the Data
door link (data::connect, data::Message, vitals → state, one decode/encode, address patterns).

**IO VOCABULARY LINK DONE (Fri ~15:00), 7 commits c295ddcfd, c6339c6f3, 81226ace6, 7dbc6c65b, 5d3da6b2e,
fd84afea9, 2e974357f:** Message{payload, sender, arrivedAt, receivedAt, revision}; FeedState + ReadyState in
source/State.h (frames use them too); localAddress on TransportEnd/FeedState/Connection; send(payload,
{.to}); advance(chrono)/onAdvance/Lease, no float seconds in IO public headers; io::frames (target
SigilIOFrames); Feed/Publisher/Subscription by value over a private hub/FeedDoor.h; Hub::listen(uri,
ListenOptions) registering linked transports on first unanswered ask (installer handed over from
transport/Linked.cpp AND Transports.cpp for the privately-linked Python extension); registerTransports
stays explicit. BEHAVIOUR: a program linking the transports gets real sockets from listen without
registering (two tests adjusted: pigeon:// scheme; Python standalone feed asserts UDP opens). Suites
476/478 → after fixes only python_protocol_routes red (stale Sketchbook). 33 consumer files; sketches
textual (feed_vitals, python_live_signals need more). IO COMPLETE except: hub.publish/subscribe(uri) URI
forms + Frame value, fetch→read, HubOptions, tier-3 members → advanced/ free functions, Python
Message.receivedAt — a small "IO finish" link; and Media's PixelSource seam.

**IO FINISH LINK DONE (Fri ~16:30), commits ec2e55cc3 (step 0: renderer handle, Python README
bindIOFrames, app README sample), 8152c1533 (advanced/ free functions via friend detail::HubAccess:
Time/Lease/Places/Residency/Decoding/Feeds/Network/Transport.h; NetworkCache), 498a1c6c9 (consumers, 66
files; fetch → read outright, ~57 C++ + 7 Python sites; hub.publish/subscribe(uri) + Frame; HubOptions;
old frames factories + Backend gone; ifrit::qt::createPublisher(hub, rhi, name); macOS product publishes
syphon://SpellCircle on its own hub; Seer texture node via the hub), 21d9bae6a (10 sketches textual),
a0ba54968 (FINDINGS: two SeerReceiver restart cases red — by-value feed close), 2ed00e17c (Python).
**SIGILIO IS COMPLETE to io-samples-v2 §1** except: Hub.h still declares tier-3 members privately (free
functions reach them through one friend) and includes advanced/Decoding.h at its end (ADL for the generic
registerDecoders); NetworkPolicy{CacheFirst, Refresh, Offline} kept over CacheMode; NetworkOptions carries
.transport; registerTransports stays in transport/Transport.h; publications/defaultMetalDevice/
publishingApplication stay in frames/Subscription.h. Suites 527/530 (+29 others green): the two Seer
restart cases + python_protocol_routes (stale Sketchbook). Keep-going build RUNNING (keep-going-4).

**FINAL (Fri 2026-09-25 ~16:50): CAMPAIGN PAUSED AT 93% WEEKLY.** Last keep-going build: 107 failing
objects, ALL under SigilSketches, ZERO outside it. Tree clean. 332 commits on main since fef85f7a0, none
pushed (the owner pushes after their refinement pass). Known reds: SeerReceiver ×2 (by-value feed close;
FINDINGS a0ba54968), python_protocol_routes (stale Sketchbook until the sketch pass). Resume order next
week: Codex sketch pass (SKETCH-PASS-BRIEF.md) → the two Seer cases → Data door → Media merge → Material
model (looks out, layer stack, Substance base, Skia out of texture/pattern/kit) → Geometry v3 → Measure
tiers → Compose Skia leakage → owner's refinement pass.

**~17:00 Fri — owner: "What's left? I think we can continue using budget" (weekly 93%).** LAUNCHED: the DATA
DOOR link (data::connect(hub, uri) value handle over IO's Feed; data::Message{payload, [i], address, sender,
arrivedAt, revision}; on() with OSC address patterns; vitals → state() = FeedState + undecodable; one
decode/encode(Dialect) replacing ten codecs; SchemaBuffer family deleted; Json says each kind once;
registerDecoders registers Database; csv/json/table readers; Python Connection binding) and, in parallel in
src/seer/, the fix for the two SeerReceiver restart cases (stale handle vs IO's closed-door rule — the agent
decides and states why).

**Seer restart cases FIXED (Fri ~17:30), commit 70715fab6:** a Seer bug — `SeerSession::m_loggedFeed`
became a strong value handle when Feed went by value and kept the closed door alive, so `listen()` after
a stop/replay handed the closed door back. Fix: `Wires::openingOf(uri)` numbers each open/replay; the
session stores the number, holds no Feed. IO's rule stands (a holder keeping a Feed across a close gets
the closed door back from the next listen on that URI — keep a number or the URI, not a Feed). Seer 68/69
(+1 GPU skip); FINDINGS entry deleted. Data door link still RUNNING.

**DATA DOOR LINK DONE (Fri ~18:00), 7 commits 94bd3e063 (library), 738a10569 (Seer: the deleted codec
functions — Sender.cpp, Rendering.cpp, two wire tests, README, probe prelude), a9d6c9931 (protocol endpoint
on data::connect, peers keyed by sender()), 09209a75b (host: one registerDecoders; kit::Channel +
connectionReadout read state()), a023a9b96 (Python), 720dd3c10 (44 sketches textual), 73e5ec74b (fixes).
SIGILDATA IS COMPLETE to data-samples-v2 §1 except scales (scale::linear/band; Transform→ScaleType), a Json
literal + Json::as<Value>(), the advanced/ split, and leftover decodeCsv/tableFromJson/Engine::Duck/host
Assets::json/table/database. Compose::Utf8 accepts a value with string(). Behaviour change: a FlatBuffer at
a plain JSON door counts as undecodable (typed doors take {.schema}). Suites 255/256 (python_protocol_routes
stale-Sketchbook). Agent slip: one `git checkout -- PARITY.md` on its own regenerated file. Final keep-going
build RUNNING (keep-going-5). TWO LIBRARIES COMPLETE THIS WEEK: SigilIO, SigilData.

**CLOSED FOR THE WEEK (Fri 2026-09-25 ~18:15).** Final keep-going build: 107 failing objects, all under
SigilSketches, zero outside. Tree clean; 340 commits on main since fef85f7a0, none pushed. No agents, no
crons. Known red: python_protocol_routes (stale Sketchbook; the sketch pass clears it).

**NEW WEEK — Sat 2026-09-26 17:05, owner: "things should be reset. Let's continue."** Weekly 2%. Tree
unchanged since the pause (no Codex sketch pass yet). LAUNCHED three disjoint links: MEDIA (image+video →
src/common/media with SigilMediaImage/SigilMediaVideo targets, namespace media::, one Frame/probe/Format,
std::chrono; media::PixelSource replacing Material's TextureSource family, Compose SceneSource, host Guest,
IO frames-in; tier 1 load<media::Image|Video>, frameAt, encode/save/difference; tier 3 under advanced/),
GEOMETRY v3 (geometry::Outline as the Skia-free 2D answer; radial/ellipse/through/offset/band/points/
Projection/extrude-revolve-sweep-loft with the old names as stock presets; holes H1–H12: outline algebra,
transforms as values, fill over CDT, subdivision via OpenSubdiv if present; Compose shapes::/layouts:: →
Geometry calls; Python shapes bound), MEASURE (tier 1 Stopwatch/timed/summary/quantile/Histogram/Window/
Smoothed/Rate/Check with chrono, Boost out of headers; advanced/ frame lanes+moments+rescale+line fit+
formatter; ONE frame-lane home called by the sweep and the host; Data keeps scales; kit Chart reads
Window/Summary; Python sigil.measure bound). NEXT after Media lands: the MATERIAL MODEL link (looks → their
sketches, none stay; from(base).layer().surface().effects() builder; LayerStyles → layers/effects;
Substance base with generated parameter headers; Skia out of texture/pattern/kit). Then the Compose Skia
leakage pass. Codex sketch pass still pending (owner hands it off).

**MEASURE LINK DONE (Sat ~18:20), 8 commits 9b926615e, c372d45a1, 280f3ce9b (frame lanes: ONE
advanced/FrameTimer; product renderer, live host (.pause = 1s replaces its stall filter; workMsAverage/
workMsP99/drawMsAverage/presentedFps gone → frameTimes()/drawTimes()), plate sweep (FrameStats deleted),
--bench gate on quantiles()/summary()), e215bfeac data, 1b032adbb chart kit, 8c1480641 docs, d3e8b9e5c
probe, e240fdbff python. measure 69/69, data 167/167, sketch 417/424 (2 red: SketchPython escaped-hub
`feed` → FIXED by me, commit "sketch: the escaped-hub case listens"; SketchLoadingClock order-dependent).
PENDING on Media's surface.py fix: generate.py, declarations, parity.py (Measure told Media). Geometry told
to fix DeviceBench.cpp:88 elapsedMs. Not built: kit::verdict (Measure decision 8) — a later kit item.

**GEOMETRY v3 LINK DONE (Sat ~19:30), 7 commits 89b29835f (path::Outline, Skia-free; path/Skia.h the one
converter), 911e98c6e (radial/ellipse/fitted + .cornered/.distorted/.at; through/curveThrough; offset/
band; points with random/poisson/grid/radial/along; heading; Transform; Rect; ProjectionScheme concept
with stereographic/gnomonic/orthographic/azimuthalEquidistant/equirectangular/mercator/custom; old names as
stock values), aba796e6a (outline algebra as Outline members incl. united/subtracted/intersected/
simplified/joined/transformed; CDT fill; mesh::fill/loft/extrude(outline, depth)/revolve; earcut removed
from vcpkg.json), 60673a783 (README + Python), 2605e65a4 (11 sketches textual), 3ee45237d (Python
modules, ledger, DeviceBench chrono), 49fd84c0b (typing + test). Skia in public headers 41/70 → 32/77.
Suites: geometry 601, draw 158, world 141, compose 1429/1431 (known). Gaps: mesh::subdivide (OpenSubdiv
absent — USD built without imaging), mesh attributes (H10), mesh.transformed, parametric(curve, options),
modifiers only on Radial/Ellipse/Fitted, CornerShape Round|Bevel only, no points hatch pattern, tier-3
path operators still take SkPath (not in advanced/), Compose layouts::Radial keeps its frame (moving it
made lines longer), Python lacks modifiers/projection/shapers. PLATES MOVE: extrusion caps (CDT), star
closing verb. 29 sketch sites in 19 files need more than a rename — in SKETCH-PASS-BRIEF (agent refreshed
it). Media still RUNNING (its READMEs name media::PixelSource before it is declared → world doc probes
and python_test blocked until it lands).

**MEDIA LINK DONE (Sat ~20:30), 11 commits d9dd2ed04 (merge → src/common/media; targets SigilMediaCore/
ImageDecode/ImageEncode/VideoDecode/VideoEncode/Resource/Field/Difference + umbrellas SigilMediaImage/
Video/Media; ImageAsset → Image; one Frame{image, time, duration, index, device}; one Metadata; one
Format{Png, Jpeg, Webp, Exr, Mp4}; chrono everywhere; decode<T>/probe/encode → bytes; Encoder(Options);
playback pool → VideoOptions::playback + hasFrame), 31fc7ab25 (media::PixelSource: Material's
TextureSource/ImageSource/AssetSource/ProducerSource GONE; Texture(PixelSource) samples at
FrameData::seconds via ShaderLeaf::shaderAt; Compose SceneSource is a source; IO frames::Subscription
answers frameAt/revision/isRunning and flips frames; Guest a thin wrapper), 6a3a8d486 (hub.save in IO;
tier 1: load<media::Image|Video>, Image::of(snapshot), frameAt(elapsed), encode, save, Encoder,
difference; advanced/{Device, Source, Formats, Resource, Embedded}.h), dbec0082e (Python sigil.media
replaces sigil.image/video, no re-exports; surface.py fixed; generate/parity run — carries measure.py +
PARITY), 30138335e (Compose: one image(PixelSource, Fit = Native) leaf; video leaf/SigilComposeVideo/
VideoOptions folded away), 6aa8e4908 (Draw pen.image(frame, x, y, w, h, Fit)), 6b789d874 (Seer --grab via
hub.save), 265231dbc (sketch docs), 5d7120296, 3706a91f8, 5fa9a61e4 (FINDINGS: two Compose log cases
order-dependent). Skia in Material texture/: headers 115 → 101 (sampling SkTileMode/SkMatrix +
EnvironmentMap/Atlas/Surface left for the Material model). Suites: media 69, io 207/208, draw 159,
material 335, compose 1428/1431 (known), sketch 417/424 (Scry loading-clock order-dependent). 10
sketches need more than a rename (in SKETCH-PASS-BRIEF Media section). Differences from media-samples-v2:
Image.h/PixelSource.h under core/ not image/; compose::image defaults Native not Contain, fit arg not
options; probing via io::probe<Metadata>(hub, uri); Image has no metadata(); Timing::rate not Animatable;
Assets::image/video kept (hot-reload typeid). OWNER'S FILE: CLAUDE.md still says "SigilImage owns image
meaning" — should read SigilMedia (not edited; the owner rewrote CLAUDE.md themselves). Geometry's
mesh/codec comments still name SigilImage.
**LAUNCHED (Sat ~20:40):** the MATERIAL MODEL link (builder from(base).layer().surface().effects(); Compose
layerStyle deleted → layers/effects; looks → their sketches, none stay, N16 bodies unchanged first; kit/
+ stock/ deleted; Substance as a base in material/substance/ with generated <stem>.substance.h, find
module fixed, colour space tagged, descriptions once; Skia out of texture/pattern/kit sampling) and a
PYTHON SETTLE agent (measure.pyi bare Callable → typed; parity drift). Keep-going build running.

**Material model agent STOPPED ITSELF (Sat ~20:50) at 5h 89% (five-hour rule) before editing; plan saved
to reports/2026-09-24-api-reshape/material-model-link-plan.md (Material as the superset; Material(recipe,
parameters) keeps ~700 instance sites with set/bind/slot/resolve as tier 3; Paint → the Skia executor's
internal lowering, out of public headers; Fill = Material or cascade reference; Paint::recipe(m) → m and
Paint::blend → from(a).layer(b, {.blend}) by script; kit/Pbr → a surface feature; forward-declared shared
pointers to avoid the Paint/Filter include cycle; counts: Paint:: 124/197/20/17/433 lines in material/
compose/draw/weave/sketch; layerStyle 67 Compose + 79 sketch lines; material::kit:: 227 lines, 159 in
sketches). Cron 2026-09-26 22:03 relaunches it after the 21:59 reset. Python-settle agent still running.

**Python settle DONE (Sat ~21:20), commits e3a088b1b (refinement engine: an erased type made optional
`X | None` still counts as erased; PARITY Geometry row), 8f11fa8ff (table.generic → PEP 695 type
parameters; Measure summary/quantile/Histogram.over typed as `[Item](Iterable[Item], Callable[[Item],
SupportsFloat] | None)`), 44d577ca3 (python README sample bare `media.Image`). python_ + PythonDocs 13/14
(only python_protocol_routes red — stale Sketchbook). Tree clean except nothing. Material model relaunch
at 22:03 (cron 1cbadf46).

**Sat 22:03 — MATERIAL MODEL relaunched on the fresh window (5h 0%, weekly 13%)**, pointed at its
predecessor's plan (material-model-link-plan.md). Steps: builder → looks out (kit/ + stock/ deleted,
kit/Pbr → surface feature) → Substance base (material/substance/, generated headers, find-module fix)
→ Skia out of texture/pattern/kit → consumers/Python/docs/suites.


**MATERIAL MODEL LINK DONE (Sat ~23:40), lead + three sub-links (L looks, K Skia-out, S Substance), ~45 commits
ad6805159…57477566a:** `Material` = base + layers + surface + effects (`from`, `layer({.blend,.opacity,.mask})`,
`surface(SurfaceOptions)`, `effects(Filter)`, `Material{{…}}`, Color converts, compares by value, no default ctor);
bases linearGradient/radialGradient/conicGradient (paint/Bases.h), image(PixelSource), noise(f, NoiseOptions),
program(hub, uri, params) (SigilMaterialProgram), substance(hub, uri, …) (material/substance, vocabulary
`material::sbsar` — a namespace cannot share the entrance's name); Filter::shadow/stroke/bevel coverage steps;
skia::paint(material) lowering, skia::base(paint) bridge. Compose: fill/ink(material) place effects (core
MaterialEffects), stroke(material, {.width,.position}), layerStyle/LayerStyle DELETED, DecorationStack for
ornament bundles, wash takes Material. kit/ + stock/ DELETED (looks → sketches, table in SKETCH-PASS-BRIEF);
kit/Pbr → material/surface (surface::lower; World fill lowers). texture/pattern headers Skia-free (101→0, 30→0).
Python builder bound + regenerated + PARITY. Suites 1978/1980 (SketchPython escaped-feed → FINDINGS;
python_protocol_routes stale Sketchbook). STILL DIFFERS from v3 §6: Paint still public (Fill holds Paint,
Filter::blur(Paint)/slot(Paint), Compose fill(Paint), Draw Pen Paint overloads, 88 Paint-typed sketch vars);
Scanlines/Stipple still decorations not layers; InnerShadow/OuterGlow/BevelEmboss kept as ornament marks;
no Filter::blur(Material); effects-as-subtree for pixel passes; no 2D lit surface (N20); Substance CPU engine
only; kit::controls slider piece not built; designated form needs double braces and has no .effects.
Sketch sites left: reports/.../material-sketch-open.txt.

**Sat 23:30 — after the Material model:** 5h 66%, weekly 21%. Keep-going build running (keep-going-7).
Cron 2026-09-27 03:04 → the COMPOSE SKIA LEAKAGE pass (the last library link of the reshape; re-measure
from 911 spellings / 140 includes / 58 of 105 headers; also the four remaining public Paint spellings).
Then only: the Codex sketch pass, the SketchPython escaped-feed finding, and the owner's refinement pass.
The Material agent ran three sub-agents (L looks, K Skia-out, S Substance) itself. Owner's file notes:
CLAUDE.md still names src/common/substance/cmake (now common/material/cmake) — owner's edit.

**Sat 23:50 — keep-going after the Material model: 137 failing objects, 2 outside sketches:** WeaveGallery
LoudShadersScene/EffectsStressScene break on `Recipe::slots()` and `Filter::emit` because Qt's keyword
macros rewrite them — the tree never defined QT_NO_KEYWORDS (138 bare `slots:`/`signals:`/`emit` sites:
seer/app 43, sketch/book 34, spellcircle/qt 30, weave gallery 15, a few tests). LAUNCHED a small link:
QT_NO_KEYWORDS PUBLIC on every Qt target via sigil_qt_target(); sweep to Q_SLOTS/Q_SIGNALS/Q_EMIT; build
every Qt target; the library names stand. Then the Compose Skia pass at 03:04 (cron ebc53e6b).

**Qt keywords link DONE (Sun ~00:20), commits c1eb644ff (cmake: sigil_qt_target sets QT_NO_KEYWORDS PUBLIC;
SigilWeaveQt INTERFACE + sketch_test PRIVATE define it themselves), b2b0e941c seer, 2e8793b07 sketchbook,
1fc2e267a spellcircle, 81fd8c585 weave gallery: 122 sites → Q_SLOTS/Q_SIGNALS/Q_EMIT; the 16 others are
library identifiers (Filter::emit, Emitter::emit, Recipe::slots) that now compile. Every Qt target builds
(Sketchbook cannot link until the sketch pass — SigilSketches); Qt/Seer/SpellCircle/Material suites 155/155
(+1 skip), material 325/326 (+1 skip). Tree clean. Next: Compose Skia pass at 03:04 (cron ebc53e6b).

**Sun ~00:40 — owner: "We can't handle the leakage now?" → COMPOSE SKIA LEAKAGE pass LAUNCHED at 5h 73%**
(the agent commits per feature and writes a two-line progress note here after each; if cut at 100%, relaunch
with the same prompt and it resumes from the commits). Cron ebc53e6b deleted. After it: only the Codex
sketch pass and the owner's refinement pass remain.

**Compose Skia pass (Sun ~00:05 CDT start; re-measured 835 spellings / 127 includes / 61 of 101 headers).**
- d97b7ba6e blend: instances/StrokeLayer/Scanlines/Wash take material::BlendMode (SkBlendMode 28→3, left in Ornament/Flourish shader bodies); 835→810 / 127→123; built compose/draw/world/sketch kit/sigil_python; 7 sketches swept textually.
- 84c79acf1 placement: at/centerAt/rect + kit::disc/ring/dot take glm::vec2 / geometry::path::Rect; 12 dead SkColor includes gone; 810→786 / 123→108 / 61→58 headers; sketches passing SkPoint/SkRect variables wait for the sketch pass.
- 5551d2ebc composer: setSize/hitTest/setPointer take glm::vec2; spellings now      783; bounds() still SkRect (411 sites) — next: layout results (Operator/Derive/Layout) + bounds together.
- 7e9f8120d type: kit::tinted takes weave::Type; spellings      779, includes      106; Legibility drawHaloed (SkFont/SkCanvas) waits for the canvas step.
- 3c5a09543 layout results: LayoutInput/LayoutScheme/Arrangement/Grid.gap in glm::vec2 + geometry::path::Rect; now      734 spellings /      100 includes /       54 headers; spacejam table check waits for the sketch pass.
- 6c8a2ed43 python follow-up: instances blend test on material.BlendMode, kit binding includes geometry casters (Grid.gap). Suites: Compose/Draw/World/Weave/Sketch/python_ 1672/1675 — red: SketchPython escaped-feed (queued), python_protocol_routes (stale Sketchbook), python_authoring fixed after the run.
- STOPPED at 5h 79% (five-hour rule), tree clean, 6 commits d97b7ba6e..6c8a2ed43. Public headers now 734 spellings / 100 includes / 54 of 101 (from 835/127/61). RESUME ORDER: (1) Composer::bounds() + Scope/Node facts (Operator.h bounds/outline/toLocal, Derive.h Anchor/Router/Placer) → Rect/vec2/Outline; (2) Shape protocol SkPath(SkSize) → Outline(glm::vec2) (OutlineGenerator already exists; 45 lib + 49 test + 12 other-lib + 37 sketch lambdas; HeldPath → Outline); (3) canvas step: PaintContext, Decoration::paint(SkCanvas&), PaintProgram, custom(), Tiles, Legibility drawHaloed, picture()/PixelType/Sprites → compose/draw executor header; (4) Wash/Fill Paint → Material; (5) SkMatrix in PaintContext/Tiles/Pattern; (6) SkShaders/SkRuntimeEffect in Ornament/Flourish → material::Filter/program. parity.py not run (no PARITY row moved).

**Compose Skia pass, FIRST HALF DONE (Sun ~02:00; agent stopped at 5h 79% by rule), commits d97b7ba6e blend,
84c79acf1 placement, 5551d2ebc Composer, 7e9f8120d type, 3c5a09543 layout results (+ layouts::heldInside),
6c8a2ed43 Python:** 835/127/61 → 734 spellings / 100 includes / 54 of 101 headers. Suites 1672/1675 (known
two + a python_authoring regression fixed in 6c8a2ed43). Relaunch cron 2026-09-27 03:06 for the second half
(bounds()+facts+Derive; Shape protocol; canvas step behind draw/; Wash/Fill Paint → Material; SkMatrix;
shader bodies). SKETCH-PASS-BRIEF has the Compose section.

**Sun ~02:10 — owner: "You can continue to use 90% of this session's budget."** → for THIS session the
five-hour ceiling is 90% (not 80%); tell every agent launched from here that it may run to 90% of the
5-hour window before stopping. The 03:06 relaunch of the Compose second half stands.

**Sun ~02:40:** escaped-feed session case FIXED (92fbfe801: Python FeedHandle holds a weak_ptr to the
session's lease; retainSessionFeed returns a shared_ptr sharing the lease's lifetime); SketchPython 18/18;
FINDINGS entry deleted. NEW FINDINGS entry (mine): ConnectionHandle in python/data/Connection.cpp owns its
data::Connection the same way — an escaped connection likely keeps its door open; test to write. Groups.dox
texture group corrected. Waiting for the 03:06 Compose second-half relaunch (ceiling 90% this session).

**Sun 03:06 — Compose Skia pass SECOND HALF relaunched** on the fresh window (ceiling 90% this session):
bounds()+facts+Derive → Rect; Shape protocol → Outline(vec2); canvas step behind draw/ (pen program the one
exception); Wash/Fill → Material; SkMatrix → Transform; Ornament/Flourish shaders → Filter/program; then
suites, Python, README boundary section. After it: Codex sketch pass + owner's refinement pass only.
- 67c88cc9b bounds+facts+derive: Composer::bounds/TextUnit/Beat → geometry::path::Rect; Scope box/bounds/outline/toLocal, Router/RailRouter/Anchor/Tether/pin/Board/connect::wire → Rect/vec2/Outline (Rect gains left/top/right/bottom/contains/intersects/united/translated/outset); 737→605 spellings / 100→84 includes / 54→43 headers; built compose/geometry/draw/world/sketch kit/sigil_python.
- b2320dd80 shape protocol: Shape/ShapeScheme/HeldPath/KeyedShape/pathFigure speak Outline(glm::vec2) only; detail::skiaOutline is the painter's crossing; tests via skiaShape() adaptor; 7 sketches swept; 605→551 / 84→79 / 43→42.
- 52d3beeec canvas step, legibility: kit haloed/shaded/emboldened bodies → typography/Legibility.cpp, drawHaloed deleted; 551→506 / 79→76 / 42→41 (built with the next feature).
- 218182328 ornament/flourish: bodies → brush/Ornament.cpp + Flourish.cpp, helpers vec2/Outline, makeCarvedFrame → media::Image; 506→406 / 76→68 / 41→40 (built with the next feature).
- 82a101e5c matrices: PaintContext toRoot/inkAnchorToRoot, tiles::window, Pattern (tile/offset/sampling; bake → core/Pattern.cpp) → Transform/vec2/material::Sampling; geometry fromSk(SkMatrix); 406→380 / 68→62 / 40→39; built+targeted tests green (also covers 52d3beeec and 218182328).
- 3ced39a9a canvas step, paint context: PaintContext size/rootSize/inkAnchorSize vec2, outline/silhouette/borrowed Outline, pointer vec2; StampCache → core/StampCache.h internal; 15 sketches swept; 380→360 / 62→57 / 39; built, 326 targeted cases green.
- acbae1733 fill/wash: Fill public face Material (material(); paint() gone; detail::paintOf internal; lowered paint kept for equality), Wash::material Material; reference pages; 33 material::Paint spellings remain in other entrances (listed in the commit); built, targeted green (2 known log-once order cases).
- 904bcd1a3 canvas step, decoration seam: DecorationScheme/Decoration/PaintProgram/custom()/ContourWalk::draw take sigil::draw::Pen& (canvas = *pen.canvas(), the one door); PenOnCanvas.h painter scope; core links SigilDraw; bleed/reach vec2; paintOn(pen, ctx, Outline, d); 34 sketches swept; 360→298 / 57→56 / 39→36; compose_test 1416/1418 (known two).
- a2c1c3505 pixel kits: Sprites/PixelType Skia-free (media::Image bakes, ivec2 grid, Rect sheet rects, vec4 coverage plane, pen verbs), bodies in kit Sprites.cpp/PixelType.cpp; 298→222 / 56→43 / 36→34; built, Kit suites green.
- 9f2dbb304 brush values/regions/image verbs: Shadow/InnerShadow offset, RadialHatch centre, PathSample vec2; stampPath Outline; dash float; Slice Sampling; lines:: geometry helpers Outline; Region Rect/Outline; imageRendering(Sampling), imageRegion(Rect); doc probe reads material headers; 222→177 / 43→35 / 34→30; compose_test 1416/1418.
- 0ecdab441 strands: StrandPath/strand::path Outline; 177→168; built (compose/draw/world/weave/sketch kit/sketch_test/sigil_python + probes).
- a46815b26 README boundary section (the pen's canvas is the one door; remaining Skia by reason); stray includes; 168→164 / 35→32 / 30→26. Next: suites, parity, sketch brief.
- 2cea8b195 python follow-up (Region path/resolve convert at binding; derive points read as copies; Rect/Board declarations); generate + parity clean, no PARITY row moved.
**COMPOSE SKIA LEAKAGE PASS, SECOND HALF DONE (Sun ~06:40, 5h ~40%), 12 commits 67c88cc9b..2cea8b195:** public headers 737 → 164 Skia spellings (10 are the word "SkSL"), 100 → 32 `#include <include/…>`, 54 → 26 of 101 headers. Done: bounds/facts/derive → Rect/vec2/Outline; Shape protocol Outline(vec2) only; legibility/ornament/flourish/pixel kits Skia-free (bodies in .cpp, media::Image bakes); PaintContext geometry values; decoration seam + PaintProgram/custom() + ContourWalk take `sigil::draw::Pen&` (canvas = pen.canvas(), THE one door, core links SigilDraw, core/PenOnCanvas.h); Fill public face Material + Wash Material; matrices → Transform; brush values/Region/image verbs; strands Outline; README "Where Skia still shows". NOT done (listed in README): Composer::draw/snapshot/intrinsicSize/picture/image/texture (host entrances), TextPainter + stroke/span/mask resolver seams (SkPath), PathFormat::effect escape, baked pictures inside values, Instances.h atlas batch, kit Placers/Layouts, tiles::sliceable, TextEffect::rest, Web sampling, Strokes groove ramp; 33 material::Paint spellings in other entrances (fill(Paint), mask gates, TextEffect pass, Pattern::material…). Ornament/Flourish SkShaders bodies moved to .cpp unchanged, NOT rewritten as material::Filter/program (owner fork: or move those looks into their sketches per the "no stock looks" rule). Suites: compose 1416/1418 (two known log-once order cases), draw 159, world 141, weave 466, sketch 418/419 (+5 skip; Scry loading-clock order case), python_ all but protocol_routes (stale Sketchbook). SKETCH-PASS-BRIEF has the second-half section. Next: the Codex sketch pass, owner's refinement pass.

**COMPOSE SKIA PASS, SECOND HALF DONE (Sun ~06:00), 13 commits 67c88cc9b..2cea8b195:** bounds/facts/routers/
anchors/pins/boards/wires on geometry Rect/vec2/Outline (Rect gained left/top/right/bottom/contains/
intersects/united/translated/outset); Shape = Outline(vec2), Skia form deleted; drawHaloed deleted;
Ornament/Flourish shader bodies moved to .cpp UNCHANGED (not rewritten — decision for the owner: Filter/
program vs move into sketches like the looks); PaintContext holds geometry values; decorations,
PaintProgram/custom(), ContourWalk::draw take `draw::Pen&` (pen.canvas() the one exception; kernel links
SigilDraw); sprite/pixel-type kits hand back media::Image; Fill's public face is Material (Fill::paint()
gone), Wash holds Material; matrices → Transform (geometry fromSk(SkMatrix)); brush values/Region/
imageRendering(material::Sampling)/imageRegion(Rect); authored strands are outlines; README "Where Skia
still shows". Counts: 737 → 164 names (10 are the word SkSL), 100 → 32 includes, 54 → 26 of 101 headers.
REMAINING Skia in public headers, by reason: host entrances (Composer::draw(SkCanvas&), snapshot,
intrinsicSize, picture, image, texture), painter seams (TextPainter, Stroke.h resolvers, clipRegion),
escape hatches (PathFormat::effect, dash record), bakes inside values, Instances.h atlas batch, SkSL docs,
NOT YET MOVED (kit/Placers.h, kit/Layouts.h, tiles::sliceable, TextEffect::rest, web sampling, Strokes.h
groove ramp, Draw's paintRetained guest protocol), 33 material::Paint spellings (fill(Paint), mask gates,
text-effect passes, Pattern::material, inkPaint, resolveFill/toFill, Ribbon::fillMaterial). Suites: compose
1416/1418 (known), draw 159, world 141, weave 466, sketch 418/424 (known), python_ green but routes.
Python: boundary conversions; Anchor/Tether points now copies (two tests updated). ~70 sketches swept
textually; SKETCH-PASS-BRIEF has the section. Perf note: the painter makes a draw::Pen per mark — reuse one
per composer if a bench shows it. LIBRARY WORK OF THE RESHAPE COMPLETE. Final keep-going build running.

**FINAL (Sun 2026-09-27 ~06:20): LIBRARY WORK OF THE RESHAPE COMPLETE.** Last keep-going build: 155 failing
objects, ALL under SigilSketches, ZERO outside. Tree clean; 440 commits on main since fef85f7a0, none pushed.
Known reds: python_protocol_routes (stale Sketchbook), two Compose log-once cases and the Scry loading-clock
case (order-dependent, pass alone). OPEN DECISION for the owner: Ornament/Flourish shader bodies → Filter/
program or into their sketches. REMAINING: (1) Codex sketch pass per SKETCH-PASS-BRIEF.md (155 objects; rebuild
Sketchbook; plate sweep; rebase only named movers); (2) the owner's refinement pass (plates, sanitizers over
Motion's engine and Compose's selector matcher, push); (3) owner's own files: CLAUDE.md Substance cmake path;
(4) deferred by design: OpenSubdiv subdivision, Substance GPU path, 2D lit surface, kit::controls, Box2D
Bodies seam, the Compose "not yet moved" Skia headers list, the 33 Paint spellings, the connection-wrapper
finding, a per-composer draw::Pen if a bench shows it.

**Sun ~14:50 — CLOSE-OUT link (ornament/flourish + last Skia list) started.** Step 1 DONE: db2bd8c61 c00e793de f7c39b7b0  — kit/Ornament.h + kit/Flourish.h + brush/{Ornament,Flourish}.cpp DELETED (nothing general left); looks copied into manuscript/, nine_slice/ (now dir), ui_particles/ (now dir), flourish/ as Ornament.h/.cpp + GiltBorder.h/.cpp (not Flourish.cpp: case clash with flourish.cpp), sketch-named namespaces, bodies unchanged; Python modules/ledger/parity follow. Counts before step 2: 159 Sk names / 32 includes / 26 of 101 headers / 33 material::Paint (my regex; the README's 164 included SkSL spellings differently).

**Sun ~07:00 — two close-out links RUNNING in parallel:** Compose close-out (ornament/flourish looks → their
sketches; the "not yet moved" Skia list + 33 Paint spellings; README boundary end state) and MOTION
UNIFICATION (templated engine/timeline over Animatable<T>; text tracks + kinetic Entrance on the one Tween
with stagger; Vec2 → glm::vec2). Decisions item 16 + 17.

**Sun ~14:30 — FOUR agents running:** Compose close-out; Motion unification; MATERIAL COMPLETION (Substance
Metal engine + device textures, 2D lit surface + inherited lighting(), model loose ends); MEASURE/KIT
COMPLETION (kit::verdict, kit::controls, chart(window)). Queued after the Compose close-out frees
kit/Layouts.h: Geometry `Places` link (decision 18); IO `load<T>` keyed by a stable name (decision 18).

**Sun ~14:50 — owner: "fix SigilIO so it can handle the same as assets with its hot reloading" → IO
load<T>-by-stable-name link LAUNCHED** (decoders keyed by a meaning name, not type_index; live-compiled
sketches resolve the host's registration; Assets::image/video deleted). Also running: image-leaf Contain
default (owner's decision), Compose close-out, Motion unification, Material completion, kit completion.
Six agents. Still queued behind the Compose close-out: Geometry `Places`.

**IO meaning-name link DONE (Sun ~16:00), commits f5de638d0 (io: `meaningName(type_identity<T>)` by ADL,
`io::Named` concept; hub keys decoders/views/options/reloads by name + typeid-name check; a typed ask that
found nothing is remembered and poll() reports the file's arrival), d90c54266 (docs), + sketch host/Python +
workspace scaffold commits: Assets::image/video and the magenta placeholder DELETED; names media.Image/
Channels/Video, data.Table/Json/Database/FlatBuffer<root>, draw.brush.Tool, material.sbsar.Archive,
sketch.CompiledShader. Boundary test MeaningTest (4 cases) + a hidden-visibility guest fixture
`sketch_test_image_guest` loading through hub().load<media::Image>. IO/Media/Data 352/352. OWED after
Motion+Material settle: sketch_test, sigil_python, sketch doc probes, `ctest -R '^(Sketch|Assets)'`,
generate.py + declarations, parity.py (PARITY loses `image` and the Assets::video gap). OWNER'S CALL:
Assets::table/json/database are now as redundant as image was — delete for consistency? RULE: any type
used with registerDecoder/load declares meaningName.

**Image leaf Contain default DONE (Sun ~17:10), commits 4636865eb (leaf, docs, tests), b594d59d6 (four
sketches spell Native: tile_map ×2, nine_slice, flourish, twoadvanced_equipment), 6393187fd (a null picture
passes Native so it takes no room). Plates that move by design: substance_swatches, coverage_boundary,
hub_reload, net_policy. Compose image cases 14/14. The tree currently holds other agents' in-progress edits
(Material, kit); a SETTLE pass runs once Compose close-out, Motion unification, Material completion and kit
completion have all reported: sketch_test, sigil_python, sketch doc probes, `ctest -R '^(Sketch|Assets)'`,
generate.py + declarations, parity.py, then the keep-going build.

**MOTION UNIFICATION DONE (Sun ~17:40), commits b9497d6ca (one engine over every value: templated
Engine::animate/Timeline::add over Interpolable<T>, one AnimationState<T>, `interpolate()` customisation
point — float/Duration/vec2/vec3 straight, material::Color via material::interpolate, Blend on a non-additive
type restarts from the current value; a list of targets is a collective: stagger()/cues() per target),
948163399 (physics Vec2 → glm::vec2; glm public on SigilMotionPhysics; PHYSICS.md warns glm length() is the
component count), 3a591843c (Track{tween{.duration = 450ms, .delay = stagger(30ms)}, within}; Track::delay/
duration/loop gone; motion::Timing = what a Schedule is built from, read by timingOf(tween); Tween gains
.loopDelay, .ease defaults empty (= outQuad); kinetic Entrance struct DELETED: textFx::entrance(Tween<Displaced>,
Track) / textFx::enter(Tween<Displaced>); rise/slide/pop/spinIn/scatter are stock Tween<Displaced> values;
Displaced gains fadeOver), fab1a44f0 + 0573f060f (Python). Suites: motion 234/234, world 141, weave 466,
compose 1415/1426 (11 in the Compose close-out's dirty paint files). DEVIATIONS: enter() reads only the
tween's path; a looping track's period = one beat + loopDelay (TEXT_FX rain example rewritten);
`.from = textFx::Displaced{…}` must be spelled; compose::Fill has no interpolate yet (Paint.h dirty — settle
pass); held motions still float-only; Python binds no vector animatable. Sketches: 19 textual; cosmati:605,
genesis_fire/Simulation.cpp (SkPoint ↔ vec2) need more. NOTE: the Compose close-out's dirty
typography/TextFx.h has a stale `.delay = motion::stagger(260ms)` inside a Track → `.tween = {…}` (settle
pass if the close-out does not fix it). SKETCH-PASS-BRIEF Motion block refreshed.

**KIT COMPLETION DONE (Sun ~18:00), commits 34b8a5d49 verdict (kit::verdict(table, Verdict{.rows =
Every|Judged|Failures, .columns, .swatches, .ruled, .summary}); colours from the sheet via .checkPass/
.checkFail/.checkHeading + Palette::pass/fail; kit links SigilMeasure), 138ab7f44 controls (kit::controls(
Controls, ControlsView); Controls from a sbsar::Description or a Material's recipe float fields; rows are
paint programs reading PaintContext::pointer — no new input path; value(name) → Animatable<float>, set, bind(
material); no colour picker/image/text rows), 6a6485d7a (trace(Window<Value>) overload; meter(Smoothed|Rate,
full, Meter)), 9b961c3a6 (Theme lowering via Fill::material() + skia::paint since detail::paintOf went
internal), b8312a3fc, 5af00ff5f, f8674cc2a (Python: verdict/controls bound; `passed`/`failed` words).
Kit 138/138, measure 69/69. Reds: python_authoring test_capture + protocol_routes (stale Sketchbook's old
_sigil lacks Column), declaration checks (Material's `lighting` param — Material agent), parity (Canvas row
+ Compose's inkMaterial). For the sketch pass: the three studies' hand tables → kit::verdict(table[, {.rows
= Failures}]). Remaining agents: Compose close-out, Material completion → then the SETTLE pass.
**CLOSE-OUT LINK DONE (Sun ~11:05).** Step 1 f7c39b7b0 c00e793de db2bd8c61 (ornament/flourish looks → manuscript/, nine_slice/, ui_particles/, flourish/ as Ornament + GiltBorder units; kit/Ornament.h + kit/Flourish.h deleted; Python modules gone). Step 2 f9aeb7a69 (Compose+Draw: 33 material::Paint → Material, Fill(Paint) + fill(Paint) deleted, internal core/FillLowering.h; placers vec2, layouts bodies → kit/Layouts.cpp, tiles::sliceable → SnapshotOptions::sliceable, GlyphInfo::rest vec2, web(view, material::Sampling) in web/Web.cpp, Draw guest protocol geometry Rect + pen.element(g, x, y, w, h)), 63a9c8e97 (47 sketches textual), 985dd43aa (PARITY). Headers 159/32/26 of 101 → 132/24/18 of 99, Paint 33 → 0 (my regex). Suites 1762/1770 (reds: others' lighting declarations, stale Sketchbook, protocol_routes; ComposeDeclarations flaked under a concurrent rebuild, 26/26 on rerun). Owner question: a flat PAINT ink (overrides a leaf style) is only reachable via material::skia::base(Paint::solid) now. Concurrent hands this morning: textFx/Tween, 2D lit surfaces, sketch kit — commit by hunk-clean paths.

**MATERIAL COMPLETION DONE (Sun ~15:45), commits 36a54bbc1 (Substance on the GPU: Metal "native" engine dlopened beside the linked CPU engine, `sbsar::Engine{None,Cpu,Metal}` option, one shared Metal renderer — the engine cooks for ONE renderer per process — device-copied textures, grey spread to RGBA by a compute kernel, DeviceFrame binding wraps per recorder / reads back only without one, `sbsar::deviceReadbacks()`, FrameData/PaintFrame/PaintContext::recorder), 1dc4246d2 (2D lit surface: core/Lighting.h Light/studio/Environment/environment/Lighting, SurfaceOptions::lighting, skia::lit/isLit/lightingFor + LitSurface.sksl; Compose `lighting()` inherited Property::Lighting, lit fill via the live-material lane, lit ink in the cascade, lit MaterialStroke at paint; Python), 389738e34 + parts swept into the Compose agent's f9aeb7a69 (designated form `from({.base,.layers,.surface,.effects})` via EffectsStage; `Filter::blur(Material)`), 4335bc5b5 (declare-door writer, Python registration order). Bench SubstanceCook real time: CPU 0.23/1.97/14.7 ms vs Metal 4.7/7.1/7.3 ms at 64/256/1024. NOT DONE: Scanlines/Stipple as layers, field::noise/grain fold (29 sketches + Python + compose tests), per-composer draw::Pen, Python designated form, World's Vulkan residency still reads a Metal cook back.

**COMPOSE CLOSE-OUT DONE (Sun ~18:30), commits f7c39b7b0, c00e793de, db2bd8c61 (kit/Ornament.h + Flourish.h
DELETED — all looks; copies into manuscript, nine_slice (now a directory), ui_particles (now a directory),
flourish as Ornament/GiltBorder units, bodies unchanged), f9aeb7a69 (the 33 material::Paint spellings →
Material; fill(Paint, box) + Fill(Paint) conversion deleted; core/FillLowering.h internal; Placers take vec2;
tiles::sliceable → snapshot({.sliceable}); GlyphInfo::rest vec2; web(view, material::Sampling) — SigilComposeWeb
compiled; Draw guest protocol takes Rect, pen.element(guest, x, y, w, h)), 63a9c8e97 sketches (47 textual),
985dd43aa PARITY. Counts (its regex): 159 → 132 Skia names, 32 → 24 includes, 26 → 18 of 99 headers,
Paint 33 → 0. FINAL boundary as the README states; two Skia-typed answers left in GEOMETRY (geometry::arrange,
Shaper protocol) move with the Places link. Suites 1762/1770 (known + other hands' in-flight). DECISION FOR
THE OWNER: with Paint gone, a flat-colour Material collapses to the inherited colour lane; an ink that must
OVERRIDE a text leaf's own style (restGhost + pinned tests) has no Material-level spelling — only
material::skia::base(Paint::solid(c)). Options: a `Fill::override(color)` / `material::solid(color)` that is
"a paint, not the lane". LAUNCHED (Sun ~18:35): GEOMETRY PLACES link (decisions 18/20–22). Remaining running:
Material completion, Places. Then the SETTLE pass.

**MATERIAL COMPLETION DONE (Sun), commits 36a54bbc1 (Substance Metal engine: sbsar::Engine{None,Cpu,Metal},
sbsar::engine(), one shared renderer `workaround:`, device textures, no readback with a recorder,
deviceReadbacks() counter, Texture::frameAt(time, recorder), skia::image(texture,time,recorder); bench
SubstanceCook: GPU wins only ≥1024px), 1dc4246d2 (core/Lighting.h: Light/studio(), Environment/environment(),
Lighting, SurfaceOptions::lighting; skia::lit; Compose inherited lighting() lights fills/ink/strokes with a
surface; flat with no lighting → pictures unmoved; SkiaLit 5 + ComposeLighting 4 cases), 389738e34
(material::from({.base,.layers,.surface,.effects}) one brace pair; Filter::blur(Material,max)), 4335bc5b5
(declare-door lighting writer; Python binds light types). NOT DONE: Scanlines/Stipple as layers (now
decision 24), field::noise under material::noise (29 sketches), per-composer draw::Pen, Python designated
form, World Vulkan path reads a Metal cook back, cached-picture node reads a device texture back once.
Python: substance(engine=), sbsar.*, studio/Light/environment/Lighting, surface(lighting=), Node.lighting;
parity moved no row. Reds: python_authoring (sketch.kit Column import — kit pass f8674cc2a?), python_protocol_routes (stale Sketchbook).
**IMAGE CONTAIN DONE**: 4636865eb, b594d59d6 (4 sketches spell Fit::Native), 6393187fd (null picture → Native).
**PLACES LINK STOPPED before any edit** (owner question + window 85%): its read-only findings → decision 23.
Tree CLEAN at 4335bc5b5.

## NEXT (after the 5-hour reset, ~19:20Z Sun 2026-09-27; window was 85%)
1. SETTLE pass (as planned): sketch_test, sigil_python, sketch doc probes, ctest -R '^(Sketch|Assets)',
   generate.py + declarations by hand, parity.py (PARITY loses image/Assets::video), python_authoring Column
   import, TextFx.h stale `.delay = motion::stagger(260ms)`, compose::Fill interpolate, keep-going build
   (failures only under SigilSketches).
2. Decision 23 link: Skia-free geometry::arrange as the one trigonometry (Geometry + Compose kit + Placers + Python).
3. Decision 24 link: marks fold into Material; decision 25 link: textFx one keyframe grammar (typography/, Tween<GlyphModifier>, presets → Tween<Displaced>, tint → Tween<Color>) — runs beside 24, disjoint paths (typography/ + kit/Kinetic.h vs brush/) (LayerStyles.h deleted, Scanlines/Stipple layers, Material ink on
   every decoration primitive; SKETCH-PASS-BRIEF gains the 30-sketch map).
4. Refresh SKETCH-PASS-BRIEF.md (lighting verb, Fit::Native sites, arrange types, marks) → Codex sketch pass.

## THE PLAN as of Sun 2026-09-27 11:05 (window 88%, resets 19:20Z; weekly 43%)
Nothing runs. Tree clean at 4335bc5b5, unpushed. Order after the reset, each an Opus link per BRIEF-link.md,
disjoint paths, two at a time at most:
 1. SETTLE (one agent): sketch_test, sigil_python rebuild (clears python_authoring Column), declarations +
    generate.py + parity.py, TextFx.h sample (.delay → inside .tween), keep-going build → reds only in SigilSketches.
 2. Decision 23 (geometry::arrange Skia-free, one trigonometry) ‖ decision 25 (textFx one keyframe grammar).
 3. Decision 24 (marks → Material) ‖ decision 27 (one shader entrance) — both Material-side, so 27 first if paths clash.
 4. Decision 28 (duplicates) ‖ decision 26 Media+World Skia (small).
 5. Decision 26 Geometry, then Weave (the big ones; Draw last, keeps its painter Skia).
 6. Refresh SKETCH-PASS-BRIEF.md after every link → Codex sketch pass → owner refinement pass + push.

**LAUNCHED Sun 19:35Z (window reset to 0%, weekly 44%):** SETTLE agent (step 1) and decision-23 arrange agent (step 2a) concurrently, disjoint paths; decision 25 (textFx) waits for SETTLE because both touch typography/TextFx.h. Next launches when they report: 25 + 27.

**SETTLE DONE (Sun ~19:55Z):** d90b4e9e0 (TextFx sample), 800d1fcb3 (Fill sweep test; Fill has NO motion::interpolate — gradient endpoints snap, colour-only mix), 94b4dfabb (inkPaint_verb example), 2ad57a6cc (FINDINGS: gradient-address entry deleted, log-once entries merged). Suites 1603/1605 (python_protocol_routes + python_authoring both = stale Sketchbook built Sep 25). Parity: no rows moved. Keep-going: 171 failing objects, 169 SigilSketches (148 sketches), 2 = arrange agent in flight. Failure list: reports/2026-09-24-api-reshape/settle-sketch-failures.txt; top error kinds appended to SKETCH-PASS-BRIEF (fill(Paint) 154, SkPoint→vec2 ~92, kit::disc 38, Engine::add/Timeline::apply ~58, toSkColor include, layerStyle, Spread/Bound/staggerChildren, Constraint::a/b, keyedShape). Unverified: each() new signature. **LAUNCHED ~20:00Z:** decision 25 textFx agent + decision 27 shader agent, beside the arrange agent (three; window 8%).

**ARRANGE DONE (decision 23, Sun ~20:20Z):** a767e505c (pinned tests from OLD code: ComposeLayouts.RadialPlacesAnOblongRingToTheBit, AlongPathTurnsWithTheCurveToTheBit), 12548d16a (arrange over glm: step/along/direction/heading/onEllipse/Ring{center,radii,fromDegrees,sweepDegrees,turn}/radiansOnRing/radiansAt/onRing/Placement{position,headingDegrees}/placeOnEllipse/placeOnRing/placeAlong/Cell/cellAt/moduleSize/CellBlock/cellRect), 808cb4605 (PolarFrame owns no trig; Radial.cpp, radialPoints(count,options,vec2) overload, shapes::Radial::points, path::heading DELETED → arrange::heading), 075f09fbf (layouts::Radial/AlongPath/Jittered/place::grid/place::ring read arrange; -ffp-contract=off keeps bits), b85e35ac5 (Python geometry.arrange, Casters.h, refinement geometry_arrange.py, 8 tests), 5abb1455d (docs; Compose "Where Skia still shows" = Shaper only). geometry_test 607/607; ctest 1240/1242 (stale-Sketchbook pair). NEXT LINK MUST KNOW: onRing takes DEGREES; oblong shapes::Radial vertices may move by an ulp (plates that stamp marks there); instancing::Pool positions still SkPoint. 31 sketch files mapped in SKETCH-PASS-BRIEF. **LAUNCHED ~20:25Z:** decision 28 duplicates agent (Rows kit, Hatch/Line/Wash/Shape, Transition→Tween; World Light/Environment/Transform deferred to the World Skia link). Running: textFx, shader, duplicates (window 11%).

**TEXTFX DONE (decision 25, Sun ~20:50Z):** 502f8c03e (GlyphModifier Interpolable via ADL compose::interpolate; textFx::tween(Tween<GlyphModifier>) replaces keys/Key; unset curve LINEAR not outQuad; keyframe ease governs the segment ARRIVING at it — old Key::ease moves one keyframe later), da077f161 (kit/Kinetic.h DELETED → typography/Entrance.h + Presets.h; ALL presets Tween<Displaced> incl. typeOn (opacity lane, ease::steps(1)) and variableAxisSweep (axis lane); Displaced gains opacity + optional axis; tint(Tween<Color>); waveLoop stays TextEffect — reads glyph index/size), 8e40ecc36 (Python: textFx still UNBOUND; ledger rows), c9f20d25a (docs), 2b6afb6c9, 4895d3640 + 0138a278e (material::program → material::shader in VALUES.md + doc-probe prelude, from the shader link). compose_test 1239/1243: reds = stale-Sketchbook pair + python_declaration_surface (duplicates Rows move in flight) + ComposeReconcile.EveryElementNodeFieldParticipatesInEquality (nodeTransition, duplicates Transition fold in flight — CHECK when it reports). Sketch pass: wrap typeOn/variableAxisSweep in enter(), 21 files include Kinetic.h. **LAUNCHED ~20:55Z:** Media + World Skia boundary agent (decision 26 part 1 + 28 World clause). Running: shader, duplicates, mediaworld (window 32%).

**SHADER DONE (decision 27, Sun ~21:15Z):** 7362926e0 (<sigilmaterial/program/Shader.h>: shader(source, Params{}, ShaderOptions{.key,.target,.sampling,.textures}) / shader(source, options) / shader(hub, uri, Params, options); material::program + ProgramOptions + programRecipe DELETED; Recipe/Program/Leaf/Bank/Terms/Combine/UniformBlock/FrameData → material/advanced/; Target.h + Parameters.h stay core; 79 include rewrites + 11 advanced includes added (Compose 5, World 11, Weave 4, Sketchbook 5, sketch kit 4, Geometry 1, USD 1); README + ADVANCED.md + shader.md), a35162404 (MaterialShader 7 cases + MaterialTier header-reach), 7a3e70573 (definition keyed by layout fields, hot-reload safe), 8781c1305 (Python material.shader(source, params dict/NamedTuple, key=, target=, sampling=, textures=), Target, Sampling; 4 tests), 12ecd34ca. Identity = (source, key, language, layout, texture names) for the process; set(name,value)/bind(name, animatable) mirror Substance. ctest 1484/1488 (+1 skip): stale-Sketchbook pair + python_declaration_surface (duplicates Rows move). Sketch pass: 26 Recipe::of files mapped; slang_portable, eva_magi_interior/Crt.h, Bank/Terms/Combine/UniformBlock users stay on advanced/Recipe.h; sketches reading Recipe/FrameData/UniformBlock via Material.h need the advanced include. Python Material has no slot() yet. NOT LAUNCHED YET: decision 24 (marks) waits for DUPLICATES (both edit compose brush/lines); Geometry Skia waits too (its consumer sweep crosses both running agents). Running: duplicates, mediaworld.

**DUPLICATES DONE (decision 28, Sun ~21:40Z):** 11397b822 (sketch kit Rows.h/Rows.cpp/RowsTest DELETED; compose kit Rows.h is the origin; Verdict::columns = vector<compose::kit::Column>; Python sigil.sketch.kit.Column re-exported, declared in typing/additions/sketch/kit.pyi; verdict binding → sketch/python/kit/Verdict.cpp), e36e1451e + 5b99fc344 (motion::Transition DELETED; transition(Tween<float>) on compose Element/Rule and world Element reads duration/delay/ease/composition only; Held.h resolves staggered delay per sibling; clamp01 → Ease.h; tweenEqual the one comparator; ElementNode transition boxed on heap for the 864-byte limit), f8db80efc (draw::brush::Line DELETED → Polygon::intersect(from,to); Hatch already one pattern geometry::shapes::Hatch; homonyms Line/Wash/Shape recorded in Compose README; mark vs line vocabulary sentences), 526267de6, 74a7028bd + 42eb82080 (Values.TweenEqualRulesOnEveryMember pin), 9d892c780, 36f21853f (sketches README keys→tween), 39d8a7c15. Suites: motion 235, draw 159, geometry 607, compose 1429/1431 (log-once pair); ctest 1577: reds = stale-Sketchbook pair only; python_declaration_surface GREEN. Sketch pass: 21 Rows files, 6 Transition files. **LAUNCHED ~21:45Z:** MARKS agent (decision 24) + GEOMETRY-SKIA agent (decision 26 part 2; resume plan at reports/…/geometry-skia-resume.md if cut at 80%). Running: mediaworld, marks, geoskia (window 35%).

**MARKS DONE (decision 24, Sun ~22:20Z):** 1c859d6be (LayerStyles.h DELETED: InnerShadow → Filter::shadow(c,{.blur,.offset,.inside=true}),
OuterGlow → Filter::shadow(c,{.blur,.spread}), BevelEmboss → Filter::bevel(BevelOptions), styles::ripple → Filter::of(field::ripple)),
852fd6a59 (step 2 — CONTENT is marks step 2 though the message says shader test: another hand's bare commit took the staged index;
not amended), 9fa5b8a57 (pattern::scanlines/stipple/ditherBits as value layer sources, SkSL in pattern/shaders/; styles::Scanlines/
Stipple/dither DELETED; BevelPair/Brackets/TickRail/Shadow ink = Material, color→ink; PathFormat::effect opaque via
<sigilcompose/advanced/PathEffect.h>; brush headers 25 → 0 Skia names), 80845dc7f (Python), bab88bc85, 9821f1da2 (FINDINGS:
StrokeLayer::color in Layered.h), a491cd82f. Pinned pixels from a standalone Skia replay of the OLD marks (ComposeStyleEffects) pass.
compose_test 1438/1440 (log-once pair), material_test 344/344. LOOSE ENDS: generate.py/declarations/parity NOT run (blocked by
"Unregistered native return type: _sigil.material.Light.position" = MEDIAWORLD in flight); sketch_test blocked by
sketch/live/test/guest/ImageAskingGuest.cpp (MEDIAWORLD); ComposeTestLines.cpp shadow.color→ink edited but UNCOMMITTED (geoskia holds
the file). Braced colour literals now need material::Color{…}. WINDOW 78% at 22:25Z (weekly 54%) — no more launches this window;
resets 00:30Z. Queue: Weave Skia link (after geoskia), then SETTLE 2 (Python regen + sketch_test + keep-going + SKETCH-PASS-BRIEF refresh).
Running: mediaworld, geoskia.

**GEOMETRY SKIA DONE except camera/blend (decision 26 part 2, Sun ~22:30Z):** 8ddd879c8 (path/ tier over Outline/vec2/Rect/
Transform; sigilgeometry/advanced/Skia.h = toSk/fromSk conversions + the Skia form of every operator; 176 files: 88 Geometry, 88
consumers — Compose core/kit/typography/testing/brush, Draw, Weave, spellcircle scene, sketch kit, Python; ~40 call sites:
Contour::of → contoursOf, appendSegment reordered, .at.x, toSk(bounds)), 9428c0edc (path/Skia.h + path/StrokeSkia.h DELETED; docs),
d7ee709f2 (curve::project answers Outline). Counts 326/31 → 210/9 headers; path/ 210 → 0, kit/ 28 → 0; advanced/Skia.h holds 130.
REMAINING Skia (stated in README "Where Skia still shows"): camera::Camera (SkSize/SkISize/SkPoint/toSkM44 — needs World
diligent/Geometry.cpp, render/Runtime.cpp, render/device/Painter.cpp, Python MeshCamera.cpp), billboard draws + render::Runtime
(painter boundary, stays), mesh/render Painter.h/Shading.h (36, MEDIAWORLD), path/blend::Step/draw colour (16) — OWNER DECISION:
material::Color public in Geometry (makes Geometry→Material link public) vs glm::vec4. geometry_test 616/616 (+5 SkiaTest
round-trips). ctest 1615/1620: stale-Sketchbook pair + 3 Python (MEDIAWORLD Light.position / sigil.world.light import). 19 sketches
include the deleted bridge header. NEXT: camera → glm (World-side, after MEDIAWORLD), blend decision, Weave link, SETTLE 2.

**OWNER (Sun 22:40Z): "Continue to 95%" — this window's ceiling raised to 95% (five-hour-window-rule 80% stands as the default).**
**LAUNCHED 22:42Z:** WEAVE SKIA agent (decision 26 part 3; resume plan at reports/…/weave-skia-resume.md at 95%; may continue after
the 00:30Z reset to 80% of the new window). Running: mediaworld, weaveskia. Waiting on mediaworld: Geometry close-out (camera → glm,
blend → glm::vec4 per decision 29), then SETTLE 2.

**WEAVE SKIA PAUSED at 86% (Sun ~23:00Z):** 2b14ccd53 (RichText::slot/Run::slotSize, PlacedInitial::box/baseline,
PlacedPlaceholder::rect, Beside::base, layoutWarichu slot, layoutSingleLine/TextContext::singleLine/testing::layLine → Rect/vec2;
25 consumer files), 58c52b06a (testing readings → glm). Counts 362/32 → 333/28. Weave+Compose 1280/1280, weave_test 466/466.
generate.py runs clean again (MEDIAWORLD fixed Light.position). RESUME PLAN: reports/2026-09-24-api-reshape/weave-skia-resume.md
(+ rectof.py, addinc.py helpers beside it); next slice = Flow.h (~80 consumer files); DecorationRects.h should LEAVE the public
include tree (painter-internal), PaintLayer.h retypes in the colour/paint step; README lines 66 + 514 still spell SkRect::MakeWH.
Running: mediaworld only. AFTER 00:30Z RESET: (1) Weave resume agent from the plan, (2) Geometry close-out (camera → glm, blend →
vec4) once mediaworld reports, (3) SETTLE 2 (Python regen + parity, sketch_test, keep-going, SKETCH-PASS-BRIEF refresh).

**MEDIAWORLD DONE (decision 26 part 1 + 28 World clause, Sun ~23:15Z):** 10ca3758a (media::Picture shared handle in core/Picture.h;
sizes glm::ivec2; sigilmedia/advanced/Skia.h = toSk/fromSk, DeviceBinding/deviceImage, pixmap forms of encode/difference/coverageMask,
append(Encoder&, pixmap); sk_sp<SkImage> still converts both ways WITH the hatch included → ~90 consumer files only add the include),
b3f46d495 (ImageAskingGuest), 3fe7959e3 (Geometry mesh/Transform.h: translate/rotateDegrees/scale/origin/axis/axisDegrees, matrix()),
c4a39fd25 (material::Light grows LightKind{Directional,Point,Spot}, position, range, innerAngle, outerAngle; Python declaration fix),
583db9237 (world::light::Light/LightKind DELETED → material::Light; world::light keeps travel()/aim() bearing↔direction, sun/point/spot
factories, falloffs; TransformValues/localMatrix DELETED → geometry::mesh::Transform::matrix(); world::Environment STAYS (3D IBL:
prefiltered levels, diffuse/specular split, roughness bias, exposure, crossfade, ground backdrop — states why); frame/Targets.h →
sigilworld/advanced/Skia.h with Targets, draw(scene, canvas[, camera]) replacing Scene::draw; passes take material::Color/BlendMode,
glm::ivec2, Picture, glm::mat3), 7d876982f, 3fb00178e, 704bcb12b. Media 53 → 0 outside hatch (30 in it); World 47 → 0 (36 in it).
Geometry painter Light/Environment STAY (Material links Geometry → cycle); World converts in painterLight(). Python media.encode/
difference/Encoder.append still take a Skia image (bindings wrap). ctest 1370/1376: stale pair + 3 Python drift cases = marks agent's
material/pattern.py NOT regenerated (mediaworld reverted its regen rather than commit another's) → SETTLE 2 regenerates. A light's
direction is a BEARING in degrees; 3D directions via world::light::travel()/aim(). 38 sketches need <sigilmedia/advanced/Skia.h>.
Built in a private worktree (removed) because the shared tree was mid-link. I committed the orphaned ComposeTestLines.cpp edit
(shadow.color → ink). Tree CLEAN; 521 commits since fef85f7a0; window 88% at 23:20Z → NOTHING launches until 00:30Z.
AFTER RESET: (1) Weave resume (plan: weave-skia-resume.md), (2) Geometry close-out (camera → glm, blend → vec4; World diligent/
Geometry.cpp, render/Runtime.cpp, render/device/Painter.cpp, Python MeshCamera.cpp), (3) SETTLE 2 (pattern.py regen, parity,
sketch_test, keep-going, SKETCH-PASS-BRIEF refresh + consolidation), then Codex sketch pass.

**LAUNCHED Mon 00:32Z (window reset to 0%, weekly 55%):** WEAVE resume agent (from weave-skia-resume.md; ceiling 80%) + GEOMETRY
CLOSE-OUT agent (camera → glm, blend → glm::vec4 per decision 29, painter/billboard params retyped, README exception list final).
Then SETTLE 2 (pattern.py regen if neither committed it, parity, sketch_test, keep-going, SKETCH-PASS-BRIEF consolidation).

**GEOMETRY CLOSE-OUT DONE (Mon ~01:20Z):** cbf544c4d (Camera over glm: viewProjection(vec2)/clipProjection(ivec2)/extentAt/project
→ optional<vec2>; toSkM44 into advanced/Skia.h; Camera.AProjectedPointAndAnExtentKeepTheirExactValues pinned from OLD code),
0cd6b5c1f (blend Key/Step fill/stroke + lerpOklab → glm::vec4 per decision 29; Key::path/Step::path/Options::spine → Outline;
blend::draw(SkCanvas&) stays; Blend.AnInBetweenColourKeepsItsExactValue pinned), 3639c00f7 (render viewports vec2 incl. Executor
seam; Light::color/MeshStyle::baseColor/ambient vec4; textures/sprites/Environment levels → media::Picture; uvTransform =
path::Transform; render::Sampling{Linear,Nearest}; SigilGeometryMeshRender + MeshPop link SigilMediaCore PUBLICLY — README Boundaries
updated), 0faea4054 (docs; final "Where Skia still shows" = the hatch + the host canvas taken by drawMesh/drawPanel/drawImagePanel/
drawBackdrop/Runtime/drawBillboards/cookBillboards/Builder::billboards/blend::draw, nothing else), e8c3ed959 (Python: camera
viewports two numbers, extentAt/project tuples, render colours as material.Color, render.Sampling). Counts 210/9 → 150/8 (133 in the
hatch, 17 = SkCanvas). geometry_test 618/618, world_test 142/142, ctest ^World 80/80, python_ 5/7 (stale pair). Outside its list:
usd/write/WriterImpl.h includes SkImage.h itself; sketch/plate/test/ThumbnailsTest.cpp textual update (syntax-checked only).
Process slip: one `git checkout --` on its own clean-before file (nothing lost). Sketch map: Camera 4 files, Blend 1, painter/
billboards 15; sketches handing sk_sp<SkImage> to a picture field need <sigilmedia/advanced/Skia.h>. Running: WEAVE only.

**WEAVE SKIA DONE except the paint model (Mon ~01:55Z):** 2d1e2246d, 97b523599, adf192da7, 780293474, 0f37fc149, c44842487,
bab82ce77. Flows: Rect bounds, vec2 LineInterval/placeAt/Exclusion::offset, flowshape::path(Outline), coverage(media::Picture);
runs/glyphs vec2, LineMetrics/ColumnMetrics::rect() → Rect, glyphOutline() → Outline; PlacedGlyph colour material::Color, glyph
uint16_t; GlyphDress matrix path::Transform; PaintLayer::offset vec2; kit dropShadow/glow/outline/makeStyle/LabelOptions take
material::Color; FACES: style/Face.h opaque ref-counted handle (Face, FaceStyle{weight,width,slant}, FaceSlant) everywhere a
typeface was; sigilweave/advanced/Skia.h = FaceAdapter<sk_sp<SkTypeface>> (implicit both ways with the hatch), toSk/fromSk face+
style, tintFilter, flowshape::path(SkPath); DecorationRects.h → advanced/ (Compose TextFxPainting uses it). Counts 333/28 →
205/19 of 60 (166 in 17 outside advanced/). weave_test 472/472 (+6 hatch round-trips), draw 159, compose 1438 (+log-once pair);
ctest 1616/1620 (stale pair + python_type_declarations/python_declaration_surface from geometry camera.pyi/Sampling — SETTLE 2).
196 files (Weave ~120, Compose 28, sketch kit/host 7, Python 7). pattern.py + PARITY committed. STILL SKIA: painter (draw/
drawBatched/batches/buckets/drawLabel/blobs/makeFont/faceMetrics), PAINT MODEL (PaintStyle::foreground, PaintLayer::paint,
Decoration::paint = complete SkPaint; ~107 Compose call sites), FontContext over SkFontMgr, Qt bridge, test plates; Shaper.h Skia
forms (blob cache), decoration/Decoration.h, a font-manager handle. OWNER DECISION pending: paint model A keep / B opaque Weave
paint value (adapter trick; recommended) / C Material passes. Resume plan refreshed: weave-skia-resume.md + weave-skia-tools/.
**LAUNCHED Mon ~02:00Z:** SETTLE 2 (builds all tests, Python regen, full ctest, keep-going, SKETCH-PASS-BRIEF CONSOLIDATION into one
Codex document, FINDINGS refresh). Window 25%, weekly 59%.

## LIBRARY SIDE COMPLETE — Mon 2026-09-28 ~02:50Z
**SETTLE 2 DONE:** ab6fb2737 (six benches + Seer TextureTest.mm onto the reshaped entrances), f3b40a945 (SpellCircle README probe),
120dfbc88 (FINDINGS entries in current names; older entries still quote skia::Effect/Paint::recipe/LayerStyle::echo — defects
unchanged). Every test/probe/reference-example target builds. Python regen: nothing to write; all five python_ declaration/drift
suites GREEN. ctest ALL: 4869 cases, 4851 pass, 4 skip, 14 red = ALL "framework headers are newer than this host" (stale
Sketchbook): python_authoring, python_protocol_routes, sketch_reload_* ×10, sketch_capture_viewport, sketch_window_orientation →
green once the sketch pass rebuilds Sketchbook. Keep-going: 196 failing objects, ALL under SigilSketches, 168 sketches (84 stop at a
missing header). SKETCH-PASS-BRIEF.md REWRITTEN as one Codex document (125 KB): rules, one old→new table per library (sites:
Material 852, Motion 632, Compose 393, Geometry 344, Media 168, Weave 154, Data 7, Measure 6, World 5, IO 2), per-file table, plate
movers (oblong radial ulp, Fit::Contain, feed readout rows; 11 replay plates must not move), must-nots incl. decision 30, verification.
Skia in public headers (names/files): Compose 11/13, Draw 19/19 (painter), Geometry 12/8 (6 = host SkCanvas), Material 23/14 (13 in
skia/), Media 5/1 (hatch), World 12/1 (hatch), Weave 32/19 (painter + paint model, decision 30); Core/Data/IO/Measure/Motion/
Protocol/USD/Seer name none. Settle-2 commits are signed "Claude Opus 5.5" (the agent followed the system line, not the brief).
Tree CLEAN; ~545 commits since fef85f7a0; NOTHING PUSHED. Weekly ~60%.
**NEXT (not mine):** Codex sketch pass per SKETCH-PASS-BRIEF.md → rebuild Sketchbook → 14 stale reds green → plate sweep with the
named movers rebased → owner refinement pass (sigil.py check, sanitizers: Media/Material/Weave ownership changed) → push.
**Owner decisions still open (non-blocking):** delete Assets::table/json/database; CLAUDE.md Substance cmake path; clash renames
Decoration/Selector/Mask/Frame (left).
**Deferred by design:** Filter executor for World (effects on 3D surfaces), Python Material.slot, Fill interpolation for gradient
endpoints, field::noise under material::noise, textFx Python bindings, World operator door, per-composer draw::Pen, OpenSubdiv, Box2D Bodies.

**LAUNCHED Mon ~03:05Z (window 31%, weekly 59%):** ASSETS agent (decision 31: Assets::table/json/database/shader deleted → hub().load<data::X>
+ material::shader(hub, uri); Python; sketch README; rows into the CONSOLIDATED SKETCH-PASS-BRIEF tables; FINDINGS entries rewritten
in current names). Last library link before the Codex hand-off.

**ASSETS DONE (decision 31, Mon ~03:45Z):** 5576a945e (Assets = ctor, mountSketch, hub(), poll(), root(); table/json/database/shader
+ uriFor + CompiledShader decoder + placeholder DELETED; ALSO problems()/beginDeclaration() deleted — they only reported shaders;
host noteAssetProblems gone; kit Document loads JSON via hub; ShaderDoorTest + shader guest deleted; SketchShaderReload keeps one case
via material::shader), 7b758498f (Python sketch.Assets drops the four; hub.load(data.X, uri) + material.shader already bound),
692010c97 (sketch README/HOST.md/kit README/Python README: one hub, whole URIs — bare "x.csv" is cwd-relative, NOT res://),
6d9c076c2 + 1bafd2f7e (FINDINGS: +1 "a shader file that does not compile paints nothing and the live host never says so"; −1
ksp_mapview; 6 rewritten in current names). REGRESSION vs the old veneer (filed): Assets::shader kept the LAST GOOD program while an
edit was broken, painted a magenta checker for missing/never-compiled, and surfaced failures as a failed build in the live host;
material::shader(hub, uri) has none of that — compile failure found at draw time, reportOnce to stderr, paints nothing. Sketch
sites: json 9/8 files, table 8/6, database 1/1, shader 19/11 (spacejam_1996 ball + slitscan_2001 transfer use raw SkRuntimeEffect →
hub().text() + own compile). ctest Sketch/Assets/python_ 330/332 (stale pair). STRAY RED not filed: test_weave
test_unicode_tables_and_paint_lists raises "Unknown typography field: offset" (PaintLayer::offset → vec2 from the Weave link).

**LAUNCHED Mon ~03:55Z:** WEAVEPY fix agent (Unknown typography field: offset) + SHADERLIVE agent (decision 32: last-good, checker
placeholder, hub problem channel + host display; restores the two SketchShaderReload failed cases). Then the brief is FINAL → Codex.

**WEAVEPY DONE (Mon ~04:15Z):** b8d4b3c10 — weave glm::vec2 fields (PaintLayer.offset, Exclusion.offset, LineInterval.origin/direction, PlacedInitial.baseline) read back as skia.Point via toSk/point() like the compose tether; cause was the missing glm caster include in python/weave/Type.cpp + Layout.cpp; test added; python_ 5/7 (stale pair). Running: SHADERLIVE only.

**SHADERLIVE DONE (decision 32, Mon ~04:35Z):** ce3388745 (io: <sigilio/hub/Problem.h> Problem{uri,message,line}; Hub::problems()
tier 1; advanced/Problems.h reportProblem/clearProblem/clearProblems; a succeeding load takes its problem back; hub.read()/text()
remember a missing file so the poll answers true when it appears), f43bc4354 (material: one record per resolved file + name + language
+ layout + textures; ProgramCache::program(..., std::string& error); broken text never replaces a good one; material::placeholder()
magenta/black checker 16px, SkSL + Slang; body line numbers corrected for generated declarations), 8496a097b (host: beginDeclaration
empties problems, noteProblems writes URI:LINE: message after build output; SketchShaderReload failed cases restored; FINDINGS entry
deleted), f0a228b50 (Python io.Problem, Hub.problems(), material.placeholder()). ctest Material/IO/Sketch/python_ 556/558 (stale pair).
CAVEAT: a text is judged only once a compiler for its language is registered; Skia registers lazily, Sketchbook's warmup covers the
live host; a bare process draws the first text unjudged (SkiaFirstUseTest forbids static-init registration).

## CAMPAIGN CLOSED FOR HAND-OFF — Mon 2026-09-28 ~04:40Z
Tree CLEAN at f0a228b50; 548 commits since fef85f7a0; NOTHING PUSHED. All decisions 1–32 implemented. Every library, test, bench,
probe, reference example green; 14 ctest reds = stale Sketchbook only; 196 sketch objects fail by design (168 sketches).
SKETCH-PASS-BRIEF.md (697 lines, one document, IO row updated for hub.problems()) is the Codex hand-off. Then the owner's refinement
pass (plates with named movers rebased, sanitizers, push). Agent commits from settle 2 / Assets / shaderlive are signed Opus 5.5.

**HAND-OFF LOCATION (Mon ~04:55Z):** Codex could not see the memory directory. The brief now lives IN THE REPO:
`apps/spell-circle-canvas/sketch-pass/BRIEF.md` + `FAILURES.txt` + `buildslot.py` + `syntaxcheck.py` (tools resolve the application
root from their own location, so any checkout/worktree works); committed on main. The memory copy under reports/2026-09-24-api-reshape/
is now a snapshot; the repo copy is the one Codex reads and the one to update.
