"""A sheet of paint as something that light falls on: the maps of its material, and the mesh that casts and has an edge.

A normal map tells a surface how to be shaded and no more: with it alone paint
throws no shadow. So the sheet is a mesh as well, pushed out by the same
heights. The mesh says it faces straight out everywhere and the map says the
rest, or every slope would be counted twice.
"""

import numpy as np

from sigil import Image
from sigil.world import Material, Mesh, material, texture

from painted_fields.laying import Sheet, blurred, encoded

MAPS = {
    "height": "How high it stands, black to white over",
    "color_texture": "What it sends back",
    "normal_texture": "Which way it faces",
    "roughness_texture": "How dull it is, or looks where its ridges are too fine to see",
    "metallic_texture": "What of it is leaf",
    "clearcoat_texture": "Where a clear layer lies",
    "clearcoat_normal_texture": "Which way that faces",
    "clearcoat_roughness_texture": "How dull that is, where it sank in and where it has bloomed",
    "lead": "How much lead stops X-rays",
    "carbon": "Where carbon stops infrared",
    "glow": "What it gives back under ultraviolet",
}


def picture(field: np.ndarray) -> Image:
    """An array of shares, one to a cell or three, as an image of 256 levels."""
    rows, columns = field.shape[:2]
    pixels = np.full((rows, columns, 4), 255, np.uint8)
    pixels[..., :3] = np.round(np.clip(field if field.ndim == 3 else field[..., None], 0, 1) * 255)
    return Image.from_rgba8(columns, rows, pixels)


def slopes(height: np.ndarray, fine: float, soft: float) -> tuple[np.ndarray, np.ndarray]:
    down, across = np.gradient(blurred(height, soft * fine), 1 / fine)
    return down, across


def widened(rough: np.ndarray, height: np.ndarray, fine: float, soft: float, seen: float = 0.7) -> np.ndarray:
    """How dull a face looks whose ups and downs are finer than what is ``seen``: a shine is spread as wide as they turn it."""
    turns = sum(np.maximum(blurred(way * way, seen * fine) - blurred(way, seen * fine) ** 2, 0) for way in slopes(height, fine, soft))
    return (rough ** 4 + np.minimum(2 * turns, 0.3)) ** 0.25


def facing(height: np.ndarray, fine: float, soft: float = 0.35) -> np.ndarray:
    """A normal map worked out in full numbers and only then rounded, so that a gentle slope is no stair."""
    down, across = slopes(height, fine, soft)
    faces = np.dstack([-across, down, np.ones_like(across)])
    return faces / np.linalg.norm(faces, axis=2, keepdims=True) * 0.5 + 0.5


def maps(sheet: Sheet) -> dict[str, Image]:
    """All that the material is told, each by the word it is told by."""
    level = np.where(sheet.film > 0, sheet.level, sheet.height)
    return {
        "color_texture": picture(encoded(sheet.color)),
        "normal_texture": picture(facing(sheet.height, sheet.fine)),
        "roughness_texture": picture(widened(sheet.rough, sheet.height, sheet.fine, 0.35)),
        "metallic_texture": picture(sheet.metal),
        "clearcoat_texture": picture(sheet.coat),
        "clearcoat_normal_texture": picture(facing(level, sheet.fine, 0.5)),
        "clearcoat_roughness_texture": picture(widened(0.08 + 0.6 * sheet.haze, level, sheet.fine, 0.5)),
    }


def worn(told: dict[str, Image], **said) -> Material:
    """A material told all of it, each image at its own pixels."""
    return material(**{word: texture(image) for word, image in told.items()}, **said)


def body(sheet: Sheet, apart: float = 2.0, over: float | None = None) -> Mesh:
    """The sheet as a mesh with a point every few units, standing upright, its middle at the origin.

    With ``over``, only what stands higher than that is there: paint by itself, on whatever it is put.
    """
    columns, rows = round(sheet.wide / apart) + 1, round(sheet.high / apart) + 1
    x, y = np.meshgrid(np.linspace(0, sheet.wide, columns), np.linspace(0, sheet.high, rows))
    stands, = sheet.read(sheet.left + x, sheet.top + y, blurred(sheet.height, 0.4 * apart * sheet.fine))
    if over is None:
        stands[[0, -1]] = stands[:, [0, -1]] = -1.2             # its edge is turned down, so that no light goes in under it
    points = np.stack([x - sheet.wide / 2, sheet.high / 2 - y, stands], -1).reshape(-1, 3)
    places = np.stack([x / sheet.wide, y / sheet.high], -1).reshape(-1, 2)
    corner = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    if over is not None:
        high = stands.ravel() > over
        corner = corner[high[corner] | high[corner + 1] | high[corner + columns] | high[corner + columns + 1]]
    faces = np.stack([corner, corner + columns, corner + 1, corner + 1, corner + columns, corner + columns + 1], -1).ravel()
    return Mesh.triangles(points.tolist(), faces.tolist(), [(0.0, 0.0, 1.0)] * len(points), places.tolist())
