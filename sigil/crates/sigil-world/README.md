# sigil-world

A lit scene in three dimensions, rendered by Bevy on a graphics device
it is handed.

The renderer is Bevy's: physically based materials, lights, shadows,
tonemapping and bloom. This crate is the adapter that lets something with
no window and no game loop use it, on a device it shares with whatever
else draws there. A caller hands over a **`Scene`**, a plain value that
describes all of it, or writes to a **`KeptScene`**, whose things exist from
one frame to the next, and gets the frame back, as bytes or as a texture of
that device.

A scene is a `Camera`, what surrounds it, `Light`s (directional, point,
spot, rectangle, disc) and keyed `Object`s. The light of a point, a spot, a
rectangle or a disc falls off with the square of the distance and has no end, unless
its `range` brings it to nothing that far off. A spot's is whole within its
inner cone and falls to nothing at its outer one, each half as wide as its
cone. The scene's `exposure` is how many times brighter its light is seen,
before a bloom and before its `Tonemap` brings what is brighter than white
into range; a background that is a colour and unlit surfaces keep their
colours, but under a bloom. An object is a `Mesh` (a rectangle, a box with
sharp edges or with its edges rounded to a `radius`, a sphere, a cylinder, a
torus, or `Triangles` given point by point), a `Material` and a placement.
`Mesh::triangles` makes the last of lists and checks them, and has each point
face the way its triangles do where it is given no normals, which is the same
wherever the points lie and in whatever unit. An object with
`Instances` is its one body at each of many `Place`s inside its own placement,
each in a colour of its own where it is given colours: the bodies share a mesh
and a material whatever their colours, so the renderer draws them together, and
a colour that changes makes no material. A mesh of triangles holds its lists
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

## A scene that is kept

In a `KeptScene` a body, a group, a light and a camera are each mounted once
and named by a `NodeId`, a material is added once and named by a `MaterialId`,
and a frame costs what was written since the one before.

| `KeptScene` | Does |
| --- | --- |
| `mount` | adds a list of `Thing`s, each a `Body`, a `Light`, a `Camera` or a `Group` of more, to a group or to the scene itself, and answers a name for every one, a group's before those of what it holds |
| `order` | states the whole of what a group or the scene holds, in order; one that another held goes over with all it holds |
| `release` | lets go of things, each with all it holds |
| `place` | says where bodies and groups are: a list of names, each with a `Placing` |
| `set` | gives things a property each: a list of names with a `Property`, a mesh, one of the scene's materials or instances for a body, the whole of a light or a camera for one of those, whether a body, a group or a light is visible, and what part a body or a group has in the shadows |
| `add_materials` | adds a list of `Material`s for bodies to wear, and answers a name for each |
| `set_materials` | makes materials others: a list of their names, each with a `Material` |
| `release_materials` | lets go of materials |
| `look_through` | names the camera the scene is seen through |
| `set_setting` | states the `Setting`: what surrounds the scene and how it is shown |
| `to_global`, `to_local` | tell where a point of a body or a group is in the scene, and the way back |
| `bounds` | tells the upright box round a body, or round all that a group holds |
| `project`, `ray` | tell where a frame of a size shows a point of the scene, and what may be seen at a point of the frame, as a `Ray` |
| `raycast`, `raycast_from` | tell the bodies a `Ray` meets, or those at a point of a frame, the nearest first, each as an `Intersection` |
| `textures` | tells the textures the scene wears, each with how it is read |
| `revision` | is a number that stays while the scene would be drawn as it was |

A `Placing` is a position, a rotation and a scale in the space of what holds
the thing. The rotation is a `Rotation::Turns`, the three angles about x, then
y, then z as they were written, so that one that is turned further and further
goes on turning, or a `Rotation::Quaternion`. A thing that goes to another
holder keeps the placing it has, so it stands elsewhere.

A `Body` wears a material by its name, and any number of bodies may wear one.
What is written to it is written once, and is seen on all of them with all that
follows from it: how fine their meshes are to be, whether shadows fall on their
backs, when they are drawn. Bodies with colours of their own at their places
take all of it but the colour. A material that is let go stays as it is on the
bodies that wear it, and goes with the last of them; till then it is written to
no more and no other body takes it up. One that no body wears costs a frame
nothing, and the textures it names are not asked for.

A light and a camera have no placing. Each says itself where it is and what it
is turned to, and those points and directions are in the space of what holds
it, so in a group that moves or turns it goes along, a rectangle of light and
the camera's `up` rolled with it. How far a light reaches and how large it is,
and all a camera has but its points, are in the scene's own units however large
its group is scaled.

A body, a group or a light that is given `Property::Visible(false)` is hidden,
and a group hides all it holds with it, what says otherwise of itself among
them. Nothing hidden is drawn, casts a shadow, lights anything or is met by a
ray, and a frame is what it would be without it. It stays all it is: its name,
its place, its mesh, its material and its pipelines, so nothing is made when it
is shown again, and where it is and the box round it are told all the while. A
camera is not hidden, and sees the same from a group that is.

What part a body has in the shadows is `Property::CastShadow` and
`Property::ReceiveShadow`, each `Some(true)`, `Some(false)` or `None`. A group is
told either as a body is, and has a say for all it holds: a body does as it says
itself, or else as the nearest group round it that says anything, or else casts
shadows and has them fall on it. It is so for every kind of light and for the light
that comes through a body from behind, and nothing is made or built when it changes.
An `Object` of a described scene, which is in no group, states both.

How many lights there may be is asked as a scene is rendered, of those that are
not hidden, since a light is hidden or shown after it is mounted and a hidden one
takes nothing of what Bevy has to give. A scene may hold any number.

A scene is seen through its camera. With several, one is named, or the scene is
not drawn; the name goes with the camera when that is let go. A scene with none
is seen as `Camera::default()` sees it.

A name is never given twice. In `place`, `set` and `set_materials` the name of
a thing or a material that was let go is passed over and answered, and every
other write goes through, so a write that comes too late stops no other. Every other mistake refuses the whole
call and leaves the scene as it was: a place that is no number, a mesh, a
material, a light or a camera that cannot be drawn, a property that a thing of
that kind has not, a material to wear that is not there; and in `mount`, `order`, `release` and `release_materials`, which
say what there is and how it is held, any unknown name.
Each is an `Error` that tells what is wrong with which.

Where a thing is follows from what was placed, so it is told at any time, with no
world and nothing rendered, and is true of the last write. A light and a camera
have no space of their own and refuse to be asked, and so does a thing that is
flattened of the way back. What a frame shows where goes by the camera as it is now,
not as the renderer last had it, and is told by Bevy's own `Camera`, which is made
for the question. `Projected` says besides whether the point is in front.

A ray meets a body on the triangles that are drawn of it, on the side that would be
seen, and so at each pixel of a frame what is met first is what is drawn there, but for
what a material leaves out by its alpha. A body that a scale of 0 flattens one way is a
sheet, which is drawn and met; with two such scales nothing of it is either. The whole scene is gone through for each
question, and of a body the ray passes near every triangle.

A kept scene holds nothing of the renderer's. `World::render_kept` makes what
changed since that world last showed it; a scene that another world showed in
between, or a world that showed another scene, stands up whole. What a world
made and wrote is told by `World::counts`.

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

They part from glTF in three things. The light `diffuse` lets through is of
the surface's own `color`, where glTF has a colour for it, white unless given.
An `ior` of 0, by which glTF has a surface mirror everything whichever way it
is seen, is refused, and so is a `specular_color` with a part over 1.

