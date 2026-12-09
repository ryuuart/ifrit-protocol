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

**Three more instructions the same day, in the owner's words:**
3. "Keep on going until you can get results 1 to 1 with SigilWeave. It already does what we want honestly"
4. "Don't be afraid to make ergonomic choices on my behalf. I'll review the API surface once you're done. Don't lean into C++ conventions when we have the power of rust for better expressivity. The API surface can certainly be better. SigilWeave was written to be an independent library, but we're now working in a capacity where we share types including \"brushes\" or \"paints\" or other things that will be used by other libraries in our workspace"

**How to apply (my reading):** parity is with SigilWeave's RESULTS (the lines, positions and features it produces), not with its interface. The Rust interface is designed fresh: enums that carry data, traits, iterators, builders only where they earn their place, `Result` for what can fail, borrowed views instead of index triples, no out-parameters, no option structs of unrelated switches. Values that other crates of the workspace also speak (colour, paint or brush, paths and rectangles, glyph runs, fonts) come from the shared crates (`sigil-core`, `sigil-picture`, `kurbo`, `peniko`), never redefined inside `sigil-text`; where a shared type is missing something text needs, the shared crate grows ([[upgrade-ancestors]]). Names are mine to choose for now and the owner reviews the whole surface at the end, so keep a plain list of every public name and the choice behind it for that review. The C++ tree cannot be built in the cloud container, so one to one is proven against SigilWeave's written tests and catalogue.
