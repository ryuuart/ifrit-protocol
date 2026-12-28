# Worlds: `sigil.world`

A scene is values: a camera, lights and objects. That is of a sketch that is a
class; in one that is a function they are things that exist, which [*A scene in a
sketch that is a function*](scenes.md) tells of, with the same words. Units are the scene's
own, x right, y up, z toward the viewer; angles are radians. A
`sigil.world.World` is the maker that shows one: the sketch makes it in
`setup`, hands it a scene with `world.render(scene)` in `draw`, and shows
it like any other maker. It keeps its renderer and what it last
rasterised, so it is held, not made anew each frame.

```python
from sigil.world import World, directional_light, fit_camera, material, plane, scene, sphere

    def setup(self):
        self.page = Page(640, 360)
        self.world = World(640, 360)

    def draw(self):
        self.page.render(...)
        self.world.render(scene(
            plane(6.4, 3.6, rotation=(0, 0.4, 0), material=material(color_texture=self.page, roughness=0.6)),
            sphere(0.5, position=(2.2, -1.2, 1.0), material=material("#dd8844", metallic=0.9, roughness=0.2)),
            directional_light((-0.4, -0.6, -1.0), intensity=6000),
            fit_camera(4.4),
        ))
        return self.world
```

- shapes: `plane`, `cuboid`, `sphere`, `cylinder`, `torus`, `curved_plane` (a
  plane rolled about a vertical axis), `heightfield` (a plane pushed toward
  the viewer by a function), `lathe` (a profile turned about y,
  as `sigil.solids.lathe` turns it, which needs NumPy),
  `parametric` (a surface through a function of two parameters),
  `polyhedron`, `dodecahedron`, and `model` over any `sigil.world.Mesh`;
  a mesh of triangles keeps its points as it was given them and is read
  into the renderer once, so a large one made once and shown every frame
  costs nothing for its size
- rounded edges: `cuboid(1, 1, 1, radius=0.07)` turns its edges and corners over,
  which is what catches the light along them, and is as large as a sharp one. A
  radius is no more than half of the least side, however much is asked for. The
  mesh is made once, and again only where a size or the radius follows a signal
  that changes
- placement, on every shape: `position`, `rotation` (three turns about x,
  y, z or a quaternion from `sigil.world.quaternion`), `scale`, `key`, which is
  any value a dict can hold as a key;
  `replace` answers a copy of an object with any of the four stated anew;
  `sigil.world.group` moves several objects as one body
- its part in the shadows, on every shape, on a group and on `instances`:
  `cast_shadow=False` has it cast none and `receive_shadow=False` has none fall on it.
  What a group says is so for each in it that says nothing
- one body many times: `sigil.world.instances(body, position, rotation=,
  scale=, color=)`, where the arrays are a row a place, as
  `graphics.instances` takes them, `position` and `scale` with a z and
  `rotation` three turns or a quaternion. It is one object, moved whole by
  `replace` and `group`, and the renderer draws its bodies together. A
  `color` for each stands in place of the material's
- what it is made of, on every shape: `material=` takes a material and
  nothing else, and a shape given none is white, half rough and no metal.
  `sigil.world.material` makes one from a colour and whichever of these it
  is told by name: `color_texture`, `emissive`, `emissive_strength`,
  `emissive_texture`, `metallic`, `roughness`, `roughness_texture`, `metallic_texture`,
  `relief`, `relief_depth`, `relief_shoulder`, `normal_texture`, `unlit`,
  `double_sided`, `alpha_mode`, `alpha_cutoff`, and the layers below:
  `clearcoat`, `clearcoat_roughness`, `clearcoat_texture`,
  `clearcoat_roughness_texture`, `clearcoat_normal_texture`, `transmission`,
  `transmission_texture`, `diffuse_transmission`,
  `thickness`, `ior`, `attenuation_distance`, `attenuation_color`,
  `dispersion`, `anisotropy`, `anisotropy_rotation`, `anisotropy_texture`,
  `sheen_color`, `sheen_roughness`, `sheen_color_texture`, `iridescence`,
  `iridescence_ior`, `iridescence_thickness`, `iridescence_texture`,
  `iridescence_thickness_texture`, `specular`, `specular_color`
