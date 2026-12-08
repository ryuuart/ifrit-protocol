---
name: architecture-conciseness-pass
description: "2026-09-20 — user asked to act on the \"Codebase architecture overview\" session (Sigil Stack Atlas): remove egregious syntactic sugar, no 1000+ line text files, be concise; DECIDED order (reshape C++ first, bind Compose last) and prose rule (briefs in headers, prose in the reference)"
metadata: 
  node_type: memory
  type: project
  originSessionId: 1b414adc-4f51-4daa-8d77-51c98d3a3bad
  modified: 2026-09-20T08:39:42.047Z
---

User (2026-09-20): "You should also attempt handling the [Codebase architecture overview] too
where we look over the architecture, remove egregious syntactic sugar or something else. We want
to be concise as we can and not have huge 1000+ line long text files."

**The other session** (`local_8d28d74f-7bfd-484d-94c4-0b654a320171`, Opus, artifact "Sigil Stack
Atlas" https://claude.ai/artifact/9KjdVkme6wjD5EsawC2Laj) measured: 20 libraries, 115 feature
archives, 279k lines under a 5.9k-line product; include graph a clean DAG ten levels deep, zero
cycles ("the shape is fine, the seams are where the work is"). Its four to queue: (1) split
`compose/core/Element.h` by lane (one class, 151 fluent verbs counting overloads, fan-in 14);
(2) `compose/kit` and `sketch/kit` declare the same nine nouns (Panel, Well, Console, Reading,
Bars, Row, PanelGrid, Content, Line); (3) sketches reach 72 of 115 feature headers directly;
(4) Skia leaked into vocabulary: 134 includes in compose kit/core and sketch kit public headers
(geometry, skia, material/skia legitimately use Skia as currency). Also: 70 duplicated public
type names (`State` in six, `Frame` in six); a 5,868-line Qt gallery inside `sigilweave/examples`;
compose and draw fork the cascade seam (`draw` reaches into `weave/style` for `Type`).

**Measured here 2026-09-20:** 22 tracked text files are 1000+ lines — 12 .cpp (five Compose test
files 1378–1622, BrushBindings.cpp 1247, sources in io, data, material, geometry, world), 8 .md
(compose README 2365, geometry README 1941, sketch README 1862, world README 1320, TYPOGRAPHY.md
1264, apps/python/sigil/README.md 1254…), `src/test/docs/api_doc_probes.py` 1167, and Element.h
1703 (about two thirds comments; my header-comment merge added ~300 lines to it).

**DECIDED by the user (prompted):**
1. ORDER — "Reshape C++ first, bind Compose last": bind NOW the ~75 Python packages the reshape
   does not touch (geometry, motion, material, skia/image/core, weave engine, world, data/io,
   measure, video); meanwhile audit, then the architecture + CSS/vocabulary pass on Compose and
   the kits ([[css-selectors-and-verbs-request]]), migrate sketches by script, THEN bind Compose,
   decorations, compose kit and sketch kit against the final names. Removed sugar is never bound.
   This supersedes "CSS after the whole Python upgrade" in [[python-parity-campaign-2026-09-19]].
2. PROSE — "Briefs in headers, prose in the reference": a header comment says what a thing is,
   its units or accepted forms and its default, in a few lines; long explanations, traps and
   examples move to the library's `reference/` pages (rendered by the reference site, names
   compile-checked by the probes). Headers and READMEs shrink; nothing is lost.
Ceiling: no tracked text file of 1000+ lines; split by subject ([[human-chunked-code]]), kits
generalise rather than enumerate ([[kits-generalise-not-enumerate]]), no prelude/umbrella buckets
([[library-granularity-campaign]]).

**Status:** audit DONE 04:20 (plan: scratchpad `plan/architecture-plan.md`, Stages 0 free ground → 1 decided renames outside Compose (gate each library's Python binding wave) → 2 umbrellas, mirrors, doubled declarations → 3 prose pass outside Compose → 4 the Compose reshape (serialised, 13 sub-stages) → 5 the kit fold → 6 Compose prose, last splits, Compose bindings). Stage 0 chapter and split lanes launched 04:30 (wf_bc4fd4d1-e21). Forks taken are in [[morning-review-2026-09-20]]. Earlier: read-only architecture audit launched 2026-09-20 (reports to the session scratchpad
`plan/architecture-*.md`); its decisions come back to the user by prompt.