## Lights with a size

A point and a spot may have a `radius`, the ball their light comes from. A
smooth surface mirrors it that large; a matte one is lit as by a point. A
directional light may have an `angular_size`, how wide what gives it is seen
from the scene, in radians.

`Light::Rect` is a rectangle that lights from one face, the one turned to its
`target`: what is behind it gets nothing. Its `width` lies level, but for one
that faces straight up or down, whose width lies along x. Its `range` is
counted from its middle, so one shorter than the rectangle is wide leaves part
of what stands before it dark. Its lumens all leave by that face, where a
point's go out every way, so straight before it, at a distance many times its
size, it delivers four times what a point of as many lumens does. `Light::Disk`
is the same from a disc that reaches `radius` from its middle.

A light of any kind casts shadows where its `shadows` are `Some(Shadows)`. One
that has a size casts them soft: sharp where a body stands on what it shades,
and wider the further they fall and the larger the light is, in the scene's own
units. One that has none casts them sharp all over. What is within the ball of
a lamp or a spot, such as its bulb, is not in its way, and what is outside it,
such as its shade, is. `Shadows::default()` is good for a scene of any size
under a lamp, a spot or a rectangle, and under a sun for one that is a few
units across or more (see the known limits); `samples` is how many places of a
light with a size are asked whether they are seen, from 1 to 256, which for a
lamp, a spot and a sun is rounded up to a multiple of eight, and `normal_bias`
how many texels of a map a surface is lifted off itself, so that it does not
shade itself: `None` is half of one for a light with a size, whose map is held
against the surface as it leans, and 1.8 for one with none. A
device has a number of shadow maps to give, and a scene that asks for more is
refused by the number of lights it has them for: a lamp and a rectangle are of
one count, and the spots of another, of which each sun takes four.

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
and where it is see-through it gives as much less light. Its `diffuse` and its
`specular` are how many times as much of that light a surface scatters and
mirrors: with no `diffuse` a matte body is lit by the scene's lights alone, and
with no `specular` a smooth mirror is black. The light that a rough metal
mirrors more than once before it leaves is summed with what is scattered, by
Bevy as by most renderers, so it goes by `diffuse`, and a rough metal is black
only with neither. A coat and a sheen go by the second,
light from behind a thin body by the first. Neither makes a pass of its own nor
anything anew: they are two numbers the shader is handed with the view.

With `shown` the panorama is seen where no object is, in place of the
background. It covers the frame, over a see-through background too, and it
is light: it goes through the exposure and the tone curve, so it looks as
its reflection in a mirror beside it does. A camera with no perspective looks
one way at every point, and sees the one colour that lies there.

## A render

`World::render` and `World::render_into` make the renderer's entities
match the scene, changing only what differs from the scene before: the
same key is the same object, moved or repainted, and a key that is gone
is an object that is gone. The world keeps a `KeptScene` for this and brings
what is described into it by comparison, so a described scene and a kept one
are drawn by the same steps. A scene that cannot be shown is refused
whole, before any of it is, with an error that says what is wrong and
names the object, or the light by its place in the scene, counted from 1.
Among what is refused are:

- a camera or a light with a point or a direction that is not three finite
  numbers
- a camera with no depth. Its `near` and `far` are finite and more than 0
  with `near` the less, though with no perspective `near` may be 0 or
  behind the camera
- a camera with a perspective whose `fov` is not between 0 and half a turn
- a `roughness`, a `metallic`, an amount or a roughness of a layer, or a part
  of a colour that is not from 0 to 1, and an `emissive` with a part under 0
  or without an end
- an `ior` under 1, a `thickness` under 0, an `attenuation_distance` of 0 or less
  (it may be infinite)
- a box whose `radius` is under 0 or without an end
- a light's `radius` under 0, an `angular_size` that is not from 0 to less
  than half a turn, a rectangle with no width or height, and
  a disc with no radius
- shadows of no `samples` or more than 256, and a `normal_bias` under 0
- more lights that cast shadows than the device has shadow maps for, those that
  are hidden not counted
- more than ten directional lights that are not hidden. Bevy writes that number into the layout of
  what its shaders read of a view and into the shaders themselves, so it is no
  setting. Lamps, spots and rectangles are kept in lists of any length, and are
  short only of shadow maps
- an environment whose `brightness`, `diffuse`, `specular` or `rotation` is no
  number it can have,
  whose texture was given as numbers, or that the device cannot filter,
  which takes compute shaders

| | The frame | Its colour |
| --- | --- | --- |
| `render` | bytes read back, RGBA8, top row first | sRGB, with its coverage apart |
| `render_into` | a texture of the device, of the frame's size, which stays there | sRGB multiplied by its coverage, as a composition reads a texture |

A background with alpha under one leaves the frame see-through there, and
what is seen of it through glass as see-through as the glass is.

A frame holds encoded colour, and is mixed as every other picture is: the
samples of a pixel at the edge of a body, and an `Alpha::Blend` surface with
what is behind it, by the mean of their encoded numbers. A half covering red
sheet is so the same over a colour as over nothing in a frame that is laid on
that colour. Light is what is mixed where light is: what falls on a surface,
what rough glass gathers of what is behind it, and a frame with a bloom, which is
encoded once the light has spread. Under a bloom `Samples::Sixteen` mixes both
ways: the four samples Bevy takes as light, and the four points of the finer
frame, encoded by then, as encoded numbers.

`World::sample` says in how many places each pixel is looked at, which is how
many even steps the edge of a body has. `Samples::One` leaves it in or out.
`Samples::Four`, the one unless it is said, has the renderer draw each edge in
four. `Samples::Sixteen` has it draw a frame twice as fine each way with four a
pixel, which `exchange.rs` gathers into the one that is handed on. Every surface
is then lit four times a pixel, and a soft shadow is made of twice as many
samples. It takes the device's memory for a frame four times as large, which is
for the caller to weigh: a frame is refined whenever that is asked for, but one
whose sides are over half of the longest texture the device has, which is drawn
as with four.

## The device

`World::on` starts the renderer on an instance, adapter, device and
queue someone else opened, and the world opens none of its own. Bevy
uses what the device was opened with and asks the adapter what that is,
so a device opened with everything its adapter offers gives it what it
would have asked for itself. Every texture the world makes or is handed
is one of that device's:

- `render_into` has the camera render straight into the texture it is
  handed. Under a bloom and over a see-through background Bevy leaves light
  multiplied by coverage, which is not what a composition reads, so that frame
  is rendered into the world's own texture and carried over by one pass.
- `set_texture_from` reads a texture where it is: for colour, sRGB
  multiplied by its coverage, as a composition leaves one; for numbers,
  the numbers.

Any number of worlds may be on one device, and each draws what it would if it
were alone there, whatever the others show and whichever of them come and go.
`benches/worlds.rs` tells what a frame of many costs beside one world that
holds as much.
`benches/shared.rs` draws forty small scenes with one renderer that has a camera
for each, holds every frame against that of a world of its own byte by byte, and
tells what each way costs.

The device is shared, so what it objects to while a world renders may be
another library's doing. The renderer goes on rendering, and the render
the objection fell in is refused with the device's words. A device tells one
listener of what it objects to, and each world takes that place while it
renders, so of several worlds on a device the one at fault is refused.

## How Bevy is driven