- lights: `directional_light`, whose `intensity` is in lux and of which a
  scene has ten at most, and `point_light`, `spot_light`,
  `rect_light` and `disk_light`, whose `intensity` is in lumens;
  `shadows=True` casts, as soft as the light is large. The light of a point, a
  spot, a rectangle or a disc falls off with the square of the distance
  and has no end, unless a `range=` brings it to nothing that far off;
  `range=math.inf` is no end too. `sigil.world.lumens(illuminance,
  distance)` is the intensity that delivers so many lux so far away, so
  `point_light((0, 3, 2), intensity=lumens(5000, 3.6))` lights what is there
  as a directional light of 5000 lux does. A spot's light is whole out to its
  `inner_cone_angle` and gone at its `outer_cone_angle`, half the width of
  each cone, in radians or as `"22deg"`: an inner one of 0 is soft from the
  middle on, one as wide as the outer a hard edge, and one not stated four
  fifths of the outer. An amount of light under 0 or that is no number, a
  place that is not three finite numbers and a colour that is none are refused
  where the light is made
- cameras: `camera(position, target, fov="40deg")`, or `orthographic=height`;
  `sigil.world.fit_camera(height)` stands where that many units fill the frame.
  What is nearer than `near` is not seen. With a perspective nothing past
  `far` is cut off, and lights and shadows reach as deep as the scene does; an
  orthographic camera shows nothing past `far`. A `near` and a `far` with no
  depth between them are refused, and so is a `fov` that is not more than 0
  and less than 180deg. It is the angle from the bottom of the frame to its top,
  in radians or as text, as each angle of a scene is: a light's, an
  `anisotropy_rotation`, the `rotation` of an environment, the angle of a
  `curved_plane` and the turns given to `quaternion`. Only the three turns of a
  body's `rotation` are numbers alone, and `rotation=quaternion("90deg", 0, 0)` says
  one in degrees
- the scene: `background` (a colour, the scene's `environment`, or none,
  which leaves the frame see-through for what a composition puts under it),
  `ambient_intensity`, `ambient_color`, `ambient_ground_color`,
  `environment`, `exposure`, `bloom`, `tonemap`, `samples`.
  `exposure` is how many times brighter the light in the scene is seen, 1
  unless said. It sets the unit lights are stated in: at 998 a light that
  delivers 1 shows a white matte surface facing it at 1 part in pi of
  white, so `directional_light(intensity=2)` lights a scene, and
  `ambient_intensity` and `emissive_strength` are stated as many times less. A `background` that
  is a colour and what is `unlit` keep their colours, but with a `bloom`, when
  the whole frame goes through the `tonemap`.
  `tonemap` is the curve that brings light brighter than white into range:
  `"tony"`, `"aces"`, `"agx"`, `"neutral"`, `"reinhard"`,
  `"reinhard-luminance"`, or `"none"`, which cuts it off.
  `samples` is in how many places each pixel is looked at, 1, 4 or 16, which is
  how smooth the edge of a body is. There is no need to say it: it is 16 where
  the scene is drawn at fewer than two pixels a unit and 4 on a denser display,
  and is settled anew in every frame, so a window taken to another display
  changes with it. At 16 each surface is lit four times a pixel, and the frame
  takes four times the graphics memory, so one of more than 4096 by 2048
  pixels, a poster, is drawn at 4 as well: `samples=16` has it smoother where
  there is the memory for it. A scene that is slow to draw takes `samples=4`, and one that is to show its pixels
  `samples=1`; in a component both may be assigned, `stage.samples = 4`, or
  follow a signal

**A material is a value.** Several shapes may be of one, and a variant of
it is made as one of any dataclass is, by `dataclasses.replace`:

```python
from dataclasses import replace

from sigil.world import World, cuboid, directional_light, fit_camera, material, scene, sphere

steel = material("#8d949c", metallic=1, roughness=0.35)
polished = replace(steel, roughness=0.08)

world = World(640, 360)
world.render(scene(
    cuboid(1.2, 1.2, 1.2, position=(-1, 0, 0), rotation=(0.3, 0.6, 0), material=steel),
    sphere(0.7, position=(1, 0, 0), material=polished),
    directional_light(), fit_camera(2.6),
))
```

