---
name: kinetic-campaign-progress
description: "State of the kinetic typography campaign on branch sigil/kinetic-type-engine — engine, backlog and stress sketches"
metadata: 
  node_type: memory
  type: project
  originSessionId: b3f0862b-20d9-4e24-8927-d6786db327ba
  modified: 2026-08-24T02:46:11.377Z
---

**MERGED TO MAIN AND PUSHED 2026-08-23**: merge commit 73d66d9 on origin/main
(3d20cc4 → 73d66d9, 110 files, +25,898/−3,059). The branch history below is
the campaign record; the local branch still exists. Both plate baselines sit
at the merged tree (build/, untracked).

Branch `sigil/kinetic-type-engine` off main at 3d20cc4. Decisions in
[[kinetic-typography-engine]]. Cadence throughout: a subagent per phase —
**the user directed subagents run on OPUS (2026-08-23, standing)** — then the
driver verifies (ctest, check.py, quick plate ledger with every mover
attributed) and commits. Never rebase a plate without attributing it.

## Engine (phases A–I), committed
5c88f4b weave PlacedGlyph identity + paint-complete batched draw · 4c1166e the
track engine (fx/track/sel::/unit::, seq/mix, settling comparable tracks) ·
aa9cca4 GlyphMod wave (colorMul, axis absorbing variationDrive, scramble,
matrix lane, continuous) · 89b2889 StyleSet + Feed.h, Console.h DELETED ·
6dcb694 rich()/spanPaint/spanStyle/layout setters · ebe4c5f path marquee, fx on
paths, silhouette flowAround, inline pills · 0edb4c2 vertical writing +
tategaki · fe35784 ember_decode shader study · e25af48 findings sweep ·
6a44b9a sanitizer lane green · 1e24707 four capstone studies.

## Backlog (from the studies' own notes), committed
5366439 check.py clang-tidy per-TU parallel, verdict scoped to repo sources ·
960be7d gallery stops calling headroom a frame rate · c1c075e THE AXIS LEAK:
continuous clones transient, ladder scaled by rendered size, gate reads frame
and work lanes, jittered-dt bench (p50 74ms→0.5ms, RSS flat) · 35b756a motion
envelopes (pingPong/cosine/trapezoid) · b07f374 THE KEYSTONE: cues(),
beats::Text, Composer::beatsOf · 9a24aba fx::keys/fx::hold/skewYDeg (+ effect
curves join equality; glyphModFieldPin) · 7249b22 sel::style + spanAxis ·
767d92b fx::tint, runPens, debug::restGhost, debug::trackMeter, Element::mark ·
deac59c fx::pass + wide/array uniforms + Material::sksl source form (ember
451→295 lines) · 811ce62 cascadeSpanMs + Stagger::spanMs + migration sweep ·
f61d438 THE PASS-BAND FIX: a per-glyph fade splits each pass into fade classes
and creation-order flush drew a later class's blurred underlay over an earlier
class's stroke (NOT backend-specific — the evidence that named Graphite
compared a settled capture against a mid-cascade one); batches now carry a band
and draw walks underlay/foreground/overlay in declaration order. VERTIGO
collapsed from seven letter nodes to one tracked text — the campaign's opening
finding closed.

## Stress sketches (user directive) — all three landed
2464ebb matrix_rain (10,350 glyphs, vertical-RL kana on seeded per-column cues,
Release p50 7.6ms flat over 600 jittered frames) · 9f401a3 rota_convocationis
(a conjuring wheel that assembles: 8 stages each chained off the previous
cascade's span, 14 curved baselines, ~20 tracks; GPU 1.05ms, CPU fails only in
its fx::pass charge window, which is the known GPU-shaped route) · b68abfd the
pass-reach fix it found (Skia drops a picture shader's tile ORIGIN, keeping only
the scale, so a tile origined at -reach displaced the layer; now recorded at the
origin with one local matrix — plus mark() on curved runs and shapes::circle
inset) · dfd688a the daemon console as WARDNET (severity stripes, rich() rows in
four named voices, tabular numerals, SDF enclosure, per-severity settling
entrances, hex cipher decode; O(1) append still 3 patched nodes, now pinned for
the structured row shape).

## CAMPAIGN COMPLETE (2026-08-23)
26 commits on the branch, working tree clean, full suite 21/21 green, quick AND
full-tier plate baselines rebased at 78 scenes with every mover across the whole
campaign individually attributed. Nothing pushed; branch awaits review/merge.

