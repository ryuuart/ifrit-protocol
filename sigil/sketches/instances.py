"""One shape drawn at many places in one call: ten thousand marks on a page, three thousand bodies in a world.

Both calls take a shape and arrays with a row for each place: where it is,
how it is turned, how large it is and its colour. Neither loops in Python.

EDIT THESE FIRST
  MARK — the shape every place of the field is drawn with.
  COLUMNS, ROWS — how many marks the field has.
  BODY, BODIES — what the cloud is made of, and how many of it.
"""

import math

import numpy as np

from sigil import Path, color, kit, sketch
from sigil.elements import Tree, image
from sigil.world import World, camera, cuboid, group, instances, material, scene

PALETTE = kit.PALETTE
WIDTH, HEIGHT = 550, 430  # each panel's size, in units

MARK = Path.rect(-2.4, -0.5, 4.8, 1)
COLUMNS, ROWS = 100, 100
BODY = cuboid(0.07, 0.07, 0.07, material=material(roughness=0.6))
BODIES = 3000

SHADES = np.array([color.rgba(shade) for shade in (PALETTE.cool, PALETTE.sky, PALETTE.rose, PALETTE.warm)])


def shaded(amount: np.ndarray) -> np.ndarray:
    """A colour of the palette for each amount from 0 to 1."""
    return SHADES[(amount * len(SHADES)).astype(int).clip(0, len(SHADES) - 1)]


@sketch(size=(1200, 700), capture_at=2.0)
class Instances:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=kit.STYLESHEET)
        across, down = np.meshgrid((np.arange(COLUMNS) + 0.5) / COLUMNS, (np.arange(ROWS) + 0.5) / ROWS)
        self.places = np.column_stack([across.ravel() * WIDTH, down.ravel() * HEIGHT])

        # Bodies spread evenly over a ball: a spiral from pole to pole, at depths chance draws.
        chance = np.random.default_rng(4)
        height = np.linspace(-1, 1, BODIES)
        around = np.arange(BODIES) * math.pi * (3 - math.sqrt(5))
        out = np.sqrt(1 - height**2)
        depth = chance.uniform(0.3, 1, BODIES) ** (1 / 3)
        directions = np.column_stack([out * np.cos(around), height, out * np.sin(around)])
        # The cloud is made once; a frame only turns it.
        self.cloud = instances(BODY, 1.7 * depth[:, None] * directions,
                               rotation=chance.uniform(0, math.tau, (BODIES, 3)),
                               scale=chance.uniform(0.5, 1.5, BODIES), color=shaded((height + 1) / 2))
        self.world = World(WIDTH, HEIGHT)

    def field(self, graphics):
        """Each mark lies across the way to a point that circles the middle, larger the nearer it is."""
        time = self.context.clock.time
        middle = np.array([WIDTH / 2 + 90 * math.cos(time), HEIGHT / 2 + 90 * math.sin(time)])
        x, y = (self.places - middle).T
        near = np.exp(-(x * x + y * y) / 170**2)
        graphics.no_stroke()
        graphics.instances(MARK, self.places, rotate=np.arctan2(y, x) + math.pi / 2, scale=0.5 + near,
                           fill=shaded(near))

    def draw(self):
        self.world.render(scene(group(self.cloud, rotation=(0.3, self.context.clock.time * 0.4, 0)), kit.three_point(),
                                camera((0, 0, 5.4), fov=math.radians(42))))
        self.tree.render(kit.stage(
            kit.comparison(
                kit.figure(kit.well(self.field, height=HEIGHT), label="On a page",
                           code="graphics.instances(MARK, places, rotate=, scale=, fill=)",
                           caption=f"{len(self.places):,} marks as one operation of the picture."),
                kit.figure(kit.well(image(self.world), height=HEIGHT), label="In a world",
                           code="world.instances(BODY, places, rotation=, scale=, color=)",
                           caption=f"{BODIES:,} bodies as one object of the scene."),
            ),
            title="One shape at many places",
            subtitle="A shape and arrays, with a row for each place",
            footer="graphics.instances and sigil.world.instances",
        ))
        return self.tree
