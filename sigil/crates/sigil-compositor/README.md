# sigil-compositor

Textures from any library combined into one frame.

A drawing library ends at a texture: a picture is rasterised into one, a
3D view is rendered into one, an image is uploaded into one. This crate
stands between those libraries and knows none of them. It takes a frame's
**surfaces** by name and a **`Node`**, a comparable description of how
they combine, and makes all of it on one graphics device: every surface
the description reaches, each after the surfaces it reads, and then the
description itself into a target. Nothing is read back to the processor
on the way.

| Node | What it evaluates to |
| --- | --- |
| `Source(name)` | the surface supplied under that name, over the whole of what is composed |
| `Solid(color)` | one colour all over |
| `Stack(layers)` | layers bottom to top, each with an opacity, a `Blend` and a transform |
| `Shader` | a WGSL `fn shade(uv) -> vec4<f32>` run for every pixel over its inputs and uniforms, told the size in pixels, the pixels a unit and the time, with functions of the crate's to call |
| `Blur` | a Gaussian blur of its input |
| `Previous` | what the same composition was the frame before |

A **`Uniform`** is a number, two to four numbers, or a `List` of rows of
four, which `Uniform::list` makes of rows of one to four by widening each
with zeros. A list named `balls` is `params.balls`, an
`array<vec4<f32>, N>` in the uniform struct every program has, and
`params.balls_count`, a `u32`, how many rows were given: WGSL's
`arrayLength` answers only for an array sized at run time, which a uniform
struct cannot hold. The length of that array is part of what a program is
compiled for, so it has room for more rows than most lists hold, zeros past
the last of them, and a list that grows or shrinks from frame to frame is
read by a few programs and not by one for each length: `N` is one less than a
power of two up to 255, and one less than a multiple of 256 past that.

**A program calls the crate's functions without writing them.** Each answers
an `f32` for a place, a `vec2<f32>`:

| Function | What it answers | From |
| --- | --- | --- |
| `chance(at)` | a number by chance, the same for the same place and unlike that of the places beside it | 0 up to but not 1 |
| `noise(at)` | `chance` at whole places, and between them a smooth way from each to the next | 0 to 1 |

A program is given those it calls and does not write, with what they call in
turn, after its own text; one that calls none is compiled as it was written.
A function a program writes under one of these names is its own, whatever it
takes, and what is laid over that name is laid over the program's: with a
`chance` of its own, `noise` goes between the numbers of that one. One that
cannot be laid so, a `chance` that takes more than a place or a value of that
name, is refused with which of the two to name otherwise.

The program stands first in what is compiled, so a refusal names the line of
the program as its author counts it. A mistake there is told in the device's own
words; where the refusal is of what the crate wrote after it, the message says
first what in the program it comes of.

`chance` is worked out from the bits of the place in whole numbers, so the
same place has the same number on every device. The place is the program's: one
that comes of a sine or a division may differ between devices in its last bits,
and is another place then, where the `floor` of it is the same but at the very
edge of a cell. `noise` goes between those numbers in floating point,
which devices round each their own way, so it differs in the last bits of an
`f32` and seldom in a pixel.

Every texture it touches holds premultiplied colour in sRGB encoding, and
every node evaluates to a texture the size of what is being composed: the
frame, or the size a composed surface states.

