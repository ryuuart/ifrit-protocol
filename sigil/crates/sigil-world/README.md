# sigil-world

A lit scene in three dimensions, rendered by Bevy on a graphics device
it is handed.

The renderer is Bevy's: physically based materials, lights, shadows,
tonemapping and bloom. This crate is the adapter that lets something with
no window and no game loop use it, on a device it shares with whatever
else draws there. A caller hands over a **`Scene`**, a plain value, and
gets the frame back, as bytes or as a texture of that device.

A scene is a `Camera`, what surrounds it, `Light`s (directional, point,
spot, rectangle) and keyed `Object`s. The light of a point, a spot or a
rectangle falls off with the square of the distance and has no end, unless
its `range` brings it to nothing that far off. A spot's is whole within its
inner cone and falls to nothing at its outer one, each half as wide as its
cone. The scene's `exposure` is how many times brighter its light is seen,
before a bloom and before its `Tonemap` brings what is brighter than white
into range; a background that is a colour and unlit surfaces keep their
colours, but under a bloom. An object is a `Mesh` (a rectangle, box, sphere,
cylinder, torus, or `Triangles` given point by point), a `Material` and a
placement. An object with `Instances` is its one body at each of many
`Place`s inside its own placement, each in a colour of its own where it is
given colours: the bodies share a mesh, and those of one colour a material,
so the renderer draws them together. A mesh of triangles holds its lists
shared, so a scene described again with the same lists is copied and
compared without reading them, and a mesh that stays the same costs a render
nothing however many points it has. A material names the pixels it wears,
given with `World::set_texture` as bytes or with `World::set_texture_from`
as a texture of the device, which is how a drawing made by another library
becomes the face of a surface:

| A material's | Wears | Read as |
| --- | --- | --- |
| `texture` | its colour | `Texel::Color` |
| `emissive_texture` | where it gives off light | `Texel::Color` |
| `surface_texture` | how rough it is (green) and how metallic (blue) | `Texel::Data` |
| `normal_texture` | which way it faces at every point | `Texel::Data` |

How the last two are made from drawings an author can paint is not
this crate's: whoever makes them hands them over as numbers.

## What a surface can be

Past its colour, its roughness and its metal a material can be more, in
the measures of glTF's extensions, by whose names they are known. Each does
nothing until it is given, and none of them wears a texture:

| A material's | Is | glTF's |
| --- | --- | --- |
| `specular`, `specular_color` | how strongly and in what colour a surface that is not metal mirrors what it faces head on; 1 and white unless given | `KHR_materials_specular` |
| `ior` | how much the body slows light, which sets how strongly it mirrors head on and how far it bends what is seen through it; 1.5 unless given | `KHR_materials_ior` |
| `clearcoat` | a clear layer over the surface, with a roughness of its own | `KHR_materials_clearcoat` |
| `transmission` | light let through: by its `factor` seen through, by its `diffuse` scattered out of the front from the back | `KHR_materials_transmission`, `KHR_materials_diffuse_transmission` |
| its `thickness`, `attenuation_distance`, `attenuation_color` | the body the light goes through: how thick it is, and the colour white light has taken on after so much of it | `KHR_materials_volume` |
| `anisotropy` | a shine drawn out along one direction, turned anticlockwise from the way the texture runs | `KHR_materials_anisotropy` |
| `sheen` | the soft shine of fibres seen along the surface | `KHR_materials_sheen` |

What is behind a surface with a transmission `factor` is seen through it,
bent by its `thickness` and its `ior` and blurred by its `roughness`. The
`thickness` is in the units of the mesh, so it grows with the object's
scale, and the `attenuation_distance` in the scene's. At a `thickness` of 0
the surface is a thin sheet, which bends nothing and takes on no colour but
the material's own. An unlit surface shows its colour and has none of these.

## Lights with a size

A point and a spot may have a `radius`, the ball their light comes from. A
smooth surface mirrors it that large; a matte one is lit as by a point.

`Light::Rect` is a rectangle that lights from one face, the one turned to
its `target`: what is behind it gets nothing. Its lumens all leave by that
face, where a point's go out every way, so straight before it, at a distance
many times its size, it delivers four times what a point of as many lumens
does. It casts no shadow.

## What surrounds a scene

`Ambient` is light from every side. It is of one colour, or with a `ground`
of two, as under a sky: `color` from straight above, the ground's from
straight below, and a surface is lit by each as far as it faces it. A smooth
surface mirrors the two meeting at the horizon, more softly the rougher it is.

