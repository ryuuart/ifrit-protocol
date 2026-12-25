"""Geometry through a file, and what comes back: a mesh, a cloud of points and a group, each beside what was written.

A ring is written as a PLY file, once as decimal text and once as bytes,
and both stand as they are read back beside the ring they were made from,
with what each file weighs, how far its points have moved and one point of
it as either writes it. Points strewn over the ring are written with no
faces: the colour and the size of each are properties of the file by name,
so they return with it, and the file's header is set beside the lanes it
becomes. A grid is written as Houdini's .geo, which is JSON, with a lane
"ring" that is 1 at the points of a group and 0 at the rest, so what is
read back says which points to enlarge, and which to turn and lift.
Nothing moves.

The files are written here, by functions of this sketch, and a mesh is
read back by solids.read. That reads no points without faces and no .geo,
so read_points and read_geo below do, each only the form written here.

EDIT THESE FIRST
  MAJOR, MINOR — the ring: from its centre to the middle of its tube, and how thick the tube is.
  AROUND, ACROSS — how finely it is cut into triangles, round the ring and round the tube.
  MOTES — how many points are strewn over it.
  RING_RADIUS, RING_WIDTH — which points of the grid are in the group.
"""

import json
import re
import tempfile
from math import cos, pi, radians, sin
from os.path import commonprefix
from pathlib import Path

import numpy as np

from sigil import Graphics, kit, sketch, solids
from sigil.color import rgba
from sigil.elements import box, canvas, image, row, rule, span, text
from sigil.world import Mesh, World, camera, instances, material, model, sphere

INK, RED, GREY, HAIR = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.rule
MAJOR, MINOR = 62, 23
AROUND, ACROSS = 48, 24
MOTES = 2600
SIDE, SPACING = 28, 14  # the points along a side of the grid, and how far apart they stand
RING_RADIUS, RING_WIDTH = 120, 34
TWIST, LIFT = radians(35), 30  # what is done to the group alone
FITTED = 120  # the longest extent a mesh is asked for

APART, UNIT = 196, 1.5  # between the middles of the three rings, and how much of the page a unit of them is
ABOVE = camera((0, 380, 440), (0, 0, 12), fov=radians(40))

# What a lane of several numbers is called in a PLY, one property a number. Any other lane keeps its own name.
PROPERTIES = {"position": ("x", "y", "z"), "normal": ("nx", "ny", "nz"), "uv": ("s", "t"),
              "tint": ("red", "green", "blue", "alpha")}
ATTRIBUTES = {"position": "P", "normal": "N", "tint": "Cd"}  # The same in a .geo.
LANES = {attribute: lane for lane, attribute in ATTRIBUTES.items()}


# What is written.


def torus():
    """A ring lying flat, the light on it as smooth as it is round."""
    around, across = np.meshgrid(np.linspace(-pi, pi, AROUND + 1), np.linspace(pi, -pi, ACROSS + 1))
    out = np.stack([np.sin(around), 0 * around, np.cos(around)], axis=-1)
    normals = np.cos(across)[..., None] * out + np.sin(across)[..., None] * (0, 1, 0)
    return Mesh.grid(MAJOR * out + MINOR * normals, normals)


def lanes_of(mesh):
    """What a mesh holds at each point, by name, and the three points of each of its triangles.

    A mesh keeps these in one tuple without names, in the order read here.
    """
    positions, normals, uvs, indices = (np.array(lane) for lane in mesh.measures)
    return {"position": positions, "normal": normals, "uv": uvs}, indices.reshape(-1, 3)


def strewn(mesh):
    """Points all over a mesh, as many to each piece of it as its area asks for, redder and larger the higher."""
    lanes, triangles = lanes_of(mesh)
    first, second, third = lanes["position"][triangles].swapaxes(0, 1)
    areas = np.linalg.norm(np.cross(second - first, third - first), axis=1)
    chance = np.random.default_rng(5)
    picked = triangles[chance.choice(len(triangles), MOTES, p=areas / areas.sum())]
    shares = chance.dirichlet((1, 1, 1), MOTES)[..., None]  # how near each point is to the three corners round it
    position, normal = ((lanes[name][picked] * shares).sum(axis=1) for name in ("position", "normal"))
    up = 0.5 + 0.5 * position[:, 1] / MINOR
    return {"position": position, "normal": normal, "tint": reddened(up),
            "size": 0.7 + 0.6 * up, "t": np.linspace(0, 1, MOTES)}


