"""Eight balls, each wearing one layer past the plain surface, over the call that made its material.

A plain surface has a colour, a roughness and a share of metal. Each ball
here adds one thing to that: a clear coat, a body light goes through, a
shine drawn out one way, the soft shine of fibres, a shine of its own
colour. All eight stand on one table in one studio, before a striped wall
that the clear ones show. The studio's panels light them and are what the
smooth ones mirror, and swing slowly from side to side.

EDIT THESE FIRST
  layers() — each ball's name, a line about it and the call that makes its material.
  PANELS — where each panel of light stands and how large and how strong it is.
  SWING, wall() — how far the studio turns to each side, and what is behind the balls.
"""

from dataclasses import replace
from math import atan, radians, sin

from sigil import kit, sketch
from sigil.elements import Tree, image
from sigil.kit import LIGHT_PANELS, LightPanel
from sigil.page import Element, Page, div
from sigil.world import World, camera, directional_light, material, plane, sphere

PALETTE = kit.PALETTE
WALL = (640, 480)
RADIUS = 0.8
SWING = 20
# The kit's panels with a larger key, and a low one behind at the left, which is light for the paper to let through. It comes
# out on the side that is away from the key, where the other balls are dark.
PANELS = {
    **LIGHT_PANELS,
    "Key": LightPanel("-40deg", "34deg", 6, 2.4, 3.2, "#fff9f1", 3300, shadows=True),
    "Back": LightPanel("-134deg", "4deg", 6, 2.4, 1.4, "#ffe0bd", 4400),
}


def wall() -> Element:
    """Stripes and one dark band across them, so that what a clear ball does to what is behind it can be read."""
    width, height = WALL
    return div(
        div(position="absolute", left=0, top=height * 0.79, width=width, height=height * 0.09,
            background=PALETTE.sky),
        position="relative", width=width, height=height,
        background=f"repeating-linear-gradient(90deg, {PALETTE.background} 0 20px, {PALETTE.rule} 20px 40px)",
    )


def far_off(turn: float) -> list:
    """The lamps of the panels, turned with them, as lights from far off, each as wide as its panel is seen.

    They are for brushed metal, which draws out the shine of such a light along its brushing, and not that of a
    rectangle.
    """
    turned = [replace(panel, azimuth=panel.azimuth + turn) for panel in PANELS.values()]
    return [directional_light(tuple(-part for part in panel.direction), color=panel.color, intensity=panel.illuminance,
                              angular_size=2 * atan(min(panel.width, panel.height) / 2 / panel.distance), shadows=panel.shadows)
            for panel in turned]


def layers() -> list:
    """Each layer with its name, a line about it and the call that makes the material its ball is of."""
    return [
        ("Clearcoat", "A clear layer with a shine of its own, over rough paint.",
         lambda: material("#1f5a63", roughness=0.7, clearcoat=1, clearcoat_roughness=0.03)),
        ("Transmission", "Glass: what is behind is seen through it, bent by its body.",
         lambda: material(roughness=0, transmission=1, thickness=0.3, ior=1.5)),
        ("Attenuation", "Light takes the body's colour as it goes through, and a rough surface blurs it.",
         lambda: material(roughness=0.3, transmission=1, thickness=1.2, attenuation_color="#e39a3c",
                          attenuation_distance=0.6)),
        ("Diffuse transmission", "Paper: the light on its back comes out at its front.",
         lambda: material("#ece4d2", roughness=0.9, diffuse_transmission=0.8)),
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
        self.wall = Page(*WALL)
        self.wall.render(wall())
        # It casts no shadow, so that the panels behind it reach the balls.
        self.behind = plane(6.4, 4.8, position=(0, 2.4 - RADIUS, -2.2), key="wall", cast_shadow=False,
                            material=material(color_texture=self.wall, roughness=1, specular=0))
        self.shown = [(World(264, 300), sphere(RADIUS, material=make()), label, kit.source(make), caption)
                      for label, caption, make in layers()]

    def draw(self):
        turn = radians(SWING) * sin(self.context.clock.time * radians(360) / 12)
        view = camera((0, 0.9, 6.2), (0, -0.02, 0), fov="23deg")
        for world, ball, *_ in self.shown:
            # A ball is made with its poles along z, and stands here with them up.
            world.render(kit.studio(ball.replace(rotation=(radians(-90), 0, 0)), self.behind, view,
                                    panels=PANELS, reach=1, turn=turn, floor=-RADIUS,
                                    lamps=far_off(turn) if ball.material.anisotropy else True))
        figures = [kit.figure(kit.well(image(world), height=300), label=label, code=code, caption=caption)
                   for world, _, label, code, caption in self.shown]
        self.tree.render(kit.stage(
            kit.comparison(figures[:4]), kit.comparison(figures[4:]),
            title="Surface layers", subtitle="What a material can be made of past a colour, a roughness and metal",
        ))
        return self.tree
