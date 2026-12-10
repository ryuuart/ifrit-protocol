---
name: cascade-verbs-are-the-lane
description: "STANDING RULE 2026-09-13: a compose verb that names a CSS-inherited property IS the cascade lane's spelling for that field — set on any node, inherited by every leaf under it; never a leaf-only duplicate beside a cascading form"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: d2b22f1b-1c0a-4ffb-a3d2-1ff59feb9b23
  modified: 2026-09-13T08:42:19.632Z
---

The user (2026-09-13, during the paragraph-lane work): "cascade verbs
should replace all other similar verbs … if a function call is required,
then they should cascade by default … be consistent with that across all
verbs that should cascade."

**Why:** two spellings of one property — a leaf-only `textAlign()` beside
a cascading `block({.alignment})` — means two places a value can come
from and a sketch that must know which one it wrote. CSS has one property
per name and it inherits; the cascade is the point of the campaign
([[compose-cascade-direction]]).

**How to apply:**
- Every `Element` verb whose name is a CSS-inherited property writes the
  lane (`font`/`block`/`sampling` on `CascadeData`) and nothing else:
  textAlign, lineBreak, hyphenation, justification, tabStops, lastLine,
  writingMode, lineBreakLocale, kinsoku, hanging, mojikumi, sampling.
  A new verb for an inherited property grows the partial (`weave::Type`,
  `weave::Block`) first, then is one line: `return block({.x = v});`.
- What stays on the node is what CSS keeps there: box/layout/transform/
  effects, ellipsis and maxLines (line-clamp), the frame, live,
  reservation, threading, exclusions, initialLetter, a whole
  `ParagraphStyle`, and the glyph fill/stroke (they carry a material or a
  Fill the cascade does not look inside).
- Deliberate exceptions to revisit with the user: `hitTestable` stays
  per-node (CSS pointer-events would disable children too).
