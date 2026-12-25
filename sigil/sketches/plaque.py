"""A page as the face of a body: a copper title raised on a stone plaque, lit in a scene.

The face is an ordinary page, laid out and typeset at its own size, and it
is painted three times under three looks: once in its colours, once as a
drawing of how high each part stands, once as a drawing of where it is
metal. The world wears all three on the front of a slab, so the lettering
is lit as raised copper, and wears one more drawing as the map of where
the face gives off light, so the rule under the title glows.

EDIT THESE FIRST
  face() — the page the plaque wears, and the looks it is painted under.
  PAGE, PLATE — the page's size in its own units and the slab's in the scene's.
  draw() — the lights and how the plaque arrives.
"""

import random
from math import pi, radians, sin

from sigil import Graphics, kit, motion, sketch
from sigil.page import Element, Page, canvas, column, div, text
from sigil.compositor import solid, stack
from sigil.world import World, camera, cuboid, directional_light, group, material, plane, scene, texture

WIDTH, HEIGHT = 960, 540
PAGE = (768, 384)
PLATE = (3.2, 1.6, 0.14)
GROUND, STONE, INK, COPPER = "#0f1216", "#d9d0b8", "#2b3a33", "#b16d46"

# What each part of the face is painted with under each look: the stone,
# the title, the rule and the caption. In a drawing of heights white is
# raised; in a drawing of metal white is metal.
LOOKS = {
    "colour": (STONE, COPPER, COPPER, INK),
    "height": ("#000000", "#ffffff", "#ffffff", "#000000"),
    "metal": ("#000000", "#ffffff", "#ffffff", "#000000"),
}


def grain(graphics: Graphics) -> None:
    """Flecks in the stone, the same ones every frame."""
    flecks = random.Random(4)
    graphics.no_stroke()
    for _ in range(900):
        graphics.fill((0.17, 0.2, 0.18, flecks.uniform(0.03, 0.12)))
        graphics.circle(flecks.uniform(0, graphics.width), flecks.uniform(0, graphics.height), flecks.uniform(0.5, 2))


def face(look: str) -> Element:
    stone, title, rule, caption = LOOKS[look]
    return div(
        canvas(grain, position="absolute", inset=0) if look == "colour" else None,
        column(
            text("PLAQUE", font_size=150, font_weight=700, letter_spacing=14, line_height=1, color=title),
            div(classes="rule", width=540, height=6, border_radius=3, background=rule),
            text("a page paints the face · the world lights it", font_size=26, color=caption),
            position="absolute", inset=0, gap=22, justify_content="center", align_items="center",
        ),
        position="relative", width=PAGE[0], height=PAGE[1], background=stone, font_family=kit.SANS,
    )


@sketch(size=(WIDTH, HEIGHT), capture_at=2.0)
class Plaque:
    def setup(self):
        # A page for each look, at the plaque's own size, beside the frame's.
        self.pages = {look: Page(*PAGE) for look in LOOKS}
        # Where the face gives off light: black everywhere but the rule.
        self.glow = Graphics(*PAGE)
        self.world = World(WIDTH, HEIGHT)

    def draw(self):
        time = self.context.clock.time
        for look, page in self.pages.items():
            page.render(face(look))
        painted = {look: texture(page, density=2) for look, page in self.pages.items()}
        self.glow.clear("#000000")
        self.glow.no_stroke()
        self.glow.fill(COPPER)
        self.glow.rect(*self.pages["colour"].bounds(".rule"), 3)

        breath = 0.5 + 0.5 * sin(time * 2 * pi / 3)
        swing = radians(-60 + 120 * (0.5 + 0.5 * sin(time * 2 * pi / 8)))
        arrival = motion.tween(time, radians(-90), 0.0, 1.6, easing="cubic-out")
        width, height, depth = PLATE
        plaque = group(
            cuboid(width, height, depth, key="slab", material=material(STONE, roughness=0.85)),
            plane(width, height, position=(0, 0, depth / 2 + 0.001), key="face", material=material(
                color_texture=painted["colour"],
                relief=painted["height"], relief_depth=5, relief_shoulder=5,
                metallic_texture=painted["metal"], roughness=0.7,
                emissive_texture=texture(self.glow, density=2), emissive_strength=4 + 5 * breath)),
            rotation=(radians(-12), arrival, 0), key="plaque",
        )
        self.world.render(scene(
            plaque,
            directional_light((sin(swing), -0.7, -0.5), intensity=7000 + 2500 * breath, shadows=True),
            directional_light((0.4, 0.1, -1.0), color="#9fb3c8", intensity=1800),
            camera((0, 1.5, 3.3), fov=radians(36)),
            ambient_intensity=120, bloom=0.2,
        ))
        return stack(solid(GROUND), self.world)
