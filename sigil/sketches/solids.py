"""Solids from outlines, and a mesh read from a file, each under what it was made from and the call that made it.

A star and a plate with a hole are paths pushed into solids, a vase is a
curve turned round an axis, and a crystal is read back from an ``.obj``
the sketch writes as it starts. Each is made once and turns slowly over
one ground, in the look's light.

EDIT THESE FIRST
  PLATE, VASE — what is extruded and what is turned.
  CRYSTAL — the corners and the faces of what is written to the file.
"""

import math
import tempfile
from pathlib import Path

from sigil import Graphics, kit, shapes, sketch
from sigil.elements import Tree, image
from sigil.shapes import star
from sigil.solids import extrude, lathe, read
from sigil.world import World, camera, material, model

INK, RED, GREY = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.cool

# A plate is what lies between its two outlines: the inner one runs the other way round.
PLATE = shapes.xywh(-0.85, -0.85, 1.7, 1.7, corner_radius=0.35)
PLATE.extend(shapes.circle(radius=0.42).reversed())

# A vase is drawn to the right of its axis, from the foot up to the lip.
VASE = shapes.curve([(0.36, 0.95), (0.5, 0.6), (0.66, 0.2), (0.48, -0.3), (0.22, -0.65), (0.36, -0.95)])

# A crystal: a tip, a belt of six corners and a longer tip below. An .obj counts its corners from 1.
BELT = [(0.62 * math.sin(turn), 0.25, 0.62 * math.cos(turn)) for turn in (math.tau * side / 6 for side in range(6))]
CRYSTAL = "\n".join([
    "v 0 1 0", *(f"v {x} {y} {z}" for x, y, z in BELT), "v 0 -1 0",
    *(f"f 1 {side + 2} {(side + 1) % 6 + 2}" for side in range(6)),
    *(f"f 8 {(side + 1) % 6 + 2} {side + 2}" for side in range(6)),
])


def crystal_lines(pen: Graphics):
    """The crystal as the file has it, from the front: every corner, and a line to each it shares a face with."""
    for (x, y, _), (next_x, next_y, _) in zip(BELT, BELT[1:] + BELT[:1]):
        pen.line(x, -y, next_x, -next_y)
        pen.line(0, -1, x, -y)
        pen.line(0, 1, x, -y)


def vase_lines(pen: Graphics):
    pen.path(VASE)
    pen.stroke(GREY)
    pen.line(0, -1.1, 0, 1.1)


def solids(folder: str):
    """Each solid with its name, a line about it, what it is made of, what it is drawn from and the call that makes it."""
    crystal = Path(folder, "crystal.obj")
    crystal.write_text(CRYSTAL)
    return [
        ("Star", "A path pushed into a solid, its edges bevelled.", dict(color=RED, roughness=0.5),
         lambda pen: pen.path(star()), lambda: extrude(star(), 0.4, bevel_size=0.05)),
        ("Plate", "An outline that runs the other way round is a hole.", dict(color=INK, roughness=0.35),
         lambda pen: pen.path(PLATE), lambda: extrude(PLATE, 0.4)),
        ("Vase", "A curve turned round the axis it stands beside.", dict(color="#f4f2ed", roughness=0.8, double_sided=True),
         vase_lines, lambda: lathe(VASE)),
        ("Crystal", "Points and faces from a file, made two units long.", dict(color="#8d8778", roughness=0.3),
         crystal_lines, lambda: read(crystal, size=2)),
    ]


def drawn_from(lines):
    """The lines a solid was made from, two units of them to the height of the well."""
    def draw(pen: Graphics):
        pen.translate(pen.width / 2, pen.height / 2)
        pen.scale(pen.height / 2.5)
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(0.025)
        lines(pen)

    return kit.well(draw, height=190)


@sketch(size=(1200, 890), capture_at=2.0)
class Solids:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=kit.STYLESHEET)
        # The picture is drawn at twice the size it is shown at, so its edges are fine on any screen.
        self.world = World(1670, 808)
        # Each solid is made once; a frame only turns it.
        with tempfile.TemporaryDirectory() as folder:
            made = [(make(), *rest, make) for *rest, make in solids(folder)]
        self.bodies = [model(mesh, material=material(**stuff), position=(2.35 * (index - 1.5), 0, 0))
                       for index, (mesh, _, _, stuff, *_) in enumerate(made)]
        self.figures = [
            kit.figure(drawn_from(lines), index=index + 1, label=label, code=kit.source(make), caption=caption)
            for index, (_, label, caption, _, lines, make) in enumerate(made)]
        # A mesh describes itself: "mesh of 242 points in 196 triangles", and a name for what it holds.
        self.counts = [(label, *mesh.describe().split()[2:6:3]) for mesh, label, *_ in made]

    def draw(self):
        turned = -35 + 12 * self.context.clock.time
        turning = (math.radians(14), math.radians(turned), 0)
        self.world.render(kit.studio(
            *(body.replace(rotation=turning) for body in self.bodies),
            camera((0, 4.2, 14), (0.15, -0.35, 0), fov=0.31), reach=4.6, floor=-1.12))
        self.tree.render(kit.stage(
            kit.columns(
                kit.section("Over one ground", image(self.world, height=404),
                            note="The look's light: a soft key, a window behind, a pale room round it.", code="kit.studio(*solids, camera)"),
                kit.section("The turn", kit.numeral(f"{turned:.0f}°", caption="round the upright, twelve degrees a second"),
                            kit.table(self.counts, heads=("in the mesh", "points", "triangles")),
                            kit.figure(kit.dial(math.radians(90 - turned), width=72, height=72),
                                       caption="From above: the way their fronts face, you at the foot."), gap=16),
                spans=(9, 3)),
            kit.section("What each is made from", kit.comparison(self.figures), note="In red, the lines its call was given."),
            title="Solids", subtitle="Three meshes made from paths and one read from a file, each made once. Only the turn is new "
                                     "in a frame.",
        ))
        return self.tree
