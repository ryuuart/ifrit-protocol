# Solids: `sigil.solids`

A mesh made from a path or from numbers, or read from a file. Each function answers a
`sigil.world.Mesh`, which `sigil.world.model` places in a scene:

```python
from sigil import shapes, solids
from sigil.world import World, directional_light, fit_camera, material, model, scene

star = model(solids.extrude(shapes.star(), 0.4, bevel_size=0.05), rotation=(0.2, 0.5, 0), material=material("gold"))
vase = model(solids.lathe(shapes.curve([(0.4, 0.9), (0.7, 0.2), (0.2, -0.6), (0.4, -0.9)])),
             position=(2, 0, 0))

world = World(640, 360)
world.render(scene(star, vase, directional_light(), fit_camera(3)))
```

- `sigil.solids.extrude(path, depth)` pushes what a path encloses into a
  solid, half of it before z = 0 and half behind. What is inside is what
  the pen fills: letters whose strokes overlap are whole, and an outline
  inside another is a hole where it runs the other way round, as
  `path.reversed()` does, or whichever way it runs with
  `fill_rule="evenodd"`. `bevel_size` turns the edges of
  both faces inside the outline and the depth, taking `bevel_thickness`
  of the depth, round in `bevel_segments` steps or with one a chamfer.
  One too wide for the narrowest part of the outline is made as large as
  fits there, the same all over, so a letter with hairlines has a thin
  bevel, and one long hair of an outline holds the bevel of all of it to
  its own width. Two parts that only touch, as the petals of a rose do in
  the middle, or that are joined by a neck too narrow and too short to
  see, each keep their own
- `sigil.solids.lathe(profile)` turns a path drawn to the right of the
  axis, or pairs of a radius and a height, round y; `start=` and `end=`
  turn it part of the way, and a few `segments` give it flat sides.
  `sigil.world.lathe(profile)` is that mesh as an object already
- `sigil.solids.superellipsoid(radii, exponent)` is a solid between a ball
  and a box, reaching `radii` from its middle along x, y and z: 2 is an
  ellipsoid, a higher exponent a box with its edges rounded over, and 1 has
  eight flat faces. `width_segments` round it and `height_segments` from top
  to bottom are how finely it is drawn
- `sigil.solids.read(file)` reads every mesh of a glTF (`.glb`,
  `.gltf`), `.obj`, `.stl` or `.ply` as one, a glTF's where its scene
  places them, and none of their materials or movement. `size=3` centres
  it and makes it three units long. Compressed and sparse data are
  refused by name. The path starts from the sketch's own file, and the file
  is read once for all that ask for it alike, as a picture's is; a `.gltf`,
  which may name others, is read at every call

A path's y runs down and a scene's up, so a solid stands the way its path
looks, about the same origin: draw it round (0, 0) and it turns about its
middle. Letters are a path too:
`solids.extrude(layout.outline(), 12, bevel_size=0.5)`,
scaled by the object that wears it.

Walls that turn by no more than `crease_angle`, `"30deg"` until said, are
lit as one curve, and past it there is an edge. A mesh that would hold
nothing, or a point at no number, is refused. A texture
covers each face edge to edge and wraps the sides once round. `parts=`
leaves some of an extrusion out, so its front wears one material and the
rest another:

```python
page_side = model(solids.extrude(path, 0.3, parts="front"), material=material(color_texture=self.page))
stone_side = model(solids.extrude(path, 0.3, parts=("sides", "back")), material=material("#d9d0b8"))
```

The same path and settings answer the same mesh, so either call may stand
in `draw`. So may `read`, since a file is read once until it changes on disk, but
not of a `.gltf`, which is read at every call: read that in `setup`. This module
needs NumPy (`sketches/mesh_generators.py`, `sketches/mesh_codecs.py`).

## Known limits

- `sigil.solids.read` takes no notice of a `crease_angle` where the file says how each point faces: `crease_angle=0`, which asks for
  flat faces, answers the mesh that is answered without it. The way a file says was meant to hold only where no angle is asked for. A
  test should assert that of a file with normals `crease_angle=0` has three points for each triangle. Until then work the way of
  each face out from `measures` and give it to `Mesh.triangles`.
- `sigil.solids.read` keeps the way a file says that its points face and never holds it against the way the triangles are wound, so a
  file in which the two are against each other is lit as from behind, with no word of it. It was meant to be told of. A test should
  assert a warning, with the name of the file, where most of the triangles are wound against their normals. Until then turn
  `measures[1]` about, or make the triangles run the other way.
- `sigil.solids.read` passes over the places on a texture that a `.ply` keeps as a list for each face, `texcoord`, and answers (0, 0)
  for every point, as of a file that has none, so all of a body wears one pixel of its drawing. They were meant to be read. A test
  should assert that the three pairs of such a triangle come back as its `uvs`. Until then give a point to each corner in the file,
  with columns `s` and `t`.
- `sigil.solids.read` keeps the places of a file in 32 bits as they are written, before `size=` brings them to the middle, so what lies
  far from the middle of its map is torn: of a sheet a fifth of a unit wide at x = 500,000, points a hundredth apart fall together,
  and two thirds of its triangles have no area. It was meant to be the sheet it is at 0. A test should assert that a `.obj` moved by
  500,000 answers with `size=1` as many points as it does unmoved. Until then take that off the numbers in the file.
- `sigil.solids.read` refuses a file that is not what its name says in the words of the parser beneath: a web page saved as `page.glb` is
  "Expecting value: line 1 column 1 (char 0)", and an `.obj` with a comma for its decimals one that "could not convert string to
  float". Each was meant to say what the file is and where it goes wrong. A test should assert that the first message says that the
  file does not begin as a `.glb`, and that the second names the line.
- A `Mesh` that is printed writes out every number it holds, however many a file had, and so does a message
  that shows what it is about. It was meant to say how many points and triangles it has, as its `describe` does. A test should assert
  that `repr(mesh)` is no longer for a thousand triangles than for one. Until then print `mesh.describe()`.
- `sigil.solids.lathe` of a profile that is level all along, a washer or the end of a drum, faces
  by the end it begins at: `[(0.3, 0), (0.9, 0)]` looks down and the same two the other way
  round look up. The side away from the axis is meant to be the outside whichever end comes
  first, and of a level profile neither is, which nothing says. A test should assert that the
  two orders make one mesh, or that a word says which way it looks. Until then write a level
  profile from its rim in for a face that looks up.
- `sigil.solids.lathe` turns the first outline of a path and leaves out the others without a
  word, so a ring drawn as two circles, one the hole of the other, is a solid ring. It was meant
  to turn every one, or to refuse such a path. A test should assert that two circles side by
  side make twice the points of one. Until then turn each by itself.
