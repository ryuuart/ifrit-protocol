"""Eight balls, each wearing one layer past the plain surface, over the call that made its material.

A plain surface has a colour, a roughness and a share of metal. Each ball
here adds one thing to that: a clear coat, a body light goes through, a
shine drawn out one way, the soft shine of fibres, a shine of its own
colour. All eight stand on one table in one studio, whose panels light them
and are what the smooth ones mirror, and swing slowly from side to side.

What is behind a ball is drawn only where light goes through it: stripes for
the two of glass to bend and to blur, and for the one of paper a sprig inside
it, whose shadow the light from behind lays on its front. Three are lit
otherwise. The key is weak on the paper, which would hide what comes through
it. Brushed metal has a lamp shaped like a ball in the place of each panel,
since the shine of a rectangle is not drawn out by brushing, and what is round
it is dimmed there, so that it is dark between the shines.

EDIT THESE FIRST
  layers() — each ball's name, a line about it and the call that makes its material.
  PANELS — where each panel of light stands and how large and how strong it is.
  SWING — how far the studio turns to each side.
  stripes(), sprig() — what the glass shows, and what stands inside the paper.
"""

from dataclasses import replace
from math import radians, sin

from sigil import kit, shapes, sketch
from sigil.elements import Tree, image
from sigil.kit import LIGHT_PANELS, LightPanel
from sigil.page import Element, Page, div
from sigil.solids import extrude
from sigil.world import Group, World, camera, cuboid, cylinder, group, lumens, material, model, plane, point_light, sphere

PALETTE = kit.PALETTE
WALL = (640, 480)
RADIUS = 0.8
SWING = 20
# The kit's panels with a key as large as a window, and a low one behind, for the paper to let through.
PANELS = {
    **LIGHT_PANELS,
    "Key": LightPanel("-42deg", "30deg", 4.5, 2.6, 4.4, "#fff9f1", 3300, shadows=True),
    "Back": LightPanel("-172deg", "6deg", 6, 0.8, 0.8, "#ffe0bd", 4400),
}
# The same for the paper: less of the key, and shadows from behind.
BEHIND = {**PANELS, "Key": replace(PANELS["Key"], illuminance=900), "Back": replace(PANELS["Back"], shadows=True)}


def stripes(band: bool) -> Element:
    """Upright stripes, and one dark band across them, so that what a clear ball does to what is behind it can be read."""
    width, height = WALL
    return div(
        div(position="absolute", left=0, top=height * 0.79, width=width, height=height * 0.09,
            background=PALETTE.sky) if band else None,
        position="relative", width=width, height=height,
        background=f"repeating-linear-gradient(90deg, {PALETTE.background} 0 20px, {PALETTE.rule} 20px 40px)",
    )


def sprig() -> Group:
    """A stem with seven leaves on a foot, to stand inside the ball of paper."""
    dark = material(PALETTE.foreground, roughness=1)
    leaf = extrude(shapes.ellipse(radius_x=0.075, radius_y=0.19), 0.01)
    leaves = [(0, 0.48, 0), *((side * 0.15, y, side) for y in (-0.27, 0.03, 0.28) for side in (-1, 1))]
    return group(
        cylinder(0.48, 0.01, position=(0, -0.63, 0), material=dark),
        cuboid(0.025, 1.1, 0.01, position=(0, -0.07, 0), material=dark),
        *(model(leaf, position=(x, y, 0), rotation=(0, 0, radians(-55 * side)), material=dark) for x, y, side in leaves),
    )


def brushed_light(turn: float) -> dict:
    """The two halves of the studio for brushed metal: a lamp the shape of a ball in the place of each panel, and dim surroundings.

    A lamp is as strong at the ball as its panel is, about as large, and
    comes as near to its end at the wall, so that the table and the wall
    are lit as they are beside the other balls.
    """
    lamps = []
    for panel in PANELS.values():
        toward, end = replace(panel, azimuth=panel.azimuth + turn).direction, 1.75
        lamps.append(point_light(
            tuple(panel.distance * part for part in toward), color=panel.color, range=end * panel.distance,
            intensity=lumens(panel.illuminance, panel.distance) / (1 - end ** -4) ** 2,
            radius=min(panel.width, panel.height) / 2, shadows=panel.shadows))
    return {"lamps": lamps, "environment": kit.studio_surroundings(PANELS, turn=turn, specular=0.25)}


