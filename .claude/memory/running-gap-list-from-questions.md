---
name: running-gap-list-from-questions
description: "When the owner asks \"how do I do X in Python/compose\", every gap hit goes into apps/spell-circle-canvas/FINDINGS.md as an entry, as I go"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 4d9050f6-5336-4d16-9077-f057d2ddf702
  modified: 2026-10-29T17:57:03.607Z
---

STANDING (owner, 2026-10-29): keep a running list of gaps found while answering their how-do-I questions; FINDINGS.md IS that list (what the code does, what it was evidently intended to do, what a test should assert).

**Why:** their questions double as a usability probe of the Python authoring surface; gaps found in passing (ink() rejecting an animatable, no glyph outline → mask region, no isolate verb) would otherwise be forgotten after the answer.

**How to apply:** answer the question by rendering and measuring (`python3 -m sigil render x.py -o x.png --at t` with PYTHONPATH=build/python, then pixel counts), and when something is missing or surprising, append a FINDINGS.md entry in the same turn. They think officially-masked cuts (mask family) should be the punchout mechanism rather than blendMode; see [[documentation-canon]].
