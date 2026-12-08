---
name: sketch-review-campaign
description: "2026-09-01 user asked for a formal one-by-one review of all ~106 sketches: rewrite the ones never revised against today's libraries, consolidate the trivial one-dial API demos; review records in scratchpad/review/, user will hand down decisions as the review proceeds"
metadata:
  type: project
---

Started 2026-09-01. The user's framing: sketches were written at very
different stages (first-git dates 2026-07-19 → 2026-09-01), most were
moved into the registry mechanically, "at least the ones that haven't
been officially updated should be revised", and many are "so simple
they should be consolidated".

Method: 14 read-only opus review batches (A sets+geometry kit, B compose
API demos, C1/C2 catalog, D kinetic type, E1/E2/F1/F2 plates, G1/G2
games, H1 screens, I1/I2 web/desktop chrome) against a shared brief
(scratchpad/review/BRIEF.md): per sketch — subject, vocabulary era with
verified `local helper → library verb (header)`, local helpers, motion
path, header-comment conventions, freshness evidence, verdict
KEEP/REVISE/REWRITE/CONSOLIDATE/DELETE, effort. Then a cross-batch
consolidation map. Names for merged sketches are † proposals — the user
picks.

**How to apply:** do not rewrite or delete any sketch until the user has
decided per record; large catalog reconstructions are judged on era and
freshness, never size. Related: [[compose-sketch]],
[[human-chunked-code]], [[animation-grammar-priority]].

User decisions 2026-09-01 on the wider list: the PRODUCT (spellcircle
app) is theirs to handle — do not touch it; library EXTRACTION to own
repos is "a much, much later concern", requirements are still nascent.
What they want instead: SANDBOX WORKSPACES — a workflow for drafting
sketches OUTSIDE this repo ("there isn't really a clear workflow on me
setting up sketches independent of this repo. I'd like to create
sandbox workspaces that'll allow me to pull things up"). Design pending;
ground truth in scratchpad/workspace-ground-truth.md.

WORKSPACES ground truth (2026-09-01, scratchpad/workspace-ground-truth.md):
an external .cpp ALREADY compiles+renders with --frame/--bench (flags
file build/bin/Release/sketch_flags.rsp, links against the running
process); the WINDOW ignores the path (main.cpp rebuilds paths from
SIGIL_SKETCH_DIR — README claim is a standing doc defect); --assets
<dir> exists undocumented; registry is compiled-in and frozen, hot-
loaded external sketch is unnameable; sweep/ledger are registry-only;
sibling headers work, second .cpp rejected, header edits don't trigger
rebuild. Options: thin (4 edits in book/+live/), medium (--workspace
<dir> scanned into session-local entries, Host wired into Sweep), full
(installed SDK, large, only buys checkout-free machines).

USER DECISION 2026-09-01 on chaucer_astrolabe: it is ~90% of full-tier
wall time (95 plates < 2 min; chaucer alone 26+ min, 40-min override in
plate_ledger.py SCENE_TIMEOUT_OVERRIDES). User: "make it simpler, easier,
faster, more cached ... if it accounts for a majority of the time, then I
vote getting rid of it." Plan: explicit Cache hints on its three full-
canvas grains + an earlier declared moment + delete the override; if
still over budget, stand it down from the full tier; delete only as last
resort. TOOLING ASK: "fast, decisive, conclusive" — per-scene budget that
fails (no override table), progress streamed per scene (silence reads as
a hang), one gate task running quick tier + scoped tidy + scoped tests in
parallel with a single verdict; full tier only pre-push.

MERGED REVIEW (2026-09-01): scratchpad/review/REVIEW.md (711 lines) and
the page built from it (scratchpad/review/sketch-review-ledger.html).
Verdicts: KEEP 17, REVISE 71, REWRITE 5 (botanical, cde_motif,
crt_bloom, pop_lanes, vertigo_titles), CONSOLIDATE 13 into 9 † groups
(scene_surfaces, mesh_generators, blend_options, bound_lane,
volatility_cost, cross_library, effect_seam, shape_tour, pop_order),
DELETE 0. Top duplicated helpers: local type() 33–37 sketches, face
ladder 36, hand oscillators 22+, no ctx.canvas() 22, captioned specimen
cell 14+ (strongest kit candidate). 40/106 declare no capture moment;
ctx.measured has zero users; 14 sketches ship false library claims.
Awaiting the user's per-row decisions.

PASS ORDER (user 2026-09-01, "apply as given"): (1) tree-wide
substitutions (brief: scratchpad/review/SUBSTITUTIONS-BRIEF.md);
(2) capture moments + false claims; (3) VISUAL RE-EVALUATION against
source material — user: "some of the sketches could use a visual
refresh or re-evaluation against their source materials with our
current library" — per reference reconstruction (~50, Study·/Catalog·
folders): plate beside the fetched reference, list visible
divergences, name the library verb that now closes each or mark it a
TASTE CALL (taste calls go to the user via AskUserQuestion with both
images; visual taste is always theirs); (4) merges; (5) rewrites;
(6) per-batch revisions.