An `Environment` is the surroundings as a picture, and stands in place of
the ambient light, which is then left out. Its `texture` is a panorama given
as `Texel::Color`: everything round a point on one sheet twice as wide as it
is high (equirectangular). The middle of the sheet is what is seen looking
along -z, what is to the right of that is in its right half, and its top is
straight above; `rotation` turns it about y, anticlockwise seen from above.
Its `brightness` is what white in it stands for, in candela per square metre,
and where it is see-through it gives as much less light.

With `shown` the panorama is seen where no object is, in place of the
background. It covers the frame, over a see-through background too, and it
is light: it goes through the exposure and the tone curve, so it looks as
its reflection in a mirror beside it does. A camera with no perspective looks
one way at every point, and sees the one colour that lies there.

## A render

`World::render` and `World::render_into` make the renderer's entities
match the scene, changing only what differs from the scene before: the
same key is the same object, moved or repainted, and a key that is gone
is an object that is gone. A scene that cannot be shown is refused
whole, before any of it is, with an error that says what is wrong and
names the object, or the light by its place in the scene, counted from 1.
Among what is refused are:

- a camera with no depth. Its `near` and `far` are finite and more than 0
  with `near` the less, though with no perspective `near` may be 0 or
  behind the camera
- an amount or a roughness of a layer that is not from 0 to 1, an `ior`
  under 1, a `thickness` under 0, an `attenuation_distance` of 0 or less
  (it may be infinite)
- a light's `radius` under 0, and a rectangle with no width or height
- an environment whose `brightness` or `rotation` is no number it can have,
  whose texture was given as numbers, or that the device cannot filter,
  which takes compute shaders

| | The frame | Its colour |
| --- | --- | --- |
| `render` | bytes read back, RGBA8, top row first | sRGB, with its coverage apart |
| `render_into` | a texture of the device, of the frame's size, which stays there | sRGB multiplied by its coverage, as a composition reads a texture |

A background with alpha under one leaves the frame see-through there, and
what is seen of it through glass as see-through as the glass is.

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
  part more (`world/finish.rs`), which takes what is unlit out of that. A
  frame with a bloom is brought into range whole, once the light has spread.
- The clearcoat, the drawn out shine, what a surface mirrors head on, the
  light scattered through it from behind, a light's `radius` and a
  rectangle's light are Bevy's own, and are only carried into it. The added
  part carries what Bevy has not, in the table Bevy keeps its materials in,
  since bodies of many materials are drawn together only while all of a
  material is in that table.
- A surface that asks for a sheen, or for a transmission `factor`, is drawn
  with this crate's shader, `world/finish.wesl`: Bevy's stages in Bevy's
  order with one or both added. Every other surface keeps Bevy's shader,
  unless the scene has a rectangle of light.
- The sheen, `world/sheen.wesl`, is a lobe Bevy lacks: Charlie's
  distribution with the shadowing made for it. It is lit by every light,
  with their shadows, and by what surrounds the scene, and the surface under
  it is dimmed by what it sends back, which is read from a small table in the
  shader. A clearcoat lies over it.
- What is seen through a surface, `world/through.wesl`, is read from a copy
  of the frame, blurred and bent as Bevy does it. The frame is copied once
  for each body of glass, the farthest first, up to four times, so that glass
  is seen through glass; a scene with none copies nothing. Bevy's own stage
  is left out, because in a frame with no bloom the copy is already in the
  range of a display: Bevy's undoes the tone curve and draws it again, which
  has no answer for black and changes the colour of what is unlit. Here the
  curve is drawn over the surface's own light, and what is seen through it is
  added after.
- In a scene with a rectangle of light every lit surface is drawn with
  `world/finish.wesl`, and every material is made again when the first
  rectangle comes or the last one goes. Bevy lights a surface from a
  rectangle in axes laid along it toward the viewer, and divides by zero
  where the surface is seen exactly head on, which is the whole of a sheet
  that faces a camera with no perspective. The shader turns the direction it
  is seen from aside by a hair there; the place is marked `workaround:`.
- Bevy squares a roughness into the width of a shine, and squares it once
  more where the shine is drawn out. `world/materials.rs` hands it the root
  of the roughness there, marked `workaround:`.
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
  surface whole. With a ground there are two cubes, filled on the processor:
  one of what a surface scatters and one of what it mirrors. Bevy's gradient
  of a sky and a ground has one texel a face, which lights a surface that
  leans as if it faced less far up or down than it does.