def reddened(share):
    """The ink where a share is 0, the red where it is 1, and between them what lies between."""
    ink, red = np.array(rgba(INK)), np.array(rgba(RED))
    return ink + np.outer(share, red - ink)


def grid():
    """Points in rows on the ground, dark at the left and red at the right, those near one circle a group."""
    reach = (SIDE - 1) / 2 * SPACING
    x, z = (axis.ravel() for axis in np.meshgrid(*[np.linspace(-reach, reach, SIDE)] * 2, indexing="ij"))
    share = (x + reach) / (2 * reach)
    level = np.ones_like(x)
    return {"position": np.column_stack([x, 0 * x, z]), "normal": np.outer(level, (0, 1, 0)),
            "tint": reddened(share), "ring": 1.0 * (abs(np.hypot(x, z) - RING_RADIUS) < RING_WIDTH / 2), "t": np.linspace(0, 1, len(x))}


def lifted(group):
    """Where the points of a cloud are once those in the group "ring" are turned about the upright and raised."""
    x, y, z = group["position"].T
    turned = np.column_stack([x * cos(TWIST) + z * sin(TWIST), y + LIFT, z * cos(TWIST) - x * sin(TWIST)])
    return np.where(group["ring"][:, None] > 0.5, turned, group["position"])


# The files.


def properties_of(lanes):
    """Lanes of points as the properties of a PLY, a column of numbers each."""
    named = {}
    for lane, values in lanes.items():
        table = np.reshape(values, (len(values), -1))
        # A PLY counts t from the foot of a texture and a mesh from its top; a colour is a byte a channel.
        table = (0, 1) + (1, -1) * table if lane == "uv" else 255 * table if lane == "tint" else table
        named |= zip(PROPERTIES.get(lane, [lane]), table.T)
    return named


def ply(lanes, triangles=(), binary=False):
    """Lanes of points, and the triangles over them if there are any, as the head, the points and the faces of a PLY."""
    held = {name: column.round().astype("u1") if name in PROPERTIES["tint"] else column.astype("<f4")
            for name, column in properties_of(lanes).items()}
    points = np.rec.fromarrays(list(held.values()), names=list(held))
    head = ["ply", f"format {'binary_little_endian' if binary else 'ascii'} 1.0", "comment SigilGeometry export",
            f"element vertex {len(points)}",
            *(f"property {'uchar' if column.dtype == 'u1' else 'float'} {name}" for name, column in held.items())]
    faces = np.rec.fromarrays([np.full(len(triangles), 3, "u1"), *np.reshape(triangles, (-1, 3)).astype("<i4").T],
                              names="count, a, b, c")
    if len(faces):
        head += [f"element face {len(faces)}", "property list uchar int vertex_indices"]
    return "\n".join([*head, "end_header\n"]).encode(), rows(points, binary), rows(faces, binary)


def rows(table, binary):
    """The rows of a table as a PLY holds them: the numbers' own bytes, or a line of decimals each."""
    if binary:
        return table.tobytes()
    return "".join(" ".join(f"{value:g}" for value in row) + "\n" for row in table.tolist()).encode()


def read_points(file):
    """The lanes of a PLY of points with no faces, written as text."""
    head, body = file.read_text().split("end_header\n")
    columns = dict(zip(re.findall(r"property \w+ (\w+)", head), np.loadtxt(body.splitlines()).T))
    lanes = {lane: np.column_stack([columns.pop(name) for name in names])
             for lane, names in PROPERTIES.items() if names[0] in columns}
    lanes["tint"] /= 255
    return lanes | columns


def geo(lanes):
    """Lanes of points as Houdini's JSON, in which an object is a list of its names and values in turn."""
    count = len(lanes["position"])
    attributes = []
    for lane, values in lanes.items():
        tuples = np.reshape(values, (count, -1))
        held = ["size", tuples.shape[1], "storage", "fpreal32"]
        attributes.append([["scope", "public", "type", "numeric", "name", ATTRIBUTES.get(lane, lane), "options", {}],
                           [*held, "values", [*held, "tuples", tuples.round(9).tolist()]]])
    return json.dumps(["fileversion", "20.5.278", "pointcount", count, "vertexcount", 0, "primitivecount", 0,
                       "topology", ["pointref", ["indices", []]], "attributes", ["pointattributes", attributes],
                       "primitives", []], separators=(",", ":"))


