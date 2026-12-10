---
name: sketch-rewrite-pass
description: "2026-09-12 sketch rewrite pass onto the compose cascade (user: 'perceive this as a rewrite pass'): invariant plates byte-identical; wave 1 done (33 of 51 rewritten), 67 text-bearing sketches remain; the agents' brief, the remaining list, the defects and gaps the pass found — read FIRST when resuming the pass"
metadata:
  type: project
---

The user, after the cascade landed: "I noticed none of the sketches have been
updated at all. I thought the sketches would utilize these new features and
drastically be simplified in lines of code or expression. Maybe you should
perceive this as a rewrite pass?" → every text-bearing sketch is rewritten onto
the cascade; the PICTURE MUST NOT CHANGE (plate byte-identical to the
reference: sha256 of the headless plate vs the last sweep's
`build/plates_Release/cpu/plate_<registry name>.png`).

**Why:** the user wants the sketches to demonstrate the feature set and to
stop repeating styling; the probe (cde_motif −7 lines, shipping_forecast +22,
persona_menu +4) and wave 1 both show the cascade buys a style STATED ONCE
and NAMED, not fewer lines (clang-format puts each `.font()/.styleClass()` on
its own line). Say so plainly; don't manufacture churn.

**How to apply — the brief the agents ran under (4 Fable agents per wave,
~12 sketches each, two builder slots):**
- Vocabulary: `Element::font(weave::Type partial)` / `ink(c)` once on a root
  or subtree; `text(utf8)` inherits, `text(utf8).font({.size = 11})` overrides
  one field, `text(utf8, TextStyle)` is total; `styleClass("x")` = a partial in
  the `weave::StyleSheet` bound LEXICALLY via
  `core::environment::Provide<weave::StyleSheet>` (above the describe call);
  kit sketches: `sketch::kit::Provide look(theme)` binds the theme AND its seven
  registers as classes (title subtitle footer captionLabel captionNote eyebrow
  section), `Provide(theme, sheet)` for extra classes, `theme.font(register)`;
  marks: `stroke(w)` with no fill is in the ink, `Fill::currentInk()`,
  `Element::var("accent", c)` + `Fill::var("accent")` / `ink(var("accent"))` /
  `var("gutter")` where a value threads through helpers; `1_em/0.5_lh/1_rem`.
