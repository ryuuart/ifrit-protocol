---
name: decisions-2026-09-01
description: "The user's yes/no answers 2026-09-01 to the 37-item decision list (environment D1–D6, text D1–D14, library shape, build/tooling, Sketchbook) — the approved work queue"
metadata:
  type: project
---

Answered 2026-09-01 against the numbered list:
- ENVIRONMENT: 1 equirect-only device form, cube = source (explained,
  accepted); 2 BOTH: split-sum default + additive as a recipe option;
  3 CPU tier per-vertex same arithmetic YES; 4 names pending (proposed:
  environment verb throughout, fromFaces, irradiance/average, mipLevels,
  reflection_lab, Writer::environment); 5 more bindable dials — proposed
  tint, separate diffuse/specular intensity, roughness bias, backdrop
  (visible sky w/ own blur+intensity), crossfade to a second env,
  horizon offset; user to pick; 6 fix 4-vs-8 light cap in same work YES.
- ENVIRONMENT round 2: 1 accepted (sources: lat-long HDRI primary like
  Unreal, cube file, six faces, bake, compose, captured scene → one
  equirect); 2 BOTH as PRIMITIVES — shading terms are material-kit Slang
  modules composed like Blender shader nodes, glass = a composition;
  4 name the MAP not the ambient idea → †environmentMap()/EnvironmentMap
  (dome stays USD's word); 5 dials = Unreal Sky Light + HDRI Backdrop
  parity (rotation, intensity, tint, diffuse/specular intensity,
  lower-hemisphere colour, prefilter size, backdrop w/ ground
  projection, captured scene) + roughness bias + crossfade.
- TEXT 7–20 ALL YES: open derive family with declared reads; paragraph
  styles in the same StyleSet; larger-of spacing; columns = threaded
  frames; story-wide addressing; reserving derivations from base
  metrics; ruby sizes from the annotation's type; decorations beside
  annotations; Boundary source w/ per-kind defaults; weave kit; bundled
  hyphenation patterns (licence check); seam-scope first pass; SPINE
  FIRST; names as proposed.
- LIBRARY SHAPE 21–25 YES, LATER: Diligent split (device+compiler below
  geometry); geometry kit; SigilIO rename + SigilVideo + export in
  sketch; separate feed library (Syphon/NDI in); element-level repeat
  verb.
- BUILD/TOOLING 26–32 YES: four CMake→Python moves; skia port fix
  (frameworks + deps flattening) then avif feature, in
  ~/REI/sigil-vcpkg-registry; harden Skia ASan pin; diligent port on
  vcpkg volk (after skia); greppable workaround markers (+CLAUDE.md
  sentence); tests/benches: the 3 layout-independent items now, benches
  alone as trial, tests decided after; one gate task (quick tier +
  scoped tidy + scoped tests in parallel, one verdict).
- SKETCHBOOK 33–37 YES: both gallery and list (list default); 3
  resident sessions; app-level FPS lane with ledger; zero-copy set
  present after the lane measures; thin workspace fix now.

**How to apply:** this is the approved queue. Campaign-sized items
(environment, text, library shape) get a sequenced plan after the
sketch review substitutions land. Related: [[sketch-review-campaign]],
[[sigilworld-rewrite]], [[text-annotation-design]],
[[build-cleanup-request]], [[requirements-2026-09-01]].

LATER THE SAME DAY (user: "keep on going. Don't stop. Prompt me if
there's a decision"): REVIEW verdicts APPLY AS GIVEN (tree-wide
substitutions → moments + false claims → merges → rewrites → revisions
by batch). CAMPAIGN ORDER: library shape (shape feature dissolves,
geometry kit, Diligent split, lanes split) → environment → text.
Working rule: use AskUserQuestion for any decision so the user is
notified; otherwise proceed. Build-tree contention: agents that build
share build/ — sequence configure-changing work (CMake→Python) and
vcpkg rebuilds (skia port) behind running builds; the registry agent
verifies in a scratch vcpkg install root first.

LANDED: ed02eb7f workspaces thin (file anywhere opens in the window,
stem-named, assets/ beside; --assets documented; sibling headers
watched); 61e7a2fb three resident sessions (LRU, per-session rings);
b458d1b4 --window-bench [sec] + --window-size/--window-scale, WINDOW
lines, scripts/app_fps_ledger.py, `mise run fps`, baseline
bench/app_fps_Release.json (1440x900@2x, 120 Hz): all sets 116–120
fps, canvas median 120, only outlier easel_playground 59.5 — set
readback ≈1.3 ms/frame. Workspace files still do not SWEEP (medium
option). OPEN QUESTION for the user: which 3D sketches felt slow and
at what window size.

LANDED: 11d4b25c + 2bd458f8 Sketchbook browser beside the canvas —
SketchCatalog row model (registry + file header subject/EDIT block +
quick-tier plate thumbnails via SIGILSKETCH_PLATES_DIR / --plates),
list (default, grouped, sortable) + gallery + inspector + status strip;
canvas/moment/background fill in once a sketch has run (setup declares
them); plate/gate columns NOT in the app (ledger facts). 2813b96 gate.
Port switch-over agent launched (tree exclusive). Text parity = FEATURE
checklist only (user: not InDesign integration, no file loading).

2026-09-02 NAMES: PRNG = xorshiftNext/xorshiftUnitNext (kept);
oversample declaration = ctx.oversample(n); geometry kit shelves =
Silhouettes.h + Solids.h. LANDED: 4ad9055c volk switch-over (thirdparty/
deleted, world_diligent_test 35 tests ran on the device). Oversample
agent launched; refresh agents (screens, plates) next, each also
applying the REVIEW REVISE items for the sketches it touches.

PAUSED 2026-09-02 (user: Stop). Everything landed is pushed; tree clean at ae84f7d9; no agents running. See [[morning-review-2026-09-02]] for the 20 review items.

RESUMED 2026-09-02: user: "do all the library updates. Typography,
environment, library refactor, all that." Three agents launched in
parallel under the new rule: library shape (lanes → shape/geometry kit
→ Diligent split w/ SigilCoreDevice), environment (material/skia/usd
first; world/diligent after the split lands), text (weave paragraph
styles + story/frames first; compose TextUnits/annotate/boundaries;
core declared reads after the lanes split). Test-helper/benches trial
DEFERRED until the tree is quiet (whole-tree reconfigure). No pushes;
the user calls the refinement pass.

2026-09-02 (user awake, prompting on every fork): DUPLICATION SURVEY at
scratchpad/duplication/SURVEY.md (top-15 + 30 split-don't-merge + 4
defects). Chosen NOW: SigilMeasure timers + SigilImage ENCODE (agent);
the four defects (agent). NOT chosen yet: CMake test/bench helper
everywhere (needs a quiet tree), one selector in core (compose copy has
a default-vs-All equality bug), shading/colour/noise to one home.
Branch: sigil/library-campaigns.

DEFECTS 2026-09-02: 74d8f6d5 world settle hook runs over every node (a
still child in a moving rig drew where it used to stand); 3212021e
PixelType widthOf = blit width; dcc77b67 core test fakes in distinct
namespaces (static_assert TU). Shading.cpp cache (unique-id key, 64-cap)
handed to the environment agent as a patch (scratchpad/duplication/
PATCH-shading-cache.md). Transient: the image agent's half-created
encode target broke configure for minutes (missing test/bench files
listed in CMake).

2026-09-02 LANDED: timers → SigilMeasure (e25b6ab0, c86d7862, 3b7db858;
18 sites; SigilSketchCore links SigilMeasure publicly); SigilImage
ENCODE (2f4c88b2, 64fb2e36, b19cfe7e): encode/Encode.h — Format
{Png,Jpeg,Webp,Exr}, encodeImage(pixmap|image), formatForPath,
extensionFor; Skia encoders + OIIO ImageOutput, no codec of ours;
loader source/Sink.h + Hub::write; image_encode_bench has NO baseline
row yet. Known break: threaded_story.cpp:124 (sketch; sketches last) →
Sketchbook can't relink → 7 sketch_reload ctests fail on header-newer-
than-host until the sketch pass. Text pass 2 approved (open parity
rows); directory-sketch host change waits for the motion pass (both
touch sketch/live + book).

BUDGET (user 2026-09-02): "let's slow it down. We are approaching
budget max." → the Fable test survey told to wrap up with what it has;
NO new agents launched; running builders (motion, text pass 3, emissive
fix) finish their committed work. Queued and NOT started: compose
extraction pass, namespace pass, directory-sketch host change, PLY
port, final sketch pass, weave README collapse (text pass 3 has it).
Resume only on the user's word.

STATE AT HOLD (2026-09-02): all agents finished; branch
sigil/library-campaigns pushed through c6700241 (emissive fix: 1×1 maps
ask for one level, no GenerateMips). Landed this session on the branch:
library shape (lanes, geometry kit, hardware/geometry-device/pop,
sweep+billboard pops, stamping kernel), environment (+ tone mapping,
DiligentCore helpers), typography passes 1–3 (+ README collapse), motion
consolidation, timers/encode, defects, audit replacements. NOT STARTED
(user's word): compose extraction pass (brief: scratchpad/duplication/
BRIEF-compose-extraction.md), namespace pass (BRIEF-namespace-pass.md),
directory sketches (scratchpad/sketch-modules/BRIEF.md), PLY port, test
consolidation (TEST-SURVEY.md), FINAL SKETCH PASS (sketches are broken
by design: 74 stagger sites, shapes:: includes, Material moves,
reflection_lab/paragraph_sheet/threaded_story/ruby_kenten/
annotated_margin/chrome_type unbuilt), the owner's refinement pass
(every lit plate moves; new bench arms need baseline rows:
image_encode_bench, motion_schedule_bench, geometry_kit/device benches,
material_slang_bench; weave arms per feature).

RESUMED 2026-09-02 (user): compose extraction pass launched (sole builder on build/, brief BRIEF-compose-extraction.md). Still queued: namespace pass, directory sketches, PLY port, test consolidation, final sketch pass, refinement pass.

BUDGET RESET 2026-09-02 (user): "we can continue work on all the other
initiatives." Running: compose extraction (build/), test consolidation
part 1 — non-compose/geometry/material/skia libraries (own tree
build-tests). Queued behind extraction, in order: compose 3D transforms
(scratchpad/compose-3d/BRIEF.md), namespace pass, directory sketches,
PLY port, test consolidation part 2 (compose/geometry/material/skia),
final sketch pass, refinement pass (user's).

2026-09-02 evening: extraction landed; namespace pass (Fable) and compose 3D transforms (Fable) running as the two builders on build/. Queued behind the namespace pass: directory sketches (shares sketches/CMakeLists.txt), PLY port (reconfigure), test consolidation part 2, final sketch pass, refinement pass.

2026-09-02 ~19:00: session limit killed three agents mid-step; recovered: namespace commits pushed, the 3D README section committed (fbbc3b1e), CURATION.md intact; namespace-remainder agent (Fable) relaunched as sole builder.
