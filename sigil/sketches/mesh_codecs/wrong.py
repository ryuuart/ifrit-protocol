"""What goes wrong when a hole in a file is filled with the wrong thing: five pictures, and three of what is dropped, and the files that are refused with the words for each."""

import json
import struct

import numpy as np

from sigil import kit, solids
from sigil.elements import Element, box, text
from sigil.world import Mesh, camera, group, material, model

from mesh_codecs import writers
from mesh_codecs.drawing import CREAM, RED
from mesh_codecs.leaf import leaf, places_on_drawing, stained
from mesh_codecs.pictures import BARE, UPRIGHT, bar, found, leaf_view, picture, plain
from mesh_codecs.readers import encoded
from mesh_codecs.room import lit
from mesh_codecs.shelf import Shelf, counted, lying
from mesh_codecs.skin import volume
from mesh_codecs.weather import drawn

HIGH = 300
GOLD = {"name": "Gilded pin", "pbrMetallicRoughness": {"baseColorFactor": [0.95, 0.63, 0.2, 1], "metallicFactor": 1, "roughnessFactor": 0.25}}


def pin(count: int = 32):
    """A peg with a round head, as its points and triangles."""
    profile = np.array([(0, 0.0), (0.006, 0.0), (0.006, 0.045), (0.013, 0.045), (0.013, 0.050), (0.008, 0.056), (0, 0.058)])
    turn = np.linspace(0, 2 * np.pi, count, endpoint=False)
    points = np.stack([np.outer(np.cos(turn), profile[:, 0]), np.outer(np.sin(turn), profile[:, 0]), np.tile(profile[:, 1], (count, 1))], -1)
    here = np.arange(count)[:, None] * len(profile) + np.arange(len(profile) - 1)
    there = (np.arange(count)[:, None] + 1) % count * len(profile) + np.arange(len(profile) - 1)
    return points.reshape(-1, 3), np.concatenate([np.stack([here, there, there + 1], -1).reshape(-1, 3), np.stack([here, there + 1, here + 1], -1).reshape(-1, 3)])


def two_parts(made) -> bytes:
    """A .glb of the leaf and of a gilded pin through it, two meshes at two nodes, each of a material of its own."""
    points, triangles = pin()
    first, second = (writers.glb(*part, stuff=stuff, name=name) for part, stuff, name in
                     (((made.points, made.triangles), {"name": "Marble"}, "Leaf"), ((points, triangles), GOLD, "Pin")))

    def taken(data: bytes):
        long = struct.unpack_from("<I", data, 12)[0]
        return json.loads(data[20:20 + long]), data[28 + long:]

    (one, held), (other, more) = taken(first), taken(second)
    lanes, views = len(one["accessors"]), len(one["bufferViews"])
    one["accessors"] += [lane | {"bufferView": lane["bufferView"] + views} for lane in other["accessors"]]
    one["bufferViews"] += [view | {"byteOffset": view["byteOffset"] + len(held)} for view in other["bufferViews"]]
    part = other["meshes"][0]["primitives"][0]
    one["meshes"].append({"primitives": [{"attributes": {"POSITION": part["attributes"]["POSITION"] + lanes}, "indices": part["indices"] + lanes, "material": 1}]})
    one["materials"] += other["materials"]
    one["nodes"].append({"mesh": 1, "name": "Pin", "translation": [0.014, 0.070, 0.022]})
    one["scenes"][0]["nodes"], one["buffers"][0]["byteLength"] = [0, 1], len(held) + len(more)
    page = json.dumps(one).encode()
    page += b" " * (-len(page) % 4)
    return struct.pack("<4sII", b"glTF", 2, 28 + len(page) + len(held) + len(more)) + struct.pack("<I4s", len(page), b"JSON") + page + struct.pack("<I4s", len(held) + len(more), b"BIN\0") + held + more


def grain(mesh) -> Element:
    """The leaf a thousand times too small before the bar, and in a round window what one would see of it through a lens."""
    space = lit(plain(mesh, scale=0.001, position=(0, 0, 0.135)), *bar(), view=leaf_view(), target=(0, 0.10, 0.02), reach=0.17, turned=0.2)
    lens = lit(plain(mesh), view=leaf_view(), target=(0, 0.10, 0.02), reach=0.17, turned=0.2)
    return box(space, found(space, (0, 0, 0.135)), box(lens, position="absolute", right=18, top=18, width=120, height=120, border_radius=60, overflow="hidden", border=(1, "solid", CREAM)),
               text("1,000 times", classes="in_picture", right=18, top=146), classes="picture", height=HIGH)


