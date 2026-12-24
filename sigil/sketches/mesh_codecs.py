"""Geometry through a file, and what comes back: a mesh, a cloud of points and a group, each beside what was written.

The first row writes a ring as a PLY file, once as decimal text and once
as bytes, and stands both as they are read back beside the ring they were
made from. The second writes points strewn over the ring, with no faces:
the colour and the size of each are properties of the file by name, so
they return with it. The third writes a grid as Houdini's .geo, which is
JSON, with a lane "ring" that is 1 at the points of a group and 0 at the
rest, so what is read back says which points to enlarge, and which to
turn and lift. Nothing moves.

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
from pathlib import Path

import numpy as np

from sigil import kit, sketch, solids
from sigil.elements import box, image, rule, text
from sigil.world import Mesh, World, camera, directional_light, instances, material, model, scene, sphere

MAJOR, MINOR = 62, 23
AROUND, ACROSS = 48, 24
MOTES = 2600
SIDE, SPACING = 28, 14  # the points along a side of the grid, and how far apart they stand
RING_RADIUS, RING_WIDTH = 120, 34
TWIST, LIFT = radians(35), 30  # what is done to the group alone

WIDTH, HEIGHT, LISTING = 330.66, 208, 254  # a picture, and how tall the words of a file stand beside one
STAGE = camera((0, 96, 250), fov=radians(38))
ABOVE = camera((0, 380, 440), fov=radians(40))

# What a lane of several numbers is called in a PLY, one property a number. Any other lane keeps its own name.
PROPERTIES = {"position": ("x", "y", "z"), "normal": ("nx", "ny", "nz"), "uv": ("s", "t"),
              "tint": ("red", "green", "blue", "alpha")}
ATTRIBUTES = {"position": "P", "normal": "N", "tint": "Cd"}  # The same in a .geo.
LANES = {attribute: lane for lane, attribute in ATTRIBUTES.items()}

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="SF Pro Text, system-ui"),
    rule(".header", gap=8),
    rule(".footer.ruled", padding_top=12, line_height="13px"),
    rule(".title", letter_spacing=-0.4, line_height=1.2),
    rule(".content", gap=26),
    rule(".section", gap=26),
    rule(".hairline", display="none"),
    rule(".comparison", gap=24),
    rule(".listing", padding=16, font_family=kit.MONO, font_size=11, color=(0.98, 0.78, 0.36)),
]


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
    """Points all over a mesh, as many to each piece of it as its area asks for, warmer and larger the higher."""
    lanes, triangles = lanes_of(mesh)
    first, second, third = lanes["position"][triangles].swapaxes(0, 1)
    areas = np.linalg.norm(np.cross(second - first, third - first), axis=1)
    chance = np.random.default_rng(5)
    picked = triangles[chance.choice(len(triangles), MOTES, p=areas / areas.sum())]
    shares = chance.dirichlet((1, 1, 1), MOTES)[..., None]  # how near each point is to the three corners round it
    position, normal = ((lanes[name][picked] * shares).sum(axis=1) for name in ("position", "normal"))
    up = 0.5 + 0.5 * position[:, 1] / MINOR
    red, green, blue = 0.42 + 0.55 * up, 0.62 - 0.1 * up, 0.95 - 0.5 * up
    return {"position": position, "normal": normal, "tint": np.column_stack([red, green, blue, np.ones(MOTES)]),
            "size": 0.7 + 0.6 * up, "t": np.linspace(0, 1, MOTES)}


def grid():
    """Points in rows on the ground, blue at the left and red at the right, those near one circle a group."""
    reach = (SIDE - 1) / 2 * SPACING
    x, z = (axis.ravel() for axis in np.meshgrid(*[np.linspace(-reach, reach, SIDE)] * 2, indexing="ij"))
    share = (x + reach) / (2 * reach)
    level = np.ones_like(x)
    return {"position": np.column_stack([x, 0 * x, z]), "normal": np.outer(level, (0, 1, 0)),
            "tint": np.column_stack([0.2 + 0.7 * share, 0.45 * level, 0.9 - 0.7 * share, level]),
            "ring": 1.0 * (abs(np.hypot(x, z) - RING_RADIUS) < RING_WIDTH / 2), "t": np.linspace(0, 1, len(x))}


def lifted(group):
    """Where the points of a cloud are once those in the group "ring" are turned about the upright and raised."""
    x, y, z = group["position"].T
    turned = np.column_stack([x * cos(TWIST) + z * sin(TWIST), y + LIFT, z * cos(TWIST) - x * sin(TWIST)])
    return np.where(group["ring"][:, None] > 0.5, turned, group["position"])


# The files.


def ply(lanes, triangles=(), binary=False):
    """Lanes of points, and the triangles over them if there are any, as the bytes of a PLY file."""
    columns = {}
    for lane, values in lanes.items():
        table = np.reshape(values, (len(values), -1))
        table = (255 * table).round().astype("u1") if lane == "tint" else table.astype("<f4")
        columns |= zip(PROPERTIES.get(lane, [lane]), table.T)
    points = np.rec.fromarrays(list(columns.values()), names=list(columns))
    head = ["ply", f"format {'binary_little_endian' if binary else 'ascii'} 1.0", "comment SigilGeometry export",
            f"element vertex {len(points)}",
            *(f"property {'uchar' if column.dtype == 'u1' else 'float'} {name}" for name, column in columns.items())]
    body = rows(points, binary)
    if len(triangles):
        corners = triangles.astype("<i4").T
        faces = np.rec.fromarrays([np.full(len(triangles), 3, "u1"), *corners], names="count, a, b, c")
        head += [f"element face {len(faces)}", "property list uchar int vertex_indices"]
        body += rows(faces, binary)
    return "\n".join([*head, "end_header\n"]).encode() + body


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


def pictured(*seen, **light):
    world = World(WIDTH, HEIGHT)
    world.render(scene(*seen, **light))
    return kit.well(image(world), height=HEIGHT)


def lit(mesh):
    """A mesh in soft stone, turned to show its hole, under a warm key and a cool fill."""
    return pictured(
        model(mesh, rotation=(0, radians(24), 0), material=material((0.76, 0.72, 0.66), roughness=0.35)),
        directional_light((-0.5, -0.7, -0.5), color=(1, 0.95, 0.88), intensity=2.9),
        directional_light((0.7, -0.15, -0.2), color=(0.42, 0.56, 0.9), intensity=1.3),
        STAGE, ambient_intensity=0.3, ambient_color=(0.8, 0.8, 1), tonemap="neutral",
        exposure=998)  # Lights are then stated near 1: one of pi shows a white matte surface that faces it at 1.


def dots(cloud, radius, view):
    """Points as flat discs, as large as their lane says and the smaller the further off."""
    return pictured(instances(sphere(1, material=material(unlit=True)), cloud["position"],
                              scale=radius * cloud["size"], color=cloud["tint"]), view)


def listing(words):
    return kit.well(text(words), classes="listing", height=LISTING)


def beside(picture):
    """A picture next to a listing, with room under it so that their captions stand level."""
    return box(picture, height=LISTING)


def size_of(mesh):
    lanes, triangles = lanes_of(mesh)
    return f"{len(lanes['position'])} vertices · {len(triangles)} triangles"


def kinds(cloud):
    """How many numbers each lane of a cloud holds at a point, said as what they are."""
    return {lane: {1: "scalar", 3: "vector", 4: "colour"}[values[0].size] for lane, values in cloud.items()
            if lane != "position"}


def mesh_row(source, as_text, as_bytes):
    """A mesh beside the two files it was written to, each as it is read back."""
    def returned(file, label, code):
        mesh = solids.read(file)
        return kit.figure(lit(mesh), label=label, code=code,
                          caption=f"{size_of(mesh)} · {file.stat().st_size / 1024:.1f} KiB")

    return kit.section("01 / A MESH · PLY, ASCII AND BINARY", kit.comparison(
        kit.figure(lit(source), label="GENERATED TORUS", code=f"R {MAJOR} · r {MINOR} · {AROUND} × {ACROSS}",
                   caption=size_of(source)),
        returned(as_text, "ASCII ROUND TRIP", "ply(lanes, triangles)"),
        returned(as_bytes, "BINARY ROUND TRIP", "binary=True"),
    ))


def cloud_row(motes, ring):
    """The points of one file, the mesh of another brought to a size, and the first one's own header."""
    cloud = read_points(motes)
    held = list(kinds(cloud).values())
    corners = lanes_of(solids.read(ring))[0]["position"]
    low, high = (" ".join(f"{value:.0f}" for value in end) for end in (corners.min(axis=0), corners.max(axis=0)))
    return kit.section("02 / A CLOUD · LANES AS NAMED PROPERTIES", kit.comparison(
        kit.figure(beside(dots(cloud, 1.5, STAGE)), label="POINT ATTRIBUTES", code="faceless PLY → read_points(file)",
                   caption=f"{len(cloud['position'])} points · {held.count('colour')} colour / "
                           f"{held.count('scalar')} scalar / {held.count('vector')} vector lanes"),
        kit.figure(beside(lit(solids.read(ring, size=120))), label="FIT THE DECODED MODEL",
                   code="solids.read(file, size=120)", caption=f"bounds ({low})–({high}) → longest extent 120"),
        kit.figure(listing(motes.read_text().partition("end_header")[0] + "end_header"), label="THE FILE'S HEADER",
                   code="position + named properties",
                   caption="Lane names are written as PLY properties and read back into lanes."),
    ))


