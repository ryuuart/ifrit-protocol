---
name: findings-and-redesign-queue-2026-09-29
description: "Owner 2026-09-29 20:30: 'fix these findings and continue the redesign passes' — the wave plan (library findings by library, two builders max; study redesigns three at a time), what launched, what waits — read FIRST when resuming"
metadata:
  type: project
---

Briefs: scratchpad of session 6ebb2435 — `BRIEF.md` (sketch redesign, root-cause rule, stale-host
protocol) and `LIBRARY-BRIEF.md` (findings pass). Copy them into `reports/` if the session ends.
Budget at launch: weekly all-models 69%, Fable 51%; stop launching at 90% ([[pace-against-plan-limits]]).

**Wave 1 (launched 20:35 Tue, Opus):**
- L-geometry: rail off the centreline rounds corners (+ simplify sigillum_aemeth); varying rail's fold.
- L-material: parseColor → SigilMaterial (+ sketches parsing hex); grained on dark grounds;
  phosphorBloom cropped to its reach; sparkle uses extent.
- S: vertigo_titles, matrix_rain, fallout2_charsheet (before plates in scratchpad `before/`).

**Waves to come (library, ≤2 at a time, one library area each):**
- L-compose-cascade: rule can state a stroke; rule effects reach the matched element; a var holds a
  material; echo/shadow/tint/LayeredBrush take a Fill (currentInk, var); keyframe colour terms.
- L-compose-text: scramble takes UTF-8; TextPath fit-to-length on a closed baseline; percentage +
  pixel inset on textAttach; skew composes as CSS or an ordered transform list; glyph-outline
  decoration follows deformed glyphs with per-glyph colour; leaf-taking measure doors (runPens,
  fitRun, atCapHeight, metrics, axis query).
- L-compose-misc: keyless node named by place in the operator-order report; open-path wire hit test
  + additions state identity verbs; recipe-backed fill re-bakes on describe; grid-cell percentages
  resolve against the cell (owner not yet asked — recommend cell); Cache::Group sub-pixel re-bake.
- L-python: bind connect::Along, pin::, outline::, stamp::; path construction in sigil.geometry;
  escaped Connection closes with the session.
- L-data-sketches: ten Data sketches onto connectionReadout.
- OWNER DECISIONS before touching: MAGI tube light (visual), surface lit in light (every lit plate
  moves), explicit bakes vs reference samples, zoom re-raster (measure first), pipeline precompile
  of a selected sketch's stack. The three plate-ledger entries are owner review items, not fixes.

**Study redesign queue (after wave 1):** ds2_bench, penrose_paving, winamp_base; minard_1869,
lain_navi, spacejam_1996; slitscan_2001, twoadvanced_v4, genesis_fire; then the rest of the
not-yet-redesigned list in [[study-sketch-cleanup-2026-09-24]]. Each: before plate, after plates
sent to the owner, gate + window bench reported, no hacks.