What the variant is given is read and checked as `material()` does it, and
the rest stays as it was. The type of one is `sigil.world.Material`, for a
function of a sketch's own that answers a material.

**A texture is where the rest of a sketch comes in.** `color_texture=` takes
a maker (a graphics, a page, another world), painted at its own size
whenever the world is, an `Image`, or `sigil.world.texture(source,
density=...)`; a bare picture is `texture(picture, width, height)`.
`density` is pixels a unit on top of the frame's pixel ratio, for a surface
the camera comes close to. `World(width, height, scale=...)` renders at
`scale` pixels a unit on top of the pixel ratio of whatever shows it, for a
world shown as a small figure that should stay sharp.

**Alpha is read as `alpha_mode` says**, in glTF's words: `"opaque"`, which is
what a material is unless told, leaves it unread, `"blend"` shows what is
behind through it, mixed as a see-through mark on a page is, but with a
`bloom` as light, and `"mask"` cuts the surface away where it is less than
`alpha_cutoff`, 0.5 unless given.

**A material's maps are drawings too.** `roughness_texture` and
`metallic_texture` are drawings in which white is fully rough, or fully
metal. `relief` is a drawing of heights: white is raised `relief_depth`
units of the drawing above black, with sharp edges rounded over
`relief_shoulder`, and the surface is lit as raised. The `roughness` or
the `metallic` beside a drawing is what its white stands for. One that is
left out goes by the drawing: it is 1 where there is one, and what it is on
a plain surface where there is none. That holds of a variant,
`replace(made, metallic_texture=drawing)`, and of an assignment to a
material that is kept: `steel.metallic_texture = drawing` has it be metal
where the drawing is white in the next picture, `None` takes that away
again, and a signal of a drawing or `None` does both. A number that was
said stays what it was said to be. Painting one drawing
under several looks, once in its colours and once for each map, makes
lettering that is raised out of painted iron and worn to the metal
(`sketches/borges_well.py`).

**A surface can have layers past its colour, its roughness and its metal.**
They are glTF's material extensions under glTF's names, and each does
nothing until it is given. The amounts and the roughnesses run from 0 to 1,
and one that does not is refused, as the surface's own `roughness` and
`metallic` are.

```python
from math import radians

from sigil.world import World, fit_camera, lathe, lumens, material, plane, rect_light, scene, sphere

lacquer = material("#b0243a", roughness=0.7, clearcoat=1, clearcoat_roughness=0.03)
glass = material(roughness=0, transmission=1, thickness=0.4, ior=1.5,
                 attenuation_color="#7fd0c0", attenuation_distance=0.8)
paper = material("#e8dcc4", roughness=0.9, diffuse_transmission=0.8)
brushed = material("#c9ccd1", metallic=1, roughness=0.35, anisotropy=0.8, anisotropy_rotation="90deg")
velvet = material("#34122c", roughness=0.9, sheen_color="#f2a6d8", sheen_roughness=0.4)
glaze = material("#15171b", roughness=0.25, specular=0.8, specular_color="#ffcf8a", ior=1.9)

world = World(640, 160)
world.render(scene(
    sphere(0.4, position=(-2.5, 0, 0), material=lacquer),
    sphere(0.4, position=(-1.5, 0, 0), material=glass),
    plane(0.8, 0.8, position=(-0.5, 0, 0), material=paper),
    sphere(0.4, position=(0.5, 0, 0), material=brushed).replace(rotation=(radians(-90), 0, 0)),
    lathe([(0.1, -0.4), (0.4, -0.1), (0.25, 0.4)], position=(1.5, 0, 0), material=velvet),
    sphere(0.4, position=(2.5, 0, 0), material=glaze),
    plane(7, 2, position=(0, 0, -1), material=material("#335577", unlit=True)),
    rect_light((0, 2, 3), width=3, height=1, intensity=lumens(5000, 3.6, width=3, height=1)),
    fit_camera(1.6),
))
picture = world.image()
```

- `clearcoat` is how much there is of a clear layer over the surface, with a
  shine of its own as rough as `clearcoat_roughness`: lacquer, a glaze.
