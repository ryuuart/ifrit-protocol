---
name: slow-stages-python-authorable
description: "STANDING RULE 2026-10-27 (owner): the expression/Skia/test campaign runs in PRIORITISED SLOW STAGES, one building lane at a time, and the owner must be able to author a Python scene by hand at every point — main builds, the package is regenerated and reinstalled, spell_circle works, old Python spellings keep working until the new one is documented"
metadata:
  type: feedback
---

**Owner, 10-27 ~02:15 EDT:** "handle this in a way that is prioritized but also handled in slow stages where I could still author a python scene by hand."

**How to apply:**
- ONE building lane at a time from now (read-only audits may run beside it). No fan-out waves.
- Every stage ends with: tree green, the refinement chain clean, Python package regenerated + `uv sync` in spell_circle, plates adopted or explained, a commit by path, and the owner's push word. Between stages the owner authors; the tree is never left mid-move.
- The Python face stays authorable through a stage: a renamed Python spelling keeps the old one working (deprecated for one pass) until the README documents the new one; the generated declarations are regenerated so the editor's LSP is right.
- Priority order (decided 10-27): 1 `stylesheet` rename (one noun) → 2 `textminimum` (CSS text floor + 20 rebase + visible spills) → 3 test consolidation per library (after testaudit's plan is approved) → 4 Skia stage 0 (SigilGpu ∥ SigilTree are moves; run as ONE lane doing both in sequence) → 5 shared-logic lifts (stage 0c with core value types, from sharedaudit) → 6 colorcss (+gradients) → 7 angles → 8 kitfit (composable parts) → 9 cachesweep → 10 shadows → 11 reactive sketch sweep → 12 stagesweep → 13 meshgradient (design first) → 14 litpages → 15 onespelling → 16 Skia stages 1…6 → sketches last.
- In flight when the rule was set: typecss (type dialect) and reactivedescribe (library only) — they finish, then one at a time.
Related: [[expression-survey-2026-10-26]], [[skia-tier-three-2026-10-26]], [[test-pyramid-2026-10-27]], [[five-hour-window-rule]].
