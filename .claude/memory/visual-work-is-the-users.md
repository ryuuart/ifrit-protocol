---
name: visual-work-is-the-users
description: "User 2026-09-02: some agent-driven visual refreshes made sketches WORSE (ember_decode lost its burning effect); the user makes visual/taste updates themselves in the .cpp files; agents do code-level, tooling and library work only"
metadata:
  type: feedback
---

User (2026-09-02): "Not going to lie some of your changes actually made
it look worse. The ember decode one doesn't have that burning effect
anymore. It sounds like I should go in and make the updates myself."

**Why:** visual taste is the user's; an agent reading a divergence
table produces a different picture, not a better one. The 2026-09-02
refresh passes changed ~50 plates by taste; at least ember_decode
(774a01a0/7b3b1f8a) regressed in the user's eyes.

**How to apply:** no agent changes a sketch's look, composition or
palette; agents do substitutions, header conventions, motion-path fixes,
performance, tooling and library work, keeping plates byte-identical.
Visual items are handed to the user as a list with the guide
(scratchpad/SKETCH-EDITING-GUIDE.md: open the file live, `git show` the
refresh commit, `git checkout <hash>^ -- file` to take it back, gate +
scoped rebase when done). Related: [[compose-sketch]],
[[visual-pulse-screenshots]].

Follow-up: a second attempt to 'fix it a bit' (c99c5fee) was also rejected; the user wanted the original back. Do not iterate on taste; restore and hand over.

EXCEPTION (owner 2026-09-02, the sketch pass only): a plate may move when
a library mechanism (SigilMotion, the material model) replaces a
hand-rolled one; the agent names the cause in the commit and the owner
rebases in the refinement pass. Taste edits are still never an agent's.

WITHDRAWN FOR THE SKETCH PASS (owner 2026-09-02): "we don't even have
to match byte by byte compared to the old sketches. Feel free to go
wild here. We should be using the latest and greatest to show off all
the hard work we have." The conversion is a rework onto the newest
library features; every plate moves and the owner rebases at the end.
ember_decode's look stays (the one explicit taste call). After the
pass, the default returns: taste edits to an existing plate are the
owner's unless they say otherwise.