- `transmission` lets light through as glass does: what is behind is seen
  through the surface, blurred by its `roughness`. `thickness` is how much of
  the body the light goes through, in the units of the mesh, so it grows with
  the object's `scale`; it bends what is seen by the `ior`. White light has
  become `attenuation_color` after `attenuation_distance` of the body, in the
  scene's units, so a body with no `thickness` colours nothing but by its own
  `color`. Only what is in the frame is seen through glass, and of more than
  four bodies of glass some are not seen through each other. What stands
  before a body of glass is left out of it where the scene has a `background`
  that covers; before one that is see-through, or not given, it may show in
  glass that bends or blurs.
- `dispersion` has a body with a `thickness` bend blue further than red, so
  that an edge seen through it is fringed with colour, as in a prism. It is
  glTF's measure, 20 over the Abbe number of the glass: window glass is 0.3 and
  heavy flint 0.8, and a sketch that is to show it asks for several.
- `diffuse_transmission` lets the light on the back of a surface out at its
  front in the surface's own colour, with nothing seen through it: paper, a
  leaf.
- `anisotropy` draws the shine out along one direction, as brushing does: the
  way the texture runs across the surface, turned anticlockwise by
  `anisotropy_rotation`, in radians or as `"45deg"`. The texture of a
  `sphere` runs round the point that faces the viewer, since its poles lie
  along z, so from the front its shine stays round. Turn the ball until its
  poles stand up, as above, or make it with `lathe`, whose texture runs round
  y.
- `sheen_color` is the soft shine of fibres seen along the surface, as on
  velvet, black being none, and `sheen_roughness` how widely it spreads from
  the edge, 1 unless given, where glTF has 0.
- `iridescence` is how much there is of a film over the surface about as thick
  as a wave of light is long: soap, oil on water, heated steel, a beetle's
  wing. What it mirrors has a colour that turns with how thick it is,
  `iridescence_thickness` in nanometres, 400 unless given, and with the angle
  it is seen at. `iridescence_ior` is the film's own index of refraction, 1.3
  unless given. It shows in what a surface mirrors, so over a dark or a metal
  one with something bright around it.
- `specular`, `specular_color` and `ior` are how strongly and in what colour
  a surface that is not metal mirrors what it faces head on: 1, white and 1.5
  unless given, 1.5 being glass and most plastics and 1.33 water.

`sketches/surface_layers.py` shows each on a thing, beside the same thing without it.

**A layer takes a drawing as a colour or a roughness does.** The words are
glTF's, each beside the number or the colour it goes with, and a drawing is
whatever another map is: a graphics, a page, an image, a composition. White
is the whole of the number beside it, which is 1, or white, where it is left
out, as beside a `metallic_texture`:

- `clearcoat_texture` is where the coat is, and `clearcoat_roughness_texture`
  how rough it is
- `clearcoat_normal_texture` is a normal map of the coat alone: the cracks of
  a glaze over a body that is smooth. Without one a coat lies smooth over a
  surface with a `relief`
- `transmission_texture` is where a surface is seen through
- `anisotropy_texture` says at every point which way the shine is drawn out,
  in red and green, and how far, in blue. `sigil.surface.brushed` makes one
  that follows what is drawn
- `sheen_color_texture` is the sheen's colour, black where there is none
- `iridescence_texture` is where a film is, and
  `iridescence_thickness_texture` how thick it is: a drawing made with
  `sigil.surface.amount(drawing, outside=0.3)` runs from three tenths of
  `iridescence_thickness` to the whole of it. Where it is black, and with an
  `iridescence_thickness` of 0, there is no film

A layer is there once its amount is given, or any one of its drawings:
`material(clearcoat_normal_texture=ripples)` is coated all over, as
`material(iridescence_thickness_texture=film)` has a film all over. An amount
that was given stands, so `clearcoat=0` beside a drawing is no coat. A number
that says how a layer is brings none by itself: `clearcoat_roughness` waits for
a coat, `iridescence_ior` and `iridescence_thickness` for a film,
`sheen_roughness` for a sheen, `anisotropy_rotation` for an `anisotropy`,
`thickness` for a `transmission`, and `dispersion` for both of those last two.

