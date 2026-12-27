"""Terrazzo: stone is broken, sieved, packed, set in cement and ground flat. So chips are angular, never overlap, and are all cut by one plane.

The chips are cells of a tile that closes on itself: every place belongs to the seed that it is nearest to, less so much for a small one. A cell is a
stone of straight breaks, and drawn in a little it leaves the cement.
"""

from __future__ import annotations

from functools import cache

import numpy as np

from sigil import Graphics, Path

SIDE = 260                                                      # of the block that comes round again
CEMENT = "#bdb5a6"
STONES = "#efe9dc", "#efe9dc", "#c7a27c", "#8f3d2e", "#2f3a3c", "#7f8f86", "#dcc9a6"
SIEVES = (16, 26.0), (52, 14.0), (260, 6.0)                      # how many of each grade, and how large


@cache
def chips(seed: int = 5) -> list[tuple[int, np.ndarray]]:
    """Every stone of the block, a colour's number and its corners."""
    chance = np.random.default_rng(seed)
    places, sizes = np.empty((0, 2)), np.empty(0)
    for count, size in SIEVES:
        for _ in range(count):
            for _ in range(60):
                place, radius = chance.uniform(0, SIDE, 2), size * chance.uniform(0.75, 1.15)
                away = np.abs(places - place)
                if np.all(np.hypot(*np.minimum(away, SIDE - away).T) > 0.86 * (sizes + radius)):
                    places, sizes = np.vstack([places, place]), np.append(sizes, radius)
                    break
    shifts = np.array([(x, y) for x in (-SIDE, 0, SIDE) for y in (-SIDE, 0, SIDE)], float)
    everyone = (places[:, None] + shifts[None]).reshape(-1, 2)
    weights = np.repeat(sizes, len(shifts))
    found = []
    for place, radius in zip(places, sizes):
        corners = chance.integers(4, 7)
        turns = np.linspace(0, 2 * np.pi, corners, endpoint=False) + chance.uniform(0, 1.1, corners) * 5 / corners
        lean, squat = chance.uniform(0, np.pi), chance.uniform(0.62, 1.0)
        stone = radius * chance.uniform(0.95, 1.45, corners)[:, None] * np.stack([np.cos(turns), squat * np.sin(turns)], 1)
        stone = place + stone @ np.array([[np.cos(lean), np.sin(lean)], [-np.sin(lean), np.cos(lean)]])
        gap = np.linalg.norm(everyone - place, axis=1)
        for other in np.argsort(gap)[1:24]:
            if gap[other] < 1e-6:
                continue
            way = (everyone[other] - place) / gap[other]
            reach = (gap[other] ** 2 + radius ** 2 - weights[other] ** 2) / (2 * gap[other]) - 0.7
            stone = cut(stone, place, way, reach)
            if len(stone) < 3:
                break
        if len(stone) >= 3:
            found.append((int(chance.integers(len(STONES))), stone))
    return found


def cut(stone: np.ndarray, place: np.ndarray, way: np.ndarray, reach: float) -> np.ndarray:
    """What is left of a stone on the near side of a straight break."""
    past = (stone - place) @ way - reach
    kept = []
    for here, there, a, b in zip(stone, np.roll(stone, -1, 0), past, np.roll(past, -1)):
        if a <= 0:
            kept.append(here)
        if a * b < 0:
            kept.append(here + (there - here) * a / (a - b))
    return np.array(kept)


def block(stones=STONES, cement: str = CEMENT, seed: int = 5) -> Graphics:
    """The block. A stone that lies over an edge is drawn at the edge across from it too, so none is cut."""
    pen = Graphics(SIDE, SIDE)
    pen.no_stroke()
    pen.fill(cement)
    pen.rect(0, 0, SIDE, SIDE)
    for color in dict.fromkeys(stones):
        parts = [corners for at, corners in chips(seed) if stones[at % len(stones)] == color]
        pen.fill(color)
        pen.path(Path.polygons([corners + shift for corners in parts for shift in
                                np.array([(x, y) for x in (-SIDE, 0, SIDE) for y in (-SIDE, 0, SIDE)])]))
    return pen


def share() -> float:
    """How much of the floor is stone."""
    return sum(abs(Path.polygon(corners).area()) for _, corners in chips()) / SIDE ** 2
