---
name: requirements-2026-09-01
description: "User's requirement statements 2026-09-01 (nascent phase): derivation workflows as the spine (grids, frames, text decoration, annotation, repeat); tiling/infinite-canvas verbs; video + animated + external-program compositing (Syphon/NDI in) as a frame-source seam; layer styles must derive from coverage"
metadata:
  type: project
---

The user, 2026-09-01, still "in the nascent process of addressing
requirements":
- **Derivations** are the idea they find provocative: "compositional
  functions which build on results instead of creating this insane CSS /
  DOM structure ... enhance layouts successively without the burden of
  styling language". Wanted for grid layouts, text decorations, frames.
  Existing precedents: mark(Selector, Element), kit Frame, Divisions,
  Placers. Design spine: a value read off an element's RESULT (layout
  rects, baselines, outline, coverage, instance positions) another
  element builds from, without nesting.
- **Layer styles on text**: today textFill(Material) + effect stack reach
  glyphs (chrome text exists: styles::sunsetChromeText), but LayerStyle
  decorations dress the node's BOX outline, not glyph coverage. Fix =
  decoration derives boundary from coverage (layer alpha / glyph
  outlines). Liquid text = coverage→SDF→backdrop refraction.
- **Tiling / infinite canvas / infinite scroll**: material pattern::Tile,
  Texture tile modes, kit placers exist; NO element-level repeat/wrap/
  virtualised verb. Compose subtree → texture under a wrapping matrix is
  the mechanism.
- **Video / animated / composite from other programs**: GIF/WebP/AVIF
  animation decodes and plays (compose frameAt(elapsed)); NO video
  (AVFoundation/ffmpeg absent, SigilImage is decode-once), NO Syphon
  client / NDI receiver (product only publishes). Proposed seam: a
  frame-source value (video file | animated image | Syphon/NDI feed |
  compose subtree) yielding a material::Texture per scene time;
  world's importNative is the device door.
- Formats: PNG/JPEG/WebP/GIF/AVIF(dav1d)/EXR/HDR/TIFF/PSD/SVG yes;
  HEIC and JPEG XL no.

- **Libraries the user floated (names are THEIR call, † until picked):**
  SigilVideo (decode/stream/encode video; the frame-source seam);
  SigilExporter (write sketches/scenes out to popular formats: image
  sequences, mp4/gif/webm/ProRes, PDF/SVG); and renaming SigilLoader →
  SigilIO so access covers writing as well as reading. Proposed split
  by the existing access-vs-meaning boundary: IO = access both ways
  (URIs, mounts, sinks), Image/Video = meaning (decode AND encode),
  export = orchestration in sketch/book over those.

- **App-level performance** (user): "still performance issues in some
  of the 3D sketches. I think we should measure overall FPS of the
  application itself not specific cases" — the per-sketch --bench /
  --fps-gate lanes are not enough; the Sketchbook window's own frame
  rate (host overhead: readbacks, uploads, sidebar) must be measured.
- **Sketchbook UI** (user): "could use some design work and usability
  updates to a better UI. One that showcases the sketch better."

- **Sketchbook browser** (user 2026-09-01, after seeing the mockup at
  https://claude.ai/code/artifact/5516cb2f-b757-4f4e-a876-d20ffc250119):
  "I love the browser concept, but I also liked that the window remained
  open and I could just instantly switch between them" → the browser
  sits BESIDE the live canvas (overlay/side panel), never replaces it.
  Switching today deletes and rebuilds the whole live Host (fresh
  session, caches rebuilt, fps rings reset → 0 fps readout); proposal:
  keep the last few sessions resident and paused, swap which one
  presents; fresh-instance rule stays for reload-after-edit.

**How to apply:** these are requirements, not decisions; designs go to
the user as † proposals. Related: [[text-annotation-design]],
[[sigilworld-rewrite]], [[unified-vocabulary]].

CSS-STYLE 3D IN COMPOSE (user 2026-09-02, decided): per-node 4x4 from
an ancestor's perspective(d) + rotateX/Y/Z, translateZ, scaleZ, a 3D
origin, flattened at paint (CSS model) PLUS a preserve-3d container mode
where children share one 3D space and are depth-sorted (no
intersection); backface(Hidden|Visible) per node, default visible; hit
testing inverts the projection. Compose has 2D affine lanes + a
paint pipeline that already tolerates perspective (Transforms.h, the
text bench's SkM44 arm). Brief: scratchpad/compose-3d/BRIEF.md; runs
after the extraction pass (both touch compose core).

P5-STYLE CANVAS (user 2026-09-02, decided): †SigilDraw — a pen over
SkCanvas with p5's verbs (rect, ellipse, circle, line, arc, bezier,
triangle, quad, beginShape/vertex/endShape, text, image, translate/
rotate/scale, push/pop, background, fill/noFill, stroke/noStroke,
strokeWeight, random/noise, map/lerp/constrain, frameCount, millis);
a PEN OBJECT with push/pop (no globals); usable standalone in a THIRD
sketch runtime †sketch::Draw (setup/draw per frame, mouse from the
window) AND inside compose's custom() leaf. Draws with our silhouettes,
material paints, motion values, weave text behind p5's spelling.
Brief: scratchpad/draw/BRIEF.md.
User (same thread): 'you see the potential between mixing the forms' → both doors: compose::draw(pen program) inside a node AND †pen.element(Element, box) drawing a retained compose element inside the imperative loop (a small retained Composer per call site/key; the runtime owns the clock).
User: 'keep the verbage extremely close so you could nearly copy paste the p5js code over' → p5's names, argument orders/counts, modes (rectMode/ellipseMode/angleMode/colorMode) and defaults VERBATIM; ours are additive overloads on the same verbs; the pen object (no globals) is the one departure; README opens with a p5 sketch pasted in, side by side.
