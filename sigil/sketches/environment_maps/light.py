"""Light that comes from every side of a point, as an array: the way each part of a sheet looks, and what the light on it adds up to."""

from functools import lru_cache
from math import cos, pi, radians, sin

import numpy as np

SHEET = 2048, 1024
LUMINANCE = np.array([0.2126, 0.7152, 0.0722], np.float32)


def ways(round_, down) -> np.ndarray:
    """The way of each pair of an angle round, from straight ahead to the right, and one down from straight up."""
    round_, down = np.broadcast_arrays(np.asarray(round_, np.float32), np.asarray(down, np.float32))
    return np.stack([np.sin(down) * np.sin(round_), np.cos(down), -np.sin(down) * np.cos(round_)], -1)


def bearing(round_: float, up: float) -> tuple[float, float, float]:
    """The way of a place that is so many degrees to the right of ahead and so many over the horizon."""
    round_, up = radians(round_), radians(up)
    return cos(up) * sin(round_), sin(up), -cos(up) * cos(round_)


@lru_cache
def all_round(wide: int = SHEET[0], high: int = SHEET[1]) -> np.ndarray:
    """The way every pixel of a sheet looks."""
    return ways(2 * pi * ((np.arange(wide) + 0.5) / wide - 0.5), (pi * (np.arange(high) + 0.5) / high)[:, None])


@lru_cache
def share_of_sphere(wide: int, high: int) -> np.ndarray:
    """How much of all that is round a point each pixel covers, out of four pi."""
    edges = np.cos(pi * np.arange(high + 1) / high)
    return np.repeat((edges[:-1] - edges[1:])[:, None] * 2 * pi / wide, wide, 1).astype(np.float32)


def smaller(light: np.ndarray, wide: int) -> np.ndarray:
    """A sheet of fewer pixels, each the mean of those it stands for."""
    by = light.shape[1] // wide
    return light.reshape(light.shape[0] // by, by, wide, by, -1).mean((1, 3))


def on_a_face(light: np.ndarray, facing) -> np.ndarray:
    """How much light falls on a face turned each of some ways: every place it sees, weighed by how squarely."""
    small = smaller(light, 256)
    seen = np.clip(np.asarray(facing, np.float32) @ all_round(256, 128).reshape(-1, 3).T, 0, None)
    return seen @ (small * share_of_sphere(256, 128)[..., None]).reshape(-1, 3)


def curved(share) -> np.ndarray:
    """A share of white as a picture keeps it, along sRGB's curve."""
    share = np.clip(share, 0, 1)
    return np.where(share <= 0.0031308, 12.92 * share, 1.055 * share ** (1 / 2.4) - 0.055)


def straightened(kept) -> np.ndarray:
    """What a picture keeps, from 0 to 1, as a share of white again."""
    return np.where(kept <= 0.04045, kept / 12.92, ((kept + 0.055) / 1.055) ** 2.4)


def coded(light, white: float, grain=0.5) -> np.ndarray:
    """Light in the 256 levels of a picture. All that is brighter than ``white`` is white.

    With a ``grain`` of chance from 0 to 1 a level goes over into the next as a spray of both, and no step is seen."""
    return np.floor(255 * curved(np.asarray(light) / white) + grain).clip(0, 255).astype(np.uint8)
