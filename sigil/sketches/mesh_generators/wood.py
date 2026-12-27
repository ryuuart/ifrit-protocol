"""Wood: a board drawn once, and where in it a body was.

The board is a sheet of rings that lie across it and fibres that run up it.
A body is given its places on the sheet from its own places in space, so its
grain goes straight through it, and a face is wild or quiet by how it was cut.
"""

from collections.abc import Sequence

import numpy as np

from sigil.compositor import shader
from sigil.curves import Curve
from sigil.world import Mesh, material, texture

BOARD = 24, 72                                  # centimetres across the rings and along the fibres, and past its edge there is no board

SAWN = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let along = uv.y * params.board.y;
    let level = uv.x * params.board.x;
    let across = level + 0.7 * noise(vec2(level * 0.22, along * 0.055)) + 0.12 * noise(vec2(level * 0.9 + 7.0, along * 0.21));
    let year = across / params.ring + 0.9 * noise(vec2(across * 1.3 / params.ring * 0.4, 3.0));
    let part = fract(year);
    let late = smoothstep(0.25, 0.96, part) * (1.0 - smoothstep(0.96, 1.0, part)) * (0.55 + 0.45 * chance(vec2(floor(year), 5.0)));
    let fibre = 0.6 * noise(vec2(level * 26.0, along * 0.7)) + 0.4 * noise(vec2(level * 61.0 + 9.0, along * 1.6));
    let broad = noise(vec2(across * 0.32 + 2.0, along * 0.03));
    let pore = smoothstep(0.80, 0.92, noise(vec2(level * 44.0 + 31.0, along * 1.9))) * params.pores;
    let deep = clamp(params.years * late + 0.34 * (fibre - 0.5) + 0.42 * (broad - 0.5) + 0.36, 0.0, 1.0);
    return vec4(mix(params.light.rgb, params.dark.rgb, deep) * (1.0 - 0.55 * pore), 1.0);
}
"""


def sawn_board(light: str, dark: str, *, ring: float, years: float, pores: float):
    return texture(shader(SAWN, light=light, dark=dark, ring=ring, years=years, pores=pores, board=BOARD), 2048, 1024)


BOXWOOD = material(color_texture=sawn_board("#dcb67c", "#b1803f", ring=0.26, years=0.42, pores=0), roughness=0.5, specular=0.6)
WALNUT = material(color_texture=sawn_board("#694530", "#2a1911", ring=0.42, years=0.62, pores=1), roughness=0.46, specular=0.35)


def placed(mesh: Mesh, across: np.ndarray, along: np.ndarray) -> Mesh:
    points, facing, _, indices = mesh.measures
    wide, long = BOARD
    return Mesh.triangles(points, indices, facing, np.stack([0.5 + across / wide, 0.5 + along / long], axis=1).tolist())


def grown(mesh: Mesh, fibres: str = "y", rings: Sequence[float] | None = (0.6, 0.8), pith: float | None = None) -> Mesh:
    """A mesh as if it were cut out of a tree whose trunk lay along one axis.

    ``rings`` is the way out from the middle of the tree, along the two
    other axes in their order. With a ``pith`` the middle is that far from
    the body, and its rings are round.
    """
    points = np.asarray(mesh.measures[0], float)
    way = "xyz".index(fibres)
    level = np.delete(points, way, axis=1)
    level = level - (level.max(axis=0) + level.min(axis=0)) / 2
    out = np.asarray(rings, float) / np.linalg.norm(rings)
    across = level @ out if pith is None else np.linalg.norm(level + pith * out, axis=1) - pith
    return placed(mesh, across, points[:, way] - (points[:, way].max() + points[:, way].min()) / 2)


def bent(mesh: Mesh, line: Curve, share: float = 1, round_it: float = 5) -> Mesh:
    """A mesh carried along a line as if it had been bent to it, its fibres along the whole way."""
    uvs = np.asarray(mesh.measures[2], float)
    return placed(mesh, (uvs[:, 1] - 0.5) * round_it, (uvs[:, 0] - 0.5) * share * line.length())
