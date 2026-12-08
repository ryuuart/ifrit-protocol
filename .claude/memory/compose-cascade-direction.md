---
name: compose-cascade-direction
description: "2026-09-12 direction: CSS parity as a compose goal, with the cascade (inheritance + partial styles + tokens + relative units) as THE gap; merge the Draw runtime into compose; hover/focus stay bindings; evidence numbers and the open design decision (call-stack vs tree scope)"
metadata:
  type: project
---

Branch `claude/compose-css-parity-*` (2026-09-12). The user's goal:
"simplify writing Elements and not having to repeat styling so much …
sketches are very long but most of it is description." CSS parity is
the yardstick; the system must be OURS, inspired by the problems CSS
solves, not a CSS clone. Accessibility is out of scope (VFX framework).
Hover/focus states are covered by bound properties / re-describe. The
user wants the Draw runtime merged into Compose so there is ONE answer
to "what is inheritable vs what is a style".

**Evidence gathered (sketches, 251 files / 79.6k lines):** 809 `text(`
leaves, every one passing a whole `weave::TextStyle` (1 goes through the
theme's registers); ~60 sketches define their own `label`/`body`/`type`
TextStyle helper (`label` in 20 files, the identical
`textStyle({.size,.color,.track})` body in 14); 343 palette constants
across 85 files; 81 files define Element helpers (`cell` ×48, `panel`
×12); 71 sketches already bind an ambient struct through
`core::environment`. Compose inherits exactly two things today:
`weave::StyleSet` (rich-run names) and `weave::ParagraphStyleSet`
(block names). `weave::TextStyle`/`Type` are TOTAL values (16px, black
defaults), so no partial override exists. `Dimension` is px/pct/auto.
Layout, shaping and control parity with CSS is otherwise high (see
`src/sigilweave/PARITY.md`); colour lacks `currentColor`.

**The design decision the user must make:** environment inheritance is
CALL-STACK scoped (describe time); CSS is TREE scoped. The kit's own
`well(props, content)` pattern hands children in already built, so a
call-stack cascade cannot restyle them; tree scope needs an inherited
lane resolved on the retained Instance in the reconciler (medium kernel
work, keeps descriptions environment-independent).

**Options proposed (naming is the user's):** A style-less `text(utf8)`
/ `text(utf8, "name")` over the inherited StyleSet; B an
optional-fielded partial text style layered over the inherited one; C
tree-scoped inherited lanes (text style, ink) in the kernel, enabling
`currentColor` and em/lh units; D an open comparable token map on the
theme (from the 2026-09-04 css-layout-study's five theme gaps); E the
Draw merge as runtime + style seam, NOT the library: a compose node
whose pen paints onto a KEPT surface (SigilDraw `Graphics`) so a
DrawSketch becomes a compose sketch, and a pen that starts from the
node's inherited style with push/pop as scope. Recommended order B, C,
A, then D, E; probe on cde_motif, shipping_forecast, persona_menu with
lines removed and plates byte-identical.

Related: [[kits-generalise-not-enumerate]] (functional toggles / tokens),
[[requirements-2026-09-01]], [[unified-vocabulary]],
[[animation-grammar-priority]] (propose verbs, user picks).

**2026-09-12, later:** the user agreed with the recommended order and
asked for samples beside their CSS counterparts as a consistency check.
Published as the artifact "Ink and Type"
(https://claude.ai/code/artifact/be297190-faa6-432a-955b-c1970ac5753a):
three words (style / inherited / look), ten rules, 17 paired samples
each with the sentence its test asserts, findings (held / diverges /
breaks / open) and a naming table. Model as proposed: ONE inherited
lane, `type` (a partial `weave::Type`), whose colour is the `ink`;
`Fill::ink()` is currentColor resolved through PaintContext; names and
tokens stay lexical; a bake is a root; lanes transition but do not bind
in pass one; the pen at a node begins in the node's lane; a kept-canvas
node (`compose::graphics`) retires the DrawSketch kind. Awaiting the
user's name picks before the probe.

**2026-09-12, comments on the page (user):** (1) "not a fan of Ink; this
pass is about the cascade in general, to reuse CSS mental modeling" →
page renamed "The Compose Cascade"; recommended spellings are now CSS's
words: `.color(c)` beside `.fill(c)`, `.font(weave::Type)`,
`Fill::currentColor()` beside `Fill::color(c)`, em/lh/rem; ink/type are
alternatives. Inherited set = CSS's inherited list where compose has the
property (colour, font, alignment, leading, indent, hyphenation, writing
mode, line-break locale); non-inherited = CSS's too. (2) "register
unclear, maybe styleClass" → the word is CLASS: a named partial style;
`StyleSet` is the sheet; `text(utf8, "label")` or `.styleClass("label")`.
(3) "Fill::ink() not obvious" → default rule: a mark that names no
colour is in the colour (CSS border), explicit `Fill::currentColor()`.
(4) S4 seam (theme lexical vs tree) explained; S18 added as the CSS
option: `.var("accent", c)` / `Fill::var` / `var("gutter")` down the tree
for what the kernel resolves, boundary at seam values (material, layer
style). Recommended S18 given the user's priority; awaiting yes/no and
name picks.

**DECIDED 2026-09-12 (user, via 16 prompts) — implement exactly these:**
- `Element::font(weave::Type)` = the inherited font; `Element::color(SkColor4f)` = the inherited colour, beside `fill(c)` as CSS color beside background.
- currentColor: a mark that names no colour (stroke(w), rule, decoration) is in the colour; explicit `Fill::currentColor()` beside `Fill::color(c)`.
- Custom properties IN THE FIRST PASS: `Element::var(name, value)`, `Fill::var(name)`, `var(name)` as a Dimension; tree-scoped, resolved where colour/font/lengths resolve; a material or layer style takes concrete values (the theme stays lexical for compound values).
- `Element::styleClass("label")` names a class (a named partial style); NO name-alone sugar on text(); NO `text(utf8, Type)` sugar — one spelling each: `text(utf8).font({...})`, `text(utf8).styleClass("label")`; the total `text(utf8, TextStyle)` stays.
- `weave::Type` becomes optional-fielded (the partial); `textStyle(Type)` resolves unset fields against the initial values so its ~233 call sites keep meaning.
- `weave::StyleSet` RENAMED `weave::StyleSheet`, entries partial (`Type`).
- `compose::graphics(program)` = the kept-canvas node (SigilDraw `Graphics` behind it); `compose::pen` stays the repaint form; a pen at a node begins in the node's colour and font; a guest inherits from the tree.
- Lengths: literals `1_em`, `0.5_lh`, `1_rem` on `Dimension` (em on a box prop = own size; em on Type::size = parent's).
- Root defaults: black, 16 px, font context family.
- First probe: colour and font first; paragraph properties (alignment, leading, indent, hyphenation, writing mode, line-break locale) second step on the same lane.
- Sketches: NEW Kit sketch (working name `cascade`) with a cell per feature; `env_theme` retires into it; `p5_mixed_forms` upgraded (pen begins in node colour/font + guest); `p5_hello` on a graphics node; the other 9 draw sketches convert in the FINAL sketch pass and DrawSketch + Sketchbook `--kind draw` are deleted then.
- Probe set: cde_motif, shipping_forecast, persona_menu; plates byte-identical; lines removed counted.

**AMENDMENT 2026-09-12 (user, mid-turn): "On second thought, I think
ink() is clearer than color()."** → the inherited colour verb is
`Element::ink(SkColor4f)` (and `ink(var(...))`); `font(weave::Type)` stays.
The explicit currentColor spelling was re-asked (currentInk vs currentColor
vs ink) — see the next note for the answer.
- Answer: `Fill::currentInk()` (pairs with `ink()`, beside `Fill::color(c)`).
  FINAL NAMES: `font(weave::Type)`, `ink(c)` / `ink(var("x"))`,
  `Fill::currentInk()`, `Element::var(name, value)` / `Fill::var(name)` /
  `var(name)` length, `styleClass("label")`, `weave::StyleSheet` (+ rename
  `ParagraphStyleSet`→`ParagraphStyleSheet` for consistency),
  `compose::graphics(program)`, `1_em`/`0.5_lh`/`1_rem`, verbs only.

**IMPLEMENTATION STATE (2026-09-12, evening):** worktree
`.claude/worktrees/compose-css-parity-ad88b8`, build tree configured over
the main checkout's `build/vcpkg_installed` (`VCPKG_MANIFEST_INSTALL=OFF`).
Landed: weave e939124d (partial Type + Length.h + StyleSheet + rich
`over`/`total`/`hasBase` + `lineHeightOf` in fonts/Shaper.h), draw
d45dc017 (Pen::inherit, Graphics::resize) and compose draw 32f5583f
(`compose::graphics`, pen seeded from PaintContext::ink/font, guest
seeded via Composer::setInherited). Kernel (mine, UNCOMMITTED while it
builds): CascadeData block, Instance::font/vars/lineHeight, Cascade.cpp
pass (runCascade before ensureLayout), ElementCascade.cpp verbs
(font/ink/styleClass/var), Fill refs (currentInk/var + resolveRef),
Dimension Em/Rem/Lh/Var (+ padding/margin/gap as Dimension, ElementNode
cap 768→832), kInkLerp slot/transition, text(utf8) inheriting leaf,
StyleSet→StyleSheet renames, README cascade chapter + TYPOGRAPHY, tests
core/test/ComposeTestCascade.cpp + brush/test/ComposeTestInkStroke.cpp.
BREAKING for callers: `.color = {r,g,b,a}` in a weave::Type designated
init must be `.color = SkColor4f{...}` (~12 sketches + sketch kit);
`StyleSet` spellings in sketch kit Console.cpp and 2 sketches. NEXT:
green compose_test, commit kernel, then the sketch phase (new `cascade`
sketch, env_theme retire, p5 sketches, probe ports) via opus agents.
- Kernel COMMITTED c0bceb2f (compose_test 1064/1064 green after the
  keyed-box test fix). Sketch phase launched: agent S1 (sketch tree
  compile fixes, kit page root font/ink, probe ports of cde_motif /
  shipping_forecast / persona_menu with --compare byte identity) and
  agent S2 (new `cascade.cpp` Kit·API sketch, env_theme retired,
  p5_hello/p5_mixed_forms as canvas sketches on compose::graphics).
  Remaining after them: the final refinement pass (sigil.py check, plates
  ledger rebase for the deliberately moved scenes, DrawSketch retirement
  for the 9 other draw sketches), then push.

**SKETCH PHASE RESULTS (2026-09-12):** S1 committed 32ccf3e3 (compile
fixes incl. 3 Annotations.cpp files), c5bca1ea (kit page sets root
`.font(captionNote register).ink(palette.ink)`), df3dd034 (ports:
cde_motif / shipping_forecast / persona_menu, all plates byte-identical;
cde_motif shorter, the others longer — the cascade buys NAMING not lines;
`cde::surface(set)` = `.fill(bg).ink(fg)` collapsed 11 chains). S2
committed d5993cb5 (new `cascade.cpp`, 12 cells, env_theme retired),
c1705055 (p5_hello/p5_mixed_forms as canvas sketches over
compose::graphics), 29ed0d0d. I fixed the one gap S2 found (pen glyphs
stayed black under a seeded ink) in 33910647 and landed relative
tracking `Type{.track = em(-0.08f)}` in acb9d198 (S1's finding #1).
OPEN FOLLOW-UPS from the probe: (a) a weave Decoration/underlay colour
cannot be the ink (Decoration::color is SkColor; CSS
text-decoration-color: currentColor) → a register with a ring/underline
cannot be a class; (b) `Element::spanStyle(Selector, weave::Type)` partial
overload wanted (analogue of rich().add(utf8, Type)); (c) sketch kit
`Theme::font(const Register&)` returning the partial (naming, user's
call); (d) persona_menu re-port with em tracking now possible. NOTE: S1/S2
commits carry the trailer "Claude Opus 5 (1M context)" (their session
directive), not Fable — cannot amend on the shared branch. S3 running:
DrawSketch retirement (9 sketches → graphics node, runtime deleted, docs,
CLAUDE.md --kind). Then: check --fix, plate sweep vs main baseline (copied
manifest into worktree build), rebase movers, push, report.

**S3 + GAP CLOSE (2026-09-12, late):** S3 committed 00a7ed68 (32
DrawSketch bodies → canvas sketches over `compose::graphics`, plates at
the new 2× sizes) and 22591ff7 (DrawSketch runtime deleted: `src/sketch/
draw/`, the draw Kind, Sketchbook `--kind draw`, plates.py KINDS, docs).
S3's gap list closed by me in 9bfbeb29 (draw: `Graphics::setDensityFloor`,
the buffer's frame carries the host pen's pointer/keys, `Pen::keysDown()`)
and a3ed38b2 (compose: `Composer::setPointer/setKey`, `PaintContext::
pointer/keys/bakeDensity` + `KeyState`, the graphics program's
`frameCount` counts RUNS and `deltaTime` the gap since the last run, the
kept canvas forms no coarser than `setBakeDensity`; `CanvasSession`
overrides `pointer()`/`key()` onto the composer; the 7 noLoop brush
sheets call `composer.setBakeDensity(2)` in setup — the sweep warms at 1×
and photographs at 2×, so a kept canvas formed in warm-up was magnified
at the still; `brush_live_tutorial` freezes on `pen.mouseIsPressed`).
a0d1b77f = clang-format over the branch. FOLLOW-UP for the user: the
principled fix is the sweep declaring the plate density to the session
before warm-up (as the live capture does), which moves every bake onto
the plate's grid and so moves plates sweep-wide — not done. Remaining:
full build → tests → `sigil.py plates` (cpu) vs the main baseline copied
into the worktree build → rebase the intended movers (cascade new,
env_theme gone, the 32 converted draw sketches, the 7 sharpened sheets)
→ push → final report. The user allowed Fable for agents from here.

**REWRITE PASS (user, 2026-09-12 late): "none of the sketches have been
updated at all … perceive this as a rewrite pass."** → the sketch tree is
rewritten onto the cascade, plates BYTE-IDENTICAL (expression changes,
picture does not). Kit growth landed first: `Theme::font(const Register&)`
(register as partial `weave::Type`), `Theme::styleSheet()` (seven
registers as classes: title subtitle footer captionLabel captionNote
eyebrow section), `kit::Provide` is now a class binding theme + sheet
(`Provide(theme, sheet)` for extra classes); `page()` root uses
`look.font(running)`. Agents (Fable) run in waves of 4 over the 118
text-bearing sketches (tier A 62 / tier B 56 by an inventory of text( and
textStyle counts; 82 textless sketches skipped unless colour plumbing),
two builder slots via a flock wrapper, each sketch committed by path with
before→after lines. Honest expectation given to the user: the probe
showed the cascade buys NAMING more than lines (cde_motif −7,
shipping_forecast +22, persona_menu +4). Also found: 14 "unexpected"
movers in the sweep are MAIN's own — main's manifest (09-11 12:28)
predates a7586879 (09-11 21:18) which touched exactly those 14; main's
binary renders them identical to the branch; the user should rebase
main's manifest for them.

**INTEGRATED 2026-09-12 (user: "integrate both and begin another session out
of the worktree"):** local `main` fast-forwarded to the branch head f2b9967e
(52 commits; main PUSHED to origin as f2b9967e, 57 commits over 9e4d4897). The main checkout's
UNCOMMITTED browser-tags work (215 files: `// TAGS:` lines in ~195 sketches,
Sources.h/.cpp tag parsing, Sketchbook QML group tree — GroupTree.qml,
Groups.js, tst_browser.qml, a FINDINGS.md, all untracked) was stashed by tag
`browser-tags-wip-2026-09-12` (sha e27d5812392e06ef7d619d946aaf745b3c621d3f,
KEPT as a safety net — drop it once the work is committed), re-applied on
top, 24 conflicts resolved (tag line above the branch's includes in 23 draw-
converted/rewritten sketches; env_theme.cpp stays deleted), index reset to
HEAD → 210 unstaged modified + 4 untracked, no markers. The rebased plate
manifest (197 scenes) is installed in main's build/ (old copy in the session
scratchpad only). Main's build tree was NOT yet rebuilt for the combined
state. The worktree `.claude/worktrees/compose-css-parity-ad88b8` and the local
branch were REMOVED after the push; origin still has the branch. web_script is load-sensitive under a
5-job sweep (a scry settled page); standalone it matches the manifest.
Next session continues in the main checkout: see [[sketch-rewrite-pass]].

**DECIDED 2026-09-13 evening (user, via AskUserQuestion):** (1) main
fast-forwarded to the branch head (done); (2) the six rebuild-drifting
scenes: compile the tree's own targets with `-ffp-contract=off` (as
Slang.cmake does for shaders), re-verify with two builds separated by an
unrelated change, one rebase if it holds; (3) NEXT CASCADE STEP = the
PARAGRAPH LANE: alignment, leading, indent, hyphenation, writing mode,
line-break locale inherit down the tree as CSS's do, stated as a partial
paragraph style on any node, the block sheet's names resolving over it —
kernel first, tests, then the sketches that repeat paragraph styling,
plates byte-identical; (4) the 25 whole-style sketches stay as written
(shader/blur/blend/masks/pen text are per-artefact; no text-paint field on
Type).

**OVERNIGHT 2026-09-13→14 (user: "keep running through the night, choose the
recommended path, note forks for the morning"; also asked: confirm the
cascade artifact was achieved, confirm sketch lengths, consider SQLite +
DuckDB as sketch data sources with assets beside sketches):**
- Contraction off tree-wide committed 9b8e8fd8 (verified: the six drifters
  held across an unrelated rebuild; psx_doom_fire moved instead → FINDINGS).
- Paragraph lane implemented (weave::Block partial + ParagraphStyleSheet as
  Block entries in its own header layout/ParagraphStyleSheet.h +
  ParagraphLayoutOptions::blockDefault; compose Element::block, CascadeData/
  Instance::block, styleClass folds BOTH sheets, paragraphs(names) partials
  over the lane at layout, initialLetter as its own TextOptions field, every
  text leaf shaped in the cascade pass, tests ComposeBlockLane + weave
  BlockTest, docs) — the sheet could NOT be one object (style/ is below
  paragraph/ which includes StyleSheet; layout/ above both) → one name, two
  sheets; noted for the morning. Build/test/sweep result pending at the
  time of writing (see the session's morning report).
- Data sources designed and staged: SigilDataQuery (data::Database seam,
  SQLite + DuckDB, DatabaseDecoder), sketch:// mount + ctx.local(key),
  Assets::database, Kind::open(..., key), data_sources directory sketch
  with cities.csv + cities.sqlite beside it; vcpkg sqlite3 + duckdb warmed
  in the binary cache. Apply script: scratchpad apply-data.py.
- Sketch lengths: the cascade did NOT reduce lines: 94 rewrite commits,
  155 files, +3851/−3189 = net +662 lines; the whole sketch tree 102,410 →
  101,251 (other deletions). It removed ~60 private style helpers and
  named styles once. Say so plainly.
- Artifact "The Compose Cascade": S1–S18 all landed except S9's live
  inherited bind (withheld by design) and the second step (paragraph lane,
  tonight); page to be republished with a status section.
Morning notes draft: scratchpad morning-notes.md.

**USER RULE 2026-09-14 (early morning): "cascade verbs should replace all
similar verbs; if a verb is required it cascades by default; be consistent
across all verbs that should cascade."** → every Element verb naming a
CSS-inherited property writes the lane (block: textAlign hyphenation
justification tabStops lineBreak lineBreakLocale writingMode lastLine
kinsoku hanging mojikumi; sampling for image-rendering); no leaf-only
duplicate of an inherited property may exist. Still per-node by decision:
hitTestable (documented shell opt-out), textFill/textStroke (seam values).
Apply this rule to any new verb.