- Bevy is stepped on the caller's thread and a frame is finished when the
  call returns. The plugin that moves rendering to its own thread is off,
  since a frame rendered there lands after the call that asked for it.
- Every system of a frame runs on the caller's thread, one after another
  (`world/steps.rs`). Bevy would hand each to a pool of threads, which takes
  longer than most of them do in a scene of a few bodies, and a page may have
  many worlds. The systems that go through every body still share that out
  among threads.
- Bevy's steps of a fixed length are not taken, since nothing here goes by
  them. Bevy drops messages that were read only after such a step, so it is
  told to drop them in each frame.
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
  A frame is in some thousands of such parts, which are gone through whatever is
  in them, so one in which no lamp, spot, rectangle or disc of light shines is a
  single part: a sun lights all of it.
- Bevy draws a frame with no bloom in the format of the texture it is handed,
  and averages the samples of a pixel and blends a surface with what is behind
  it as that format holds them. The view this crate hands it is of plain
  numbers (`Rgba8Unorm`), and the shader of each surface encodes what it writes.
  In a format that the device encodes as sRGB they would be mixed as light, by
  which the edge of a dark body before a bright ground is nearly all ground.
  Bevy's own word for this, `CompositingSpace::Srgb`, is for a `Camera2d`, and
  is passed over with a warning for any other.
- Bevy draws an edge in two, four or eight samples, and the
  graphics devices of the Mac have no eight. Its `Fxaa` and `Smaa`
  smooth a finished frame, once the samples of each pixel are mixed. They find
  edges by contrast, so they pale the thin strokes of small type on the drawings
  that bodies wear, over four samples a pixel as over one. Over one, which is what
  `Smaa` is made for, a bar less than a pixel wide is a row of dashes before they
  come to it and stays one. Its smoothing over time goes by the frames before, and one drawn
  once has none. So the finer frame is this crate's.
- Bevy brings a frame with no bloom into range in the shader of each
  surface, an unlit one with the rest. Objects wear Bevy's material with one
  part more (`world/finish.rs`), which takes what is unlit out of that. A
  frame with a bloom is brought into range whole, once the light has spread.
- The clearcoat, the drawn out shine, what a surface mirrors head on, the
  light scattered through it from behind, a light's `radius` and a
  rectangle's light are Bevy's own. The added part of the material carries
  what Bevy has not, in the table Bevy keeps its materials in, since bodies of
  many materials are drawn together only while all of a material is in that
  table.
- Every surface that is lit is drawn with this crate's shader,
  `world/finish.wesl`: Bevy's stages in Bevy's order, with a sheen and with
  what is seen through a surface added where a material asks for them. An unlit
  surface is drawn with `world/unlit.wesl`, the stages Bevy has for one. Bevy's
  own shader writes light, and these encode it where there is no bloom.
- Bevy lights a surface in one function that cannot be asked for a part of
  what it does, nor handed a shadow. `world/lit.wesl` goes through the lights
  in its place, each of them once, with the functions Bevy has for each part:
  what a lamp, a spot, a sun and the surroundings give is Bevy's. What a
  rectangle of light gives is worked out in `world/rectangle.wesl`, by Bevy's
  way and from Bevy's tables but without its list of corners, which a graphics
  device keeps in memory and not in registers. Bevy has no disc of light, in
  `bevy_light` or in its shaders. A disc is given to it as a `RectLight` whose
  `height` is less than nothing, a number it hands to the shader as it is. By
  that the shader knows a disc, and goes round it as a shape of 48 sides that is
  as large.
- A soft shadow is worked out in `world/soft.wesl`, from Bevy's shadow
  maps. The shader has the part for them only in a scene with a light that has
  a size and casts shadows, so that one without pays nothing for them. For each
  point it first looks for bodies in the cone from the point to the whole of the
  light, which says how far off what stands in the way is, and then how much of
  the light a body that far off covers, in as many places as `samples`. For a
  lamp, a spot and a sun Bevy's functions do both, those that look for what is
  in the way (`search_for_blockers_in_shadow_cubemap` and
  `search_for_blockers_in_shadow_map`) and those that filter
  (`sample_shadow_cubemap_jittered` and `sample_shadow_map_jimenez_fourteen`).
  Each of them looks in eight places that lie one way, and holds all eight against
  one depth, so that by itself it leaves grain, and has a wide shadow lie over
  every surface that leans. So they are asked many times over. Those that look for
  what is in the way go over the same sixteen discs, each wider than the last,
  whatever `samples` is; those that filter go over an eighth as many small discs
  as `samples`, which lie all over the light's cone, each held against the plane of
  the surface where it is. Where some of what is in the way is much lower than the
  rest, the low part is filtered by itself, no wider than its own shadow, so that a
  body's foot is dark under the wide shadow of its top. A shadow that only a few of
  the discs found the body of is thinned by how few, so that it ends evenly.
- Bevy's finished soft shadows, made of the same functions, are not as wide as the
  light's size asks for: a lamp's (`sample_shadow_cubemap_pcss`) is a small
  constant share of that, a spot's (`sample_shadow_map_pcss`) is counted in
  texels of its map, and a sun's goes by how far off the far side of its map is.
  A light with no size keeps Bevy's own shadow untouched.
- Bevy's `ContactShadows`, which would darken the foot of a body, stay off. They
  walk to the middle of a light alone, which lays a hard edge into a soft shadow,
  and take every body to be as thick, by one length. In a frame of several samples
  a pixel they go by the depth of one of them, and so leave dark points on a lit
  floor that is seen aslant.
- A rectangle and a disc of light have one face, so their shadows are looked for
  in places of this crate's own, laid evenly over the light and each held against
  the plane of the surface.
- Bevy makes a shadow map for lamps and one for suns and spots whether or not a
  light casts anything, and hands both to every surface's shader. Of a kind that
  no light of the scene casts into, the map is of one texel; it is of its full size
  from the frame in which the first one does, and for as long as there is one, hidden
  or not.
- What is within the ball of a lamp or a spot is left out of its shadow map by
  the shader of what casts shadows, `world/cast.wesl`. Bevy has a near side to
  each map, which is flat, and would leave out what stands beside the ball too, and
  layers (`RenderLayers`), which leave out whole bodies: one that holds a bulb and
  reaches into the ball would darken all that is behind it.
- A rectangle of light that casts shadows holds a black lamp in its middle, by
  whose shadow map the shader finds what is before the rectangle. Bevy hands the
  shader nothing that says whose a lamp is, so the two are told by where they
  are and by a range that is alike to the last digit, which differs by a hair
  between rectangles whose shadows do.
- At the edge of a body the way it faces, carried between the points of its
  mesh, runs past what can be seen, and a mirror ball would be edged with
  specks of what is on its other side. The shader brings it back to the last
  way that is seen, but for a surface whose normals say that it faces away.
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
  added after. Bevy passes over what stands before the glass where it is told
  how deep the frame is, by a `DepthPrepass`, which draws each opaque body twice.
  The camera has one only while glass is seen before a background that covers or
  a panorama that is shown, and Bevy's answer there, that nothing is, becomes what is straight behind the
  glass, or two pixels beside that where the edge of what stands there goes
  through the pixel. The copy is a texture in the format that is decoded as it is read
  (`world/through.rs`), and is swapped in for the one of plain numbers, as the
  frame is, that Bevy makes and would have rough glass blur the encoded numbers
  of. Bevy's lies unused beside it, so while glass is shown in a frame with no
  bloom the device holds one texture of the frame's size more than is read, of the
  finer frame's with `Samples::Sixteen`.
