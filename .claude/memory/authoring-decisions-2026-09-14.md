---
name: authoring-decisions-2026-09-14
description: "2026-09-14 user decisions on sketch length and authoring: statements-per-sketch is the yardstick (not lines); kit components take content only and read the theme's classes, which carry colour; kit strings through compose::Utf8; NO scripting engine yet (escape sweep + re-measure first; if ever, Python over JS)"
metadata: 
  node_type: memory
  type: project
  originSessionId: d2b22f1b-1c0a-4ffb-a3d2-1ff59feb9b23
  modified: 2026-09-13T14:29:16.740Z
---

Context: the cascade rewrites added lines (+662 net over 94 rewrites)
because parametrised helpers (`t(s, mono(11, ink, .1))`, one line) became
inline partials (four or five verbs, one per line under clang-format),
plus 1,117 `toUtf8()` wrappers and sheet boilerplate. The user expected
reusable, styleable, themeable components. Decisions taken 2026-09-14:

- **Yardstick:** statements (verbs + declarations) per sketch, never
  lines; formatting is not a score. Baseline before the kit pass: 252
  sketches, 22,966 verbs, 81,124 lines (scratchpad `statements-before.txt`).
- **Kit components take CONTENT only** (text, children, measures); every
  colour/size/type comes from the cascade. A component names the class its
  parts are set in (`captionLabel`, `captionNote`, `title`, `subtitle`,
  `footer`); the theme decides the class.
- **A class is the whole look, colour included** (theme registers carry
  ink/ash), as CSS classes do.
- **Kit string props are `compose::Utf8`**, built from `"…"`, `u8"…"`,
  `std::string_view`, `std::u8string_view` — no wrapper at a call site.
- **Terser authoring landed** (4233b477): `text("…")` and `rich().add("…")`
  from plain strings; `StyleSheet{{"a", {.size = 1}}}` literals;
  `styleClass("a b", {.color = c})` (several names, a partial over them).
- **Byte escapes are a habit, not a wall:** clang takes raw UTF-8 in any
  literal; 5,064 `\xHH` escapes (1,111 middle dots) get decoded by
  `scratchpad/unescape.py`, bytes unchanged.
- **No scripting engine yet.** Assessment given: a script cuts syntax per
  statement, not statements; a binding over ~130 verbs + kit + weave is
  the real cost; per-frame sketches cannot live in an interpreter;
  TinyJS is a toy. If ever: Python (nanobind) over the declarative
  subset, because `apps/python` and TouchDesigner are Python — not JS.
  Revisit only with statements-per-sketch numbers after the kit pass.

Related: [[cascade-verbs-are-the-lane]], [[kits-generalise-not-enumerate]],
[[morning-review-2026-09-14]].
