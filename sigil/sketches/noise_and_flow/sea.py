"""The sea of the chart: its bed, its islands and the number each has, the stream round them and the tide that turns over it."""

from dataclasses import dataclass
from functools import cache
from math import cos, sin, tau

import numpy as np

from .contour import along, area, contours
from .field import CROSSING, EDDY, FLOW, HEIGHT, HOURS, ISLANDS, LAYER, MILE, RELIEF, SEED, SHALLOWEST, TIDE, Grid, far_from, held, number, patches, smoothed

SMALLEST = 150.0                                # square units: an islet or a pond under this is not drawn


@dataclass(frozen=True)
class Gap:
    """A strait between two islands: the shortest way over it, and what goes through."""

    islands: tuple[int, int]
    ends: np.ndarray


@dataclass(frozen=True)
class Sea:
    grid: Grid
    height: np.ndarray                          # metres over the water, below nothing where there is some
    islands: list[np.ndarray]                   # the coast of each, the largest first
    layer: np.ndarray                           # metres: how much of the water moves
    steps: tuple[np.ndarray, np.ndarray, np.ndarray]        # the number of the steady stream, and of the tide's two halves
    numbers: tuple[list[float], list[float], list[float]]   # what each island has of these
    ways: tuple[np.ndarray, np.ndarray, np.ndarray]         # the velocities that go with them, in units an hour

    def turned(self, hour: float) -> tuple[float, float, float]:
        """How much there is at an hour of each of the three that make the stream."""
        return 1.0, TIDE * cos(tau * hour / HOURS), TIDE * sin(tau * hour / HOURS)

    def velocity(self, places: np.ndarray, hour: float) -> np.ndarray:
        """How fast the water goes at some places at an hour, in units of the chart an hour."""
        return sum(share * self.grid.at(way, places) for share, way in zip(self.turned(hour), self.ways))

    def depth(self, places: np.ndarray) -> np.ndarray:
        return -self.grid.at(self.height, places)

    def island_number(self, island: int, hour: float) -> float:
        return sum(share * numbers[island] for share, numbers in zip(self.turned(hour), self.numbers))

    def across(self, gap: Gap, share: float = 0.0, places: int = 60) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """A line over a strait from coast to coast, bowed to one side by a share of its length, with the way across it and the length of a step."""
        start, end = gap.ends
        at = (np.arange(places + 1) / places)[:, None]
        side = np.array([-(end - start)[1], (end - start)[0]])
        line = start + at * (end - start) + share * 4 * at * (1 - at) * side
        steps = np.diff(line, axis=0)
        return (line[1:] + line[:-1]) / 2, np.column_stack([-steps[:, 1], steps[:, 0]]), np.hypot(*steps.T)

    def through(self, gap: Gap, hour: float, share: float = 0.0) -> float:
        """What goes through a strait at an hour, in thousands of cubic metres a second, added up along a line over it."""
        line, over, _ = self.across(gap, share)
        fast = self.velocity(line, hour) / MILE     # knots
        return float((fast * over).sum(1) @ self.grid.at(self.layer, line)) * FLOW / LAYER


def uncut_bed(grid: Grid, seed: object = SEED) -> np.ndarray:
    """How high the ground stands over the water, in metres, with every islet of it."""
    return smoothed((number(*grid.places, seed=seed) - ISLANDS) * RELIEF, 2)


def bed(grid: Grid, seed: object = SEED) -> np.ndarray:
    """The same with no islet and no pond too small to draw."""
    height = uncut_bed(grid, seed)
    for sign in (1, -1):
        for part in patches(sign * height > 0):
            if part.sum() * grid.cell ** 2 < SMALLEST:
                height[part] = -sign * 0.8
    return height


@cache
def sea(seed: object = SEED, eddy: float = EDDY) -> Sea:
    grid = Grid()
    x, y = grid.places
    height = bed(grid, seed)
    outlines = sorted(contours(grid, height, 0, least=SMALLEST), key=lambda each: -abs(area(each)))
    outlines = [each for each in outlines if area(each) * area(outlines[0]) > 0]
    masks = patches(height > 0)
    places = np.column_stack([x.ravel(), y.ravel()])
    coasts, islands = [], []
    for outline in outlines:
        # The part of the land that an outline goes round is the one under its first corner, a little way in.
        nearest = min(range(len(masks)), key=lambda each: float(np.min(np.abs(x[masks[each]] - outline[0, 0]) + np.abs(y[masks[each]] - outline[0, 1]))))
        coast = along(outline, 3.0)
        coasts.append((masks[nearest], far_from(places, coast).reshape(x.shape)))
        islands.append(outline)
    depth = np.maximum(-height, 0)
    layer = np.maximum(LAYER * np.tanh(depth / LAYER), SHALLOWEST)
    free = CROSSING * (y - HEIGHT / 2) + eddy * number(x, y, octaves=2, seed=seed)
    steps, numbers, velocities = [], [], []
    for each in (free, y - HEIGHT / 2, x - x.mean()):
        bent, ones = held(each, coasts)
        steps.append(bent)
        numbers.append(ones)
        velocities.append(grid.curl(bent) * (LAYER / layer)[..., None] * MILE)
    return Sea(grid, height, islands, layer, tuple(steps), tuple(numbers), tuple(velocities))


def gap(sea: Sea, one: int, other: int) -> Gap:
    """The strait between two islands, where they stand nearest each other."""
    first, second = along(sea.islands[one], 2.0), along(sea.islands[other], 2.0)
    apart = np.hypot(first[:, None, 0] - second[None, :, 0], first[:, None, 1] - second[None, :, 1])
    here, there = np.unravel_index(int(apart.argmin()), apart.shape)
    return Gap((one, other), np.array([first[here], second[there]]))
