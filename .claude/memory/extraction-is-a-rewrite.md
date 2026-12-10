---
name: extraction-is-a-rewrite
description: Lifting code from a sketch (or any consumer) into a library is a rewrite — revise and generalise to the seam, never a verbatim move (user 2026-09-02)
metadata:
  type: feedback
---

When something a sketch built is promoted into a library, the sketch's
copy is evidence of the need, not the implementation. The library
version is written fresh: the library's vocabulary and conventions,
parameters where the sketch had constants, the library's types where it
had locals, one design that serves every sketch that rebuilt the thing,
a README paragraph and a test. Then the sketches adopt it and delete
their copies.

**Why:** the user (2026-09-02): "When we extract it eventually, it's a
good chance to rewrite, revise, and generalize." A moved sketch helper
carries one sketch's shape into a library that must serve all of them.

**How to apply:** every extraction brief (the nine lifts in
scratchpad/sketch-pass/BRIEF.md §3 and any later one) says "rewrite and
generalise", lists every sketch the design must serve, and forbids a
verbatim move. Exception: hashes and noise bodies that feed plates move
VERBATIM (see [[library-granularity-campaign]] on SigilCoreCompute).
Related: [[upgrade-ancestors]], [[sketch-review-campaign]].