def read_geo(file):
    """The lanes of a .geo of points in which every attribute is one list of tuples, as ``geo`` writes it.

    Houdini also saves the values of an attribute in pages and a group as
    runs of points. This reads neither.
    """
    def named(turns):
        return dict(zip(turns[::2], turns[1::2]))

    attributes = named(named(json.loads(file.read_text()))["attributes"])["pointattributes"]
    lanes = {}
    for about, held in attributes:
        name = named(about)["name"]
        lanes[LANES.get(name, name)] = np.squeeze(named(named(held)["values"])["tuples"])
    return lanes


# What is shown.


def pictured(wide, high, *seen, floor, reach=110, unit=None):
    """A scene in the look's light over a ground, seen from a little above, a unit of it ``unit`` wide on the page.

    It is drawn at twice the size it is shown at, so that its edges are fine
    on any screen. Without a ``unit`` the scene brings a camera of its own.
    """
    view = camera((0, 288, 750), far=2000, orthographic=high / unit) if unit else None
    world = World(2 * wide, 2 * high)
    world.render(kit.studio(*seen, view, floor=floor, reach=reach))
    return image(world, width=wide, height=high)


def dots(cloud, radius):
    """Points as balls in the colours of their lane, as large as their size says."""
    return instances(sphere(1, material=material(roughness=0.6)), cloud["position"], scale=radius * cloud["size"],
                     color=cloud["tint"])


def across(*lengths, unit):
    """Lines with an end at each side, each ``(from the middle, up from the foot, how long)`` in units, and its length over it."""
    def draw(pen: Graphics):
        pen.translate(pen.width / 2, pen.height)
        pen.text_style(kit.SANS, 12, font_weight=500)
        pen.text_align("center", "bottom")
        for middle, up, length in lengths:
            left, right, y = (middle - length / 2) * unit, (middle + length / 2) * unit, -up
            pen.stroke(INK)
            pen.line(left, y, right, y)
            for end in (left, right):
                pen.line(end, y - 4, end, y + 4)
            pen.no_stroke()
            pen.fill(INK)
            pen.text(f"{length:.2f}", middle * unit, y - 4)

    return canvas(draw, position="absolute", inset=0, height="auto")


def longest(mesh):
    """How long a mesh is in its longest direction."""
    return np.ptp(lanes_of(mesh)[0]["position"], axis=0).max()


def tagged(index, name):
    return row(text(index, classes="index"), text(name), gap=8, align_items="baseline")


def parts_of(files):
    """The files one over the other, each as long as it is large: its points, and its triangles paler."""
    largest = max(sum(map(len, parts)) for parts in files)

    def draw(pen: Graphics):
        pen.no_stroke()
        for place, (parts, color, pale) in enumerate(zip(files, (INK, RED), (GREY, kit.PALETTE.rose))):
            head, points, faces = (len(part) / largest * pen.width for part in parts)
            pen.fill(color)
            pen.rect(0, 24 * place, head + points - 1, 16)
            pen.fill(pale)
            pen.rect(head + points, 24 * place, faces, 16)

    return canvas(draw, height=40)


def mesh_row(source, files, returned):
    """A ring beside the two files it was written to, each as it is read back, and what those files weigh."""
    meshes = [source, *returned]
    stuffs = [dict(color="#f4f2ed", roughness=0.45), dict(color="#1d1d19", roughness=0.3), dict(color=RED, roughness=0.4)]
    places = [-APART, 0, APART]
    sizes = [[len(part) for part in parts] for parts in files]
    made = lanes_of(source)[0]["position"]
    counts = []
    for index, (name, mesh) in enumerate(zip(("As made", "From text", "From bytes"), meshes), 1):
        lanes, triangles = lanes_of(mesh)
        moved = np.linalg.norm(lanes["position"] - made, axis=1).max()
        counts.append((tagged(index, name), f"{len(lanes['position']):,}", f"{len(triangles):,}", f"{moved:.6f}" if moved else "0"))
    weights = [(name, f"{head:,} B", *(f"{part / 1024:.1f} KiB" for part in (points, faces, head + points + faces)))
               for name, (head, points, faces) in zip(("Text", "Bytes"), sizes)]
    return kit.columns(
        kit.section(
            "One ring, two files",
            kit.well(pictured(900, 392, *(model(mesh, position=(x, 0, 0), material=material(**stuff))
                                          for x, mesh, stuff in zip(places, meshes, stuffs)), floor=-MINOR, reach=160, unit=UNIT),
                     across(*((x, 58, longest(mesh)) for x, mesh in zip(places, meshes)), unit=UNIT),
                     text("A PLY says nothing of what a mesh is made of, so each ring is given its own colour here. "
                          "The one from bytes is red, as its numbers are.", font_size=12, position="absolute", left=16, top=14,
                          width=262),
                     position="relative"),
            kit.comparison(
                kit.figure(index=1, label="As made", code="Mesh.grid(points, normals)",
                           caption=f"Of radius {MAJOR}, its tube of {MINOR}, cut {AROUND} × {ACROSS}."),
                kit.figure(index=2, label="From decimal text", code="ply(lanes, triangles)", caption="At most six digits to a number."),
                kit.figure(index=3, label="From bytes", code="ply(lanes, triangles, binary=True)",
                           caption="Four bytes to a number."),
            ),
            note="Both read back, beside the ring they were made from.", code="solids.read(file)"),
        kit.section(
            "Its size as bytes",
            kit.numeral(f"{sum(sizes[1]) / sum(sizes[0]):.0%}",
                        caption="of the file of text. Below, what each has in points and, paler, in triangles."),
            parts_of(files),
            kit.table(weights, heads=("", "head", "points", "triangles", "file"), marked=1),
            kit.section("What came back", kit.table(counts, heads=("", "points", "triangles", "furthest moved")),
                        minor=True, code="mesh.measures", margin_top=8),
            code="binary=True"),
        spans=(8, 4))


