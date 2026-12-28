"""What each kind of file holds of one leaf, and what of that is handed on: four pictures and the table under them."""

import numpy as np

from sigil import kit, solids
from sigil.elements import Element, box, text
from sigil.world import model

from mesh_codecs import writers
from mesh_codecs.dyed import dyed, matched
from mesh_codecs.leaf import colors, leaf, places_on_drawing
from mesh_codecs.pictures import BARE, leaf_view, plain
from mesh_codecs.readers import dress_of, encoded
from mesh_codecs.room import lit
from mesh_codecs.shelf import Shelf, counted, weighed
from mesh_codecs.skin import Skin

HIGH, WIDE = 430, 325
KINDS = "glb", "obj", "stl", "ply"
GILT = {"name": "Gilding", "pbrMetallicRoughness": {"metallicFactor": 0.85, "roughnessFactor": 0.34, "baseColorFactor": [1.0, 0.70, 0.29, 1]}}


def written(kind: str, made: Skin, lanes: dict | None = None, **said) -> bytes:
    """A surface as a file of a kind, with whatever lanes it is given that the kind has a place for."""
    lanes = lanes or {}
    if kind == "stl":
        return writers.stl(made.points, made.triangles, **said)
    if kind == "ply":
        return b"".join(writers.ply(made.points, made.triangles, **lanes))
    return getattr(writers, kind)(made.points, made.triangles, **lanes, **said)


def lanes_of(made: Skin, colored) -> dict:
    """All that is known of the leaf at its points."""
    return {"normals": made.normals, "on_texture": places_on_drawing(made.points), "colors": colored}


def as_it_says(file, mesh):
    """A leaf dressed as its own file says, read here, since the library hands on the shape alone."""
    dress = dress_of(file)
    if dress is None:                                       # an .stl says which way each facet faces, and no more
        return model(solids.read(file, crease_angle=0), material=BARE)
    tint = tuple(encoded(dress.stuff.get("baseColorFactor", (1, 1, 1))[:3]).tolist())
    return dyed(mesh, matched(dress.places, dress.colors, mesh), stuff={"color": tint, "roughness": dress.stuff.get("roughnessFactor", 0.6), "metallic": dress.stuff.get("metallicFactor", 0)})


def halves(left, right) -> Element:
    """Two scenes that are one view, the first seen at the left of a line and the second at its right."""
    seen = dict(target=(0.0, 0.10, 0.02), reach=0.17, floor=0.0, turned=0.2)
    half = WIDE // 2 + 0.5
    return box(
        lit(left, view=leaf_view(), **seen),
        box(box(lit(right, view=leaf_view(), **seen), position="absolute", top=0, left=-half, width=WIDE, height=HIGH),
            position="absolute", top=0, left=half, width=half, height=HIGH, overflow="hidden"),
        box(position="absolute", top=0, left=half - 0.5, width=1, height=HIGH, background=kit.PALETTE.warm),
        text("in the file", classes="in_picture", left=10, top=8), text("as it is read", classes="in_picture", right=10, top=8),
        classes="picture", width=WIDE, height=HIGH)


def pictures(shelf: Shelf) -> tuple[Element, dict]:
    """The leaf from each kind of file, half of it as the file says and half as solids.read has it, and what was read."""
    made, lanes = leaf(), lanes_of(leaf(), colors())
    more = {"glb": {"stuff": GILT, "name": "Leaf"}, "obj": {"stuff": "marble", "name": "Leaf"}}
    files = {kind: shelf.save(f"leaf.{kind}", written(kind, made, lanes, **more.get(kind, {}))) for kind in KINDS}
    meshes = {kind: solids.read(file) for kind, file in files.items()}
    captions = {
        "glb": "It has a colour at each point, as light, and a material with its numbers. This one is gilding: a metal, and smooth.",
        "obj": "Its colours are three more numbers behind each place, which no standard says. The material is a name in another file.",
        "stl": "It has triangles, each with its own three corners and the way it faces. Two bytes to each are spare, and some programs put a colour there.",
        "ply": "Its colours are three columns of bytes, for whoever knows them by their names."}
    figures = [kit.figure(halves(as_it_says(files[kind], meshes[kind]), plain(meshes[kind])), label=f"leaf.{kind}", caption=captions[kind]) for kind in KINDS]
    return kit.comparison(*figures), {kind: (files[kind], meshes[kind]) for kind in KINDS}


