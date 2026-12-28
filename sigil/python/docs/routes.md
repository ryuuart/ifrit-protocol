# Curves and wires: `sigil.route`

`sigil.shapes.curve(points)` is the smooth curve through a run of points,
and `sigil.route.wire(source, target)` a line from one box to another.
Both answer a `Path`, so the pen strokes them and `sigil.arrange` sets
marks along them:

```python
from sigil import Graphics, arrange, route, shapes

graphics = Graphics(480, 300)
graphics.no_fill()
graphics.stroke("#efb87e")
graphics.path(shapes.curve([(20, 250), (120, 200), (240, 270), (460, 220)]))

line = route.wire((20, 20, 90, 40), (300, 110, 90, 40), corner_radius=10)
graphics.path(line)
with graphics.state():                                     # an arrowhead, where the wire ends and facing its way
    graphics.apply(arrange.on_path(line, "100%").transform)
    graphics.triangle(-9, -5, 0, 0, -9, 5)
```

A curve's `tension` is 0 until given: at 1 it is straight lines from
point to point, and below 0 it swings wider. `closed=True` brings it back
to its first point.

A wire joins two rectangles, each `(x, y, width, height)`, a `Rectangle` or
a thing by its `bounds`, so
`route.wire(tree.bounds("mic"), tree.bounds("mixer"))` follows the layout. A
rectangle of no size is a point: a port, or a bend in the open. It joins
the sides that face each other until `source_side=` or `target_side=`
says `"top"`, `"right"`, `"bottom"` or `"left"`, and its `kind` is one of

- `"elbow"`, the default: runs across and down, their turns rounded by a
  `corner_radius`. It goes round both boxes where it must, `clearance`
  away from them
- `"curve"`: one curve that leaves and enters square to the sides
- `"straight"`: from middle to middle, shown between the boxes
- `"arc"`: the straight one bowed clockwise by `bend` of its length, or
  the other way when negative

`sigil.route.through(stops)` is one line through a run of stops, each a
point or a rectangle at its middle. `kind="octilinear"` runs it as a
transit map's lines do, across, down and at 45 degrees; `corner_radius=`
rounds its turns; and two stops equally far from a point `around=` are
joined by the circle about it, so a run that keeps to a ring follows it.

`gap=` keeps both ends clear of the boxes. A wire painted under the boxes
it joins is a step in the `paint` list of the element that holds them,
which paints from that element's corner. So it reads each box by its `origin`
and the size of its `place`, and first translates back by the holder's own
`placed.origin`.

`sigil.arrange.nearest(path, x, y)` is the place on any path nearest a
point, such as the pointer's.

## Known limits

- `sigil.route.through` refuses a stop that is a row of a NumPy array, or an
  array of two numbers: `route.through(numpy.array([[0, 0], [10, 10]]))` is
  told that its `stops` is a rectangle. A stop is a point or a rectangle, and
  any run of two or of four numbers was meant to be one, as the points of
  `graphics.polygon` are. A test should assert that the path is the one of
  `route.through([(0, 0), (10, 10)])`. Until then give `stops.tolist()`.
- `sigil.route.through` raises `ZeroDivisionError` where two stops lie in one direction from `around` and all but as far, as those
  `arrange.on_ring` answers at `"3deg"` on rings of 20 and 20.8 do: it goes round by an angle that is nothing but rounding. It was
  meant to go straight from one to the other, as it does where the distances differ by more. A test should assert that it does
  for those two. Until then leave out one of them.
- `sigil.route.wire` refuses an element as `tree.find("mic")` answers it, though the text of the module says that
  it takes one and reads it where it stands. The two were meant to agree. A test should assert that such a
  wire is the one between their `tree.bounds`. Until then give it `tree.bounds("mic")`, or `thing.bounds` of what a component holds.