- A panorama is laid on the six faces of a cube by a pass of this crate, and
  Bevy filters the cube on the device into what a surface scatters and what
  it mirrors at each roughness. Bevy filters every frame whatever it is
  given, so it is given the cube in an entity that is gone once the cube has
  been filtered. A panorama is filtered again when its texture is given
  pixels, when the scene names another, and after a render the device
  objected to. Turning it, changing its brightness, showing or hiding it, and
  a scene without it in between filter nothing.
- A panorama that is shown is a surface of its own over the whole frame,
  behind everything (`world/sky.rs`), and not Bevy's `Skybox`. The tone
  curve of a frame with no bloom is drawn in the shader of each surface, and
  a `Skybox` is drawn without it, so it would not look as its reflection
  does.

Bevy's cargo features are chosen in the workspace's manifest. Two are there
for this:

- `area_light_luts` is the tables a rectangle's light is worked out from.
  Without them it lights nothing.
- `pbr_anisotropy_texture` is what the shader reads the strength and the
  direction of a drawn out shine under. The texture it is named for goes
  unused.

`pbr_multi_layer_material_textures`, which would let a clearcoat wear maps,
is left off. With it Bevy's material has more samplers than its table of
materials takes on a Mac. Bevy's part of a material is then bound outside the
table while the added part stays in it, and the device refuses every frame.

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
is filled in place. `World::retain_textures` forgets those a caller does not
keep, but never the panorama of the scene rendered last.

## Boundary

The crate knows nothing of pages, pens, compositions or sketches: a
texture is pixels under a name, and a device is four handles. Shapes
beyond the few above are triangles the caller computes. Grouping, a
turned profile, a surface from a function, and the maps of relief and of
roughness and metal made from drawings are Python's (`sigil.world`).

## Known limits

- A relief is lit, not displaced: its outline stays flat.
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

### Surfaces

- No layer of a material wears a map: not the clearcoat, nor the
  transmission, the thickness, the specular, the sheen or the anisotropy. A
  layer is the same all over a surface. glTF has a texture for each. A test
  should assert that a clearcoat whose texture is black on the left and white
  on the right shines on the right alone, with many materials in the frame.
- There is no iridescence (a thin film's colours) and no dispersion (glass
  that splits colours): `Material` has no word for either.
- A sheen smoother than 0.1 is drawn as one of 0.1, since under that the lobe
  is a line at the edge of a body thinner than a pixel. It was meant to be as
  smooth as it is stated. A test should assert that a sheen of 0.02, seen
  close enough for its rim to be several pixels wide, is narrower than one of
  0.1.
- What a sheen sends back in all is read from a table of ten roughnesses by
  eight angles, coarse for the smoothest sheens at the rim, and a lobe that
  would send back more than it is given there is scaled down. A sheen and the
  surface under it were meant to send back just what comes to them. A test
  should assert that a white sheen over a white surface under even light is
  that light at every roughness and out to the rim.
- A rectangle's light reaches a sheen as from sixteen points spread over it,
  scaled to the whole amount, and a lamp's `radius` leaves its sheen as a
  point's. Each was meant to be lit by the whole of the light. A test should
  assert that a ball of light nearly touching a cloth gives it the sheen that
  many points spread over that ball do.
- The surroundings are seen in a sheen as blurred for a mirror of its
  roughness, not for its own lobe, so where a sharp panorama appears in one
  is approximate. A test should assert that a panorama with one small bright
  spot gives the sheen a sun from there gives.
- Under `anisotropy` the mirrored surroundings and a mirrored rectangle of
  light are blurred by the root of the roughness, more than it says, and the
  rectangle is not drawn out. The width a lamp's `radius` adds is weighed in
  the shine's brightness as in a round one. Each was meant to be drawn out as
  a sun's shine is. A test should assert that a rectangle too small to be
  told from a point is mirrored in brushed metal as a lamp there is, and that
  a strength near 0 mirrors a panorama as none does.
- With an `anisotropy` and a `surface_texture` the root is taken of the
  material's `roughness` alone, before the texture is multiplied in, so where
  the texture is not white a light's shine is narrower than stated and the
  surroundings are more blurred. The two were meant to multiply. A test
  should assert that a `roughness` of 1 under a texture of a half shows the
  shine of a `roughness` of 0.5 with no texture.