- Bodies that show what is behind them, by a transmission `factor` or by
  `Alpha::Blend`, are drawn the farthest first, each as far off as the middle
  of its mesh is, and those as far off as each other in the scene's order
  (`world/turns.rs`). The camera has Bevy's `NoIndirectDrawing`: Bevy would
  otherwise have the device cull the bodies and count them into their draw, in
  whatever order it gets to them, and one description would come out as two
  pictures. Bodies that share a mesh are one draw all the same; what it takes is
  a draw from the processor for each different shape, which is felt from
  thousands of them on. Bevy's `NoAutomaticBatching` on those bodies alone would
  keep them in order too, at a draw for each of them, and a crowd of one shape
  is the commoner scene. A second camera, which draws nothing, goes without
  `NoIndirectDrawing`: Bevy culls what a lamp or a spot shades on the device
  whatever the first one says, and hands the device the sizes of bodies only
  where some camera is without it.
- A light keeps its entity for as long as it is of its kind, whatever else of it
  changes, and with it what the renderer made for its shadows. A described light
  is told from the others by its place among them.
- A light in a group is no child of the group's to the renderer, which would
  hand on the group's scale and lean to it. Where it is in the world is worked
  out here (`KeptScene::space`), and the camera's place with it: when it is
  written to, or a group moved.
- What is hidden has Bevy's `Visibility::Hidden`, and all else of a body or a group
  `Inherited`, so what is in a hidden group is hidden by Bevy, which passes that down
  as it does where things are. A light in a group is told apart, as its place is and
  for the same reason (`KeptScene::shown`).
- What casts no shadow has Bevy's `NotShadowCaster`, which keeps it out of the maps
  of every light, a rectangle's black lamp among them, and what none falls on has
  `NotShadowReceiver`, a bit of a body's flags that `world/lit.wesl` and
  `world/sheen.wesl` go by where they ask for the shadow of any light. Bevy passes
  neither down, so `KeptScene::shaded` looks for who has the say, a write to a group
  has every body in it gone over (`note_shaded`), and each of a body's instances is
  marked (`shade` in `world/materials.rs`).
- A body or a group is an entity, and one in a group is a child of the group's,
  so where it is in the world is worked out by Bevy, for what moved. A body
  with instances is a parent whose bodies are its children.
- Bodies of one shape share a mesh, made for the first of them and let go
  with the last by Bevy's own count of who holds it (`world/meshes.rs`). A body whose shape changes takes another
  and leaves its equals alone; one that changes in two frames running is taken
  to go on changing, and has a mesh of its own that is written in place.
- A material is one asset of the renderer's, made when a body first wears it and
  written in place (`world/stand.rs`), so all that wear it follow with nothing
  written to them; only those whose mesh, shadows or turn it has a say in are
  gone over. An object of a described scene has one to itself.
- A colour a body has of its own at its place is Bevy's `MeshTag`, a number for
  each entity that the renderer hands the shader and has no use for itself, and
  the material such bodies wear is a second asset whose colour is white. What
  Bevy's shaders make of a surface is multiplied by it, in `world/finish.wesl`
  where the surface is lit, in `world/unlit.wesl` where it is not, and in
  `world/cast.wesl` for what a light's shadow map is told of a body that is cut
  out or seen through.
- How deep the scene is goes by where its bodies are in the world, so it is
  worked out in Bevy's own schedule, after they are placed and before the
  shadows and the lights are laid out (`world/shadows.rs`). It is worked out
  again only when a body moved, grew, came or went, the camera changed or a sun
  came, and never for a scene whose lights ask nothing of it.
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
  Bevy filters the cube on the device into what a surface mirrors at each
  roughness. It moves the directions a texel looks in by a chance, and its
  feature `bluenoise_texture`, which takes that from a drawing of noise it
  carries, is off: that lays the specks of a small bright spot elsewhere and
  makes them no fewer and no fainter. What a matte surface scatters is worked out by a second pass of
  this crate, from everything on a small level of the cube, each texel weighed
  by how far the surface is turned to it. Bevy filters every frame whatever it
  is given, so it is given the cube in an entity that is gone once the cube
  has been filtered. A panorama is filtered again when its texture is given
  pixels, when the scene names another, and after a render the device objected
  to. Turning it, changing its brightness, showing or hiding it, and a scene
  without it in between filter nothing.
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
  direction of a drawn out shine under, and the texture that says both point
  by point. `Material::anisotropy_texture` has each way at twice its angle, and
  the shader halves it (`brushed` in `world/finish.wesl`). In glTF's own form a
  way and its opposite are two texels as far apart as can be, though they are
  one way, and what is read between them lies across both: a line down a disc
  that is brushed round, wherever its ways go from the one to the other.

What the other layers wear is this crate's, in the added part of the material
(`Added` in `world/finish.rs`) and read by `world/layers.wesl` before anything
is lit. `Material::layer_texture` is a map of amounts, each multiplied with the
number the material has: red the clearcoat, green its roughness, blue the
transmission; `clearcoat_normal_texture` is the coat's own normals, and
`sheen_texture` the colours of the sheen. `iridescence_texture` is glTF's: red is
how much there is of a film, and green how thick it is.

Neither a thin film nor glass that splits colours is in Bevy: its glTF loader
says of `KHR_materials_iridescence` and of `KHR_materials_dispersion` that it
has neither. Both are here. `world/film.wesl` is the Khronos sample renderer's
sum of the waves a film mirrors, answered as what the surface mirrors head on,
which is what every light, every rectangle and the surroundings are told of it
(`HeadOn` in `world/lit.wesl`) and what a glass keeps back. That sum does not
come to the bare surface as a film thins away, so one under 20 nanometres is
brought in with its thickness: at 0, and where a drawing of the thickness is
black, the surface is as it is without. `world/through.wesl`
looks through a body with a `dispersion` three times, at the index of each colour.

Bevy has the first two of these for a clearcoat, under
`pbr_multi_layer_material_textures`, and that is left off, so that a scene is
drawn on an M1 and an M2 too. The renderer counts 64 of each texture and of
each sampler that a part of a material has. The tables of those two hold 1024
together, so a part has at most 16 of them there; an M3 and what came after it
hold 500 000, and have room for any. Bevy's part has 14, seven textures and a
sampler for each. The feature makes it 20: on an M1 it is then bound outside
the table while the added part stays in it, the two layouts disagree, and the
device refuses every frame. The added part is counted for itself, and its four
textures and the one sampler that reads them are 5. What is refused is a tree, not a
scene: no material of a scene wears more than there is room for, and
`both_parts_of_a_material_are_bound_in_one_table` fails, on any machine, where one
part of a material has grown past 16. The next amount of a layer goes in the channel of
the map of amounts that is free, and the one after that in one more texture.

## Textures

A texture has every smaller level of itself, and is sampled along the
direction a surface is squeezed in, so type on a surface seen from the
side stays type. Bevy makes the texture empty, and it is filled on the
device when the world next renders: its largest level from the bytes or
the texture it was given, each smaller one from the level above by a
pass. Levels of colour are averaged in linear light and weighted by
coverage, so a see-through edge keeps its colour; levels of numbers are
plain means. Bevy's own passes for making the levels (`MipGenerationJobs`)
take no sRGB format and one layer of a texture, and weigh nothing by its
coverage, so the passes are this crate's.

A name given pixels of the size and kind it has keeps its texture, and
is filled in place. `World::retain_textures` forgets those a caller does not
keep, but never the panorama of the scene rendered last.

