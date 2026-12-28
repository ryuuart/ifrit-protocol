"""A stone in the layout that a modelling program writes out: painted at its points, with a column of its own, and with another way up."""

import numpy as np

from sigil import kit, solids
from sigil.elements import Element, box, text
from sigil.world import camera

from mesh_codecs import writers
from mesh_codecs.dyed import dyed
from mesh_codecs.noise import between, wandering
from mesh_codecs.pictures import UPRIGHT, picture, plain
from mesh_codecs.readers import read_points
from mesh_codecs.relief import FINE, FOOT, LEFT, heights
from mesh_codecs.shelf import Shelf, counted, weighed
from mesh_codecs.stone import nearest_break, pieces, whole
from mesh_codecs.weather import stain

HIGH = 400
#: The colours of a conservator's map, as they stand at the points.
MAP = {"the old surface": "#d8cbb2", "crust": "#7a6148", "the break": "#c8102e", "mortar of an old repair": "#2f7f8f"}
DEEPEST = 60.0                          # millimetres under the first surface at which the last picture is fully red


def channels(color: str) -> list[int]:
    """A colour of six digits as three bytes."""
    return [int(color[at:at + 2], 16) for at in (1, 3, 5)]


def exported(shelf: Shelf):
    """The foot of the stone, written here as Blender's exporter lays out a .ply: y away and z up, colours as bytes, and the painter's own column last."""
    made = pieces()["foot"]
    deep = 1000 * np.maximum(-whole().outside(made.points), 0)
    lost = deep > 1.6                                       # what lies under the first surface was laid bare by the break
    across, up = heights().shape
    column, row = ((made.points[:, place] - start) / FINE for place, start in ((0, LEFT), (1, FOOT)))
    dirt = between(stain(heights(), nearest_break()), (LEFT, FOOT), FINE, made.points[:, 0], made.points[:, 1])
    old, crust, bare, mortar = map(channels, MAP.values())
    patches = wandering(*made.points[lost].T, size=0.045, seed=71)
    painted = np.where(dirt[:, None] > 0.42, crust, old)
    painted[lost] = np.where(patches[:, None] > 0.12, mortar, bare)
    upward = made.points[:, [0, 2, 1]] * (1, -1, 1)
    normals = made.normals[:, [0, 2, 1]] * (1, -1, 1)
    return shelf.save("foot_painted.ply", b"".join(writers.ply(
        upward, made.triangles, normals=normals, on_texture=np.column_stack([column / across, 1 - row / up]), colors=np.column_stack([painted, np.full(len(painted), 255)]),
        more={"depth_of_loss": np.where(lost, deep, 0)}, comment="written by a sketch in the layout of Blender's exporter")))


def dressed(file):
    table = read_points(file)
    colors = table.lane("red", "green", "blue") / 255
    return dyed(solids.read(file), colors, rotation=UPRIGHT)


def by_depth(file):
    """The same with the painter's own column, white where nothing is gone and red where most is."""
    share = np.clip(read_points(file).columns["depth_of_loss"] / DEEPEST, 0, 1)[:, None]
    ground, red = np.array(channels("#efe9dd")) / 255, np.array(channels("#c8102e")) / 255
    return dyed(solids.read(file), ground + (red - ground) * share ** 0.7, rotation=UPRIGHT)


def painted(shelf: Shelf) -> Element:
    file = exported(shelf)
    head = [line for line in read_points(file).head.splitlines()]

    def seen(thing, middle=(-0.052, 0.140, 0.04), low: float = -0.004) -> Element:
        return picture(thing, height=HIGH, view=camera((0.42, 0.56, 1.22), middle, fov="19deg"), target=middle, reach=0.24, floor=low)

    keys = kit.legend([(color, name) for name, color in MAP.items()])
    call, (points, triangles) = kit.source(dressed), counted(solids.read(file))
    return kit.columns(
        kit.comparison(
            kit.figure(seen(plain(solids.read(file), position=(0, 0.110, -0.12)), (-0.052, 0.050, 0.0), 0.0), label="As the library has it", code="solids.read(file)", caption="It is white and lies on its face, for in Blender's layout y is away and z is up."),
            kit.figure(seen(dressed(file)), label="As it was painted", code="dressed(file)", caption="The colours are read a second time by hand. A mesh has no lane for them, so each triangle is given four dots of a drawing."),
            kit.figure(seen(by_depth(file)), label="By a column of the painter's own", code='columns["depth_of_loss"]', caption=f"It says how deep each point lies under the first surface: white at none, red from {DEEPEST:.0f} mm on. A head may name any column.")),
        box(kit.section("What a head may name", text("\n".join(head), classes="mono", line_height="15px"), minor=True, code=weighed(file.stat().st_size)),
            kit.section("The painter's four colours", keys, minor=True), gap=18),
        box(kit.section("What an author writes for the second picture", box(
            kit.listing(call, marked=("read_points", "dyed", "UPRIGHT")),
            text(f"In red, the sketch's own words. The first opens the file again for what was left in it. The second parts each corner from its neighbours to have somewhere for its colour, so {points:,} points become {3 * triangles:,}.",
                 classes="caption"), gap=16), minor=True, note=f"{len(call.splitlines())} lines, over {sum(len(kit.source(each).splitlines()) for each in (read_points, dyed))} more of the sketch's own that read the lanes and make the drawing.")),
        kit.section("Where each lane went", kit.table(
            [("x y z", "read, with y and z as they stand"), ("nx ny nz", "read"), ("s t", "read"), ("red green blue alpha", text("left in the file", classes="is_left")),
             ("depth_of_loss", text("left in the file", classes="is_left")), ("z is up", text("said nowhere: Blender's own habit", classes="is_none"))],
            heads=("in the file", "by solids.read"), left=[1], grid_template_columns="160px 1fr"), minor=True),
        spans=(9, 3, 7, 5))
