# Drawing: `sigil.draw`

A `Graphics` is a surface and the verbs that draw on it, recorded into a
`Picture`. Lengths are units with y running down, angles are radians, and
state is a stack:

- the surface: `clear()` wipes it to transparent and `clear(color)` to a
  colour, and either puts the transform back

- paint: `fill`, `no_fill`, `stroke`, `no_stroke`, `stroke_width`,
  `stroke_linecap`, `stroke_linejoin`, `stroke_dasharray`, `fill_rule`; a
  paint is a CSS colour, numbers, a `Gradient`, an `Image`, a pattern of
  one, or a composition, and anything else is refused where it is given.
  `stroke([(paint, width), ...])` draws every outline once with each, the
  first on top, so `stroke([("gold", 5), ("black", 8)])` is a cased line;
  the pen's cap, join and dash are those of them all
- transform: `translate`, `rotate`, `scale`, `apply`, `reset_transform`,
  `push`, `pop`, and `with graphics.state():`
- shapes: `rect`, `square`, `circle`, `ellipse`, `line`, `lines`,
  `point`, `triangle`, `quad`, `polygon`, `arc`, `bezier`, `path`, and
  `begin_shape` / `vertex` / `quadratic_vertex` / `bezier_vertex` /
  `end_shape`. A circle is given by its middle and its radius, and an
  ellipse and an arc by a radius across and one down. The corners of a
  `polygon` are pairs, or an array of a row `(x, y)` each
- one mark many times: `instances(mark, position, rotate=, scale=, fill=,
  stroke=, opacity=, tint=, blend_mode=, stroke_scaling=)` draws a path, an
  image, a picture or another graphics at every row of an array, below
- layers: `with graphics.layer(opacity=, blend_mode=, blur=, shadow=, clip=,
  fill_rule=):` draws a group apart and composites it as one. `blur=` is the
  standard deviation of a Gaussian, and `shadow=` is `(x, y, blur, colour)`
  as CSS writes a shadow, whose blur is twice that deviation. `fill_rule=`
  says what of a `clip=` that crosses itself is inside it, `"nonzero"` or
  `"evenodd"`, whatever the pen's own `fill_rule` is. `blend_mode=` names
  how the group meets what is beneath it: a CSS `mix-blend-mode` name mixes
  their colours, `"plus-lighter"` sums them, and a 2D canvas's compositing
  name says which of the two shows. `"destination-out"` cuts the group's
  shape out of what is beneath and `"destination-in"` keeps what is
  beneath only inside it, which is a mask; `"source-in"`,
  `"source-out"`, `"source-atop"`, `"destination-over"`,
  `"destination-atop"` and `"xor"` are the rest. What is beneath is
  everything drawn so far in the enclosing layer, so a cut meant for one
  drawing is made inside a layer that holds that drawing alone. An
  `opacity=` beyond 0 to 1 is read as the nearer end, and a `blur=` that is
  below 0 or not finite is refused
- pictures and images: `image`, `draw`. `image` draws an `Image` at a
  place, stretched to a size if one is given. `source_rect=(x, y, width,
  height)` draws that part of its pixels, with nothing from beside the
  part at its edges, and `image_rendering="pixelated"` shows each pixel
  as a square where `"auto"` mixes neighbours. It draws a composition of
  `sigil.compositor` at the size it is given, which is the size the
  composition is made at. A maker is drawn as the composition that shows
  it, at the maker's own size when none is given. `draw` draws a
  `Picture`, or another graphics with whatever compositions it shows
- text: `text_style`, `text_align`, `text`, `text_layout`, `glyph` to
  place one glyph of a layout, `glyphs` to place many, and
  `text_on_path` to run text along a path. `text_style(font_family,
  font_size)` sets what text is drawn in, with `font_weight=`,
  `letter_spacing=` and the rest by name. `text` draws a string,
  set there and then, or a layout already set, so text that does
  not change is set once and drawn every frame; `text_align(text_align,
  text_baseline)` is which point of a string is put at the place given,
  `"left"`, `"center"` or `"right"` across and `"alphabetic"`, `"top"`,
  `"middle"` or `"bottom"` down; `text_layout` sets text
  without drawing it, and the layout it returns says how wide the text
  is. The fill paints the text, but for a span of a layout that states a
  colour, which keeps it. With `no_fill` a `text` is drawn in outline, with
  every stroke of the pen, its cap, join and dash. `glyphs` and
  `text_on_path` are always filled, in the layout's own colour where the pen
  has no fill. These verbs are the one way to draw text

