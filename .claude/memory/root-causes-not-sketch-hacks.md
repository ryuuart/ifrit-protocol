---
name: root-causes-not-sketch-hacks
description: "STANDING RULE 2026-09-28: a slow sketch is fixed in the LIBRARY at the cause, never by reshaping the sketch to please the gate; decided the same night: kept pixels composited through opacity/blend/transform for the LIVE WINDOW ONLY, plates stay exact"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 6ebb2435-d43f-45da-a615-1ab9e4ab3004
  modified: 2026-09-29T04:35:58.392Z
---

When a sketch fails the 60 FPS gate, find why the library re-runs the work (materials and
filters replayed per frame, a bake refused or retaken) and fix that in the library with a test.
Do not cut a sketch into pieces, move bindings, or hold magic values to get a number under
budget.

**Why:** the owner, 2026-09-28, after two Opus agents fixed `thunder_fulu` and
`rota_convocationis` with workarounds (strokes cut into baked pieces, bands cut into wedges,
fade-ins held at opacity 0.002, a binding moved onto every baked node): "I want to avoid hacks
just to improve performance numbers. We should fix the root causes. Materials and filters
aren't getting cached and run repeatedly per frame." A catalogue bench that night: 42 of ~250
sketches fail; of their expensive nodes 588 were picture replays, 449 live paint, 73 textures.

**How to apply:** brief sketch agents to REPORT a library cost with a minimal experiment, not
to work around it; send the fix to a library agent; afterwards simplify any sketch that carries
a `workaround:` for it. Decisions taken by the owner the same night (AskUserQuestion):
- A static material or filter result is kept as pixels and composited through opacity, blend
  and transform for the LIVE WINDOW ONLY; deterministic captures and plates stay on live paint
  and byte-identical.
- Whether the GPU window turns automatic promotion on: MEASURE FIRST (window bench, promotion
  off and on), then decide. The window never asks for promotion today and promotion is off by
  default on a GPU canvas.

Fixed that night in compose (a135632cf, 6e2a071e3): a texture bake under a moving ancestor is
kept as a local bake; bakes under a hidden fade are taken before it shows. Plan for the
composited tier: `reports/2026-09-28-composited-bakes/PLAN.md` (rules E1/E2/G/W, fidelity axis, ordered steps, seven open owner decisions). Sits with [[code-fast-verify-once]], [[upgrade-ancestors]],
[[sketch-battle-test-mandate-2026-09-24]].

**Where the owner sees the slowness (answered 2026-09-28):** in the Sketchbook WINDOW, both just
watching and while zooming, panning or resizing — not in `--bench`. That night `--window-bench`
at 1440x900 presented all 42 gate failures at 113–120 fps (the gate draws on CPU raster, the
window on Graphite), so the window bench does not meet the owner's conditions (their display is
3456x2234 at 120 Hz). Reproduce in the real window at full size and under zoom before choosing
what to fix; a raster gate failure alone is not evidence of what the owner sees.

**State at close of 2026-09-29 01:00 (main, NOT pushed):** thunder_fulu and rota_convocationis
redesigned and workaround-free (bfcda44eb, da2fb0a55, 674fa748e, 424dc5f30, fac527897); compose
bake fixes (a135632cf, 6e2a071e3); visible window holds the user-facing activity (ceb80d32e,
`ifrit::qt::ActivityHold`); a zoomed set forms only the clip's part (183c14580,
`world::Frame::viewOffset`). Throttling turned out to occur only with the screen LOCKED, so it
is not the owner's slowness; agents' window measurements taken under a locked screen are
suspect. The owner's case (canvas sketch, Graphite GPU, in front, idle machine, slow from the
start) was NOT reproduced: the full app read 159–182 fps on the old sketches. Ask for a
screenshot of the panel while slow before more work. Held: kept-pixels plan, the redesign pass
over other sketches. Python: spell_circle's `.venv` and `apps/python/.venv` rebuilt with
`uv sync --reinstall-package sigil-sketch` (their `_sigil` was from 09-21 and failed on
`Arrangement`); generate.py refreshed 97 modules with no diff; redo after any binding change.
Catalogue bench logs: scratchpad of session 6ebb2435 (`bench/`, `window/`).

**Later the same night (main, NOT pushed):** substance_swatches fixed — the sketch never waited
for the cook and read `frame.image`, which is null for a device frame (f45cad648: `sbsar::settle`
+ `image(PixelSource)`); and a compose layout defect: a scheme-laid grid sized only by its
children ran one Yoga pass at height 0, so anything with `maxHeight(pct(100))` (every default
image leaf) stayed 0 tall (d42f5a1c8, test `ComposeGrid.AnImageLeafAsACellPaintsInsideTheCellItWasGiven`).
OPEN owner decision: a percentage bound on a grid cell resolves against the whole grid, not the
cell (rec: resolve against the cell, as CSS does; may move plates). sigillum_aemeth rewritten
from scratch (8107f121c): beeswax relief through `data/relief.sksl`, interlaced heptagram, every
band lettered, a lamp walking the seven Names off the rim with a vellum leaf beside it; capture
moved to 36.7 s; new FINDINGS entry on off-centre rails rounding outer corners.