def crossing(shelf: Shelf, read: dict) -> Element:
    """Every property against every kind. What is red was found by writing a file with it and one without, and having the same mesh of both."""
    made = leaf()
    patch = made.kept(np.arange(300))
    lanes = lanes_of(patch, np.full((len(patch.points), 3), 90))
    here = {"file": lambda words: text(words), "left": lambda words: text(words, classes="is_left"), "none": lambda _="": text("\N{EM DASH}", classes="is_none")}

    def told_apart(kind: str, lane: str, base: dict, /, **more) -> bool:
        """Whether what is read is another mesh once the file says one thing more."""
        without = {each: values for each, values in base.items() if each != lane}
        one, other = (shelf.read(f"one.{kind}", written(kind, patch, given, **said)) for given, said in ((without, {}), (base, more)))
        return one.measures != other.measures

    def cell(kind: str, lane: str, words: str, /, **more):
        return here["file" if told_apart(kind, lane, lanes, **more) else "left"](words)

    # A facet that says it faces another way than its corners do is read as the same facet.
    true = writers.stl(patch.points, patch.triangles)
    false = bytearray(true)
    for facet in range(len(patch.triangles)):
        false[84 + 50 * facet:96 + 50 * facet] = np.array([0, 1, 0], "<f4").tobytes()
    facets = "left" if shelf.read("one.stl", true).measures == shelf.read("one.stl", bytes(false)).measures else "file"
    five = shelf.read("five.obj", b"v 0 0 0\nv 1 0 0\nv 1 1 0\nv .5 1.5 0\nv 0 1 0\nf 1 2 3 4 5\n")

    held, points = len(made.triangles), f"{len(made.points):,}"
    read_points = {kind: counted(mesh)[0] for kind, (_, mesh) in read.items()}
    rows = [
        ("places", *(here["file"](words) for words in (f"{points}, 4 bytes a number", f"{points}, as digits", f"{3 * held:,}, each corner by itself", f"{points}, bytes or digits"))),
        ("read as", *(here["file"](f"{read_points[kind]:,} points") for kind in KINDS)),
        ("faces", here["file"]("triangles"), here["file"](f"any number of corners: 5 are read as {counted(five)[1]} triangles"), here["file"]("triangles"), here["file"]("any number of corners")),
        ("which way it faces", cell("glb", "normals", "at each point"), cell("obj", "normals", "at each corner"), here[facets]("one a facet, worked out anew"), cell("ply", "normals", "nx ny nz")),
        ("places on a texture", cell("glb", "on_texture", "TEXCOORD_0"), cell("obj", "on_texture", "vt"), here["none"](), cell("ply", "on_texture", "s t, u v or texture_u texture_v")),
        ("colour", cell("glb", "colors", "COLOR_0, as light"), cell("obj", "colors", "behind each v, by custom"), cell("stl", "", "two spare bytes, by custom", spare=0xFFFF), cell("ply", "colors", "red green blue, as in a picture")),
        ("its parts by name", cell("glb", "", "meshes and nodes", name="Leaf"), cell("obj", "", "o and g, over their faces", name="Leaf"), here["none"](), here["none"]()),
        ("what it is made of", cell("glb", "", "materials, with their drawings", stuff=GILT), cell("obj", "", "a name, in a .mtl beside it", stuff="marble"), here["none"](), here["none"]()),
        ("where it stands", cell("glb", "", "a node with a place, a turn and a scale", place=(0, 1, 0)), here["none"](), here["none"](), here["none"]()),
        ("its unit", here["file"]("the metre, by the standard"), here["none"](), here["none"](), here["none"]()),
        ("which way is up", here["file"]("y, by the standard"), here["none"](), here["none"](), here["none"]()),
        ("bytes", *(f"{weighed(read[kind][0].stat().st_size)}, {read[kind][0].stat().st_size / held:.0f} a triangle" for kind in KINDS)),
    ]
    return box(kit.table(rows, heads=("", *(f".{kind}" for kind in KINDS)), left=[1, 2, 3, 4], grid_template_columns="150px repeat(4, 1fr)"),
               text("Ink: in the file, and read. Red: in the file, and left there without a word. A dash: the kind has no place for it.", classes="caption"), gap=8)
