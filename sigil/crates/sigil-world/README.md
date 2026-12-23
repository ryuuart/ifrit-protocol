# sigil-world

A lit scene in three dimensions, rendered by Bevy on a graphics device
it is handed.

The renderer is Bevy's: physically based materials, lights, shadows,
tonemapping and bloom. This crate is the adapter that lets something with
no window and no game loop use it, on a device it shares with whatever
else draws there. A caller hands over a **`Scene`**, a plain value, and
gets the frame back, as bytes or as a texture of that device.

A scene is a `Camera`, an `Ambient` light, `Light`s (directional, point,
spot) and keyed `Object`s. The light of a point or a spot falls off with the
square of the distance and has no end, unless its `range` brings it to
nothing that far off. A spot's is whole within its inner cone and falls to
nothing at its outer one, each half as wide as its cone. The scene's
`exposure` is how many times brighter its
light is seen, before a bloom and before its `Tonemap` brings what is
brighter than white into range; the background and unlit surfaces keep
their colours, but under a bloom. An object is a `Mesh` (a rectangle, box,
sphere, cylinder, torus, or `Triangles` given point by point), a
`Material` and a placement. An object with `Instances` is its one body at
each of many `Place`s inside its own placement, each in a colour of its
own where it is given colours: the bodies share a mesh, and those of one
colour a material, so the renderer draws them together. A mesh of triangles holds its lists shared,
so a scene described again with the same lists is copied and compared
without reading them, and a mesh that stays the same costs a render
nothing however many points it has. A material names the pixels it wears, given
with `World::set_texture` as bytes or with `World::set_texture_from` as
a texture of the device, which is how a drawing made by another library
becomes the face of a surface:

| A material's | Wears | Read as |
| --- | --- | --- |
| `texture` | its colour | `Texel::Color` |
| `emissive_texture` | where it gives off light | `Texel::Color` |
| `surface_texture` | how rough it is (green) and how metallic (blue) | `Texel::Data` |
| `normal_texture` | which way it faces at every point | `Texel::Data` |

How the last two are made from drawings an author can paint is not
this crate's: whoever makes them hands them over as numbers.

`World::render` and `World::render_into` make the renderer's entities
match the scene, changing only what differs from the scene before: the
same key is the same object, moved or repainted, and a key that is gone
is an object that is gone. A scene that cannot be shown is refused
whole, before any of it is: one whose camera has no depth among them, its
`near` and `far` being finite and more than 0 with `near` the less, though
with no perspective `near` may be 0 or behind the camera.

| | The frame | Its colour |
| --- | --- | --- |
| `render` | bytes read back, RGBA8, top row first | sRGB, with its coverage apart |
| `render_into` | a texture of the device, of the frame's size, which stays there | sRGB multiplied by its coverage, as a composition reads a texture |

A background with alpha under one leaves the frame see-through there.

## The device

`World::on` starts the renderer on an instance, adapter, device and
queue someone else opened, and the world opens none of its own. Bevy
uses what the device was opened with and asks the adapter what that is,
so a device opened with everything its adapter offers gives it what it
would have asked for itself. Every texture the world makes or is handed
is one of that device's:

- `render_into` has the camera render straight into the texture it is
  handed, through a view that encodes the light it writes. Over a
  see-through background Bevy leaves light multiplied by coverage, which
  is not what a composition reads, so that frame is rendered into the
  world's own texture and carried over by one pass.
- `set_texture_from` reads a texture where it is: for colour, sRGB
  multiplied by its coverage, as a composition leaves one; for numbers,
  the numbers.

The device is shared, so what it objects to while a world renders may be
another library's doing. The renderer goes on rendering, and the render
the objection fell in is refused with the device's words.

## How Bevy is driven

- Bevy is stepped on the caller's thread and a frame is finished when the
  call returns. The plugin that moves rendering to its own thread is off,
  since a frame rendered there lands after the call that asked for it.
- Pipelines are compiled where they are first needed, and a frame is
  rendered again while the renderer is still loading the shaders they
  are made from.
- The camera renders into a texture view it is pointed at before each
  frame: the world's own, or the one `render_into` was handed.
- The renderer readies itself in its first step, and skips that for good
  if the device has objected to anything before it; the step is taken
  when the world starts, before anything else is drawn for it.
- Bevy's interrupt handler is off: interrupts belong to the program.
- Which lights reach which part of a frame is found on the processor, from
  the scene of that frame. Bevy can find it on the device from what it read
  back of the frames before, which leaves lights out of the first frames and
  of those after many lights come at once.
- Bevy brings a frame with no bloom into range in the shader of each
  surface, an unlit one with the rest. Objects wear Bevy's material with one
  part more, which takes what is unlit out of that. A frame with a bloom is
  brought into range whole, once the light has spread.
- What keeps a surface from shading itself is counted in texels of the
  shadow map and not in a length, and the maps of a sun reach as deep as the
  scene does, the first as deep as what the camera looks at. So a scene
  comes out the same whatever unit its lengths are in.
- With a perspective nothing past the camera's `far` is cut off, and it is lit
  and shaded as the rest is: the lights and the shadows of a frame reach as
  deep as `far` or as the scene, whichever is more. A camera with no
  perspective shows nothing past `far`.
- Ambient light is surroundings of one colour, a cube of one texel a side
  that every surface mirrors and scatters. Bevy's own ambient light goes
  through a fit made for what a surface mirrors, which loses more than half
  of what a pale one scatters, and surroundings come back from a white
  surface whole.

## Textures

A texture has every smaller level of itself, and is sampled along the
direction a surface is squeezed in, so type on a surface seen from the
side stays type. Bevy makes the texture empty, and it is filled on the
device when the world next renders: its largest level from the bytes or
the texture it was given, each smaller one from the level above by a
pass. Levels of colour are averaged in linear light and weighted by
coverage, so a see-through edge keeps its colour; levels of numbers are
plain means. Bevy's own pass for making the levels needs storage
textures, which an sRGB texture cannot be, so the passes are this
crate's.

A name given pixels of the size and kind it has keeps its texture, and
is filled in place.

## Boundary

The crate knows nothing of pages, pens, compositions or sketches: a
texture is pixels under a name, and a device is four handles. Shapes
beyond the few above are triangles the caller computes. Grouping, a
turned profile, a surface from a function, and the maps of relief and of
roughness and metal made from drawings are Python's (`sigil.world`).

## Known limits

- A relief is lit, not displaced: its outline stays flat.
- There is no image-based lighting: the surroundings are one colour
  whichever way they are looked at, so metals show lights and that colour
  and no picture of a place.
- The shadows of a sun are shared out over the whole depth of the scene
  before the camera, so in a deep one those far off are coarser than those
  as near as what the camera looks at.
- A map of a sun's shadows is a whole number of units wide at the least, so
  in a scene well under a unit across those shadows are soft. They were
  meant to be the same in every unit. A test should assert that a sun's
  shadow in a scene a hundredth of the size has as sharp an edge.
- A camera's `fov` is taken as it is given, and one of 0, of half a turn or
  more, or that is no number shows the background alone. It was meant to be
  refused as a `near` and a `far` that hold no depth are; `sigil.world`
  refuses it in Python. A test should assert that `World::render` answers an
  error that names the `fov` for 0, for pi and for NaN.
- Under a bloom unlit surfaces and the background go through the tonemap
  with the rest of the frame.
- A frame is rendered whole every time it is asked for. Whether the
  scene or what it wears changed is for the caller to know, and not to
  ask.
- Each world is a Bevy renderer of its own, with its own pipelines, on
  the device it shares.
