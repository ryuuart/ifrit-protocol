---
name: prompt-for-decisions
description: "STANDING RULE 2026-09-22: when an agent or I surface a decision that is the owner's to make, ASK the owner with AskUserQuestion at once — do not just queue it in FINDINGS.md or memory and move on"
metadata:
  type: feedback
---

When work surfaces a decision that belongs to the owner (a design fork, a naming choice, a
behaviour with two defensible answers, a deferred piece that changes scope), prompt the owner
for it with `AskUserQuestion` as soon as it appears — with the options, my recommendation
first — rather than only recording it in FINDINGS.md or the hand-off memory and carrying on.

**Why:** the owner wants to make these calls as they come up, not discover them later in a
ledger; an agent chain that runs past an open decision builds on a guess.

**How to apply:** at every link boundary, collect the `notDone`/`choicesTaken` items that name
the owner and ask before launching the next link when the next link depends on them; ask
immediately (mid-run is fine) when they do not block. Still record the outcome in FINDINGS.md
or the decisions file afterwards. Related: [[animation-grammar-priority]] (naming is the
owner's taste call), [[full-words-in-everything]].