def point_row(lanes, files, returned):
    """The point of the ring that text moves furthest, as it was made and as it stands in either file."""
    moved = np.linalg.norm(lanes_of(returned[0])[0]["position"] - lanes["position"], axis=1)
    point = int(moved.argmax())
    values = [float(column[point]) for column in properties_of(lanes).values()]
    written = files[0][1].decode().splitlines()[point]
    wide = 4 * len(values)
    held = files[1][1][point * wide:][:wide]

    def digits(value, words):
        """A number as it was made, in ink as far as the text has it."""
        whole = repr(value)
        kept = len(commonprefix([whole, words]))
        return text(whole[:kept], span(whole[kept:], color=kit.PALETTE.sky))

    return kit.section(
        "One point, three ways",
        kit.table(
            [(tagged(1, "As made"), *map(digits, values, written.split()), "64"),
             (tagged(2, "As text"), *written.split(), f"{len(written) + 1}"),
             (tagged(3, "As bytes"), *(held[at:at + 4].hex(" ") for at in range(0, wide, 4)), f"{len(held)}")],
            heads=("", *properties_of(lanes), "bytes"), classes="code_table",
            grid_template_columns=f"110px repeat({len(values)}, 1fr) 50px"),
        note=f"Point {point:,}, the one that text moves furthest. In grey, the digits that text rounds off.",
        code='f"{value:g}" or value.tobytes()')


