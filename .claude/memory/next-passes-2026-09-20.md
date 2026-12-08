---
name: next-passes-2026-09-20
description: "HAND-OFF for the three woven campaigns (Python parity, Compose/CSS reshape, conciseness) — what is done, what is half done and where, the remaining steps in order with the scripts, args, tools and durable copies to run them; the user's rule is stabilise at 90% weekly usage and document instead of doing more — read FIRST when resuming any of this work"
metadata: 
  node_type: memory
  type: project
  originSessionId: 1b414adc-4f51-4daa-8d77-51c98d3a3bad
  modified: 2026-09-20T19:59:50.234Z
---

Written 2026-09-20 (afternoon) on branch `codex/python-ui-refinement`, ~350 commits after
`31b7dad0`, never pushed. The user's rule that day: at 90% of "Weekly · all models", stop doing,
STABILISE the tree, and document the remaining steps for future passes. This file is that
document; refresh it at the end of every pass. Background and every decision:
[[python-parity-campaign-2026-09-19]], [[css-selectors-and-verbs-request]] (chronological — later
rounds win), [[architecture-conciseness-pass]], [[morning-review-2026-09-20]] (forks taken,
things waiting for the user), [[pace-against-plan-limits]].

## How to run anything here (read before launching)
- Durable kit: `memory/reports/2026-09-20-parity-architecture/` — every plan report
  (`parity-*.md`, `architecture-*.md`, `architecture-plan.md`, `design-*.md`, `finding-*.md`),
  `manifest.json` (118 binding packages: owned files, bind functions, modules, deps, levels),
  `wave3-plan.json` (bind-now vs wait, scope notes), `python-increments.json`,
  `foreign-dirty-paths.txt`, `plates/` (the 28-sketch raster baseline, `sample.txt`, `render.py`,
  the exact commands in `README.txt`), `tools/`, `workflows/`.
- A new session has a NEW scratchpad: copy `tools/`, the plan files and `plates/` into it, and
  rewrite the scratchpad paths inside a workflow script before launching it (they are constants at
  the top: `SCRATCH`, `PLAN`, `TOOLS`, `PLATES`).
- `tools/buildslot.py` — the ONE build tree (`apps/spell-circle-canvas/build`, disk ~12 GiB free,
  no second tree, NO git worktrees: the user said so) is shared through it: `build <targets>`,
  `run -- <command>`, `wait <job>`, `status`; jobs run detached, a job past its limit is killed with
  its children. `tools/syntaxcheck.py <source> [--like sibling]` compiles one file with
  `-fsyntax-only` from compile_commands.json, parallel-safe. `tools/commit_transformed.py` commits a
  scripted change to files that hold ANOTHER HAND's uncommitted edits (the ~100 sketch paths in
  `foreign-dirty-paths.txt`, plus mise.toml) without sweeping that hand's work in.
- Agents: one serial chain plus at most three or four working agents; every agent is told its
  session can be cut off (commit early; uncommitted files in its own paths are a predecessor's
  interrupted work); commit by explicit FILE paths, messages from a file (the shell is fish);
  never Sketchbook window captures when the display may be asleep; read
  `mcp__ccd_session_mgmt__get_usage` before and between launches. Model: opus by standing rule;
  the user allowed Fable for this campaign until "Weekly · Fable" reaches 80%.
- `resumeFromRunId` works only inside the session that made the run. From a new session use
  `workflows/bind-increment.js` (standalone: args `base`, `increments: [[{id, scopeNote}]]`, `width`,
  `model`) and `workflows/stage-4-compose-reshape.js` with `args.from` (index of the first link to
  run), `args.links` (index after the last), `args.model`; its links in order are: 0 4a header
  split, 1 4b free sugar, 2 migration engine, 3 4c box renames, 4 4c text renames, 5 4d argument
  order, 6 4e appear, 7 4f typed leaves, 8 4g colour, 9 4h cap/join, 10 4i computed style, 11 4j
  declarations + keywords, 12 4k triggers, 13 4l selectors, 14 4m rule scope + span + longhands.
  It also runs a plate-baseline agent first: from a new session point `PLATES` at the copied
  baseline and delete that first call, or let it re-prove the baseline.

