"""The five files the stone is in, as five programs left them: each made here, written to a folder and known from then on by what is read back."""

from pathlib import Path

import numpy as np

from sigil import solids
from sigil.world import Mesh

from mesh_codecs import writers
from mesh_codecs.skin import Skin, areas
from mesh_codecs.stone import pieces
from mesh_codecs.weather import flat_places

DOTS = 15000                            # points of the piece that is only a cloud
SCANNER = -0.45, 0.25, 0.85             # which way it was looked at from: what faces away was never seen


def scanned(made: Skin, count: int, seed: int = 3):
    """Points strewn over what a scanner sees of a surface, as many as an area shows it, and how much light each sent back."""
    chance, way = np.random.default_rng(seed), np.array(SCANNER) / np.linalg.norm(SCANNER)
    shown = areas(made.points, made.triangles) * np.clip(made.normals[made.triangles].mean(1) @ way, 0, 1)
    picked = made.triangles[np.searchsorted(np.cumsum(shown), (np.arange(count) + chance.uniform(0, 1, count)) / count * shown.sum()).clip(0, len(shown) - 1)]
    shares = chance.dirichlet((1, 1, 1), count)[..., None]
    points, normals = ((values[picked] * shares).sum(1) for values in (made.points, made.normals))
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    return points, normals, np.clip(normals @ way, 0, 1) ** 1.5


def lying(points):
    """The same places with z up, as a mill or a printer has them, in millimetres."""
    return 1000 * np.column_stack([points[:, 0], -points[:, 2], points[:, 1]])


class Shelf:
    """The folder and what is in it. A file is written once, the first time that it is asked for."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        stone = pieces()
        foot, right, crown, volute, left = (stone[name] for name in ("foot", "right", "crown", "volute", "left"))
        self.foot = self.save("foot.glb", writers.glb(foot.points - (0, 0.12, 0), foot.triangles, normals=foot.normals, on_texture=flat_places(foot.points), name="Foot",
                                                      place=(0, 0.12, 0), stuff={"name": "Marble", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.6}}))
        self.right = self.save("right.obj", writers.obj(right.points, right.triangles, normals=right.normals, on_texture=flat_places(right.points), stuff="marble"))
        self.crown = self.save("crown.ply", b"".join(writers.ply(crown.points, crown.triangles, normals=crown.normals, on_texture=flat_places(crown.points))))
        self.volute = self.save("volute.stl", writers.stl(lying(volute.points), volute.triangles))
        points, normals, back = scanned(left, DOTS)
        self.left = self.save("left.ply", b"".join(writers.ply(points, normals=normals, more={"intensity": back}, comment="scan 2 of 2, held elsewhere")))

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
