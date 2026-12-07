# sigil-world

A lit scene in three dimensions, rendered into pixels by Bevy.

The renderer is Bevy's: physically based materials, lights, shadows,
tonemapping and bloom. This crate is the adapter that lets something with
no window and no game loop use it. A caller hands over a **`Scene`**, a
plain value, and gets the frame back.

A scene is a `Camera`, an `Ambient` light, `Light`s (directional, point,
spot) and keyed `Object`s. An object is a `Mesh` (a rectangle, box,
sphere, cylinder, torus, or `Triangles` given point by point), a
`Material` and a placement. A material names the pixels it wears, given
with `World::set_texture`, which is how a drawing made by another library
becomes the face of a surface:

| A material's | Wears | Read as |
| --- | --- | --- |
| `texture` | its colour | `Texel::Color` |
| `emissive_texture` | where it gives off light | `Texel::Color` |
| `surface_texture` | how rough it is (green) and how metallic (blue) | `Texel::Data` |
| `normal_texture` | which way it faces at every point | `Texel::Data` |

The last two are made from drawings an author can paint: `surface_map`
from a drawing of roughness and one of metal, `relief_normals` from a
drawing of heights, rounding sharp edges over a shoulder so that the side
of a raised letter is a slope a light can catch.

`World::render` makes the renderer's entities match the scene, changing
only what differs from the scene before: the same key is the same object,
moved or repainted, and a key that is gone is an object that is gone. A
scene that cannot be shown is refused whole, before any of it is.

Frames come back as straight sRGB RGBA8, top row first. A background with
alpha under one leaves the frame see-through there.

## How Bevy is driven

- Bevy is stepped on the caller's thread and a frame is finished when the
  call returns. The plugin that moves rendering to its own thread is off,
  since a frame rendered there lands after the call that asked for it.
- Pipelines are compiled where they are first needed, and a frame is
  rendered again while the renderer is still loading the shaders they
  are made from.
- The camera renders into a texture this crate owns and reads back.
- Bevy's interrupt handler is off: interrupts belong to the program.

## Textures

A texture is given with every smaller level of itself, and is sampled
along the direction a surface is squeezed in, so type on a surface seen
from the side stays type. Levels of colour are made in linear light and
weighted by coverage; levels of numbers are plain means. Bevy's own pass for making the levels needs storage textures, which
an sRGB texture cannot be, so the levels are made on the CPU.

## Boundary

The crate knows nothing of pages, pens or sketches: a texture is pixels
under a name. Shapes beyond the few above are triangles the caller
computes. Grouping, a turned profile, a surface from a function are
Python's (`sigil.world`).

## Known limits

- A relief is lit, not displaced: its outline stays flat.
- There is no image-based lighting: metals show lights and ambient light,
  not surroundings.
- Shadows use Bevy's default cascades, which are sized for scenes a few
  tens of units across.
- The renderer opens its own graphics device. Pixels cross to and from
  other crates through the CPU.
- One process holds one world comfortably: each opens Bevy's renderer.
