# Filters: `sigil.filters`

A filter is a function that takes a drawing and answers it filtered. A
drawing is a graphics, a tree, a page, a world, an image or another
composition, and the answer is a composition, so filters
nest and go wherever a drawing goes:

```python
from sigil import Graphics, filters

badge = Graphics(200, 120)
badge.fill("gold")
badge.circle(100, 60, 35)

graphics = Graphics(600, 120)
graphics.image(filters.blur(badge, 4), 0, 0, 200, 120)
graphics.image(filters.css(badge, "saturate(1.4) drop-shadow(0 4px 3px #0008)"), 200, 0, 200, 120)
graphics.image(filters.glow(filters.outline(badge, "white", width=2), radius=16), 400, 0, 200, 120)
```

- CSS's own, by its names and with its behaviour: `sigil.filters.blur`,
  `brightness`, `contrast`, `grayscale`, `hue_rotate`, `invert`,
  `opacity`, `saturate`, `sepia` and
  `drop_shadow(drawing, x=, y=, std_deviation=, color=)`.
  `sigil.filters.css(drawing, text)` reads a list of them as a stylesheet
  writes it, the first run first
- `sigil.filters.blur(drawing, (across, down), angle=)` blurs by one
  deviation across and another down, turned by the angle: `(12, 0)` smears
  along a line
- `sigil.filters.color_matrix(drawing, values)` is SVG's `feColorMatrix`,
  twenty numbers. The filters of CSS that change only colour are matrices
  too, and those nested in one another are one pass
- `sigil.filters.morphology(drawing, "dilate", radius=)` fattens what is
  drawn and `"erode"` thins it. `sigil.filters.outline(drawing, color, width=)`
  draws a line round it, with round corners, whole however thin what it
  goes round is
- `sigil.filters.bevel(drawing, size=, depth=, azimuth=, elevation=)`
  raises the drawing and lights its edges, in the words of SVG's lights:
  `highlight` is laid where an edge leans to the light and `shadow` where
  it leans away. `specular_exponent=` makes the edge shine
- `sigil.filters.displacement_map(drawing, by, scale=)` moves each point by
  the colours of another drawing; `turbulence()` of `sigil.fills` ripples it
- `sigil.filters.glow(drawing, radius=, strength=, color=)` lays the
  drawing over its own light, in its own colours or in one
- `sigil.filters.bloom(drawing, radius=, strength=, threshold=, knee=)` lays
  the light of what is bright in the drawing over it and round it, screened.
  A pixel is as bright as the strongest of its three colours: darker than
  `threshold` it gives none, `knee` brighter than that it gives all it has, and black gives none at any
- `sigil.filters.bright_pass(drawing, threshold=, knee=)` is that bright part
  by itself, for light spread otherwise: near and far at once is
  `stack(lamps, layer(light, blur=2, opacity=0.3, blend_mode="screen"),
  layer(light, blur=10, opacity=0.3, blend_mode="screen"))` where `light` is
  `bright_pass(lamps, threshold=0.2, knee=0.1)`

Lengths are in units and a filter looks the same at any scale. **A filter
draws within the size it is shown at**, so leave room round a drawing for
what spreads out of it, or filter
`stack(layer(drawing, transform=Transform.translate(20, 20)))`, which
stands 20 units in, and show that 40 units larger.
The numbers are uniforms, so a filter that moves with the clock is
compiled once. A shadow, a bevel, a glow and a bloom read their drawing twice, and
a filter nested in one is worked out twice. A filter of the sketch's own
is a `shader` over the drawing. A frame with a filter needs a graphics
device. Every one is shown in `sketches/filters.py`.

## Known limits

- `filters.blur` with one deviation across and one down asks no more than 64 places to a side, so from a
  deviation of some 22 on it steps over whole pixels, and a thin dark line comes out as a comb of finer ones. It was
  meant to be as smooth as the blur by one number. A test should assert that a line 2 wide blurred by `(60, 0)` grows
  darker at every pixel toward its middle. Until then blur by less and more than once, or make the drawing smaller first.
- `filters.outline` lays its line under all of the drawing and not only round it, so it shows through what is not opaque:
  under black at 0.3 a red one has the whole of it red. It was meant to be a line round the edge. A test should assert that the
  middle of a square of `rgba(0, 0, 0, 0.3)` is the same with the filter as without. Until then outline an
  opaque drawing, and lay the clear one over it.
- `filters.displacement_map` takes the place outside its map as a map of 0, which reads half the `scale` back. So as the
  `filter` of an element, which is made larger than the box, a map as large as the box and grey all over draws the box again past
  its right and bottom edges, by 8 for a `scale` of 16. A place with no map was meant to stay where it is. A test should assert that
  such a map changes nothing of a black box. Until then make the map larger than the box, or call the filter on a drawing.
