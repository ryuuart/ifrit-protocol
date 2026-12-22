"""Solids from outlines, and a mesh read from a file, each over the call that made it.

A star and a plate with a hole are paths pushed into solids, a vase is a
curve turned round an axis, and a crystal is read back from an ``.obj``
the sketch writes as it starts. Each is made once and turns slowly under
the look's three suns.

EDIT THESE FIRST
  PLATE, VASE — what is extruded and what is turned.
  CRYSTAL — the corners and the faces of what is written to the file.
"""

import math
import tempfile
from pathlib import Path

from sigil import kit, shapes, sketch, solids
from sigil.elements import Tree, image
from sigil.world import Mesh, World, facing, scene, shape

PALETTE = kit.PALETTE

# A plate is what lies between its two outlines.
PLATE = shapes.xywh(-0.85, -0.85, 1.7, 1.7, corner_radius=0.35)
PLATE.extend(shapes.circle(radius=0.42))

# A vase is drawn to the right of its axis, from the foot up to the lip.
VASE = shapes.curve([(0.36, 0.95), (0.5, 0.6), (0.66, 0.2), (0.48, -0.3), (0.22, -0.65), (0.36, -0.95)])

# A crystal: a tip, a belt of six corners and a longer tip below. An .obj counts its corners from 1.
BELT = [(0.62 * math.sin(turn), 0.25, 0.62 * math.cos(turn)) for turn in (math.tau * side / 6 for side in range(6))]
CRYSTAL = "\n".join([
    "v 0 1 0", *(f"v {x} {y} {z}" for x, y, z in BELT), "v 0 -1 0",
    *(f"f 1 {side + 2} {(side + 1) % 6 + 2}" for side in range(6)),
    *(f"f 8 {(side + 1) % 6 + 2} {side + 2}" for side in range(6)),
])


def crystal() -> Mesh:
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder, "crystal.obj")
        file.write_text(CRYSTAL)
        return solids.read(file, size=2)


@sketch(size=(1200, 520), capture_at=2.0)
class Solids:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=kit.SHEET)
        # Each solid is made once; a frame only turns it.
        self.shown = [
            (World(264, 300), shape(mesh, color=color, roughness=0.45, double_sided=label == "Vase"),
             label, code, caption)
            for label, code, caption, color, mesh in (
                ("Star", "extrude(star(), 0.4, bevel_size=0.05)", "A path pushed into a solid, its edges bevelled.",
                 PALETTE.warm, solids.extrude(shapes.star(), 0.4, bevel_size=0.05)),
                ("Plate", "extrude(PLATE, 0.4)", "An outline inside another is a hole.",
                 PALETTE.cool, solids.extrude(PLATE, 0.4)),
                ("Vase", "lathe(VASE)", "A curve turned round the axis it stands beside.",
                 PALETTE.rose, solids.lathe(VASE)),
                ("Crystal", 'read("crystal.obj", size=2)', "Points and faces from a file, made two units long.",
                 PALETTE.sky, crystal()),
            )
        ]

    def draw(self):
        turned = math.radians(-35 + 12 * self.context.clock.time)
        for world, body, *_ in self.shown:
            world.render(scene(body.placed(rotate=(math.radians(14), turned, 0)), kit.three_point(), facing(2.9),
                               ambient=40))
        self.tree.render(kit.stage(
            kit.comparison(
                kit.figure(kit.well(image(world), height=300), label=label, code=code, caption=caption)
                for world, _, label, code, caption in self.shown
            ),
            title="Solids", subtitle="Meshes made from paths, and one read from a file",
        ))
        return self.tree
