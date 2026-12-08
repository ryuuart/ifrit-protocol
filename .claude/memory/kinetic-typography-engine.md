---
name: kinetic-typography-engine
description: "The kinetic type campaign — GlyphFx audit verdict, six-layer engine plan, console:: deletion, and the user's 21 resolved design decisions"
metadata: 
  node_type: memory
  type: project
  originSessionId: b3f0862b-20d9-4e24-8927-d6786db327ba
  modified: 2026-08-22T13:32:01.407Z
---

As of 2026-08-20 the design review "The Kinetic Type Audit"
(https://claude.ai/code/artifact/3cf057ab-6020-46bb-935f-1e51a0aeef33) is fully
decided — the user answered all 21 open calls interactively. Direction, not yet code.

**Verdict (accepted):** GlyphFx is a glyph-transform stagger (5 floats, one track,
no word/line/sentence identity, PaintStyle dropped while animating). Six-layer plan:
1 identity plumb into GlyphInfo, 2 units, 3 tracks, 4 paint-complete kinetic draw
(bucket on whole PaintStyle — ends the glyphFx × textFill/onPath/textStroke/echo/
variationDrive mutual exclusion), 5 per-unit SkSL, 6 richer GlyphMod.
`variableDrive` in the user's vocabulary = `variationDrive` in code.

**Decided vocabulary (do not re-open):** engine word `fx` (verb `.fx()`, presets
`fx::rise` etc.); granularity `unit::Glyph/Word/Line/Sentence`; the (selector,
effect, stagger, progress) tuple is `track`; streaming helper `feed`; style
registry `StyleSet` living in SigilWeave beside TextStyle; relative selectors
`sel::each(unit::Word).take(3)/.drop(3)`; seq crossfade `.xfade()` on the ending
phase, hard-cut default.

**Decided policy:** NO markup of any kind (producer helper declined — spirit of
the boundary wins; mixed text = `rich()` builder + selectors). `feed()` lives in
its own component header (Console/Instances tier). Console.h: rebuild the daemon
scene on feed()+StyleSet and DELETE Console.h in the same change. Quantization
defaults stay, per-track opt-out stating cost. Stagger gains From::Random,
From::Edges, distribution ease. GlyphMod first wave = colorMul + axis +
codepoint override + skew/non-uniform scale (user chose to include the per-glyph
matrix draw path in wave one, overriding the defer recommendation). Layout
options get fluent Element setters where general; hand-built Paragraph remains
the escape hatch. Shader tier: text-as-sampler route proven in a ComposeSketch
study first. Weave API window: ONE revision batching the identity plumb and the
paint-complete drawBatched entry. Campaign order approved: 1+4 core, 2–3 riding,
5 parallel sketch, 6 with 4.

**Parity doctrine:** spirit, not letter — the libraries are separate; parity
means first-class declarative reach, and byte-exact reproduction is guaranteed
by the custom() canvas escape hatch, never owed by the Element API. All four
parity workstreams still earn first-class spellings: path-flow marquee
(LineSetFlow-backed onPath), non-rect flowAround, pills + query/marker exposure,
vertical CJK.

**Engineering requirements pinned by the review:** tracks must be comparable
values (presets by value, lambdas keyed) so settled kinetic rows prune — today
any glyphFx node never prunes structurally; seq/mix are pure value combinators
(no clocks — loops come only from wrapping bound progress); codepoint scramble
gate: equal-advance charsets stay paint-only, proportional ones reshape.

**Round two decisions (2026-08-22), governing the backlog campaign:** the
schedule becomes a value under the MUSICAL vocabulary — `cues({...})` for an
irregular table, `Beat` for a resolved unit (rect/unitIndex/startMs/localT/
active), `composer.beatsOf(key, trackIndex)` for the query. Beating over the
whole text is OPT-IN (`.beatsOver = beats::Text`); self-scoped numbering stays
the default so nothing existing moves. Effect combinators are `fx::keys`
(keyframe table, subsumes seq) and `fx::hold` (identity/invisible before the
unit's beat opens). The gallery FPS mislabel resolves by emitting BOTH numbers
(modeled headroom + measured presented) with plate_ledger's gate failing on
EITHER, so GPU-side regressions the present gate is blind to start failing.

**Why:** multi-session campaign; these are settled decisions the user made explicitly.
**How to apply:** use the decided vocabulary in any text-animation work; don't
re-litigate the verdict or re-ask the 21 calls (register table lives at the end
of the artifact); per [[animation-grammar-priority]] any NEW naming still gets
proposed, not picked.

ORIGIN (user 2026-09-02): SigilWeave was inspired by Cheng Lou's work
on realtime Knuth–Plass text animation and custom typographic layouts.
"Be prepared for unsettled text to be unsettled": the composer must run
EVERY FRAME on animated text — precompute per-word/hyphen widths and
penalties at shape time, per-frame work = the break DP alone (bounded
active window, no allocation), break cache for repeated measures; the
greedy path is only a BUDGET DEGRADE (counted, stated), never the policy
for live text. Supersedes the 'greedy while live' rule of the same day.
User (same day): "Settled text is a unique case for us. We animate a
lot, including content." → content churn is normal: per-word shape/
width/penalty precompute keyed by (text, style), a changed string
re-shapes only changed words; the DP runs on the current word array
every frame; unit identities survive neighbour changes; bench arm:
600-word story, 5% words replaced per frame under the live composer.
User (same day): 'we still cache where we can and if text is settled, we should absolutely take advantage of that' → settled text runs no DP (break cache answers) and bakes; settledness reported through the ONE motion settledness answer, not a second spelling.
RULE (user 2026-09-02): "Do not regress the performance and
capabilities we currently support for SigilWeave. It is a pretty mature
library." All weave tests green; weave_layout_bench arms identical or
faster (report movers, never rebase); the plain-text path byte-identical
and paying nothing for the new opt-in machinery; no capability narrowed
(vertical, TCY, columns, ellipsis, exclusions, path text, tracks,
decorations). A conflict is reported, not resolved by changing
behaviour.
User (same day): 'I am open to rewriting or reshaping as long as we don't regress performance or functionality' → the contract is the existing tests (unchanged) and bench arms (identical or faster); internals may be rewritten freely under it.
