---
name: dream-surface-2026-09-14
description: "2026-09-14 LANDED: tree-scoped styleSheet() (a9a0b7f7 + migration 04e8644b), ONE weave::StyleSheet of Rules with TypeSheet as the type half (5e2555f2, 2afd3888), ONE SPELLING per thing — eleven block verbs, child(), paragraph(), styleClass overloads gone (1837cd38); classes are bare strings; props structs and tokens REJECTED; verbs 22,966 → 22,189 on 252 sketches, 198 plates identical"
metadata: 
  node_type: memory
  type: project
  originSessionId: d2b22f1b-1c0a-4ffb-a3d2-1ff59feb9b23
  modified: 2026-09-13T15:09:31.496Z
---

After the Python and Lua samples (user: "looks really odd", wanted
SwiftUI/React shape) the user concluded "C++ is still core and
potentially ideal" and asked for a dream API. The model is SwiftUI's,
which the cascade already is: environment-inherited styling, verbs as
modifiers, containers with children, identity by key, state bound in.

**The seven constructs (all C++20, no reflection needed):**
1. Props structs with a children list: `column({.gap = 9}, {a, b})`,
   `row`, `stack`, `box` — the kit's shape brought down to the core.
2. Typed tokens: `inline constexpr Class label{"label"}`; a sheet keyed
   by tokens; `text("…", S::label)`.
3. A `Type` partial as `text()`'s second argument; the whole style moves
   to `.style(whole)`.
4. Placement props `rect`, `at`, `size`, `scale` (a rect where layout
   wants one, not insets computed from the parent).
5. `each(range, fn)` → children, keyed by index.
6. `tween(to).over(ms).after(ms)` motion builder.
7. Plate-relative units `_pw`/`_ph` against the nearest sized node.

Wart to design around: designated initializers must follow declaration
order → props structs declared in the order people think in.

Shown on beethoven: description ~70 → ~35 statements; `.scale` on the
plate would move that plate (glyph raster at scaled size) — a deliberate
mover if adopted.

**C++26 reflection:** would remove the hand-kept twins (verbs vs
`applyTo`, `kFieldCount` guards, `propertiesEqual`), generate bindings
and stubs, make `data::table(structs)` and inspectors from dials
structs, stringify enums. Apple clang lacks it; experimental Clang fork
/ EDG only → experiments this year, production 2027+. `std::simd`,
`#embed`, `std::execution` fit kernels, asset embedding, schedulers.

Status: proposal only; the user has not chosen. The yardstick remains
statements per sketch ([[authoring-decisions-2026-09-14]]); after the
terser-authoring + kit passes the verb count was flat (22,966 → 22,977),
which is what motivates the model-level change.

**Decision 2026-09-14 (later the same day):** the props-struct spelling
`column({.gap = 9}, {a, b})` was REJECTED by the user: "much harder to
read, can't tell children, noun and verb apart". Adopted: verbs stay
dotted verbs, children are one `.children({…})` block (braces mean only
"children"), `each(range, fn)` yields a list for that block, and a class
stays a VERB — `.styleClass(S::force)` with a typed `weave::Class` token
— because `text(words, S::force)` "reads arbitrary". `rect()`, `at()` and
`scale()` already exist as verbs. Statements, not lines, remain the score;
a chain is longer on the page than a props struct and that is accepted.

**Later decisions 2026-09-14:**
- Class names are BARE STRINGS: `styleClass("force")`, sheet entries
  `{"force", {...}}`. `weave::Class` tokens were built and REMOVED the same
  hour — user: "class name declarations felt disparate, redundant, and
  hard to trace instead of natural". Do not reintroduce tokens.
