"""The sketch's own readers, for what ``sigil.solids.read`` leaves in a file: points with no faces, every column by its name, and colours."""

import json
import struct
from pathlib import Path
from typing import NamedTuple

import numpy as np

KINDS = {"char": "i1", "uchar": "u1", "short": "i2", "ushort": "u2", "int": "i4", "uint": "u4", "float": "f4", "double": "f8",
         "int8": "i1", "uint8": "u1", "int16": "i2", "uint16": "u2", "int32": "i4", "uint32": "u4", "float32": "f4", "float64": "f8"}


class Table(NamedTuple):
    """The points of a file as its head names their columns, and that head as it is written."""

    head: str
    columns: dict[str, np.ndarray]

    def lane(self, *names: str):
        """Some columns side by side."""
        return np.column_stack([self.columns[name] for name in names])


def read_points(file: Path) -> Table:
    """The table of points of a .ply in text or in bytes, either end first. The faces after it, if there are any, are not read."""
    data = file.read_bytes()
    head, _, body = data.partition(b"end_header\n")
    head = head.decode("ascii")
    points = head[head.index("element vertex"):]
    points = points[:points.find("element", 7)] if "element" in points[7:] else points
    count = int(points.split()[2])
    named = [line.split()[1:] for line in points.splitlines() if line.startswith("property")]
    if "format ascii" in head:
        rows = np.loadtxt(body.decode("ascii").splitlines()[:count], ndmin=2)
        return Table(head, {name: rows[:, place] for place, (_, name) in enumerate(named)})
    order = ">" if "big_endian" in head else "<"
    table = np.frombuffer(body, [(name, order + KINDS[kind]) for kind, name in named], count)
    return Table(head, {name: table[name] for _, name in named})


class Dress(NamedTuple):
    """What a file says of its surface besides its shape: where each colour is, the colour as a picture has it from 0 to 1, and its material."""

    places: np.ndarray
    colors: np.ndarray
    stuff: dict


def encoded(light):
    """Amounts of light as the numbers that a picture holds for them."""
    light = np.asarray(light)
    return np.where(light <= 0.0031308, 12.92 * light, 1.055 * light ** (1 / 2.4) - 0.055)


def dress_of(file: Path) -> Dress | None:
    """The colours a .glb, an .obj or a .ply gives its points, and what the .glb says it is made of. An .stl has neither."""
    if file.suffix == ".ply":
        table = read_points(file)
        return Dress(table.lane("x", "y", "z"), table.lane("red", "green", "blue") / 255, {})
    if file.suffix == ".obj":
        rows = np.array([line.split()[1:] for line in file.read_text(encoding="utf-8").splitlines() if line.startswith("v ")], float)
        return Dress(rows[:, :3], rows[:, 3:6], {})
    if file.suffix == ".glb":
        data = file.read_bytes()
        long = struct.unpack_from("<I", data, 12)[0]
        said, start = json.loads(data[20:20 + long]), 28 + long
        attributes = said["meshes"][0]["primitives"][0]["attributes"]

        def lane(name: str, wide: int):
            accessor = said["accessors"][attributes[name]]
            return np.frombuffer(data, "<f4", accessor["count"] * wide, start + said["bufferViews"][accessor["bufferView"]]["byteOffset"]).reshape(-1, wide)

        return Dress(lane("POSITION", 3), encoded(lane("COLOR_0", 4)[:, :3]), said["materials"][0]["pbrMetallicRoughness"])
    return None