## Boundary

The crate knows nothing of pages, pens, compositions or sketches: a
texture is pixels under a name, and a device is four handles. Shapes
beyond the few above are triangles the caller computes. A
turned profile, a surface from a function, and the maps of relief and of
roughness and metal made from drawings are Python's (`sigil.world`).

## Known limits

- `KeptScene::raycast` tries every triangle of a body whose ball the ray goes through,
  and builds the triangles of a shape with a name anew for each question. A mesh of a
  million triangles asked every frame is slow: what is missing is a tree over the
  triangles of a mesh, kept for as long as a body wears it. A test should then assert
  that every answer equals that of going through them all.
- A body that a scale of 0 flattens to a sheet is drawn with the light from all round
  and none of a lamp's: the renderer carries the way a surface faces by the inverse of
  where the body stands, and that has none. It was meant to be lit as a sheet that thin
  is. A test should assert that a lit rectangle scaled by `[1.0, 1.0, 0.0]` has the
  pixels of one scaled by `[1.0, 1.0, 1.0]`. Until then a scale of `1.0e-6` is lit.
- A body with a scale under 0 is inside out: its triangles keep the way they are wound, so
  its near side is left out and the far one is seen from within, unlit, and a ray meets the
  far one first. It was meant to be the body mirrored. A test should assert that a ball of
  radius 0.6 with a scale of `[-1.0, 1.0, 1.0]` is met by a ray from 5 before it after 4.4, and
  has the pixels of the ball without. Until then make it `double_sided`, or mirror its mesh
  and turn its triangles round.
- A relief is lit, not displaced: its outline stays flat.
- A picture that a box wears stands as it does on a rectangle on its back and its
  top alone, with sharp edges and with rounded ones. On its front, the face toward
  z, it is upside down and mirrored, so that letters read backward; on its right
  it lies on its side, mirrored too; on its left it is turned by a quarter; and on
  its bottom it is mirrored. Each side was meant to wear it upright, as a
  rectangle that faces the same way does. A test should assert that a picture with
  another colour in each quarter, worn unlit, shows from the front, the back, the
  left and the right each colour in the corner where a rectangle seen from its
  front has it. Until then turn the box half round, so that its back is in front.
- A cylinder and a torus wear a picture upside down, and their front shows not its middle but
  what is a quarter of the way in from its end. On a torus its top edge and its bottom edge meet
  along the outermost line of the ring, the foot of the picture above. Both were meant to wear
  it as `sigil.world.lathe` and the solids do, its top up and its middle toward the viewer. A
  test should assert that a picture with another colour in each quarter, worn unlit, shows the
  same four colours in the same corners from the front of a cylinder and from that of the same
  cylinder turned on a lathe. Until then make either with `lathe`.
- With `Samples::Sixteen` a picture that a body wears one pixel to one is softened: it is looked up at
  places that lie between its pixels, four to each, and their mean is handed on, where with one and
  with four samples it comes out as it went in. It was meant to be as sharp as with four, and only
  the edge of the body finer. A test should assert that a square as large as the frame, worn unlit by
  a picture with one pixel to each of the frame's, is that picture with `Samples::Sixteen`. Until then
  draw what is worn one to one with `Samples::Four`.
- The shadows of a sun are shared out over the whole depth of the scene
  before the camera, so in a deep one those far off are coarser than those
  as near as what the camera looks at.
- A map of a sun's shadows is a whole number of units wide at the least, so
  in a scene well under a unit across those shadows have ragged edges, and in one
  smaller still they are smears beside where they belong. They were
  meant to be the same in every unit. A test should assert that a sun's
  shadow in a scene a hundredth of the size has as sharp an edge.
- Under a bloom unlit surfaces and the background go through the tonemap
  with the rest of the frame, and edges and `Alpha::Blend` surfaces are mixed as
  light, so the edge of a dark body before a bright ground looks thin. With
  `Samples::Sixteen` it looks less so, since only each four of the sixteen are,
  and its steps are uneven. They were meant to be mixed as without a bloom. A test
  should assert that the edge of a black board before a white ground goes in the
  same even steps with a bloom of nearly nothing as with none.
- A frame is rendered whole every time it is asked for. Whether the
  scene or what it wears changed is for the caller to know, and not to
  ask.
- Each world is a Bevy renderer of its own, with its own pipelines, on
  the device it shares.
- Every frame is drawn in passes of its own, and a pass takes the device about as
  long for a frame of a few pixels as for one of many. That is the least a page of
  many small scenes that all move can take, with a renderer for each as with one for
  them all, as long as each has a camera and a frame of its own.
- A material that is written to has the renderer go over every body that wears
  it, though the scene hands it over once: Bevy takes each of them for changed,
  whatever became another in the material.
- A body holds nothing: only a group does. One mounted in a body is refused.
- Opaque surfaces that lie in one plane are seen in the order the renderer
  holds them in, which is not always the scene's: one that is painted anew may come
  to lie over another or under it, and stay there, and a world that has just
  been made shows it otherwise. A kept world was meant to show what a new one
  does. A test should assert that of three overlapping sheets in one plane,
  the middle one painted anew, a world that showed them before and one made
  for the frame show the same.

### Surfaces

- The roughness of a sheen, the thickness, the light through from behind and
  the strength and colour of what is mirrored head on wear no map: each is the
  same all over a surface, where glTF has a texture for it. A test should
  assert of each that a map of it black on the left and white on the right is,
  half by half, the material without it and the material with it.
- A blended texture is darker along the edges of what it leaves clear: a white
  sheet with a hole cut in it, `unlit` and with `alpha_mode="blend"`, over a
  white ground has a line of up to thirty levels of grey round the hole, facing
  the eye or turned from it and at any size of the texture. An edge was meant to
  be the sheet's colour, covering less and less. A test should assert that such
  a sheet over white has no pixel darker than white. Until then lay the sheet
  over a ground that is dark enough for the line not to show.
- A surface whose shader the renderer cannot make is left out of the picture,
  and `render` answers as if it had been drawn once it has waited long enough.
  It was meant to answer an error that names the shader. A test should assert
  that a scene drawn with a pipeline that never comes is an error.
- Of the whole spectrum glass that splits colours is looked through at three
  indices of refraction, one for each colour of the frame, so an edge seen
  through much `dispersion` is three edges and not a band. It was meant to be
  a band. A test should assert that a white line seen through glass with a
  dispersion of 14 has no dark column between its red and its blue.
- A film's colour is worked out for the angle a surface is seen at, and what it
  mirrors of a light that comes from far aside takes its colour from that angle
  too. glTF has each light in the colour of its own angle. A test should assert
  that a rough sheet with a film, under one lamp far to its side, has the
  colour the film gives halfway between the lamp and the camera.
- A film goes black at the edge of a body where it mirrors little head on. A soap film 25
  nanometres thick over black, under an even white room, is black from 65 degrees of slant to
  the rim, since what the film gives at a slant is turned back into one amount head on, and an
  amount near nothing is taken to have no bright edge. All light that comes along a surface is
  mirrored, whatever the film, so the rim was meant to be the brightest part. A test should
  assert that such a ball is brighter at 80 degrees than at its middle. Until then a film thick
  enough to mirror something head on keeps its rim.