78d46e94 chaucer: 1641 s → 129 s (Cache::Texture on nine procedural
nodes — explicit hints ARE honoured with promotion off; Picture is a
no-op for a bare fill leaf), moment 22.1 s (settled), plate rebased
with cause (bake requantisation worst 6/255; projection re-anchored).
SCENE_TIMEOUT_OVERRIDES = {} (over budget FAILS by name). Sweep prints
per-scene completion lines. Slowest scene now penrose_paving 190 s;
default ceiling 300 s. Full tier 96/96 byte-neutral after rebase.

VISUAL PASS, screens batch (scratchpad/visual/screens.md; page
scratchpad/visual/screens-judged.html): FAITHFUL 3 (eva_magi_defense,
twoadvanced_equipment, daemon_console), REFRESH 25, RE-EARN as sets 2
(vagrant_story_target, twoadvanced_v4), taste-first 2 (bg3, astral).
Defects: Sweep.cpp:346 clamps device scale to 2400/width (pixel-exact
plates at 1.875x); shipping_forecast plate shows "SLGT1Y" mid-scramble
at an undeclared moment; twoadvanced_v3 ledger plate is the cold-cache
picture; aero_desktop's glass subject absent (smooth wallpaper);
cde_motif antialiased + oversized type, mis-assigned colour set.
USER DECISIONS (T1–T3): Study plates show the ARTEFACT ALONE
(annotations → header/caption band outside the artefact); CUT the
"TECHNIQUE STUDY 0n" ordinals; HONOUR a declared integer oversample
(new declaration on the sketch; ceiling stays for the rest). Per-sketch
calls S1–S19: the user answers BY LABEL IN CHAT; unanswered = unchanged.

SCREENS TASTE CALLS ANSWERED (2026-09-01): S1 vagrant → RE-EARN AS A SET;
S2 bg3 → invert to near-black; S3 twoadvanced_v4 hero → light as a set;
S4 v4 → restore the reference's empty lower half; S5 ds2 → keep trees;
S6 ds2 → KEEP THE GLASS (translucent over a room/backdrop); S7 spacejam
→ leave approximations; S8 eva_interior → keep flat; S9 eva_interior →
re-sample panel blue from the cel; S10 lain → upright plain sans; S11
shipping_forecast → tie ring to geography; S12 karaoke → 1985 CD+G
vocabulary; S13 loot_grid → rebalance toward D2's tall panel; S14
persona → designed overlap, keep; S15 y2k → give the era its ground;
S16 cde → full-contrast pinstripe; S17 world_hud → put a world behind
it; S18 matrix_rain → thin toward the film; S19 astral → artefact alone.
PLATES BATCH (scratchpad/visual/plates.md): FAITHFUL 3 (black_watch,
tategaki, mawarikomi), REFRESH 24, RE-EARN 4 (tile_map, botanical,
flourish, organic); 19 taste calls P1–P19 asked in prompts.

PLATES TASTE CALLS ANSWERED (2026-09-01; page
scratchpad/visual/plates-judged.html): P1 minard → follow the sheet
(buff cream); P2 coxcomb → match the print's pale palette; P3 coxcomb →
follow the lithograph's inner region; P4 chevreul → lift toward the
wall; P5 chladni → keep grain; P6 chladni → thinner arms/hubs per the
engraving; P7 penrose → keep two-tone; P8 black_watch → damp twill to
sheen; P9 black_watch → Modern palette; P10 sigillum → go to WAX;
P11 dunhuang → SET the Chinese columns; P12 dunhuang → apparatus
lighter than the ink; P13 cosmati → follow the marble; P14 zellige →
BECOME A WALL; P15 chaucer → flatten to even brass; P16 ui_particles →
keep density (scale point); P17 night_network → SAMPLER; P18 rota →
engraved/calligraphic names; P19 ember_decode → EMBER.
loot_grid (user): tile a procedural stone/leather/gold ground from the
material kit (no proprietary assets fetched) and use the sketch to try
more game-UI constructions.

