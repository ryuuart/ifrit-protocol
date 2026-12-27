"""A mark, a work and a matter put together, and what comes of it: a body in a scene, and a section through it."""

from functools import cache
from typing import NamedTuple

import numpy as np

from sigil import Path
from sigil.world import Material, Mesh, group, material, model

from .field import Field, disc, field, sheet, sides, sky
from .matters import Cut, Laid, Matter, Surface, bare
from .works import Work

__all__ = ["Worked", "worked"]


class Worked(NamedTuple):
    """What came of a mark, a work and a matter. The first three are of the cut alone, and another matter in it finds them made."""

    cut: Cut
    face: Mesh
    rim: Mesh
    material: Material
    around: Material                            # of its sides
    surface: Surface

    @property
    def level(self) -> np.ndarray:
        """The top of whatever is laid over the matter, or of the matter."""
        return self.cut.heights if self.surface.level is None else self.surface.level

    def body(self, **placed):
        """It in a scene, facing the viewer until it is turned."""
        return group(model(self.face, material=self.material), model(self.rim, material=self.around), **placed)

    def through(self, height: float, count: int = 600) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Places across it at one height, how high the matter is at each, and the top of what is laid over it."""
        rows, columns = self.cut.heights.shape
        row = min(rows - 1, max(0, round((0.5 - height / self.cut.at.high) * rows)))
        at = np.linspace(0, columns - 1, min(count, columns)).round().astype(int)
        return self.cut.at.x[row, at], self.cut.heights[row, at], self.level[row, at]


@cache
def drawn(mark: str, wide: float, high: float, density: float, seed: int) -> Field:
    return field(Path.from_svg(mark), wide, high, density, seed=seed)


@cache
def cut_of(mark: str, work: Work, wide: float, high: float, density: float, seed: int) -> Cut:
    at = drawn(mark, wide, high, density, seed)
    heights = work(at)
    return Cut(at, heights, sky(heights, density))


@cache
def faces(mark: str, work: Work, wide: float, high: float, density: float, seed: int, thick: float, every: int, radius: float) -> tuple[Mesh, Mesh]:
    made = cut_of(mark, work, wide, high, density, seed)
    return skins(made.at, made.heights, thick, every, radius)


def skins(at: Field, heights: np.ndarray, thick: float, every: int, radius: float) -> tuple[Mesh, Mesh]:
    if radius:
        return disc(at, heights, radius, every), sides(at, heights, thick, radius=radius)
    return sheet(at, heights, every), sides(at, heights, thick)


def worked(mark: Path, work: Work, matter: Matter, laid: Laid = bare, *, size: tuple[float, float] = (1.2, 1.2), density: float = 300,
           thick: float = 0.3, every: int = 3, radius: float = 0, seed: int = 1) -> Worked:
    """A mark in a sheet of a matter, worked, and something laid in it. Any of the four goes with any of the rest."""
    # A path is no key of a dict. What it is as SVG is one, and two marks drawn alike are one mark.
    return kept(mark.to_svg(), work, matter, laid, size, density, thick, every, radius, seed)


@cache
def kept(mark: str, work: Work, matter: Matter, laid: Laid, size: tuple[float, float], density: float, thick: float, every: int, radius: float,
         seed: int) -> Worked:
    made = cut_of(mark, work, *size, density, seed)
    surface = laid(made, matter(made))
    if surface.level is None:
        meshes = faces(mark, work, *size, density, seed, thick, every, radius)
    else:
        meshes = skins(made.at, surface.level, thick, every, radius)
    told = surface.material(made)
    around = material(color_texture=told.color_texture, metallic=at_rim(surface.metal), roughness=min(1, at_rim(surface.rough) + 0.12), specular=0.3)
    return Worked(made, *meshes, told, around, surface)


def at_rim(amount: np.ndarray | float) -> float:
    """What a surface says at the rim of its face, in the middle of one side."""
    return float(amount[len(amount) // 2, 3]) if np.ndim(amount) else amount
