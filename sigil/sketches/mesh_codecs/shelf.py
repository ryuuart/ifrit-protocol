"""The five files the stone is in, as five programs left them: each made here, written to a folder and known from then on by what is read back."""

from pathlib import Path

import numpy as np

from sigil import solids
from sigil.world import Mesh

from mesh_codecs import writers
from mesh_codecs.charts import charted
from mesh_codecs.skin import Skin, areas
from mesh_codecs.stone import pieces, whole

DOTS = 15000                            # points of the piece that is only a cloud
LOST = 0.0010                           # how deep under the old surface a place lies that the break laid bare
SCANNER = -0.45, 0.25, 0.85             # which way it was looked at from: what faces away was never seen


def scanned(made: Skin, count: int, seed: int = 3):
    """Points strewn over what a scanner sees of a surface, as many as an area shows it, and how much light each sent back."""
    chance, way = np.random.default_rng(seed), np.array(SCANNER) / np.linalg.norm(SCANNER)
    shown = areas(made.points, made.triangles) * np.clip(made.normals[made.triangles].mean(1) @ way, 0, 1)
    picked = made.triangles[np.searchsorted(np.cumsum(shown), (np.arange(count) + chance.uniform(0, 1, count)) / count * shown.sum()).clip(0, len(shown) - 1)]
    shares = chance.dirichlet((1, 1, 1), count)[..., None]
    points, normals = ((values[picked] * shares).sum(1) for values in (made.points, made.normals))
    return points, np.clip(normals @ way / np.linalg.norm(normals, axis=1), 0, 1) ** 1.5


def faced(points, near: int = 12):
    """Which way each point of a scan faces, as a scanner's program has to guess it: square to the plane through its nearest, and toward the scanner."""
    ways = []
    for some in np.array_split(points, max(len(points) // 500, 1)):
        square = (some ** 2).sum(1)[:, None] - 2 * some @ points.T + (points ** 2).sum(1)
        round_it = points[np.argpartition(square, near, axis=1)[:, :near + 1]]
        round_it = round_it - round_it.mean(1, keepdims=True)
        ways.append(np.linalg.eigh(np.einsum("nki,nkj->nij", round_it, round_it))[1][:, :, 0])
    ways = np.concatenate(ways)
    return ways * np.where(ways @ SCANNER < 0, -1, 1)[:, None]


def lying(points):
    """The same places with z up, as a mill or a printer has them, in millimetres."""
    return 1000 * np.column_stack([points[:, 0], -points[:, 2], points[:, 1]])


class Shelf:
    """The folder and what is in it. A file is written once, the first time that it is asked for."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        foot, right, crown = (charted(made, whole().outside(made.points) < -LOST) for made in (pieces()[name] for name in ("foot", "right", "crown")))
        volute, left = pieces()["volute"], pieces()["left"]
        (points, triangles, normals), on_sheet = foot
        self.foot = self.save("foot.glb", writers.glb(points - (0, 0.12, 0), triangles, normals=normals, on_texture=on_sheet, name="Foot", place=(0, 0.12, 0),
                                                      stuff={"name": "Marble", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.6}}))
        (points, triangles, normals), on_sheet = right
        self.right = self.save("right.obj", writers.obj(points, triangles, normals=normals, on_texture=on_sheet, stuff="marble"))
        (points, triangles, normals), on_sheet = crown
        self.crown = self.save("crown.ply", b"".join(writers.ply(points, triangles, normals=normals, on_texture=on_sheet)))
        self.volute = self.save("volute.stl", writers.stl(lying(volute.points), volute.triangles))
        points, back = scanned(left, DOTS)
        self.left = self.save("left.ply", b"".join(writers.ply(points, normals=faced(points), more={"intensity": back}, comment="written by a sketch as a scanner would")))

    def save(self, name: str, data: bytes) -> Path:
        """A file of the folder with these bytes in it."""
        file = self.folder / name
        file.write_bytes(data)
        return file

    def read(self, name: str, data: bytes, **asked) -> Mesh:
        """What the library makes of these bytes under that name."""
        return solids.read(self.save(name, data), **asked)


def counted(mesh: Mesh) -> tuple[int, int]:
    """How many points and how many triangles a mesh has. It keeps them in one tuple without names."""
    positions, _, _, indices = mesh.measures
    return len(positions), len(indices) // 3


def weighed(size: float) -> str:
    """A number of bytes as a person says it."""
    return f"{size / 1e6:.1f} MB" if size >= 1e6 else f"{size / 1e3:.0f} KB" if size >= 1e4 else f"{size:,.0f} B"