def faults(shelf: Shelf) -> Element:
    made, color = leaf(), drawn(stained()[0])
    marble = material(color_texture=color, roughness=0.7)
    metres = shelf.read("leaf.stl", writers.stl(made.points, made.triangles))
    lying_down = shelf.read("lying.stl", writers.stl(lying(made.points) / 1000, made.triangles))
    turned = shelf.read("turned.stl", writers.stl(made.points, made.triangles[:, ::-1]))
    inside = shelf.read("inside.obj", writers.obj(made.points, made.triangles, normals=-made.normals))
    corners = shelf.read("corners.ply", at_corners(made))
    parts = shelf.read("pinned.glb", two_parts(made))
    held = volume(np.array(turned.measures[0]), np.reshape(turned.measures[3], (-1, 3))) * 1e6
    pieces = {"foot": (shelf.foot, "#e6ddca"), "right": (shelf.right, "#b9ac97"), "crown": (shelf.crown, "#f6f3ec"), "volute": (shelf.volute, "#8f8678")}

    def piece(name: str, size: float | None, **placed):
        """One of the stone's pieces in a tone of its own, turned up if it came from the mill."""
        file, tint = pieces[name]
        return model(solids.read(file, size=size), material=material(tint, roughness=0.6), rotation=UPRIGHT if name == "volute" else (0, 0, 0), **placed)

    def pair(*things, view, height: float = 330, second: str = "as it is read", **said) -> Element:
        """Two things side by side in one picture: as the file has it at the left, and as it is read at the right."""
        return box(picture(*things, view=view, height=height, **said), text("in the file", classes="in_picture", left=10, top=8), text(second, classes="in_picture", right=10, top=8), classes="picture", height=height)

    # The four pieces where they belong, and each brought to a size by itself, one scale for both.
    whole = group(*(piece(name, None, scale=0.001 if name == "volute" else 1) for name in pieces), position=(-0.34, 0, 0))
    alone = [piece(name, SIZE, position=(at, SIZE * tall / 2, z)) for name, (at, z, tall) in zip(pieces, ((0.17, -0.42, 0.75), (0.53, -0.42, 0.9), (0.20, 0.22, 0.83), (0.55, 0.22, 1.0)))]
    left, right = (-0.088, 0, 0), (0.088, 0, 0)

    def leaves():
        return camera((0.18, 0.19, 1.35), (0, 0.100, 0.02), fov="11.6deg")

    dressed = Mesh.triangles(made.points, made.triangles.ravel(), made.normals, places_on_drawing(made.points))
    peg, turned_peg = pin()
    gilded = model(Mesh.triangles(peg, turned_peg.ravel()), position=(0.014, 0.070, 0.022), material=material(tuple(encoded(GOLD["pbrMetallicRoughness"]["baseColorFactor"][:3]).tolist()), metallic=1, roughness=0.25))
    guessed = [
        kit.figure(grain(metres), label="Metres taken for millimetres", code="scale=0.001", caption="It is a grain of sand, a fifth of a millimetre high. The other way round it is 217 m high and the camera stands within it."),
        kit.figure(picture(plain(lying_down, position=(0, 0.07, -0.05)), *bar(), height=HIGH), label="Another way up", code="solids.read(file)", caption="It was written with z up, as a mill, a printer and Blender have it, and is read as it stands: on its face."),
        kit.figure(picture(plain(turned), height=HIGH), label="Wound the other way", code="triangles[:, ::-1]", caption=f"The near side is taken for a back and left out, so one looks into the shell. It is found by weighing it: it holds {held:,.0f} cm\N{SUPERSCRIPT THREE}, less than nothing.".replace("-", "\N{MINUS SIGN}")),
        kit.figure(picture(model(turned, material=material("#e9e5dc", roughness=0.62, double_sided=True)), height=HIGH), label="The same, plastered over", code="double_sided=True", caption="It looks right, and is still inside out for whoever cuts, weighs or prints it."),
        kit.figure(picture(plain(inside), height=HIGH), label="Wound well, facing in", code="normals=-normals", caption="Its corners turn as they should and its normals look inward. The two disagree, and nothing asks whether they do."),
    ]
    dropped = [
        kit.figure(pair(whole, *alone, second=f"read with size={SIZE}", view=camera((0.30, 1.75, 3.2), (0.04, 0.22, 0.0), fov="17.5deg"), target=(0, 0.3, 0), reach=0.6), label="Each brought to a size by itself", code=f"size={SIZE}",
                   caption="Each of these four pieces was made as long as the next and moved to its own middle, so what they were to each other is gone."),
        kit.figure(pair(model(dressed, position=left, material=marble), model(corners, position=right, material=marble), view=leaves()), label="Places that are not found", code='"property list uchar float texcoord"',
                   caption="It is written here as MeshLab lays it out, with a place on the drawing for each corner of a face. The places are not looked for, so all of the leaf wears one dot of its drawing."),
        kit.figure(pair(group(model(dressed, material=marble), gilded, position=left), model(parts, position=right, material=BARE), view=leaves()), label="Two things in one file", code="solids.read(file)",
                   caption=f"The file holds a leaf of marble and a gilded pin through it, by two names. One mesh of {counted(parts)[1]:,} triangles comes of them, and takes one material."),
    ]
    return box(kit.section("What is guessed, and wrongly", kit.comparison(*guessed), minor=True, note="A unit, a way up and a side that is out."),
               kit.section("What is dropped", kit.comparison(*dropped), minor=True, note="It is in the file, and is not handed on."), gap=22)


