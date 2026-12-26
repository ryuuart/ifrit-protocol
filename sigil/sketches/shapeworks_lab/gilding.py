"""Water gilding on an outline: red clay, squares of leaf, a stone that rubs them smooth, and a punch that grains them.

A gilder lays leaf over wet clay in squares that lap, and as it lies it is
crumpled and torn. A burnishing stone rubs it flat, stroke beside stroke. Then
the ground is grained: a blunt punch is tapped all over it, and every tap leaves
a small hollow mirror, which shows a lamp from wherever it is seen. So a grained
ground glitters, and the rim that is only rubbed shows the room.
"""

from math import cos, radians, sin, sqrt
from random import Random

import numpy as np

from sigil import Gradient, Graphics, Path, fills, paths, solids
from sigil.surface import normal
from sigil.world import Material, Mesh, material, texture

LEAF, STONE = 80, 26            # how wide a square of leaf is, and a stroke of the stone
CLAY, GOLD = "#7d2f1c", (255, 205, 112)
HOLLOW = 2.0                    # how many units the lightest height stands over the darkest


def square_of_leaf(x: float, y: float, chance: Random) -> Path:
    """One square of leaf: its edges a little ragged, and some torn inward from one side to a point."""
    corners, torn, points = [(0, 0), (1, 0), (1, 1), (0, 1)], chance.randrange(4), []
    for side, ((ax, ay), (bx, by)) in enumerate(zip(corners, corners[1:] + corners[:1])):
        ahead, inward = (bx - ax, by - ay), (ay - by, bx - ax)
        for step in range(10):
            points.append((x + LEAF * (ax + ahead[0] * step / 10) + chance.uniform(-0.7, 0.7),
                           y + LEAF * (ay + ahead[1] * step / 10) + chance.uniform(-0.7, 0.7)))
            if side == torn and step == 5 and chance.random() < 0.5:
                deep, at = chance.uniform(6, 20), points[-1]
                points += [(at[0] + inward[0] * deep, at[1] + inward[1] * deep),
                           (at[0] + 3 * ahead[0], at[1] + 3 * ahead[1])]
    return Path.polygon(points)


class Gilding:
    """All the work on one outline: the leaves in the order they are laid, the strokes of the stone, and the taps."""

    def __init__(self, outline: Path, across: float, rim: float, grain: float = 1.5, seed: int = 5):
        """Works on a square ``across`` wide round the outline, and grains what lies further in than its ``rim``."""
        star, chance = outline.transformed((1, 0, 0, 1, across / 2, across / 2)), Random(seed)
        self.star, self.across, self.grain = star, across, grain
        self.leaves, self.gold = [], [0.0]      # each leaf, and how many square units are gold once it is laid
        covered, y = Path(), -14.0
        while y < across:
            x = -chance.uniform(10, 60)
            while x < across:
                square = square_of_leaf(x, y, chance)
                if paths.intersect(square, star).area() > 60:       # less than that is cut from what is left of another
                    self.leaves.append(square)
                    covered = paths.union(covered, square)
                    self.gold.append(paths.intersect(star, covered).area())
                x += LEAF - chance.uniform(2, 4)
            y += LEAF - chance.uniform(2, 4)

        # The stone goes over the whole in two half strokes a row, there and back.
        lean, middle, self.strokes = radians(-24), across / 2, []
        for row in range(round(1.3 * across / STONE)):
            for half in (0, 1) if row % 2 else (1, 0):
                stroke = Path.rounded_rect((half - 1) * (across - STONE), row * STONE - 0.65 * across, across, STONE + 5,
                                           STONE / 2)
                stroke = stroke.transformed((cos(lean), sin(lean), -sin(lean), cos(lean), middle, middle))
                if paths.intersect(stroke, star).area() > 60:
                    self.strokes.append(stroke)

        # A hand spaces its taps evenly and never quite: rows half a step apart, each tap a little off its place.
        rows, columns = np.mgrid[-across:across:grain * sqrt(3) / 2, -across:across:grain]
        columns = columns + (np.arange(len(columns)) % 2)[:, None] * grain / 2
        places = np.stack([columns, rows], -1).reshape(-1, 2) @ np.array([[cos(lean), sin(lean)], [-sin(lean), cos(lean)]])
        places += middle + np.random.default_rng(seed).normal(0, 0.18 * grain, places.shape)
        ground = paths.offset(star, -rim)
        self.taps = places[[ground.contains(x, y) for x, y in places]]
        self.weight = np.random.default_rng(seed).uniform(0.75, 1.15, len(self.taps))   # how hard each is struck

    def worn(self, leaves: int, strokes: int, taps: int) -> Material:
        """What the outline is made of once so many of each are done."""
        laid, rubbed = self.leaves[:leaves], self.strokes[:strokes]
        color, metal, rough, height = (self.drawing(ground) for ground in (CLAY, "black", "#c0c0c0", "#808080"))
        for place, square in enumerate(laid):
            tone = 1 - 0.07 * (place * 0.618 % 1)       # no two leaves of a book are beaten to one thickness
            color.fill("rgb({:.0f} {:.0f} {:.0f})".format(*(tone * part for part in GOLD)))
            metal.fill("white")
            rough.fill("#5c5c5c")
            # As it falls it is crumpled: a fine grey noise, laid another way in every leaf.
            height.fill(fills.turbulence(("#202020", 0.2), ("#e0e0e0", 0.8), type="fractalNoise", num_octaves=3,
                                         base_frequency=(0.05, 0.12), angle=2.4 * place, seed=place))
            for pen in (color, metal, rough, height):
                pen.path(square)
        for stroke in rubbed:
            with rough.layer(blur=2, opacity=0.8):
                rough.fill("#242424")
                rough.path(stroke)
            with height.layer(blur=2, opacity=0.86):
                height.fill("#808080")
                height.path(stroke)
        if taps:
            dent = Graphics(4, 4)
            dent.no_stroke()
            reach = 0.56 * self.grain
            # A ball presses a hollow whose slope is steepest at its edge.
            dent.fill(Gradient.radial(0, 0, reach, [(f"rgb(0 0 0 / {0.26 * (1 - share * share):.3f})", share)
                                                    for share in np.linspace(0, 1, 7)]))
            dent.circle(0, 0, reach)
            height.instances(dent, self.taps[:taps], scale=self.weight[:taps])
        fine = [texture(drawing, density=4) for drawing in (color, metal, rough)]
        return material(color_texture=fine[0], metallic_texture=fine[1], roughness_texture=fine[2],
                        normal_texture=texture(normal(height, depth=HOLLOW), density=4))

    def finished(self) -> Material:
        return self.worn(len(self.leaves), len(self.strokes), len(self.taps))

    def drawing(self, ground: str) -> Graphics:
        pen = Graphics(self.across, self.across)
        pen.clear(ground)
        pen.no_stroke()
        return pen


def solid(outline: Path, depth: float, bevel: float, across: float) -> Mesh:
    """An outline pushed into a body that wears a square ``across`` wide laid flat over it, bevel and all, as leaf is."""
    # A texture of ``extrude`` covers the face alone and starts anew on the bevel, so each point is given its place here.
    positions, normals, _, indices = solids.extrude(outline, depth, bevel_size=bevel, bevel_thickness=0.8 * depth,
                                                    bevel_segments=6).measures
    return Mesh.triangles(positions, indices, normals, [(0.5 + x / across, 0.5 - y / across) for x, y, _ in positions])
