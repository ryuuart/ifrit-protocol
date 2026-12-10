---
name: morning-review-2026-09-02
description: "Decisions taken autonomously overnight 2026-09-01→02 under the user's instruction 'keep on going for the rest of the night; go with the recommended path at a fork but note the issue so I can review it tomorrow' — each entry is a fork, the path taken, and why"
metadata:
  type: project
---

Instruction (user, late 2026-09-01): "Keep on going for the rest of the
night. Go with recommended path if you run into a fork, but note the
issue so I can review it tomorrow and we can amend as required."

Queue in flight at that moment: refresh agents (screens, plates) →
merges/rewrites → REVISE remainder → library shape (lanes → shape →
Diligent, device home = †SigilCoreDevice) → environment campaign →
text campaign; plus ASan pin hardening and the add-test helper /
benches trial when the tree allows an exclusive build.

## Forks taken (append as they happen)

1. Performance gate added to every refresh pass (user's world_hud
   40 fps report): --bench + --window-bench ≥ baseline before commit;
   app_fps_ledger at the end of each pass. Both refresh agents told
   mid-run; earlier commits in those passes were not re-measured —
   the end-of-pass ledger run catches them.
   NOTE: bench/app_fps_Release.json has the HUD sketch at 120 fps
   (1440x900@2x); the 40 fps seen was either the screens agent's
   in-flight world_hud build (shared binary) or a larger window than
   the lane measures — if the latter, the lane needs a second window
   size (the user's) in its baseline. To confirm tomorrow.

**How to apply:** review each entry; the commits are on main and each
entry names its library and commit so it can be found and amended.
Related: [[decisions-2026-09-01]], [[sketch-review-campaign]].
6. twoadvanced_v4's hero: S3 said "light it as a set"; the agent baked
   a world scene INTO the canvas page (the page is a document, a set
   would drag 2,900 lines of chrome through a texture) — taken as the
   honest reading of "light it"; amend if you wanted the page itself
   to be a set.
7. Ten sketches fail the raster --bench gate (pre-existing) while
   passing the window lane; same rule question as item 5.
8. Concurrent plate rebases clobber the shared baseline manifest —
   tooling defect queued (lock or atomic merge in plate_ledger.py).
9. Disk: root volume was at 23 GB free, under the 25 GB line the
   sanitizer lanes need. Deleted the regenerable vcpkg buildtrees and
   packages (~16.6 GB) and the scratch port install roots (~3 GB);
   kept the binary cache. If you keep buildtrees for debugging a port,
   they are gone.
10. effect_seam merge not taken: crt_bloom was rewritten standalone
    (batch B's own preference) — crt_bloom and blur_falloff stay two
    files.
11. Batch A's open question left untouched: after pop_order, the pop
    sketches (pop_deform, pop_stamps, pop_prims, deformed_cloud) — the
    batch thinks pop_deform and deformed_cloud are one API on two
    tiers. Your call.
12. Window-lane baseline: adopted rows for the nine merged sketches by
    scoped rebase and dropped the fifteen retired rows by editing the
    JSON (no existing row rewritten). twoadvanced_v4 and vertigo_titles
    still fail the raster 60 fps gate (pre-existing, CPU floor stated
    in their headers).
13. Window-lane baseline (f1a199f6): while pruning the retired rows I
    first deleted fourteen LIVE rows because the ledger keys rows by
    the first word of a display name ("aero desktop" → "aero");
    restored from git and redone correctly (100 rows = 100 sketches).
    The keying is a ledger defect, queued in the remainder pass with
    a key migration that changes no numbers.
14. The user judged some visual refreshes WORSE (ember_decode's burn
    gone). Remainder agent told to skip every visual-composition item;
    visual work is now the user's, with the editing guide sent. The
    other ~50 refreshed plates from the two passes are unreviewed by
    the user — each refresh commit names what it changed, and
    `git checkout <hash>^ -- <file>` takes any one back.
15. ember_decode: my rework (c99c5fee) was also not wanted — the user
    preferred the ORIGINAL burn; the sketch is restored to its pre-
    refresh file (774a01a0^) and rebased. The library's MeterPlacement
    addition stays. Lesson recorded in [[visual-work-is-the-users]].
16. The user went offline mid-session (2026-09-02 morning) while the
    REVISE-remainder agent was running: on resume check `git status`
    for its uncommitted work and `git log` for what it committed; the
    queue after it is unchanged (test helper + benches trial → library
    shape [lanes, shape, Diligent w/ SigilCoreDevice] → environment →
    text), briefs under scratchpad/.
17. Remainder pass reverted eight substitutions that moved plates
    (floating_panels, pop_prims, pop_stamps, yarn_marquee, blur_falloff,
    frame_asset, matte_luma, nightingale_coxcomb, scattered_model) —
    each is a one-commit change you can re-apply if the picture is
    acceptable; the list with causes is in the agent's commit b8ffcf37.
18. nine_slice refiled to Kit · API leaves ui_particles alone in
    Catalog · Scale — fold that folder or move ui_particles.
19. FINDINGS.md has 10 entries, four of them pre-existing raster bench
    failures; the sketch review's agent work is complete.
20. USER SAID STOP (2026-09-02 morning). The test-helper/benches-trial
    agent was killed before it edited anything; tree clean at ae84f7d9,
    all pushed, nothing running. Queue paused at: test helper + benches
    trial → library shape (lanes, shape, Diligent/SigilCoreDevice) →
    environment → text. Resume only on the user's word.
21. The user's verdict on the night: the per-commit verification I
    imposed (gate, full tiers, window lane, sanitizer) is why the
    typography campaign was never reached. New standing rule in
    [[code-fast-verify-once]]. The briefs under scratchpad/ still carry
    the old verification paragraphs; they are superseded and must be
    rewritten before any of them launches.
22. Diligent split deferred (agent's reasons: device value under
    concurrent edit; Gpu.h is frame-shaped and needs a real split).
    Taken as: its own pass after the environment campaign, plan
    amended. ResolvedProp/resolveProp moved to motion with the lanes
    (forced by a call), against the plan's "stays in core" line.

MODE CHANGE (user, 2026-09-02 morning): "don't just take the recommended
anymore. I am awake now. Please prompt and confirm with me design
decisions." → AskUserQuestion for every design fork; recommended-path
autonomy was for the night only.
23. Concurrency cost: three builders on one build/ gridlocked it (a
    dozen queued vcpkg configure locks, load 85); the text agent made a
    private build-weave/ tree. Consider two builders max, or per-agent
    trees reusing vcpkg_installed. Also: unscoped `git commit` by
    agents swept others' staged files into four commits — content is on
    the branch, messages are wrong (22370677, 96704cb8, f0989420,
    d3712b66); the path-scoped commit rule needs enforcing (a hook or
    `git commit --only` in every brief).

## Later on 2026-09-02 (for the owner to amend)
- **Directory sketches landed** (049dc931…e733d630): a `.cpp` in a directory of its own stem is the entry, every other `.cpp` there is a unit; `sketches/shared/` is the one non-sketch directory, spelled `<shared/Name.h>`, compiled into every sketch's dylib so a shared edit rebuilds live. dunhuang_star_chart is the proof (Catalogue.cpp unit, 1,186 lines of tables).
- **`SIGIL_SKETCH_ONLY=stem;…`** (55a7fb5d) — the agent's own addition, kept pending the owner's veto: narrows the registry a tree carries, the only way Sketchbook links while 97/108 sketches are broken by the library passes.
- Open small questions: `captures/` is not gitignored (lain_navi-001.png is tracked); a workspace has no `shared/` of its own; the headless sweep mounts one asset root, a directory sketch's own `assets/` is seen by the live host and `--frame` only.
- Curation decisions are written as prompts at scratchpad/review/CURATION-PROMPTS.md (P1–P5); none taken.
- **Landed and pushed later on 2026-09-02:** SigilDraw (0ce7404e…d38e3081: p5 verbatim Pen, `draw` runtime, `compose::draw` door, `Pen::element` reverse door, two unbuilt p5 sketches); compose consistency (c595e1a0…e7194bde: typography values in typography/, TextFx → kit/Kinetic.h, instances → core, Element.cpp → eleven files, `Element::atRest()`); directory sketches. Library tree quiet at e7194bde.
- **Sketch pass Phase A launched** (two Fable agents on build/): the nine lifts as rewrites (compose/material: specimen Cell/Sheet, Bank, stone/timber/latten/board, styles chrome, groove, console+check; geometry/world/host: smoothThrough/insetPolygon, rail presets, textureScene/bakeSet/requireCached) + SigilDraw link lists + Session pointer/key wiring + the compiling-stem list. Phase B (conversion by folder, `--frame` live compiles against a Sketchbook narrowed with SIGIL_SKETCH_ONLY) follows; Phase C (~50 coverage sketches) after the owner sees plates.
- Owner's refinement pass will need baselines for draw_bench, sketch_draw_bench, compose_draw_bench, and every lit plate moves.
- 2026-09-03 01:30 session limit killed both Fable lift agents. LANDED: lifts 1 (specimen cell/cells/sheet 4d12d005), 4 (pixel styles 559432c5), 5 (groove dc5e784a), 6 (verification table b364311c), 7 (smoothThrough/insetPolygon d5d75166), 8 (world rails 4f4454f8). IN FLIGHT, uncommitted in the tree, resumed on OPUS agents: lifts 2–3 (material Bank.h, Grained.h/.cpp, Patterns.h θ on girih8, kit test, slang test) and 9 + host trio + build prep (sketch canvas/set Context.cpp, Assets, loader Network/Mounts requireCached, cmake/SketchLinkSurface.cmake, book force-load derivation, SketchbookView pointer/key wiring).
- 2026-09-03 02:00: host built (ec6045c3: force-load surface DERIVED from the sketch target's link closure, 69 archives; draw runtime linked; build/ configured SIGIL_SKETCH_ONLY=card_flip;crossing_rule;codec_roundtrip). 17/114 stems compiled at that point. PHASE B LAUNCHED on Opus: B1a (Kit/API/Draw, 32), B2 (Type, 19), B3 (Science/Pattern/Esoteric, 11) hot-loading against build/'s host; B1b, B4, B5 follow. Host agent resumed on (C) textureScene/bakeSet/requireCached + pointer/key wiring, relinking Sketchbook once at the end. Coverage agent continues in build-cover.
- 2026-09-03 02:40: all nine lifts + host trio LANDED and pushed (f1d7b31b…48cc5e4e: textureScene/bakeSet/requireCached, pointer/key wiring; the clock-reversal remake guards are deleted by design — a session's clock never reverses). B1b launched (Sets + Catalog non-type). Running: B1a, B2, B3, B1b, coverage. Pending: B4 (Screens+Film), B5 (Game UI+Motion, judged). Coverage sheets landed so far: crossing_rule, codec_roundtrip, contour_poses, formation_bands, pop_billboards, over_under (+ more as it goes). Interactive check still owed: click a canvas and press a key in the window (QML pointer/key wiring verified only by build).
