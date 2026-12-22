"""One flat drawing worn by four sheets under one light: as it is, raised, sunk, and raised in metal.

The drawing is a title and a star, painted once. What makes it stand out
is worked out from it on the graphics device: a normal map, and in the
last sheet a map of where the surface is metal and one of how rough it is.
The key light goes slowly round, so the edges show which way they lean.

EDIT THESE FIRST
  draw_title() — the drawing the sheets wear.
  draw() — what each sheet is made of, over the words that say it.
"""

from math import radians, sin

from sigil import Graphics, kit, shapes, sketch
from sigil.elements import Tree, image
from sigil.surface import mask, relief
from sigil.world import World, facing, scene, sheet, texture

WIDTH, HEIGHT = 480, 240
PAPER = "#6f6a5e"


def draw_title(graphics: Graphics) -> None:
    graphics.no_stroke()
    graphics.fill(kit.PALETTE.warm)
    graphics.path(shapes.star(radius=54, x=92, y=124))
    graphics.text("Relief", 172, 150, size=86, family=kit.SANS, weight=800)


@sketch(size=(1080, 760))
class Relief:
    def setup(self):
        title = Graphics(WIDTH, HEIGHT)
        draw_title(title)
        self.title = texture(title, density=2)
        self.metal = dict(metallic_texture=mask(title), roughness_texture=mask(title, outside=0.9, inside=0.4))
        self.worlds = [World(WIDTH, HEIGHT) for _ in range(4)]
        self.tree = Tree(*self.context.size, sheet=kit.SHEET)

    def draw(self):
        raised = relief(self.title, ground=PAPER)
        sheets = [
            ("Flat", "relief(title, ground=PAPER, depth=0)",
             sheet(4.8, 2.4, material=relief(self.title, ground=PAPER, depth=0))),
            ("Raised", "relief(title, ground=PAPER)", sheet(4.8, 2.4, material=raised)),
            ("Sunk", "relief(title, ground=PAPER, depth=-4)",
             sheet(4.8, 2.4, material=relief(self.title, ground=PAPER, depth=-4))),
            ("Raised in metal", "material=relief(title, ground=PAPER), metallic_texture=mask(title), …",
             sheet(4.8, 2.4, material=raised, **self.metal)),
        ]
        light = kit.three_point(radians(-45 + 40 * sin(self.context.clock.time * 0.8)), radians(38))
        figures = []
        for world, (label, code, made) in zip(self.worlds, sheets):
            world.render(scene(made, light, facing(2.4)))
            figures.append(kit.figure(image(world, width="100%"), label=label, code=code))
        self.tree.render(kit.stage(kit.comparison(figures[:2]), kit.comparison(figures[2:]), title="Relief",
                                   subtitle="One flat drawing, painted once, worn by four sheets under one light."))
        return self.tree
