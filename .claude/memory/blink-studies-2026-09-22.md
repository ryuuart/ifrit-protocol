---
name: blink-studies-2026-09-22
description: "DECIDED 2026-09-22: four read-only Blink studies (property table generator, grouped COW style + rare-data vector, invalidation sets, packed cascade priority) commissioned as a workflow to run AFTER reshape link 15; reports land under reports/…/blink-*.md; the owner then picks what to adopt"
metadata:
  type: project
---

Owner's question 2026-09-22: "what else can we study from Blink to clean up the codebase as we
implement CSS?" Verified from the Chromium source that Blink's `Length` is an 8-byte value whose calc
handle indexes one counted map (adopted for calc, link 15). The owner chose all four proposed studies:

1. **Property table generator** — `css_properties.json5` pattern; one table generating the enumerator,
   the four hand tables of link 11, each verb's `declare()` line (closes the C3 hazard), Python rows,
   reference Syntax and PARITY rows.
2. **Grouped copy-on-write ComputedStyle + one rare-data vector on the node** — Blink's `DataRef` groups
   and `ElementRareDataVector`; answers the owner's "nodes need identity for dynamic data" question
   (description = value, Instance = identity).
3. **Invalidation sets** — `RuleFeatureSet`; a class toggle restyles only what the sheet's selectors
   reach; generalises the `:has()` summary; may delete the from-root re-walk.
4. **Packed cascade priority** — one comparable integer per declaration; `@layer` later for free.

Smaller items noted, not commissioned: ancestor bloom filter (`SelectorFilter`), registered custom
properties (`@property`), a named StyleAdjuster step. Not to copy: LayoutUnit, LayoutNG, Oilpan, CSSOM.

**Run it:** `Workflow({scriptPath: "<scratchpad>/workflows/blink-studies.js"})` (durable copy under
`reports/2026-09-20-parity-architecture/workflows/`), four parallel Opus 5.5 high agents, read-only, no
build slot; reports to `reports/…/blink-<key>.md`, Blink sources saved under `reports/…/blink/`. Run after
reshape link 15 finishes; then ASK the owner which to adopt and in what order relative to Stage 5
([[prompt-for-decisions]]). Related: [[next-passes-2026-09-20]], [[css-selectors-and-verbs-request]].

**Fifth study added 2026-09-23 00:35 (owner: "study how Chrome does it" for the testing/debugging tools):**
`chrome-devtools-and-harnesses` — the DevTools Protocol defined once (browser_protocol.pdl) and generated;
the headless shell's tiny switch set; Puppeteer / WebDriver BiDi as the scriptable seam; web tests vs
browser tests; `--user-data-dir`; virtual time. It reads the command-surface audit first and recommends an
answer to each of its ten decisions. Runs with the other four (same workflow).

**DONE 2026-09-23 02:40.** Reports under `reports/2026-09-20-parity-architecture/blink-*.md`; summary in
[[next-passes-2026-09-20]] ("THE FIVE STUDIES ARE IN"). Headline: property-table link B (a typed declare door)
is the one candidate for BEFORE the merge; grouped inherited style, packed priority and the invalidation bench
arm sit at the head of Stage 5; the protocol/harness design (FlatBuffers-defined, SigilProtocol over
data::Connection ws://) is the owner's post-merge design pass. Owner decides in the morning batch.