VERIFICATION POLICY (owner, 2026-09-01): per commit the verdict is
`python3 scripts/gate.py` (quick tier within ceilings, scoped tests,
check). The FULL plate tier runs only where plates are meant to move
(rebase the named scenes with cause) and ONCE at the end of a pass,
which must be byte-neutral for every scene not named; an unexpected
mover is bisected over the pass's commits, not answered with more
sweeps.

PASS 1 LANDED (8 commits 969b8746..a6e417a0): PRNG
core::noise::xorshiftNext/xorshiftUnitNext in sigilcore/compute/Noise.h
(name † — alt scatterNext; USER TO PICK); type()/pickFace in 37; hex/
alpha/mul in 20; motion::ramp re-export + easeOutCubic in 8; chamfered
in 2; canvas+captureAt in 44 (4 moments moved: ds2 2.5, genesis 4.6,
vertigo 5.2, winamp 7.4); §5 claims in 66 (12 plates moved: shipped
strings); dead code in 13. FINDINGS.md created (6 entries). NOT
substituted (rounding differs): easeOutBack (4), easeOutQuint/
easeInOutQuad, kumiko toothEffect, cde C(), CRT overlay (3), pixel type
(4), harmonograph/spiral, Material::amount — per-sketch revision items.
Face pickers with Normal()/Bold() last resort (12) = fixes, not
substitutions; 9 resolve via ctx.fonts. manuscript styleAt() missed
(one-line type({.color8}) later). Oscillator→bind migration: none
verbatim; persona_menu and loot_grid nearest.

