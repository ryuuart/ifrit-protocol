# sigil-python

The primitives as one Python extension module, `sigil._native`.

This crate is the whole of the boundary between Rust and the Python
package authors use, and it is deliberately thin. Each class wraps one
primitive and each method is one verb of it, taking numbers, text, bytes
and the other wrapped classes:

| Class or function | Wraps |
| --- | --- |
| `Path`, `Gradient`, `Picture`, `Image`, `Pattern`, `render_cpu`, `compare_images`, `check_paint` | `sigil-picture` |
| `combine_paths`, `offset_path`, `displace_path`, `path_crossings`, and `Path.transformed` by a function | `sigil-path` |
| `lay_dabs`, `check_brush`, `ribbon_path`, `hatch_path` | `sigil-brush` |
| `Fonts`, `Flow`, `Paragraph`, `TextLayout`, `hyphenate` | `sigil-text` |
| `Page`, `check_declaration` | `sigil-page` |
| `Boxes` | `sigil-layout`, with `sigil-elements` for the texts of its leaves |
| `Tree` | `sigil-elements`' tree of what is painted: each part of an element goes by a number of its own, and those of several are added together |
| `Node`, `Device` | `sigil-compositor`, with `sigil-picture`'s GPU rasteriser |
| `World`, `KeptScene`, `Triangles`, `Instances` | `sigil-world` |
| `Syphon`, `SyphonReader` | `sigil-syphon`, on a Mac: a publication a finished frame's `Texture` is published through, and a reader that keeps another program's newest frame as a `Texture` |
| `Video`, `Playback`, `VideoWriter` | `sigil-video`: an open file whose frames at any times are `Texture`s, where on it a moment of a clock falls, and a file being written |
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
which is what `SyphonReader.read()` and `Video.frame()` give. Each goes by a number of its
own, so whatever reads one as a surface is made again only when it is
handed another. A reader hands over the same `Texture` until a newer
frame has come, and another then. A `Video` hands over the same `Texture` for the same frame
of the file, for as long as one turn after another asks for it.

`Video.frame` lets other Python threads run while it waits for a decoder,
and told not to wait it never does. Any of them may ask the same `Video`
for its size, its length and its rate meanwhile, or for a frame, which
comes after the one waited for; told not to wait, it still waits its turn.
`sigil-video` is no feature of this
crate that a build may leave out: on a Mac it reads through the system's
own framework, and what it reads otherwise it reads through the program
`ffmpeg`, looked for when a file is opened, so it asks nothing of whoever
builds it.

A `World` is started on a `Device`. `stage` readies it with a scene and
what each texture the scene names is: an `Image`, or the name of a
surface of the frame, which the world then reads where the compositor
made it. A mesh of triangles in the scene is a `Triangles`, which reads
its points once when it is made, so a scene that shows the same one in
every frame hands the renderer the same lists without reading them.

A `KeptScene` is a scene whose things exist from one frame to the next.
`mount` adds bodies, groups, lights and cameras and answers a number for each,
`add_materials` adds what the bodies wear and answers a number for each of
those, and `look_through` names the camera of several. What is written crosses
in three calls a frame however much it is: `place` takes a buffer of the numbers
and one of rows, a position, a rotation and a scale each, `set` one list of
`(node, property, value)` and `set_materials` one of `(material, value)`. Each
answers the numbers of those that were let go, which stop no other. `World.stage_kept`
readies a world with it, and `World.counts` tells what the world then did. The
scene is shared with the world, not copied, so it is readied once a frame,
after the writes.

What is asked of a `KeptScene` is one call a question: `to_global` and `to_local`
take a number and a point, `bounds` a number, and `project` and `ray` a point and the size of the frame,
and `raycast` and `raycast_from` answer all that is met in the one call, each as a tuple
with the body's number.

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

`Boxes.give` takes every style that changed since the last layout in one
call, each once with all the boxes that take it. `Boxes.set_texts` gives
leaves the paragraphs they show, and `Boxes.compute` then measures those with
no call into Python: it calls the function it is handed for the other leaves
alone, and answers the boxes it moved and the texts it laid out at another
length than before. What that function raises is what the caller reads,
before any refusal of the layout's own, and fonts that are setting another
text are a `RuntimeError`.

Images, textures, pictures and worlds are each numbered by a count of
their own, so the device hands the compositor each number as a `Version`
that names which of the four it is for. A name that stands for an image
in one frame and a texture in the next is then read afresh, whatever
their numbers.

A refusal of what the caller wrote is a `ValueError` or `TypeError` in
the caller's terms; a failure of the machine is a `RuntimeError`.

`Image.from_rgba8` copies its pixels whole from anything that holds bytes
as a buffer (`bytes`, a `memoryview`, an `array.array`, an array of
NumPy's), and reads any other sequence a number at a time. `render_cpu`,
`Image.to_png` and `Texture.image` let other Python threads run while
they work.

Python lets an object go on whichever thread drops the last name for it or
runs the collector. A `Device` and a `Texture` are used and freed on any
thread. `Boxes`, `Fonts`, a `Page`, a `World`, a `Syphon` and a `SyphonReader`
hold what is tied to the thread that made it, so each is used on that thread
alone, and another that uses it gets a `RuntimeError` that names it; what it holds is an `OwnThread`, which another
thread hands back when it lets it go, and which is freed when its own next
makes such an object, draws a frame on a device or ends. Limit: what is let go
of after its own thread has ended is never freed, and a `Syphon` among them is
seen by other programs until this one ends. It was meant to be freed. A test
should assert that a publication made on a thread that has ended is gone once
it is let go of.

## Boundary

Nothing an author composes with is defined here. A graphics, an element, a
scene, a composition, a sketch and a session are Python
(`python/sigil`), built on these classes. A method that would need a
model of its own belongs in a primitive or in Python.

What an editor and a type checker know of the module is
`python/sigil/_native.pyi`, written by hand. A change to a name here, to its
parameters or to its comment is made there too; tests hold the stub to the
module's names, to which of them are classes and to what each comment says,
and to nothing of their parameters.

Build it into a virtual environment with `maturin develop`, run from the
workspace root.

## Known limits

- A path moved by a function where NumPy is not installed is refused with
  `pip install numpy`, and an environment that uv made has no `pip`. It was
  meant to say the command that installs it there, `uv pip install numpy`, as
  `sigil._extras.missing` does for what Python itself refuses. A test should
  assert that the refusal names `uv pip install numpy` where Python finds no
  module `pip`, and `pip install numpy` where it does.