```python
from sigil import Graphics
from sigil.surface import amount, brushed, height, normal
from sigil.world import material

mark = Graphics(320, 320)
mark.no_fill()
mark.stroke("white")
mark.stroke_width(48)
mark.circle(160, 160, 100)

# Lacquer in a ring, its coat rippled, on a board that has none.
varnished = material("#8c1d2f", roughness=0.8, clearcoat_texture=amount(mark), clearcoat_roughness=0.05,
                     clearcoat_normal_texture=normal(height(mark, shoulder=12), depth=3))
# A ring brushed round itself, on metal that is not brushed.
turned = material("#c9ccd1", metallic=1, roughness=0.35, anisotropy=0.9, anisotropy_texture=brushed(mark, shoulder=24))
```

Several finishes over one page are one material: the page painted once in
its colours, and once for each thing that differs from finish to finish. A
drawing covers the whole surface at whatever size it was drawn. In a function
sketch any of them may be a signal or a `computed` of a drawing, and takes
hold in the next picture, as does what is painted anew into one a surface
wears. `sketches/surface_lobes.py` puts a record together a drawing at a time, and
brushes a house number along its own outline.

**A light can have a size, and its shadows are then soft.** `radius=` on a
`point_light` or a `spot_light` is the ball its light comes from: a smooth
surface mirrors it that large, though dimmer than a ball that sends out so much
light is, and a matte one is lit as it would be without. `angular_size=` on a
`directional_light` is how wide what gives it is, seen from the scene, in
radians or as `"0.5deg"`, which is the sun's. `rect_light(position, target, width=, height=)` is a
rectangle that lights from one face, a window or a soft box. Its width lies
level unless it faces straight up or down, and its `range` is counted from its
middle. It wraps round what it lights and is mirrored as a rectangle. It
lights nothing behind it. All of its lumens leave by that
face, so `lumens` is given its size as well, and answers the intensity that
delivers so many lux before its middle:

```python
from sigil.world import World, camera, cuboid, lumens, material, point_light, rect_light, scene, sphere, spot_light

world = World(320, 180)
world.render(scene(
    cuboid(7, 0.1, 7, position=(0, -0.85, 0), material=material("#101216", roughness=0.12)),
    sphere(0.75, material=material("#e9e6df", roughness=0.85)),
    rect_light((0, 1.6, -1.8), width=2.4, height=0.5, intensity=lumens(9000, 2.4, width=2.4, height=0.5)),
    point_light((-1.5, 1.3, 2.2), intensity=lumens(3000, 3), radius=0.3),
    spot_light((2, 3, 2), intensity=lumens(3000, 4), radius=0.2, shadows=True),
    camera((0, 1.2, 4.5)),
))
picture = world.image()
```

With `shadows=True` such a light casts a shadow that is sharp where a body
stands on what it shades and wider the further it falls, as one from a window
is; a light with no size casts one that is sharp all along. There is nothing to
set for a good one. For the rare scene that needs it, `shadow_samples=` is how
many places of the light are asked whether a point sees them, 128 unless it says
otherwise and at most 256; for a lamp, a spot and a sun it is rounded up to a
multiple of eight. More take the grain out of a very wide shadow and cost more.
`shadow_normal_bias=` is how many texels of the shadow map a surface is lifted
off itself, a half unless it says otherwise and 1.8 for a light with no size:
fewer let a shadow begin nearer to its caster, too few have surfaces shade
themselves. A bulb modelled inside a light's own `radius` does not stand in its way, and a shade
round it keeps the light in however close it comes, so long as it stands
outside that `radius`.

What stands in the way is found from what the middle of the light sees, and
what is hidden from there by something else is not known. So where one body
shades what another shades too, a little light comes through that should not: a
body standing in another's shadow loses some of its own, and the ground between
the two, or under a crowd of small ones, is grey with a fine pattern in it where
it should be dark. A smaller `radius=` or a smaller rectangle makes it less, and
`shadow_samples=` does not. Some light from all round, an `ambient_intensity` or
an `environment`, makes it hard to see.

```python
from math import radians

from sigil.world import World, camera, cuboid, lumens, material, plane, rect_light, scene

window = rect_light((-2, 4, 1.5), width=1.5, height=1.5, intensity=lumens(4000, 4.7, width=1.5, height=1.5), shadows=True)
world = World(320, 180)
world.render(scene(
    window,
    cuboid(0.3, 1.8, 0.3, position=(0, 0.9, 0), material=material("#b0303a")),
    plane(9, 9, rotation=(radians(-90), 0, 0), material=material("#e9e6df", roughness=1)),
    camera((0, 2.4, 4.4), (0, 0.6, 0)),
))
picture = world.image()
```