- Rough metal under a lamp, a sun or a spot does not send back what comes to it. White metal of
  a `roughness` from 0.3 to 0.6 gives back about a fifth more, more still where it is drawn out
  by `anisotropy`, and at 1 about two thirds, while under surroundings it gives back all of it
  at every roughness. What is lost between the ridges of a rough surface is made up for by
  Bevy's fitted polynomial and not by its table of what was lost, which is a feature that is not
  asked for here (`dfg_lut`). It was meant to give back all of it under a lamp too. A test
  should assert that white metal under one sun, summed over every way it is seen from, sends out
  what a matte white does.
- A `clearcoat` over metal takes a little more light than it mirrors: white metal with a coat,
  in an even white room, is a few hundredths darker than without, where matte white keeps its
  light under one. It was meant to be as bright as the room, as both are bare. A test should
  assert that a coated white metal ball under a white panorama cannot be told from the panorama.
- A `roughness` or a `clearcoat_roughness` under 0.089 is drawn as 0.089 under a sun, a lamp or
  a spot. It was meant to be as smooth as it is stated, as it is under a rectangle of light and
  in what it mirrors of the surroundings. A test should assert that the spot of a sun in a metal
  ball of 0.03 is smaller than in one of 0.089. Until then what is to be smoother is lit by
  rectangles and surroundings.
- A matte surface goes by two laws. What it sends back of a sun, a lamp or a spot follows its
  `roughness`, by Bevy's Burley term, so that one seen from low down is brighter at 1 and darker at
  0.5, while of a rectangle, a disc and the light from all round it sends back the same at every
  roughness and toward every side. Two lights that bring as much to a wall so leave it unlike. All
  were meant to go by one law, the even one of glTF. A test should assert that a white surface with
  no `specular`, seen from low down, is of one brightness under as much light from a sun, a lamp, a
  rectangle and all round, at a `roughness` of 1 and of 0.5.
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
- The lights of a scene, with their shadows, are gone through again for a
  surface with a sheen, and once more where it has a clear coat as well, so a
  cloth among many lights costs that much more to shade.
- Under `anisotropy` a mirrored rectangle or disc of light is as rough as the
  surface and is not drawn out, and the width a lamp's `radius` adds is weighed in the
  shine's brightness as in a round one. Each was meant to be drawn out as a
  sun's shine is. A test should assert that a rectangle or a disc too
  small to be told from a point is mirrored in brushed metal as a lamp there is.
- Under `anisotropy` the surroundings are mirrored as by a surface that is turned toward the
  eye, by Bevy's bent normal, and are not drawn out. So a metal brushed crosswise shows what
  stands somewhere else in the panorama, and is black where an even one mirrors a bright
  patch, while one brushed the other way looks as if it were not brushed at all. The
  surroundings were meant to be drawn out as a sun's shine is. A test should assert that a
  brushed plate mirrors a small patch of a panorama where, and as wide each way as, it does a
  sun that stands there. Until then light a brushed surface by lamps and suns.
- How dull a surface with a `normal_texture` looks goes by how large it is in the picture.
  Seen small, many texels of the map come to one pixel and their mean is a surface that faces
  one way, so fine ripples in metal turn to a flat mirror. How far the ways that were averaged
  lay apart was meant to be added to the roughness. A test should assert that a sheet of
  ripples eight texels long sends back as much of a sun in all at a sixteenth of its size.
  Until then widen the `roughness` by hand for a body that is seen from far off.
- The shine of a body is worked out at one place of each pixel, by the `roughness` it was told,
  however far the surface turns within the pixel. So a smooth bevel or a rounded edge that is a
  pixel or two wide is a row of bright and dark dashes. How far the surface turns there was
  meant to be added to the roughness, as three.js has it. A test should assert that a polished
  bar with a rounded edge of less than a pixel, turned a little aside, is within a few levels at
  every pixel of the same bar drawn six times as large and averaged. Until then give a narrow
  edge a `roughness` of its own, or draw the scene larger.
- What a surface mirrors when it is seen along itself falls off with its
  `specular` only near 0: at a half it is still nearly whole, since Bevy
  takes all but the faintest surface to mirror everything there. glTF has it
  follow `specular` all the way. A test should assert that a black sheet with a
  `specular` of 0.5, seen along itself with a sun low behind it, sends half of
  what one of 1 does.

### Glass

- The frame is copied four times at most, so of more than four bodies of
  glass, each place of an object with instances counted, some are drawn from
  one copy and not seen through each other, and a coloured body of glass
  close behind a clear pane may be missing from the picture altogether: with
  six panes farther off, what is seen in its place is the ground. All were
  meant to be. A test should assert that six panes one behind another, each
  letting half the light through, leave a sixty-fourth of it, and that the
  body behind the clear pane has its colour however many stand farther off.
- A surface with `Alpha::Blend` that is not glass itself is drawn after all
  glass, so one behind glass is laid over it or missing from it, and never
  seen through it. A test should assert that a half covered red sheet behind
  a clear pane is the colour it is without the pane.
- Glass casts the shadow of a solid body, and so do a surface that lets light
  through by the `diffuse` of its `transmission`, as paper does, and one with
  `Alpha::Blend` that covers more than a twentieth, however little that is; one
  that covers less casts none. Each was meant to let light through to what
  stands behind it. A test should assert that a clear pane between a light that
  casts shadows and a floor leaves the floor lit, that a coloured one or a sheet
  of red paper lights it in that colour, and that a sheet which covers half
  leaves half the light. Until then a body told to cast no shadow leaves all of it.
- What is seen through glass is as if it stood the `thickness` of the glass
  behind its front, wherever it does stand. A ball shows a page that it touches
  and one many times its width behind it alike, where a far one was meant to be
  upside down, and rough glass blurs a page that lies on it as much as one far
  off. The bent view was meant to go on to what it meets, and a blur to widen on
  the way there. A test should assert that a ball before an arrow far behind it
  shows the arrow turned over, and that a rough pane shows it sharper the nearer
  it stands to the pane.
- Only what is in the frame is seen through glass: what is outside it, or
  hidden behind something else, cannot be bent into view. Where a bent view
  comes to what stands before the glass, what is straight behind the glass is
  shown, unbent, so that a thick ball is a clear bubble on one side of a post
  before it and a lens on the other. A test should assert that a ball just outside the frame is seen in a
  thick body of glass that bends the view toward it.
- A round body within a shell of bending glass is torn along a ragged line over a background that
  covers, though nothing stands before the shell. The bent view is looked for at another place of
  the frame than the pixel's own, and what is found there is taken to stand before the glass where
  it is nearer the viewer than the glass at the pixel, as the middle of a ball is nearer than the
  glass toward its rim. There the view is shown unbent, beside a bent one. Only what is before the
  glass at the place where it is looked for was meant to be left out. A test should assert that a
  striped ball in a shell of glass a hundredth larger, with an `ior` of 1.5 and a `thickness` of
  0.1, shows its stripes unbroken over grey. Until then give a shell an `ior` of 1.
- Two bodies of glass one within the other, as a tumbler and a film on it, take their turn by
  how far off their middles are, so with one middle by the order in which they were given, and
  the outer one may be laid under the inner and lost. The outer was meant to be seen last from
  every side. A test should assert that two balls of glass about one middle, the larger with an
  `iridescence`, have the same pixels whichever is given first. Until then give the outer one
  after the inner.
- Where nothing stands behind glass, the background of the scene is seen through
  it. In a scene lit by surroundings that it does not show, over a black
  background, a clear ball is so black within and mirrors a bright room, where
  it was meant to show that room bent. A test should assert that a clear ball
  under a white panorama is as bright whether the background is that panorama or
  black. Until then stand a sheet behind the glass or show the surroundings.
