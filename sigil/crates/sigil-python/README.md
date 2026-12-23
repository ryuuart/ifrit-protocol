# sigil-python

The primitives as one Python extension module, `sigil._native`.

This crate is the whole of the boundary between Rust and the Python
package authors use, and it is deliberately thin. Each class wraps one
primitive and each method is one verb of it, taking numbers, text, bytes
and the other wrapped classes:

| Class or function | Wraps |
| --- | --- |
| `Path`, `Gradient`, `Picture`, `Image`, `Pattern`, `render_cpu`, `compare_images`, `check_paint` | `sigil-picture` |
| `Fonts`, `Flow`, `Paragraph`, `TextLayout`, `hyphenate` | `sigil-text` |
| `Page`, `check_declaration` | `sigil-page` |
| `Boxes` | `sigil-layout` |
| `Node`, `Device` | `sigil-compositor`, with `sigil-picture`'s GPU rasteriser |
| `World`, `Triangles` | `sigil-world` |
| `Syphon`, `SyphonReader` | `sigil-syphon`, on a Mac: a publication a finished frame's `Texture` is published through, and a reader that keeps another program's newest frame as a `Texture` |
| `parse_color`, `parse_duration`, `set_reporter` | `sigil-core` |

`Device` is the one class that joins primitives. It hands a frame's
surfaces to one compositor on one graphics device:

| A surface given as | Is made by |
| --- | --- |
| a `Picture` | the device's rasteriser, recording when the compositor asks, at the pixels a unit of whatever reads it |
| `(picture, width, height)`, a `Picture` with a size of its own in units | the device's rasteriser, into a texture that size at the pixels a unit of whatever reads it, its pixels rounded up, kept while the picture stands |
| an `Image` | an upload, once; an image is never drawn on, so the one it is says what its texture holds, and the upload is let go once no copy of the image is left |
| a `World` readied with a scene | the world's renderer, started on the same device, rendering into the texture the compositor hands it |
| a `Texture` on this device | whatever made it, before the frame; it is read where it is, and one on another device is refused |
| `(node, width, height)` in units, with a fourth number for how many times finer than its reader it is | the compositor |

The compositor makes them in the order they read one another, and
`Device.render` returns the finished frame as a `Texture`: the texture
it was drawn into, on the device, whose `image()` reads it back the
first time it is asked for. The texture is that frame's for as long as
the frame is held, and the device draws the next into another, keeping
a few of each size a recent frame was drawn at, so frames of two sizes
rendered in turn each find theirs. A world is one source of a frame: one
`World` under two names is refused. Each stream of
frames is a run of the compositor's, so a composition that reads the
frame before finds its own. `Device._kept()` counts what the device
keeps between frames (uploaded images, the images of the pictures it
rasterised, the textures frames are drawn into, the textures of surfaces
the compositor keeps while they stand), for a test to read.

A `Texture` is a picture that is a texture on the graphics device: a
finished frame, or one a library brought onto the device from outside,
which is what `SyphonReader.read()` gives. Each goes by a number of its
own, so whatever reads one as a surface is made again only when it is
handed another. A reader hands over the same `Texture` until a newer
frame has come, and another then.

A `World` is started on a `Device`. `stage` readies it with a scene and
what each texture the scene names is: an `Image`, or the name of a
surface of the frame, which the world then reads where the compositor
made it. A mesh of triangles in the scene is a `Triangles`, which reads
its points once when it is made, so a scene that shows the same one in
every frame hands the renderer the same lists without reading them.

A picture tells the compositor whether it has changed, so that one that
has not is not rasterised again. A `Picture` counts every time it is
reached to be changed; the device remembers the picture each name was
last drawn from and that count, takes the same picture at the same
count as unchanged without reading it, and compares another picture
with the one before it only while nothing has drawn on that one since.
A world asks the same of each surface it wears, and fills a texture
again only when the surface was made again. A `World` tells too: it goes
by the same number while it is readied with an equal scene, at the same
size, wearing the same images and the same names of surfaces, so a world
in which nothing moves is rendered once.

A refusal of what the caller wrote is a `ValueError` or `TypeError` in
the caller's terms; a failure of the machine is a `RuntimeError`.

`Image.from_rgba8` copies its pixels whole from anything that holds bytes
as a buffer (`bytes`, a `memoryview`, an `array.array`, an array of
NumPy's), and reads any other sequence a number at a time. `render_cpu`,
`Image.to_png` and `Texture.image` let other Python threads run while
they work.

## Boundary

Nothing an author composes with is defined here. A graphics, an element, a
scene, a composition, a sketch and a session are Python
(`python/sigil`), built on these classes. A method that would need a
model of its own belongs in a primitive or in Python.

Build it into a virtual environment with `maturin develop`, run from the
workspace root.

## Known limits

- `Device.forget` drops the compositor's history for a stream but leaves
  that stream's pictures in `Device.seen`. Their Python references can
  survive until enough more frames are drawn to age them out. A test
  should forget one of two streams and find its picture references
  released immediately, with the other stream's pictures and any
  finished frame the caller still holds intact.
- An uploaded image and a texture supplied by a caller get their
  versions from independent counters. A change of source under one name
  can therefore give a retained reader the same version for different
  pixels. A test should give the two sources equal local numbers and
  different colours, switch between them under a retained composition
  and require the second colour on the next frame.