`sigil.geometry.Transform` is a 2D transform as a value: `translate`,
`scale`, `rotate`, `skew`, `@` to combine, `inverse`, `apply`.

**Thousands of marks are one call.** `instances` takes a mark and arrays,
and draws the mark as if the pen moved to each place, turned, scaled and
drew it, in one operation with no loop in Python:

```python
import numpy as np

from sigil import Graphics, Path

graphics = Graphics(400, 300)
graphics.no_stroke()
chance = np.random.default_rng(1)
places = chance.uniform((0, 0), (400, 300), (5000, 2))
graphics.instances(Path.rect(-3, -0.5, 6, 1), places, rotate=places[:, 0] / 60, fill=chance.uniform(0, 1, (5000, 3)))
```

`position=` is a row `(x, y)` a place. `rotate=` and `scale=` are one number
for all or one for each, and `scale=` may be `(across, down)` for each. A
stroke is scaled with its mark, and with `stroke_scaling=False` it is as
wide on every mark as the pen draws it, and a gradient or an image it is
painted with stays where the pen is. Where the pen has several strokes each
is laid round every mark before the one over it, so marks that meet share
one casing, and a colour for each mark is that of the stroke on top, the
first. A path is drawn about its own origin in
the pen's paint, an image with its middle on the place and faded by
`opacity=`, and another
graphics or a picture as it was recorded, about its origin. `tint=` gives
each place a colour that all the mark paints is multiplied by, so a white
glow, a gradient or a sprite, takes any colour and keeps its fade. `fill=` and
`stroke=` give each place a colour of its own: an array of three or four
numbers from 0 to 1 a row, or a list of colours. `palette[index]` over an
array of colours is one from a palette.

`blend_mode=` is how each mark meets what is beneath it, the marks before it
among that, by the names `layer` takes: `blend_mode="plus-lighter"`
brightens where marks overlap. A name that changes what is beneath where the
mark is not, such as `"destination-in"`, is refused, and goes on a layer
round the whole call. A mark holds no layer of its own.

A path painted with a composition is a window onto it: the composition
stays where the pen is and each mark shows the part it lies over. A
graphics or a picture used as a mark may neither show a composition nor be
painted with one.

`graphics.lines(ends, stroke=, blend_mode=)` is the same for lines, each as
wide as the pen's stroke: a row `(x0, y0, x1, y1)` a line, or two points, so
the links of a cloth are `graphics.lines(cloth.positions[cloth.links])`.
`Path.lines(ends)` is the same lines as one path, and
`Path.polygons(corners)` many polygons as one: an array of shape `(n,
corners, 2)`, or a run of polygons that need not have as many corners as one
another. Many arcs of one sweep are an arc as the mark, each turned to where
it begins: `graphics.instances(shapes.sector(end=sweep, inner_radius=1,
radius=40), at, rotate=starts)`.

A gradient and an image go on past their edge as they are told to:

```python
from sigil import Gradient, Graphics, Image

graphics = Graphics(400, 300)
graphics.fill(Gradient.linear(0, 0, 20, 20, [("navy", 0), ("gold", 1)], spread_method="repeat"))
graphics.rect(0, 0, 400, 150)
checks = Image.from_rgba8(2, 1, bytes([255, 255, 255, 255, 0, 0, 0, 255]))
graphics.fill(checks.pattern("repeat", image_rendering="pixelated"))
graphics.rect(0, 150, 400, 150)
```

`spread_method=` is SVG's word on a gradient's three makers: `"pad"`, the
default, carries the end colours on, `"repeat"` begins them again and
`"reflect"` runs them back and forth. `image.pattern()` is the image as a
paint that repeats, and takes the same three words. An image's pixel is a
unit, laid from the pen's origin. A tile of any size, drawn rather than
given in pixels, is `sigil.fills.tile`.

`Gradient.linear` runs between two points, `Gradient.radial(x, y, radius,
stops)` outward from one, with `focus=(x, y)` the point its first colour
stands at when that is not the middle, and `Gradient.conic(x, y, start, end,
stops)` round one, clockwise from one angle to another in radians. An end
a whole turn, `math.tau`, past the start goes all the way round, and one
before it runs the colours the other way. Each stop is `(colour, offset)`,
the offset a number from 0 to 1, and a pair with the number first is
refused.