## Open gaps found by the sketches (next backlog)
- **Two held tracks on one leaf veto each other** (alpha multiplies, hold is a
  veto) → a second wave on one text is inexpressible; matrix_rain doubled the
  scene as twin curtains. Same root: a cue cascade's loop is burst-then-quiet,
  so steady continuous rain cannot be declared. Wanted: a per-unit wrapping
  master, or any-owning-track-open composition for holds.
- Cue tables demand an exact unit-count match; a count-relative form would
  remove the ceremony of building text against a `ctx.measure` probe.
- `bugprone-throwing-static-initialization` fires on the `SIGIL_SKETCH` macro in
  all 40+ sketches — fix belongs in the macro.
- ScenesKinetic's 360/1500ms rhythm delays and nightingale's +2500ms are
  deliberate rhythm, not schedule quantities — left as literals on purpose.

## The polish arc, complete (2026-08-23)
5fd3f14 substitution gate reads the pen's axis (constructed VerticalAdvance.ttf
instrument) · 32c25d6 the circle rewritten from the geometry up (12 distilled
principles, sources incl. generator source-reading; framed bands, figures
decide radii, invented content) · 7453846 THE JITTER KILLED: whole-pixel glyph
origins proven from rendered ink (exactly root-2 hops, size-independent, both
backends); moving runs declare motion and take quarter-pixel placement,
declaration-gated never frame-diffed; tangent ladder 16 steps/px; fx rotation
on the same ladder · 1b96e05 displacement inference (presets know, keys tables
derive from entries, combinators from operands, pass moves pixels not pens,
opaque lambda defaults smooth via .displacing(); surfaced+fixed two
false-claiming effects) · seals commit: twelve seals ride the rim (derived
geometry, gear-train rates, gimballed ordinals; the jitter fix's showcase).
Final gates all green: 21/21 suite, sanitize clean, fps 78/78 under budget,
both plate baselines rebased at the settled tree with total attribution,
FINDINGS.md nonexistent (all resolved per user directive).

## Standing directives
Subagents on Opus. Resolve findings before closing any arc. Keep polishing
until nothing visibly remains. User's stash@{0} (WIP on main: 168e621) is
PRE-EXISTING and theirs — never pop or drop it.

## Ledger state
Quick baseline current. FULL-tier baseline rebased at 76 scenes BEFORE
matrix_rain — a final full-tier rebase is owed once all three stress sketches
land. The gallery stats HUD string shares a glyph atlas with the plates:
changing it moves unrelated scenes by a pixel. Documented self-nondeterministic
scenes: genesis_fire, slitscan_2001, hitman_verlet.

**Why:** long multi-session campaign; this is the resume map.
**How to apply:** on "resume", read this plus [[kinetic-typography-engine]] for
the settled vocabulary; keep the verify-commit-attribute cadence.

2026-08-31: user chose to RESUME Phase F (vertical CJK) after the granularity/World branch merges to main. The engine moved during the pause: text engine now lives in compose/typography behind the TextPainter seam (f6575fa), Erased/Env are SigilCore's, geometry is tiered — re-read compose/README.md before resuming.

## PHASE F — vertical CJK, resumed on main 2026-08-31 (agent: kinetic)
The pause's own note was right that the engine moved; the column work that
was "paused mid-Phase-F" turned out to be mostly LANDED (writing mode,
UTR#50 orientation, tate-chu-yoko, sel::line over columns, beatsOf down a
column, the axis-aware substitution gate, tategaki). What remained was the
furniture, and that is what this pass did:

- **Vertical OpenType features** — `style/Features.h` gains
  `verticalFormsOff` / `verticalRotatedForms` (vrt2) / `verticalAlternates`
  (valt) / `proportionalVerticalMetrics` (vpal) /
  `halfWidthVerticalMetrics` (vhal) / `verticalKana` (vkna) /
  `verticalKerning` (vkrn). Proven on a NEW constructed instrument,
  `src/sigilweave/test/assets/VerticalFeatures.ttf` + its generator, where
  each tag has its own visible consequence and none share one
  (`fonts/test/VerticalFeaturesTest.cpp`, 10 cases). Facts it pinned: TTB
  shaping applies `vert` alone; vrt2/valt/vpal/vhal/vkna/vkrn are all
  OFF until named; and a named feature is NOT direction-gated — it runs
  along a line too, which is now documented at the constants.
  Weave gained a test asset dir (`SIGILWEAVE_TEST_ASSET_DIR`) for it.
- **Decorations down a column** — the documented "underlines and
  strikethroughs skip vertical runs" gap is closed: underline runs beside
  the column on the RIGHT (the 傍線 side), overline on the left,
  strikethrough down the column axis, highlight across the whole em box;
  `offset` is then read across the column. Skip-ink stays a line's alone
  (intercepts come out of a horizontal window). Bands, grouping and rect
  emission are orientation-parametric in DecorationRects.h.
- **Marks, spans, cascades over columns** — five new compose cases plus the
  band case (`ComposeTestVertical.cpp`, now 19): a mark's rect stacks down
  its column, spanStyle reshapes only its run and pushes the pen further
  down, a span band draws beside the column, `stagger(unit::Line)` beats
  column by column, and a vertical feature list re-shapes rather than
  repaints.
- **The one real discovery**: a band and an fx() track on ONE node do not
  compose — the track draws its own batched buckets and a bucket carries
  glyphs alone, so the band silently vanished (it ate the first cut of the
  study). Now diagnosed once and documented in both READMEs. OPEN
  PROPOSAL for the user: the fx painter could draw the REST-position band,
  exactly as a mark stands at rest — declined here because it would repaint
  every existing decorated kinetic node.
- **Bench arms** (new paths): `BM_Layout_Vertical_Columns/{100,500,2000}`,
  `BM_DrawBatched_Column_600w` + `BM_DrawBatched_ColumnSideline_600w` (the
  band walk, attributable against its own control), `BM_Draw_KineticColumns`.
  `makeColumnText()` in the shared bench corpus.
- **Study**: `src/sketch/sketches/bousen.cpp` (傍線 — the column's
  furniture: the three bands, the valt/vpal/vkna pair set against the plain
  one, a mark in the margin, and the cascade on its own strip because a
  moving node wears no band). NAME IS A PROPOSAL. tategaki untouched.
- Path text on vertical writing stays REFUSED (onPath ignores writingMode,
  warns once, tested) — a path baseline has no columns to advance.

### Phase F gate (Release, 2026-08-31, three agents sharing the machine)
Full build green — it caught one real defect on the way: the compose
README's API-name probe compiles every name the document spells, and
`sigil::weave::Features::…` resolved through no compose header; the docs
support header now includes `<sigilweave/style/Features.h>`.
`ctest -R "weave_|compose_(core|text|typography)"` 13/13. check.py clean
over the 17 touched files (clang-format, ruff, clang-tidy, 10 TUs).
Plates: quick tier 79 byte-identical / 0 movers / bousen NEW; full tier
tategaki BYTE-IDENTICAL, bousen NEW; both baselines rebased at 80 scenes
with bousen the only adopted plate. fps gate on bousen: 0.88 ms frame,
0.90 ms p99 at 900x640.
Benches: every CPU arm of weave_layout/weave_paint/compose_text IDENTICAL
(+2–6% across the board, the signature of a loaded machine); 7 NEW arms
unbaselined — A QUIET REBASE IS OWED. Three GPU arms
(BM_Draw_DenseText_Persp_*_Graphite) read 35–38% SLOWER and are NOT
attributable here: the kinetic Graphite arms beside them are within band,
re-measuring the same three alone gave a third different number (0.885 ms
against the run's 0.558 and the baseline's 0.412), and the only compose
change in this pass runs solely on nodes carrying an fx() track, which
those arms have none of. Re-read them on a quiet host.

Phase F committed 15fe05c (2026-08-31). Open proposals put to the user: feature preset names; column underline side (right chosen, JLREQ) vs a Decoration::side; band+track rest-position band; study name bousen. Remaining documented gaps: flowAround has no column spelling; ellipsis marker cannot land on a clamped column; ruby/kenten out by earlier decision. Three GPU dense-text bench arms read 35–38% slower under a loaded machine — unattributable, re-check at the owed quiet rebase (7 new arms unbaselined).
User decisions (2026-08-31): feature names kept as proposed; ADD Decoration::side (right default, left spellable); fx painter DRAWS the rest-position band under tracks (decorated kinetic scenes rebase once with cause); study stays bousen. Follow-up agent launched for side + rest band.
009e734: Decoration::side (Side::kDefault/kOpposite — relational because the concrete side differs by writing mode; inert for strikethrough/highlight and under an explicit offset; no field pin — defaulted operator==) and the rest band under fx tracks (layout rects resolved in paintTextFx; highlights before glyphs, the rest after buckets and pass lanes); bousen rebased both tiers with cause. Side names KEPT by the user: kDefault/kOpposite. Kinetic Phase F CLOSED except the two documented gaps (flowAround columns, ellipsis on clamped columns).
Round (user 2026-08-31): BUILD column flowAround and the vertical ellipsis (Phase F truly closes); migrate the nine face-resolving type helpers per file, plate-gated (closes the last FINDINGS entry); ruby/kenten REFRAMED by the user — not an inline recursive annotation system in the engine but a KIT item: labels laid alongside text using the text's own metrics (word/glyph rects) — proposal pending confirmation.

### PHASE F CLOSED (2026-08-31, agent: kinetic) — the two documented gaps built
Both gaps the ledger left open are now landed, and nothing of Phase F
remains.

- **Column flowAround.** `ExclusionFlow` takes a `FlowAxis`
  (`kLines` / `kColumns`, new enum in `layout/Flow.h`) and the band scan is
  ONE implementation read through two coordinates — an `along`/`across`
  pair, mirroring DecorationRects' `alongColumn`. Circle, rect and
  flattened-path occupancy, the fill rule, the generation-ID cache and the
  sliver threshold are all shared; a column is a line turned a quarter
  turn, so a shape shortens or splits one exactly as it does the other.
  Compose's Layout.cpp picks `kColumns` for a vertical leaf with
  exclusions and shares one `addExclusions` lambda with the line path;
  `warnFlowAroundVertical` is DELETED (Diagnostics.cpp + ComposeInternal.h).
  Every horizontal bench arm read IDENTICAL, so the parameterisation is
  free.
- **The vertical ellipsis.** `applyEllipsis` now accepts a straight
  interval in either direction. The marker STANDS FOR THE TEXT THAT WAS
  CUT and is set the way that text was set — the decision is read off the
  tail run's own form, not recomputed, so it cannot diverge from
  UTR#50/`verticalForm`: upright (TTB shaping, so the face's `vert` form)
  after an upright run, and a baked RSXform blob turned with the column
  after a rotated Latin one. The trim measures along the pen's own
  direction, with a tate-chu-yoko run measured by its font descent rather
  than its horizontal advance. The marker now also carries
  `intervalIndex`/`penOffset` — `columnMetrics()` reads a column's extent
  THROUGH that pair, so a marker naming neither fell outside the column it
  ended.
- **Tests**: weave_layout_test 70 → 77. FlowTest gains the quarter-turn
  equivalence case (turn the geometry and the shape together, every band
  must answer with the very same pen spans), a column shortened by a rect,
  and a donut splitting a column into head/hole/foot. VerticalTest gains
  columns-around-a-silhouette (no run outside its column's intervals, and
  the exclusion costs columns), the marker at the foot, the cut moving up,
  and the rotated marker. compose_text_test: the old
  `AnEllipsisReportsOverflowWithoutDrawingAMarker` is REPLACED by
  `AClampedColumnEndsInItsMarker` (layout + drawn ink), plus
  `ColumnsFlowAroundASilhouette`.
- **Study**: `src/sketch/sketches/mawarikomi.cpp` (回り込み — the column
  parts, and the column stops: a passage around a disc and a six-point
  seal, and the clamp pair that puts the upright marker and the rotated
  one side by side). NAME IS A PROPOSAL. tategaki and bousen untouched
  and byte-identical.
- **Bench arms**: `BM_Update_MovingColumnExclusions_300w` (the attribution
  twin of `BM_Update_MovingPathExclusions_300w` — 26.5 vs 20.1 us) and
  `BM_Layout_Vertical_ClampedEllipsis_500w` (11.5 us). Seeded scoped into
  `bench/baseline_Release.json`; 23 arms kept.

Gate (Release only): full build green · ctest 83/83 (scoped 13/13) ·
check.py clean · plates quick tier 79 byte-identical, ds2_bench WITHIN the
device scatter (another agent's scene), mawarikomi NEW; full tier tategaki
and bousen BYTE-IDENTICAL, mawarikomi NEW; both baselines rebased with
mawarikomi the only adopted plate · weave_layout_bench 23 IDENTICAL / 0
slower / 2 new.

NAMES PUT TO THE USER: `FlowAxis` with `kLines`/`kColumns`;
`ExclusionFlow::axis()`; the study name `mawarikomi`; the two bench arm
names. Nothing else was renamed.

Still open from the round: ruby/kenten as a KIT item (labels laid
alongside text using the text's own metrics) awaits the user's
confirmation; the nine face-resolving type helpers are another agent's
lane.
da71117: column flowAround (FlowAxis kLines/kColumns — one implementation through along/across coordinates) + vertical ellipsis (marker stands for the cut text, form read off the tail run); mawarikomi study. Names kept by the user. PHASE F CLOSED. Ruby/kenten parked under [[text-annotation-design]].
