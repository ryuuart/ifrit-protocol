# Arranging: `sigil.arrange`

Where a run of things goes, and which way each one faces. These functions
answer places and draw nothing:

```python
from sigil import Graphics, Path, arrange

graphics = Graphics(400, 300)
for place in arrange.ring(200, 150, 90, 12):               # twelve round a ring, from twelve o'clock
    graphics.circle(place.x, place.y, 4)

curve = Path.from_svg("M 30 200 C 110 -60, 210 330, 310 60")
for place in arrange.along(curve, 14):                     # fourteen along a curve, facing along it
    with graphics.state():
        graphics.apply(place.transform)
        graphics.triangle(-7, -6, 9, 0, -7, 6)

for cell in arrange.cells(20, 20, 360, 260, columns=4, rows=3, gap=10):
    graphics.rect(*cell)
```

- `sigil.arrange.along(path, count)` deals places evenly by distance, or
  one every `spacing=`. `start=` and `end=` are the part of the path they
  are dealt over
- `sigil.arrange.ring(x, y, radius, count)` deals them at equal angles,
  clockwise. A radius of `(across, down)` is an ellipse, and `start=` and
  `end=` make an arc, with a place at both its ends
- `sigil.arrange.on_path(path, offset_distance)` and
  `sigil.arrange.on_ring(x, y, radius, angle)` answer one place, for a
  thing that travels or a hand on a dial
- `sigil.arrange.cells(x, y, width, height, columns=, rows=, gap=)`
  divides a rectangle, row by row. A `Rectangle` unpacks as `rect` takes it,
  `cell.center` is the place at its middle, and `cell.union(other)` is the
  block the two span. `cell.intersection(other)` is the block that both
  cover, of no size where there is none, and `cell.intersects(other)` whether
  there is one: two that only share a side have none

A `Placement` is `x`, `y` and `angle`, and its `transform` puts a drawing
made round the origin there, so `place.transform.apply(0, -20)` is the
point twenty above it as it stands. A run has a place at both its ends,
but for one that comes back to where it began, a whole ring or a closed
path, whose last place stops a step short of the first.

`sigil.arrange.contain(points, x, y, width, height, padding=)` moves and
scales an array of points alike both ways until it fits a rectangle, in the
middle of it, and `of=` has it fitted by the bounds of others, so a part of
a drawing lands where it lies in the whole.
`sigil.arrange.turtle(word, angle)` reads the word of an L-system a letter
at a time. `F` steps and draws, `f` steps, `+` and `-` turn, `|` turns
about, and `[` and `]` remember a place and return to it. Any other letter
is a place, a leaf or a flower. It answers a `Walk`: the `lines` it drew, the
`places` with the `angles` it faced at them, and which letter of the word
each came from, as `line_letters` and `place_letters`. Both functions need
NumPy, and a word is written out from its rules by Python:

```python
from sigil import Graphics, Path, arrange

word = "F"
for _ in range(3):
    word = word.translate(str.maketrans({"F": "F[+FL]F[-FL]F"}))
walk = arrange.turtle(word, "24deg")

graphics = Graphics(400, 300)
graphics.stroke("#8bd0bd")
graphics.lines(arrange.contain(walk.lines, 0, 0, 400, 300, padding=16))
leaves = arrange.contain(walk.places, 0, 0, 400, 300, padding=16, of=walk.lines)
graphics.no_stroke()
graphics.fill("#efb87e")
graphics.instances(Path.circle(0, 0, 2.5), leaves)
```

The options are CSS's motion path. A distance is a length or a share of
the path, `"25%"`, held at the ends of an open path and going round a
closed one, so `start="25%", end="125%"` is once round from a quarter of
the way. `offset_rotate=` is `"auto"` to face along the path, `"reverse"`
to face back along it, an angle to stand at that angle everywhere (`0` is
upright), or a word and an angle: `"auto -90deg"` points a drawing's x
axis out from a ring. A path that does not change is best arranged once
and its places kept, since they are values.

## Known limits

- `arrange.along` turns what it lays at a corner now by the side that comes in and now by the one that goes
  out: of four laid on the corners of a square, two face the one way and two the other. They were meant to be
  turned alike. A test should assert that the four differ by a quarter turn each. Until then turn each by its
  corner, `paths.corners(path)`, from `before` and `turn`.
