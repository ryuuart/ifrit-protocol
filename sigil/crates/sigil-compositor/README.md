# sigil-compositor

Textures from any library combined into one frame.

A drawing library ends at a texture: a picture is rasterised into one, a
3D view is rendered into one, an image is uploaded into one. This crate
stands between those libraries and knows none of them. It takes textures
by name and a **`Node`**, a comparable description of how they combine,
and renders that description into a target.

| Node | What it evaluates to |
| --- | --- |
| `Source(name)` | the texture supplied under that name, stretched to the frame |
| `Solid(color)` | the whole frame in one colour |
| `Stack(layers)` | layers bottom to top, each with an opacity, a `Blend` and a transform |
| `Shader` | a WGSL `fn shade(uv) -> vec4<f32>` run for every pixel over its inputs and uniforms |
| `Blur` | a Gaussian blur of its input |
| `Previous` | the finished frame before this one |

Every texture it touches holds premultiplied colour in sRGB encoding, and
every node evaluates to a texture the size of the frame.

A **`Compositor`** keeps what one run of frames needs between frames: its
compiled passes and the frame before. Two runs that must not see each
other's history use two compositors. `check` compiles a shader without
drawing and returns the device's own words when it refuses one.

**`Gpu`** is the device a compositor works on: `headless` opens one, and
`from_device` takes one a host already owns, which is how a compositor
shares a device with whatever made its textures.

## Boundary

The compositor has no notion of a sketch, a surface or a default order.
Which textures exist, what they are called and how they are stacked when
an author says nothing are the caller's (`sigil.session`).

## Known limits

- Blending is done on encoded values, as the textures hold them, so a
  blend is not the linear-light one a 3D renderer makes.
- `Blend` is normal, add, multiply and screen.
- Textures have one level: a source drawn much smaller than it is
  shimmers. Rasterise a picture at the size it is shown.