- Rough glass shows a trace of the edge of what stands before it: Bevy looks at
  how deep the frame is in one sample of one point where it reads a mean of four,
  and finds nothing nearer past the edge of the frame, whose last points it reads.
  A test should assert that a red sheet before a rough ball leaves no pixel of
  the ball redder than it is green by more than one does before a clear one.
- Rough glass shows a woven grain where what is behind it has a strong contrast.
  Bevy reads the frame at sixteen places round the one a pixel sees, turned by an
  amount that differs from pixel to pixel in a fixed pattern, and leaves it to the
  frames after to even that out, which one drawn once has not. Its quality `Ultra`
  reads twice as many and leaves the weave fainter, not gone. `Samples::Sixteen` thins it. It was
  meant to be a smooth blur. A test should assert that a rough pane before a board
  half black and half white shows, down each column, one brightness.
- What a thick body of clear glass magnifies is the frame as it was drawn, one
  colour a pixel, so small type seen large in a ball is soft and an edge in it is
  ragged. `Samples::Sixteen` has it read a frame twice as fine each way. It was
  meant to be as sharp as what stands beside the ball. A test should assert that a
  leaning edge seen three times as large through a ball is no wider than one seen
  without it.
- Over a see-through background, with no panorama shown, what stands before glass is in what is seen
  through it, where the view is bent or blurred. It was meant to be left out, as
  it is before a background that covers. A test should assert of a scene with a
  background of no alpha that a red sheet before a thick ball of glass is not
  seen in the ball.
- `attenuation_color` colours what is seen through a body and not the light
  that `diffuse` scatters through it. glTF's volume colours both. A test
  should assert that a thick leaf with a green `attenuation_color`, lit from
  behind, is green in front.
- Over a see-through background coloured glass lets through what is under
  the frame alike in red, green and blue, by the mean of the three, since a
  frame has one coverage. A test should assert that red glass over a clear
  background, laid over white, is red as it is before a white wall. A frame
  with a coverage for each colour would be needed.
- Glass with `Alpha::Blend` over a see-through background leaves coverage by
  its `color`'s alpha alone, so a clear pane whose alpha is a half darkens what
  the frame is laid over by half. It was meant to leave the frame as
  see-through as an opaque pane does. A test should assert that a pane with a
  `factor` of 1, a `specular` of 0 and a white of half alpha, blended over a
  clear background, leaves the frame clear.
- Rough glass over a background that is partly see-through and has a colour
  shows it too dark, since what it gathers of many points of the frame is
  decoded before their coverage is told apart from their colour. It was meant to
  show it as clear glass does. A test should assert that a pane with a `factor`
  of 1, a `specular` of 0 and a `roughness` of 0.8 leaves a white background of
  half alpha as it is.
- Rough glass before pure black goes through Bevy's guard against stray
  bright points, which takes the `min` of a colour and of what is no number;
  a device may answer either. It was meant to be black. A test should assert
  that it is, on each kind of device the crate is run on.

### Lights and surroundings

- A surface that is not `double_sided` stops the light that comes to its front
  and none that comes to its back. So a closed ball round a lamp lets all of it
  out, and a sheet casts its shadow or none by which way it is turned. It was
  meant to stop light from either side. A test should assert that the floor
  under a lamp in a closed opaque ball is dark. Until then make a shade
  `double_sided`.
- The `intensity` of a spot is what would leave it if it shone every way with
  the strength it has along its middle, so a narrower cone is no brighter and
  gives less light in all. It is stated in lumens, which were meant to be those
  that leave it. A test should assert that the light on a wall which takes in
  the whole cone, summed over the wall, is the `intensity` at any angle of the cone.
- Lights that cast shadows are refused where they are more than the device has
  shadow maps for, and well within that number they can fail otherwise: on a Mac
  that has maps for over three hundred lamps, sixty end in a panic of the
  renderer, for which a buffer it asks the device for is not valid. In Python it is a
  `PanicException`, which `except Exception` does not take. They were meant to be
  drawn or refused in words. A test should assert that a scene of sixty lamps
  that cast shadows is a picture or an error.
- A soft shadow is worked out from what the middle of the light sees. A body
  that only the rim of the light is hidden by, behind another that hides it from
  the middle, shades nothing, and where bodies at two heights shade one point
  the edge is as wide as the mean of the two would have it. So the ground under
  the near side of a ball that stands on it, and close behind the foot of a box, is
  lighter under a large light than it should be. And the light that a large lamp
  sends through a small hole is too bright in the middle of where it falls, which the
  middle of the light sees, where it was meant to be spread over it. A test of a better one should assert that two boards one over the other,
  and a board with one round hole, shade the floor as the sum over a hundred
  points of light does.
- Bodies are looked for up to three quarters of the way from a surface to a light
  that has a size, so the shadow of one held closer to a large light than that
  ends in a faint rim where it was meant to fall off to nothing. A test should
  assert that a board a tenth of the way before a window as wide as it is far
  shades the floor as the sum over a hundred points of light does.
- Where a wide shadow of a small body lies in that of a larger one, or has all but
  come to nothing, it ends in a faint edge, with a short row of dots along it
  where it is darkest. The renderer looks for bodies in the same eight ways from
  every point, and mixes the depth of a body with that of what lies behind it at
  its outline, so what is found changes at a line. It was meant to fade evenly. A
  test should assert, of a ball beside a board under a lamp with a `radius` of a
  quarter of its distance, that parts of the floor two pixels wide lie no further
  from the sum of sharp lamps than their neighbours do.
- A shadow is as soft as the light is large only down to a texel and a half of
  its map, and a very wide one shows a fine grain, which more `samples` thin.
- The edge of a soft shadow is let go early on its bright side, so under one square light it is
  about a quarter narrower than the light is wide: from a tenth to nine tenths of the light, 73
  units where the width of the light and the two distances make it 96. The last step of the
  search fades the shade where few of the places it asks have a body before them. It was meant
  to be as wide as they make it. A test should assert that the edge of a board under one square
  light is within a few hundredths of that under the same light laid out of a hundred. Until
  then lay a light whose shadows count out of sixteen smaller ones.
- The shadow of a rectangle or a disc of light is the coarser the farther the light stands,
  however large it is made to match: under one a twentieth as wide as it is far off, a rod an
  eightieth of a unit thick throws its shadow from 1 unit off and none at all from 2, where a
  spot with a `radius` throws the same from 8. The map of such a light looks every way from its
  middle, and that of a spot down its cone. The soft shadow of a low body is so crossed by
  slanting stripes, the plainer the farther it lies from the light, which neither more `samples` nor
  another `normal_bias` takes away: of six flat blocks in a row under one rectangle the last
  has them twice as strong as the first. It was meant to be as fine as a spot's, and even. A test
  should assert that the rod is as dark under a rectangle at 8 units as under a spot there, and
  that along a block the shadow beside it is of one darkness.
  Until then light what is thin by a spot, or have the light nearer and smaller by as much.
- What stands before a light dims the whole of its mirrored mark and hides no part of it: a
  board before the left half of a square light leaves the mark of the light in a chrome ball as
  wide, and half as bright. It was meant to cut the mark, so that a slat before a window is a
  dark bar in the eye. A test should assert that the left half of that mark is black and the
  right half as bright as it was. Until then lay the light out of parts and leave out those that
  are hidden.
