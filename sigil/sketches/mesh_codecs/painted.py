"""A stone as a modelling program writes it out: painted at its points, with a column of its own, and with another way up."""

import numpy as np

from sigil import kit, solids
from sigil.elements import Element, box, text
from sigil.world import camera, material, model

from mesh_codecs import writers
from mesh_codecs.pictures import UPRIGHT, picture, plain
from mesh_codecs.readers import read_points
from mesh_codecs.relief import FINE, FOOT, LEFT
from mesh_codecs.shelf import Shelf, weighed
from mesh_codecs.stone import noise, pieces, whole
from mesh_codecs.weather import flat_places, laid, spread, stain

from mesh_codecs.relief import heights
from mesh_codecs.stone import nearest_break

HIGH = 400
#: The colours of a conservator's map, as they are painted in the program.
MAP = {"the old surface": "#d8cbb2", "crust": "#7a6148", "the break": "#c8102e", "mortar of an old repair": "#2f7f8f"}
DEEPEST = 60.0                          # millimetres under the first surface at which the last picture is fully red


def channels(color: str) -> list[int]:
    """A colour of six digits as three bytes."""
    return [int(color[at:at + 2], 16) for at in (1, 3, 5)]


def exported(shelf: Shelf):
    """The foot of the stone as Blender's exporter lays out a .ply: y away and z up, colours as bytes, and the painter's own column last."""
    made = pieces()["foot"]
    deep = 1000 * np.maximum(whole().deep(made.points), 0)
    lost = deep > 1.6                                       # what lies under the first surface was laid bare by the break
    across, up = heights().shape
    column, row = ((made.points[:, place] - start) / FINE for place, start in ((0, LEFT), (1, FOOT)))
    dirt = stain(heights(), nearest_break())[column.astype(int).clip(0, across - 1), row.astype(int).clip(0, up - 1)]
    old, crust, bare, mortar = map(channels, MAP.values())
    patches = np.array([noise([[part] for part in place], 0.030, 71)[0, 0, 0] for place in made.points[lost]])
    painted = np.where(dirt[:, None] > 0.42, crust, old)
    painted[lost] = np.where(patches[:, None] > 0.22, mortar, bare)
    upward = made.points[:, [0, 2, 1]] * (1, -1, 1)
    normals = made.normals[:, [0, 2, 1]] * (1, -1, 1)
    return shelf.save("foot_painted.ply", b"".join(writers.ply(
        upward, made.triangles, normals=normals, on_texture=flat_places(made.points), colors=np.column_stack([painted, np.full(len(painted), 255)]),
        more={"depth_of_loss": np.where(lost, deep, 0)}, comment="Created in Blender version 4.5.0")))


def dressed(file):
    table = read_points(file)
    where = table.lane("s", "t") * (1, -1) + (0, 1)
    colors = table.lane("red", "green", "blue") / 255
    drawing = laid(where, colors, 667, 732)
    return model(solids.read(file), rotation=UPRIGHT,
                 material=material(color_texture=drawing, roughness=0.8))


def by_depth(file):
    """The same with the painter's own column, white where nothing is gone and red where most is."""
    table = read_points(file)
    share = np.clip(table.columns["depth_of_loss"] / DEEPEST, 0, 1)[:, None]
    ground, red = np.array(channels("#efe9dd")) / 255, np.array(channels("#c8102e")) / 255
    drawing = laid(table.lane("s", "t") * (1, -1) + (0, 1), ground + (red - ground) * share ** 0.7, 667, 732)
    return model(solids.read(file), rotation=UPRIGHT, material=material(color_texture=drawing, roughness=0.8))


def painted(shelf: Shelf) -> Element:
    file = exported(shelf)
    head = [line for line in read_points(file).head.splitlines()]

    def seen(thing, middle=(-0.052, 0.140, 0.04), low: float = -0.004) -> Element:
        return picture(thing, height=HIGH, view=camera((0.42, 0.56, 1.22), middle, fov="19deg"), target=middle, reach=0.24, floor=low)

    keys = kit.legend([(color, name) for name, color in MAP.items()])
    call = kit.source(dressed)
    return kit.columns(
        kit.comparison(
            kit.figure(seen(plain(solids.read(file), position=(0, 0.110, -0.12)), (-0.052, 0.050, 0.0), 0.0), label="As the library has it", code="solids.read(file)", caption="White, and on its face: y is away and z is up in the program that wrote it."),
            kit.figure(seen(dressed(file)), label="As it was painted", code="dressed(file)", caption="Read a second time by hand, laid on a drawing by its own s and t, and turned up."),
            kit.figure(seen(by_depth(file)), label="By a column of the painter's own", code='columns["depth_of_loss"]', caption=f"How deep under the first surface, white at none and red from {DEEPEST:.0f} mm on. Any name may stand in a head.")),
        box(kit.section("What a head may name", text("\n".join(head), classes="mono", line_height="15px"), minor=True, code=weighed(file.stat().st_size)),
            kit.section("The painter's four colours", keys, minor=True), gap=18),
        box(kit.section("What an author writes for the second picture", kit.listing(call, marked=("read_points", "laid", "UPRIGHT")), minor=True, note=f"{len(call.splitlines())} lines, over {len(kit.source(read_points).splitlines()) + len(kit.source(spread).splitlines())} more that read the lanes and lay them out.")),
        kit.section("Where each lane went", kit.table(
            [("x y z", "read, with y and z as they stand"), ("nx ny nz", "read"), ("s t", "read"), ("red green blue alpha", text("left in the file", classes="is_left")),
             ("depth_of_loss", text("left in the file", classes="is_left")), ("z is up", text("said nowhere: the program's own habit", classes="is_none"))],
            heads=("in the file", "by solids.read"), left=[1], grid_template_columns="160px 1fr"), minor=True),
        spans=(9, 3, 7, 5))