The shadow is found in every frame by the renderer, for each point the light
falls on, from where the bodies are in that frame. Nothing of it is Python: a
component that made a light has run once, and assigning `window.width = 3` in a
frame, or giving it a signal, is all that a softer shadow takes. A scene may
have as many lights that cast shadows as the graphics device has shadow maps
for, hundreds on most, and one with more is refused by that number. A light that
is hidden takes none and is not counted.

That many are for lights with no size. A soft shadow is worked out for every
point its light falls on, from dozens of places of the light, so each such
light costs a good part of a frame, more in a scene that fills the window and on
a denser display. A page that is to keep its pace has one or a few of them, as a
studio has one key light, and gives the others no size or no shadows. Where it is
still slow, `samples=4` on the scene is the first thing to try, for each pixel is
then lit once and not four times, and fewer `shadow_samples=` on the light the
second.

A scene has at most ten directional lights, with shadows or without, for each
of them reaches everything there is and the renderer works through a list of
that length for every point it lights. One with more is refused in the picture
that would show them; hidden ones are not counted, so a scene may hold twenty and
show a few by turns. No soft shadow needs several: `angular_size=` on one gives
it, and light from all round is an `environment`. The other lights reach as far
as their `range`, and there may be any number of them.

**What surrounds a scene lights it too.** `ambient_intensity` is light from
every side, in candela per square metre: 80 of white unless given. With an
`ambient_ground_color` it is of two colours, `ambient_color` from straight
above and the ground's from straight below, and a surface is lit by each as far as it
faces it:

```python
from sigil.world import World, fit_camera, material, scene, sphere

world = World(180, 180)
world.render(scene(sphere(0.8, material=material(roughness=0.9)), fit_camera(2.0),
                   ambient_intensity=900, ambient_color="#88b4ff", ambient_ground_color="#7a4a2a"))
picture = world.image()
```

`environment=` is the surroundings as a drawing: a panorama that lights every
surface and is what a smooth one mirrors. It takes whatever `color_texture=`
does, or `sigil.world.environment(drawing, intensity=, rotation=, diffuse=, specular=)`:

```python
from sigil import Gradient, Graphics
from sigil.world import World, environment, fit_camera, material, scene, sphere

room = Graphics(1024, 512)
room.no_stroke()
room.fill(Gradient.linear(0, 0, 0, 512, [("#1f4f8f", 0), ("#f1d9b0", 0.49), ("#6b4a33", 0.51), ("#3a2a20", 1)]))
room.rect(0, 0, 1024, 512)
room.fill("white")
room.rect(620, 60, 160, 110)

around = environment(room, intensity=1200, rotation="30deg")
world = World(320, 180)
world.render(scene(
    sphere(0.6, position=(-0.8, 0, 0), material=material(metallic=1, roughness=0.05)),
    sphere(0.6, position=(0.8, 0, 0), material=material(roughness=0.9)),
    fit_camera(2.0),
    environment=around, background=around,
))
picture = world.image()
```

The panorama is everything round a point on one sheet twice as wide as it is
high, and any other shape is refused with the size to draw. Its middle is what
is seen looking along -z, as `fit_camera` does, and its top is straight above;
`rotation` turns it about y, anticlockwise seen from above. `intensity` is
what its white stands for, in candela per square metre, 1000 unless given,
which at an `exposure` of 1 is about where a white matte surface under a
white panorama shows as white. Nothing in it is brighter than white: a sun
painted in it lights no more than a white wall and casts no shadows, so give
the scene a light as well.

`diffuse` and `specular` turn what a surface scatters of the panorama and what
it mirrors apart, each as many times what it would be, so 1 unless given:
`environment(room, diffuse=0.15, specular=2)` leaves matte bodies to the scene's
lamps and has metal shine with the room. `intensity` is of both, and a clear
coat and a sheen go by `specular`. A plain white surface mirrors a little of
what is round it too, so it is wholly black with `diffuse=0` only where its
`material` has `specular=0`. Rough metal is the other way round. The light
that goes from one ridge of it to the next before it leaves comes from all
round, and goes by `diffuse`: with `specular=0` a smooth metal is black and a
rough one is not, and a `diffuse` over 1 brightens a rough one. A metal of any
roughness is black with both at 0. The panorama seen as the `background` is as bright
whatever the two are. In a function sketch each of the four numbers may be a
signal or a computed: `environment(room, specular=shine)` takes hold in the
next picture, runs no function again and filters nothing anew, except that
another drawing is another panorama.

