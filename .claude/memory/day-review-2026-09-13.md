---
name: day-review-2026-09-13
description: "2026-09-13, the simplification day on claude/compose-css-parity-ad88b8: vocabulary, sheet-on-root + parts, assets, components, publish/Receiver, loosening, content door, charts, two rewrite waves, two kit growths, fix pass, registration sweep — the arc, the numbers, what is open; read FIRST when resuming"
metadata: 
  node_type: memory
  type: project
  originSessionId: d2b22f1b-1c0a-4ffb-a3d2-1ff59feb9b23
  modified: 2026-09-14T03:59:03.420Z
---

**Branch `claude/compose-css-parity-ad88b8`, ~225 commits on 2026-09-13**, every
pass verified before push (every target built, whole-tree ctest, plate sweep,
ledger rebased — plates MAY move now, the user said so; the yardstick is
verbs per sketch, `scratchpad/count-statements.py`).

**Numbers, whole tree (198 sketch units):** 24,325 → 19,922 verbs (−18%),
statements 30,431 → 28,203, lines 101,516 → 97,676. Wave 1 (48 longest units)
−16%; wave 2 (150 units) −14.5%; kit growth passes moved 99 + 43 units.

**The arc, in order** (details in [[components-decisions-2026-09-13]]):
vocabulary (material/Skia `slot`, world `children`) → theme sheet on the PAGE
ROOT + `kit::Part` render-prop parts (prefix-callable lambdas) → assets under
each sketch's `data/`, `res://` = demo root → Dimension wrappers dropped →
components (Well/Caption growth, board, panel, line, Rows) → publish door +
`Receiver` (both product Syphon paths were mirrored; fixed) → loosening
(shared prefix-callable in SigilCore; `custom(SkCanvas&)`, `SkPath()`,
`ticker.add(void)`, `text(Utf8)`, spans, `_pw/_ph`) → content door
(`Assets::json`, dynamic `data::Json`; then `sketch::kit::Document`) → chart
family (`plot`, layers as functions of the frame, polar, `plot*` classes) →
wave 1 → growth 1 (Document, bands along/base, trace gate/dash, ring/dot,
appear, placed well, row inks, each separator, line pair, pen prefix/cache)
→ wave 2 → growth 2 (holding well, `sketch::kit::cell`, `cover()`, ladder,
`image(SkImage, Fit)`, each(count)/world::each, trace(series)/path, Bars::inks,
set stage, draw::on + point verbs, PanelGrid::measure) → fix pass (FINDINGS.md
DELETED: padded text leaf, shared web runtime, web_script settle, psx_doom_fire
documented) → concept-based registration sweep (last; `registration-brief.md`).

**Open / for the user:** main is the user's to fast-forward. Every agent
commit carries `Co-Authored-By: Claude Opus 5 (1M context)` (the agents'
harness overrides the brief; the user was told three times, no objection).
web_script renders in ~9 s now (a one-second quiet window). 26 private
`cell()` helpers carry real subject matter and stay. Not done: eva_magi_
deliberation's three-weight ladder, contour_poses on glm points, flourish/
dunhuang parametric layers outside a plot. The formatter stays as it is
(user: leave `.clang-format`; shredded strings are fixed by naming locals).

**Late findings (user-reported, fixed 7b89c28e):** the LIVE host built its
Assets without the sketches mount, so every sketch reading its own files
(`ctx.local`, documents, passages) was empty in the WINDOW while the headless
lanes worked — chaucer crashed (null document deref), paragraph_paints had no
paragraphs. LESSON: the plate sweep does not exercise the window path; verify
the app with `Sketchbook --gpu --shot <png> --sketch <name>` on a document
sketch before pushing a host change. Also: the pen's guest composer runs at
ByCost promotion inside a deterministic capture (FINDINGS, b627610b) — the true
cause of psx_doom_fire's drift; registration sweep landed (7d0cad07, a25e8a18:
no base class, ABI 8→9).

**Late finding 2 (user: "lag spike whenever we load a SigilScry sketch"):** the three
scry sketches (web_script, web_panel, import_native) WAIT for their pages inside
setup(), which the live host runs on the render thread → the window freezes
(~1 s; web_script ~9 s after the fix pass's quiet window + whole repaint). Rule
adopted: a page ARRIVES — the window never waits, a capture (ctx.deterministic)
still does, plates stay identical; the sketch re-describes from update() as
pages settle. LANDED 4cf50f43 + 6730d55c: `Events::painted/repaintsSince/quietFor`, the
`Answer` door, `Settling`/`settle(view, sequence, deterministic)` in sketch/scry,
SetContext::deterministic threaded through, a `[sketch] set up in … ms` host
line; open times web_script 4536 → 14 ms, web_panel 137 → 15, import_native
329 → 17; plates identical. Gotcha: a `custom(key, …)` leaf prunes by key alone,
so a page that arrives draws under a versioned key. Report `scry-live-report.md`.

**Close-out (2026-09-14 ~01:00):** the guest promoter is FIXED (947c7843 +
73fed12a: `PaintContext::promotion` carries the painting composer's effective
policy; the pen keeps it as the retained store's own `host()` value; a
retained guest takes it — psx_doom_fire identical under the pin; FINDINGS.md
DELETED); SKETCH_REFINEMENT.md and CONSOLIDATION_REVIEW.md deleted (review
records; the READMEs are the canon). User asked to merge to main: main is
a fast-forward (273+ commits behind). Scry "doesn't load immediately":
measured through Receiver — cells blank <0.4 s after open then all four pages
visible (page load + first paint); before tonight the app FROZE for that
time, so it looked immediate. Not a loading regression; a prewarm of the
shared engine at app start is the option if the first open feels slow.
main FAST-FORWARDED to 73fed12a and pushed (user asked). Then import_native
(a SET): its page screen wore NOTHING until the settle arrived (quiet window +
repaint ≈ 1 s+ undressed) — fixed 59fbe517: a window wears the view's latest
frame by version until the still arrives; capture unchanged; verified through
Receiver (dressed in the first published frame). Then a WHITE FLASH on import_native: a view
paints its EMPTY page the moment it exists and publishes it as version 1 —
wearing "the latest frame" showed the engine's blank. Fixed 99db419c: draw/
wear the latest only once `Settling::painted()` (a repaint carrying the loaded
document); web_panel re-describes on that frame. main fast-forwarded again.
Rule for scry sketches: in a window, draw/wear the view's LATEST while
arriving, but never before `painted()`; the still is the capture's.
LESSON: run the WHOLE test binary of a library you touched before pushing
(a suite filter missed two RetainedElement cases).

**Lessons:** [[detached-builds]] (nohup + Monitor; agents may delete
scratchpad scripts — keep `run-verify.sh` re-creatable); two hands in one
file → commit-by-path sweeps the other's hunks (sequence passes by
directory); a theme-wide class name collides with sketches' own (prefix a
component's classes: `plotTrace`, never `trace`); `well(spec, surface)` makes
the surface the well (documented; a HOLDING form exists now).
