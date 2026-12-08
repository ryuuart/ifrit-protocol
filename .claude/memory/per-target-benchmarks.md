---
name: per-target-benchmarks
description: "Every library feature target ships with its own test binary AND its own Google Benchmark binary (`<lib>_<feature>_bench`), following GB best practices, with a JSON bench ledger — part of definition-of-done for every split from step 6 on"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: a4a607cf-2ea4-43a9-a67d-6085fd385c4a
  modified: 2026-08-30T00:47:46.445Z
---

Each feature target gets `<lib>_<feature>_test` and `<lib>_<feature>_bench`,
each linking only that target. Google Benchmark conventions: fixtures
(setup outside the timed loop), Args/Ranges over meaningful sizes with
SetComplexityN where an order is claimed, DoNotOptimize/ClobberMemory,
user counters from SigilMeasure, per-suite min time, JSON output. A
bench ledger script compares JSON against a committed baseline with
tolerance bands and `--rebase` (the plate ledger's discipline for time).
Benchmark the library's own claims (reconcile per node, corner scan per
unit length, cook per op per 1k points, layout per word, program cache
hit) — the numbers READMEs must not state. Split the monolithic
compose/weave/geometry/world/scry benches along the same lines.

**Why:** the user (2026-08-29): "Each library should have its own set of
tests and benchmarks. This creates a good tier of granularity. This
should keep our principles in check as we write things."

**How to apply:** a target is not done without its test and bench; when
extracting a library, move or write its bench in the same commit.
Related: [[library-granularity-campaign]].

**Ledger scope (user 2026-08-30):** per agent task run `scripts/bench_ledger.py --benches <only the touched targets' *_bench binaries>` — never the whole suite ("it seems to take awhile"). The full suite runs only at batch finalisation on a quiet machine.

**Test scope (user 2026-08-30):** per agent task run `ctest --test-dir build -C <cfg> -R "<lib>_"` scoped to the touched library's test binaries — not the full suite. Full ctest (both configs) only at batch finalisation, where consumer tests get covered.

**Plate scope (user 2026-09-01):** when several agents iterate concurrently, no per-agent FULL-tier sweeps — quick tier (and the cheap world tiers) gate each agent; ONE full sweep + one rebase of every moved/new scene at the end of the round, after every agent has landed.

2026-09-02 (user): "There are so many tests ... send out a Fable 5.1
agent (only this one time) that goes through all the unit tests and
sees points for consolidation and removal of duplicates or if they
don't follow unit testing principles ... I want to see if we can
simplify it." Survey (read-only, model fable) →
scratchpad/duplication/TEST-SURVEY.md with a consolidation map per
binary and a four-sentence test doctrine. Note: the agents-on-opus rule
stands; Fable was a one-time exception the user named.
TEST SURVEY LANDED (scratchpad/duplication/TEST-SURVEY.md, 1,997
lines, every binary read): 90 ctest entries, 146 TUs, 1,804 cases,
55,902 lines; consolidation ≈ −7,050 lines; top: compose_brush_test
(8 TEST_P families), compose_paint_test (10 cases SigilMaterial owns),
geometry_mesh_pop_test (ring loops, 3 device fixtures), compose_core
recipe-prune TEST_P, compose_text pixel helpers, docs compile walls,
weave wall-clock ceilings → bench, GPU readback copied in 4 libs. 21
GPU-only + 34 font-only cases green while asserting nothing; 10 cannot
fail; sigilweave/cache untested. DOCTRINE (5 sentences) to record in
scripts/README.md; consolidation deferred (budget).
TEST CONSOLIDATION PART 1 LANDED 2026-09-02 (15 commits 5ce4e017..
1d4cf5e6): doctrine in scripts/README.md; repo src/test/ScratchDir.h;
image/loader/sketch/motion/core/measure/scry/usd/substance/spellcircle/
world/weave; 89 ctest entries; 728→741 cases; 19,023→18,334 lines;
weave_cache_test NEW (7); usd_runtime_test gone; ctest labels gpu/fonts;
weave wall-clock ceilings → weave_layout_bench arms (new, unseeded);
motion/clock bench NEW; world host-vs-device comparisons → plate ledger.
FINDINGS: weave_unicode_bench does not compile (benches target
unbuildable — fix agent launched); painter host parity asserted nowhere
(needs a sketch through painterRuntime); paragraph paint whole-page
render needs a sketch. PART 2 (compose/geometry/material/skia) waits
for the extraction pass.
