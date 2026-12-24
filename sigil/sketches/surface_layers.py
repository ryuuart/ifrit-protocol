"""Eight balls, each wearing one layer past the plain surface, over the call that made its material.

A plain surface has a colour, a roughness and a share of metal. Each ball
here adds one thing to that: a clear coat, a body light goes through, a
shine drawn out one way, the soft shine of fibres, a shine of its own
colour. All eight stand in one painted room, which lights them and is
what the smooth ones mirror, in front of a striped wall that the clear
ones show.

EDIT THESE FIRST
  layers() — each ball's name, a line about it and the call that makes its material.
  room(), wall() — the panorama the balls stand in, and what is behind them.
"""

from math import cos, radians, sin

from sigil import kit, sketch
from sigil.elements import Tree, image
from sigil.page import Element, Page, div
from sigil.world import World, environment, fit_camera, lumens, material, plane, point_light, rect_light, scene, sphere

PALETTE = kit.PALETTE
PANORAMA = (1024, 512)
WALL = (640, 480)


def room() -> Element:
    """A dim studio seen all the way round: a pale ceiling, a dark floor and three soft boxes behind the camera."""
    width, height = PANORAMA
    box = dict(position="absolute", background="#ffffff", border_radius=6)
    return div(
        # The edges of a panorama are what is behind a camera that looks along -z.
        div(left=0, top=120, width=150, height=110, **box),
        div(left=width - 210, top=70, width=120, height=190, **box),
        div(left=300, top=20, width=420, height=40, **box),
        position="relative", width=width, height=height,
        background="linear-gradient(180deg, #5d6470 0%, #2c3038 46%, #0d0e11 54%, #1a1c20 100%)",
    )


def wall() -> Element:
    """Stripes and one coloured band, so that what a clear ball does to what is behind it can be read."""
    width, height = WALL
    return div(
        div(position="absolute", left=0, top=height * 0.42, width=width, height=height * 0.16,
            background=PALETTE.sky),
        position="relative", width=width, height=height,
        background=f"repeating-linear-gradient(90deg, {PALETTE.cell} 0 20px, {PALETTE.rule} 20px 40px)",
    )


def layers() -> list:
    """Each layer with its name, a line about it and the call that makes the material its ball is of."""
    return [
        ("Clearcoat", "A clear layer with a shine of its own, over rough paint.",
         lambda: material(PALETTE.rose, roughness=0.7, clearcoat=1, clearcoat_roughness=0.03)),
        ("Transmission", "Glass: what is behind is seen through it, bent by its body.",
         lambda: material(roughness=0, transmission=1, thickness=0.3, ior=1.5)),
        ("Attenuation", "Light takes the body's colour as it goes through, and a rough surface blurs it.",
         lambda: material(roughness=0.3, transmission=1, thickness=1.2, attenuation_color=PALETTE.cool,
                          attenuation_distance=0.6)),
        ("Diffuse transmission", "Paper: the light on its back comes out at its front.",
         lambda: material(PALETTE.figure, roughness=0.9, diffuse_transmission=0.8)),
        ("Anisotropy", "Brushed metal: the shine is drawn out along the way the surface runs.",
         lambda: material("#c9ccd1", metallic=1, roughness=0.4, anisotropy=0.9)),
        ("Anisotropy, turned", "The same metal brushed the other way.",
         lambda: material("#c9ccd1", metallic=1, roughness=0.4, anisotropy=0.9, anisotropy_rotation="90deg")),
        ("Sheen", "Velvet: a soft shine where the surface turns away.",
         lambda: material("#34122c", roughness=0.9, sheen_color="#f2a6d8", sheen_roughness=0.4)),
        ("Specular", "How strongly, and in what colour, a surface that is not metal mirrors.",
         lambda: material("#15171b", roughness=0.25, specular_color=PALETTE.warm, ior=1.9)),
    ]


@sketch(size=(1200, 1040), capture_at=2.0)
class SurfaceLayers:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=kit.STYLESHEET)
        # The room and the wall are pages, painted once and worn by every world.
        self.room, self.wall = Page(*PANORAMA), Page(*WALL)
        self.room.render(room())
        self.wall.render(wall())
        self.around = environment(self.room, intensity=1600)
        self.behind = plane(6.4, 4.8, position=(0, 0, -2.2), key="wall",
                            material=material(color_texture=self.wall, unlit=True))
        self.shown = [(World(264, 300), sphere(0.8, material=make()), label, kit.source(make), caption)
                      for label, caption, make in layers()]

    def draw(self):
        # The soft box swings from one side of the camera to the other and back.
        swing = radians(35) * sin(self.context.clock.time * radians(360) / 12)
        box = (3.4 * sin(swing - radians(30)), 2.2, 3.4 * cos(swing - radians(30)))
        lights = [
            rect_light(box, width=1.6, height=1.0, intensity=lumens(7000, 3.9, width=1.6, height=1.0)),
            # A lamp behind and above, which the paper lets through and the velvet catches at its edge.
            point_light((0.6, 1.4, -1.6), color=PALETTE.warm, intensity=lumens(12000, 2.2), radius=0.1),
        ]
        for world, ball, *_ in self.shown:
            # A ball is made with its poles along z, and stands here with them up.
            world.render(scene(ball.replace(rotation=(radians(-90), 0, 0)), self.behind, lights, fit_camera(2.5),
                               environment=self.around))
        figures = [kit.figure(kit.well(image(world), height=300), label=label, code=code, caption=caption)
                   for world, _, label, code, caption in self.shown]
        self.tree.render(kit.stage(
            kit.comparison(figures[:4]), kit.comparison(figures[4:]),
            title="Surface layers", subtitle="What a material can be made of past a colour, a roughness and metal",
        ))
        return self.tree