- At a `specular` of 0 a surface still shines at a grazing angle under a
  rectangle of light, and under no other light. It was meant to mirror
  nothing. A test should assert that a black sheet with `specular` 0, seen
  along itself under a rectangle, is black.

### Glass

- The frame is copied four times at most, so of more than four bodies of
  glass, each place of an object with instances counted, some are drawn from
  one copy and not seen through each other. All were meant to be. A test
  should assert that six panes one behind another, each letting half the
  light through, leave a sixty-fourth of it.
- A surface with `Alpha::Blend` that is not glass itself is drawn after all
  glass, so one behind glass is laid over it or missing from it, and never
  seen through it. A test should assert that a half covered red sheet behind
  a clear pane is the colour it is without the pane.
- Glass casts the shadow of a solid body. It was meant to let light through
  to what stands behind it. A test should assert that a clear pane between a
  light that casts shadows and a floor leaves the floor lit, and a coloured
  one lights it in that colour.
- Only what is in the frame is seen through glass: what is outside it, or
  hidden behind something else, cannot be bent into view. What stands before
  the glass is in the copy too, so a bent or a blurred view may take it up. A
  test should assert that a ball just outside the frame is seen in a thick
  body of glass that bends the view toward it, and that one before the glass
  is not seen in it.
- `attenuation_color` colours what is seen through a body and not the light
  that `diffuse` scatters through it. glTF's volume colours both. A test
  should assert that a thick leaf with a green `attenuation_color`, lit from
  behind, is green in front.
- Over a see-through background coloured glass lets through what is under
  the frame alike in red, green and blue, by the mean of the three, since a
  frame has one coverage. A test should assert that red glass over a clear
  background, laid over white, is red as it is before a white wall. A frame
  with a coverage for each colour would be needed.
- A sheen over glass does not dim what is seen through it, as it dims the
  rest of the surface, so the two together send on more light than they are
  given. A test should assert that clear glass with a white sheen, before a
  white wall and under white surroundings as bright, is no brighter than the
  wall.
- Rough glass before pure black goes through Bevy's guard against stray
  bright points, which takes the `min` of a colour and of what is no number;
  a device may answer either. It was meant to be black. A test should assert
  that it is, on each kind of device the crate is run on.

### Lights and surroundings

- A rectangle of light casts no shadows: Bevy makes none for it, and
  `Light::Rect` has no `shadows`. It was meant to be a soft box. A test
  should assert that a body between a rectangle and a floor darkens the floor
  under it, with an edge softer the larger the rectangle is.
- There is no round light but the ball of a `radius`: no disc.
- A panorama has eight bits a channel, so nothing in it is brighter than
  white, a sun no more than a wall, and it casts no shadows. A picture of a
  place was meant to light as the place does. A test should assert that a
  panorama with one spot a thousand times as bright as the rest lights a
  matte ball from that side.
- A side of the cube a panorama is made into has 1024 texels at most, so one
  over 4096 wide loses detail, shown or mirrored. A test should assert that
  lines a texel wide in a panorama of 8192 are told apart where it is shown.
- A matte body under a finely patterned panorama is faintly mottled, the
  same in every frame, since Bevy gathers what a surface scatters from
  samples taken at random. It was meant to be smooth. A test should assert
  that neighbouring pixels of a matte ball under a finely striped panorama
  differ by no more than under a plain one of the same mean.
- A panorama given pixels every frame, one that moves, is filtered whole
  every frame. Whether it need be is for the caller to know.
- What was made of a panorama stays on the device while scenes have no
  environment, until its texture is forgotten or another panorama is named.

### Defects of the renderer

These two are in Bevy 0.20.1, are worked around here and are to be mended
there or in a fork of it.

- `ltc_integrate_quad` in `pbr_lighting.wesl` normalises a direction of no
  length where a surface is seen exactly head on, and the light of a
  rectangle is then no number. Any direction along the surface would serve
  there. Once it is mended, `seen_aside` and the define `RECTANGLES` go, and
  the tests in `tests/lights.rs` that look at a rectangle's light with no
  perspective should pass without them.
- `specular_anisotropy` in `pbr_lighting.wesl` squares a roughness that has
  been squared already. glTF squares it once. Once it is mended the root in
  `world/materials.rs` goes, with its undoing in `world/through.wesl`, and
  `a_shine_hardly_drawn_out_is_the_round_one` in `tests/surfaces.rs` should
  pass without it.
