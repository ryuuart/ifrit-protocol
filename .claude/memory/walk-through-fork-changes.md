---
name: walk-through-fork-changes
description: STANDING RULE 2026-12-08 — every change added to the Parley fork is walked through with the owner, what it changes in Parley and why
metadata:
  type: feedback
---

The owner said on 2026-12-08, when agreeing to grow the Parley fork: "When we do add things to it, please walk me through what changes you're adding to parley."

**Why:** (my reading) the fork is code they own but did not write and that sits inside someone else's library; they had been directing code without seeing it and want to understand what is being built ("I've been directing you to write code but now I want to understand what we're doing").

**How to apply:** for each addition to the fork, before or as it lands, explain in plain words what Parley did before, what it does now, which of its files changed and how our side uses it, with a small example. Start general and keep it to one change at a time ([[inverted-pyramid-explanations]], [[critical-one-problem-at-a-time]]). My interpretation: the same holds for any other fork of a dependency. See [[parley-holds-the-hard-parts-2026-12-08]].
