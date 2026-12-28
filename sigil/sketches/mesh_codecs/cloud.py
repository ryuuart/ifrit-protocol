"""The piece that is only points: what a scanner hands over before anybody has guessed which of them are neighbours."""

import numpy as np

from sigil import kit, solids
from sigil.elements import Element, box, text
from sigil.world import Mesh, camera, cylinder, instances, material, model

from mesh_codecs.drawing import INK, RED
from mesh_codecs.hero import DARKER, REDDER, red_points
from mesh_codecs.pictures import BARE, picture
from mesh_codecs.readers import read_points
from mesh_codecs.shelf import LOST, Shelf
from mesh_codecs.stone import pieces, whole

HIGH = 430
WRONG = 30                              # degrees that a guess may be off before it is called wrong
MIDDLE = -0.170, 0.345, 0.030
SAID = {"x": "where it is, across", "y": "how high", "z": "how far forward", "nx": "which way it is thought to face", "ny": "", "nz": "", "intensity": "how much of the scanner's light came back"}


def turned_to(normals):
    """For each way, the turn that carries the upright into it."""
    x, y, z = normals.T
    turns = np.column_stack([z, np.zeros(len(x)), -x, 1.0001 + y])
    return turns / np.linalg.norm(turns, axis=1, keepdims=True)


def cloud(shelf: Shelf) -> Element:
    table = read_points(shelf.left)
    places, ways, back = table.lane("x", "y", "z"), table.lane("nx", "ny", "nz"), table.columns["intensity"]
    left = pieces()["left"]

    def seen(*things) -> Element:
        return picture(*things, height=HIGH, view=camera((MIDDLE[0] + 0.42, 0.50, 1.36), MIDDLE, fov="16.6deg"), target=MIDDLE, reach=0.2, floor=0.10)

    # The stone itself is here to be asked how far each guess is off: by the nearest of its points.
    nearest = np.concatenate([np.argmin((part ** 2).sum(1)[:, None] - 2 * part @ left.points.T + (left.points ** 2).sum(1), axis=1) for part in np.array_split(places, 60)])
    off = np.degrees(np.arccos(np.clip((left.normals[nearest] * ways).sum(1), -1, 1))) > WRONG
    broken = whole().outside(left.points[nearest]) < -LOST
    some = slice(None, None, 4)
    hairs = instances(cylinder(0.00028, 0.012, material=material(roughness=0.9)), places[some] + 0.006 * ways[some], rotation=turned_to(ways[some]),
                      color=np.where(off[some, None], (0.02, 0.02, 0.02, 1), (0.957, 0.933, 0.882, 1)))
    figures = kit.comparison(
        kit.figure(seen(red_points(places, back)), label="Points", code="instances(sphere(0.0012), places)", caption="It has a front and no back, since what looks away from the scanner was never seen. It cannot be cut or weighed."),
        kit.figure(seen(red_points(places, back, 0.0009), hairs), label="And the way each faces", code="rotation=turned_to(normals)", caption=f"It is a guess: square to the plane through a point's dozen nearest, and toward the scanner. One hair in four is drawn. Those more than {WRONG}\N{DEGREE SIGN} off are black: {off.mean():.0%} of all, and {off[broken].mean():.0%} on the break."),
        kit.figure(seen(model(Mesh.triangles(left.points, left.triangles.ravel(), left.normals), material=BARE)), label="The surface they are of", code="Mesh.triangles(...)",
                   caption="This is not made from them. It is the surface the points were taken from. Nothing here joins points into a surface."))
    lines, order = [line for line in table.head.splitlines()], np.argsort(places[:, 1])[:: len(places) // 44]
    first = next(at for at, line in enumerate(lines) if line.startswith("property"))
    rows = [(text("\n".join(lines[:first]), classes="mono"), f"{len(places):,} points, and no faces after them", "")]
    for at, (name, values) in enumerate(table.columns.items()):
        shown = values[order]
        share = (shown - values.min()) / np.ptp(values)
        marks = [(tuple(DARKER + (REDDER - DARKER) * each), 0.15 + 0.85 * each) for each in share] if name == "intensity" else [(INK, 0.08 + 0.92 * each) for each in share]
        rows.append((text(lines[first + at], classes="mono"), SAID[name], kit.strip([(color, float(high)) for color, high in marks], height=18)))
    try:
        solids.read(shelf.left)
        answer = ""
    except ValueError as problem:
        answer = f"{problem}."
    return kit.columns(
        figures,
        box(kit.section("The head of the file, and the lanes it names", kit.table(rows, heads=("as written", "what it is", "from the lowest point to the highest"), left=[1], grid_template_columns="1.1fr 1fr 134px"),
                    minor=True, code="read_points(file)"),
            kit.section("What the library says to it", text(answer, font_size=22, font_weight=700, color=RED, letter_spacing="-0.02em"), minor=True, code="solids.read(file)"), gap=22),
        spans=(7, 5))