def cloud_row(motes, head, ring):
    """The points of one file, its header beside the lanes it becomes, and the mesh of another brought to a size."""
    cloud = read_points(motes)
    lines = head.decode().splitlines()
    upward = np.argsort(cloud["position"][:, 1])[::MOTES // 50]  # one point in so many, from the lowest to the highest
    least, most = cloud["size"].min(), cloud["size"].max()
    said = {
        "position": ("where it stands", None),
        "normal": ("which way it faces", None),
        "tint": ("its colour, a byte a channel", [tuple(tint) for tint in cloud["tint"][upward]]),
        "size": (f"how large it is, {least:.2f} to {most:.2f}", [(INK, size / most) for size in cloud["size"][upward]]),
        "t": ("its place in the count", None),
    }

    def written(first, end):
        return text("\n".join(lines[first:end]), classes="code written")

    table, at = [(written(0, 4), text(f"{len(cloud['position']):,} points", text_align="left"), "")], 4
    for lane, values in cloud.items():
        words, marks = said[lane]
        many = values[0].size
        table.append((written(at, at + many), box(text(lane, font_weight=700), text(words, classes="caption"), text_align="left"),
                      kit.strip(marks, height=20) if marks else f"{values.min():.2f} to {values.max():.2f}"))
        at += many
    table.append((written(at, at + 1), "", ""))

    # The larger stands behind the smaller on one ground.
    before, after = solids.read(ring), solids.read(ring, size=FITTED)
    corners = lanes_of(before)[0]["position"]
    low, high = (" ".join(f"{value:.0f}" for value in end).replace("-", "\N{MINUS SIGN}")
                 for end in (corners.min(axis=0), corners.max(axis=0)))
    black = material("#1d1d19", roughness=0.3)
    smaller = MINOR * longest(after) / longest(before)
    return kit.columns(
        kit.section("Points with no faces", pictured(555, 436, dots(cloud, 1.5), floor=-MINOR - 2, unit=2.7),
                    note="Colour and size are read from the file.", code="read_points(file)"),
        kit.section("The file's header", kit.table(
            table, heads=("as written", text("the lane it becomes", text_align="left"), "from and to"),
            grid_template_columns="auto 1fr 104px"), note="The bars go from the foot of the ring to its top."),
        kit.section(
            "Brought to a size",
            kit.figure(
                kit.well(pictured(325, 391, model(before, position=(0, 0, -175), material=black),
                                  model(after, position=(0, smaller - MINOR, 141), material=black), floor=-MINOR, reach=150, unit=UNIT),
                         across((0, 196, longest(before)), (0, 34, longest(after)), unit=UNIT), position="relative"),
                code=f"solids.read(file, size={FITTED})", caption=f"Ring 2, which reaches from ({low}) to ({high}).")),
        spans=(5, 4, 3))


def group_row(houdini):
    """The points of a .geo, those of its group enlarged, then turned and lifted too, and the lanes it held."""
    group = read_geo(houdini)
    ring = group["ring"]
    enlarged = group | {"size": 1 + 1.2 * ring}
    kinds = {1: "scalar", 3: "vector", 4: "colour"}

    def lane(pen: Graphics):
        """The lane "ring" from above, a square for each point: red where it is 1."""
        pen.no_stroke()
        cell = pen.width / SIDE
        for place, inside in enumerate(ring):
            pen.fill(RED if inside else HAIR)
            pen.rect(place // SIDE * cell, place % SIDE * cell, cell - 1, cell - 1)

    return kit.columns(
        kit.section("A group is a lane", kit.comparison(
            kit.figure(pictured(440, 330, dots(enlarged, 2.6), ABOVE, floor=-6, reach=260), label="Enlarged",
                       code='1 + 1.2 * group["ring"]', caption="The colour is the file's, and the size follows the group."),
            kit.figure(pictured(440, 330, dots(enlarged | {"position": lifted(group)}, 2.6), ABOVE, floor=-6, reach=260),
                       label="Turned and lifted", code='np.where(group["ring"] > 0.5, turned, position)',
                       caption=f"By {np.degrees(TWIST):.0f}° and {LIFT} units, and only where the lane is 1."),
        ), note=f"{len(ring)} points from {houdini.stat().st_size / 1024:.1f} KiB of Houdini's JSON.", code="read_geo(file)"),
        kit.section(
            "The lane itself",
            row(canvas(lane, width=196, height=196),
                box(kit.numeral(f"{ring.sum():.0f}", caption="points in the group, where the lane is 1", minor=True, font_size=72),
                    kit.table([("where it is 0", f"{(ring == 0).sum()}"), ("together", f"{len(ring)}")]),
                    flex_grow=1, justify_content="space-between"),
                gap=20),
            kit.table([(name, ATTRIBUTES.get(name, name), kinds[values[0].size], f"{len(values)}") for name, values in group.items()],
                      heads=("What came back", "in the file", "kind", "points"), marked=list(group).index("ring")),
            code='group["ring"]'),
        spans=(8, 4))


@sketch(size=(1440, 1834), tags=("Geometry/Meshes", "Media/Models"))
class MeshCodecs:
    def setup(self):
        with tempfile.TemporaryDirectory() as folder:
            return self.sheet(Path(folder))

    def sheet(self, folder):
        def saved(name, data):
            file = folder / name
            file.write_bytes(data)
            return file

        source = torus()
        lanes, triangles = lanes_of(source)
        files = [ply(lanes, triangles), ply(lanes, triangles, binary=True)]
        rings = [saved(f"{name}.ply", b"".join(parts)) for name, parts in zip(("text", "bytes"), files)]
        returned = [solids.read(file) for file in rings]
        strewn_over = ply(strewn(source))
        return kit.stage(
            mesh_row(source, files, returned),
            point_row(lanes, files, returned),
            cloud_row(saved("motes.ply", b"".join(strewn_over)), strewn_over[0], rings[0]),
            group_row(saved("grid.geo", geo(grid()).encode())),
            title="Geometry through a file",
            subtitle="A mesh, a cloud of points and a group, each written to a file and shown as it is read back.",
            footer="solids.read chooses its reader from the file's suffix. A .ply is written here as text or little-endian bytes, "
                   "and a .geo, which read_geo reads, as JSON",
            stylesheet=[kit.STYLESHEET, rule(".title", font_size=72),
                        rule(".code_table", font_family=kit.MONO, font_size=11),
                        rule(".written", line_height="17px")],
        )
