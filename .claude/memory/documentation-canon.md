---
name: documentation-canon
description: "Each library's README.md is its canon; comments must stand on their own where they sit — no citations, no measurements, no history. Archived docs are not to be built from."
metadata: 
  node_type: memory
  type: project
  originSessionId: 019c99d3-b394-4aaf-b864-3f2acbd09b59
  modified: 2026-08-05T00:39:46.090Z
---

The repository was re-based on a single documentation rule: **a comment
must be evaluable by a reader who has never opened any other document.**

**Structure.** Each library's `README.md` is the canon for that library —
compose, shape, world, motion, image, loader, scry, skia, ui, sigilweave,
plus the product README at `apps/spell-circle-canvas/README.md`. There is
no separate design or API document. Superseded documents live in
`archive/` directories and are explicitly not to be built from, quoted,
or cited; several contradict the code.

**The rules, which apply to shipping strings as well as comments:**

- No citations — no section numbers, no document names. State the
  constraint itself.
- No performance measurements. Benchmarks own numbers. A *behavioral
  constant* is different and stays: if only editing the code could
  falsify it, keep it; if re-running a benchmark could, cut it.
- No history — no dates, no "renamed", no campaign names. When a past
  attempt revealed a real constraint, state the constraint, not the
  attempt.
- Density follows subtlety. This was never a minimization pass; subtle
  code keeps its paragraphs and simply argues from the code in front of
  it.

**Why:** documents that accumulate corrections by appending them below
the wrong text decay silently, and comments that cite a section number
cannot be checked by the person reading them. The worst case found was a
README asserting the exact opposite of a public API's behaviour, 250
lines below the section documenting it.

**Anti-decay mechanism:** `src/common/compose/README.md` is compile-checked.
A build step extracts every API name it spells — from code blocks *and*
inline code spans — and fails the build if a name no header declares
appears there. Verify additions against the headers rather than writing
from memory. Its floor assertions are deliberately set below the real
yield so they catch a broken extractor, not ordinary edits.

**Defects found while working go to `apps/spell-circle-canvas/FINDINGS.md`**
(create it when needed), each entry stating what the code does, what it
was evidently meant to do, and what a test should assert once intent is
restored. It is a work queue: delete entries as they are fixed, and
delete the file when empty. The first pass through it fixed all 25
entries and deleted the file; the format proved itself — the assert
paragraphs became the tests almost mechanically.

Related: [[proactive-integration-work]], [[reference-grounded-examples]].
