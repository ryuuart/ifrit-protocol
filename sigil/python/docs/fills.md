# Fills: `sigil.fills`

Fills that are worked out and not drawn: patterns, noise, grain, and
colours laid by how far a shape is. Each function answers what `shader`
answers, a composition, so a fill goes wherever one does: the pen's
`fill` and `stroke`, for shapes, outlines and text, `graphics.image`, an
element's `background`, a text's `color`, a layer of a `stack`:

```python
from sigil import Graphics, fills, shapes

graphics = Graphics(400, 300)
graphics.fill(fills.stripes("gold", "navy", size=6, angle="45deg"))
graphics.rect(20, 20, 160, 100, 12)

graphics.fill(fills.turbulence("#0b1e26", "#8bd0bd", type="fractalNoise", base_frequency=0.01, num_octaves=4))
graphics.circle(300, 70, 50)

star = shapes.star(radius=50, x=200, y=210)
graphics.image(fills.distance(star, ("navy", -3), ("gold", -3), ("gold", 0), ("transparent", 20)), 0, 0, 400, 300)
```

- `sigil.fills.stripes(*runs, size=, angle=)` repeats its runs of colour
  along a line; `sigil.fills.rings` repeats them outward from a point and
  `sigil.fills.rays(*runs, count=)` round one. A run is a colour, or
  `(colour, width)`, so `stripes(("white", 1), ("transparent", 19))` is a
  rule every twenty units, and a `stack` of two such is a grid.
  `softness=` is how wide the blend between runs is
- `sigil.fills.checker(first, second, size=, angle=)` is squares by turns
- `sigil.fills.dots(*colors, spacing=, radius=, jitter=)` is a dot to each
  square of a lattice, over a `background` that is see-through until
  said. `jitter=1` scatters them, and `radius=(1, 4)` gives each a size by
  chance, which is a speckle. `"transparent"` among the colours leaves that
  share of the squares empty
- `sigil.fills.turbulence(*stops, type=, base_frequency=, num_octaves=, angle=, seed=)`
  is noise in the words of SVG's `feTurbulence`, laid along the colours
  it is given; the pattern of a seed is this library's own. A stop is a
  colour or `(colour, place)`, from 0 to 1 or `"60%"`, so two at one place
  cut the noise into patches, and stops drawn close about 0.5 give it
  contrast. A place may lie outside 0 to 1, for less of it. With no colours it is the
  filter's own four channels. `evolution=` changes it where it stands, and
  comes back to where it began at every whole number. A frequency across
  and another down draw it out along a line, and `angle=` turns the line:
  `base_frequency=(0.01, 0.2), angle="30deg"`
- `sigil.fills.grain(drawing, amount=, size=, angle=)` lightens and darkens
  a drawing by chance: a colour, another fill, an image or any other
  drawing. `size=(40, 1.5), angle="10deg"` is the grain of wood
- `sigil.fills.distance(path, *stops, repeat=)` lays colours by how far
  from a path's outline they stand, each `(colour, place)` in units, less
  than 0 inside: a soft edge, a border, a glow, or all of them at once,
  and with `repeat=True` contours. It costs more the more curves the path
  has

Lengths are in units, or text such as `"8px"`, and a fill looks the same
at any scale. `scale=` enlarges `stripes`, `rings`, `dots` and `distance`
whole, every length in them, about where they are laid from. Each is laid
from `x=` and `y=`, which move the fill and leave the shape; as any
composition a pen paints with, it covers the size of the graphics from the
pen's origin, so a fill for a shape left of or above that origin is shown
with `image` under a `layer(clip=)`. An element's `background` or `stroke`
needs none of that: it is laid from the corner of the box and goes on past it
every way.

The numbers are uniforms and only how many colours there are changes the
program, so a fill that moves with the clock is compiled once:
`stripes("gold", "navy", y=time * 20)`. A fill of the sketch's own is a
`shader`. A frame with a fill needs a graphics device.

## Known limits

- The fills of `sigil.fills` are drawn for no element, so they have no
  `color` to take and refuse `"currentcolor"`.
- `sigil.fills.distance` measures to every line that a path is written with, those that lie inside
  what is filled among them. So where two of its outlines overlap, as the bars of a cross do and
  the strokes of a letter in many variable and Chinese fonts, a border, a glow or a slope runs
  along the lines within. It was meant to go by the edge of what is filled, as `solids.extrude`
  and the pen do. A test should assert that a cross of two rectangles is as deep just inside
  their crossing as `paths.union` of it. Until then give it `paths.union(outline)`. A shadow with `inset=True` in a
  `border_shape` of such outlines is cast from the lines within in the same way, and was meant to go by the same edge.
- `sigil.fills.grain` and `sigil.fills.turbulence` ask one point of each pixel, so where a grain or a
  feature is smaller than a pixel they sparkle at full strength, and shimmer as they are scaled. So does a `tile` of an image with
  `image_rendering="pixelated"` that is laid smaller than it is. All were meant to turn into their
  mean colour, as `stripes`, `dots` and `checker` do. A test should assert that `grain("gray",
  amount=0.6, size=0.2)` at one pixel a unit spreads no wider than the same at eight pixels a unit, averaged by
  eight. Until then keep a grain and a feature as large as a pixel, and leave such a tile at `"auto"`.
