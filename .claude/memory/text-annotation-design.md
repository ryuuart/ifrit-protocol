---
name: text-annotation-design
description: "Parked design pass (user 2026-08-31): paragraph styling (line height/leading) and inline annotation (ruby, kenten, word labels) need a thought-out text-model design before any code"
metadata:
  type: project
---

UNPARKED 2026-09-01 — the user commissioned the design. Their framing:
- Paragraph styling is "a separate approach which needs to be designed";
  it coincides with FLOW LAYOUTS and "laying out lines correctly on the
  sigilweave front" (the weave side owns line placement).
- Layout customisation is lacking: "imagine InDesign style workflows
  where one paragraph is cut but continues at a separate spot" —
  threaded text frames / story continuation across frames.
- Annotation is "the ability to annotate alongside the text in general,
  which probably is a concern outside the rich text itself" — "a
  derivation and kit element", i.e. derived from the text's layout
  (units, rects, baselines) and placed by a kit element, not a rich-text
  feature. Ruby/kenten/labels are instances of it.
Ground truth: scratchpad/text-ground-truth.md. DRAFT DESIGN (2026-09-01): scratchpad/text-design/DESIGN.md — spine = derivations with declared reads (read-only vs RESERVING, the latter a layout input computed from the base's metrics, no cycle); Thread A ParagraphStyle per block (leading kinds, spacing = larger-of rule, indent as geometry answer, keeps Knuth-only, named styles in the StyleSet); B Story + frame().thread() chain, overflow normal on non-final frames, story-wide addressing, Western columns = threaded frames; C TextUnits published + annotate() sibling kit element, ruby = reserving, kenten per cluster, rest pose under motion; D decorations read a Boundary source (outline|coverage|glyphs) → layer styles on letters + liquid text. 11 decisions D1–D11 await the user.

Earlier facts (2026-08-31): Facts established 2026-08-31:
- Line height is NOT author-settable: the flow resolves pitch from the
  face (ascent+descent+leading); `ParagraphLayout::linePitch` reports
  the resolved value; no dial on TextStyle/TextOptions. A column's
  width in vertical mode IS that pitch.
- Word-level addressing EXISTS without hierarchy: selectors
  (sel::word/words/text/regex/sentence/line/style(name)/each(unit))
  + `mark(Selector, Element)` placing a child at the selection's rect
  (rest position under tracks). This is the non-recursive answer to
  HTML's tags — addressing over units, not nesting.
- Ruby that widens base spacing when a reading is longer than its
  word is a LAYOUT effect (weave), not a kit overlay.

Design questions the pass must answer: a paragraph-style model
(leading, spacing, indent, alignment — what belongs on TextStyle vs a
paragraph object); whether annotations are overlays (kit over mark())
or participants in layout (reflow); the user's own doubt about
inline labelling without HTML's hierarchy; kenten as marks vs
decorations; both writing modes throughout.

**How to apply:** do not build the line-height dial or ruby/kenten
piecemeal; commission the design (a DESIGN.md like the World
rewrite's, proposals marked †, names for the user to pick), then
phases. Related: [[kinetic-campaign-progress]],
[[kinetic-typography-engine]], [[animation-grammar-priority]].

RULE (user 2026-09-02): "Paragraph engine should be rooted from
SigilWeave. If it can't from SigilWeave, then SigilWeave needs to be
updated." Every paragraph-level mechanism (styles, struts, indents,
tabs, justification, keeps, first baseline, vertical distribution,
story + fill + threading, reserved bands, hyphenation, hanging
punctuation, CJK tables) is weave's public API; compose maps elements
onto weave and places annotations on the published units, nothing more.

TEXT CAMPAIGN LANDED 2026-09-02 (9c61a4d0 weave paragraph engine;
6a090dcb compose units/annotate/story/frames/kit; 39c58f19 core
declared Reads + weave Beside.h + halfLeading + baselineShift;
08471a29 README). Weave gained: ParagraphStyle/Set, Leading (face/
multiple/absolute/grid + halfLeading), IndentOptions, KeepOptions,
FrameOptions (first baseline, vertical distribution), ReservedBand,
TabStop (align + leader), 3-pass JustificationOptions,
HyphenationOptions + Liang Hyphenator (en-US subset in weave kit),
KinsokuTable/HangingTable (ICU boundaries filtered), layoutParagraph
firstWord resume, glyphOutline, Beside.h (ruby placement),
Strut::capHeight/xHeight. Compose: Composer::units/TextUnit,
Element::annotate + reserved bands, Story/frame/thread/kit::columns,
Boundary::Auto|Glyphs, kit annotate/ruby/kenten/dropCap/bullets/rules;
core Reads/orderByReads (compose orders its derive lists by it; the six
derivations NOT re-expressed). Parity table (50 rows, status each) in
src/sigilweave/README.md. NOT STARTED: Boundary::Coverage, warichu,
tsume, mojikumi, optical kerning, anchored-custom, nested drop-cap
style; PARTIAL: keeps enforcement at frame boundary, hyphenation zone,
balance. Five sketches written, unbuilt (sketches last); ruby_kenten's
46 px column was too narrow (widened to 70, unrendered);
paragraph_sheet segfault on leader runs fixed, unrendered.

REALTIME RULES (user 2026-09-02; concern: InDesign-level control vs
realtime animation): (1) greedy breaker is the DEFAULT; Knuth–Plass is
opt-in per paragraph style and runs only once a text's layout inputs
have SETTLED (greedy while live, one re-lay on settle); (2) line-break
cache per (paragraph, pixel-quantised measure, style): width sweeps
re-break only at unseen measures, height changes never re-break;
(3) automatic LIVE MODE: while a layout input is bound, hyphenation/
justification ranges/keeps are held cheap and restored on settle, with
an author flag to pin them on; (4) weave_layout_bench arms per new
feature and a stated budget (threaded-story re-fill under a fraction of
a 60 Hz frame) in the README. Given to the text-pass-2 agent.

CORRECTION (user, same day): the composer runs live every frame (Cheng Lou's realtime Knuth–Plass is the reference); greedy and the cheap live mode are budget degrades only. See [[kinetic-typography-engine]].

TEXT PASS 2 LANDED 2026-09-02: 22370677 keeps enforced at the frame
join (both breakers); 96704cb8 hyphenation zone; 9d63ac14 balance by
bisection (approximations stated); 80276948 mojikumi/tsume tables,
warichu, realtime composer precompute/windowed DP/`live`; 77ecccac
break store (32 LRU, keyed paragraph/word revision/block/setting/
measure-floor) + budgetMicroseconds degrade counted in degradedBlocks;
57082a34 optical kerning (outline-band distance to the face's even
pair; approximation stated); d3712b66 kit::Anchored, kit::NestedStyle;
f0989420/d0356184 Boundary::Coverage (A8 raster → SkRegion boundary,
256px staircase, stated); 82b1bab5 six derivations as core::Read;
09a18eac ICU rows; 97e9c4b4/bb8d350e Liang engine any-language + ICU-
derived kinsoku. Weave 289 / core 78 / compose 733 tests green; bench
arms even. Weave does NOT decide settledness: told `live`, reports
reusedBlocks/degradedBlocks. Private tree apps/spell-circle-canvas/
build-weave (gitignored) exists — delete when quiet. KNOWN: bare
`git commit` swept other agents' staged files into four commits
(content intact, messages wrong); compose_paint_test HANGS in
ComposePatternPan.ABoundPanMovesThePatternWithNoRedescribe (FINDINGS
7e955e07); compose_texture_test fails to compile at HEAD
(core::hardware::GpuDevice unqualified — hardware pass in flight).
Shared build/ gridlocked under three concurrent builders (load 85).

TEXT PASS 3 LANDED 2026-09-02 (3bbc9536, c719cc1d, 1b8bcf46, ca1ebc3c,
5cd3c7d3, bf917c93): "From compose" column in
src/sigilweave/FEATURES.md; new verbs Element::live(on, budget),
kinsoku, hanging, mojikumi(table, tsume), reserve, lineBreakLocale;
Composer::settling → {live, reused, degraded}; Instance::textComposing
joins the volatility fold (the one channel); sel::inFrame, sel::lines,
story-wide sel::line; beats span the chain for word/sentence/line
(cluster/glyph stay frame-numbered); nextMeasure for the widow rule;
balance per interval by proportion; coverage rastered at contentScale
(2048 ceiling). NOT REACHABLE FROM COMPOSE: warichu (needs a
FontContext at describe time — a new reserving mechanism). Still
partial: widow count greedy on KP blocks; bisection step-bound; not
started rows unchanged (paragraph border, char skew, balance columns,
wrap jump, path effects, frame grid). READMEs: weave 1135→339 +
FEATURES.md (894); compose 1703→801 + TYPOGRAPHY.md (1006); doc probe
reads both. CLAUDE.md points at both. All typography agent work is
COMPLETE; the sketch pass (74 stagger sites etc.) remains.