An environment takes the place of the ambient light, so one given beside
`ambient_intensity`, `ambient_color` or `ambient_ground_color` is refused.
Given as the `background` too, the same panorama is seen where no object is, through the
`exposure` and the `tonemap` as its reflections are. A panorama given as the
`background` alone is refused, and so is one that is not the scene's
`environment`: two compositions that look alike are two panoramas, so make
one and hand it to both. A camera with no perspective looks one way everywhere, and
sees a panorama as one flat colour.

`disk_light(position, target, radius=)` is the same light from one face of a
disc: a surface mirrors it round, and `lumens(5000, 4, radius=1)` is its
intensity.

`sketches/soft_boxes.py` shows each kind of light over the same things, and
`sketches/environment_maps.py` whole places put round a set.

An object keeps its identity from frame to frame by `key`, or by its
place among the objects.

**A world is drawn on the frame's device, and so is what it wears.** A
drawing a world wears is rasterised there and read by the world as a
texture, so it may show whatever a drawing may: a composition, a shader,
another world. A drawing that is the same as the frame before is not
rasterised again, and the world keeps the texture it has; a world with
the same scene, wearing what has not changed, is not rendered again. The
maps of
relief and of roughness and metal are compositions over the drawings
they are made from, made on the device with the rest. `world.image()` is
the world on its own, read back as an image.

A world needs a graphics device.

## Known limits

- `sigil.world.instances` takes a list where it reads one word for all of its places, and a row
  of numbers for one a place where there are as many places. `visible=[True, False]`, and
  `[False, False]` too, shows every one of them, and `scale=(0.3, 1, 0.3)` of three places
  makes each evenly larger or smaller, where the same of two or of four is refused. The one was meant to
  be refused by name and the other never to go by how many places there are. A test should
  assert that a list for `visible` raises, and that a row of three for a `scale` is taken in one
  way at any count. Until then leave out the places that are not to be seen, and give a `scale`
  as a row a place.
- The `shadows` of a light and the `cast_shadow` and `receive_shadow` of a body take any value for yes or no, so
  `spot_light(shadows=[ball])`, which asks for the shadow of one body, has every body cast one and says nothing. It was meant to be
  refused. A test should assert that a list raises a `TypeError` that names the word and says that it is for all alike. Until then
  give each `True` or `False`.
- `sigil.world.parametric` calls its function a little outside of 0 and 1, by a ten thousandth at each edge, to find the way the
  surface faces there, so `math.sqrt(u)` raises Python's own error for a number below 0, and `u ** 1.4` one about a complex number.
  It was meant to keep to 0 and 1, as it says. A test should assert that no `u` and no `v` that the function is given lies
  outside of them. Until then write `max(0, u)`.
- A camera takes some of what no camera can be: an `orthographic` of 0, below 0, that is no finite number or that is `True`, an
  `orthographic` and a `fov` together, of which the first is used, and a `target` that is its own `position`, which shows nothing. Each
  was meant to be refused where the camera is made, as a `fov` of 0 is. A test should assert that each raises a `ValueError` or a
  `TypeError` that names the word. Until then give one of the two, a height above 0, and a target away from the camera.
- A material with two images, a `color_texture` and a `roughness_texture`, has them joined to one picture at the pixel ratio of the frame, where
  one alone is worn as it is. So nothing is gained at a ratio of 2 for four times the room, and at 8 a wall of 2304 by 602 is refused, as
  a texture of 18432 by 4816. They were meant to be joined at their own size. A test should assert that a world whose plane
  wears two images of that size gives an image at a `pixel_ratio` of 8, as it does with one. Until then wear each as a `texture` with
  a `width`, a `height` and a `density` that keep it small enough.
- In a world a relief is lit, not displaced: it turns the light that falls on
  a surface, moves no edge of the body and casts no shadow. This and finer
  limits of surfaces, glass and lights are told in `crates/sigil-world`.
