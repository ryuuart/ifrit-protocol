---
name: compose-planar-lighting-boundary
description: "DECIDED 2026-10-04 (supersedes the 10-03 \"freeze planar\" decision) — World owns ALL lighting and physically based shading; Compose rasterises a page's material channels and never shades; one light vocabulary (World's)"
metadata:
  node_type: memory
  type: project
  originSessionId: 388249f9-b075-4711-be2b-0425fb90e973
  modified: 2026-10-04T20:18:14.288Z
---

Owner direction, in two steps:

**2026-10-03:** Compose lights a page and stops there (planar executor frozen; 3D via World).

**2026-10-04 (supersedes it):** "any physically based rendering should just sit in Sigil World, including lighting modeling." Lights can be occluded, stand in 3D, carry environment parameters — so World owns the lighting vocabulary and the shading. The owner does not want two lighting vocabularies. A Compose app with no World shows lit materials flat (owner confirmed).

**The agreed shape (my proposal, owner agreed in conversation; proof not yet built as of 2026-10-04):**
- Compose renders a lit page to a SET of channel textures (base colour, normal, roughness/metalness, emission) — e.g. `TextureScene` producing `material::texture::TextureMaps`.
- That set dresses an ordinary World surface (`material::surface::program(TextureMaps)`); World's lights, environment, occlusion shade it. The frame comes back as the window or as an image in a Compose page.
- One World surface per lit layer (translucent lit layers cannot share one channel set).
- Neither Compose nor World links the other; a helper for "one flat page lit straight on" lives in something that links both.
- Order: (1) channel output from Compose, (2) port ONE study (`carved_marks`) to a World set as proof, (3) only then retire Compose's `scene()`/`light()`/`lighting()` and Material's Skia lit pass (`material/skia/Lit.cpp`, `LitSurface.sksl`). Do not delete first.

**How to apply:** do not grow the planar lit pass or Compose lighting verbs; do not add lighting vocabulary outside World. FINDINGS entries about page-vs-set shading differences and the Surface-frame environment normal become moot once the lit pass is retired — do not spend effort fixing them in place without asking.

Related: [[sketch-framework-and-grimoire]].

**Addendum 2026-10-07 (owner):** World owning lighting does NOT retire Compose's FAKED layer styles. Photoshop-style layered effects (aqua gel, y2k chrome, bevel, inner shadow, outer glow, phosphor, text fills) are Compose's own 2D fakes and must keep painting without any scene or light; they broke with the lit pass and are queued in FINDINGS ("the faked layer styles a page wears no longer paint"). Also queued: stock materials "missing something" (unnamed), a Python Page binding so Compose drives a body's materials from Python (owner wants carved_marks + metal_linework combined in Python, no geometry doing the material work), and wet_glass_console's cost.