- The scale of a group reaches the bodies in it and the places of its lights, and not how large
  those are: a rectangle of light in a group at twice the scale lights and is mirrored at the
  size it was given, beside a sheet of its size that is twice as large. It was meant to go with
  the group, as the bodies do. A test should assert that a rectangle in a group of scale 2 has
  the pixels of one twice as wide and high outside it, for the same light in all. Until then
  give the light its size as it is to be.
- A lamp or a spot with a `radius` is mirrored as large as the ball and too
  dim, the more so the larger it is, by Bevy's rough measure of how a shine
  spreads under a large light. It was meant to be as bright as a ball that
  sends out so many lumens. A test should assert that the middle of a lamp
  mirrored in a smooth metal is within a tenth of its `intensity` over the
  square of `2 pi radius`.
- The `angular_size` of a sun is in its shadows alone. In a smooth surface a sun of 20 degrees is
  mirrored as the same point as one of 1, and as bright, where a lamp's `radius` widens what
  is seen of it. It was meant to be mirrored as wide as it is. A test should assert that the
  sun and a lamp whose ball covers as much of the sky are mirrored in a smooth metal ball as
  spots of one width. Until then have a lamp with a `radius` stand far off, or paint the sun into the
  panorama.
- A panorama has eight bits a channel, so nothing in it is brighter than
  white, a sun no more than a wall, and it casts no shadows. A picture of a
  place was meant to light as the place does. A test should assert that a
  panorama with one spot a thousand times as bright as the rest lights a
  matte ball from that side.
- A small bright spot in a panorama is mirrored by a rough surface as a strew of
  specks, since Bevy looks in no more than some hundreds of directions for each
  texel of what it filters. It was meant to be one soft shine. A test should assert that a metal ball with a
  `roughness` of 0.5 under a dark panorama with a sun a few degrees across has no
  pixel much brighter than the mean of those round it.
- A side of the cube a panorama is made into has 1024 texels at most, so one
  over 4096 wide loses detail, shown or mirrored. A test should assert that
  lines a texel wide in a panorama of 8192 are told apart where it is shown.
- A panorama given pixels every frame, one that moves, is filtered whole
  every frame. Whether it need be is for the caller to know.
- What was made of a panorama stays on the device while scenes have no
  environment, until its texture is forgotten or another panorama is named.

### Defects of the renderer

These are in Bevy 0.20.1, are worked around here under a comment that begins
`workaround:`, and are to be mended there or in a fork of it. Once one is, what
is named with it goes, and the test should pass without it.

- `ltc_integrate_quad` in `pbr_lighting.wesl` normalises a direction of no
  length where a surface is seen exactly head on, which is the whole of a sheet
  that faces a camera with no perspective, and the light of a rectangle is
  then no number. Any direction along the surface would serve there.
  `seen_aside` in `world/finish.wesl` turns the direction it is seen from
  aside by a hair; the tests are those in `tests/lights.rs` that look at a
  rectangle's light with no perspective.
- An `EnvironmentMapLight` and a `GeneratedEnvironmentMapLight` have one
  `intensity`, by which `compute_radiances` in `environment_map.wesl` multiplies
  what is scattered and what is mirrored together. `surroundings` in
  `world/lit.wesl` weighs the two after it, by numbers that `weighed` in
  `world/surroundings.rs` hands over as the colour of the renderer's
  `AmbientLight`, which no shader here adds; the test is
  `what_a_surface_scatters_of_the_surroundings_and_what_it_mirrors_are_weighed_apart`
  in `tests/surroundings.rs`.
- `rect_light` in `pbr_lighting.wesl` has every surface mirror all of a
  rectangle that is seen along it, one that mirrors nothing too, where the
  other lights fall away with it. `given` in `world/rectangle.wesl` is told how
  much of it a surface mirrors; the test is
  `a_surface_that_mirrors_nothing_is_black_under_a_rectangle_seen_along_it` in
  `tests/surfaces.rs`.
- `ltc_integrate_quad` in `pbr_lighting.wesl` keeps the corners of a rectangle
  that are above a surface in arrays it writes to at a place told only as it
  runs, which a graphics device keeps in memory. `filled` in
  `world/rectangle.wesl` stands in for it, for a sheen too, goes round the sides by
  the renderer's `ltc_integrate_edge` and keeps none; the tests are those in
  `tests/lights.rs` that look at a rectangle's light, and
  `a_wide_rectangle_shines_on_a_sheen_as_the_pieces_it_is_cut_into_do` in
  `tests/sheen.rs`.
- `specular_anisotropy` in `pbr_lighting.wesl` squares a roughness that has
  been squared already. glTF squares it once. The root taken in
  `world/lit.wesl` for the lamps and the suns goes; the tests are
  `a_shine_hardly_drawn_out_is_the_round_one` and
  `a_shine_hardly_drawn_out_mirrors_the_surroundings_and_a_rectangle_as_none_does`
  in `tests/surfaces.rs`.
- `prepare_world_normal` in `pbr_functions.wesl` turns the back of a double
  sided surface round only where its mesh does not say which way its texture
  runs, and what a normal map says is turned for the surface and not for its
  clear coat. `turned_round` in `world/finish.wesl` turns the rest; the test is
  `the_back_of_a_double_sided_surface_is_lit_as_its_front_is` in
  `tests/surfaces.rs`.
- The filter of a panorama (`environment_filter.wesl`) gathers what a matte
  surface scatters from 1024 directions taken by chance for each texel, at the
  sharpest level, which blotches a body. The pass in
  `exchange/scatter.rs` stands in for it; the test is
  `a_matte_body_is_lit_evenly_by_all_that_it_faces` in
  `tests/surroundings.rs`.
- The lists of bodies drawn by how far off they are note where one is only when
  its mesh or its material is new, and lose their order when one is.
  `world/turns.rs` tells them each frame; the tests are the first two in
  `tests/kept.rs`.
- `prepare_preprocess_bind_groups` in `gpu_preprocess.rs` keeps the groups of
  buffers it made for every map of a light's shadows, and never lets go of
  those of a light that is gone. `ForgetPlugin` in `world/lights.rs` drops
  them each frame; the test is
  `the_device_holds_no_more_after_hundreds_of_lights_that_came_and_went` in
  `tests/memory.rs`.
- The soft shadows of `shadow_sampling.wesl` are not as wide as the light is
  large, by constants of its own for a lamp and a spot, and are too few samples
  to be drawn once; a rectangle of light has no shadow map at all.
  `world/soft.wesl` calls the functions under the first with the width, the turns
  and the lean they lack, and stands in for the second. It is told how many samples a light has through its
  `shadow_depth_bias` (`shadows::nudge`), the one number of a light's shadows
  that is free. With a width in the scene's units, a sample count and a map for
  a rectangle in the renderer, both go; the tests are those in
  `tests/soft_shadows.rs`. Whether a scene has soft shadows at all is told to
  the shader by the view's `ShadowFilteringMethod` (`World::soften`), since
  `MeshPipelineKey`, by which the renderer tells the pipelines of a view apart,
  has no name for anything of a caller's.
- Each map of a sun begins at the part of the view it is for, and lays the
  bodies before that flat on its near side, so how far off they are is lost.
  `raise` in `world/shadows.rs` takes the maps of a sun with a size up to the
  highest body; the test is
  `a_light_with_a_size_casts_a_shadow_wider_far_from_its_caster_than_near_it`
  in `tests/soft_shadows.rs`.