A `sigil.Path` is built by its makers (`rect`, `circle`, `ellipse`,
`polygon` and the rest, or `Path.from_svg`) or a verb at a time, and
every one refuses a number that is not finite by the name of its argument.
It answers what it is made of: `path.length()` and
`path.point_at_length(distance)`, the place that far along it and its
heading, `path.bounds()`, the `(x, y, width, height)` of the box round it,
`path.subpaths()`, each a path of its own, `path.is_closed()`,
`path.segments()`, SVG's letters with their numbers, and
`path.points(tolerance)`, the corners of the straight lines that stand for
its curves. `path.contains(x, y)` says whether a point is in the area it
fills, by `fill_rule="nonzero"` or `"evenodd"`, and `path.nearest(x, y)`
answers `(x, y, distance, gap)`: the place on it nearest a point, how far
along the path that is and how far from the point.

`path.transformed(transform)` is the path moved, by a `sigil.Transform`, by the
six numbers of one, or by a rule of your own: a function that says where each
place of the page goes, so that an outline is blown out, puckered, twirled or
bent. It is handed all the x and all the y of the path's places as two arrays
of NumPy's and answers two:

```python
import numpy
from sigil import Graphics, shapes

def twirled(x, y):
    turn = 1.2 * (1 - numpy.hypot(x, y) / 90)         # all of it in the middle, none at the points
    return x * numpy.cos(turn) - y * numpy.sin(turn), x * numpy.sin(turn) + y * numpy.cos(turn)

graphics = Graphics(200, 200)
graphics.translate(100, 100)
graphics.path(shapes.star(7, radius=90).transformed(twirled))
```

Sides and curves are cut first into pieces no longer than `step=`, a 64th of
the larger side of the path's bounds until given, so a straight side bends. Give
a shorter one to a rule that swings within less than that. A curve stays a curve,
a corner stays where the rule puts it, and a closed path stays closed. To move
a line by a distance along it and not across the page, see
`sigil.paths.displace`.

The values every module shares, `sigil.Path`, `sigil.Picture`,
`sigil.Gradient` and `sigil.Image`, are imported from the package
itself, not from the module that uses them.

## Known limits

- A `Picture` does not say how large what painted it was. `Tree(120, 144).picture(card)` answers one, and it is refused by
  `Brush(tip=picture)`, as the tree is by `Brush(tip=tree)`, and by `graphics.image(picture, 0, 0, 60, 72)`; `graphics.draw` puts it
  down by its corner, and to stand it by its middle the `120` and the `144` are written again. A drawing was meant to be a drawing
  wherever one is taken, at the size that it was made at. A test should assert that a picture of such a tree has a `width` of 120 and
  a `height` of 144, that a brush takes the tree and its picture as a `tip` and lays each as it does a graphics of that size with
  the picture drawn on it, and that `graphics.image` draws the picture over 60 by 72. Until then draw it on a graphics:
  `held = Graphics(120, 144)`, `held.draw(picture)`, which both take.
- `graphics.glyphs` and `graphics.text_on_path` fill their letters and pass
  over the pen's stroke, so with `no_fill` they are in the layout's own
  colour. They were meant to be drawn in outline then, as `text` is. A test
  should assert that under `no_fill` and a stroke,
  `glyphs(layout, [layout.rest(glyph) for glyph in layout.glyphs])` shows
  what `text(layout, 0, 0)` does. Until then outline a letter with the
  `stroke=` of a `sigil.glyphs.Piece`.
- What moves the pen inside `with graphics.layer():` still holds after it: a `translate(100, 0)` there has all that is drawn
  next stand 100 to the right. A layer was meant to give back the pen as it found it, as `graphics.state()` does. A test should
  assert that a rectangle drawn after a layer that moved the pen stands where it was told. Until then put a
  `with graphics.state():` round the layer.
- `graphics.text("words", x, y, text_align="right")` starts at `x` as if `text_align` were
  not there, since the word is of a text that is broken to a `width`. It was meant to end at
  `x`, as after `graphics.text_align("right")`, or to be refused where no `width` is given. A
  test should assert the one or the other. Until then say `graphics.text_align(...)` first.
- `graphics.text_align("right")` and `"center"` place a string and not a layout: `graphics.text(graphics.text_layout("words"),
  x, y)` starts at `x` after either, where the word itself ends or is centred there. Both were meant to stand alike, a
  layout being set once so as to be drawn many times. A test should assert that the two draw one picture. Until then take the
  layout's `width`, or half of it, from `x`.
