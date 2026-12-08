---
name: css-selectors-and-verbs-request
description: "DECIDED 2026-09-20, queued for AFTER the Python upgrade — CSS selectors in Compose stylesheets (CSS text + typed value, structural pseudo-classes, all four combinators, full CSS specificity, no state pseudo-classes, no pseudo-elements), applyStyleSheet, phased rule scope, CSS argument order + Edges + per-side verbs, no aliases"
metadata: 
  node_type: memory
  type: project
  originSessionId: 1b414adc-4f51-4daa-8d77-51c98d3a3bad
  modified: 2026-09-20T07:23:28.718Z
---

User (2026-09-20): implement the useful parts of CSS for Compose's stylesheets and add CSS
verbs for people coming from web development. Do it AFTER the Python upgrade
([[python-parity-campaign-2026-09-19]]). The design was proposed and DECIDED the same night so
the coding pass does not have to figure it out. Builds on [[compose-cascade-direction]] and
[[cascade-verbs-are-the-lane]].

**What exists (checked 2026-09-20):** `weave::Rule` = a name + a `Type` partial + a `Block`
partial; `weave::StyleSheet` = rules keyed by name, merged nearer-over-farther by name;
`compose/core/Cascade.cpp::resolveCascade` resolves per node: role defaults → the sheet's rule
for the role → classes in sheet order → the node's own `font()`/`block()`; `ink` and `var` are
resolved in the same pass. That order IS CSS specificity in miniature (role = type selector,
class = class selector, own verbs = inline style).

**Decisions (the user picked all four recommended options, then added two):**
1. SPELLING: CSS text is the front door — `rule(".card > .title:first-child")` — parsed once
   into a typed, comparable selector value (parse error warns once); typed builders with NAMED
   methods underneath (`child`, `descendant`, `next`, `sibling`, `nthChild`…), no operators
   (C++ has no binary `~`; Python chains `a > b > c` into `and`). Same in C++ and Python.
2. IN: class, role (bare word), universal; descendant, child, adjacent-sibling and
   general-sibling combinators; `:first-child :last-child :only-child :nth-child(an+b|odd|even)
   :nth-last-child :first-of-type :nth-of-type` (type = role) `:empty :root :not() :is()
   :where()`. OUT: state pseudo-classes (user: "skip state-pseudo classes and keep the
   structural ones"), `:has()`, attribute selectors, `#id`, and pseudo-elements (user unsure;
   recommendation none: the tree is code so add a child/decoration; first-letter = initial
   letter, marker = bullets kit, first-line/selection = text selectors and span passes).
3. SPECIFICITY: "should follow just like CSS's" (user). Full CSS rules: (classes +
   pseudo-classes, roles) since there are no ids; `:is()`/`:not()` take their most specific
   argument, `:where()` is zero, `:nth-child()` counts as one class, universal and combinators
   count nothing; then scope proximity (nearer applied sheet), then source order. Component
   role DEFAULTS sit below every sheet rule; the node's own verbs sit above, as inline style.
4. RULE SCOPE, PHASED: phase 1 a rule states `font`, `block`, `ink` and custom properties
   (`var`) — all already resolved in the cascade pass, so no new invalidation; phase 2 a box
   half (padding, margin, gap, size, fill, corners, opacity) written with the SAME verb names as
   Element, after phase 1 has been lived in (it makes effective node data = description +
   matched rules, which touches layout and the caching proof).
5. BARE NAMES, CLEAN BREAK: bare word = role, `.name` = class. Today one rule name serves both
   `role("note")` and `styleClass("note")`; a script rewrites rules used as classes to `.note`
   (about 39 `rule("` sites plus kit and theme sheets; 263 `styleClass(` call sites keep their
   spelling).
6. CSS VERBS: `padding`, `margin`, `inset` switch to CSS order — four values (top, right,
   bottom, left), two (vertical, horizontal), three (top, horizontal, bottom) — a SILENT swap
   (same arity and types), so one script migrates every call site (about 72 four-value and 90
   two-value padding/margin sites, plus inset, READMEs, Python bindings and studies) in the same
   commit that flips the signatures, plates byte-identical as proof. Add `Edges` with named
   sides (`padding({.top = 8, .left = 12})`, Python `padding(top=8, left=12)`) and per-side
   verbs `marginTop…marginLeft`, `paddingTop…paddingLeft`. NO pure aliases (borderRadius,
   background, color, justifyContent…): a "Coming from CSS" table in the reference instead.
