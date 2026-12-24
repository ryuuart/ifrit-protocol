"""One flat drawing worn by four sheets under the same light: as it is, raised, sunk, and raised in metal.

The drawing is a title and a star, painted once. What makes it stand out
is worked out from it on the graphics device: a map of heights, and in the
last sheet a map of where the surface is metal and one of how rough it is.
The three suns go slowly round, so the edges show which way they lean.

EDIT THESE FIRST
  draw_title() — the drawing the sheets wear.
  draw() — what each sheet is made of, over the words that say it.
"""

from dataclasses import replace
from math import sin

from sigil import Graphics, kit, shapes, sketch
from sigil.elements import Tree, image
from sigil.surface import amount, relief
from sigil.world import World, fit_camera, plane, scene, texture

WIDTH, HEIGHT = 480, 240
PAPER = "#6f6a5e"


def draw_title(graphics: Graphics) -> None:
    graphics.no_stroke()
    graphics.fill(kit.PALETTE.warm)
    graphics.path(shapes.star(radius=54, x=92, y=124))
    graphics.text("Relief", 172, 150, font_size=86, font_family=kit.SANS, font_weight=800)


@sketch(size=(1080, 760))
class Relief:
    def setup(self):
        title = Graphics(WIDTH, HEIGHT)
        draw_title(title)
        self.title = texture(title, density=2)
        # What is drawn is metal, and smoother than what it is drawn on. White in each drawing stands for 1.
        self.metal = dict(metallic=1, metallic_texture=amount(title),
                          roughness=1, roughness_texture=amount(title, outside=0.9, inside=0.4))
        self.worlds = [World(WIDTH, HEIGHT) for _ in range(4)]
        self.tree = Tree(*self.context.size, stylesheet=kit.STYLESHEET)

    def draw(self):
        title, metal = self.title, self.metal
        raised = relief(title, background=PAPER)
        sheets = [
            ("Flat", lambda: plane(4.8, 2.4, material=relief(title, background=PAPER, depth=0))),
            ("Raised", lambda: plane(4.8, 2.4, material=relief(title, background=PAPER))),
            ("Sunk", lambda: plane(4.8, 2.4, material=relief(title, background=PAPER, depth=-4))),
            ("Raised in metal", lambda: plane(4.8, 2.4, material=replace(raised, **metal))),
        ]
        light = kit.three_point(f"{-45 + 40 * sin(self.context.clock.time * 0.8)}deg")
        figures = []
        for world, (label, made) in zip(self.worlds, sheets):
            world.render(scene(made(), light, fit_camera(2.4)))
            figures.append(kit.figure(image(world, width="100%"), label=label, code=kit.source(made)))
        self.tree.render(kit.stage(kit.comparison(figures[:2]), kit.comparison(figures[2:]), title="Relief", subtitle=
                                   "One flat drawing, painted once, worn by four sheets under the same three suns."))
        return self.tree