A layer's `Blend` is normal, add, multiply or screen, each as the W3C
compositing rules give it: the blend applies where the layer and what is
beneath it are both present, and each shows alone where the other is
not, so a layer over nothing is itself whatever its blend. Add is
Porter-Duff lighter, which sums colour and alpha alike. A length in a node (a
blur's reach, where a layer is placed) is in units, and the compositor
turns it into pixels by the pixels a unit of what is being composed.

## Surfaces

A **`Surface`** is one of three things, and a **`Frame`** holds them by
name beside its size in pixels, the `part` of it to render, its `scale` (the
pixels a unit of whatever the frame shows), its time and the run it belongs
to.

| Surface | What it is | Its size | Its pixels a unit |
| --- | --- | --- | --- |
| `Texture { view, version }` | a texture that exists already | its own; a composition stretches it | |
| `Drawn(draw)` | something that draws itself into a target when asked | the one it states in pixels or in units, or that of whatever reads it | those of whatever reads it |
| `Composed { node, width, height, density }` | another composition | the one it states in units | those of whatever reads it, times `density` |

**`Draw`** is how a library that makes textures joins a frame without the
compositor knowing it. It answers eight things:

| | |
| --- | --- |
| `reads` | the names of the surfaces it shows, which are made before it |
| `size` | the size in pixels it is drawn at, when it has one of its own: it is then drawn once and stretched by whatever reads it. Without one it is drawn at the size of each thing that reads it |
| `extent` | the size in units it is drawn at, when it has one of its own in units and none in pixels: it is then drawn at the pixels a unit of whatever reads it, as a composition is, once for each scale it is read at |
| `reads_regions` | the names of those it reads of which it samples only the `Region` it is handed, none unless it says so |
| `version` | a `Version` that stays the same only while what it draws does, when it can tell |
| `copies` | the surfaces it has a copy of its own of from a frame before, each with the number the copy was made from, none unless it says so |
| `draws_parts` | whether it can draw a part of itself with the pixels the whole has there, which it cannot unless it says so |
| `draw` | the drawing itself, into the target of a **`Pass`** |

A `Pass` tells a drawing the room it is drawn in and gives it what it
reads: the `target`, its `width` and `height` in pixels, the `scale` in
pixels a unit, the `time`, and `surfaces`, the `Region` of every name it
reads: a texture and which of its pixels are the surface, all of them
for any surface `reads_regions` did not name, with `version(name)` for
what each was made from. It records on
`encoder()`, the frame's one command encoder, with `gpu()` for the
device. A renderer that hands its own commands to the device calls
`submit()` first, which sends what the frame has recorded so far ahead
of them, so that it finds what it reads already drawn.

A rasteriser of pictures is one implementor; a 3D renderer started on
the same device is another.

`Compositor::render(node, frame, target, encoder)` records the whole
frame into `encoder`, and the caller submits it, after a refusal as after
a frame: what was made before the refusal is recorded there and kept for
the frames after. A caller that makes frame after frame then says
`Gpu::end_frame`, after a refusal too.

A frame with a `part`, a rectangle of its pixels, has that part alone
rendered, into a target as large as the part, with the pixels the whole
frame has there. Where the composition is one `Source` of a drawing that
`draws_parts`, the drawing is asked for that part and no more, by the
`part` of its `Pass`, so the whole frame may be larger than a texture can be.
Any other composition is made whole and the part copied out of it, since a
shader reads any pixel of its inputs and `Previous` is the whole frame
before, so there the whole frame is no larger than a texture can be. What
the composition reads is made as it is for the whole frame.

- a surface is made only if the composition reaches it, through a
  `Source`, a `Composed` surface's own node, or what a `Drawn` surface
  `reads`;
- it is made before whatever reads it, and once a frame however many
  read it: a `Drawn` surface with no size of its own once for each size
  and scale it is read at, one with a size in units and a `Composed` one
  once for each scale, and once more where one reader takes it beside
  others and another only whole;
- a surface that would be read in making itself is refused, and so is a
  name no surface has.

The compositor decides the order and owns the textures in between. It
takes them from a pool it keeps from frame to frame, by size, and lets go
of a size eight renders after the last one that asked for it, so that
frames of two sizes drawn in turn each find their own.

## What is kept between frames

**A surface that has not changed is not made again.** A **`Version`**
says what a surface holds: a number, and the kind of maker that gave it.
Makers number what they make each by a count of its own, so one number
from two kinds of maker is two versions, and a name that stands for an
image in one frame and a finished frame in the next is read afresh.

A `Drawn` surface says what it draws with `version`; a `Texture` is given
with one by whoever knows what it holds; a `Composed` one is told from its node,
with the time added where a shader in it reads `frame.time`, which the
compositor finds by parsing the program as the device does. A surface
can tell only when everything it reads can. One that can keeps its
texture, and the next frame of the same run reads that texture as it is
while the surface's version, its size, its scale and those of
everything it reads stand. A drawing whose `version` is `None`, a
`Texture` given without one, and a composition that reads `Previous`
cannot tell, and are made every frame along with whatever reads them. A
kept surface is let go eight renders after the last one that read it, and
`retained()` says how many are kept.

**A surface whose reader has a copy of it is kept once.** A 3D renderer copies
what its materials wear into textures of its own, with their smaller levels, and
draws from those. It says so with `copies`, and while such a surface goes by the
number its copy was made from it is not made for that reader, nor is anything it
is made from. Where nothing else reads them they are let go as any other is,
and are made anew for the frame in which one of them has changed.

**Small ones lie side by side.** A drawing that can tell, has a size in
units and covers no more than an eighth of a page is copied, once drawn,
to a place on a **page**, a texture 2048 by 1024 pixels, for a reader
whose `reads_regions` names it. A drawing that shows a thousand such
surfaces then samples a few textures. Each is still drawn alone into a
texture of its own size, so its pixels do not depend on where it lies. A
place is given out again once its surface changes or is let go, and a
page that has held nothing for eight renders is let go.

A **`Compositor`** also keeps its compiled passes, the bindings of
values and textures that recent frames ran them with, its pool of
textures, and what `Previous` reads. A frame like the one before takes
the same textures from the pool and runs its passes with the bindings
that frame made, so it makes neither again. `Previous` in the frame's own node is the finished
frame before; in a `Composed` surface it is that surface the frame
before, as fine as it is being made now. Each is kept for the frame's `run`, so two runs of frames drawn
through one compositor never read each other's, and is dropped when a
frame of that run does not make it again or makes it at another size.
`forget(run)` drops a run's history at once. `check` compiles a shader
without drawing and returns the device's own words when it refuses one.

**`Gpu`** is the device a compositor works on, with the `instance` and
`adapter` it came from, which is what another renderer needs to start on
it too. `headless` opens one with everything its adapter offers short of
what is experimental, so that a renderer started on it finds what it
would have asked for itself; `from_device` takes one a host already
owns. Every `Draw` of a frame records on that same device, which is what
lets one surface be sampled in the making of another. A texture the
compositor makes can also be viewed as sRGB, for a renderer that writes
light and has the device encode it. `watched` does work that hands the
device commands and answers an error with the device's own words where it
refuses any of them, and `read` is watched so; a device that is lost, which
draws nothing from then on, says so to both and to `standing`. What was made on
it is of no use to another device, so a program that goes on opens another
`Gpu` and makes everything anew. `end_frame`, said after each frame was handed to
the device whole and before the next is begun, waits until the device is done
with the frame before that one. So it has two at most, one that it draws and one that
it goes on with: what waits to be drawn, and the memory that takes, does not
grow where frames are heavier than the time between them, and a frame that finds
the one before it done waits for nothing. It counts whatever was handed over
on the queue, by whichever renderer, and copies of a `Gpu` count together. A device is
lost when it is handed too many passes at once, so a frame of many is
submitted as it is recorded, in its order.

## Boundary

The compositor has no notion of a sketch, a picture or a default order.
Which surfaces exist, what they are called, what draws them and how they
are stacked when an author says nothing are the caller's
(`sigil.session`).

## Known limits

- Blending is done on encoded values, as the textures hold them, so a
  blend is not the linear-light one a 3D renderer makes.
- `Blend` is normal, add, multiply and screen and no other.
- Textures have one level: a source drawn much smaller than it is
  shimmers. Rasterise a picture at the size it is shown.
- A device that is not the compositor's cannot take part: a renderer that
  opens its own hands its frame over as pixels, uploaded into a
  `Texture`.