7. `Element::styleSheet(sheet)` is renamed **`applyStyleSheet`** (user wrote
   `.applyStylesheet()`; casing follows the `StyleSheet` type unless they say otherwise): "the
   connotation of declaring a stylesheet then applying it at various Element subtrees wherever
   we want". So a sheet is a value declared once and applied at any number of subtrees;
   applying twice on one node ADDS (later application later in order) rather than replacing;
   a rule's SUBJECT must lie in the subtree it was applied to, while ancestor compounds may
   match above it (as CSS `@scope` does), so `.dark .title` works with `.dark` set outside.
   159 `.styleSheet(` call sites (code, READMEs, Python) migrate by script.

**Where it lives:** new `compose::StyleSheet` / `compose::Rule` (only Compose sees the element
tree); `weave::StyleSheet` stays the name-keyed type/block sheet for the paragraph layer and
converts implicitly; rich-text named runs keep resolving through plain `.name` rules projected
to a `TypeSheet`. NAME COLLISION to respect: `weave::Selector` already means "selects text
ranges" — proposed `compose::ElementSelector` with builders in `compose::select::` (naming is
the user's call; with the string front door most authors never type it).

**Matching:** inside the existing cascade pass; rules bucketed by rightmost compound, matched
right-to-left up instance parents; structural matches depend only on the description
(roles, classes, sibling positions), so reconcile already carries every input; requirement: a
changed child list re-resolves that node's children. Skipped for now: container queries
(revisit for kits; `pw`/`ph` exist), `calc()`, `!important`, `@layer`, `inherit`/`initial`.

