# Paths made of paths: `sigil.paths`

Areas united, cut and grown, lines moved sideways, and lines that pass over
and under one another. Each function takes paths and answers a `sigil.Path`:

```python
from sigil import Graphics, paths, shapes

ring = paths.subtract(shapes.circle(radius=60, x=90, y=90), shapes.circle(radius=44, x=90, y=90))
badge = paths.union(ring, shapes.star(5, radius=40, x=90, y=90))
halo = paths.offset(badge, 8, linejoin="round")

graphics = Graphics(400, 200)
graphics.no_stroke()
graphics.fill("#20303a")
graphics.path(halo)
graphics.fill("#efb87e")
graphics.path(badge)
```

- `sigil.paths.union(*paths)` is what any of them covers,
  `intersect` what all of them do, `subtract(path, *others)` what the first
  covers and no other does, and `exclude` what an odd number covers
- `sigil.paths.offset(path, distance)` moves the edge of an area outward,
  or inward when the distance is less than 0. `linejoin=` is `"miter"`,
  `"round"` or `"bevel"`, as for a stroke, with a `miterlimit`. The time it
  takes grows about as the corners do, and an outline of several thousand
  takes longer than a frame, so work that out in `setup`
- what of a path that crosses itself is inside it is said by
  `fill_rule="nonzero"` or `"evenodd"`, or for the first four a list of one
  for each path. A subpath left open is closed by a straight line. What is
  answered fills the same by either rule, slivers far thinner than the size
  of what was combined are left out, and where nothing is left it is a path
  with nothing in it
- `sigil.paths.displace(path, across)` moves the line of a path sideways,
  to the left of the way it goes, which is outside a shape drawn clockwise,
  or to the right below 0. `across` is one distance, a run of them spread
  evenly along the path, or a function of the distance along it, asked every
  `step`, so `displace(ring, lambda along: 6 * math.sin(along / 9))` lays a
  wave along an outline. The outer side of a corner goes round in an arc, as
  it does round the tip of a curve that turns back on itself, and
  the inner one is cut off. What it answers is straight lines, and it
  crosses itself where the path bends more tightly than it is moved. An
  outline whose places go by where on the page they are is
  `path.transformed(function)`

**Corners.** `sigil.paths.corners(path)` answers where a path turns, and
`sigil.paths.around_corners(path, reach)` the stretches of it within `reach` of a
corner, each from one distance along it to another, in order and apart:

```python
from sigil import paths, shapes

star = shapes.star(5, radius=60)
for corner in paths.corners(star):
    print(f"{corner.distance:.0f} units along, at {corner.point}, it turns by {corner.turn:.2f}")

near = paths.around_corners(star, 12)
share = sum(end - start for start, end in near) / star.length()
```

A `Corner` has its `point`, its `distance` along the path, its `turn` in
radians, to the right above 0, and the angle the path heads at `before` it and
`after`. A corner that is rounded is one, a curve between two straight lines: its
`length` is that of the curve and its place the middle of that, and at a point the
`length` is 0. A path has a corner where it turns by more than 30 degrees at a
point, or by more than the `threshold_angle` of the call says, `"10deg"`, so the
sides a circle is flattened to have none. `around_corners` is what an element's
`stroke_corners` draws; a stretch round the start of a closed path is two, at
either end of it.

**Weaving.** `sigil.paths.weave(graphics, strands, stroke)` draws paths
that pass over and under one another where they cross, or where one crosses
itself:

```python
from sigil import Graphics, paths, shapes

graphics = Graphics(480, 240)
band = [("#efb87e", 16), ("#101820", 22)]                      # a band, and a dark edge beneath
knot = shapes.trochoid(3, 1, 2.2, radius=100, x=120, y=120)
paths.weave(graphics, [knot], band)

rings = [shapes.circle(radius=52, x=x, y=y) for x, y in ((330, 90), (390, 90), (360, 142))]
blue = [("#6fa8c9", 9), ("#101820", 14)]
paths.weave(graphics, rings, [band, blue, blue], rule=paths.pairs((0, 1), (1, 2), (2, 0)))
```

`stroke` is a list of `(paint, width)`, the first on top and so the widest
last, for every strand, or a list of such lists, one for each. The strands
are drawn in the order given with the pen's cap and join, and then, wherever
one passes over, it is drawn again inside the line of the one beneath.
Strands may be of different widths. Whatever a weave refuses, a stroke or
what a rule answers, it refuses before it draws anything.

`rule=` says which passes over:

- `sigil.paths.alternate`, unless another is given, is over and under in
  turn along every strand
- `sigil.paths.sequence("over", "over", "under")` gives the crossings those
  orders one after another, and then again
- `sigil.paths.pairs((0, 1), (1, 2))` has strand 0 over strand 1 wherever
  they meet, and 1 over 2; two strands it does not name go by turns
- `sigil.paths.pinned({4: "under"}, rule)` is another rule with some
  crossings settled by their index
- any function of a crossing that answers `"over"` or `"under"` for its
  first strand

`sigil.paths.crossings(*paths, width=, rule=)` answers where they are, for a
sketch that marks them, chooses among them or draws the weave itself. Paths
cross where one goes over to the other side of the other, once, at a corner
or along a stretch they share; paths that touch, end on one another, or part
on the side they met on do not cross, so two closed paths cross an even
number of times. `width` is that of the widest stroke drawn, one number for
all the paths or a list of one for each.

A `Crossing` has its `index`, its `point`, its two passes `first` and
`second`, what the first does, `order`, the same two as `over` and `under`,
and its `turn`, its place in the order to draw the crossings in. A `Pass`
has the `path` it is on, by its place among those given, how far along it
the crossing is, as a `distance` and as a `share`, the `patch`, the stretch
of path to draw again, and the `area` its own line covers where the two
meet. By hand, draw every path, then go through the crossings by their
`turn` and draw each `over.patch` in the same strokes in a layer whose clip
is `under.area`.

Nothing is kept from one call to the next, so what does not move is worked
out once, in `setup` or in the body of a function (`sketches/stroke_atlas.py`,
`sketches/path_booleans.py`).

Limits: a strand is drawn again where it passes over, so a paint that is
see-through is denser there; draw the strands solid and fade the call by a
layer round it. Where three strands meet at one place and each is to pass
over the next, no order has all three on top, and one is cut short. Where
many lines run along one another, two that only touch may be answered as
crossing twice in one place, a line may go over twice running, and a pass may
be given a `distance` a little off the crossing's `point`. Where three
strands close together each pass over the next, a few pixels at the edge of
one may show the wrong strand. See `crates/sigil-path`.

## Known limits

- `paths.corners` measures each turn of a path against `threshold_angle` with no allowance for rounding, so where a path turns by just
  that much some corners are found and some are not: of the twelve of `shapes.regular_polygon(12)`, which turn by the 30
  degrees it goes by unless told, there are six, and which they are changes with the radius. They were meant to be all or none. A
  test should assert that at every radius a polygon of twelve sides has twelve. Until then state `threshold_angle="29deg"`.
