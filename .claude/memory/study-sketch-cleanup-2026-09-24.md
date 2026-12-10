---
name: study-sketch-cleanup-2026-09-24
description: "Campaign 2026-09-24 (overnight, Thu): rewrite the STUDY sketches (games, films, science, patterns) onto the compose reshape vocabulary — shorter, readable, reproducible by hand, no SkCanvas, visually refreshed — while Codex rewrites the feature sketches in the same checkout; budget cap 98% weekly; wave 1 = chaucer_astrolabe, minard_1869, thaumonomicon, lain_navi — read FIRST when resuming"
metadata:
  node_type: memory
  type: project
  originSessionId: ba591369-1bbd-4387-ad69-5a7935bba924
  modified: 2026-09-24T05:23:34.618Z
---

Owner's mandate (2026-09-24 00:15): "use up to 98% of our weekly budget to clean up the study
sketches (video games, movies, scientific), not feature sketches. Collaborating with a Codex agent
that updates the feature sketches. We use SkCanvas and older API conventions; a pass onto the
compose reshape changes; a chance to visually refresh since they look janky. Mainly Opus 5.5
agents." Then: "Ideally the studies get more simple to read and reproduce by hand."

**Constraints that shaped it:** weekly all-models stood at 89% at launch (Fable 83%), so the
whole campaign is ~9 points ≈ 6–8 Opus study rewrites; the 08:30 weekday rule applies
([[weekday-0830-quiet-rule]]); Codex holds ~130 feature sketches + kit headers (Cells.h,
Heading.h, Theme.h, Theme.cpp…) UNCOMMITTED in the shared checkout, so agents touch only their
own study directory and FINDINGS.md, commit `--only` by path, never grow the kit tonight.

**Brief:** scratchpad `BRIEF.md` (durable copy in this memory directory:
`reports/2026-09-24-study-cleanup/BRIEF.md`). Fast iteration path:
`Sketchbook <entry.cpp> --frame out.png` compiles a sketch live without rebuilding the registry;
it refuses when a kit header is newer than the host ("framework headers are newer") — then
`buildslot.py build Sketchbook`.

**Study inventory (folder | stem | lines | Skia uses):** Science: chaucer_astrolabe 3036/41,
minard_1869 2854/43, chevreul_circle 1838/11, chladni_tab1 909/3, nightingale_coxcomb.
Game UI: thaumonomicon 1833/42, bg3_dice_roll 1225/23, xcom_battlescape 1829/22, ds2_bench 1388/19,
ksp_mapview 1836/10, fallout2_charsheet 1857/4, astral_tome 809/7, psx_doom_fire 818,
vagrant_story_target 731. Film: lain_navi 1006/13, eva_magi_defense 1220/23 (SKIP: includes
eva_magi_interior's header, which Codex is editing), eva_magi_deliberation 217 (the exemplar).
Esoteric: sigillum_aemeth 2015/35, thunder_fulu 2052/28, dunhuang_star_chart 2710/22.
Pattern: penrose_paving 1196/29, black_watch 1413/15, kumiko_asanoha 967/9. Type:
rota_convocationis 2273/42, matrix_rain, karaoke_wipe, axis_ripple, shipping_forecast.
Screens: twoadvanced_v4 2712/14, cde_motif 1650, winamp_base 1563/7, spacejam_1996 1487/12
(fetched art), twoadvanced_v3 1528/5. Motion: hitman_verlet 1953, genesis_fire 1798/6,
vertigo_titles 815/3. Unfoldered studies: slitscan_2001 1905/14, passive_tree 1111/14,
loot_grid 1094, world_hud 1003, daemon_console 838, aero_desktop 786, persona_menu 814, cosmati,
flourish, y2k_chrome, zellige, night_network.

**Wave 1 (launched 00:35, Opus, one study each):** chaucer_astrolabe, minard_1869, thaumonomicon,
lain_navi. Before-plates in scratchpad `before/`, after-stills in `after/`.
**Wave 2 candidates by priority:** xcom_battlescape, bg3_dice_roll, rota_convocationis,
sigillum_aemeth, penrose_paving, ds2_bench — launch only while weekly < 95%; the last three
points are the stabilisation reserve (rebuild Sketchbook, render each rewritten study from the
registry, fix forward, commit).

**FINAL STATUS (01:50, campaign CLOSED by the owner):** 15 studies COMMITTED on main, each by
explicit path — lain_navi 451963fda, minard_1869 66f61ff2e, bg3_dice_roll 8185eca8b, penrose_paving
2b0810031, rota_convocationis ad84cfb10, thaumonomicon 0986cab77, xcom_battlescape 23e1e5a20,
sigillum_aemeth f3ebbcf0e, chaucer_astrolabe 849a807c0, ds2_bench dc18a5b82 (DEAD SPACE 2's bench),
dunhuang_star_chart 09aa1eb17, chevreul_circle 51889cc6a, fallout2_charsheet f7c78a3f4, ksp_mapview
7caf52973, thunder_fulu b4a67dcd1; plus d4c747ff7 (three static studies capture at 0.05 s). All 15
compile in the registry build and render in the sweep (plates in scratchpad `registry/`).
FINDINGS.md entries added: TextPath fit-to-length (38fb89805), pin::ByLane hangs nothing in a
live-compiled sketch (d2896109b), layer-style echo ignores a text's path (9c5177a7e), Tip::Nib brush
draws white discs inside compose nodes (26eaf8719), the rewritten studies paint static art every
frame — 360–873 ms/frame vs ~60 before, gate fails (last commit of the night).

**Owner's direction at close (01:45):** "don't do this review or sweep because the plan is to rewrite
the whole flow and frankly whatever we have now is too messy." → the two frame-cost cache agents were
stopped before they committed or edited anything (tree clean in the study dirs); no final sweep, no
frame-time fix. The cache work is documented in FINDINGS only. Do NOT resume the sweep/bench
verification flow for these studies; the owner intends to rewrite that flow.

**Cost:** weekly all-models 89% → 95%; 17 Opus agents at 0.17–0.29M tokens and 6–23 min each.
**Not rewritten (for a later pass, same brief in `reports/2026-09-24-study-cleanup/BRIEF.md`):**
black_watch, kumiko_asanoha, twoadvanced_v3/v4, winamp_base, cde_motif, spacejam_1996, slitscan_2001,
hitman_verlet, genesis_fire, vertigo_titles, astral_tome, psx_doom_fire, vagrant_story_target,
chladni_tab1, nightingale_coxcomb, passive_tree, loot_grid, world_hud, daemon_console, aero_desktop,
persona_menu, matrix_rain, karaoke_wipe, axis_ripple, shipping_forecast, eva_magi_defense (after
Codex's eva_magi_interior edit lands). Lessons for that pass: the brief must say "keep or add ONE
Cache::Texture over the static subtree" (deleting caches wholesale caused the frame-cost regression);
name the game correctly in the prompt (ds2 = Dead Space 2); the agents' own plates are 1x `--frame`
stills while the sweep renders 2x.
