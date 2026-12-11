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
| `Shader` | a WGSL `fn shade(uv) -> vec4<f32>` run for every pixel over its inputs and uniforms |
| `Blur` | a Gaussian blur of its input |
| `Previous` | what the same composition was the frame before |

Every texture it touches holds premultiplied colour in sRGB encoding, and
every node evaluates to a texture the size of what is being composed: the
frame, or the size a composed surface states.

## Surfaces

A **`Surface`** is one of three things, and a **`Frame`** holds them by
name beside its size, its time and the run it belongs to.

| Surface | What it is | Its size |
| --- | --- | --- |
| `Texture(view)` | a texture that exists already | its own; a composition stretches it |
| `Drawn(draw)` | something that draws itself into a target when asked | the size of the composition that reads it |
| `Composed { node, width, height }` | another composition | the one it states |

**`Draw`** is how a library that makes textures joins a frame without the
compositor knowing it. It has two questions to answer: `reads`, the names
of the surfaces it shows, and `draw`, which records the drawing into a
target, handed those surfaces as textures and the frame's one command
encoder. A rasteriser of pictures is one implementor; anything that can
record passes on the device is another.

`Compositor::render(node, frame, target, encoder)` records the whole
frame into `encoder`, and the caller submits it:

- a surface is made only if the composition reaches it, through a
  `Source`, a `Composed` surface's own node, or what a `Drawn` surface
  `reads`;
- it is made before whatever reads it, and once a frame however many
  read it: a `Drawn` surface once for each size it is read at;
- a surface that would be read in making itself is refused, and so is a
  name no surface has.

The compositor decides the order and owns the textures in between. It
takes them from a pool it keeps from frame to frame, by size, and lets go
of a size no frame asked for the last time.

## What is kept between frames

A **`Compositor`** keeps its compiled passes, its pool of textures, and
what `Previous` reads. `Previous` in the frame's own node is the finished
frame before; in a `Composed` surface it is that surface the frame
before. Each is kept for the frame's `run`, so two runs of frames drawn
through one compositor never read each other's, and is dropped when a
frame of that run does not make it again or makes it at another size.
`forget(run)` drops a run's history at once. `check` compiles a shader
without drawing and returns the device's own words when it refuses one.

**`Gpu`** is the device a compositor works on: `headless` opens one, and
`from_device` takes one a host already owns. Every `Draw` of a frame
records on that same device, which is what lets one surface be sampled
in the making of another.

## Boundary

The compositor has no notion of a sketch, a picture or a default order.
Which surfaces exist, what they are called, what draws them and how they
are stacked when an author says nothing are the caller's
(`sigil.session`).

## Known limits

- Blending is done on encoded values, as the textures hold them, so a
  blend is not the linear-light one a 3D renderer makes.
- `Blend` is normal, add, multiply and screen.
- Textures have one level: a source drawn much smaller than it is
  shimmers. Rasterise a picture at the size it is shown.
- Every surface a composition reaches is made again every frame, whether
  or not what it shows changed.
- A device that is not the compositor's cannot take part: a renderer that
  opens its own hands its frame over as pixels, uploaded into a
  `Texture`.