2026-09-02: f880d27d ctx.oversample(n) (CanvasSpec.oversample, Sweep.cpp
uses it exactly, outranks kPlateWidthCeiling; SweepTest fixtures);
856acd21 the eight pixel-exact sketches declare 2 (plates grew; xcom
8×8 blocks 100% uniform = grid proven; fallout2 geometry matches).
REFRESH agents launched: screens (27 incl. 3 re-earned sets) and plates
(24); each applies the REVIEW REVISE items for its sketches in the same
visit. Remaining after them: merges/rewrites brief; REVISE-only
remainder (batches A, B, D leftovers + faithful ones' REVISE items).

PERFORMANCE RULE (user 2026-09-02, "don't forget to account for
performance where you can; world hud is running at 40fps"): every
refreshed/merged/rewritten sketch must pass --bench (60 fps gate) AND
--window-bench at 1440x900@2x at or above its bench/app_fps_Release.json
baseline (never rebased downward); added static work gets declared
caches; app_fps_ledger runs at the end of each pass and movers are
reported. world_hud (S17: world behind the HUD) must not cost the
frame — stand-in scene or cached still if a live set is slow.

PLATES REFRESH LANDED 2026-09-02 (24 commits 67014903..91ded85e; all
within band on the window lane; bench speedups: gerstner 18.9→2.2 ms,
motion_poster 28.9→7.3, chevreul 100.9→30). LEFT FOR LATER: chaucer's
33 thorns/dog's head/birds; night_network SAMPLER restructure (own
visit); dunhuang P11 Chinese columns REVERTED — vertical text runs in
an absolutely placed leaf draw NOTHING (compose defect → FINDINGS);
penrose arc-chain radius (header proves a=½ is forced; OWNER call);
kinetic_card anthology cut (OWNER call); pre-existing raster --bench
failures stated in commits: penrose 568 ms (300 shader setts), kumiko
55, rota 41, chaucer 41, chevreul opening cascade. Two divergences did
not reproduce (bousen highlight blocks; gerstner gutters).

WINDOW-LANE RULE: `app_fps_ledger.py` presents real windows; two runs
cannot share one display (a shared run's numbers are void). The
whole-registry sweep runs ONCE, ALONE, at the end of a pass — never
concurrently with another agent that opens windows. Per-sketch
`--sketch` runs are the per-commit check.

SCREENS REFRESH LANDED 2026-09-02 (27 + 2 perf commits, e2c416d9..c934a8b7
etc.): vagrant_story_target and world_hud are SETS now (registry 106 /
12 sets); twoadvanced_v4 stays canvas with a world-baked hero (page is
a document — stated in header); PixelType coverage() slack fix (kit);
app_fps_ledger whole registry 106 identical / 0 slower; full+world+
quick tiers byte-neutral. Ten sketches fail the raster --bench gate
(all pre-existing; four improved; loot_grid now passes). TOOLING
DEFECT: two concurrent `--rebase` writers clobber the shared
build/plate_baseline_Release.sha256 — never run two rebasers at once;
fix = atomic merge/lock in plate_ledger (remainder pass / FINDINGS).
Pushed.

MERGES/REWRITES LANDED 2026-09-02 (13 commits a3db4583..e02f3a53):
registry 100 sketches / 11 sets; † names used as proposed
(scene_surfaces, mesh_generators, blend_options, bound_lane,
volatility_cost, cross_library, shape_tour + hit_slots, pop_order,
VerticalSpecimen.h, twoadvanced.h); rewrites crt_bloom, vertigo_titles,
cde_motif. effect_seam NOT merged (crt_bloom rewritten instead).
Full tier: 80 identical + crt_bloom moved + 8 new, baseline 94→89.
cross_library 38.8→2.29 ms. Pre-existing gate failures twoadvanced_v4
and vertigo_titles (CPU-raster floor, stated in headers). OPEN (owner):
the five pop sketches after pop_order — pop_deform vs deformed_cloud
are one API on two tiers.

REMAINDER PASS LANDED 2026-09-02 (13 commits 8de14eca..21a79c98): ledger
fixes (plate rebase atomic under flock + rename; window lane keyed by
stem, 15 keys migrated), batch A/B/D/C2/I1/H1 code-level items, seven
fontManager ladders → pickFace (two had the WRONG fallback style), 8
plate-moving substitutions REVERTED to original hashes (owner: plates
stay). Dunhuang vertical-leaf: NOT reproducible (probe at
scratchpad/probe/vprobe.cpp). FINDINGS.md: 10 entries incl. 4 bench
failures (blur_falloff 18 ms, daemon_console 32 ms, eva_magi_defense
p99 23.6, chaucer + nightingale). LEFT (owner's picture calls): the
MeshStyle::lit=false substitutions (4), yarn_marquee uv, scattered_model
rampBy, blur_falloff/matte_luma phase, frame_asset kit frame,
nightingale onPath labels, chaucer rete, night_network sampler;
ui_particles alone in Catalog·Scale after nine_slice refiled. REVIEW
CAMPAIGN'S AGENT WORK IS COMPLETE.

CURATION PASS (user 2026-09-02): "some sketches are kind of arbitrary
... really erroneous or could be better elaborated" → read-only Fable
survey judging each sketch as a PIECE (subject clear? arbitrary?
erroneous? elaboration plan? verdict KEEP/ELABORATE/MERGE/CUT/REWRITE
AS A STUDY) plus a note on the registry folders:
scratchpad/review/CURATION.md. Feeds the final sketch pass; decisions
go to the user as prompts.

CURATION STOPPED AT BUDGET (user 2026-09-02): the agent writes CURATION.md with what it read and marks the unread sketches/feature rows; resume the pass from that list later.

CURATION.md WRITTEN (2026-09-02, cut off by the session limit but
complete for 89 sketches read in full + 1 header-only; 16 NOT REACHED —
listed under '### NOT REACHED — resume from here', canvas studies in
Game UI/Film/Motion + vagrant_story_target). Sections: records,
decision table, CUT/MERGE list (frame_asset → covered by nine_slice;
motion_poster → kinetic_card + bound uniforms elsewhere; blend_spine →
blend_options; query_probes → hit_slots), ELABORATE ranked
(nightingale onPath runs; floating_panels through painterRuntime;
scattered_model PLY round trip; volatility_cost stats on the plate;
tile_map re-recording chunk; pop_deform; kinetic_card fx specimen;
crt_bloom A/B), folder note, (A) extraction candidates, (B) feature
coverage matrix per library with NONE/? rows (e.g. geometry Contour
corners/Pose/poseAlong NONE; ops::offsetBy NONE). PLANNING ONLY; the
user decides per row before the sketch pass.
USER 2026-09-02: the four curation CUTS accepted (frame_asset, motion_poster, blend_spine → blend_options, query_probes → hit_slots) — executed in the sketch pass. Remaining curation verdicts (ELABORATE list, REWRITE AS A STUDY rows, folder note, coverage gaps) still to be put to the user.

## Curation decisions (owner, 2026-09-02) — binding for the sketch pass
- ELABORATE/REWRITE: ALL seventeen taken — four library adoptions (nightingale onPath, sigillum crossing rule, mesh_normal_bridge bevelNormals, pop_deform both rows), all nine content elaborations (kinetic_card fx specimen, manuscript named codex + dropCap, crt_bloom A/B with field::crtOverlay, nine_slice density + lattice trap, material_child over stack, zellige θ sweep, kumiko one-cell inset, floating_panels --gpu painterRuntime, scattered_model encode::ply round trip), all four rewrites (volatility_cost caching proof, tile_map memo chunking → Kit·API, yarn_marquee hung rail, shape_tour silhouette shelf).
- FOLDERS: all five — Kit → "Start & fixtures"; new "Specimen" row; "Type & grid" → "Type"; cosmati → Study·Pattern, tile_map → Kit·API; shapeworks_lab display name = stem.
- EXTRACTION: the nine lifts in the sketch pass (specimen Cell/Sheet kit, material Bank, stone/timber/latten/board recipes, styles bevelPair/brackets/tickRail/scanlines, groove brush, path::smoothThrough + insetPolygon, world::kit rail presets, host textureScene/bakeSet/requireCached, kit::console + test::check/measure::Table adoption); the four designs (spring, Ribbon::join/widthAlong, layouts::Table, encode::geo/Pool tween/hsv) wait.
- COVERAGE SKETCHES: ALL (~50, CURATION.md §7) as a batch AFTER the sketch pass.
- THE UNREAD 16: judged during the sketch pass by the converting agent (record a verdict per sketch in CURATION.md).
- SIGIL_SKETCH_ONLY stays (documented).
- Still standing: agents never iterate on taste; plates the owner did not ask to move stay byte-identical; ember_decode stays the pre-refresh version.
- 2026-09-02 (owner, for the sketch pass): REPLACE MECHANISMS — hand-rolled easings/steppers/decay/cascades/SkSL materials/atlases/masks → SigilMotion and the material model; plates MAY move, cause named per commit, owner rebases. DRAW RUNTIME: a sketch that already used custom() for several parts becomes a draw sketch (candidates psx_doom_fire, hitman_verlet, genesis_fire, slitscan_2001, vertigo_titles). Coverage sketches may use Draw where shorter for drawing-shaped capabilities.
- 2026-09-02 (owner): the ~50 coverage sketches START NOW, one Opus agent at high effort in its own tree (build-cover, SIGIL_SKETCH_ONLY=card_flip, live `--frame` compiles); existing sketches may be REMOVED in favour of a feature sketch that covers them — the agent reports a supersession table, the owner picks the removals. Runs concurrently with Phase A (lifts) and Phase B (conversion).
- 2026-09-02 (owner): byte identity WITHDRAWN for the pass — "go wild", rebuild each sketch on the latest features to show the work off; plates all move; owner rebases at the end.
- COVERAGE BATCH PARKED 2026-09-02 (owner near session limit): 2 of 55 written and pushed (crossing_rule b24e461b, codec_roundtrip 3921ecc4, both Kit · API canvas sheets, captureAt 0.05). RESUME from the agent's ordered list of the 53 left (geometry 8: contour_poses, formation_bands, pop_billboards, pop_math, curve_shelf[Specimen], corner_notched, svg_silhouette, frame_grid; material 11; compose 8; typography 6; weave 3; motion 3; world 5 sets; image/loader/etc 9 with usd_roundtrip/web_script/half_float blocked until SigilUsd/SigilScry/SigilSkia are linkable from a sketch). Resume brief: scratchpad/cover/BRIEF.md; renders in scratchpad/out/. build-cover/ (184 MB) LEFT IN PLACE with a tree-local linker workaround force-loading ten archives the book's force-load list omits (defect forwarded to the host-prep agent; `rm -rf build-cover` when abandoned). Supersession so far: scattered_model's codec elaboration is redundant beside codec_roundtrip (keep its own subject). Every coverage sheet carries a local cell() until the specimen kit lands; adopt it then. encode:: writes PLY only (the §7 "OBJ/STL/glTF" wording was wrong).
- 2026-09-03 (owner): "our goal is to migrate the sketches. Prioritize trying to get it built" — the sketch conversion (Phase B) and a tree where SigilSketches + Sketchbook build with EVERY sketch come before coverage sheets and further lifts; the host agent was reordered to deliver a hot-loading Sketchbook first, then Phase B launches (Opus, three agents by folder).
