# Shapes: `sigil.shapes`

Each function answers a `sigil.Path`, which the pen draws with
`graphics.path`, an element takes as its `border_shape` and a layer takes as
its `clip`. It is imported from the package: `from sigil import shapes`.

```python
graphics.path(shapes.star(5, x=200, y=120, radius=80))                     # the pen says where and how large
box(width=96, height=96, background="#c8743a", border_shape=shapes.star(5))  # an element stretches it over its box
```

CSS's basic shapes come first: `circle`, `ellipse`, `polygon`, and three
ways to say a rectangle: `xywh`, `rect` by its four edges, and `inset`, a
box of a width and a height stood in from its sides. CSS's `path()` of SVG
path data is `Path.from_svg`. A rectangle and a polygon take a `corner_radius` and CSS's
`corner_shape`: `"round"`, `"squircle"`, `"bevel"`, `"notch"`, `"scoop"`,
`"square"`, or the number CSS's `superellipse()` takes. A rectangle takes
two to four of either, clockwise from the top left, the shapes in a list
or in text such as `"bevel square"`, so
`corner_radius=(14, 0)` cuts one diagonal pair. A rectangle's radius may be
CSS's text too: `"45%"` of its side, or `"min(26px, 45%)"`, which leaves
some of every side standing. One below 0 is refused, as in CSS, and a
`min()` may hold another. Radii too large for the sides are scaled down
together, so a large one makes a pill, or with `"squircle"` a superellipse.

Then the ones CSS has no word for. They go round `(x, y)` at a `radius`,
the origin and 1 until given; what lies inside them is a share of the
radius; and angles run clockwise from three o'clock, a number of radians
or CSS's text, `"45deg"`:

- `regular_polygon(sides)`, and `star(points, inner_radius=)`, whose `waist`
  bows its sides in
- `sector(start=, end=, inner_radius=)`: a disc, a slice of one, a ring with
  an `inner_radius`, and with one of 1 the arc alone, open, to stroke or to
  run text along
- `blob(seed)`, the same for the same seed
- `spiral(turns)`, evenly spaced, or opening by its `growth`
- `ticks(count)`, lines to stroke, once round or from `start` to `end`;
  long ones among them are a second call with fewer, stroked over it
- `superellipse(curvature)`, the curve of CSS's `superellipse()`: 1 is a
  circle, 2 a squircle, 0 a diamond. An exponent `n` is `math.log2(n)`
- `rose(frequency)`, `lissajous(frequency_x, frequency_y)` and
  `trochoid(fixed, rolling, pen)`, a spirograph's line, each closed and
  drawn once over, and `harmonograph`, the open line of two pendulums that
  die away
- `arrow(x0, y0, x1, y1, width=)` runs from one point to another instead,
  a shape to fill

`parametric(at)` is the line a function of one number traces, from
`start=0` to `end=math.tau`, straight between its `samples` and closed
where it ends as it began.

`rounded(shape, distance)` bends every corner of any shape, from that far
before it along the outline to as far after it, so a sharp tip keeps its
reach. A path answers a path, its distance in the path's own units; a
function of a box answers another, its distance in the element's. A
distance of 0 leaves the shape as it is, and one below 0 is refused.

A shape whose corners are a fixed size is a function of its box, which
`inset` is, and `parallelogram(lean)`, a box whose sides lean by one angle
whatever its size. Name it once outside `draw`: a function written anew each
frame is a new shape each frame, and what holds it is painted again. What
`parallelogram`, `rounded`, `inscribed` and `contain` answer is equal
whenever it is made of the same values, and may be written in `draw`.

A path given as a `border_shape` is stretched until its own bounds lie on
the box. `inscribed(path)` lays it by the circle it is written about
instead, the one of radius 1 round the origin: the circle touches the box's
nearer sides, so a sector, an arc or a star of five points keeps its place
on it. `distance=` stands it in from the sides, and `object_fit=` is
`"contain"`, `"cover"` or `"fill"`. `contain(path)` holds a path to its
proportions by its own bounds, or by any other `view_box`, as SVG writes one.

```python
PLATE = functools.partial(shapes.inset, corner_radius=14, corner_shape="bevel")

box(text("Armed"), padding=16, background="#203040", border_shape=PLATE)
box(width=120, height=80, background="#8bd0bd",
    border_shape=shapes.inscribed(shapes.sector(start=2.4, end=7, inner_radius=0.8)))
box(width=96, height=96, background="#8bd0bd",
    border_shape=shapes.rounded(shapes.inscribed(shapes.star(5)), 9))
```

## Known limits

- `shapes.inset` and `shapes.xywh` raise a `TypeError` about a complex number for some values of `corner_shape` near 0 that are not 0,
  0.016 and 0.068 among them, so a corner that is moved through the bevel stops the sketch now and then. Every
  number was meant to be a corner. A test should assert that each thousandth from -0.5 to 0.5 answers a path.
  Until then give 0 for what is within a tenth of it.
- `shapes.contain`, `shapes.inscribed` and the other functions that take a path take a function of a width and a height too, though
  they cannot lay one, and it is refused as the element is painted, by an `AttributeError` that names neither. It was meant to be laid as well, or to be
  refused where it is written. A test should assert the one or the other of
  `shapes.contain(partial(shapes.inset, corner_radius=4))`.
- `sigil.shapes.rounded` goes by the sides a path is written with and not by those that are
  seen. `Path.transformed` with a function answers short straight lines, and of each no
  more than half is cut, so a square of 100 rounded by 8 loses its
  corners, and the same square after `transformed(lambda x, y: (x, y))` hardly anything. It was
  meant to cut as much from both, since short lines on one straight way have no corner between
  them. A test should assert that the two have one area. Until then round before the outline is
  moved, or join its straight sides again by `paths.union(outline)`.
