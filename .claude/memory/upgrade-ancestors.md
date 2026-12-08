---
name: upgrade-ancestors
description: "Standing rule — when a downstream library invents a mechanism, grow the ancestor library it should have come from (any ancestor, not a fixed set) so descendants share it; never let a leaf diverge"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: a4a607cf-2ea4-43a9-a67d-6085fd385c4a
  modified: 2026-08-29T22:33:03.033Z
---

When a downstream library (World, Compose, the product) has grown its own
version of something — a reconciler, an animation binder, a material
notion, a device handle, a hash, a contour walker — the fix is to
**upgrade the ancestor library that should own it** so every descendant
shares one implementation. "Ancestor" is whichever library sits at the
right level, not a fixed list: Skia-plumbing things go to SigilSkia,
value/animation things to SigilMotion, appearance to SigilMaterial,
paths/meshes to SigilGeometry, and a retained keyed tree + reconciler may
deserve its own core below both Compose and World.

**Why:** the user's words (2026-08-29): "when lifting the principles,
don't be exclusive to those libraries. In general, we should be
upgrading the ancestor libraries to support the downstream ones so we
can share more." SigilWorld's discord with Compose came precisely from
re-owning what lower libraries owned.

**How to apply:** before adding a mechanism to a library, ask which
ancestor would let two libraries share it; add it there, with the seam
the descendants plug into. Related: [[library-granularity-campaign]],
[[sigilworld-rewrite]].

2026-08-31: extended to the sketch tier — lifting gallery scenes into SigilSketch harvests their bodies into the libraries (mixers, sweeps, rigs, paints); a sketch is pure declaration of its scene.

2026-09-02 (user): "SigilMotion is so bare for being so integrated and
involved. I'm so sure there's animation code dispersed around the
codebase that should really be consolidated to SigilMotion." Survey of
dispersed animation machinery (easing, clocks/phases, schedules/
cascades, bound envelopes, poses along curves, physics-ish helpers,
transitions, settledness) at scratchpad/duplication/MOTION-SURVEY.md
(agent running); moves go through the user as prompts.

MOTION DECISIONS 2026-09-02 (survey scratchpad/duplication/MOTION-SURVEY.md):
(1) cascade/stagger engine → new motion feature †schedule/ (Cascade over
N units, Stagger minus glyph fields, beats/span queries; compose keeps
the glyph adapter; world + feed use it); (2) core/reconcile/Lanes.h
WHOLE → motion, and core's Compare.h comparators → motion beside the
structs (motion values link SigilCoreComparable) — supersedes this
morning's 'addressing stays in core'; (3) ONE FrameClock with
advance(dt) for the four runtimes/app; one isLive in motion; values
gain stepIndex/smoothstep/clamp01/cubicBezier/decay; material calls
motion's quantizeTime; phase() adopted in libraries now (sketches in
the final pass); (4) every raw choreograph Output* member becomes
Animatable<float> (18 compose, 2 material) and ONE settledness answer
in motion consulted by ticker, lanes and caches. Order after env+text
finish: motion pass → namespace pass → hardware/pop pass → final
sketch pass.

MOTION PASS LANDED 2026-09-02: lanes → motion/values/Lanes.h (whole),
comparators beside their structs (BoundFloat/Transition/Animatable) with
their field pins; SigilCoreReconcile links no motion target;
SigilMotionSchedule (schedule/: Spread [Stagger minus glyph fields,
9 fields], Cascade + Beat + cascade::beat, cascadeOrder; no clock link)
— compose Track{.stagger=motion::Spread, .over, .innerOver, .beatsOver},
TrackCascade = glyph adapter, feed entrance = Spread, world
staggerChildren(Spread) + mount delay carried down the subtree;
FrameClock::advance(dt) in all four runtimes (live Host hot-reload bug
fixed; Sketchbook maxDelta); motion::isLive (isConnected semantics —
world now settles); stepIndex/smoothstep/cubicBezier/clamp01/decay/
progressRamp; 19/20 Output* → Animatable slots (variationDrive stays,
stated); null Output is not a binding (fixed the compose_paint_test
hang); a slot bound to a plain number is a value. SETTLEDNESS: NOT one
function — three words (declared / running=isLive / settled=core::
Settle), stated in motion README. LEFT: sketches (74 stagger sites; map
recorded in the agent report), Patterns.cpp phase(), †Cycle (in/hold/
out; 26 sketches) and †Jitter proposals, gallery's FrameClock,
motion_schedule_bench needs a baseline row. Compose typography tests
and 14 bench arms unchanged.
