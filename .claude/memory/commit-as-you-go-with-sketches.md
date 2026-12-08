---
name: commit-as-you-go-with-sketches
description: STANDING RULE 2026-09-14 — commit each landed piece as work proceeds (explicit paths, attribution line), and every feature lands with sketches that use it
metadata:
  type: feedback
---

User, after step 1 of the feed work landed uncommitted: "Commit as you go and remember to generate sketches too."

**Why:** The user wants incremental, reviewable history rather than a pile of uncommitted work waiting for a word, and the sketches are how a feature is seen: a library feature without a sketch that uses it is invisible in Sketchbook and unphotographed in the plates.

**How to apply:** After each lane's work is reviewed and green, commit it by explicit paths (`git add <paths> && git commit --only -F - -- <paths>`, message in the tree's style, ending with the Co-Authored-By line) without asking. Pair every library feature with at least one sketch that uses it (directory sketch with `data/`, deterministic plate via a recording or fixture, plates rebased with the cause in the commit). Send rendered plates to the user as they land ([[visual-pulse-screenshots]]). See [[code-fast-verify-once]], [[feed-implementation-2026-09-14]].
