---
name: sketch-battle-test-mandate-2026-09-24
description: "OWNER'S MANDATE 2026-09-24 (governs the next campaigns): the harness FIRST so sweeps stop being buggy; then a pass over ALL sketches that battle-tests the framework — visuals and fidelity must get BETTER and more sophisticated, the most expression with the least duplicated code, an architecture like CSS + HTML + React + Tailwind; plates are expected to move; library gaps found become findings and fixes"
metadata:
  type: project
---

Said 2026-09-24 01:50–02:10, after the owner reset the checkout onto main and updated sketches
(with Codex): "there's bugs across the sketches now; they are incomplete and lack the fidelity they
had, yet are cleaner. Continue the current effort and get the test harness corrected sooner so
sweeps aren't as buggy. Afterwards go through literally ALL sketches, as the study cleanup did, and
make them better under our new language. Don't keep them the same: battle-test our framework with
our sketches continually. Visuals and fidelity should get better and more sophisticated, with a
greater range of expression. The most expression with as few lines of duplicated code as possible,
and straight-up nice architecture, the way CSS + HTML + React + Tailwind works."

**What that means for the work**
1. HARNESS FIRST ([[tooling-and-blink-decisions-2026-09-23]]): audit steps 0–4, the protocol's
   P0–P2 (definition + generator with seam self-checks, SigilProtocol with host.describe(), the
   session/clock/registry agents, sketch::testing::Harness, InProcess in _sigil), then
   weave::testing. Workflows: `surface-steps-0-4.js`, `protocol.js` (P0, P1, P2, weave-testing as
   its links). Every later change is proven on it.
2. THE ALL-SKETCH PASS, a continuous loop, not a preservation pass: a sketch is rewritten onto the
   new language to say MORE with LESS — sheets and roles instead of repeated verbs (CSS + HTML),
   kit components instead of copied structure (React), tokens through custom properties and the
   house theme (Tailwind's scale), spans/PaintBox/textFx/longhands where they lift the look;
   its plate MOVES and is rebased with the cause; every place the framework cannot express what the
   sketch wants becomes a FINDINGS entry and then a LIBRARY change (kits generalise, primitives
   grow), and the sketch is revisited. A reviewer judges each rewrite for expression and fidelity
   against the old plate, and the owner sees before/after plates ([[visual-pulse-screenshots]]).
   The study cleanup's brief and lessons ([[study-sketch-cleanup-2026-09-24]]: keep ONE
   Cache::Texture over the static subtree; agents' stills are 1x while the sweep is 2x) seed it.
3. Stage 5 (Theme → StyleSheet, kit fold) and the verb regrouping are what make "CSS + React"
   real; they may be pulled forward into the loop when a sketch needs them.

**2026-09-24 02:45:** the owner said Codex is no longer working those files ("you can do whatever");
the tree built with them, so they were COMMITTED as they stand — 527495a09 (130 sketches), 8bd9affc4
(kit), e32e249d4 (python + ledgers), then PARITY regenerated (parity.py only) — and the foreign-dirty
list holds only the untracked spell_circle/ project. Agents may edit sketches and the kit normally
from here; the running P0 / steps 0–4 links were briefed under the old constraint and keep to it
for their run. Weekly all-models had rolled to 2%.