SIZE = 0.30                             # what each of the pieces is brought to


def at_corners(made) -> bytes:
    """A .ply that says for every face where on a drawing its three corners are, in MeshLab's layout."""
    head = ["ply", "format binary_little_endian 1.0", "comment written by a sketch in the layout of MeshLab", f"element vertex {len(made.points)}", *(f"property float {name}" for name in "xyz"),
            f"element face {len(made.triangles)}", "property list uchar int vertex_indices", "property list uchar float texcoord", "end_header\n"]
    where = places_on_drawing(made.points)
    upward = np.column_stack([where[:, 0], 1 - where[:, 1]])[made.triangles]
    faces = np.zeros(len(made.triangles), [("count", "u1"), ("corners", "<i4", 3), ("many", "u1"), ("places", "<f4", 6)])
    faces["count"], faces["corners"], faces["many"], faces["places"] = 3, made.triangles, 6, upward.reshape(-1, 6)
    return "\n".join(head).encode() + made.points.astype("<f4").tobytes() + faces.tobytes()


def refusals(shelf: Shelf) -> Element:
    """Files that are not read, how each begins, and the words that are raised, caught as they came."""
    made = leaf()
    small = made.kept(np.arange(60))
    whole = writers.stl(small.points, small.triangles)
    squeezed = writers.glb(small.points, small.triangles)
    long = struct.unpack_from("<I", squeezed, 12)[0]
    said = json.loads(squeezed[20:20 + long])
    said["meshes"][0]["primitives"][0]["extensions"], said["extensionsRequired"] = {"KHR_draco_mesh_compression": {"bufferView": 0, "attributes": {"POSITION": 0}}}, ["KHR_draco_mesh_compression"]
    page = json.dumps(said).encode()
    page += b" " * (-len(page) % 4)
    squeezed = struct.pack("<4sII", b"glTF", 2, 20 + len(page) + len(squeezed) - 20 - long) + struct.pack("<I4s", len(page), b"JSON") + page + squeezed[20 + long:]
    tried = {
        "left.ply": (shelf.left.read_bytes(), "a scan, before anybody joined its points"),
        "cut.stl": (whole[:-700], "a download that broke off"),
        "squeezed.glb": (squeezed, "a file made small for a web page"),
        "stone.fbx": (b"Kaydara FBX Binary  \x00\x1a\x00", "another program's own kind"),
        "page.glb": (b"<!DOCTYPE html><title>404</title>", "the page that said it was not there"),
        "comma.obj": (b"v 0,1 0,2 0,3\nv 1 0 0\nv 0 1 0\nf 1 2 3\n", "decimals as half of Europe writes them"),
        "pointer.stl": (b"version https://git-lfs.github.com/spec/v1\noid sha256:4d7a\nsize 8124\n", "what a repository keeps in the place of a large file"),
    }
    rows = []
    for name, (data, what) in tried.items():
        try:
            shelf.read(name, data)
            words = "is read"
        except ValueError as problem:
            words = str(problem)
        rows.append((text(name, font_weight=700), what, text(data[:12].hex(" "), classes="mono"), text(words, color=RED)))
    return kit.table(rows, heads=("file", "what it is", "how it begins", "the words it is refused in"), left=[1, 2, 3], grid_template_columns="110px 1.1fr 260px 1.9fr")


def wrong(shelf: Shelf) -> Element:
    return box(faults(shelf), kit.section("What is refused, and in what words", refusals(shelf), minor=True, code="except ValueError as problem"), gap=22)
