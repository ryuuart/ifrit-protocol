"""Curves through points in space: a tube with bodies set along it, a ribbon of type, and the curve's own line.

One closed curve is drawn three ways. Plates stand along the first by its
frames, the second carries a line of type that hangs upright all the way
round, and over the third the curve is drawn in the picture as the camera
sees it, with the points it was made through.

EDIT THESE FIRST
  POINTS — what the curve goes through.
  WORDS — what the ribbon says.
"""

import math

from sigil import Graphics, curves, kit, sketch
from sigil.elements import Tree, canvas, image
from sigil.world import World, camera, cuboid, material, model, scene, sphere

PALETTE = kit.PALETTE
WIDTH, HEIGHT = 360, 330
POINTS = [(-1.7, 0.4, 0), (-0.9, -0.5, 1.2), (0.7, 0.6, 1.1), (1.7, 0.1, 0), (0.9, 0.5, -1.2), (-0.8, -0.3, -1.2)]
WORDS = "A line of type rides the curve   ·   "

LOOP = curves.curve(POINTS, closed=True)
HUNG = curves.curve(POINTS, closed=True, upright=True)
EYE = camera((0, 2.1, 4.6), (0, 0, 0), fov=math.radians(42))


def tape() -> Graphics:
    """The words twice over, on a drawing as long for its height as the ribbon that wears it."""
    drawn = Graphics(64 * HUNG.length() / 0.42, 64)
    drawn.clear(PALETTE.warm)
    drawn.fill(PALETTE.background)
    for start in (0, drawn.width / 2):
        drawn.text(WORDS, start + 12, 46, font_size=40, font_family=kit.SANS)
    return drawn


def seen(graphics):
    """The whole curve in the picture, drawn over the world that shows half of it."""
    graphics.no_fill()
    graphics.stroke(PALETTE.warm)
    graphics.stroke_width(1.5)
    graphics.path(curves.project(LOOP, EYE, WIDTH, HEIGHT))


def lit(*things):
    return scene(*things, kit.three_point(), EYE, ambient_intensity=60)


@sketch(size=(1200, 560), capture_at=2.0)
class CurvesInSpace:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=kit.STYLESHEET)
        self.plates, self.type, self.line = (World(WIDTH, HEIGHT, scale=2) for _ in range(3))
        cool, rose = material(PALETTE.cool, roughness=0.4), material(PALETTE.rose)
        self.tube = model(curves.tube(LOOP, 0.05), material=cool)
        half = model(curves.tube(LOOP, 0.05, end="50%"), material=cool)
        band = model(curves.ribbon(HUNG, 0.42),
                     material=material(color_texture=tape(), roughness=0.6, double_sided=True))
        self.type.render(lit(band))
        self.line.render(lit(half, [sphere(0.09, position=point, material=rose) for point in POINTS]))

    def draw(self):
        travelled = 0.2 * self.context.clock.time
        self.plates.render(lit(self.tube, [
            cuboid(0.05, 0.42, 0.26, position=place.position, rotation=place.rotation, material=material(PALETTE.warm))
            for place in curves.along(LOOP, 24, start=travelled, end=travelled + LOOP.length())
        ]))
        self.tree.render(kit.stage(
            kit.comparison(
                kit.figure(kit.well(image(self.plates), height=HEIGHT), label="Set along it",
                           code="along(LOOP, 24)", caption="Each plate stands by a frame of the curve."),
                kit.figure(kit.well(image(self.type), height=HEIGHT), label="A ribbon, upright",
                           code="ribbon(HUNG, 0.42)", caption="It hangs from the curve's up all the way round."),
                kit.figure(kit.well(image(self.line), canvas(seen, position="absolute", inset=0), position="relative", height=HEIGHT),
                           label="As the camera sees it",
                           code="project(LOOP, EYE, ...)", caption="Half a tube, and the whole line over it."),
            ),
            title="Curves in space", subtitle="One closed curve through six points",
        ))
        return self.tree
