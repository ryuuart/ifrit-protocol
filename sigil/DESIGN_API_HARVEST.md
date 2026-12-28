# Design and typography for the Sigil API harvest

**Try one resizable frame, one hollow title and two columns of type.** These three studies expose different kinds of work. The frame can become a fill. The title can already be composed with masks. Aligning the two columns requires a decision inside the line layout engine.

This companion to [the API harvest](API_HARVEST.md) reviews Sigil at `54bfb34fa`. It follows the sketch evidence in [the parity ledger](PARITY.md). All new spellings are proposals. Use the reference tools to name an author's intention. Only promise the behaviour demonstrated in a Sigil study.

For the [extension SDK review](SIGIL_EXTENSION_SDK.md), try packaging the nine-slice panel and animated lettering independently. Combine them in one sketch, change the caption, resize the panel and remove one instance. Record what each package can do through public APIs and what only the host can supply.

| Author's request | Today's route | Smallest useful change | Where it belongs |
|---|---|---|---|
| Resize a carved panel without distorting the corners | A local shader or several cropped images | A size-aware nine-slice fill | `sigil.fills` |
| Stack two outlines and put a highlight between them | Ordered paint steps and groups | Publish a worked example | `sigil.elements.paint` |
| Hide the ink and keep the inner shadow | Mask the original silhouette and fade the ink separately | A recipe, then a reusable effect if another caller needs it | `sigil.filters` and `sigil.compositor` |
| Find a face's axes and see where fallback actually occurred | Read font tables in a sketch, inspect layout run numbers | Face metadata and the resolved face of each run | `sigil.text` over `sigil-text` |
| Align body copy and marginal notes to a common grid | Manually offset the columns | Baseline grid with a shared origin | `sigil-text` |
| Keep a heading with the next two lines | Construct and measure separate passages | Paragraph break constraints across linked frames | Text layout first, optional editorial module later |
| Animate an inscription by word along a curve | Path placement and glyph motion exist separately | Preserve piece identity through placement | `sigil.glyphs` with `TextLayout` |

## 1. Nine-slice is an image mapping problem

A game panel usually needs a painted centre. A decorative mat needs an opening. A speech balloon may need asymmetric cuts and room for its tail. Keep four quantities distinct.

- **Source slices** locate the cuts in image pixels, in top, right, bottom, left order.
- **Destination widths** preserve the intended corner size in drawing units. Default them from the cuts divided by source density. Exporting at 2× should leave those units unchanged.
- **Edge repetition** chooses how the strip fits. Stretch distorts a motif. Round changes the period to fit whole copies. Ordinary repeat may crop a copy. Space leaves gaps.
- **Content insets** say where lettering can sit. They can differ from the ornament. Let the element own padding.