**STATE 2026-09-29 ~23:00 (5-hour window at 94%, weekly 80% — launching STOPPED):**
DONE and verified: matrix_rain (9b0ce1e98, 45cd54a38), fallout2_charsheet (020d4b180, 524f4fe5c),
vertigo_titles (a143c0137, 36d1ca993, now a directory sketch), ds2_bench (cc44714db, 5813bd6b0,
d4ae7d12e); geometry rails (d1d1f0f91, 5ed390337) + sigillum simplified (1bf4a8078); material bundle
(116cd4e5c parseColor, 92f2225b5 grained, 0449a0b38 phosphorBloom, 4f7a8c977 sparkle, sketches
06ae6b102 2e585a5f2). penrose_paving redesign committed (9ea9d9239, f00c1c534) — report not yet
read. IN FLIGHT when the window closed: compose-cascade agent (large uncommitted compose edits;
its StrokeLayer→Fill change BROKE the Sketchbook build at eva_magi_defense/DefenseLayout.h:163 —
told to update consumers and commit a building state), winamp_base and minard_1869 redesigns.
FIRST THING on resume: `git status`; if compose edits are still uncommitted and the host does not
build, finish the cascade agent's work (consumers of StrokeLayer) before anything else.
OWNER DECISIONS pending: where the sparkle test lives (rec: text paints into a kit); grained as a
material primitive vs a named look; grid-cell percentages resolve against the cell; the three
"another hand" FINDINGS entries swept into 36d1ca993 / d1d1f0f91 / 5ed390337 (Codex's).
Still owed from the material agent: --frame stills for axis_ripple, elastic_type, chladni_tab1,
nightingale_coxcomb, shipping_forecast, text_paints; karaoke_wipe bench with the one-node bloom.
Weekly: hard stop at 90%; the window resets ~06:20Z (01:20 CDT) 2026-09-30.
winamp_base: committed f9f946f40 UNCOMPILED (edits after its last build: pointer, wide M/W
glyphs, analyser levels, 11 px playlist Arial) — on resume: compile it, fix, take after stills
(7.4 s and ~10 s), --bench and --window-bench, check "My Com puter" label spacing. First
compiled version's still: scratchpad work/winamp_base/a.png; its gate read p50 1.1 / p99 2.9 ms.
minard_1869: rewrite UNCOMMITTED and NEVER COMPILED in the shared tree (entry + data/march.csv,
data/temperatures.csv with a new `day` column); backup of the agent's own draft at scratchpad
work/minard_1869/draft/ (the tree copy counts 581 lines vs the agent's ~530 — another hand may
have touched it; diff the two first). On resume once the host builds: --frame, fix compile
errors (suspects: Fill::var on a ribbon, .fontSize()/.marginTop() verbs, pen textFont(Type)),
retune cities.csv label offsets for the 2560x1240 canvas, stills at 33 s and 10 s, benches,
commit by path, then remove its name from the static-art FINDINGS entry.

**RESUMED 2026-09-30 01:20 (window reset; weekly 82%):** winamp_base compiled after one stray
brace (fe9a590d3); minard_1869 compiled clean and committed (e0daba6b8; labels/retreat geometry
still want a tuning pass; gate p99 15.3 ms — tight); all ten library-touched sketches render;
karaoke_wipe gate p50 4.1 ms; sigil_python rebuilt + generate.py (no diff); spell_circle and
workspace venvs resynced (log scratchpad work/python/resync.log).
**Wave 2 launched 01:50 (five Opus):** compose-text (scramble UTF-8, pct+px inset, CSS skew,
keyless report, held-track re-bake), compose-paint (open-path wire hit + addition identity verbs,
recipe re-bake + chladni simplification, Cache::Group local fallback, grid-cell percentages),
cascade follow-up in sketches (elastic_type, nightingale_coxcomb, karaoke_wipe one-node bloom,
FINDINGS trims), lain_navi and spacejam_1996 redesigns. STOP launching at 88–90% weekly; quiet by
08:30. Python-binding findings (connect::Along etc., path construction, escaped Connection) and
the Data-sketch readout entry are the next library wave if budget remains.
**Owner decisions still open:** echo colour — (a) compose echo verb taking a Fill [rec] or (b)
optional shadow colour meaning current colour; a textFx::tween keyframe naming a custom
property (GlyphModifier); where the sparkle test lives (rec: text paints into a kit); grained
as a primitive vs a look; Codex's FINDINGS entries swept into 36d1ca993/d1d1f0f91/5ed390337.

**CLOSED 2026-09-30 03:00 — weekly all-models hit 90% (hard stop); tree CLEAN and QUIET, host
builds, 75 commits since 3a82d7d3f on main, NOTHING PUSHED.** Wave 2 all landed: compose-text
(6d0c3744c 31affd9fb 44100d27e 429d9b9ee 9a411cc81 95804b51c), compose-paint (37572c0e9
d9fe0c394 eb7345a56 c4a028a10 e5e9d7b10), cascade follow-up (9927493fe e4e9f6f6d da635c780
92e296702), lain_navi (5d0810e00 c74c4fa6d + findings), spacejam_1996 (50abe891a 2617899c3).
Redesigned this campaign: thunder_fulu, rota_convocationis, sigillum_aemeth, matrix_rain,
fallout2_charsheet, vertigo_titles, ds2_bench, penrose_paving, winamp_base, minard_1869,
lain_navi, spacejam_1996 — all pass the raster gate and present at refresh in the window.
FINDINGS.md: 50 entries (Codex adds its own "Bug:/API request:" entries there too).
**Open for the owner:** echo colour (compose echo verb taking a Fill [rec] vs optional material
shadow colour); keyframe colour terms naming a custom property (GlyphModifier Fill/VarRef vs a
colour table); the phosphorBloom crop cuts a text leaf's marks outside its box (new entry;
karaoke_wipe keeps its blurred copy); sparkle test home; grained primitive vs look; black_watch
cloth panel renders blank at 8 s (pre-existing, uninvestigated); nightingale_coxcomb p99 18.5 ms
FAIL (pre-existing); chladni_tab1 p99 16.3 and minard_1869 p99 15.3 (tight); minard label and
retreat-band tuning; winamp desktop label spacing; the Python-binding findings and the ten Data
sketches (next library wave); the remaining study queue (slitscan_2001, twoadvanced_v4,
genesis_fire, …); the kept-pixels plan (raster lane) not started; sketch agents' plates rendered
at 1x while the sweep is 2x. Then the owner's refinement pass (sigil.py check, tests, plates
rebased with causes) before any push.
