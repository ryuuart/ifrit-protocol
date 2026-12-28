"""One leaf as text and as bytes: how much room each takes, one point of it three ways, and what six digits come to far from the origin."""

from os.path import commonprefix

import numpy as np

from sigil import kit
from sigil.elements import Element, box, span, text

from mesh_codecs import writers
from mesh_codecs.drawing import ASH, FAINT, INK, PAPER, RED
from mesh_codecs.leaf import leaf, places_on_drawing
from mesh_codecs.pictures import picture, plain
from mesh_codecs.shelf import Shelf, weighed

HIGH = 300
FAR = 1000.0, 0.0, 0.0                  # a site's own corner, a kilometre from the stone
MAPPED = 500_000.0, 120.0, 4_649_776.0  # and the grid of a map
NAMES = "x", "y", "z", "nx", "ny", "nz", "s", "t"


def bars(sizes: dict) -> Element:
    """The files one over the other, each as long as it is large: its points, and in grey its triangles."""
    largest = max(map(sum, sizes.values()))
    white = {"position": "absolute", "top": 2, "color": PAPER, "font_size": 12, "font_weight": 500}
    return box(*(box(
        kit.meter((points / largest, faces / largest), bar=(RED if name.endswith("bytes") else INK, ASH), track=False),
        text(name, left=7, **white), text(weighed(points + faces), right=f"{100 - 100 * (points + faces) / largest}%", padding_right=7, **white),
        position="relative") for name, (points, faces) in sizes.items()), gap=6)


def three_ways(rows, text_file, bytes_file) -> Element:
    """The point that text moves furthest, as it was, and as it stands in either file."""
    said = np.loadtxt(text_file[1].decode().splitlines())
    moved = np.linalg.norm(said[:, :3] - rows[:, :3], axis=1)
    point = int(moved.argmax())
    words, wide = text_file[1].decode().splitlines()[point].split(), 4 * len(NAMES)
    held = bytes_file[1][point * wide:][:wide]

    def digits(value: float, written: str) -> Element:
        """A number as it was made, in ink as far as the text has it."""
        whole = f"{value:.9f}"
        kept = len(commonprefix([whole, written]))
        return text(whole[:kept], span(whole[kept:], color=FAINT))

    return kit.table(
        [("As made", *map(digits, rows[point].tolist(), words), "64"),
         ("As text", *words, f"{len(' '.join(words)) + 1}"),
         ("As bytes", *(held[at:at + 4].hex(" ") for at in range(0, wide, 4)), f"{wide}")],
        heads=(f"point {point:,}", *NAMES, "bytes"), classes="mono", grid_template_columns=f"90px repeat({len(NAMES)}, 1fr) 46px")


def farthest(points, start, kind: str) -> float:
    """How far the worst of the points is moved by being written, in millimetres, where they are counted from a place that far off."""
    there = np.asarray(points, "f8") + start
    if kind == "text":
        back = np.array([[float(f"{value:g}") for value in row] for row in there[::16].tolist()])
        there = there[::16]
    else:
        back = there.astype(kind).astype("f8")
    return float(np.linalg.norm(back - there, axis=1).max() * 1000)


def millimetres(value: float) -> str:
    return "0" if value < 1e-8 else f"{value * 1000:.2f} \N{MICRO SIGN}m" if value < 0.01 else f"{value:.2f} mm" if value < 10 else f"{value / 1000:.2f} m" if value >= 100 else f"{value:.0f} mm"


def written(shelf: Shelf) -> Element:
    made = leaf()
    lanes = {"normals": made.normals, "on_texture": places_on_drawing(made.points)}
    upward = np.column_stack([lanes["on_texture"][:, 0], 1 - lanes["on_texture"][:, 1]])
    files = [writers.ply(made.points, made.triangles, **lanes, binary=binary) for binary in (False, True)]
    many = 12 * len(made.triangles)                         # what three numbers to a triangle take, of four bytes each
    lines = writers.obj(made.points, made.triangles, **lanes)
    faces = len(lines) - lines.index(b"\nf ")
    blob = len(writers.glb(made.points, made.triangles, **lanes))
    sizes = {".obj": (len(lines) - faces, faces), ".ply, text": (len(files[0][0] + files[0][1]), len(files[0][2])), ".stl": (0, len(writers.stl(made.points, made.triangles))),
             ".glb": (blob - many, many), ".ply, bytes": (len(files[1][0] + files[1][1]), len(files[1][2]))}
    starts = {"the leaf's own foot": (0, 0, 0), "the corner of a site, 1 km off": FAR, "the grid of a map, 4,650 km off": MAPPED}
    table = [(name, *(millimetres(farthest(made.points, start, kind)) for kind in ("text", "f4", "f8"))) for name, start in starts.items()]

    def shown(start, binary: bool, name: str, label: str, caption: str) -> Element:
        mesh = shelf.read(f"{name}.ply", b"".join(writers.ply(made.points + start, made.triangles, binary=binary)), crease_angle="50deg")
        return kit.figure(picture(plain(mesh, position=tuple(-part for part in start)), height=HIGH), label=label, code=f'"{1000.0636 if start[0] else 0.0636:{"g" if not binary else ".7g"}} ..."' if not binary else "4 bytes a number", caption=caption)

    return kit.columns(
        box(kit.section("What it weighs", bars(sizes), text(f"The same places, normals and places on a texture, but in the .stl, which has room for neither. In grey, the triangles. A .ply takes {sum(sizes['.ply, bytes']) / sum(sizes['.ply, text']):.0%} of its room as bytes.", classes="caption"), minor=True, code="binary=True"),
            kit.section("What six digits come to", kit.table(table, heads=("counted from", "text", "4 bytes", "8 bytes"), marked=1), minor=True, note="How far the worst point is moved."), gap=22),
        box(kit.comparison(
            shown((0, 0, 0), False, "near", "Text, from its own foot", "Six digits are fine here, and to a printer they are too many."),
            shown(FAR, False, "site", "Text, from the site's corner", "The same six are spent on the kilometre. What is left is a step of ten millimetres."),
            shown(FAR, True, "site_bytes", "Bytes, from there", "Four bytes hold seven digits, and the stone is whole. On a map's grid it would be flat, and in steps of 31 mm."))),
        box(kit.section("The point that text moves furthest", three_ways(np.column_stack([made.points, made.normals, upward]), *files), minor=True, note="In grey, the digits that text rounds off."), grid_column="1 / -1"),
        spans=(5, 7, 12))
