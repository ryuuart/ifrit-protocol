## Masks and tiles: `sigil.masks`, `sigil.fills`

`sigil.masks.mask(drawing, by)` is the drawing shown only where `by` lets
it, and is itself a drawing, the size of the first: `image` shows it, a
`stack` or an element takes it, and it can be masked again.
`sigil.fills.tile(drawing)` is a paint that repeats a drawing, an image or
a composition, and `sigil.fills.region(image, x, y, width, height)` is a
rectangle of an image as an image:

```python
from sigil import Graphics, fills, masks
from sigil.elements import linear_gradient

graphics, word, leaf = Graphics(400, 300), Graphics(300, 100), Graphics(24, 24)
word.text("MASK", 10, 80, font_size=90)
leaf.circle(12, 12, 8)

leaves = Graphics(300, 100)
leaves.image(fills.tile(leaf, repeat="round"), 0, 0, 300, 100)
graphics.image(masks.mask(leaves, word), 20, 20)
graphics.image(masks.mask(leaves, linear_gradient("to right", "black", "transparent")), 20, 150)
```

- `mode="alpha"`, unsaid, shows the drawing as far as the mask is opaque,
  and `mode="luminance"` as far as it is light, as CSS's `mask-mode` has
  them; `invert=True` shows the rest instead. A gradient is laid over the
  whole drawing: with two stops at one place it is a straight edge, and
  with stops that move a wipe. A feathered edge is a mask that was
  blurred, `stack(word).blurred(4)`
- both start at one corner in their own units. Images, worlds and
  compositions are stretched over the size, which `size=` states when it
  is not the drawing's
- `repeat=` is `"repeat"`, `"repeat-x"`, `"repeat-y"`, `"no-repeat"`,
  `"space"` or `"round"`, as CSS has them, or `"reflect"`, every other tile
  turned over; two of them are across, then down. `size=` is a width, two
  sides, `"contain"` or `"cover"`, and `position=` where the first tile
  lies, `"center"` or a pair of units or percentages; one that moves with
  the clock scrolls. `angle=` turns all the tiles, laid as they are, about
  that place, which is the first one's corner, or its middle at
  `"center"`. `image_rendering="pixelated"` shows each pixel of an
  image as a square where it is laid larger than it is; a drawing is
  sharp at any size and refuses it
- what depends on the room there is (`"space"`, `"round"`, percentages)
  reads the rectangle `image` shows the tile in, the box of an element whose
  `background` it is, such as `background=fills.tile(leaf, repeat="round")`,
  and as a pen's fill the whole graphics, unless `area=(width, height)` says
  another
- a region is one picture of a sheet of them, in whole pixels. It is
  copied once and kept, so it may be asked for in every frame, and nothing
  of its neighbours shows at its edges. For a window that slides over an
  image, fill a shape with the image and move the pen
- `sigil.fills.frame(sheet, index, columns=, rows=)` is the region of one
  picture of a sheet of equal ones, counted row by row and round again, so
  `frame(sheet, time * 12, columns=4, rows=2)` plays it
- `sigil.fills.Spritesheet(image, description)` is a sheet of pictures of
  any size by the JSON TexturePacker or Aseprite writes beside it, as its
  text or as `json.load` read it. `frames["logo.png"]` is a picture by its
  name and `frame("walk", time * 12)` one of a run, going round;
  `animations` are all the runs. A run is a tag of Aseprite's, played the way
  it says, one the file lists under `animations`, or pictures named alike up
  to a number. A picture that was turned or trimmed to fit the sheet is
  upright and whole again. How long Aseprite holds each picture is not read,
  and a description of several sheets is refused, as is one with a part
  missing or unfit, by the name of the picture and the part

A mask by alpha is vectors, so a frame that is one, or a `stack` with one
in it, needs a graphics device only where its drawings do. By luminance it
needs one, as a tile does, and as `image` does for any drawing shown in
another. `sketches/layers_and_mattes.py` shows each.

