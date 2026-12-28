# Curves in space: `sigil.curves`

`sigil.curves.curve(points)` is the smooth curve through points in space,
with the `tension` and `closed` that `sigil.shapes.curve` has in the
plane. Things are set along it, a body is swept along it, and it is drawn
in the picture a camera takes of it:

```python
from sigil import Graphics, curves
from sigil.world import World, cuboid, directional_light, fit_camera, material, model, scene

wire = curves.curve([(-2, 0, 0), (-0.5, 1, 1), (1, -0.6, 0), (2, 0.5, -1)])
eye = fit_camera(4)

world = World(640, 360)
world.render(scene(
    model(curves.tube(wire, 0.05), material=material("#8bd0bd")),
    [cuboid(0.04, 0.3, 0.3, position=place.position, rotation=place.rotation) for place in curves.along(wire, 12)],
    directional_light(), eye,
))

graphics = Graphics(640, 360)                              # the same curve, as a line over the world
graphics.no_fill()
graphics.stroke("#efb87e")
graphics.path(curves.project(wire, eye, 640, 360))
```

- `sigil.curves.along(curve, count)` deals places evenly, or one every
  `spacing=`, over the part from `start=` to `end=`, and
  `sigil.curves.on_curve(curve, offset_distance)` answers one. A distance
  is said as `sigil.arrange` says one, `"25%"` of the way included
- `sigil.curves.tube(curve, radius)` is a round tube with
  `radial_segments` sides, its ends closed until it is `open_ended`
- `sigil.curves.ribbon(curve, width)` is a flat band that stands along the
  curve's up, a drawing it wears running along the curve from left to
  right. `roll="-90deg"` lays it flat, and it is seen from behind when its
  material is `double_sided`
- `sigil.curves.sweep(curve, outline)` sets any outline along the curve, a
  star, a letter with its holes, a moulding's profile: a `Path` whose
  (0, 0) is on the curve and whose top is along the curve's up. It reads as
  it is drawn to one who looks along the curve from its start. An outline
  inside another is a hole where it runs the other way round, as
  `path.reversed()` does; unlike `extrude` it takes no `fill_rule`. A flat
  face closes each end, and a whole closed curve has none
- `sigil.curves.project(curve, camera, width, height)` is the curve as a
  `Path` in a picture of that size, parted where it passes the camera

All three are a `sigil.world.Mesh` for `model`, and take a `start=` and
an `end=` too, so a tube grows along its curve or a banner travels round it:

```python
from math import cos, sin, tau

from sigil import curves, shapes
from sigil.world import material, model

ring = curves.curve([(cos(turn * tau / 8), 0, sin(turn * tau / 8)) for turn in range(8)], closed=True)
rail = model(curves.sweep(ring, shapes.star(radius=0.2), end="75%"), material=material("gold", metallic=1, roughness=0.3))
```

`segments=` is how many rings each has from one point of the curve to the
next. Where the curve bends more tightly than a body is wide, the inside of
the bend folds over itself.

A place is a `Frame`: its `position`, and three ways square to each other,
`forward` along the curve, `up`, and `right` of both. Its `rotation` turns
a body's x axis forward, its y up and its z to the right, so a plane set
there reads along the curve. To turn a body in its frame as well, put it in
a group: `group(cuboid(1, 1, 1, rotation=(roll, 0, 0)),
position=place.position, rotation=place.rotation)`. A camera rides a curve by
`camera(place.position, further.position, up=place.up)`.

Frames start as near to `up=(0, 1, 0)` as they can and turn about the curve
only as it bends, so nothing flips where it bends the other way, and round
a closed curve the last meets the first. Over a long climb they may end up
leaning. `curve(points, upright=True)` keeps them as near to `up` as the
curve lets them all the way, which is what type on a ribbon wants. A bend
tighter than a tube's radius folds the tube into itself.

A curve and what is made of it are values, and the same arguments answer the
same mesh, so any of it may stand in `draw`. It needs NumPy
(`sketches/mesh_generators.py`).

## Known limits

- `curves.project` reads a camera of a function sketch as it stands when it is called and does not follow it, so a line drawn on a
  `canvas` over a scene whose camera moves stays where it was first; with a `fov` that is a computed it raises Python's own
  `TypeError` for a division; and a camera that looks straight down, which the scene shows with x up the page, is refused by it
  for lack of an `up`. It was meant to answer for whatever camera the scene shows, now and after it moved. A test should assert that a
  canvas that draws such a line is painted again as the camera's `position` follows a signal, that a computed `fov` is read, and
  that from straight above the line lies on the picture of a tube along it. Until then read what moves the camera in the drawing too,
  make a plain camera of it there, and state `up=(0, 0, -1)` for a plan.
- `curves.project` parts a closed curve at its own first point as well as where it passes the camera, so a ring of which one piece is
  seen is two paths, and a dash or a cap shows where the ring was begun. It was meant to be parted only where it is hidden. A
  test should assert that a ring with its first point in view, seen from inside it, has one subpath. Until then begin the ring at a
  point behind the camera.
- A closed curve with corners that is swept once round from one of them, `start="25%",
  end="125%"`, is crooked at that corner, so a square frame holds an eighth less than the same
  frame begun at 0. It was meant to be the same body. A test should assert that the two hold as
  much. Until then begin a lap in the middle of a side.
- A rail of `sigil.curves.sweep` that turns back on itself more sharply than a mitre reaches, by
  a tip of under some 29 degrees, comes apart there: the two sides end apart and the body is
  open between them. It was meant to be closed, as a stroke past its miter limit is, by a bevel.
  A test should assert that the mesh of a tip of 20 degrees has no edge with one triangle alone.
  Until then round the tip with a point more to each side of it.
