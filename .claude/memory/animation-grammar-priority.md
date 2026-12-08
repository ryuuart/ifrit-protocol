---
name: animation-grammar-priority
description: "User directive — authoring verbs must name the author's INTENT, not the mechanism; verb choices are the user's taste call, and renames land behind a small probe rather than a sweep"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 019c99d3-b394-4aaf-b864-3f2acbd09b59
  modified: 2026-08-05T00:40:02.439Z
---

Authoring-grammar clarity is a heavy priority across all of SigilCompose's
API design, not only animation. The verb at a call site must say what the
author is trying to do, not how the library does it.

**Why:** the user found the animation surface confusing from their own
use — mechanism names had leaked into the authoring vocabulary, a
preposition was carrying an entire subsystem, and implicit mode switches
made the internals feel simultaneously surfaced and hidden. Their words:
"when someone is trying to animate something, they are thinking of one
animation principle and extend from there."

**How to apply:**

- Propose verb choices; do not pick them. Naming is the user's taste
  call, and they want options with the trade-offs made explicit.
- Land any rename behind a probe — port two or three sketches and show
  before/after plates — never a repo-wide sweep.
- Prefer an unambiguous query form for predicates (`isAnimated()` over
  `animates()`, which the user cold-read as "animates what?").
- When a name is replaced, replace it. Do not leave a surviving legacy
  spelling beside the new one.

Related: [[reference-grounded-examples]] — expression ergonomics was
already the stated top priority, and this is its sharpest instance.
[[documentation-canon]] governs how the resulting surface is documented.

2026-09-02: when the user is present, EVERY design decision goes through AskUserQuestion before proceeding; the overnight 'take the recommended path and log it' mode applies only when they say so.
