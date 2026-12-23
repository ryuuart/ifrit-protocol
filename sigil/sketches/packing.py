"""Circles grown until they touch, inside a wall that is a shape.

Drop a small circle where nothing is, grow every circle a step at a time,
and stop each one the moment it would touch a neighbour or the wall. The
wall is a path, so a rectangle and a star are the same loop with another
path handed in.

A circle's centre never moves, so how far it stands from the wall is the
largest it may ever be. That is measured once, at its birth, and only the
neighbours are checked as it grows.

EDIT THESE FIRST
  BIRTHS — how many places a step tries for a new circle.
  RATE — how many steps of growth a second.
  The two walls in setup().
"""

from dataclasses import dataclass
from math import dist, hypot, inf
from random import Random

from sigil import Path, kit, shapes, sketch
from sigil.elements import Tree, rule
from sigil.motion import clamp

WIDTH, HEIGHT = 560, 400  # each panel's size, in units
INSET = 12  # how far the walls stand in from the panel
BIRTHS = 3
RATE = 30
GAP = 1.5  # the air between two circles, and between a circle and the wall
PIGMENTS = [(0.90, 0.83, 0.68), (0.80, 0.42, 0.30), (0.36, 0.58, 0.62), (0.62, 0.66, 0.42), (0.56, 0.44, 0.62)]

SHEET = [
    kit.PLAIN_SHEET,
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4),
    rule(".comparison", gap=40),
    rule(".well", height=HEIGHT, fill="rgb(10 11 15)"),
]


@dataclass
class Circle:
    centre: tuple[float, float]
    room: float  # the largest radius the wall allows
    pigment: tuple[float, float, float]
    radius: float = 1
    growing: bool = True


class Packing:
    """One wall and what grew in it."""

    def __init__(self, wall: Path, seed: int):
        self.wall = wall
        self.circles: list[Circle] = []
        self.chance = Random(seed)

    def clearance(self, x, y):
        """How far a place stands inside the wall, and 0 where it is outside."""
        inside, nearest = False, inf
        corners = self.wall.points()
        for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
            across, down = x1 - x0, y1 - y0
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / down * across:
                inside = not inside
            along = clamp(((x - x0) * across + (y - y0) * down) / (across**2 + down**2), 0, 1)
            nearest = min(nearest, hypot(x - x0 - along * across, y - y0 - along * down))
        return nearest if inside else 0

    def touches(self, centre, radius, itself=None):
        return any(dist(centre, other.centre) < radius + other.radius + GAP
                   for other in self.circles if other is not itself)

    def step(self):
        left, top, right, bottom = self.wall.bounds()
        for _ in range(BIRTHS):
            centre = self.chance.uniform(left, right), self.chance.uniform(top, bottom)
            room = self.clearance(*centre) - GAP
            if room > 2 and not self.touches(centre, 1):
                self.circles.append(Circle(centre, room, self.chance.choice(PIGMENTS)))
        for circle in self.circles:
            if circle.growing:
                larger = circle.radius + 1
                circle.growing = larger <= circle.room and not self.touches(circle.centre, larger, circle)
                if circle.growing:
                    circle.radius = larger

    def draw(self, graphics):
        graphics.no_fill()
        graphics.stroke((1, 1, 1, 120 / 255))
        graphics.path(self.wall)
        graphics.no_stroke()
        for circle in self.circles:
            graphics.fill(circle.pigment)
            graphics.circle(*circle.centre, 2 * circle.radius - 1)  # half a unit of the ground all round it


@sketch(size=(1240, 640), capture_at=5.0, step=1 / RATE)
class PackingSheet:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET)
        self.boxed = Packing(shapes.xywh(INSET, INSET, WIDTH - 2 * INSET, HEIGHT - 2 * INSET), seed=1)
        self.starred = Packing(
            shapes.star(5, inner=0.48, x=WIDTH / 2, y=HEIGHT / 2, radius=HEIGHT / 2 - INSET), seed=2)

    def update(self):
        self.boxed.step()
        self.starred.step()

    def draw(self):
        self.tree.render(kit.stage(
            kit.comparison(
                kit.figure(kit.well(self.boxed.draw), label="A RECTANGLE WALL",
                           code="shapes.xywh(x, y, width, height)",
                           caption="Corners fill last, with the smallest circles, because two walls crowd them."),
                kit.figure(kit.well(self.starred.draw), label="A SILHOUETTE WALL", code="shapes.star(5, inner=0.48)",
                           caption="The same loop with another outline handed in; the points of the star pack down to "
                                   "dust."),
            ),
            title="Packing",
            subtitle="Circles grow a step at a time until they touch a neighbour or the wall",
            footer="The wall is a sigil.Path: a circle is born inside its corners, and the nearest side says how far "
                   "it may grow.",
            ruled=True,
        ))
        return self.tree
