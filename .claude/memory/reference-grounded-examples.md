---
name: reference-grounded-examples
description: "User directive — ground all Compose examples/designs in REAL references (game UI archives, Web Design Museum y2k, P3R, Islamic tessellation, real posters), and the correct mental model for materials/brushes"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 1cf86b5d-7ea3-4647-8dee-8b9ca905e8d5
  modified: 2026-07-21T19:38:51.088Z
---

Compose examples must be STUDIES OF REAL REFERENCES, never invented fictions:
game UI archives (Game UI Database / interfaceingame), the Web Design Museum
(y2k / late-90s niche design), real games (Persona 3 Reload's menu language),
real art (Islamic tile tessellation / girih), real typographic posters.
Added 2026-07-21: Windows Vista/7 AERO glass (title-bar glass, Start orb,
aurora bands); Josef MÜLLER-BROCKMANN modular-grid posters (Beethoven arcs,
Musica Viva — real grid math + type scale); KINETIC TYPOGRAPHY as practiced
on Behance/IG/Pinterest (stagger reveals, masks, wave/elastic per-glyph
moves — the concrete timing/easing grammar).
User called out my invented scenes (EMBER GATE etc.) as "hyper specific" —
analyze real work first, then generate examples from that grammar.

**Why:** the library exists to reach real visual culture; invented examples
neither validate the API against real demands nor teach the user anything.

**How to apply — the user's vocabulary (2026-07-21):**
- **Materials = runtime-PROCEDURAL TEXTURE GENERATION**, not PBR: generate
  and RE-generate pattern backgrounds at runtime (parameterized, seeded —
  e.g. a girih tessellation generator applied to different elements).
- **Brushes = the LINE vocabulary between elements** (connectors/rails/
  borders): tapered, calligraphic, textured, glow strokes.
- **Photoshop route as a PEER to shaders**: fake bevels/metal/chrome/glow
  via gradients + blend modes + blurs (layer-style compositions — the y2k
  creative look), alongside SkSL for the direct route. Both supported.
- **Color transforms (OCIO) = optional VFX pass, LOW priority.** Done,
  opt-in; do not invest further.
- **Top priority: expression correctness + ERGONOMICS** — "it shouldn't
  feel like hacking and shoehorning a design."

Added 2026-07-21 (line-vocabulary directive): the brush/path styling keeps
defaulting to DASHED LINES — the user wants intricate line patterns as
first-class values: multi-line (double/triple rails), bolded spines,
arrows/terminals, and richer runs. Prefer building at Skia-style
EXTENSION POINTS (custom SkPathEffect-like seams) — note the public Skia
API seals SkPathEffect subclassing (onFilterPath is in src/), so the
equivalent seam is ours: comparable geometry-op values on the Decoration
outline (landed as <sigilcompose/Lines.h>), with raw sk_sp<SkPathEffect>
kept as the escape hatch. Apply the same extension-point thinking to
other integration seams when stock Skia runs out.

Also 2026-07-21: before shipping such effects, GROUND them in existing
open-source implementations from other languages/ecosystems (Leaflet
polyline decorators/offsets, Mapbox line casing, rough.js, QGIS/OSM-carto
line symbology, tldraw arrows…) — "more confirmation and grounding", the
same rule as the visual references but for ALGORITHMS. Proven twice: the
line-grammar pass (REFERENCES §9) fixed a real convention violation
(arrow tips), and the user-suggested P3R-recreation mining (Ultipuk
Godot / deltea Svelte / two CSS traces) CORRECTED three §1 claims we had
invented from screenshots (sticker SCATTER not uniform skew; pink-wedge
+ red-echo selection not cyan flood; soft shadows — hard stacks are P5)
and delivered exact shader/scene parameters. GitHub recreations of game
UIs are a first-class reference source — search for them BEFORE
transcribing from screenshots.

Reinforced 2026-07-21 (third time — make it reflexive): the rule covers
SMALL tweaks too. Tuning a transit-map river's waviness by eye was the
slip — the grounded question was "how does the TfL map draw the Thames"
(octilinear band per the published TfL colour standard), not "what
amplitude looks watery". Before ANY visual parameter tuning: name the
real artifact, check the real convention/code, then set values.

Related: [[compose-review-direction]], [[compose-sketch]].
