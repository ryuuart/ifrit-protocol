"""The sketch's own writers: one surface as a .glb, an .obj, an .stl or a .ply, each with all that the kind of file has a place for.

``sigil.solids`` reads the four and writes none. What is given here is numbers in rows, a row a point.
"""

import json
import struct

import numpy as np

COLUMNS = {"places": ("x", "y", "z"), "normals": ("nx", "ny", "nz"), "colors": ("red", "green", "blue", "alpha"), "on_texture": ("s", "t")}


def ply(points, triangles=(), *, normals=None, on_texture=None, colors=None, more=None, binary: bool = True, comment: str = "") -> tuple[bytes, bytes, bytes]:
    """A table of points whose head names its columns, and a list of faces: head, points and faces apart. Colours are bytes."""
    # A file counts a texture from its foot, and a mesh from its top.
    upward = None if on_texture is None else np.column_stack([on_texture[:, 0], 1 - on_texture[:, 1]])
    given = {"places": points, "normals": normals, "colors": colors, "on_texture": upward}
    held = {name: np.asarray(values)[:, place].astype("u1" if lane == "colors" else "<f4")
            for lane, values in given.items() if values is not None for place, name in enumerate(COLUMNS[lane][:np.shape(values)[1]])}
    held |= {name: np.asarray(values).astype("<f4") for name, values in (more or {}).items()}
    table = np.rec.fromarrays(list(held.values()), names=list(held))
    head = ["ply", f"format {'binary_little_endian' if binary else 'ascii'} 1.0", *([f"comment {comment}"] if comment else []), f"element vertex {len(points)}",
            *(f"property {'uchar' if column.dtype == 'u1' else 'float'} {name}" for name, column in held.items())]
    faces = np.rec.fromarrays([np.full(len(triangles), 3, "u1"), *np.reshape(triangles, (-1, 3)).astype("<u4").T], names="count, a, b, c")
    if len(faces):
        head += [f"element face {len(faces)}", "property list uchar uint vertex_indices"]
    return "\n".join([*head, "end_header\n"]).encode(), rows(table, binary), rows(faces, binary)


def rows(table, binary: bool) -> bytes:
    """The rows of a table as the numbers' own bytes, or as a line of decimals each, six digits to a number."""
    if binary:
        return table.tobytes()
    return "".join(" ".join(f"{value:g}" for value in row) + "\n" for row in table.tolist()).encode()


def obj(points, triangles, *, normals=None, on_texture=None, colors=None, stuff: str = "", name: str = "") -> bytes:
    """Lines of text: a ``v`` for a place, a ``vt`` and a ``vn``, and an ``f`` for a face, whose corners name one of each."""
    lines = [*([f"mtllib {stuff}.mtl", f"usemtl {stuff}"] if stuff else []), *([f"o {name}"] if name else [])]
    tail = [""] * len(points) if colors is None else [" " + " ".join(f"{part / 255:.4g}" for part in color[:3]) for color in np.asarray(colors).tolist()]
    lines += [f"v {x:.6g} {y:.6g} {z:.6g}{said}" for (x, y, z), said in zip(np.asarray(points).tolist(), tail)]
    if on_texture is not None:
        lines += [f"vt {u:.5g} {1 - v:.5g}" for u, v in np.asarray(on_texture).tolist()]
    if normals is not None:
        lines += [f"vn {x:.4g} {y:.4g} {z:.4g}" for x, y, z in np.asarray(normals).tolist()]
    each = {(False, False): "{0}", (True, False): "{0}/{0}", (False, True): "{0}//{0}", (True, True): "{0}/{0}/{0}"}[on_texture is not None, normals is not None]
    lines += ["f " + " ".join(each.format(corner) for corner in face) for face in (np.asarray(triangles) + 1).tolist()]
    return "\n".join([*lines, ""]).encode()


def stl(points, triangles, *, spare: int = 0) -> bytes:
    """Fifty bytes to a triangle: which way it faces, its three corners written out, and two bytes that some programs put a colour in."""
    corners = np.asarray(points)[triangles].astype("<f4")
    across = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    facets = np.zeros(len(corners), [("normal", "<f4", 3), ("corners", "<f4", (3, 3)), ("spare", "<u2")])
    facets["normal"], facets["corners"], facets["spare"] = across / np.maximum(np.linalg.norm(across, axis=1, keepdims=True), 1e-20), corners, spare
    return b"cut from a carving".ljust(80) + struct.pack("<I", len(facets)) + facets.tobytes()


def glb(points, triangles, *, normals=None, on_texture=None, colors=None, stuff: dict | None = None, picture: bytes = b"", name: str = "", place=(0, 0, 0)) -> bytes:
    """A page of JSON that says what each stretch of the bytes after it holds, how it stands and what it is made of."""
    views, lanes, held = [], [], bytearray()

    def stretch(data: bytes) -> int:
        views.append({"buffer": 0, "byteOffset": len(held), "byteLength": len(data)})
        held.extend(data + bytes(-len(data) % 4))
        return len(views) - 1

    def lane(values, kind: int, shape: str, **said) -> int:
        lanes.append({"bufferView": stretch(values.tobytes()), "componentType": kind, "count": len(values), "type": shape, **said})
        return len(lanes) - 1

    points = np.asarray(points, "<f4")
    attributes = {"POSITION": lane(points, 5126, "VEC3", min=points.min(0).tolist(), max=points.max(0).tolist())}
    if normals is not None:
        attributes["NORMAL"] = lane(np.asarray(normals, "<f4"), 5126, "VEC3")
    if on_texture is not None:
        attributes["TEXCOORD_0"] = lane(np.asarray(on_texture, "<f4"), 5126, "VEC2")
    if colors is not None:
        # A colour is light here, and not the sRGB that a picture holds.
        share = np.asarray(colors)[:, :3] / 255
        light = np.where(share <= 0.04045, share / 12.92, ((share + 0.055) / 1.055) ** 2.4)
        attributes["COLOR_0"] = lane(np.column_stack([light, np.ones(len(light))]).astype("<f4"), 5126, "VEC4")
    part = {"attributes": attributes, "indices": lane(np.asarray(triangles, "<u4").ravel(), 5125, "SCALAR")}
    document = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
                "nodes": [{"mesh": 0, "name": name, "translation": [float(at) for at in place]}], "meshes": [{"primitives": [part]}]}
    if stuff:
        part["material"], document["materials"] = 0, [stuff]
    if picture:
        document |= {"images": [{"bufferView": stretch(picture), "mimeType": "image/png"}], "textures": [{"source": 0}]}
    document |= {"accessors": lanes, "bufferViews": views, "buffers": [{"byteLength": len(held)}]}
    page = json.dumps(document).encode()
    page += b" " * (-len(page) % 4)
    return (struct.pack("<4sII", b"glTF", 2, 28 + len(page) + len(held)) + struct.pack("<I4s", len(page), b"JSON") + page
            + struct.pack("<I4s", len(held), b"BIN\0") + bytes(held))