def layers() -> list:
    """Each layer with its name, a line about it and the call that makes the material its ball is of."""
    return [
        ("Clearcoat", "A clear layer with a shine of its own, over rough paint.",
         lambda: material("#1f5a63", roughness=0.7, clearcoat=1, clearcoat_roughness=0.03)),
        ("Transmission", "A thin globe of glass: what is behind is seen through it, a little bent.",
         lambda: material(roughness=0, transmission=1, thickness=0.3, ior=1.5)),
        ("Attenuation", "Light takes the body's colour as it goes through, and a rough surface blurs it.",
         lambda: material(roughness=0.3, transmission=1, thickness=1.2, attenuation_color="#e39a3c",
                          attenuation_distance=0.6)),
        ("Diffuse transmission", "Paper: the light on its back comes out at its front, but for the shadow of the sprig inside.",
         lambda: material("#ece4d2", roughness=0.9, diffuse_transmission=0.8)),
        ("Anisotropy", "Brushed metal: the shine is drawn out one way, across the scratches.",
         lambda: material("#c9ccd1", metallic=1, roughness=0.4, anisotropy=0.9)),
        ("Anisotropy, turned", "The same metal brushed the other way.",
         lambda: material("#c9ccd1", metallic=1, roughness=0.4, anisotropy=0.9, anisotropy_rotation="90deg")),
        ("Sheen", "Velvet: a soft shine where the surface turns away.",
         lambda: material("#34122c", roughness=0.9, sheen_color="#f2a6d8", sheen_roughness=0.4)),
        ("Specular", "What a surface that is not metal mirrors has a colour of its own.",
         lambda: material("#15171b", roughness=0.25, specular_color=PALETTE.warm, ior=1.9)),
    ]


@sketch(size=(1200, 1040), capture_at=2.0)
class SurfaceLayers:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=kit.STYLESHEET)
        self.drawn = {label: Page(*WALL) for label in ("Transmission", "Attenuation")}
        for label, page in self.drawn.items():
            page.render(stripes(band=label == "Transmission"))
        self.shown = [(World(264, 300), self.specimen(label, make()), label, kit.source(make), caption)
                      for label, caption, make in layers()]

    def specimen(self, label, made):
        """A ball of a material, what is behind it and what is inside it."""
        paper = made.diffuse_transmission > 0
        behind = (material(color_texture=self.drawn[label], roughness=1, specular=0) if label in self.drawn
                  else material(PALETTE.sky if paper else PALETTE.rule, roughness=1, specular=0))
        return [
            # It is made with its poles along z, and stands here with them up. The one of paper casts no shadow, for
            # it would lie on its own front: the light goes in at its back, and what is inside is all that stops it.
            sphere(RADIUS, material=made, key="ball", cast_shadow=not paper).replace(rotation=(radians(-90), 0, 0)),
            # The wall casts none, so that the panels behind it reach the balls.
            plane(6.4, 4.8, position=(0, 2.4 - RADIUS, -2.2), key="wall", cast_shadow=False, material=behind),
            sprig() if paper else None,
        ]

    def draw(self):
        turn = radians(SWING) * sin(self.context.clock.time * radians(360) / 12)
        view = camera((0, 0.9, 6.2), (0, -0.02, 0), fov="23deg")
        for world, specimen, *_ in self.shown:
            made = specimen[0].material
            world.render(kit.studio(*specimen, view, panels=BEHIND if made.diffuse_transmission else PANELS,
                                    reach=1, turn=turn, floor=-RADIUS, **(brushed_light(turn) if made.anisotropy else {})))
        figures = [kit.figure(kit.well(image(world), height=300), label=label, code=code, caption=caption)
                   for world, _, label, code, caption in self.shown]
        self.tree.render(kit.stage(
            kit.comparison(figures[:4]), kit.comparison(figures[4:]),
            title="Surface layers", subtitle="What a material can be made of past a colour, a roughness and metal",
        ))
        return self.tree
