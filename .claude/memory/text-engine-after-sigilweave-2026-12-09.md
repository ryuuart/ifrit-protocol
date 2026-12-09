---
name: text-engine-after-sigilweave-2026-12-09
description: "OWNER'S DIRECTION 2026-12-09 for sigil-text — stop steering Parley from outside; build our own text architecture after SigilWeave, clean and modular, one responsibility a file, annotated; explore Slang algorithms; do not push back or roadblock with questions"
metadata:
  type: project
---

The owner, 2026-12-09, after two days of my one-question-at-a-time walk through hyphens, a line chooser and `balance` on top of Parley, in their words:

1. "Ok, at this point, I think I'm just being a roadblock and re-inventing wheels. Please take inspiration from SigilWeave. If you keep on fighting with Parley, maybe it's a sign we need to use our specific architecture for our needs. Parley is for UI specific things, but we're doing realtime work. This is also an opportunity to explore using slang algorithms too"
2. Minutes later: "You don't have to push back on me. I'd just like something clean, clear, and modular. There's a lot of woven dependencies and routing as is. I expect each file to handle one responsibility at a time for a general suite of features. Try your best to make it human readable with rust best practices and annotate where you can."

**Why:** `sigil-text` as it stands routes one call through several paths (`clamp` wraps `set` or `set_in`, which pick between Parley's breaker, a flow filler and a chooser over a table), and each feature was won by steering or forking Parley's line breaker. SigilWeave (C++, `apps/spell-circle-canvas/src/sigilweave`, its `README.md` and `FEATURES.md` are canon) already solved the same needs with one pipeline: analysis into a word list, words shaped apart and kept by content, line intervals handed out by one geometry interface that answers from the request alone, two breakers (greedy and Knuth and Plass) over the same intervals, placement, then overflow.

**How to apply (my reading, not their words):**
- Design `sigil-text` after SigilWeave's pipeline and seams, in Rust, over the shaping, segmentation and font crates directly; Parley's line breaker and layout are no longer the base. Whether any crate of the fork stays (font matching, the shaping engine) is an engineering call to make from what those crates offer, and to report.
- Each file one responsibility, named for it, small, opening with what it is; directories read as an outline ([[human-chunked-code]]); no routing woven through several files; idiomatic Rust; comments that explain, with complicated algorithms labelled step by step ([[label-complicated-algorithms-inline]]).
- Look for where an algorithm written in Slang serves (the C++ tree has Slang kernels for materials and for point operators under `src/common/geometry/mesh/pop/kernels`; the Rust tree has none and draws through vello and wgpu). Report honestly where it pays and where it does not; device first where painting is concerned ([[gpu-first]]).
- Drive: decide, build through Opus subagents, report what was decided and what limits were accepted. Ask only what is truly the owner's (a public name they would see in a sketch), and do not stop the work to ask. This relaxes the one-question-a-turn pace of [[critical-one-problem-at-a-time]] for this work; lean explanations ([[inverted-pyramid-explanations]]) still hold.
- Still standing: push only to `sigil/text-port`, do not merge into main, no pull request unless asked, forks stay the owner's ([[forks-stay-ours]]), verification is one pass before a push ([[code-fast-verify-once]]).

Supersedes the direction in [[parley-holds-the-hard-parts-2026-12-08]] (Parley holds the hard parts; one chooser), whose measurements and findings about Parley remain true.
