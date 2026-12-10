---
name: components-decisions-2026-09-13
description: "Decisions of 2026-09-13 (afternoon) for the kit components pass, the sheet-on-page-root move, parts (render props), assets collapse, publish door and workspace — the approved queue; read FIRST when resuming any of C/D/E/F"
metadata:
  type: project
---

Branch `claude/compose-css-parity-ad88b8`. Landed: `daab0060` the vocabulary
commit (material `slot`, Skia paint/effect `slot`, world `children({…})`);
`10a222d7` the theme's sheet on the PAGE ROOT + `kit::Part` + caption parts
(chrome_type, gif_frames, substance_swatches moved onto them, plates held);
`f7b764fd` the assets collapse (data/ beside each sketch, res:// = demo root,
material_slots; scattered_model's plate now shows the model — deliberate).
LANDED since: the components pass — `abcb9b92` Well/Caption growth + Sheet
parts, `ff56a35f` board (no mat: Yoga places absolute children against the
border box), `dbdbc5c7` panel (+ sketch::kit::panel), `d6f8763e` `line`,
`d2257c69` compose Rows.h (reading/readout/table/bars; sketch kit rebuilt on
it; theme gains `readout`); parts whose plain name is the text carry `Line`
(`Sheet::titleLine`, `Panel::eyebrowLine`, `Table::cellLine`, …);
`Caption::body`/`Panel::body` are optional<Well>; `kit::figure` is the
readout leaf; SigilSketchKit links SigilDataTable PRIVATE. The publish door —
`bae102d9` (sketch/publish, `--publish`, Ctrl-P) and `ee7de7c6`
(`sigil.py workspace new`); Syphon unproven with a real client; those two
commits carry an Opus trailer (never amended). `44334c5a`/`9c1af8ec` the
Dimension unwrap (1382 wrappers). Plate movers rebased after the components pass: chevreul_circle (its
readouts are set in the theme's new `readout` register — mono, figure colour —
with the sketch's size/track over it; graze-only diff). Syphon client decided:
target `Receiver` (AppKit+Metal, --list / <server> window / --grab png) in
sketch/publish, agent brief `receiver-brief.md`. LANDED later the same afternoon: the loosening pass (3605d544…3c191a18: shared
prefix-callable `sigilcore/callable/Callable.h`, custom()/outline/Ticker/small
callbacks by prefix, text(Utf8) everywhere, toUtf8 deleted, ranges on list
verbs, `_pw`/`_ph`); Receiver (f64e7527, b55930e1: the Syphon client;
the PUBLISHER was mirrored and is fixed with flipped:NO; the product's
SyphonBridge/SCKEngine carry the same wrong flag — FINDINGS, user's call);
the content door (`Assets::json` — dynamic `data::Json`, user chose no typed
mapping; text-heavy studies move words to data/content.json in the wave).
Chart family LANDED (30989531, b1a5ee52): `sketch::kit::plot(key, Plot, layers)`,
`Plot{.x,.y,.pad,.polar}` (Frame was taken by Panel.h's device chrome), layers
axis/rules/trace/area/marks/bands/label (`bands` because `bars` is the row
reading), classes axis/tick/rule/trace/area/mark/bar/label registered in the
theme (8→16) and TESTED against the kit README's table; curvePlot deleted and
its 4 callers rewritten; compose bars and meter/gauge did not fold (reasons in
chart-report.md); open gap: an animated draw-on trace (keyedShape + gate). The chart's
classes are PREFIXED — plotAxis, plotTick, plotRule, plotTrace, plotArea,
plotMark, plotBar, plotLabel — because the plain names collided with six
sketches' own `label`/`area` (cascade moved); rule: a component's classes
carry its name (captionLabel, plotTrace), never a bare word.
WAVE 1 DONE (57 commits on 7e540f59): 18,869 → 15,814 verbs over the 48
longest units (−16%; per batch −13/−26/−12/−14%); 17 content documents;
charts onto plot; pen programs; per-batch reports rewrite-report-1..4.md;
kit gaps aggregated in kit-gaps.md. VERIFIED: every target built, 3649 tests,
20 plates moved (all deliberate) and the ledger rebased; whole tree
24,325 → 21,270 verbs (statements 30,431 → 29,081). Pushed. KIT GROWTH LANDED (456bed09…b591a8e8, 11 commits; 43 units moved;
21,270 → 20,898 verbs; report kit-growth-report.md); cde_motif fixed
(c0b1358a); product Syphon fixed (bfc45b35). Kit growth pass was
(agent, `kit-growth-brief.md`, 11 items: document reader + Utf8 from a node,
bands along/base + wedge bounds, trace gate/dash, ring/dot, appear(),
placed well + centring, row ink/heads, each() separator, line pair, pen
prefix + cache, small ones) runs BEFORE wave 2; WAVE 2 LAUNCHED on c0b1358a (verified: 3673 tests, 13 movers rebased; base
20,898 verbs): four agents over `rewrite2-batch-1..4.txt` (150 units, ~1,360
verbs each), reports `rewrite2-report-<n>.md`. WAVE 2 DONE: 150 units, 5,428 → 4,642 verbs (−14.5%), 143 commits; findings:
clang-format shreds nested string literals (user: LEAVE the formatter);
observable_grid degrees-as-radians (FIX, decided); well(spec, surface) makes
the surface the well — two batches regressed and reverted (a HOLDING well +
README sentence decided); readout register goes MONO (decided). Wave 2 VERIFIED (3673 tests, 39 movers rebased) and pushed; whole tree
24,325 → 20,112 verbs for the day (−17.3%), lines 101,516 → 97,720. GROWTH 2
(`kit-growth-2-brief.md`, 13 items + the 49 private cell() helpers adopted)
LANDED (15 commits, 20,112 → 19,927 verbs; holding Well::content, sketch::kit::Cell/cell,
cover(), ladder, image(SkImage, Fit), each(count)/world::each, trace(series)/path,
Bars::inks, set stage(), draw::on + point verbs, observable_grid degrees,
PanelGrid::measure; readout was already mono). FIX PASS LANDED: FINDINGS.md
DELETED — padded text leaf (d169e66f), shared web runtime outlives an engine
(5d6b7943; sketch_test no longer dies), web_script settles + repaints whole
(ba4c6dd0; render ~1 s → ~9 s), psx_doom_fire drift not reproduced (2f6c0765,
documented). Verification running; then push, then the REGISTRATION sweep
(`registration-brief.md`), then main is the user's to fast-forward. After it: verification +
rebase + push; the FIX PASS (`fix-pass-brief.md`: psx_doom_fire drift,
WebCore teardown, web_script drift, text-leaf padding); then the
concept-based sketch registration sweep (`registration-brief.md`).
DECIDED (user, evening): fix cde_motif's front panel Provide now (after the
growth pass, plate moves); prove the PRODUCT's Syphon orientation with
Receiver then flip on evidence (agent, `product-syphon-brief.md`); wave 2 =
ALL 150 remaining units, tools first (`rewrite2-batch-1..4.txt`); the four
other FINDINGS (psx_doom_fire drift, WebCore teardown, web_script drift,
text-leaf padding) go to ONE fix pass after wave 2.
(7e540f59 was the base; four opus agents, batches
`rewrite-batch-1..4.txt`, reports `rewrite-report-<n>.md`; pre-wave verbs
24,325 in `statements-wave0.txt`; ledger rebased at the base). After the wave:
full verification (build all, ctest, plates), rebase wholesale, count with
`count-statements.py`, aggregate the kit gaps from the four reports, then wave
2 over the remaining ~150 units. Report files: components-report.md,
publish-report.md, loosening-report.md (when the loosening agent finishes). Next: the rewrite pass in waves (`rewrite-brief.md`,
`rewrite-batches-wave1.txt`: the 48 longest units = 78% of 24,341 verbs;
`count-statements.py` is the yardstick — verbs first). Open doc chores after
the agents: `sketch/kit/README.md` passage row (ctx.local("data/…")).
See [[dream-surface-2026-09-14]] for the earlier decisions.

**Components pass (agent brief `scratchpad/components-brief-2.md`):**
- Order: (1) grow `compose::kit::Well` (paddingY, corners, keyline) and
  `Caption` (`body` Well, `justify`, `reading`); (2) `board` (compose kit
  only — a page-less sketch STATES the theme's sheet, font, ink on its own
  root; the user chose "each sketch states it" over a board that does);
  (3) `panel` over `sheet` + `Well`, NO `card`; (4) the line is `line`
  (`line({.length, .thickness = 1, .column, .fill, .inset})`), not
  `hairline`/`rule`; (5) `compose/kit/Rows.h`: reading/readout/table/bars
  — the sketch kit's existing `readout`/`table` KEEP their names and are
  rebuilt on it (move down, one spelling); compose takes spans, the sketch
  kit takes `data::Table`; `bars` derives its extent (`largest` overrides);
  `readout` joins `Theme::styleSheet()`, `section` serves table heads.
  `ring` skipped (one call site).
- PARTS, kit-wide (user: "take whatever style from the cascade as a default,
  then override as needed" + "duck typing on the lambda's parameters"):
  `compose::kit::Part<Offered...>` (kit/Part.h) — a component's own text
  line as a function of what the component offers (text, then the
  component), accepting any callable whose parameters are a PREFIX of the
  offer (as `each()` does); defaults are leaves in the register's class
  (`captionLabel(text)`, `captionNote(text)`). Caption has `label`/`note`.
  Sheet/panel/readout/table get parts too; where the text prop already
  owns the name (Sheet::title) the part's name is a decision to bring back.
- Class overrides for ONE cell go on the leaf via a part, never by
  re-registering a class nearer (that changes every descendant).

**Rewrite wave direction (user, 2026-09-13 late afternoon):** "I don't see
issues with things moving at this point. I want simplification." Plates may
move freely in the rewrite pass; the yardstick is fewer verbs and simpler
structure; keep the subject recognisable; no pixel comparison per sketch —
the ledger is rebased wholesale after each wave. Byte-identity is NOT a
constraint for rewrites (it still is for kernel/library changes that are
not meant to move anything).

**Assets (D):** files move beside their sketch in a `data/` subfolder
(`ctx.local("data/march.csv")`); nightingale_coxcomb, manuscript,
paragraph_paints become directories; `kit::passage` reads `ctx.local`;
`sketches/assets` is deleted; `res://` mounts the DEMO assets root
(`SIGIL_SKETCH_ASSET_DIR := SIGIL_ASSET_DIR`, build/assets).
`material_child` → `material_slots` (stem, file, plate name).

**Loosening (decided 2026-09-13 afternoon, before the rewrite wave):**
duck typing where a verb takes a callable — the PREFIX rule of `each()`/`Part`
— goes into the core for paint programs (`custom(key, [](SkCanvas&){…})`),
shape outlines (`SkPath()` nullary), `Ticker::add` (`void()`, `void(dt)`,
`void(dt, elapsed)`, `bool(dt)`; void keeps ticking — documented trap), the
small callbacks (annotate make, variants, Pass::body, Readback::then,
Hub decoders, customTip, mesh::grid); ONE text type at `text()`/`RichText::add`
(Utf8 — no more toUtf8/reinterpret_cast/.bytes()); ranges/spans on the list
verbs (unite, discoverCrossings, paintVertices, unitRamp, Atlas, glyph
buckets, Table::add). The ~1380 hand-written `Dimension(...)` wrappers were
dropped at call sites (`scratchpad/unwrap-dimension.py`). UNITS (decided): percent (`_pct`, exists) now, viewport units `_pw`/`_ph` of
the canvas added in the loosening pass, `calc()` later; the wave writes
fractions as units, never pixel arithmetic in setup(). Concept-based sketch
registration (any struct with setup(ctx); no base class; ABI bump) comes
AFTER the rewrite wave as its own sweep. Survey: `scratchpad/duck-typing-survey.md`;
brief: `loosening-brief.md`.

**Publish (F):** new feature `sketch/publish/` (SigilSketchPublish), a
Qt-free Publisher (Metal texture + command buffer), Syphon behind it; the
LIVE WINDOW publishes first (`--publish [name]` + a shortcut toggle); the
headless lane later, canvas sketches only. Workspace: `sigil.py workspace
new <dir>` scaffold, same-checkout contract; no CMake package.
See `scratchpad/publish-scope.md` and `assets-collapse-plan.md`.