## DONE (committed)
- FINDINGS: the original 19 entries are fixed in the libraries except where a sketch must change;
  round 2 closed seven more. `FINDINGS.md` holds eight: three sketch follow-ups (`ruby_kenten` to
  `weave::Unit::Selection`; `ksp_mapview` one map; the MAGI study takes the recipe's bloom slot),
  `Element::fill` refusing a material (reshape link 4g closes it), and four deeper defects (a
  surface lit in linear light is presented with no transfer function; a stack's programs cannot be
  warmed before the sketch wearing it is read; replaying a recorded pipeline key walks a null
  name; a varying rail's fold is struck at one width and met at another).
- PYTHON FOUNDATION: one colour class (`material.Color`), unions ColorLike / FillLike /
  SurfacePaintLike, `sigil.native` gone, `material.Paint`/`Effect` lifted, bound classes report
  `sigil.*`; generated declarations are BUILD PRODUCTS of `sigil_python`
  (`typing/generate.py --declarations` → `build/python/sigil/**.pyi`; `apps/python/sigil/stubs/` is
  deleted); binding skeleton (one directory per library, an empty bind function per package,
  `Extend` helper, one registration order, surface rows, refinement fragments); seven native-change
  lanes (equality, enumerations, span overloads, SetBodySource, SchemaBuffer…); all fourteen
  foundation packages (value-split, material/relocate, camera, mesh-currency, render-shading,
  motion/clock, canvas-seam, host-context-surface, value-copy-protocol, optional-library-presence,
  composer, paint-programs-and-leaves) integrated; Compose `feed`, `masks`, `derive`, `instancing`
  written (their integration was the last Python run of 2026-09-20 — check it finished).
- CONCISENESS: Stage 0 (verbatim README chapter splits for compose, geometry, world, io; the nine
  Compose grab-bag tests and the long io/data/weave/material sources split; `api_doc_probes.py` a
  package; SDK include doors; the shared testing page), Stage 1 (decided renames outside Compose —
  the list is in [[morning-review-2026-09-20]]), Stage 2 (nineteen umbrella headers, SigilDraw's
  mirrored brush verbs, the geometry kit's doubled factories), Stage 3 (briefs in headers + prose
  on reference pages for every library except Compose and sketch).
- DOCS: Doxygen pipeline repaired (survives a second run, include lines, XML pass, `.dox` group
  chapters, @trap/@silent aliases); the overview-and-reference generator
  (`scripts/sigil/reference/`, 34 tests; `docs/REFERENCE.md` is its canon); Compose's first reference
  slice, the colour/fill/paint value pages, overview, guides, glossary; reference pages for thirteen
  more libraries from the prose pass. Serving is unchanged: `cmake --build build --target docs`,
  then `docker build -t spellcircle-docs build/docs` and `docker run --rm -p 8080:80 spellcircle-docs`.
- RESHAPE, links 0–3 of 15 (all committed, plates byte-identical against the 28-sketch baseline,
  whole tree building at ff979178, Compose/kit/sketch/Python suites 1398/1398, Python package 646 OK):
  **4a** the header split (Element's verbs are CRTP mixins under `core/verbs/`; verb pages generate
  their Syntax); **4b** the free sugar (`flexDirection(FlexDirection)`, `flexWrap(FlexWrap)`,
  `display(Display)` — Python spells `Display.None_` —, `boxSizing`, one
  `transformOrigin(Dimension x, y, z)`, the fifteen integral templates and `rotateZ` gone);
  **the migration engine** (libclang front end that resolves the declaring class of every member
  call, a text front end with per-family allow-lists, a ledger per run, 110 self-checks; it lives
  OUTSIDE the repository by the scripts README's rule — durable copy with its README, the operating
  manual, under `reports/…/migrations/`, and the `road_apply.sh` / `road_commit.sh` helpers under
  `reports/…/4c/`; all of them name scratchpad paths that a new session must rewrite);
  **4c box renames**, one commit per family: `corners`→`borderRadius`, `justify`→`justifyContent`,
  `grow/shrink/basis`→`flexGrow/flexShrink/flexBasis`, `aspect`→`aspectRatio`, `area/cells/cellAlign`
  →`gridArea/gridCells/gridCellAlign`, `effect`→`filter`, `backdrop`→`backdropFilter`,
  `blend`→`blendMode`, `sampling`→`imageRendering`, `bakeScale`→`cacheScale`,
  `style(LayerStyle)`→`layerStyle`, `clip`→`overflow(Overflow)`, `boundary`+`threshold`→
  `decorationOutline(source, coverage)`, `echo` → the `LayerStyle::echo` preset, `at`/`rect` take
  lengths in any unit. Python, tests, READMEs, chapters and reference pages moved in the same commits.
  What each link left for the next is in `reports/…/stage4-result.json` (`outcomes[*].forTheNext`,
  `notDone`): READ IT before running link 4 — it says how to run a family, that node STORAGE fields
  keep their old words until 4i/4j replace them, that `coverage_boundary`'s drawn captions still spell
  `.boundary(Coverage).style(halo)` (a plate would move; left for the sketch pass), that
  `world::Element` still has its six integral template overloads, and that a `Display::Contents`
  child of a `layout()` scheme is not flattened.

- SELECTORS CORE (merged 2026-09-20 22:11 as 29290b36 from a side branch, additive, reviewed once; the
  user pulled it forward after all): `compose::ElementSelector` (typed value, four combinators, every
  structural pseudo-class incl. the of-type family — type means role — and `nth-child(… of S)`,
  `:is`/`:where`/`:not`, the `| & !` algebra with "matches nothing" as its ZERO), `compose::selector(css)`
  (the CSS-text front door; a parse error warns once and matches nothing; digit runs and nesting are
  bounded), `compose::Specificity`, `compose::Rule` (font, block, ink, custom properties) and
  `compose::StyleSheet` (shared immutable storage, literal may include sheets, `+` joins),
  `Element::applyStyleSheet` (adds; an identity verb beside styleClass/role, stored in CascadeData),
  and MATCHING inside `resolveCascade` (`core/SelectorMatch.cpp`: inherited sheet chain, sibling
  places by position and by role on `Instance::place`, right-to-left with backtracking, fold by
  weight → nearer/later sheet → later rule, OVER the name-keyed layers and UNDER the node's own
  verbs). SCOPING IS STRICT (merged later the same night, 65a1e010): an applied sheet sees only its
  own subtree — every compound matches the applying node or below, nothing above or beside it; the
  applying node is inside and is the root of what its sheet sees (`:root`, `:only-child` match it —
  an owner call the agent took; CSS's letter is a two-line change in `SimpleKind::Root`). 35 new
  cases; `ctest -R '^Compose'` 1028/1028; whole tree builds; no sketch applies a sheet
  yet so no plate can move. Chapter: `compose/reference/SELECTORS.md`. WHAT THE LATER LINK (13) STILL
  OWES, and what it must know, is in `reports/…/selectors-matching-result.json` and
  `selectors-core-result.json` (`forTheLaterLink`): an ink stated by a matched rule SNAPS under a
  transition (triggers still compare declared values — link 12 moves them to resolved values); rules
  are not bucketed by rightmost compound yet; `:empty` means "no children", so a text leaf with words
  matches it (CSS would not — wants a decision); `:has()`, calc, a transition in a rule, the box half,
  the `styleSheet`→`applyStyleSheet` rename of the name-keyed verb, the bare-name clean break and the
  Python bindings are all still to do; `select::notAnyOf` is a provisional name; the matcher is new
  pointer-walking code over the retained tree and wants a sanitizer run at the refinement pass.
  PYTHON (merged 5107d107): `compose.selector`, `compose.ElementSelector` (native method names, `| & ~`,
  `specificity()`), `compose.Specificity`, `compose.select` (`styleClass`, `role`, `any`, `is_`, `where`,
  `notAnyOf`), `compose.Rule` / `compose.rule`, `compose.StyleSheet` (`+`, iteration), and
  `Element.applyStyleSheet`; 24 cases incl. three that match end to end through a rendered sketch
  (package suite 670 OK); PARITY.md has the row (54841c32). Not bound: `Rule::inkVar` / `Rule::vars`
  (VarTable registers later in the assembly); selectors, rules and sheets are unhashable (no text
  round-trip). Sketchbook had to be rebuilt because it embeds `_sigil` statically.

## SESSION 2026-09-21 (d108eb71) — read before the older sections; where they disagree this wins
- RESHAPE links 4 and 5 are DONE and committed: **4c text renames** (b90a9825…3d7f77ba: contentFlowAround,
  maxTextLines, textOverflow, textOnPath, textThreadTo, textThreadBalance, textAttach, textVerticalAlign,
  textLineMargin, textWillChange, textAnnotation, textFirstBaseline, paragraphStyles, imageRegion,
  kit::textColumns; row/column physical with @trap) and **4d argument order** (55528ea7…dcb36254:
  `compose::Edges{top,right,bottom,left}`, per-side padding*/margin* verbs, padding/margin/inset in CSS
  order with 1/2/3/4 values; reviewed — the review caught four unmigrated `inset` calls in foreign-dirty
  sketches, repaired through HEAD blobs). Plates 28/28 byte-identical after every commit. **4e appear deleted** (a5c35cb2, 4cba3240, a55cd0c0: 87 sites → `opacity(animate(from(0).to(1), how))`;
  `SwatchStrip::appear` folded into `SwatchStrip::opacity` — flagged for the owner; plates 28/28). **4f typed leaves** (a9881072…2931f9f1, reviewed and repaired: `compose::Text` / `Image` /
  `Band` are their own node kinds converting to Element; `StructureVerbs` / `NodeVerbs` mixins and
  `detail::Declaring`; text-only verbs, imageRegion and band verbs LEFT Element; `bandAlignment(Formation)`;
  document kit prose factories return Text; Python `compose.Text/Image/Band` are SIBLING classes of Element,
  not subclasses — bindings must test nodes with `isNode`/`node` from sigilpython/compose/Convert.h, never
  `py::isinstance<Element>`; a Python base would be `detail::Declaring` bound as `compose.Node` — owner's call;
  plates 28/28). THE OWNER PAUSED THE CHAIN HERE (2026-09-21). NEXT IS LINK 8 (4g colour + ink-as-paint +
  PaintAnchor, reviewed): args `{from: 8, links: 9, model: "opus"}`. Lessons: a compose rename's blast radius
  includes doc-probe EXCLUDE entries in OTHER libraries' CMakeLists (`grep -rn 'Element::' --include=CMakeLists.txt src/`)
  — build weave_test too; 53 reference pages still hand-write `header:` front matter that is meant to be generated;
  ledger notes (PARITY.md ×2, FINDINGS.md still say `Element::fx` etc. → `Text::`) are in stage4-link7-result.json.
- The workflow script no longer runs a baseline agent; it seeds history from
  `reports/…/stage4-history-seed.json` (refresh it after every link; per-link results are
  `stage4-link4-result.json`, `stage4-link5-result.json`). LESSONS the links left: verify a migration with
  `4d/head_survey.py` against HEAD blobs, never a working-tree scan (foreign-dirty files hide sites); a
  sketch's drawn STRINGS are picture, only comments are prose; Sketchbook `--headless <dir>` sweeps by other
  agents can wipe scratchpad/plates — restore from the durable copy.
- ANOTHER HAND IS LIVE in the sketches (edits at 04:08 on 09-21): `fallout2_charsheet/Cards.cpp:177
  .padding(20, 28)` and `night_network.cpp:540 .padding(26, 24)` are uncommitted two-value calls whose
  intended order (now vertical, horizontal) only the owner can confirm.
- NEW DECISIONS (owner, 2026-09-21; in [[css-selectors-and-verbs-request]] last section and the
  decisions file): ink is a paint, textFill deleted, `PaintAnchor::OwnBox|DeclaringBox|CanvasBox` on ink
  AND fill, fill background-origin, native ch/pt + one CSS length parser + Python unit constructors;
  folded into the 4g and 4j briefs. Inherited-set widening is OPEN.
- SYPHON (8dc97cac, b0ae6aec, 66d7ad5c, f3c964c8, 0e9c0e1b): Sketchbook publishes the sketch's own canvas
  with its ground's alpha; publisher passes flipped:YES; our receivers turn frames back; sketches
  `alpha_ground`, `python_alpha_ground`. Sketch-pass follow-ups: a row for alpha_ground in
  sketches/README.md; guest_picture.cpp's stale "nothing is copied" comment.
- PYTHON README quick start (4bcf42c4); the owner's `sketches/spell_circle/` project is an editable
  install of apps/python/sigil (uv sync --reinstall-package sigil-sketch after binding changes).
- LEDGER NOTES owed to the ledger pass (PARITY.md lines to restate) are in the two link result files.
- STABILISATION CHECK 2026-09-21 ~05:30 at 3860d6ec: whole-tree `cmake --build … -k 0` exit 0 (after 3860d6ec fixed a
  stale `Element::live` probe exclusion in sigilweave/CMakeLists.txt that link 4 left); `ctest -j 6 -LE 'gpu|window'`
  100% of 4,152 passed, one skipped (WebRTC peer helper). GPU/window cases not run. A one-shot cron resumes at link 6.
- **4g DONE** 2026-09-22 (fa0b5e929…b8b62b154, reviewed+repaired): every colour in a Compose, sketch-kit, sketch-host,
  SigilDraw and material/skia paint signature is `material::Color`; the five material/skia/Color.h forwarders are gone;
  INK IS A PAINT with `PaintAnchor` on ink and fill and fill's origin enumeration (1ea19fe5c); `textFill` DELETED
  (87b2c77e9); plates 28/28. DEFERRED, owner-visible: the SigilWeave colour seam (weave::Type::color, kit::textStyle,
  GlyphDress — nine sites in four public headers; SigilWeaveStyle must link SigilMaterialColor) still takes SkColor4f,
  so Compose and ~200 sketch sites wrap `material::skia::toSkColor`; only after that can `type_caster<SkColor4f>` go.
  Worth its own short link before 4j. Resume notes: `reports/…/4g2-NOTES.md`. PARITY.md:614 should say
  `material::withAlpha` (not `material::skia::`).
- BUILD-TREE NOTE: deleting `build/vcpkg_installed/arm64-osx/debug` (disk cleanup, owner-approved) broke `find_package`
  at reconfigure because 62 `share/<pkg>/*Targets-debug.cmake` files still named it; the 4g agent MOVED them to the
  scratchpad, durable copy at `reports/…/vcpkg-debug-targets/` (same relative layout under vcpkg_installed/arm64-osx/share).
  Configure works; a Debug config never will until `vcpkg install` runs again. **4h DONE** (3cff3c90c…592ac2637: `geometry::path::Cap/Join` in path/Stroke.h with the
  toSk crossing in StrokeSkia.h; `lines::Cap`→`lines::Marker`; SkPaint.h left Lines.h and Decorations.h; Python
  `geometry.path.Cap/Join`; plates 28/28). Left: Draw's Pen::Style cap/join and weave::kit::outline still take
  SkPaint's (owner's call). **4i DONE** (b44427188…fdae14c18, reviewed+repaired: `detail::ComputedStyle` on the Instance, filled by the
  resolver, every §3.4 reader off the description; slot table reads StyledNode; per-slot consumer tests; a GPU
  determinism tier at scratchpad/plates/4i-gpu (durable copy pending); plates 28/28). **4j DONE** (826351ed0…0bfbd6c10, reviewed+repaired: `compose::Property` (66) + `PropertyMask` declared
  bits via `declare(Property)`; `inherit/initial/unset` on every property that has somewhere to resolve
  (`answersKeyword` names the 12 that do not); `weave::Keyword`/`KeywordTable<Field>` on Type and Block partials;
  ONE `resolveStyle(parent, node, out)`; `kInherited` built from `inheritsByDefault` — adding an inherited property
  is one line ONLY if ComputedStyle carries it; native `ch`/`pt`, `compose::parseDimension` shared by rule text and
  Python, `compose.em/rem/lh/ch/pt`; plates 28/28). NOT TAKEN: the custom-property table did NOT move down to
  SigilWeave — `VarValue` holds `compose::Dimension` (pct/pw/ph/auto) which weave::Length cannot; the real decision is
  WHERE `Dimension` LIVES (owner). OPEN HAZARD (C3): a verb writing a field through `NodeAccess::declarations()`
  instead of `declare(Property)` skips its bit silently — no build failure yet. No Property enumerator yet for
  filter, backdropFilter, cache, cacheScale, transition, hitTestable. **4k DONE** (612df1af9…88aefcb41, reviewed + repaired in two sittings: lanes watch the COMPUTED value —
  `retargetProperties` from the patch and from resolveCascade's keyword re-fold, `retargetInk` in the cascade pass,
  `Instance::inkTarget`; `Composer::render` runs a dirty cascade itself so ink and fill lanes start on one clock;
  plates did not move — a first-frame sweep cannot witness a trigger — so the baseline STANDS). OWNER DECISION OPEN
  (from the repair): a node that INHERITS a value under its own `transition()` — ink runs NO lane of its own and
  follows the ancestor's ramp; fill (and every slot property) DOES run its own lane toward the inherited target;
  CSS goes the fill way. Pick one rule; the two ComposeCascade/ComposeDeclarations cases then agree. DECIDED by the owner 2026-09-22 evening: OWN LANE (CSS's rule) for an inheriting node under its own
  transition — ink gains the lane; `Dimension` and the custom-property table STAY IN COMPOSE; the three
  leftovers (Weave colour seam → material::Color, Draw pen cap/join → geometry::path, Python band()) are all
  to be done — they are LINK 15, `4n-leftovers`, appended to the workflow (reviewed). **4l DONE** (68e80422f…743cb067d on Opus 5.5, reviewed + repaired: `:has()` with a per-node name summary
  and relative selectors `select::child/next/sibling` (type `compose::RelativeSelector`, only has() takes one);
  sheets compiled once and rules bucketed by subject compound; a Rule states a transition
  (`Instance::transitionInForce`); calc on Dimension (`Unit::Calc`, interned coefficient table, UNBOUNDED);
  `parseDimension` reads calc(); named runs and paragraphStyles matched as virtual children by class;
  `role(name, Type, Block)` replaces role(weave::Rule); weave::StyleSheet/Rule/Element::styleSheet DELETED,
  migration `4l_one_sheet.py` (durable under reports/…/4l/); name-only lookups became weave::TypeSheet
  (feed row styles, kit::tinted, console levels — the reviewer says this contradicts ONE SHEET: owner asked);
  plates 28/28). DECIDED 2026-09-22 21:40: the TypeSheet maps MOVE ONTO THE ONE SHEET in Stage 5 (rows carry their name
  as a class); `:empty` follows CSS (folded into link 15's brief); the provisional names STAY. DECIDED 22:10: the calc table is KEPT AND COUNTED, Chromium's Length design (verified from the source,
  copies under reports/…/blink-*.h/.cc): Dimension stays 8 bytes with copy/destructor touching the table only
  for Calc; entries die at count zero; equality by value. Item (6) of link 15's brief. **4m DONE** (24d6c60f6…98986256d on Opus 5.5, reviewed + repaired: `compose::Rule` derives from
  `detail::Declaring` and inherits the element's verb mixins — a rule states the box, the text properties a
  Text reads, font/ink, and what it cannot carry is `= delete`; `RuleLayer` on the Instance, memoized while the
  matched rules are the same (`Instance::ruleLayerSource`); C1 pinned (a sheet on the root moves a pruned
  card's padding); the CSS longhands fontFamily/fontSize/fontWeight/fontStyle/letterSpacing → font lane and
  lineHeight/textAlign/textIndent/writingMode/hyphens → block lane; `FontVerbs` mixin (core/verbs/Font.h);
  `span(where, SpanDeclarations)` replaces spanStyle/spanPaint (`compose::Declarations` stays RESERVED for
  the shared block); `weave::Type::baselineShift`; a rule's box-relative paint lives in `RuleLayer::material`;
  read the fill in force through `fillSlotOf(inst)`; plates 28/28). OPEN for the owner: the longhands' value
  spaces (fontFamily takes a Skia face, fontStyle a slant float, textIndent px). Stage 6 leftovers: PaintContent.cpp
  ~1110 lines, python README 1473. Link 14 closed 23:30 with the 5-hour window at 85%: stabilisation
  (stabilise5-*.log) running; link 15 scheduled by cron for 05:06 Wed, the 07:28 guard stops it before 08:30. then 15 `{from: 15, links: 16, …}` (six items: inheriting ink lane, Weave colour seam, Draw cap/join,
  Python band(), :empty per CSS, counted calc table); **4n DONE** 2026-09-23 01:40 (ca0dc116…199acb433 on Opus 5.5, reviewed + repaired: an inheriting node under
  its own transition eases its ink on a lane of its own — `Instance::inkTarget` unramped, `parentInkTarget` passed
  down; `:empty` per CSS with `Instance::virtualRunChild`; the calc table COUNTED (Dimension copy/move/destructor
  touch it only for Calc, free-list reuse, equality by terms; Python Dimension.unit/.value read-only); the Weave
  colour seam on `material::Color` (SigilWeaveStyle links SigilMaterialColor; 153 files' toSkColor wraps gone, script
  `4n_colour_seam.py`); Draw's Pen cap/join and weave::kit::outline on geometry::path; band() was ALREADY bound
  (d559efcc6). `type_caster<SkColor4f>` STAYS: Motion (ColorOutput, Transitioned/Animatable<SkColor4f>) and the Skia
  gradient bindings still cast through it — goes when Motion's colour moves. FINDINGS.md: the ink entry deleted; a new
  entry (three reference examples don't compile, nothing builds them). Plates 28/28.) **4o DONE** 02:20 (11fcae8fd, d1591bc70, 5ab09332a, 3b00feeb6: `Element::paragraph(weave::ParagraphBlock)`,
  `Rule::paragraph`, `ParagraphField`, `Property::Paragraph`, files renamed layout/ParagraphBlock.*; `Text::textFx` and
  namespace `compose::textFx` (~700 sites), Python module `sigil.compose.textFx`; plates 28/28, 1561 ctest, 699 Python).
  LEFT for the owner: the sketch kit's Heading `fx` prop (two foreign-dirty sketches); internal storage words
  CascadeData::block etc. LEDGER rows to restate are in stage4-link16-result.json. **4p DONE** 03:13 (c54d3602a, 8214a7070, 460456085 + repair 8788538e5, reviewed: `ink(paint, anchor,
  std::optional<weave::Unit> unit)` on every FontVerbs holder incl. Rule and SpanDeclarations — the paint restarts
  per Glyph/Cluster/Word/Line/Sentence under OwnBox; an ABSENT unit = the passage (owner may rename);
  Unit::Selection reads as the passage, and a unit under DeclaringBox/CanvasBox now WARNS; weave grew a per-glyph
  `drawBatched(GlyphStyles)`; `detail::TextInk` replaces the PaintStyle* override on every text draw
  (core/TextInk.cpp, typography/TextInkUnits.cpp); PaintContent.cpp back under 1000 lines; sketch `ink_units`
  (COVERAGE.md paint row); ComposeInkUnits 9 cases; plates 28/28; Python `unit=` keyword). Left: no dressed-painter
  (textFx/textOnPath) unit test; a turned run in a column draws in its first glyph's style; span units are
  recognised by shader-pointer identity (fragile, pinned by a test). STABILISATION 03:16 at 8788538e5 GREEN: build exit 0 (incremental), ctest 100% of 4,302 (94 s), plates
  identical. **4q DONE** 06:01 (73683a53f, 8ca4d7595, be4a3b984, 44e6577cf + repairs cd30e22f4, bbfbc369f; reviewed):
  `textWrap(Auto|Balance|Stable|Pretty)` and `textJustify(Auto|InterWord|InterCharacter|None)` on every node and
  Rule (core/LineSetting.h); SigilWeave GREW inter-character justification (`JustificationMethod`,
  `JustificationOptions::method` + cap, `GlyphFit::clusterSpacing`, `ParagraphBlock::justificationMethod`); a
  pre-existing balancing-breaker defect fixed on the way (73683a53f); sketch `text_wrap`; plates 28/28. LEFT: the
  optimizing breaker does not weigh inter-character stretch; inter-character not in columns/on paths/with tabs;
  FINDINGS.md gained the last-line-fields entry. ══ THE RESHAPE IS COMPLETE (links 4a–4q, 18 links) ══
  CLOSING STABILISATION 06:30 at 4d94f8180: build exit 0; 100% tests passed out of 4315; plates identical. NOTHING LAUNCHES until the owner answers the morning batch.
  16 = `4o-paragraph-rename` `{from: 16, links: 17, …}`
  (DECIDED 2026-09-22 night: block → paragraph, weave::Block → weave::ParagraphBlock; unreviewed rename family);
  then 17 = `4p-unit-anchor` `{from: 17, links: 18, …}` (DECIDED 2026-09-22 23:55: ink/span take a weave::Unit so a
  paint restarts per glyph/word/line; reviewed); the Blink studies may run beside 16 and 17 (read-only); then 18 = `4q-wrap-and-justify`
  `{from: 18, links: 19, …}` (DECIDED 2026-09-23 00:00: textWrap and textJustify longhands; reviewed). Link 16 now
  carries TWO families: block→paragraph and fx→textFx (verb AND namespace compose::textFx; TextFx.h stays).
- CLOSING CHECK Tue 2026-09-22 ~09:30 at 2e2afe355 (after link 12 was stopped): whole-tree build exit 0; `ctest -j 6
  -LE 'gpu|window'` 100% of 4,226 passed (python_ checks included); 28-plate sample byte-identical to the baseline.
  Tree clean apart from the owner's sketch edits and mise.toml. NOTHING RUNNING.
- CLOSING CHECK 2026-09-21 ~10:00 after link 7: whole tree builds; ctest 4,152/4,154 — the two failures
  (`python_typing`, `python_declaration_surface`) were a link-7 regression in the GENERATED DECLARATIONS
  (registerNode wrote every node's refinements under the Element path, so Element's verbs answered `Band`
  and the leaves had none; and no slot accepted a leaf). Repaired e9d85040, b64682ac, 22f57d19, e6bc3b62:
  `NodeLike = Element | Text | Image | Band` in typing/_types.pyi, an engine pass widening every compose
  Element PARAMETER to it, `_kit.py` children reading fixed at runtime; `ctest -R '^python_'` 5/5, unit suite
  672 OK. LESSON: a link that touches bindings must run `ctest -R '^python_'`, not only the unittest suite —
  add that to RULES before launching link 8. OWNER DECISIONS OPEN: `compose.Band` has no Python factory
  (bind `band()` in Derive.cpp or drop the class); whether authors can import `NodeLike`; a bound
  `compose.Node` base. PARITY.md line 129 stale (connector and rail ARE bound; band is not).
- RULE: [[five-hour-window-rule]] — stop launching at 80% of the 5-hour window, stabilise, resume after reset.

## HALF DONE — look here first
Nothing is half-written as of 2026-09-20 20:30: the only uncommitted files in the checkout are the
other hand's (`foreign-dirty-paths.txt`). State of the three threads:
- RESHAPE: stopped cleanly after link 3. NEXT IS LINK 4 (4c text renames — its brief in the script
  also carries the `textColumns` decision and the @trap for physical row/column), then 5 (4d argument
  order through `Edges`), 6 … 14. Link 13 (selectors) now includes the whole of-type family,
  `nth-child(… of S)` and `:has()`; link 14 no longer includes HTML-shaped paragraphs.
- PYTHON: foundation complete; Compose `feed`, `masks`, `derive`, `instancing` integrated and green
  (one `feed` case skips itself until `motion/schedule` binds `Spread`). NOTE from the integrator: the
  public package modules `apps/python/sigil/sigil/**.py` are written by a plain `typing/generate.py`
  run and ARE committed (unlike the .pyi declarations, which are build products) — a new raw module
  needs that run and its commit, or every test reading the public spelling fails with AttributeError.
  Next in the user's order: Compose's other four bind-now packages (`measure-and-sheets`,
  `pattern-and-layout-schemes`, `text-fx`, `texture-scene`), then Weave, Motion, IO, Data, Image, Video.
- LEDGERS: `FINDINGS.md` holds eight entries (above). `PARITY.md` is committed and truthful about
  names but does NOT yet credit what landed after the ledgers pass (the foundation splits, the four
  Compose packages, the renamed verbs in its Composition rows); it is slated to become generated.
- STABILISATION CHECK (2026-09-20 20:50, by hand through the build slot, at 88fe8b58): whole-tree
  `cmake --build build --config Release -- -k 0` exit 0; `ctest -j 6 -LE 'gpu|window'`: 100% of 4,114
  passed, one skipped (the WebRTC peer helper). GPU- and window-labelled cases were not run.
- USAGE when the pass stopped: weekly all-models ~93% after the selectors core (90% before it), weekly Fable ~76%.

## COMMAND-SURFACE AUDIT (owner 2026-09-22 23:58: "so many obscure flags and controls for so many different
outputs … if we need separate scripts and tools, that's a smell") — runs tonight, read-only
OWNER'S SHARPER DIAGNOSIS (00:05): the flags are symptoms of MISSING TESTING TOOLS AND UTILITIES and of no
good way to INTERFACE WITH or DEBUG a running app — a much more involved design pass, later, the owner's.
The audit is that pass's input: for every flag, what it stands in for (a test utility, a debug interface, a
scriptable seam) and the honest tool; the grammar only for the residue.
AUDIT DONE 2026-09-23 00:25 → `reports/…/command-surface-audit.md`: ~150 flags/verbs/tasks over eight surfaces;
Sketchbook has 44 flags of which 25 stand in for something missing (8 proof/ledger, 4 test entry, 4 debug, 7 app
housekeeping, 2 dead: --timing-json, --capture-at); sigil.py 10 verbs/56 flags (plates is a test suite outside
ctest); mise 18 tasks (8 pure aliases); Seer 13 flags (Receiver folded into Seer but two READMEs still name it);
Python CLI render/open re-spell --frame; six ctest drivers scrape Sketchbook's stdout; 8 env vars act as hidden
controls. Proposed grammar: Sketchbook [SELECTION] [VIEW] [SINK] + STATE, no MEASURE word (bench arms + a window
harness); duplicates listed; migration steps 0–4 ready now (drift fixes, dead flags, compare and registry as
values, a state root), 5+ wait for the owner's design pass (the live inspector/control channel is step 12).
OWNER 2026-09-23 00:35: "this sounds like the direction we should head … study how Chrome does it … your
recommendations sound good" → DIRECTION APPROVED (the five tools: session harness, window harness, live
inspector + control channel, state root, wire scripting; a tiny residual grammar); STEPS 0–4 APPROVED — workflow
`workflows/surface-steps-0-4.js` written (Opus 5.5, work → review → repair), to launch when the build slot is
quiet (tomorrow evening, after the reshape links); a FIFTH BLINK STUDY commissioned: `chrome-devtools-and-harnesses`
(CDP defined once in protocol.pdl and generated; headless shell's handful of switches; Puppeteer/WebDriver BiDi as
the scripted seam; web tests vs browser tests; --user-data-dir; virtual time) which must RECOMMEND an answer to each
of the audit's ten decisions with its Chromium precedent — the owner decides after reading it. Steps 5–12 (the
harnesses, the inspector) are the owner's design pass, informed by that study.
`workflows/surface-audit.js`: inventory every flag/verb/task/tool (Sketchbook, sigil.py, mise, Seer/Receiver, the
Python CLI, the product apps), mark duplicates and proof-only flags, propose ONE grammar (selection / view /
sink / measure) with every current invocation rewritten and a stepwise migration → report
`reports/…/command-surface-audit.md`; the owner picks the grammar, then a consolidation pass. STANDING
CONSEQUENCE: agents add NO new command-line flags for proofs — proofs go in test cases and the per-library
bench binaries (the zoom fix was amended to this). The agent scaffolding (build slot, syntax checker, migration
engine) stays outside the repository and is not product surface.

## SKETCHBOOK ZOOM FIX (owner 2026-09-22 23:50; runs tonight beside link 15)
Zoom/scroll lag in every unbaked sketch (penrose_paving): PanZoomCanvas scales the canvas ITEM (≤16×) and
SketchbookView sizes the render target from the item, so a settled 4× zoom renders the whole sketch into a
texture 16× the pane every frame; >~5× exceeds Metal's texture limit. FIX (decided): pane-sized target always,
zoom+pan as a view transform in drawSketch with a clip, PanZoomCanvas exposes zoom/pan instead of resizing,
deferred resize goes, pointer mapping follows, a test case + a sketch_bench arm as the headless proof (penrose at 1/2/4×), NO new flag. DONE 2026-09-23 ~01:10 (d15ca4f8f, 02f9ae1e9, 9195f5b19, dcbcbc1c0; reviewed + repaired): the canvas item
fills the pane (`PanZoomCanvas.contentFillsViewport`, `canvasOffset`), the texture is always the pane, zoom and
pan are a view (`CanvasView.h`: `placeCanvas` / `drawPane`), the 180 ms settle and the 4× ceiling are gone; the
repair holds the drawn scale still during a gesture and stops the zoom where draw::Graphics's buffers fit.
BENCH (sketch_bench PaneFrame, penrose on a 1600×1200 raster pane): zoom 4 went from ~5.3 s to ~0.33 s a frame,
flat across zooms; a pan costs ~5% over still. Proofs: SketchbookPane.* cases, two qt_controls QML cases, 280/280
sketch ctest, plates 28/28. OWNER CHECKS IN THE WINDOW: hover/press over and off the canvas; set-sketch orbit,
wheel distance, ctrl-wheel zoom; the held frame during a wheel spin turning sharp ~150 ms after; the dark canvas box
while waiting/compiling; the dot lattice and shadow around the canvas. Result json: `reports/…/zoom-fix-result.json`. Window check is the owner's, in the morning.

## AFTER LINK 15 — THE BLINK STUDIES (decided 2026-09-22, see [[blink-studies-2026-09-22]])
Run `workflows/blink-studies.js` (four parallel read-only Opus 5.5 agents; no build slot), then ASK the owner
which of the four to adopt and where each sits relative to Stage 5. Their reports are the input to Stage 5's
plan: the property table generator and the grouped style likely come BEFORE the kit fold.

## THE FIVE STUDIES ARE IN (2026-09-23 02:40) — reports `reports/…/blink-*.md`, summaries in `blink-studies-result.json`
All five place their adoption AFTER the merge / at the head of Stage 5, which fits the bounded scope:
- PROPERTY TABLE (3 links): a TOML beside the kernel + a plain-Python generator writing COMMITTED files with a
  --check ctest case (build-tree outputs would break the doc probes' GLOB). Link A generates Property.h and the
  four tables; LINK B IS THE ONE THAT MATTERS — a generated `detail::DeclaredFields` whose only writers set the
  bit, plus a named `defaults()` no-bit door (three sites need it), so a forgotten bit is a COMPILE ERROR (closes
  C3); link C generates the 28 one-line verbs + Python rows + MDN-style formal definitions. Start after 4p/4q.
  If only one piece: link B by hand. → candidate PRE-MERGE (Compose-internal, closes the standing hazard).
- GROUPED STYLE + RARE DATA (4–5 links): share the INHERITED half only (`detail::InheritedStyle`, a node stating
  nothing takes its parent's pointer); do NOT group the non-inherited ComputedStyle (rebuilt every frame); NO
  keyed rare-data vector on ElementNode (a value, copied+compared) — instead Box<T> becomes a counted shared COW
  cell (8-byte handle kept; one sanitizer run) and CascadeData (2,528 B, allocated by styleClass) gets subgroups.
  Answer to the owner's identity question: the Instance IS the identity; a keyed store there only when a consumer
  needs it. Calc table stays global and counted. → Stage 5 head.
- INVALIDATION SETS (4 links): FIRST a compose_bench arm (5,000-node tree, class toggle) + an oracle switch; the
  dirty-bit walk (Step A) only if the bench says so, and AFTER Stage 5 (which puts many more nodes under sheets);
  per-sheet tables and stable :has() bits later. → after Stage 5, measured first.
- PACKED CASCADE PRIORITY (4–5 links): Step A = one uint64 `detail::CascadePriority` replacing the three-field fold,
  byte-identical, at the HEAD of Stage 5 (Theme becomes a root sheet, kit sheets out-weigh authors' rules); Step B
  (one CascadeMap, ink split into InkColour/InkPaint keys) only if role defaults must carry box properties; Step C
  @layer/!important when decided. → Stage 5 head.
- CHROME DEVTOOLS + HARNESSES (9–11 links): ONE protocol defined as a FlatBuffers .fbs (rpc_service blocks as
  domains, /// docs, attributes for experimental) — not a pdl; a `sigil_protocol` generator (sibling of
  sigil_schema_values) writes per-domain Agent/Events interfaces, a typed C++ client, a committed Python client,
  one reference page per domain; a SigilProtocol library: `Endpoint` = one data::Connection on loopback ws://,
  port 0 written to <state>/protocol-address (Chrome's DevToolsActivePort), `InProcess` for tests; each agent
  lives in the library owning its domain, hosts only mount (library entrances, not host verbs). Domains → the
  five tools: registry/session/clock (harness), window, tree/style/paint/overlay/caches (inspector, a new
  SigilComposeInspect), wire/publication. Its answers to the audit's ten decisions are in the report. → the
  owner's design pass, after the merge.
MORNING BATCH TO ASK: (1) pre-merge adoption: property-table link B (and A?) yes/no; (2) the Compose names;
(3) longhand value spaces; (4) verb regrouping; (5) NodeLike/compose.Node; (6) DONE — see [[tooling-and-blink-decisions-2026-09-23]]; (7) zoom fix window check; (8) Heading `fx` prop.

## SKETCHBOOK CONSOLIDATION PLAN (owner 2026-09-23 09:20; read-only; launched 09:25)
`workflows/sketchbook-layout-plan.js` → `reports/…/sketchbook-layout-plan.md`: every file under src/sketch (outside
sketches/) with its destination — stays in book (window, browser, main) / moves to a tier (core, canvas, live, set,
testing, python) / becomes a protocol domain's agent / deleted (replaced by a Harness case, bench arm, protocol
script or Seer panel) — plate/ and scry/ likely dissolve; the order tied to the protocol links P0–P10 and audit
steps; what can move BEFORE the protocol (pure library moves, plates byte-identical). PLAN DONE 10:00, ALL ELEVEN DECISIONS ANSWERED (see [[tooling-and-blink-decisions-2026-09-23]]): tiers core /
runtime/2d / runtime/3d / host / testing / python; scry→SigilScry; pipelines→SigilSkia+Material; one test binary;
book split into SketchbookWindow + main; Inspector stays (readout shared); Compare split; Moment UNIFIED now;
names kept. Execution rides the protocol links AFTER the merge. PRINCIPLE (owner 09:15): every Sigil library gets its own `<lib>::testing`
header (values in, images out, baselines as ctest cases); weave_demo → weave_test plate cases; WeaveGallery stays;
libraries never learn of the protocol — hosts mirror the values as domains.

## 2026-09-24 — THE MANDATE AND THE NEXT CAMPAIGN (read [[sketch-battle-test-mandate-2026-09-24]] FIRST)
Checkout on `main` at cf4ec8584 (+3 study commits from the other session); Codex holds ~149 uncommitted files
(list in reports/…/foreign-dirty-paths.txt); weekly rolled to 2%. ORDER: (1) `workflows/surface-steps-0-4.js`
(rules adapted: own before-baseline, no generate/parity writes) ∥ `workflows/protocol.js` link 0 (P0); then
protocol.js links 1 (P1), 2 (P2, needs audit step 4's --state and step 3's registry()), 3 (weave-testing) — args
`{from: N, links: 1, model: "claude-opus-5-5", effort: "high"}`; (2) THE ALL-SKETCH PASS as a battle-test loop
(plan it as a brief first, seeded by reports/2026-09-24-study-cleanup/BRIEF.md and the mandate); Stage 5 and the
regrouping pulled in as sketches demand. Zoom performance (FINDINGS) beside P0. LAUNCHED 2026-09-24 02:25: protocol.js link 0 (P0, run wf_5f673a6d-e46)
and surface-steps-0-4.js (relaunched after a backtick broke its template literal — never put a bare backtick inside
a workflow brief); 07:28 guard cron 5aee52b9 stops anything still running (weekday rule).
**AUDIT STEPS 0–4 DONE** 2026-09-24 03:20 (af7ebc314…7bd12b5f5, 2eb046d75 + repairs 5810bf904, 83eace4c2, b649f3225,
4d7eab647; reviewed): drift fixed; --timing-json gone, --capture-at folded into --at; `compare()` returns a
Comparison of rows (Python sigil.sketch.compare; `sigil.py plates compare A B`); `registryRows()` / `catalog()` as
values in C++ and Python (--list/--catalog print through them; catalog_rows.py gone); ONE state root `--state DIR`
(builds/thumbnails/pipelines/settings under it; --thumbnails-dir and three env vars gone; fixture
test/support/StateRoot.h). Plates: before == end 28/28 (16 differ from the OLD baseline because of Codex's sketch
and kit pass — the baseline is STALE; re-render it before any byte-identical claim). LEFT: python_typing red at
python_live_signals.py:247 (Codex: a return inside `with kit.provide`), mise.toml and SKILL.md patches proposed
under scratchpad/surface/ (not valid git patches — redo by hand: mise `sketch` via tree.sketchbook(), `plates` builds
sigil_python; skill: --thumbnails-dir→--state, plates compare, sweep --at). A small agent is doing these three.
P0 (protocol) still running (wf_5f673a6d-e46). NEXT after P0: protocol.js from 1 (P1), then 2 (P2), then 3
(weave-testing); then the all-sketch battle-test loop (brief first). Codex's files COMMITTED (see the mandate memory).
CONTEXT NOTE: this session's context was at 92% here; if it compacts, everything needed is in this file, the mandate
memory, tooling-and-blink-decisions, and the scratchpad workflows (durable copies under reports/…/workflows/).

## SCOPE BOUND TO COMPOSE — THE ROAD TO MAIN (owner, 2026-09-23 01:50)
"Bound things to just Compose and work our way towards merging to main once everything's been answered."
THE MERGE GATE, in order:
1. Finish the reshape: links 16, 17, 18 — DONE 2026-09-23 06:01. PLUS link 19 = `4r-declare-door` (decided
   06:50, the property-table study's link B, reviewed): `{from: 19, links: 20, model: "claude-opus-5-5", effort: "high"}`
   — and link 20 = `4s-longhand-value-spaces` (decided 07:00: fontFamily by name, FontStyle enum, textIndent as a
   Dimension, Heading.fx → textFx): `{from: 20, links: 21, …}`. and link 21 = `4t-paint-box` (decided 07:30: PaintAnchor + BackgroundOrigin + the unit argument → ONE optional
   `PaintBox {Element, Padding, Content, Subtree, Canvas, Glyph, Cluster, Word, Line, Sentence}`; reviewed):
   `{from: 21, links: 22, …}`. **4r DONE** 13:40 (2fed51bc6, a3f973913 + repair 13f2bc307, reviewed): `detail::DeclaredFields`
   (core/DeclaredFields.h) holds the 49 computed-style-carried fields PRIVATELY with one bit-setting writer per
   property; the 17 node-kept properties have bit-setting writers on ElementNode; NodeAccess::declare / markDeclared
   / markKeyword GONE; the no-bit `defaults()` door now takes a KEY a verb cannot make (the repair); 98 reads moved
   by a libclang script; ComposeInternal.h split (PropertyBlocks.h, HeapBox.h); node cap 856→864; C3 pinned by
   concepts + three 66-property walks; plates 28/28. LEFT: the 17 node-kept properties' storage is still public
   (link A's table rows); font(partial) with a colour writes the ink lane under the Font bit only (owner asked).
   Weekly at 82% after it. **4s DONE** 14:45 (f1763617e, 6ff598a0a, 329c6fcd0, reviewed): `FontContext::familyTypeface`;
   `fontFamily(std::string)` (the face overload gone; unknown family warns once, keeps the inherited face);
   `FontStyle{Normal, Italic, oblique(deg)}` + bare number, CSS sign, italic face → ital axis → oblique 14 fallback;
   `textIndent(Dimension)` (% of each passage's measure); kit `Line::textFx`; Cascade.cpp split
   (CascadeDiagnostics.cpp); plates 28/28; weekly 84%. HEAD's two `.fx = Track` sites fixed by script
   (commit_transformed); the OWNER'S WORKING COPIES of vertigo_titles.cpp:697 and shipping_forecast.cpp:910 still
   were changed to `.textFx =` with the owner's permission (14:50; both syntax-check). **4t DONE** 16:05 (d01c28899, db5e114b8 + repair 619df4e27, reviewed): ONE `compose::PaintBox {Element,
   Padding, Content, Subtree, Canvas, Glyph, Cluster, Word, Line, Sentence}` on ink/fill/SpanStyle/Rule
   (PaintAnchor.h deleted; the fill's box is part of Property::Fill; Property::BackgroundOrigin gone); `SpanStyle`
   (Python keyword style=); font({.color}) declares Ink; three once-per-process warnings; a rule's text unit landing
   on a box is dropped as the verb drops it; plates 28/28; weekly 85%. LEFT for the visual pass: the sketch
   `paint_anchors` (stem, struct, drawn captions 'OWN BOX'/'DECLARING BOX') keeps the old words.
   ══ ALL PRE-MERGE COMPOSE LINKS DONE (19, 20, 21). ══ NEXT: the ledger link `workflows/ledgers.js` (PARITY
   generated + drift check + `generate` CMake target calling Python generators + weave PARITY compile-checked +
   derivation map; reviewed) — DONE 17:40 (92f68bf34, 82de83ed0, f0e1497bc, c1d7aa7b5 + repairs 0d3732169, 5b4e386e8, 89ef7dd0a,
   9a0898d3b; reviewed): `typing/parity.py` writes PARITY.md from the extension + four TOML ledgers beside it
   (requirements/sketches/studies/coverage; prose blocks between markers), `--check` = ctest python_parity_drift
   (a check that cannot judge says SKIPPED, never passes silently); the `generate` CMake target (sigil_python →
   generate.py → parity.py); weave PARITY.md compile-checked incl. its From-compose column; scripts/README.md
   derivation map (claims what holds, lists the exceptions: FlatBuffers Python modules have no check yet);
   `sigil.py check` runs every *_drift case; Status 44/223 sketches bound; plates 28/28; weekly 88%. OWNER'S
   REFINEMENT PASS: spot-check the surfaces that FLIPPED to bound (Composer standalone, setView/profile,
   Ticker.timeline, sketch.Guest, requireCached, mask with compose.by, keyedShape, connect operators, instancing,
   feed rings, weave.defaultFace/reshapes/unicode/features) — a surface counts as bound when its Python names
   resolve; the unbound surfaces' Python spellings are the agent's guesses at future names. Sketch follow-ups DONE 17:55
   (b79c14067, 8f58eab99, 95b3607a3): captions restated (bullets_dropcap 'contentFlowAround'; coverage_boundary
   'layerStyle' / 'decorationOutline'), paint_anchors → paint_boxes (stem, struct, captions, COVERAGE.md, ledger),
   the alpha_ground README row (+ readme_sketch_stems exemption for a ctest-case name), guest_picture's comment;
   the owner's working copies got the same lines; the 28-plate baseline REBASED for bullets_dropcap and
   coverage_boundary (caption text only) and refreshed in the durable copy; paint_boxes' plate kept beside it.
   PARITY regenerated for the rename (ecb7a707e). OWNER'S PLATE LEDGER (sigil.py plates --rebase): bullets_dropcap,
   coverage_boundary (captions), add paint_boxes, drop paint_anchors; the 4i-gpu device tier not rebased.
   ══ MERGE GATE CLOSED 2026-09-23 18:00 at ecb7a707e: whole-tree build exit 0; ctest 100% of 4,355 (drift checks
   included); plates identical against the refreshed baseline; THE OWNER'S OWN EDITS COMMITTED 18:20 at their request ("consider my changes as part of the merge"): 98
   sketches, CLAUDE.md, mise.toml, .claude/skills/sketchbook — four commits; the spell_circle project stays UNTRACKED
   (owner: leave it out) and its captures/ too. The foreign-dirty list is now EMPTY: agents edit sketches normally
   from here. MERGED 2026-09-23 18:30 at the owner's word: main fast-forwarded to fef85f7a0 (no checkout switch:
   `git push . HEAD:main`) and BOTH main and codex/python-ui-refinement PUSHED to origin (4c54249f6..fef85f7a0). The
   owner's refinement-pass items (gpu/window ctest, plate ledger rebases, window lane, sanitizers, check_wheel,
   docs, bound-surface spot-check) were NOT run before the merge — still owed, now against main. NOTHING RUNNING, NOTHING
   SCHEDULED. THE TREE IS THE OWNER'S: the refinement pass (sigil.py check, full ctest incl. gpu/window labels,
   sigil.py plates --rebase for bullets_dropcap / coverage_boundary / paint_boxes (drop paint_anchors) and the
   other recorded rebases, the window lane, a sanitizer run over the selector matcher and the counted calc table,
   check_wheel, one docs build, the spot-check of surfaces that flipped to bound), then fast-forward main and push.
   Weekly all-models at ~90% (ceiling 95% this week); the reset is Sat 2026-09-26 ~17:00 local. AFTER THE MERGE:
   the harness first (audit steps 0–4, P0–P2, weave::testing) WITH, beside its first link, the ZOOM PERFORMANCE
   item (owner 2026-09-23 18:10: axis_ripple degrades with zoom; rapid zoom spikes on each settle — FINDINGS entry
   committed; measure first with two sketch_bench arms, then fix: held rung during gestures, varied glyphs as paths
   at large sizes, an honest atlas size); then Stage 5 and the rest; the sketch pass is set
   aside until the owner raises it. ══ STABILISATION after 4t GREEN 16:20 (build 0, 100% tests, plates identical); then the sketch follow-ups `workflows/sketch-followups.js` (owner 16:25: an agent restates the three drawn captions — bullets_dropcap, coverage_boundary, paint_anchors→paint_boxes — and rebases their plates; the alpha_ground README row and the guest_picture comment, with permission to touch those owner files for those edits only); then stabilise;
   then the owner's refinement pass; then fast-forward main.
   OWNER 12:40 Wed: "let's start" — link 19 LAUNCHED 12:42 with weekly all-models at 80%. OWNER 12:50: the weekly stop is 95% THIS WEEK (not 90%): after 19, launch 20 while weekly < ~88%
   (so it lands under 95%), then 21 if room remains; whatever does not fit waits for the weekly reset
   (Sat 2026-09-26 ~17:00 local). One reviewed link costs ~7% of the week. Pre-merge queue: 19 declare door → 20 longhand value
   spaces → 21 PaintBox + SpanStyle → generated PARITY → the Compose-caused sketch follow-ups → stabilise →
   the owner's refinement pass → fast-forward main. Then step 2 below is answered in full.
2. ANSWERED 2026-09-23 07:00 (names final; longhands pre-merge as link 20; regrouping = first Compose link of
   Stage 5; compose.Node + NodeLike in the Compose Python increment; Blink: declare door pre-merge, rest at Stage 5).
   The list as it was asked: the provisional names (PaintAnchor, DeclaringBox,
   CanvasBox, notAnyOf, select::child/next/sibling, SpanDeclarations, the unit-anchor default); the longhand value
   spaces (fontFamily by name, fontStyle enum, textIndent as a length); the verb regrouping (text-style verbs
   inherited on every node, Image folded into its factory, Band); NodeLike importable / a compose.Node base; which
   Blink adoptions, if any, land BEFORE the merge (the property table generator closes C3; the grouped style changes
   storage) — the rest after. The `:empty`, ink-lane and calc decisions are done.
3. Ledgers truthful: apps/python/sigil/PARITY.md and src/sigilweave/PARITY.md (every stale row the link results
   list: Element::fx → Text::textFx, spanStyle/spanPaint → span, block → paragraph, connector/rail, withAlpha…),
   FINDINGS.md (the reference-examples entry fixed or kept), the sketches README row for alpha_ground.
4. The Compose-caused sketch follow-ups: the drawn captions (bullets_dropcap `flowAround`, coverage_boundary
   `boundary`/`style`) restated with their two plates rebased; guest_picture.cpp's stale comment; the two
   two-value padding calls in the owner's uncommitted sketches confirmed.
5. Stabilise, then THE OWNER'S REFINEMENT PASS (sigil.py check, full ctest incl. gpu/window, plate tiers with the
   recorded rebases, window lane, sanitizers over the selector matcher and the counted calc table, check_wheel,
   docs), then fast-forward main and push (main is the owner's; never rewrite the shared branch).
AFTER THE MERGE, THE HARNESS COMES FIRST (owner 2026-09-23 13:10): before any other post-merge work — audit
steps 0–4 (`workflows/surface-steps-0-4.js`), then the protocol's P0–P2 (definition + generator with the seam
self-checks, SigilProtocol runtime with host.describe(), the session/clock/registry agents, sketch::testing::Harness,
InProcess bound into _sigil), then `weave::testing` as the pattern for every library's testing header. Only then:
Stage 5 (kit fold, with the Blink adoptions at its head), the verb regrouping, the Sketchbook consolidation
(riding P3–P10), Stage 6, the Python increments, the leftovers — each proven on the harness.
(The zoom fix and the Syphon fix are already on the branch and stay.)

## REMAINING, in the user's order of priority
1. **The Compose / CSS reshape** (Stage 4, serial; ~1–1.5M tokens a link with review): links 1–14
   above. Decisions are final in [[css-selectors-and-verbs-request]]; the latest: NO HTML-shaped
   paragraphs / inlineBox / display:inline (an element in a line stays a rich-text slot);
   `row`/`column`/`flexDirection` stay CSS's words and PHYSICAL with a @trap; text columns become
   `textColumns`; `appear` is deleted with NO startingStyle; `ink`, `hitTestable`, `background`,
   `overlay`, `foreground` keep their names; CSS argument order through `Edges` for the 363
   order-sensitive sites only. Proof per link: build, suites, the 28-plate compare (only 4k may move
   plates). Python follows native in the same commits.
   SELECTORS (link 13, 4l): on 2026-09-20 the user asked whether they would land and, offered the
   choice, KEPT THE PLANNED ORDER (engine and renames first; selectors after computed style and
   declarations). Worth knowing for a future pass: phase 1 of selectors (CSS-text selectors, the
   combinators, structural pseudo-classes, specificity, set algebra, `+` on sheets, `applyStyleSheet`,
   rules stating font / block / ink / custom properties) needs only the cascade pass that exists
   today, so it CAN be pulled forward as one reviewed link if the user asks for it sooner.
   ONE STYLESHEET (decided 2026-09-20 night): link 13 also RETIRES `weave::StyleSheet` / `weave::Rule` /
   `Element::styleSheet` — `compose::StyleSheet` is the only sheet; Weave keeps `TypeSheet`, which Compose
   fills from the one sheet (a named rich-text run matches as a virtual child of its text leaf with the
   run's style name as its class). Details in [[css-selectors-and-verbs-request]], last section.
2. **Stage 5, the kit fold** (after 4j and 4l): `sketch::kit` folds into `compose::kit`; Theme becomes a
   StyleSheet plus custom properties, `Provide` becomes `applyStyleSheet`; the nine twin nouns; the
   enumerated sugar; `Kit.h` shelves; `formatted` → SigilMeasure, `document::` → compose/core.
3. **Stage 6**: Compose and sketch headers to briefs (~5,150 lines, riding the rewrites);
   compose README's header-map bullets shortened and TYPOGRAPHY chapters rewritten with the new
   names; `PaintContent.cpp`'s two safe extractions; `ComposeBindings` as four files.
4. **Python parity, incremental, in the user's order: Compose, Weave, Motion, IO, Data, Image,
   Video** — then the rest. Bind-now packages still to write (ids in `wave3-plan.json`):
   compose-elements 4 (above); weave 8 (ports-faces, fonts-textcontext, shaped-words, flows,
   tables-hyphenation, selector-unicode, cascade, choreography-paint); motion 6 (schedule, signals,
   animatable-forms, held-lanes, physics-points, particles); io 3; data 3; image-meaning; video;
   then geometry-path-shapes 9, geometry-mesh 7, geometry 2, material 11, skia-image-core 6, world 9,
   sketch hosting 3 (registration-and-probes, set-sketches, schema-and-scry), measure, scry,
   substance, usd. WAITING for the reshape and the kit fold (25): compose-decorations 7, compose-kit
   11, compose-elements/media-leaves, sketch-kit 6. One integrator per batch builds; authors only
   syntax-check.
5. **Proof ports**: port representative sketches to Python per collection and render them
   (`sigil render`), then regenerate PARITY.md's Status table from what is truly bound.
6b. **fontFamily family lists** (owner 2026-09-23 15:05): the CSS list form, first installed family wins, generic
   names to platform defaults, one warning when none; per-character fallback unchanged. Post-merge, small.
6a. **Shaders out of the sketches** (owner 2026-09-23 13:30): libraries already keep stock shaders as .sksl/.slang
   files under `<lib>/shaders/` through `sigil_shader_sources` (embedded; Sigil.cmake says a USER-authored shader
   arrives by URI through SigilIO). Sketches never got that half: 18 sketch files inline SkSL (flourish,
   aero_desktop, p5_attractor_loom, p5_refractive_metaballs, p5_fractal_garden, p5_flow_field, persona_menu,
   material_slots, stock_materials, lain_navi/Navi.h, eva_magi_interior/Infection.h, slitscan_2001/Settings.h,
   xcom_battlescape/Sprites.h, twoadvanced_v4/Materials.cpp, spacejam_1996/Drawing.h + Artwork.h,
   rota_convocationis/Settings.h, ds2_bench/Circuit.h). DECIDED: (1) a `ctx.assets.shader("name.sksl")` door beside
   image/table/json/database — the compiled runtime effect (material::skia::Effect / paint program), cached and
   HOT-RELOADED by the hub on file change, a compile error shown as a failed build is; bound to Python; a small
   post-merge library change in SigilSketch core + SigilMaterial; (2) in the SKETCH PASS, the 18 sketches are
   extracted by script to `<stem>/<name>.sksl` beside the sketch (a single-file sketch with a shader becomes a
   directory sketch, as `<stem>/<stem>.fbs` did), plates byte-identical. Libraries unchanged.
6. **The sketch pass** (owner 2026-09-23 16:30: "we should be updating and refactoring sketches after all
   this") — AFTER the merge and AFTER the harness (audit 0–4, P0–P2, weave::testing), proven on the Harness and
   ctest plates: every sketch onto the new vocabulary and SHORTER (sheets with roles instead of repeated verbs,
   span(where, SpanStyle), PaintBox, paragraph, textFx, longhands, textWrap/textJustify, ink as a paint, typed
   leaves), the .sksl extraction (6a), weave_demo's panels as weave plate cases, the drawn captions, the
   sketches README rows. PREREQUISITE: the owner COMMITS their ~100 uncommitted sketch edits first (owner's
   choice, 16:35) so the pass has one text; agents then edit sketches normally, not through HEAD-blob replays.
   OWNER 16:40: "if it's a big effort, let's just put it aside for now" — the sketch pass is SET ASIDE, not
   scheduled; nothing about it runs until the owner raises it again. The pre-merge sketch follow-ups (three
   captions, one README row, one comment) still land, since they are Compose-caused and tiny.: the three FINDINGS follow-ups; sketches simplify onto
   the new kit; `formation_bands.cpp`'s prose about sampled normals is now false.
7. **Leftovers**: sixty briefs one to three lines over the cap in io/data/world/draw/video/seer;
   `material/core/Bank.h`'s public Boost map, `FrameData.h`'s `glm::mat3`, seven more private Boost
   maps in public headers; the 5.1k-line Qt gallery in `sigilweave/examples` (lift into Sketchbook
   once it has declared parameters, then delete); `weave::kit::makeStyle` (15 sites, not 1);
   `shapes::Trochoid`'s one-letter fields.

## OWED TO THE USER'S REFINEMENT PASS (I never run it, never push)
`sigil.py check`; the full ctest; the plate tiers with these REBASES and causes — every scene with a
constant rail, inset outline, bevel, lane or band (the join now sits on the vertex: sub-pixel),
`formation_bands`, `sigillum_aemeth` (8 → 7 crossings), `border_weave` likely, `bullets_dropcap`
(the space after the initial), the seven splatting sketches (billboards batched), the MAGI/CRT
scenes (three recipes), `genesis_fire` if still pending; the window lane (`--shot`,
`--window-bench`: the OpenGL-flip regression, thumbnails, pipeline warm-up — never run overnight);
`packaging/check_wheel.py` (needs a uv wheel build); `mise run python` to refresh
`apps/python/.venv` (stale editable install); one full `docs` target run and the container;
`--example-images` for the reference pages.


**Addendum 2026-09-21:** the reshape resumes ON `sigil/compose-operators` (worktree `~/REI/ifrit-operators`), which carries the operator model; see [[derive-generalisation-2026-09-21]]. Its FINDINGS.md entries are cleared only after the reshape finishes.

- FOLLOW-UP (2026-09-23 01:30, from the zoom-fix discussion): SketchbookRenderer drops and reopens the session on ANY failed Graphite frame ("A FAILED FRAME IS ONE SESSION'S FAILURE"), which restarted sketches when the old zoomed texture failed to allocate or timed out. Now unreachable from zoom, but a transient failure still restarts the sketch; consider skipping the frame and reopening only on repeated failure. For the owner's design pass.

- 2026-09-24 03:45: audit leftovers DONE (f79421924 mise — its subject line is malformed, no blank line after the subject; NOT amended because P0 may have committed after it: the owner may reword before pushing; fed332bb5 skill; d42bd6098 python_live_signals). FINDINGS gained: Provide.__exit__ declared -> bool in the kit bindings. P0 still running.

- **P0 DONE** 2026-09-24 02:55 (2031b572a…91a8d6adf + repairs f9040f392, 17946e980, 685f892af; reviewed): the spike passed (flatc 25.12 keeps rpc_service, /// docs with --bfbs-comments, user attributes; `streaming` needs --bfbs-builtins; docs before a namespace line are dropped; a root_type is needed for the embedded bfbs — Error is the root); sigil_schema_values now gives EVERY table of a schema a JSON form across namespaces (a latent defect fixed: scalars start at the schema defaults); src/common/protocol/ holds the definition (host, clock, session, registry), the generator (model library sigil_protocol_model; refusals each a ModelTest case), the seam self-checks, the Python client under sigil/protocol/ (ruff-clean, --check), the README canon and diagram, the reference group; the derivation map has its three rows. P1 LAUNCHED 03:00 (protocol.js from 1; history seeded inline in the script — RE-SEED the script after each link: plan/protocol-history-seed.json). Guard 07:28 stands.

- **P1 DONE** 2026-09-24 03:45 (fe60c1c01…23ffdd105 + repairs d6156dfd5, 2867c10db; reviewed): SigilProtocol runtime — ONE `Dispatcher` (built with its Program; state root from --state) that socket and in-process clients share; `Endpoint(hub, dispatcher, policy)` on loopback ws:// (a stated peer must be a bare IP; text frames; events as {session, method, parameters}); `InProcess client(dispatcher)`; sessions with onDetach listeners; refusals name their seam (notMounted is refused BEFORE parameters are read; invalidRequest says what a request is); host.describe answered by the library and naming attached clients; SigilIO grew a listener that binds one interface, admits named peers and sends text frames where the URI says frames=text; SigilData connections name whom a reply answers. Declaration order for a host: dispatcher, then agents, then endpoint/in-process clients. CARRIED acceptance conditions (owner, not droppable): Seer's first pane = describe readout (P8); a failing Harness case prints the tree, the clock and its last still first (P2/P4). clang-format not on PATH for that agent — the format lane of the refinement pass covers its files. weave-testing (protocol.js from 3) LAUNCHED 03:50 (window 63%); P2 WAITS for a full window (evening), since it is 2–3 h and the 07:28 guard would cut it.

- **weave::testing DONE** 2026-09-24 04:25 (21364f854, ebaf3df98 + repairs 6f8f4c79d…25c4190e0; reviewed): target SigilWeaveTesting (test binaries link it, nothing shipping does; knows nothing of the protocol): Passage.h (lay/layLine), Reading.h (read → lines with boxes/measure/fit/adjustmentRatio/badness — the breaker now KEEPS the LineScore it chose, greedy lines have none —, runs, glyph placements, hyphenation points), Plate.h (a CPU raster plate with compareToBaseline(const Plate&) recording the faces it was drawn in); the pixel difference is `sigil::image::difference` in SigilImageDifference — every later <lib>::testing reuses it; weave_demo's eight panels are weave_test plate cases (label plates) and `sigil.py plates` judges and adopts library plate cases too; the shared testing page states the per-library pattern. P2 (protocol.js from 2) is NEXT — cron scheduled for 18:05 Thu (evening, full window). Stabilisation stabilise10 running 04:32; 07:28 guard stands. Weekly 10%.
- STABILISATION 2026-09-24 04:45 after P0/P1/weave-testing: build exit 0; 100% tests passed out of 4478.

- 2026-09-24 07:35: the owner left the laptop home ("you can continue") — the 08:30 rule is OFF for today only; the 80%-of-window rule stays. P2 LAUNCHED 07:35 (protocol.js from 2; window 17%, weekly 13%); the 18:05 cron cancelled. PLAN FOR THE DAY, one link at a time under the 80% rule: P2 → the zoom-performance measurement (FINDINGS entry; two sketch_bench arms, then the fix) → protocol P3 (the residual command line as protocol scripts over InProcess; SketchActions over the protocol) → P4 (the window harness) — P3/P4 briefs still to be written into protocol.js from the Chrome study's table; in parallel a READ-ONLY plan agent writes the ALL-SKETCH BATTLE-TEST BRIEF (seed: reports/2026-09-24-study-cleanup/BRIEF.md + the mandate memory) for the owner to approve when back. STOP launching at 80% of the window; stabilise; resume after the reset.

- **SKETCH-LOOP BRIEF WRITTEN** 2026-09-24 08:00 → `reports/…/sketch-loop-brief.md` (539 lines; measurement kit under reports/…/sketch-loop/). Registry: 245 sketches, ~90.8k lines, 95 include Skia, 64 hold SkCanvas programs, 13 inline SkSL, 53 rebuild the tree in update() to animate, 59 hand-roll font lookups; the new language barely used (57 sheets, 6 SpanStyle, 2 PaintBox, 19 textFx). Plan: 47 waves in phases A–G (four-sketch pilot first), 12 merges (245→233), ~1.0–1.6M tokens and 45–70 min per wave, two to three weeks of budget, capped at 60%/week. BEFORE WAVE 1: P2 lands; a small library link (fontFamily family list + the assets.shader() door with the 13 inline shaders extracted by script); a fresh 2x render of the whole registry as the "before" plates (the old baseline is stale). TEN DECISIONS D1–D10 FOR THE OWNER (tokens not utility classes; Stage 5 start pulled forward beside the study waves; the 12 merges; rem for font sizes; keep the Python twins; the reviewer may restore a worse rewrite with the owner's veto; a revisit not a rewrite for the 15 cleanup studies; agents propose names, owner picks; 60% weekly cap; one montage per wave) — ASK when the owner is back; recommendations are all "yes". Nothing of the loop launches before the owner approves.

- **D1–D10 ALL APPROVED by the owner 2026-09-24 08:15** (tokens; Stage 5 start beside the study waves; the 12 merges; rem font sizes; keep the Python twins; reviewer may restore with owner veto; revisit for the 15 cleanup studies; agents propose names, owner picks; 60% weekly cap; one montage per wave). THE LOOP IS APPROVED. Order now: P2 (running) → the pre-wave library link (fontFamily family list + assets.shader() door + 13 inline shaders extracted by script; then a fresh 2x "before" render of the whole registry) → the PILOT WAVE (four sketches, per the brief) → the waves, capped at 60%/week, one integrator; the zoom measurement, P3 and P4 interleave under the same caps. Write `workflows/sketch-wave.js` from sections 2–4 of the brief before the pilot.

- 2026-09-24 08:25: `workflows/pre-wave-library.js` (fontFamily list + assets.shader() door + 13 inline shaders, reviewed) and `workflows/sketch-wave.js` (args: {wave, sketches:[stems]}; pipeline rewrite→review→repair per sketch; agents read the brief from plan/sketch-loop-brief.md) are WRITTEN. Launch pre-wave after P2 lands; then the pilot wave with the four stems the brief names (section 5); the integrator builds once per wave and re-renders the registry.
- 2026-09-24 08:55: ALSO WRITTEN while P2 runs: `workflows/zoom-measure.js` (args {link: measure|fix}; the two sketch_bench arms first, the fix second, each reviewed), `tools/montage.py` (before|after rows at 2x with captions, through magick), and protocol.js now carries P3a-frame-gate-arms (index 4), P3b-residue (5) and P4-window-harness (6) after weave-testing (3) — briefs from the audit steps 6/7/8 and the owner 2026-09-23 words (--to, --device, --density, --state, --clock fixed|live, --promotion off|auto|eager). sketch-wave.js takes args {wave, members:[{stem, absorbs:[...], before:<png>}]}: rewrites in parallel → ONE reviewer (ACCEPT/REPAIR/RESTORE + captions) → repairs in parallel; the integrator (me) renders the before stills, builds, rebases plates and sends the montage. Pilot members: black_watch; feed_sky absorbs quic_sky+shared_sky; text_paints absorbs paragraph_paints; python_type_atelier. A one-shot cron at 10:47 checks P2 if its notification is missed.

- **P2 DONE** 2026-09-24 09:20 (a55d1a7dd…397e894a0 + repair 81b1c8b58…bfd0dc985; reviewed): motion::ClockPolicy/PolicyClock (Wall/Advance/Pause/PauseWhileLoading); RegistryAgent (SigilSketchRegistryAgent), SessionAgent+ClockAgent+HostAgents (SigilSketchSessionAgent); testing tier = SigilSketchTesting (InProcessHost, compare, no gtest) + SigilSketchTestingHarness (Harness TEST_F: hooks, state dir per case, failure readout prints describe/clock/last still); Sketchbook window mounts the endpoint by default, `--headless --inspect --state DIR` = served host, `--inspect` the only new flag; Seer mounts by default, receiver only with --inspect; Python sigil.testing (in process) + sigil.protocol.launch/connect (socket, stdlib websocket); session.pinDensity added (compatible revision 4) — OWNER DECISION PENDING: keep pinDensity vs a density field on session.open vs replay; PauseWhileLoading = the open holds (nothing asynchronous after an open under a non-Wall policy; a per-frame hold needs scry settle per frame — later); two still regimes coexist until Moment (M10). Protocol label 108/108; plates 28/28 identical with and without --inspect. Results: reports/protocol-P2-result.json; seed re-seeded (4 links). Baseline plates REFRESHED to bfd0dc985 (Codex+cleanup had moved 5). FINDINGS gained "A written still magnifies the rasters it baked at one pixel per unit" (e6c48a5d5) — the pre-wave link fixes it as item (0); skill file gained the endpoint lines (7b326452e).
- 2026-09-24 09:58: PRE-WAVE LIBRARY LINK LAUNCHED (pre-wave-library.js; window 58%, weekly 18%; the window resets 12:20 and a cron at 11:58 stops it only if usage reaches 93%). After it: fresh 2x render of the whole registry (the BEFORE plates), then the pilot wave through sketch-wave.js. DECISIONS TO ASK THE OWNER (batched, AskUserQuestion when they are back or at the 80% stop): session.pinDensity vs open(density) vs replay; served-host trigger shape (--headless --inspect with no directory = serve).
- 2026-09-24 10:01: the first pre-wave launch died on a `${M_PLACEHOLDER}` I left in its brief (no agent ran); fixed and RELAUNCHED as wf_536cc990-42c at 10:01. Lesson: prove a brief resolves (eval the prelude) before launching; a bare `${...}` in a template literal is an expression.
- 2026-09-24 10:10: `waves/render_registry.py <outdir>` (from --catalog; one sweep per key, --gpu for set; <key>.png + manifest.json) and `waves/pilot-args.json` (the pilot members with before paths under waves/pilot/before/) are READY. After the pre-wave link: buildslot build Sketchbook; render_registry.py into waves/before-registry (25–40 min through the slot); copy the pilot four (plus the absorbed stems) into waves/pilot/before/; launch sketch-wave.js with pilot-args.json. Plate density = session oversample capped by kPlateWidthCeiling/width (Sweep.cpp), so a wide canvas plates below 2x; agents still render --scale 2.

- **PRE-WAVE LINK DONE** 2026-09-24 11:10 (92c6ce04b…5a37dd576 + repair 022a49f66; reviewed): written still pins bake density (SketchWrittenStill); ports::systemFontManager answers serif/sans-serif/monospace/system-ui (GenericFamilyManager); fontFamily takes the CSS family list (compose/core/FamilyList, first installed wins, one warning; ComposeFontFamily cases; Python test); ctx.assets.shader("x.sksl") door (hub-cached, reloads, magenta checker on failure, error in the host log; ShaderDoor/SketchShaderReload cases incl. the adopt() path with a MODULE guest sketch_test_shader_guest); 13 sketches extracted to <stem>/<name>.sksl (10 single files became directories: aero_desktop, ember_decode, flourish, frame_inputs, material_slots, p5_attractor_loom, p5_flow_field, p5_fractal_garden, p5_refractive_metaballs, persona_menu) by scratchpad/migrations/extract_inline_sksl.py; ember_decode/frame_inputs read recipe BODIES as text (not the door). Plates 28/28 identical; 13 shader plates identical. Results: reports/prewave-result.json. I restored the NARROWED finding "A written still is taken one step before the sweep plate of the same moment" (the agent had deleted the unfixed entry) and applied the parity ledger diff (shader among checked assets) + regenerated PARITY.md.
- OWNER DECISIONS TO ASK (AskUserQuestion at next contact; none blocks the waves): (1) session.pinDensity command vs a density field on session.open vs replay; (2) served-host trigger: --headless --inspect with no directory; (3) what moment --frame --at t means: the sweep's (t + stillStep, one path through Session::still, one more update, test_capture counts change) or exactly t with the sweep restated. Recommendation: (1) keep the pin; (2) keep; (3) one path through Session::still.
- 2026-09-24 11:20: ledger + PARITY.md committed (baff1c003; drift checks green). Pilot before-plates rendered (waves/pilot/before, 7 of 7, each sweep ~0.5 s with --ledger). Whole-registry before render RUNNING detached into waves/before-registry (log waves/before-registry.log; Monitor armed). Window at ~80%: NOTHING launches until the 12:20 reset; cron 0db4f820 at 12:24 launches the pilot wave (sketch-wave.js + waves/pilot-args.json) under the usage gate.
- 2026-09-24 11:45: WHOLE-REGISTRY BEFORE-PLATES DONE: 246 of 246 (230 canvas + 16 set with --gpu) at HEAD baff1c003, in scratchpad/waves/before-registry/<key>.png + manifest.json, DURABLE COPY at reports/2026-09-20-parity-architecture/sketch-loop/before-registry/ (HEAD.txt inside). These are the BEFORE plates of the whole loop; each wave copies its members from here into waves/<wave>/before/. Pilot before set already in waves/pilot/before.
- 2026-09-24 11:25: OWNER said "if you start now you can use the rest of the budget while continuing over the reset" → PILOT WAVE LAUNCHED at 81% of the window (sketch-wave.js, pilot-args.json; four rewrites in parallel → one reviewer → repairs). Rule refinement: when the reset is within reach, a link may straddle it on the owner's word; the 80% rule otherwise stands. The 12:24 gate cron was cancelled.
- 2026-09-24 12:00: the window hit 100% at 11:55 (before the 12:20 reset): text_paints FINISHED (82d0edfc9 findings + d5da7d434; absorbed paragraph_paints; p99 1.3→0.96; 3 findings: sparkle not an ink, later block indent a line late under Pretty, shared English hyphenator wanted by 3 sketches); python_type_atelier COMMITTED (00b553959 + findings 41bcdd4c3) but cut before reporting; feed_sky cut mid-merge (staged renames/deletions of quic_sky+shared_sky, feed_sky.cpp three panels, uncommitted); black_watch cut mid-rewrite (Tartan.h 522→263, setts.json, uncommitted); the reviewer died at start. RESUMING at 12:22 with resumeFromRunId wf_a308b493-bbc: sketch-wave.js gained per-member `note` (CONTINUATION text appended only when present, so text_paints replays from cache); pilot-args.json carries notes for the three. Lesson: a wave straddling a limit loses whole agents; at 80% prefer waiting unless the owner says otherwise.

- **PILOT WAVE DONE** 2026-09-24 12:55 (resumed run wf_a308b493-bbc; 7 agents, ~30 min after the resume): black_watch REPAIR→repaired (2afeffaa9, 6d06d3e5c; setts from data/, one cloth generator, statements 524→334, Skia uses 60→14, p99 13.1→10.2 ms; findings: rem measures the composer font not :root; Pattern(Tile) drops the tile filter); feed_sky ACCEPT (7383b4ae0; quic_sky+shared_sky folded in as three door panels, elements not pen, statements 281→100); text_paints REPAIR→repaired (d5da7d434, 597ff073c; paragraph_paints folded in; sparkle restored via PaintBox::Subtree; findings: a later block indent a line late under Pretty; the sparkle entry narrowed); python_type_atelier ACCEPT (00b553959; findings: initial letter drops its own paint; Python reaches no path builder/line-edge table/pattern hyphenator). No RESTOREs. Sheet sent (waves/pilot/sheet.png). Integrator chores done: hyphenator finding names black_watch (b919f249e); ledgers+PARITY+SKETCH_REFINEMENT+Passage.h follow the merges (197106f02); Sketchbook rebuilt; plate baseline rebased for the four (machine-local manifest; stale rows for the three deleted stems remain until an unnarrowed rebase in the owner pass). COST: ~6% weekly for the 4-sketch pilot incl. the cut (weekly 21→27%); wall ~40 min of agent time.
- LESSONS applied to sketch-wave.js: agents no longer edit FINDINGS.md (each writes waves/<wave>/findings/<stem>.md; the integrator appends after the wave — the pilot showed `commit --only -- FINDINGS.md` sweeping other agents entries: the vitals entry landed in python_type_atelier commit 41bcdd4c3); COVERAGE.md/README rows edited but left for the integrator to commit; the reviewer reads the findings files; a Python member renders through the sweep.
- OWNER DECISIONS batch grew: (4) name the held English hyphenator (proposal weave::kit::englishHyphenator; four sketches copy it); (5) name the connection readout component (provisional sketch::kit::connectionReadout; eleven Data sketches); (6) should rem follow the :root element (CSS) rather than the composer font — a library decision behind the black_watch finding.
- 2026-09-24 13:00: WAVE 2 LAUNCHED (wf_04213737-038; karaoke_wipe, axis_ripple, elastic_type, matrix_rain, shipping_forecast; window ~25%, weekly ~28%; fallback cron 839d7fa0 at 14:43). Close-out recipe per wave (integrator): append waves/<wave>/findings/*.md to FINDINGS.md + commit; commit COVERAGE.md/README rows; buildslot build Sketchbook sigil_python; after_wave.py <wave> <captions>; sigil.py plates --rebase --scenes <members>; ledgers for merged stems + PARITY regen when a wave merges; SendUserFile the sheet; memory. Next waves per the brief: W3 chladni_tab1 nightingale_coxcomb kumiko_asanoha cosmati; W4 psx_doom_fire astral_tome vagrant_story_target persona_menu daemon_console; the zoom link and P3a interleave when the tree is quiet.

- **DECISIONS 2026-09-24 13:10 (owner, via AskUserQuestion)**: (1) session.pinDensity STAYS a command; (2) the served-host trigger `--headless --inspect --state DIR` with no directory/--sketch/--kind STAYS; (3) a written still (--frame, render_file) takes THE SWEEP'S MOMENT: one path through Session::still for every still (test_capture counts change; the FINDINGS entry "A written still is taken one step before…" is fixed by that link); (4) names: weave::kit::englishHyphenator() and sketch::kit::connectionReadout(connection); (5) rem FOLLOWS :root as CSS does (Cascade rootFont fix; black_watch returns to rem in its revisit); (6) pilot: NO VETOES, all four stand.
- FINDINGS BATCH 1 (library links, one per library, after W2 lands; each reviewed; proven on the Harness/testing headers; plates of every sketch on the changed surface re-rendered and explained): WEAVE — a later block indent lands a line late under Pretty; an initial letter drops its own paint; weave::kit::englishHyphenator(); Python bindings for the path builder, line-edge table and pattern hyphenator (python side rides with it). COMPOSE — rem follows :root; Pattern(Tile) honours the tile's filter. SKETCH — the still moment (Session::still everywhere); sketch::kit::connectionReadout + feed_sky revisit. MATERIAL — sparkle ignores the run's extent (narrowed entry). Revisits ride the next wave: black_watch (rem, hyphenator), text_paints (hyphenator, indent comment), paragraph_sheet/manuscript (hyphenator) when their waves come.
- 2026-09-24 13:20: `workflows/library-link.js` WRITTEN (args {library, findings:[titles], decisions:[...], revisit:[...]}; work→review→repair; deletes the FINDINGS entries it fixes; may write PARITY.md/ledgers; plate proof = its own start sweep + every sketch on the changed surface). Args ready: waves/lib-weave-args.json (6 findings), lib-compose (7), lib-sketch (4), lib-material (2). ORDER after W2 lands: weave link → compose link → sketch link → material link, ONE AT A TIME (tree quiet: never beside a wave, because a link rebuilds Sketchbook and re-renders plates while a wave edits sketches), then W3. The World/operator findings (lines 46–299) wait for the Set waves.

- **WAVE 2 DONE** 2026-09-24 13:40 (wf_04213737-038; 11 agents, 26 min; weekly ~28→~35%): all five REPAIR→repaired, no RESTORE. karaoke_wipe (b815f1ddc, 6bdfa4dcb: directory sketch, cue table data/airship.json, keyline via textStroke from the sheet, ruler marks by textAttach; Skia 8→0); axis_ripple (7b0783c92, 5e5b657e9: looping textFx cascade, meter hung off letters, whole-pixel proof stated in words; statements 106→70; p99 1.17→1.59); elastic_type (6b52fa80c, e9e037d10: one-body column beside per-letter, plots with cursors/rings, chart-kit axis; p99 1.03→0.58); matrix_rain (aab6f1eb4, 593549d8d: parity by design, one sheet/clock, words in data/, weave::unicode transcoding; statements 114→90); shipping_forecast (fe0dd2ec6, 6f31a5678: one sheet of roles/classes/tokens, lit sea area; 120→77). Eight findings appended (7dc1ef4a4): mark insets partly read; textFx::tint colours as values; measuring doors need a held typeface; mark margin not read; a rule cannot state a stroke; skew pair vs CSS product; scramble takes UTF-32; title card names the theme face. Rows committed (c903ffbf8); ledger+PARITY+refinement restated; Sketchbook rebuilt; plates rebased for the five; sheet sent. Component candidates: per-unit textAttach door; vertical level/bar row on kit::meter (two wanters now: axis_ripple, shipping_forecast); Document→struct reading. OWNER items: matrix_rain parity accepted?; skew semantics (CSS order vs ordered transform list).
- 2026-09-24 13:35: WEAVE LIBRARY LINK LAUNCHED (library-link.js + lib-weave-args; window 46%, weekly 30%; fallback cron at 15:33). Compose split into link A (lib-compose-args: rem, tile filter, fill material, table row, echo path, reference examples) and link B (lib-compose-b-args: mark insets+margins, tint, stroke on rules, skew order, scramble Utf8, measuring doors over leaves, TextPath fit; revisits karaoke_wipe/axis_ripple/elastic_type/matrix_rain/rota_convocationis); the sketch link gained the title-card face finding. ORDER: weave (running) → compose A → sketch → material → W3 → compose B (after W3, since its revisits touch W2 sketches only).
- 2026-09-24 13:50: OWNER FEEDBACK — creative liberty on STUDIES (memory creative-liberty-on-studies.md); brief section 2/3 and sketch-wave.js updated. QUEUE CHANGE: after the weave link → ENHANCEMENT REVISIT WAVE "w2e" over the six studies already rewritten (black_watch, karaoke_wipe, axis_ripple, elastic_type, matrix_rain, shipping_forecast; before = their current after-sweep plates) → compose A → sketch → material → W3 (whose members are studies: the rule applies from the start).

- **WEAVE LINK DONE** 2026-09-24 14:35 (b65e0cca2…5f76d6974 + repair 2a52c1436…593cefd0b; reviewed; ~1 h): a block opens on its own first line under Knuth-Plass (rewind of the read-ahead band; FlowGeometry seam says a band may be asked twice; BetweenBlocks rows over both breakers); an initial letter's own style reaches its paint (PositionedRun::paint; the block after an initial that took its whole block opens in the cap's band); a partial's last line lands in the justification beside it; weave::kit::englishHyphenator(); Python: pattern table on a text leaf, line-edge tables bound, layoutParagraph no longer overwrites the options' table; text_paints and black_watch revisited (−4 statements). Plates moved and explained: text_paints (indent), bullets_dropcap + python_type_atelier (initial's colour); rebased in the ledger. weave_test 468/468. New FINDINGS entry (revisit): paragraph_sheet, manuscript (own hyphenator) and python_type_atelier (false gap comments) — routed to the sketch link's revisit and their waves. Noted for compose A: a root text leaf in Python ignores width(). Repair commits carry the Opus attribution line (the reminder's), not Fable's — cosmetic.
- 2026-09-24 14:40: ENHANCEMENT REVISIT WAVE w2e LAUNCHED (wf_10f661a3-e95; six studies; window 59%, weekly 32%; fallback cron 465df6fe at 15:52). After it closes the window will be near 85–90%: NOTHING launches until the 17:20 reset; then compose A → sketch → material → W3 → compose B, one at a time. Tomorrow is Friday: the 08:30 quiet rule applies — plan the overnight so the tree is stabilised and nothing runs by 08:30.

- **ENHANCEMENT WAVE w2e DONE** 2026-09-24 15:20 (wf_10f661a3-e95; 13 agents, 31 min; window 59→79%, weekly 32→34%): all six REPAIR→repaired, no RESTORE. black_watch (1761c4737, 2765579cf: lit cloth, paper corners, knotted fringe, pinked specimens, yarn-wound cards, pressed title, shuttle+reed beats; p99 9.8→9.2); karaoke_wipe (0a298b00a, 30de26fdf: CRT in a dark room, count-in, squash/stretch ball, catch flare, Bodoni credit; canvas 470→520; p99 0.8→4.3); axis_ripple (dd6540286, cd7db4191: crest of weight+warm light, lit proofs; mixLinear/withAlpha); elastic_type (72d9185c8, 503311698: lit latex slabs, shadow pool, strain blush; p99 0.9→3.3); matrix_rain (850ccfb47, 8f0230972: lit tube, glass, trace line; p99 ~14.9, closest to the gate); shipping_forecast (83db2d6ae, e02ba930e: hand reading the ring, synopsis chart, gale lamp; heavy initials kept; p99 6.3→11.4). Findings appended: glyph-outline decoration cut at rest + not tinted by a track (elastic_type, karaoke_wipe); Effect::phosphorBloom unbounded runtime-shader filter (karaoke_wipe); kit::grained no grain on dark grounds (shipping_forecast, axis_ripple); tint/keys colour terms cannot read custom properties (elastic_type addendum). README rows committed (77ef40b35); plates rebased; sheet sent. Component candidates: lit ground (grain+lamp+vignette; 4 wanters), CRT/glass pane over live content (2), soft light pool/halo (3), text glow in glyph colour following tracks (2). Taste calls for the owner: axis_ripple dim/cool at rest; karaoke_wipe screen-in-a-room.
- 15:25: window 79% → NOTHING launches until 17:20; cron 99971e16 at 17:24 launches compose A and plans the evening backwards from Friday 08:30.
- 2026-09-24 16:05: OWNER asked for a better background and layout on black_watch ("quite awkward"); I relaid it myself (one commit): ticket/rail/verification/Douglas on one 440 px right edge, five cuttings in one row with quote+note under, rows at one rhythm (gap 26), canvas 1600x1440→1600x1536, board wear 0.05→0.018 at scale 0.0025 (calm card), a radial light over the whole card; plate rebased. Still at reports/sketch-loop/black_watch-owner-layout.png. Lesson for the brief: a study's LAYOUT is part of fidelity — a reviewer should judge grid alignment and rhythm, not only added detail.
- 16:25: owner: the board still read as marble → wear 0.004 (an even card); the paper corners made no sense with a fringed cutting → removed. Committed, plate rebased.

- **RAMP (owner, 2026-09-24 17:05: "you can start ramping up slowly")**: one more concurrent lane per step, holding where a window would pass 80% before its reset or the week 60%: step 1 = compose A alone at the 17:20 reset; step 2 = W3 (4 studies) + the SKETCH link together (the link gets exclude = the wave's stems, so its plate proof and revisits leave them alone; library-link.js now takes args.exclude); step 3 = W4 (5) + the MATERIAL link; step 4 = two waves at once (W5+W6); measure each step's window cost before the next; Friday 08:30 quiet rule: nothing running and the tree stabilised by then. W4 staged (waves/w4-args.json).
- 2026-09-24 17:25: RAMP STEP 1 — COMPOSE LINK A LAUNCHED (window 0%, weekly 36%; fallback cron at 18:57). On landing: fold, rebuild, rebase moved plates, then STEP 2 = W3 + sketch link (exclude w3 stems) together.

- **COMPOSE LINK A DONE** 2026-09-24 18:35 (a39ea2176…3593d72a2 + repair 0cca28184…1d3289833; reviewed; 69 min; window 0→21%, weekly 36→38%): rem = the root element's computed size (ComposeRem cases; weave overlay(TextStyle, Type) grew rootSizePx, kInitialTypeSizePx named); a pattern samples as its tile says; Element::fill takes a material recipe; a table column's width is its own in every row; an echo on a path-set run rides the path; the 17 reference examples compile in SigilReferenceExamples by the default build; a root's stated width/height is its own (C++ and Python); black_watch revisited (rems, no nearest() workaround, split into files of their own). Whole registry (243 incl. 16 set) byte-identical except black_watch (table fix; rebased). New FINDINGS entry: sigillum_aemeth's stale echo workaround (revisit in its wave W11). OWNER decision queued: should a rem inside a SCOPED sheet follow that sheet's :root (today: the composer's root). Session ground: painting only what was described is the design (cases assert both halves).
- 18:40: RAMP STEP 2 — W3 (chladni_tab1, nightingale_coxcomb, kumiko_asanoha, cosmati) + SKETCH LINK (exclude w3) launched together.

- **SKETCH LINK DONE** 2026-09-24 19:50 (f705d434b…3f25e1f2c + repair d7971cbba…e2f0c7966; reviewed; 76 min, beside W3): every still is the sweep's photograph (Host::photograph/writePhotograph: --frame, render_file, the protocol still and the plate agree byte for byte; proven in process too; --frame pictures one stillStep later; --frames >60 fps spaced at 1/60 — OWNER Q); a live-compiled sketch's facts read back (types matched by spelled name); kit::Provide exit suppresses nothing; data::Connection::Vitals (one comparable value) + sketch::kit::connectionReadout (feed_sky −15 statements; the other ten Data sketches switch in their waves; the entry narrowed to them); titleCard lines take the sheet's family (Register::mono only where the theme states a face); python_type_atelier on hanging.latin()+englishHyphenator (needs Type(language="en-US"); plate moved, explained); shipping_forecast workaround gone. src/sketch/README.md SPLIT into RUNNING.md, REGISTRY.md, HOST.md, TESTING.md (canon = README + chapters). data::Connection still unbound in Python (PARITY says so). 28-plate sample + 16 surface users byte-identical. OWNER Qs queued: (a) --frames faster than 60 fps: step the scene by the requested interval (change Session::still) or keep 1/60; (b) rem inside a scoped sheet follows that sheet's :root?
- 19:55 COST OF RAMP STEP 2: two Opus lanes (a 4-sketch wave + a reviewed library link) took the window 21→80% in ~70 min and the week 38→46%. The weekly cap (60%) leaves ~14% for Thu night/Fri: the ramp HOLDS at two lanes and the loop pauses when the week passes ~56% until Saturday's reset (17:00 local). Crons: 20:43 closes W3 (launches nothing); 03:24 gate launches W4 (+ material link only if weekly ≤ 52%), then stabilises for the 08:30 rule.

- **WAVE 3 DONE** 2026-09-24 20:40 (wf_651cbf77-c17; 9 agents, 83 min, beside the sketch link): all four REPAIR→repaired, no RESTORE. chladni_tab1 (4d2e773f3, 059b26d0c: printed from its copper plate — concave stars from data, combed fans, platemark+gutter, italic figures and a copperplate hand, one clock, rings of sound, sand hops every round; directory sketch; Skia 51→12; p99 18→14.7); nightingale_coxcomb (b47edaa04, 4955644bd: lithographed off-register key, bound sheet with gutter and raking light, Academy Engraved inline title, roundhand hanging-indent legend; 229→176; p99 5.4→2.3); kumiko_asanoha (0841579e9, 0d371d780: washi formation and kozo against a low andon core, spill onto the kamoi, shop drawing on the frame grid, exploded cell; 356→271; Skia 72→12; p99 14.8→12.3); cosmati (3d7ea2897, f29f89826: the whole Great Pavement — lettered border, turned square, great roundels, self-crossing guilloche, setting-out diagram, quarry key; 164→311 statements, canvas grew; p99 6.7→14.5). Findings appended ONCE (merged: colour from CSS text only in SigilDraw — 6 wanters; fills compared by shader address — +kumiko,+black_watch; a recipe-filled node bakes again each describe; echo/shadow colours as values; a custom property cannot hold a paint; wanted-by notes on the stroke-on-rule and TextPath-fit entries). Rows, ledger, PARITY, refinement committed; plates rebased; sheet sent. Component candidates: palette-from-data → :root tokens door; printed-leaf/bound-sheet ground kit piece (chladni, nightingale); held paints for identity (→ the fill-identity finding). Reviewer taste notes: chladni's hand-wandered disc centres kept (reference); kumiko's panel was at parity before its repair.

- **LOOP PAUSED 2026-09-24 21:10 (owner: "evaluate the reshape of the other libraries before continuing")**: the W4 gate is cancelled; no wave or library link launches until the evaluation is read. RESHAPE AUDIT prepared: workflows/reshape-audit.js (read-only agents, one per group, reports to memory/reports/2026-09-24-reshape-audit/<key>.md with verdict sound/reshape-light/reshape-deep/rewrite, divergences, ordered steps with estimates, decisions for the owner), args waves/reshape-audit-args.json (9 groups: weave; material-draw; geometry-measure-core; motion; io-data-protocol; media; sketch-host-kit (+python bindings, seer); world (judge the drafted Element-model plan); compose-residue (follow-up links only)). LAUNCH at the 03:20 reset by cron if weekly ≤ 56% (read-only: no tree hazard; ~1 h); in the morning I synthesise one review (order, cost, decisions) for the owner. GILDING proposal PARKED awaiting the owner: material::kit::gilt over bevelNormals + tooling height with a shipped studio environment, compose ink(gilt())/fill(gilt()) lit per node via PaintBox; proven on manuscript, astral_tome, chaucer_astrolabe (and the Flourish kit off SkCanvas).
- 2026-09-25 03:25: RESHAPE AUDIT NOT LAUNCHED: the weekly figure is 59% (gate 56%, owner cap 60%). Another hand committed on main after my d3d5bf7e9 (HEAD cbf45e534 'material: a look is reached through its maker…' — see git log) and is spending the week's budget. Nothing is running; the tree is clean; the 08:30 rule is satisfied. MORNING DECISION for the owner: (a) run the audit now past the cap (~5% of the week, read-only), (b) run it after Saturday 17:00's weekly reset, or (c) run a smaller audit (weave, material-draw, sketch-host-kit, compose-residue only, ~2–3%). The cron for it is gone; launch by hand: Workflow reshape-audit.js + waves/reshape-audit-args.json.