**ONE COMPUTED STYLE (user concern 2026-09-20: "synchronization" between verbs and
applyStyleSheet).** Checked in code: for the text half there is already ONE path — a verb
(`font`, `block`, `ink`, `var`) does not apply anything, it records a declaration into
`detail::CascadeData`, and `Composer::Impl::resolveCascade` folds role defaults → rules → the
node's own declarations over the parent's. Selectors slot into that same fold; verbs are the
inline-style layer. Box verbs are different today: they write plain values straight onto the
node (`Corners corners;` is not optional) and layout/paint read them directly — no declared
versus computed distinction. RULE FOR PHASE 2: never add a second path — box verbs become
declarations (partials with set/unset), the one resolver produces a computed box style on the
instance, and layout, paint and transition triggers read ONLY the computed style. One real
divergence exists today: transitions trigger by comparing DECLARED values between descriptions
(`core/Transitions.cpp` `declaredInk(prev)` vs `declaredInk(next)`; "only a node that writes its
ink can ease it"), so a colour changed through a class snaps while the same change through the
verb eases. With selectors, toggling a class is the common case, so triggers must move to the
RESOLVED value (the instance already stores it), as CSS transitions watch the computed value.
Layering, as CSS: component defaults < sheet rules by specificity < the node's own verbs <
running transition / animation / live `Output` binding. Live bindings and entrances stay
verb-only (the user: verbs "for tighter control + animation"); rules hold static values, and may
state a `transition` so a class toggle eases.

**MULTIPLE SHEETS AND NO API DRIFT (user 2026-09-20: "What if someone wants to apply multiple
stylesheets? … make it synchronized or common somehow so the API drift isn't bad").** Proposed:
(a) MULTIPLE SHEETS: `applyStyleSheet` called again ADDS, in call order; a sheet literal may
include other sheets (`StyleSheet{house, darkTheme, rule(".badge").ink(red)}`), which is the
import; no plural verb and no remove verb (the tree is re-described, so applying a different
value is the switch). A sheet is an immutable value compiled once (selectors parsed, rules
bucketed) behind a shared pointer, so applying one sheet at ten subtrees shares one compiled
form and compares by pointer first. The "sheets in force" at a node is an inherited chain
(parent's chain + this node's applications with their scope root), replacing today's
merge-by-name copy. Order: specificity, then scope proximity, then application order, then
source order. (b) ONE DECLARATION BLOCK: a rule is a selector plus a declaration block, and an
Element's own styling is the same declaration block as its inline layer — proposed name
`compose::Declarations` (CSS's own word; `Style` is taken by `Element::style(LayerStyle)` and
weave's `TextStyle`; naming is the user's call). The stylable verbs are written ONCE in a mixin
(`DeclarationVerbs<Derived>`, each verb writing into `declarations()`), inherited by both
`Element` and `Rule`, so a new or changed property appears on both with one signature and one
doc comment; the resolver folds `Declarations` values with one `merge`. The text half already
works this way (`weave::Type`, `weave::Block` are the shared partials). Python binds the mixin
once through a templated helper applied to both classes; the reference generates each verb page
once and lists it under both. Element-only verbs stay outside the mixin: structure (children,
key, slot), identity (role, styleClass, applyStyleSheet), live forms (Output bindings,
entrances, animate) and callbacks. Falls out for free, optional: `Element::apply(Declarations)`
— a reusable bundle of declarations with no selector.

**RENAME (user 2026-09-20):** `Element::style(LayerStyle)` becomes **`layerStyle`** ("That
.layer concerns me. It should be layerStyle honestly") — it says what it sets and frees the
bare word `style`. A member rename is compile-checked, not silent; Python binding, stubs,
READMEs and reference pages move in the same commit. Element has 114 distinct
`Element&`-returning verbs today (listed to the user by the header's sections: layout 33,
shape 6, mask 1, cascade 8, paint 2, decoration layers and effects 11, 2D transforms 12, depth
10, derive 1, text content 13, span restyling 2, text layout options 5, identity/caching/
transitions 5, composition 2) plus `node` and `atRest`; the header files its 2D transforms
under the "decoration layers" banner, which wants its own banner.

**VOCABULARY REVIEW OF Element's VERBS (user 2026-09-20, after seeing the list of 114).**
User-decided renames: `corners` → `borderRadius`; `justify` → `justifyContent`; `blend` →
`blendMode`; `flowAround` → `contentFlowAround`; `style(LayerStyle)` → `layerStyle`;
`styleSheet` → `applyStyleSheet`. User direction: "everything here should fall under cascade
maybe if it can", some things inherited, and the CSS keywords `inherit` / `initial` / `unset`
(reverses my earlier "skip inherit/initial"). User found confusing: `font`/`block` beside
individual verbs; `sampling`; `centered`/`outward`/`inward`/`clip` under shapes; stroke vs
boundary vs threshold vs echo; background vs backdrop; `appear`; the text-content verbs; the
text layout options out of context; `spanPaint`/`spanStyle` styling unlike elements;
`addSpanPass` "too unique".
PROPOSED in reply (awaiting the user's word — do not treat as decided): (1) every stylable verb
is a declaration (phase 2 widened to all of them); each declared field is
NotDeclared | value | Inherit | Initial (`unset` resolves per property); inherited by default,
as CSS: font, block fields, ink, custom properties, sampling/image-rendering; nothing in
layout, fill, shape, transforms, effects. Needs a tri-state field in weave's partials too.
(2) KIND-SPECIFIC VERBS MOVE TO TYPED LEAVES: `text()` returns a `Text`, `image()` an `Image`,
`band()` a `Band`, each converting to Element; about twenty "Text leaves only" verbs, `region`
and the three band verbs leave Element, so a wrong-kind call is a compile error, not a silent
no-op, and completion on `box().` stops listing text verbs; the CRTP declaration mixin keeps
chaining typed; a Rule's declaration block still holds every group. (3) RULE OF NAMES: where
CSS has the property, take CSS's name (camelCase), one spelling, no alias; otherwise name what
it acts on. Candidates offered: grow/shrink/basis → flexGrow/flexShrink/flexBasis; wrapLines →
flexWrap; aspect → aspectRatio; area → gridArea; sampling → imageRendering; effect → filter;
backdrop → backdropFilter; background (decoration beneath the fill — collides with CSS's
meaning of background) → underlay; boundary+threshold → one `outlineSource(...)` with the
coverage cut-off inside it; echo → a layer style; appear → fadeIn; clip → keep or
`overflow(Overflow::Clip)`; centered/outward/inward → one `formation(Formation)` on Band
(geometry's word); maxLines → lineClamp; ellipsis → textOverflow; spanPaint+spanStyle → one
`span(where, declarations)` using the same text declarations; addSpanPass → private; region →
sourceRect; thread/balanceChain → threadTo/balanceThread; paragraphs → paragraphStyles; mark →
anchor; distribute → distributeLines; reserve → reserveLineBand; live → liveLayout;
hitTestable → pointerEvents. KEEP: `fx`, `variationDrive` (approved kinetic vocabulary,
[[kinetic-typography-engine]]), `initialLetter`, `textFill`, `textStroke`, `annotate`,
`firstBaseline`, `fill` (SVG/CSS's word for shapes). OPEN for the user: `ink` → `color`?;
CSS longhands (`fontSize`, `fontWeight`, `lineHeight`, `textAlign`, `letterSpacing`…) writing
the same font/block lanes with `font(...)`/`block(...)` kept as the shorthands.

**NAMING PRINCIPLE (user 2026-09-20):** "some verbs need a prefix because they are confusing
on their own without some context like how layer could mean a lot but layerStyle is specific.
Yet there's layerStyle and effect which can be confusing." → a verb must read unambiguously
ALONE in a completion list (and in a Rule's flat declaration block): family prefix + aspect
when the bare word has other meanings. Proposed families (awaiting the user's word):
DECORATIONS, marks drawn from the node's outline — `decorateUnderFill` (today `background`),
`decorateOverFill` (today `overlay`), `decorateOverChildren` (today `foreground`), `stroke`,
`decorationOutline(...)` (today `boundary` + `threshold`), and `layerStyle` = a preset bundle of
those (`LayerStyle{under, over}`, the Photoshop layer style); FILTERS, pixel post-processing —
`filter` (today `effect`, the node's own rendered layer) and `backdropFilter` (today
`backdrop`, what is already painted behind it), both CSS's names; COMPOSITING — `opacity`,
`blendMode`; CACHE — `cache`, `cacheScale` (today `bakeScale`); TEXT — `textFill`,
`textStroke`, `textOverflow`, `textOnPath`, `lineClamp`, `initialLetter`.

**USER'S DECISIONS ON THE VOCABULARY REVIEW (2026-09-20, second round) — these supersede the
"PROPOSED" lists above where they differ.**
DECIDED: keep `background`, `overlay`, `foreground` (NOT decorateUnderFill…); `decorationOutline`
yes (folds `boundary` + `threshold`; user still found it unclear — explained as: which outline
every decoration follows: the box shape (like box-shadow), the glyphs (like text-shadow), or the
painted pixels cut at an alpha level (like filter: drop-shadow)); `layerStyle` yes; `echo` becomes
a layer-style preset; `filter` and `backdropFilter` yes; `blendMode` yes; `borderRadius` yes;
ALL flex and grid CSS names yes (`justifyContent`, `flexGrow`, `flexShrink`, `flexBasis`,
`flexWrap`, `aspectRatio`, `gridArea`); `imageRendering` yes; `region` → **`imageRegion`** (not
sourceRect); `cacheScale` yes; `contentFlowAround` yes; `maxLines` → **`maxTextLines`** (not
lineClamp); `textOverflow`, `textOnPath` yes; `span(where, declarations)` "makes sense";
`clip` → **`overflow`**; **`ink` stays `ink`**; **`hitTestable` stays** for now.
QUESTIONED: `appear`/fadeIn — "why does it need to exist? It can be a class in a stylesheet…
or opacity with a transition or bound value" → proposed: DELETE it (87 call sites → the longhand
`opacity(animate(from(0).to(1), how))` by script) and give the stylesheet CSS's `@starting-style`
(`startingStyle(Declarations)`: the style a node starts from when it mounts, eased by its
`transition`, taking its share of `staggerChildren` delay), which makes mount entrances
declarative for any property and usable from a class. `formation` still confusing, user
suggested "something alignment" → proposed `bandAlignment(Align::Center|Inner|Outer)` on the
Band leaf: it is the SAME idea as stroke alignment (`PathFormat::Align {Center, Inner, Outer}`
in compose) while geometry spells it `Formation {Centered, Outward, Inward}` — unify on
Center/Inner/Outer, renaming geometry's enum (ancestor owns it).
TEXT VERBS the user did not understand (thread/balanceChain "should get a paragraph prefix?";
anchor, distributeLines, reserveLineBand, liveLayout, annotate, firstBaseline unknown) →
explained and proposed with the `text` family prefix (awaiting the user's word):
`thread` → `textThreadTo(key)` (overflow continues in the keyed frame; InDesign threading, CSS
regions), `balanceChain` → `textThreadBalance`, `mark` → `textAttach(where, element)` (a child
positioned against a word/line/glyph the selector finds; CSS anchor positioning onto text),
`distribute` → `textVerticalAlign(Top|Center|Bottom|Justify)` (InDesign vertical justification),
`reserve` → `textLineMargin(before, after)` (room beside every line for ruby and marks),
`live` → `textWillChange` (CSS will-change: the measure or content moves every frame),
`annotate` → `textAnnotation` (ruby, emphasis dots, glosses; CSS ruby / text-emphasis),
`firstBaseline` → `textFirstBaseline` (what metric seats the first line: ascent, cap height,
x-height, leading, or an offset; InDesign first baseline offset, CSS text-box-edge),
`paragraphs` → `paragraphStyles`.
CONTENT MODEL (user: "we don't have a content model like inline, block, inline-block… Maybe we
should?"; "no box-sizing model, don't know if yoga handles"). Checked: block = an Element (a
Yoga flex item); inline = a run inside rich text; inline-block = `weave::RichText::slot(name,
size, baselineDrop)` filled by a Compose `slot` element — the model exists but is split across
two libraries and authored by hand (the slot's size is stated by the author). Proposed: NO
`display: inline` on Elements (Yoga has no inline formatting context; the paragraph engine is
it); ADD `display(Display::Flex|None|Contents)` (Yoga 3.2.1 has all three; `None` is a real gap)
and HTML-shaped paragraph authoring (`paragraph({"Hello ", span("world").fontWeight(700),
inlineBox(icon), "!"})`: strings and spans are inline, an Element becomes an inline-block slot
sized from its intrinsic size). BOX SIZING: Yoga 3.2.1 (shipped) has
`YGNodeStyleSetBoxSizing` (BorderBox default, ContentBox); Compose never calls it → add
`boxSizing(BoxSizing::BorderBox|ContentBox)`. Strokes are decorations and take no layout space
(CSS `outline`, not `border`), so the border in border-box is always zero here.

**USER'S DECISIONS, THIRD ROUND (2026-09-20, by prompt) — FINAL for these items:**
- `appear`: **DELETE, and NO `startingStyle`.** The 87 call sites become
  `opacity(animate(from(0).to(1), how))` by script; mount entrances stay verb-only; a stylesheet
  does not express them. (The `@starting-style` proposal above is REJECTED — do not build it.)
- Band side: **`bandAlignment(Center | Inner | Outer)`** on the band element AND one enum:
  geometry's `Formation {Centered, Outward, Inward}` is renamed to the Center/Inner/Outer words
  Compose's stroke alignment (`PathFormat::Align`) already uses; `centered()`, `outward()`,
  `inward()` go.
- Text-only verbs: **the `text` family as proposed** — `textThreadTo`, `textThreadBalance`,
  `textAttach`, `textVerticalAlign`, `textLineMargin`, `textWillChange`, `textAnnotation`,
  `textFirstBaseline`, plus `paragraphStyles`; with the earlier `maxTextLines`, `textOverflow`,
  `textOnPath`, `textFill`, `textStroke`, `contentFlowAround`, `initialLetter`, `fx`,
  `variationDrive`, `span(where, declarations)`.
- Content model, ALL FOUR chosen: `display(Flex | None | Contents)`;
  `boxSizing(BorderBox | ContentBox)` (border-box default); HTML-shaped paragraphs
  (`paragraph({"Hello ", span("world").fontWeight(700), inlineBox(icon), "!"})`, an Element
  becoming an inline-block sized from its own content); typed `Text` / `Image` / `Band` elements
  converting to Element, so kind-specific verbs leave Element and a wrong-kind call fails to
  compile.
Nothing in the vocabulary review remains open except names the coding pass discovers it needs.

**OPERATORS (user 2026-09-20: "I notice you haven't used any operator overloads on this
stuff"; then chose all three by prompt).** House idiom checked in code: `|` `&` `!` are SET
algebra (`weave::Selector` text selectors, compose `Parts` and `Spans`, geometry `Edge`, `Where`,
`Corner`), plus the `_px _pct _em _rem _lh _pw _ph` literals and vector maths. DECIDED:
(1) element selectors take the same set algebra as `weave::Selector`: `a | b` = selector list
(CSS `.a, .b`), `a & b` = compound on one element (CSS `.card.selected`), `!a` = `:not(a)`;
Python `|`, `&`, `~`. COMBINATORS STAY NAMED METHODS (`child`, `descendant`, `next`, `sibling`):
they are relations, not sets; C++ has no binary `~`; Python chains `a > b > c` into `and`.
(2) `+` joins stylesheets in order (`house + darkTheme + local`, later wins at equal
specificity) — `+` not `|` because order matters and the house `|` is an unordered union; the
sheet literal that includes sheets stays as well. (3) arithmetic on `Dimension` = CSS calc:
`+ - * /`, e.g. `width(2 * 1_em + 12_px)`, resolved to pixels in the cascade pass with the font
and canvas units (em, rem, lh, pw, ph, px, var); mixing `_pct` with another unit is REFUSED
(Yoga resolves percentages itself and has no calc) — say so at the call site, not silently.
Declarations merging stays a named function (it is ordered, not a union).

**LAYOUT MODEL AND THE WORD COLUMN (user 2026-09-20 afternoon, by prompt) — FINAL, supersedes the
third round's "HTML-shaped paragraphs":**
- The user noticed "we are using flex as default for everything" and asked about block,
  inline-block and flowing content. Facts checked: `box()` is a flex container that lays children
  DOWN the vertical axis until told `row()` (Yoga's default, the React Native model), `stack()`
  overlaps (every child absolute), `positioned()` skips Yoga; layout always runs LTR
  (`YGDirectionLTR`) and flex axes are PHYSICAL — writing mode lives inside a text leaf only.
- DECIDED: **keep the model and add NO new inline authoring** — no `paragraph({...})`, no
  `inlineBox`, no `display: inline` on Elements. An element inside a line stays today's spelling:
  `text(weave::rich(body).add(u8"press ").slot("key", {28, 18}).add(u8" to continue"))
  .children({box().key("key")…})` — a named slot with a stated size, filled by a keyed child.
  `display(Flex | None | Contents)`, `boxSizing`, typed Text/Image/Band and
  `span(where, declarations)` stay decided. (The 4m brief in the reshape script was edited to match.)
- DECIDED: **flex keeps `row` / `column` / `flexDirection` (CSS's words, physical, with a @trap
  that they do not turn under vertical writing); text columns take the `text` prefix at the
  Element and kit level (`kit::columns` → `textColumns`); SigilWeave keeps `column` as its own
  domain word.** (Added to the 4c-text brief.)
- How flowing content is said, for the reference's "Coming from CSS" page: block flow = `box()`
  (a flex column: children stack and stretch; no margin collapsing); a wrapping run of
  inline-blocks (chips, tags) = `box().row().flexWrap(Wrap::Wrap).gap(…)`; text around a figure
  (float / shape-outside) = `contentFlowAround(key, margin)`; text through several boxes
  (multi-column, regions) = `frame(story).key("a").textThreadTo("b")`; an element in a line = a
  rich-text slot.

**PSEUDO-CLASSES, EXTENDED (user 2026-09-20 evening: "can you support the new pseudo selectors too
like :where, :is, :*-of-type?").** `:is()`, `:where()`, `:not()`, `:first-of-type` and `:nth-of-type`
were already decided; ADDED: the whole of-type family (`:last-of-type`, `:only-of-type`,
`:nth-last-of-type`) and CSS's selector-filtered `:nth-child(an+b of S)` / `:nth-last-child(… of S)`.
TYPE MEANS ROLE; an element with no role has no type, so no of-type pseudo-class matches it (the
default I stated to the user; they may amend). `:is()`/`:where()` are selector lists, the same
value `|` builds; `:is()` and `:not()` weigh as their most specific argument, `:where()` weighs
nothing. Per-parent sibling indices by position and by role are computed once when a parent's
children are resolved, so each structural test is a lookup and the invalidation rule stays "a
changed child list re-resolves that parent's children". Still OUT: `:has()` (looks down; breaks
the single top-down pass), state pseudo-classes, attributes, ids, pseudo-elements. The 4l brief
in the reshape script carries this.

**`:has()` IS IN (user 2026-09-20 evening: "We really can't have :has? It would be nice to chain
things" — MDN's relational pseudo-class).** I had excluded it as "looks down; breaks the single
top-down pass"; that reason was WRONG for this architecture. Checked in `core/Cascade.cpp`: the whole
tree is described before the cascade runs, and `runCascade` already re-walks every instance from
the root whenever a description changes (`cascadeDirty`), so there is no incremental invalidation
to get wrong. Design: `:has()` takes a list of RELATIVE selectors (leading `>`, `+`, `~`, or none
for a descendant); chains and combines (`:has(a, b)` either, `:has(a):has(b)` both,
`:not(:has(a))`); weighs as its most specific argument; may not nest inside another `:has()`
(CSS's rule). Mechanism: one bottom-up sweep before the cascade pass, run only when a sheet in
force uses `:has()`, giving each node a small summary — a bit mask over just the class and role
names that occur inside some `:has()` argument — for its children and for its subtree; a simple
argument is a mask test, a complex one searches the subtree only when the mask says every needed
name is present; sibling forms read the parent's indexed child list. Keep the summary on the node
so a memo hit does not force a re-describe. Honest cost: an ancestor's style can now change because
of a descendant, so a texture-cached ancestor re-bakes when that happens. Typed builder: a named
`has(relative…)` method. The 4l brief in the reshape script carries this. Still OUT: state
pseudo-classes, attributes, ids, pseudo-elements.

**SCOPING CORRECTED — STRICT (user 2026-09-20 night: "I'd expect .page .swatch only to work under
that subtree if the stylesheet hasn't applied to its ancestors?").** They are right, and so is CSS: I
had claimed "ancestor compounds may match above the applying node, as CSS @scope does" — WRONG. MDN's
@scope page (checked): inside @scope a bare selector behaves as if `:where(:scope)` were prepended, and
scoped rules cannot escape the subtree (`:scope + p` is invalid). DECIDED: AN APPLIED SHEET SEES ONLY
ITS OWN SUBTREE — every compound of a selector must match the applying node itself or an element
below it; nothing above it and nothing beside it satisfies any part of a selector. The applying
node IS inside (friendlier than CSS, where the root needs `:scope`): a sheet applied on the `.page`
node matches `.page .swatch`, and `rule(".card")` applied on the `.card` node styles it; for that
sheet the applying node is the root of what it sees (an only child of nothing). A sheet that must
see an outer element is applied at or above it; custom properties still inherit across the
boundary, so theming by variables works through a scope. This supersedes item 7's "ancestor
compounds may match above it" and the same phrase in the matching notes. Fix launched on branch
`claude/css-selectors-scope` (one Opus agent, one commit, then merge).

**ONE STYLESHEET (user 2026-09-20 night: "we should use only one stylesheet … our new sheet should
handle anything weave would've done previously") — DECIDED; supersedes "weave::StyleSheet stays … and
converts implicitly".** Facts checked: inside SigilWeave NOTHING uses `weave::StyleSheet` /
`weave::Rule` except the header that declares them; their users are Compose (~32 files), the kits
(~16), ~46 sketches and 4 Python binding files. Weave's own need is `weave::TypeSheet` (a base style
plus name → font partial), which `RichText::add(text, styleName)` / `RichText::styles(TypeSheet)`
resolve named RUNS through; the paragraph layer never saw a block half. So: `compose::StyleSheet` is
the ONLY sheet an author writes; `weave::StyleSheet`, `weave::Rule`, `weave::rule` and
`Element::styleSheet` are RETIRED in reshape link 13 (by the migration engine: name-keyed rule N →
bare word for a role, `.N` for a class; a sheet's base → the font already in force); Weave keeps
`TypeSheet` as the engine's internal map, and Compose FILLS it from the one sheet when it builds a
text leaf's paragraph — a named run is matched as a virtual child of its leaf whose class is the
run's style name, so `.log .ts` styles the runs named `ts` inside an element of class `log`
(more than the name-only lookup it replaces; structural pseudo-classes over runs not required).
`StyleSheet::operator[]` whole-style lookups (kits, sketches) need a replacement or go; the sketch
kit's `Theme::styleSheet` becomes a compose sheet at the kit fold. Python loses `weave.StyleSheet`,
`weave.Rule`, `Element.styleSheet` then, which also ends the duplicate names in completions. The 4l
brief in the reshape script carries this. NOT started tonight (budget): it is the migration half of
link 13.

## Round 2026-09-21 (latest — wins)
- `ink` takes what `fill` takes (SurfacePaint); a plain colour behaves as before; `textFill` DELETED
  (leaf-only duplicate of the ink lane), `textStroke` stays. Lands in reshape link 4g.
- One `PaintAnchor` option on BOTH `ink` and `fill`, own-box convention: `OwnBox` (default, owner-chosen wording; a text
  leaf's own box is its text-metric box), `DeclaringBox` (the element that stated it), `CanvasBox` — CSS `-box` convention beside BorderBox/PaddingBox/ContentBox. The
  type name and the two non-default names are provisional. `fill` also gains background-origin
  (border/padding/content box); background-clip NOT adopted.
- Lengths: native `ch` and `pt`, ONE CSS length parser for C++ rule text and Python ("1.5em"),
  `compose.em/rem/lh/ch/pt` in Python. Lands in link 4j.
- OPEN: what joins the inherited set (transition, text-side incl. textStroke, cap/join, hitTestable,
  cacheScale were raised); box/layout/paint/effects stay non-inherited because they would double-apply.
- Full text: `reports/2026-09-20-parity-architecture/decisions-css-and-vocabulary.md`, last two sections;
  the 4g and 4j briefs in `workflows/stage-4-compose-reshape.js` carry them.

## Round 2026-09-22 evening (latest — wins)
- Inheriting node under its own `transition()`: OWN LANE toward the inherited target (CSS); ink gains it.
- `compose::Dimension` + custom-property table stay in Compose; weave keeps `Length`.
- Leftovers all approved as reshape link 15 (`4n-leftovers`): Weave colour seam → `material::Color` (then
  the SkColor4f caster if unneeded), Draw cap/join + `weave::kit::outline` → `geometry::path`, Python `band()`.
- 2026-09-22 late: feed-row / tinted / console TypeSheet maps → the one sheet in Stage 5 (name as class);
  `:empty` = CSS's rule (link 15); `select::child/next/sibling`, `notAnyOf`, Python `next`/`any` KEEP their names.
- 2026-09-22 22:10: calc storage = Chromium's way — 8-byte Dimension, handle into ONE counted table, entry erased at count zero, equality by value (link 15). Inline terms rejected (would close min/max/clamp).
- 2026-09-22 night: the paragraph lane is `paragraph()` / `weave::ParagraphBlock` (was block / weave::Block); reshape link 16, right after 15.
- 2026-09-22 23:55: the paint anchor takes a weave::Unit (per glyph/word/line restart) on ink and span — reshape link 17.
- 2026-09-23 00:00: `fx` → `textFx` verb AND namespace (supersedes "fx keeps its name"), link 16; `textWrap(Auto|Balance|Stable|Pretty)` and `textJustify(Auto|InterWord|InterCharacter|None)` longhands, link 18; justification takes no algorithm argument.
- 2026-09-23 07:30: PaintAnchor + BackgroundOrigin + the unit argument → ONE `PaintBox {Element, Padding, Content, Subtree, Canvas, Glyph, Cluster, Word, Line, Sentence}` on ink/fill/span/Rule; ink(colour) stays the whole call; reshape link 21, pre-merge.
- 2026-09-23 07:45: `lines::Marker::Arrow` confirmed (cap = stroke end, marker = arrowhead); no rename.
- 2026-09-23 07:55: fontStyle = FontStyle{Normal, Italic, oblique(deg)}, bare number allowed, CSS sign (positive leans right; migration negates today's sites) — inside link 20.

- 2026-09-23 08:05 (owner nitpick, agreed): Python gets `sigil.compose.units` (em, rem, lh, ch, pt, px, pct, pw, ph with `__all__`) so `from sigil.compose.units import *` brings every unit; the package keeps re-exporting them. C++ already has `using namespace sigil::compose::literals` / `sigil::weave::literals`. For the Compose Python increment, after the merge.
- 2026-09-23 08:10: `SpanDeclarations` → `SpanStyle` (inside link 21); `compose::Declarations` stays reserved.
- 2026-09-23 08:20: `weave::selectors::anyOf(list)` / `allOf(list)` — flat |/&, empty = nothing; Weave-owned; after the merge with the Compose Python increment.
- 2026-09-23 13:45: a colour inside font() also declares Ink (one lane, one bit) — inside link 21.
- 2026-09-23 15:05: `fontFamily` takes a CSS family list (first installed wins; generic names; one warning when none) — post-merge.
- 2026-09-23 16:40: textWrap(Auto) = Knuth-Plass when justified, greedy when ragged (post-merge, Weave + paragraph lane); KP learns inter-character slack.
- 2026-09-23 17:00: no textAlignLast longhand; only the last-line-fields defect is fixed (post-merge, with the breaker default).
