"""What the stone looks like: courses of blocks with joints between, each block a little unlike the next, and a floor of two stones worn along the middle."""

from functools import cache

import numpy as np

from sigil.io import image
from sigil.world import material

from float_planes.light import lit
from float_planes.nave import AISLE, CROWN, FAR

WARM = np.array((0.60, 0.545, 0.46))    # how much of each colour the walls give back


def smooth(rows: int, columns: int, across: float, seed: int, layers: int = 3) -> np.ndarray:
    """Slow chance over a sheet, about nothing: values `across` pixels apart, a smooth way between them, and finer ones over those."""
    chance, total = np.random.default_rng(seed), np.zeros((rows, columns), np.float32)
    for layer in range(layers):
        step = max(2.0, across / 2**layer)
        grid = chance.uniform(-1, 1, (int(rows / step) + 3, int(columns / step) + 3))
        y, x = np.arange(rows) / step, np.arange(columns) / step
        row, column = y.astype(int), x.astype(int)
        down, over = y - row, x - column
        down, over = (down * down * (3 - 2 * down))[:, None], (over * over * (3 - 2 * over))[None]
        top = grid[np.ix_(row, column)] * (1 - over) + grid[np.ix_(row, column + 1)] * over
        foot = grid[np.ix_(row + 1, column)] * (1 - over) + grid[np.ix_(row + 1, column + 1)] * over
        total += ((top * (1 - down) + foot * down) / 2**layer).astype(np.float32)
    return total


def ashlar(wide: float, high: float, course: float, block: float, density: float, seed: int, joint: float = 0.011) -> tuple[np.ndarray, np.ndarray]:
    """How much a coursed wall gives back at each place, about 1, and how high it stands there, from 0 in a joint to 1."""
    rows, columns = round(high * density), round(wide * density)
    y, x = (np.arange(rows) + 0.5) / density, (np.arange(columns) + 0.5) / density
    row = (y / course).astype(int)
    chance = np.random.default_rng(seed)
    count = row.max() + 1
    shift, tone = chance.uniform(0, 1, count), chance.normal(0, 0.075, (count, int(wide / block) + 3))
    along = x[None] / block + shift[row][:, None]
    place = along.astype(int)
    to_side = np.minimum(along - place, 1 - along + place) * block
    to_course = np.minimum(y % course, course - y % course)[:, None]
    deep = np.clip(np.minimum(to_side, to_course) / joint - 0.35, 0, 1)
    grain = smooth(rows, columns, 0.05 * density, seed + 1, 2)
    stain = smooth(rows, columns, 1.6 * density, seed + 2, 4)
    given = (1 + tone[row[:, None], place] + 0.05 * grain + 0.10 * stain) * (0.62 + 0.38 * deep)
    return given, np.clip(0.75 * deep + 0.14 * grain + 0.1, 0, 1)


@cache
def flags(density: float = 110) -> tuple[np.ndarray, np.ndarray]:
    """The floor: what each place gives back of each colour, and how rough it is there."""
    rows, columns = round(FAR * density), round(2 * AISLE * density)
    z, x = np.meshgrid((np.arange(rows) + 0.5) / density, (np.arange(columns) + 0.5) / density - AISLE, indexing="ij")
    tile = 0.62
    a, b = (x + z) / (tile * 2**0.5), (x - z) / (tile * 2**0.5)
    column, row = np.floor(a).astype(int), np.floor(b).astype(int)
    tone = np.random.default_rng(5).normal(0, 1, (120, 120))[column % 120, row % 120]
    joint = np.clip(np.minimum(np.minimum(a % 1, 1 - a % 1), np.minimum(b % 1, 1 - b % 1)) * tile / 0.008 - 0.3, 0, 1)
    dark = (column + row) % 2 == 0
    veins = np.abs(smooth(rows, columns, 0.5 * density, 21, 4))
    pale = np.array((0.58, 0.55, 0.49)) * (1 + 0.09 * tone - 0.10 * np.clip(1 - 9 * veins, 0, 1))[..., None]
    deep = np.array((0.105, 0.11, 0.115)) * (1 + 0.18 * tone + 1.1 * np.clip(1 - 14 * veins, 0, 1) ** 2)[..., None]
    worn = np.exp(-((x + 0.5 * np.sin(0.4 * z)) / 2.0) ** 2)
    rough = 0.42 - 0.22 * worn + 0.05 * tone + 0.10 * smooth(rows, columns, 0.9 * density, 9, 4) + 0.3 * (1 - joint)
    return np.where(dark[..., None], deep, pale) * (0.45 + 0.55 * joint)[..., None], np.clip(rough, 0.08, 1)


@cache
def stuffs() -> dict[str, object]:
    """The material of each kind of body."""
    def stone(given, high, color, relief: float = 1.6):
        return material(color_texture=image(lit(given[..., None] * color)), relief=image(high), relief_depth=relief, relief_shoulder=1.5, roughness=0.92, specular=0.3)

    walls, sides = ashlar(2 * AISLE, CROWN, 0.40, 0.86, 105, 1), ashlar(FAR, CROWN, 0.40, 0.86, 60, 2)
    drums = ashlar(3.2, CROWN, 0.55, 1.6, 90, 3, 0.008)
    shells = ashlar(6.0, 8.0, 0.24, 0.5, 80, 4, 0.008)
    # The window's own stone is of large blocks and shows no course: only its grain, and where rain has run.
    grain, stain = smooth(1024, 1536, 6, 31, 3), smooth(1024, 1536, 170, 32, 4)
    carved = 1.12 + 0.05 * grain + 0.07 * stain, np.clip(0.5 + 0.25 * grain, 0, 1)
    given, rough = flags()
    return {"wall": stone(*walls, WARM), "tracery": stone(*carved, 1.08 * WARM, 0.4), "sides": stone(*sides, 0.9 * WARM), "piers": stone(*drums, 1.04 * WARM, 0.8),
            "ribs": stone(*ashlar(1.0, 12.0, 0.5, 9, 60, 6, 0.008), 1.08 * WARM), "webs": stone(*shells, 0.92 * WARM),
            "floor": material(color_texture=image(lit(given)), roughness_texture=image(rough), roughness=1, specular=0.6)}