- The verb pair is `styleSheet()` / `styleClass()`.
- A sheet comes into scope ON THE TREE: `stack().styleSheet(registers())`,
  inherited by the cascade like the font, classes resolved in the pass
  against the sheet in force where the element lands (CSS's model); rich
  runs named at add() resolve when the leaf is shaped; a subtree may carry
  its own sheet (merged over the outer by name). The RAII guard
  `Provide look(...)` was judged a smell ("is look used?"). Kit `Provide`
  stays only as how a theme binds itself; `page()`/`caption()` put the
  theme's sheet on the lines they write (`Caption::styles`, `Sheet::styles`),
  not on the page root, so a caller's content keeps its own sheet.
  LANDED as a9a0b7f7 (kernel + kit + docs + tests); the sketch migration
  (36 files with `Provide<StyleSheet>`) was handed to an Opus agent with
  `scratchpad/sheet-migration-brief.md`, plates judging.
- SPECIFICITY (user asked): flat and stated — inherited < class < the
  node's own font()/block(); between classes the SHEET's entry order
  decides (not the call-site order, as in a class attribute); no ids, no
  selectors, no !important; a nearer sheet's entries stand over a farther
  one's by name.
- DESYNC RISK (user asked): StyleSheet and ParagraphStyleSheet are two
  hand-copied classes (include graph: Block is layout-level) and one class
  name lives in two sheets by convention. Follow-up agreed in principle: a
  template `Sheet<T>` of named partials in the style layer, and a combined
  layout-level value (one entry = name + Type half + Block half) so
  `styleSheet(look)` is one statement. Not started.
- NEXT LEVER named: motion tracks by name (a sheet of Track values,
  `.fx("rise")`), the same mechanism, so choreography has one home.
- Demonstrations on the adopted spelling: beethoven 63 → 52 verbs,
  shipping_forecast 257 → 215 verbs (plates byte-identical, pending the
  ledger run at the time of writing).

**ONE SPELLING PER THING (user decision 2026-09-14, "everything, child()
included"):** a property has one spelling — the partial in `font()` and
`block()`, the string in `styleClass()`, the plural in `paragraphs()` and
`children()`. REMOVED: the eleven one-field block verbs (textAlign,
lineBreak, hyphenation, justification, tabStops, lastLine, writingMode,
lineBreakLocale, kinsoku, hanging, mojikumi → `block({.field = …})`),
`paragraph(whole)` (→ `paragraphs({whole})`), `child(x)` (→
`children({x})`, 4,234 sites), the `styleClass(names, over)` overloads
(→ `.styleClass(n).font(over)`), and `Rule::ink`. KEPT as the one earned
pair: `ink(colour)` beside `Type::color` (ink also takes a var and a
transition). Open: `rect()/at()` vs the placement longhand (neither covers
the other yet). Also decided: ONE `weave::StyleSheet` of `Rule`s (type
half + block half per name, `rule("x").font().block()` or the literal by
fields), `TypeSheet` the type half for the paragraph layer;
`ParagraphStyleSheet` gone. Scripts: scratchpad/apply-unify-sheet.py,
apply-one-spelling.py (apply after the migration agent lands).

**LANDED 2026-09-14 (all on claude/compose-css-parity-ad88b8, pushed; main
14 behind, the user's call):**
- a9a0b7f7 sheet on the tree (kernel), 04e8644b sketches migrated (agent).
- 5e2555f2 + 2afd3888 ONE `weave::StyleSheet` of `Rule`s (`rule("x").font().block()`
  or `{"x", {.size = 11}}` / `{"x", {.leading = …}}`), `types()` → `TypeSheet`
  for the paragraph layer; `ParagraphStyleSheet` deleted; `StyleSheet::operator[]`
  kept for feed rows.
- 1837cd38 one spelling: the eleven verbs → `block({...})`, `child()` →
  `children({...})` (consecutive blocks folded into one), `paragraph()` →
  `paragraphs({...})`, `styleClass(names, over)` → `.styleClass(n).font(over)`;
  `world::Element` gained `children({…})` (its `child()` remains: world's own
  pass). NOT compose and untouched by design: `Material::child(name, …)`,
  `Effect::child(name, …)`, Skia builder `child(name)`, the reconciler test's
  `host.child(i)`.
- Numbers (252 sketches): verbs 22,966 → 22,189 (−3.4%); lines flat; 198/198
  plates byte-identical every round; sweep log carries no styleClass warning.
- Lesson for sweeps: `.child(` is four APIs' verb (compose, world, material,
  Skia builder) — gate by argument shape, never by name alone.
