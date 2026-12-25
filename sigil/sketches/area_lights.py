"""Light that comes from more than a point: a rectangle, a ball, a sky and ground, and a whole room.

Four small scenes, each over the words that light it. A rectangle of
light is mirrored in a polished floor as a rectangle. Two lamps of the
same strength, one a point and one a ball, are told apart only by what a
polished ball mirrors. A sky and a ground light a pale form from above
and from below in two colours. And a painted panorama lights a scene from
every side, is mirrored in it, and is seen behind it.

EDIT THESE FIRST
  lit() — each scene's name, a line about it and the words that light it.
  room() — the panorama of the last scene.
"""

from math import radians

from sigil import kit, sketch
from sigil.elements import Tree, image
from sigil.page import Element, Page, div
from sigil.world import World, camera, cuboid, lumens, material, point_light, rect_light, scene, sphere, torus

PALETTE = kit.PALETTE
PANORAMA = (1024, 512)

FLOOR = cuboid(7, 0.1, 7, position=(0, -0.85, 0), key="floor", material=material("#101216", roughness=0.12))
PALE = material("#e9e6df", roughness=0.85)
POLISHED = material("#101216", roughness=0.08)
MIRROR = material("white", metallic=1, roughness=0.03)


def room() -> Element:
    """A sky over a warm ground with a low sun, seen all the way round."""
    width, height = PANORAMA
    return div(
        div(position="absolute", left=width * 0.62, top=height * 0.3, width=70, height=70, border_radius=35,
            background="#fff6dc"),
        position="relative", width=width, height=height,
        background=("linear-gradient(180deg, #1f4f8f 0%, #6ea3d8 34%, #f1d9b0 49%, "
                    "#6b4a33 51%, #3a2a20 100%)"),
    )


def lit() -> list:
    """Each scene with its name, a line about it, how high its camera stands, what is in it and what lights it.

    The words that light it are given the panorama and answer lights, or
    the keywords :func:`sigil.world.scene` takes.
    """
    return [
        ("A rectangle of light", "A soft box: it wraps round the ball, and the floor mirrors its shape.", 2.3,
         [FLOOR, sphere(0.75, material=PALE)],
         lambda room: rect_light((0, 1.6, -1.8), width=2.4, height=0.5,
                                 intensity=lumens(9000, 2.4, width=2.4, height=0.5))),
        ("A lamp with a radius", "A point and a ball of one strength: only what is mirrored differs.", 1.3,
         [FLOOR, sphere(0.75, material=POLISHED)],
         lambda room: [point_light((-1.5, 1.3, 2.2), intensity=lumens(6000, 3)),
                       point_light((1.5, 1.3, 2.2), intensity=lumens(6000, 3), radius=0.45)]),
        ("A sky and a ground", "Ambient light of two colours: one from above, one from below.", 1.3,
         [torus(0.55, 0.26, rotation=(radians(68), 0, radians(20)), material=PALE)],
         lambda room: dict(ambient_intensity=900, ambient_color=PALETTE.sky, ambient_ground_color=PALETTE.warm)),
        ("An environment", "A panorama lights the scene, is mirrored in it and is seen behind it.", 0.3,
         [sphere(0.55, position=(-0.62, 0, 0), material=MIRROR),
          sphere(0.55, position=(0.62, 0, 0), material=PALE)],
         lambda room: dict(environment=room, background=room)),
    ]


@sketch(size=(1200, 600), capture_at=2.0)
class AreaLights:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=kit.STYLESHEET)
        self.room = Page(*PANORAMA)
        self.room.render(room())
        self.shown = [(World(264, 300), height, things, light, label, kit.source(light), caption)
                      for label, caption, height, things, light in lit()]

    def draw(self):
        for world, height, things, light, *_ in self.shown:
            # The camera goes slowly round each scene.
            seen = kit.orbit_camera(self.context.clock.time, 4.4, height, period=40, azimuth="-12deg",
                                    target=(0, -0.2, 0), fov=radians(36))
            said = light(self.room)
            if isinstance(said, dict):
                world.render(scene(things, seen, **said))
            else:
                world.render(scene(things, said, seen, ambient_intensity=30))
        self.tree.render(kit.stage(
            kit.comparison(
                kit.figure(kit.well(image(world), height=300), label=label, code=code, caption=caption)
                for world, _, _, _, label, code, caption in self.shown
            ),
            title="Lights with a size", subtitle="A rectangle, a ball, a sky and ground, and a painted room",
        ))
        return self.tree