[CSS border images](https://www.w3.org/TR/css-backgrounds-3/#border-images) supply the vocabulary for cuts, widths, centre fill and tiled edges. [Android NinePatch](https://developer.android.com/studio/write/draw9patch) also separates stretch regions from the content area. A file reader for multiple flexible intervals would have a larger contract than a nine-slice fill. Defer it until actual assets require it.

**Start from [nine.py](sketches/outlines/nine.py) and [its visual comparisons](sketches/outlines/picture.py).** `draw_nine` skips the centre and draws separate rectangles. `Framed` maps a whole pixel back to one source region and clamps its sample half a texel inside that region. It samples the centre, assumes symmetric cuts and uses source width in both axes. Its shader repeats by count, with no explicit gaps for space mode. Its path counterpart `nine(outline, …)` moves geometry. Keep that operation separate so editable outlines remain available for strokes and hit testing.

**Observed on Metal.** With an opaque 12 × 12 source, cut 4 and a 17 × 13 destination, the top strip has nine units for two repeats. At x = 8.5 the cropped draws gave alpha **191** between neighbours of 255. The shader gave **255** across all three. At the centre the two routes gave 0 and 255 respectively. A transparent centre in the artwork can conceal this difference.

Proposed use for a mat with a 2× image, with the centre explicitly open.

```python
frame = fills.nine_slice(image, slice=(24, 32, 24, 32), density=2,
                         repeat="round", fill_center=False)
box(caption, background=frame, padding=(16, 22))
```

Prototype beside [tiles](python/sigil/fills/tiles.py). Accept a rectangular source and unequal cuts. When the requested widths overlap, reduce all four by the same factor. Specify zero cuts, empty strips and rounding ties. Start with stretch and round. Add repeat and space with explicit phase and gap tests. Reserve `border_image` for a feature that actually participates in element border painting. Document whether the first implementation requires a device.

**Second caller to build.** Pair the existing ornate frame with a filled pixel-art dialogue panel. Sweep width one unit at a time at 1× and 2× over a contrasting ground. Check opaque joins, transparent holes, sampling across atlas neighbours, corner proportions in a tiny box and unchanged padding. Use distinct colours on every edge to catch a swapped inset.

## 2. Separate an object's appearance from the image it produces

[Illustrator appearance attributes](https://helpx.adobe.com/illustrator/desktop/special-effects-styles/apply-graphic-styles/appearance-attributes-in-illustrator.html) give a good test for vector work. Can a designer move one stroke below a fill and blur only that stroke while preserving the original path? Sigil's [paint steps](python/docs/elements/extending.md) already order fills, strokes, content and bevels. `paint.layer` groups selected steps with opacity, blending, clipping or blur. Show an engraved badge using those steps before adding another style object.

[Photoshop Fill and Opacity](https://helpx.adobe.com/photoshop/desktop/create-manage-layers/apply-layer-effects/set-layer-opacity-and-blending-modes.html) expose a different question. Can the source disappear while its effects stay visible? Work from the original silhouette of the whole drawing. A box's [inset shadow](python/docs/elements/painting.md) follows the box. A shadow inside the letters of a title must follow the actual ink, including counters such as the hole in an O.

### A working inner edge

The following uses **current** [composition](python/docs/composition.md) calls. Give it an opaque title on a transparent surface with room around it. The inner edge is black, with no offset. The last layer controls the combined result.

```python
from sigil.compositor import layer, solid, stack

def etched(ink, fill_opacity=0, opacity=1):
    edge = stack(solid("black"),
                 layer(ink, blur=3, blend_mode="destination-out"),
                 layer(ink, blend_mode="destination-in"))
    return stack(layer(stack(layer(ink, opacity=fill_opacity), edge),
                       opacity=opacity))
```

For source alpha A, this gives an edge alpha of A × (1 − blur(A)). The isolated black surface keeps the erasure local. On a 40-unit square centred in a 64-unit surface, hiding the fill left alpha **111** just inside the edge and **0** at the centre and outside. Halving overall opacity gave **56** at the edge. Zero gave **0** everywhere sampled. This proves independent control for this recipe. Translucent ink needs a policy for how its intrinsic alpha contributes to the mask.

### What might earn a module

- **Use existing operations first.** [Filters](python/docs/filters.md) cover glow, bevel, drop shadow, outline, morphology and more. Combine a [mask](python/docs/masks.md) with a solid, gradient or tile for an overlay. Compare a multi-stroke vector title with a raster cutout. Preserve editable type until an effect needs pixels.
- **Extract reusable masks when needed.** For multiple inside, centre and outside strokes, shadow spread or an inner glow, study [the sticker's knife line](sketches/sticker_collection/sticker.py) and [the star's finishes](sketches/finish_on_outline/distances.py). One starts from pixels, the other from a path. A reusable signed distance could feed several profiles. Specify sign, units, holes, coverage threshold and maximum reach. Test a narrow counter and a translucent edge. A simple inner shadow already works without a distance field.
- **Split a style module only if several users need common ordering and bounds.** Try two independent consumers, a live title and an animated sticker. Keep effect order explicit, allow repeated strokes and shadows, distinguish source masks from final clipping, and reserve room for spreading effects. Existing filters can clip at the drawing extent and nested filters can evaluate inputs repeatedly. Measure intermediate surfaces before adding caching.
- **Keep backdrop operations in the compositor.** A rule that reveals a layer according to underlying brightness needs the backdrop as an input. A source-only filter cannot answer it. Specify group isolation, channel, colour space and feathered thresholds first. Compare [compositing groups](https://www.w3.org/TR/compositing-1/#groups) and [Photoshop contours](https://helpx.adobe.com/photoshop/desktop/create-manage-layers/apply-layer-effects/manage-contours.html). Contours reshape an effect's falloff independently of how a group sees its backdrop.

## 3. Typography has four different extension points

[Text layout](python/docs/text.md) already handles variable axes, OpenType features, optical kerning, justification limits, ruby, vertical composition, outlines, linked frames, exclusions and text on paths. [Glyphs](python/docs/glyphs.md) already split a layout and move its pieces. The following studies ask what information survives when two of those capabilities meet.

### A. Inspect a font and explain its use

[The type specimen](sketches/type_specimen/faces.py) reads tables from font files by hand. [The Python text API](python/sigil/text.py) lists families and returns a run number per glyph. For a designer, “which options does this exact face offer?” and “which face drew this character?” need separate answers.

1. Resolve an exact face, including the index within a collection. Ask for axis tags, names, minima, defaults, maxima and named instances. Compare with [OpenType fvar](https://learn.microsoft.com/en-us/typography/opentype/spec/fvar). Return an empty axis list for a static face. Explore the existing [skrifa dependency](crates/sigil-text/Cargo.toml) before introducing another parser.
2. Expose the chosen face, effective axes, synthetic styles and source character span for each shaped run. Use [the font store](crates/sigil-text/src/fonts.rs) and [shaped text](crates/sigil-text/src/shaped.rs). A feature tag in a table alone cannot certify that it changed a particular string.
3. Test with pinned fonts, a variable family, a static fallback and mixed scripts. Verify an axis endpoint and a missing character. Keep a specimen browser or font comparison UI in a separate optional tool. The facts about a run belong with its layout.

### B. Put baselines on the same grid

[The leading study](sketches/paragraph_setting/leading.py) and [the line-height code](crates/sigil-text/src/rhythm.rs) explain why equal box heights can leave type out of register. Here is a **current** probe.

```python
from sigil import text

for size in (11, 16):
    laid = text.layout("Able\nBaker", font_family="Helvetica", font_size=size,
                       line_height=1.2, line_height_step=21)
    print(size, laid.height, [(line.top, line.baseline) for line in laid.lines])
```

Both layouts measured 42 units, with line tops at 0 and 21. This machine gave baselines of 13.47 and 34.47 at size 11, versus 14.82 and 35.82 at size 16. The offset depends on the face. Assert alignment against a pinned font in a regression test.

Prototype a shared grid origin and interval, with [first baseline or all baselines](https://helpx.adobe.com/indesign/using/aligning-text.html) as the two modes. Choose the first permissible grid line that clears prior ink and required leading. Re-evaluate the available band when the baseline moves past an exclusion. Test two mixed sizes, a tall inline box, a heading and a frame whose top lies between grid lines. Check `measure`, painted positions, selection rectangles and overflow together. Moving the finished drawing would leave those answers inconsistent.

### C. Separate text ranges from paragraph breaks

- **Authoring rule.** [The opening of a passage](sketches/page_makeup/voice.py) finds the first five words or the first delimiter and builds a span. Try a small range calculation that returns existing span coordinates, using [nested styles](https://helpx.adobe.com/indesign/desktop/format-and-style-text/text-styles/created-nested-styles.html) as vocabulary. Specify whether the delimiter is included and what happens when absent. Test combining marks and punctuation. Sigil groups words by whitespace, which needs qualification for scripts without word spaces. An instruction to style the first rendered line also depends on wrapping and may change that line's width. Keep it out of the first experiment.
- **Layout rule.** Set a heading followed by body copy through [linked frames](sketches/page_makeup/chain.py). Add a keep-with-next count and a forced break before a paragraph to [frame layout](crates/sigil-text/src/frames.rs) only after testing them against existing overflow. [Editorial keep options](https://helpx.adobe.com/incopy/desktop/format-text/paragraph-formatting/formatting-paragraphs.html) describe the intent. Test a heading stranded at the foot, an impossibly short frame, and a chain of keeps taller than any frame. Ensure forward progress and report which constraint gave way.
- **Module threshold.** A publication module earns its place if a second article needs to coordinate named paragraph styles, section starts, linked text, illustrations and overset reporting. Keep individual line and frame decisions in the engine. A decimal-aligned table column is smaller still. Try the existing `text.TabStop` with [the plotting examples](sketches/plots.py) before changing `kit.table`.

### D. Let a moving word keep its marks and its path

[Path titles](sketches/moving_type/endless.py) and [piece animation](sketches/moving_type/calls.py) show the two halves. Keep one shaped layout and one mapping from source clusters to placed glyphs. Let an animation select words or pieces, supply a weight for each, then apply the motion in a stated coordinate system. “Rise” along the path normal and “rise” toward the top of the screen differ on a ring. [After Effects selectors](https://helpx.adobe.com/in/after-effects/desktop/animating-text/text-animation/animating-text.html) are useful vocabulary for varying influence independently of the animation itself.

Start with a ring inscription, a ligature and a combining accent. Verify that zero motion matches the existing placement, the mark stays attached and letter motion preserves the original advances. Then use [marked text](sketches/marked_text.py) and [a Japanese page](sketches/japanese_page.py) to decide ownership of underlines, emphasis and readings that span several pieces. A shared reading may need a group transform. Never duplicate it for every base glyph. Keep selector recipes in sketches until two animations share the same selection logic.

## Verification and decisions for Claude

**317 tests passed** on the device-enabled host for the current implementation. From `sigil/`, run the following selection.

```sh
.venv/bin/python -B -m pytest -q -p no:cacheprovider -rs \
  python/tests/test_fills.py python/tests/test_filters.py python/tests/test_masks.py \
  python/tests/test_compositor.py python/tests/test_glyphs.py python/tests/test_text.py \
  python/tests/test_text_fonts.py python/tests/test_text_places.py \
  python/tests/test_text_annotations.py python/tests/test_text_initials.py \
  python/tests/test_element_text.py
```

To repeat the pixel checks at scale 1, adapt the `drawn` helper in [test_filters.py](python/tests/test_filters.py) to the stated surface size. Put `sketches` on the import path for `outlines.nine`.

- Use all-white RGBA pixels, the default round repeat, `draw_nine(pen, src, 17, 13, 4)` and `Framed(src, 4)(17, 13)`. Read zero-based pixels (7, 1), (8, 1), (9, 1) and (8, 6).
- Draw an opaque white rectangle at (12, 12) of size 40 × 40 without stroke. Read (11, 32), (12, 32) and (32, 32) after `etched` with overall opacity 1, 0.5 and 0. Allow a small rounding tolerance across devices.

These are local spot checks of existing behaviour. They establish neither compatibility with another application's renderer nor complete CPU, platform or font coverage.

For each study, return the shortest working expression today, the proposed call if one is warranted, two concrete uses and a before-and-after frame or measured layout. Record the decision as **document**, **extend an existing module**, **split out a module**, or **leave in the sketch**. Update the [parity ledger](PARITY.md) when the drawing capability changes.