def group_row(houdini):
    """The points of a .geo, those of its group enlarged, then turned and lifted too, and the lanes it held."""
    group = read_geo(houdini)
    ring = group["ring"]
    enlarged = group | {"size": 1 + 1.2 * ring}
    lines = [f"positions        {len(ring)} points",
             *(f"{kind}  {lane:<8} {len(group[lane])}" for lane, kind in kinds(group).items())]
    return kit.section(f'03 / A GROUP · HOUDINI .geo · {len(ring)} POINTS, {ring.sum():.0f} IN "ring"', kit.comparison(
        kit.figure(beside(dots(enlarged, 2.6, ABOVE)), label="THE GROUP RETURNS AS A LANE", code="read_geo(file)",
                   caption="Cd from the file; the ring group, scaled up by the lane that names it."),
        kit.figure(beside(dots(enlarged | {"position": lifted(group)}, 2.6, ABOVE)), label="A MASK ON ARRIVAL",
                   code='turned where "ring" is 1', caption="Only the group the file named turns and lifts."),
        kit.figure(listing("\n".join(lines)), label="WHAT CAME BACK", code="the lanes read_geo(file) names",
                   caption=f"From {houdini.stat().st_size / 1024:.1f} KiB of JSON: the group is one more scalar lane."),
    ))


@sketch(size=(1120, 1290), tags=("Geometry/Meshes", "Media/Models"))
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
        as_text = saved("torus_ascii.ply", ply(lanes, triangles))
        as_bytes = saved("torus_binary.ply", ply(lanes, triangles, binary=True))
        motes = saved("motes.ply", ply(strewn(source)))
        houdini = saved("grid.geo", geo(grid()).encode())
        return kit.stage(
            mesh_row(source, as_text, as_bytes),
            cloud_row(motes, as_text),
            group_row(houdini),
            title="Geometry through a file",
            subtitle="A mesh, a cloud and a group written out and read back: match each before and after the trip.",
            footer="solids.read chooses its reader from the file's suffix. ASCII stores decimal text; binary "
                   "little-endian values; .geo, which read_geo reads here, Houdini's JSON, its groups as lanes.",
            ruled=True, stylesheet=STYLESHEET,
        )