- Method per sketch: read whole → root font/ink, classes replace private
  TextStyle helpers (delete the helper), leaves say only what differs, marks in
  the ink drop their colour, var() for threaded values; keep EVERY field the old
  style set (face! the root face differs from textStyle()'s default) → build
  Sketchbook (two builders per tree at most; a flock slot wrapper serialised
  them) → render headless → sha256-compare → clang-format
  (`/opt/homebrew/opt/llvm/bin/clang-format`, not on PATH) → commit per sketch
  by path: `refactor(sketches): <name> onto the cascade` + before→after lines.
- Registry names can differ from stems ("loot grid", "y2k chrome", "aero desktop").

**Wave 1 (2026-09-12) results:** 33 of 51 rewritten, ALL plates identical;
18 skipped with reasons (language tag / vertical form / optical kerning /
font features / paint underlay or blend / glyph mask blur / snapshot bakes /
nothing shared). Rewritten: loot_grid fallout2_charsheet winamp_base
ds2_bench hub_reload hit_slots aero_desktop | eva_magi_interior
eva_magi_defense eva_magi_deliberation karaoke_wipe elastic_type
vertigo_titles kinetic_card axis_ripple | threaded_story ruby_kenten
warichu_placeholder bousen horizontal_flow annotated_margin | chevreul_circle
nightingale_coxcomb gerstner_grid scene_surfaces penrose_paving kumiko_asanoha
cosmati zellige black_watch web_panel beethoven text_paints.

**REMAINING (62 text-bearing sketches, tier A first):**
rota_convocationis daemon_console ember_decode genesis_fire psx_doom_fire sigillum_aemeth pixfont_dotsprite twoadvanced_v3 twoadvanced_v4 vagrant_story_target chaucer_astrolabe minard_1869 y2k_chrome dunhuang_star_chart night_network passive_tree thunder_fulu card_flip brush_engine_atlas hitman_verlet astral_tome hello stroke_atlas bound_lane chladni_tab1 chrome_type codec_roundtrip crt_bloom exact_tangent exr_channels flourish fx_scatter_mix gif_frames import_native keeps_and_frames live_settling matte_luma mesh_normal_bridge nine_slice pop_deform rich_slot_reserve slang_portable sticker_collection substance_swatches surface_components video_compose video_compositing volatility_cost web_script data_scales geo_groups brush_botanical_study brush_dynamics brush_live_tutorial brush_rain encode_write grid_layouts half_float lane_retarget net_policy noise_shelf routes_probe
(82 textless sketches were left out of scope; open them only for colour plumbing.)

**DEFECTS the pass found (fix BEFORE more waves; each hit by ≥2 agents):**
1. `Composer::snapshot()` and `intrinsicSize()` (= `SketchContext::measure`) do
   NOT run the cascade — only `Composer::draw` calls `runCascade()`
   (Composer.cpp / Measure.cpp render → ensureLayout → paint). An inheriting
   leaf inside a bake or a measured subtree materialises at the initial 16 px
   with its partial dropped. Moved yarn_marquee (reverted); fallout2_charsheet,
   winamp_base, eva_* probes and spacejam_1996 carry `weave::textStyle(partial)`
   workarounds. README says "a bake is a root that resolves against the initial
   values" — intent, not yet code. Test to write: snapshot of
   `box().font({.size=40}).child(text(u8"x"))` equals the whole-styled leaf.
2. `decorations::border` (Border::paint) reads `fill.colorValue` directly, never
   `resolveRef` → `Fill::currentInk()`/`Fill::var()` in a border paints black
   (eva_magi_interior keeps explicit colours).
**GAPS (design, for the user):** no language tag / verticalForm / fontFeatures /
opticalKerning / wordSpacing on `weave::Type` (deliberate: paint-side and shaping
controls stay whole) — 8+ sketches keep totals for it; `compose::kit::Caption`,
`kit::bullets`, `kit::NestedStyle`, `initialLetter`, `kit::ruby/kenten`,
`kit::emboldened` take whole TextStyles; `compose::metrics(TextStyle)` needs a
whole style (chevreul on-path runs); `kit::at(x,y,w,h)` has no Dimension height
(`at(...,0).height(1.7_em)` idiom); `kit::page` roots the cascade in the TRACKED
captionNote register so body leaves write `.track = 0` to escape; a class inside
slot content re-described from update() needs its own Provide (README sentence);
`LayeredBrush` layer colours are SkColor4f, not Fill; Decoration colour cannot
be the ink; `Element::spanStyle(Selector, weave::Type)` partial overload wanted.

Related: [[compose-cascade-direction]], [[visual-work-is-the-users]],
[[kits-generalise-not-enumerate]], [[code-fast-verify-once]].

**STATE 2026-09-13 (morning):** checkout is on branch
`claude/compose-css-parity-ad88b8` (pushed), main is 4 commits behind it:
e866b4d8 subject TAGS in ~196 sketches + Sources.h parsing, 9e451ff6
Sketchbook GroupTree/Groups.js/tst_browser (sketch_browser + SketchSources
tests PASS), 85b58316 FINDINGS, f0583c7d the two FINDINGS entries fixed
(PARITY column balancing row; kit README memo scope) and FINDINGS.md
deleted. Build tree `build/` (Release, 09-12 16:08) is current with the
branch; manifest `build/plate_baseline_Release.sha256` = 197 scenes
(09-12 15:37). The stash `stash@{0}` (browser-tags-wip-2026-09-12) is
fully superseded (only env_theme.cpp differs, deliberately deleted) —
drop when the user says so. The five threads on the cascade artifact were
resolved. Wave 2 NOT started: all 62 remaining sketches have zero cascade
verbs. Defects 1 (snapshot/intrinsicSize skip runCascade — Measure.cpp
calls ensureLayout at lines 41 and 210 without it) and 2 (Border::paint
and the rule at Decorations.cpp:49/211 read fill.colorValue without
resolveRef) still stand in code. Decisions were put to the user this
morning: see the session's final message.

**2026-09-13 morning DECISIONS (user, via AskUserQuestion):** (1) close the
defects AND the inherited set before wave 2; (2) fast-forward main now
(done, stash dropped); (3) the sweep-density fix waits until AFTER the
pass; (4) wave 2 = 29 substantive sketches fully (18 rich + 11 rich-run)
and the 33 thin ones lightly. Page-root register (tracked captionNote):
left as is, my default.

**LANDED 2026-09-13 (branch claude/compose-css-parity-ad88b8):** weave —
`weave::Type` grew language/features/opticalKerning/wordSpacing/
textTransform/verticalForm/decorations/underlays/overlays (+ `reshapes()`),
a transparent PaintLayer colour = the foreground's (Paint.cpp +
Choreograph.cpp), `InitialLetter::style` is a `Type`; compose — defect 1
(Measure.cpp runs the cascade in snapshot/intrinsicSize) and defect 2
(Border::paint resolveRef) FIXED with tests; `Element::spanStyle(Selector,
weave::Type)`, `Annotation::style` is a Type, kit Caption/Sheet/NestedStyle/
ruby/kenten/bullets take partials, haloed/shaded/emboldened/coverage/
bakeRun/bakeFont/metrics partial overloads, `kit::at` Dimension overloads,
`Composer::Impl::leafStyle`; sketch kit — `Theme::font(register, colour)`,
page/voice pass partials; 13 sketches' prop sites converted. compose_test
1068 + 3 new green, weave_test 393+4 green, sketch kit suites green. Sweep:
191/197 identical; the 6 movers (codec_roundtrip contour_poses
formation_bands pop_billboards pop_math usd_roundtrip) are a7586879's
(2026-09-11, main's own), self-stable, REBASED in the machine-local
manifest. plates.py --stability crash (5-tuple) fixed. Wave-2 brief at the
session scratchpad `wave2-brief.md`, slot wrapper `slot.py`. NEXT: launch
4 Fable agents (groups in the brief's companion message), then the
refinement pass (sigil.py check, tests, sweep), push, then the sweep
density fix + rebase.

**WAVE 2 RESULTS (2026-09-13 afternoon):** agents A/B/D reported (C's commits are
in, report pending at the time of writing): 12 + 18 + 12 rewrites, EVERY plate
byte-identical; ~28 skips with reasons (one leaf / pen text / bake masks /
foreground blend or blur / the DEFAULT-FAMILY gap). Full record in the session
scratchpad `wave2-results.md`. Defects found by the wave: (1) an inheriting
leaf shaped twice on its first frame (reconcile vs cascade) — FIXED via
`Instance::textDirty` + cascade-pass materialisation + `ensureLayout` running
the cascade; (2) the default-family gap — FIXED: `Type::face` optional, stated
null = `weave::defaultFace()`; (3) process: two ninja builders on one tree
race `ar` (archives doubled) — slot.py holds ONE slot now; ninja can consider
an object fresh if another builder compiled it seconds after an edit — touch
before trusting a plate. Six of agent D's and six of agent B's commit bodies
carry wrong line counts (not amended). Remaining after the sweep: commit the
kernel work, an OPUS agent for rich_slot_reserve/crt_bloom/bound_lane/
data_scales (now unblocked), sigil.py check over the branch, push, then the
sweep-density fix (Sweep.cpp: compute `scale` before stepping, declare
`session->setBakeDensity(scale)` on the reopened session; the seven brush
sheets drop their own `setBakeDensity(2.0f)`) + one rebase.

**PASS COMPLETE (2026-09-13 evening):** 61 sketches rewritten in wave 2 (A 12,
B 18, C 13, D 12, Opus agent E 6 — the six the default-family fix unblocked —
plus minard's MOSCOU textStroke as Fill::currentInk()), every plate
byte-identical; 29 skips with reasons (one leaf / pen text / bake masks /
foreground shader-blur-blend / the theme's mono() already the voice). With
wave 1's 33 + the probe's 3, ~97 of 122 text-bearing sketches are on the
cascade. Kernel commits: ca34daa2 (default face), da9da17b (once-shaped
inheriting leaf), df0f6c1d FINDINGS.md (the six rebuild-drifting scenes:
codec_roundtrip contour_poses formation_bands pop_billboards pop_math
usd_roundtrip — an uninitialised read is the hypothesis; a memory-sanitizer
run over their path is the diagnosis, which needs the user's go-ahead since
sanitizer/Debug trees are large). The sweep-density fix (Sweep.cpp declares
the plate scale as the reopened session's bake density before the first
stepped frame; the seven brush sheets' setBakeDensity(2.0f) blocks
deleted; sketch README sentence) was applied and swept at the end of the
session — see the final report / git log for its rebase commit. REMAINING
IDEAS for the user (not done): `Type` cannot yet spell "initial" for fields
other than the face (rarely needed); `weave::kit::tracked` per-mille as a
class field (an ulp risk); bound_lane's dead kInk; the commit-body line
counts in ~15 agent commits are wrong (no amend on the shared branch).

**END OF SESSION 2026-09-13:** density fix committed d6f25a07 and pushed;
branch `claude/compose-css-parity-ad88b8` = 71 commits over main
(f0583c7d), tree clean, `sigil.py check` green, weave 394 / draw 154 /
compose 1073 / sketch-kit 67 tests green, manifest rebased (197 scenes: the
21 density movers + the 6 drifting scenes). OPEN FOR THE USER: (1)
fast-forward main to the branch (main is theirs; not done); (2) a
memory-sanitizer run over the six drifting scenes' path (FINDINGS.md) —
needs their go-ahead for the sanitizer tree; (3) the 25 text-bearing
sketches still whole-style by reason (pen text, bake masks, foreground
shader/blur/blend, one leaf) — leave, or grow Type further.
