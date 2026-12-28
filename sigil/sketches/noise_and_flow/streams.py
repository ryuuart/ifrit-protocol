"""Lines that follow a heading: some set evenly apart until the page is full, and one outlined so that it can be thicker where it goes faster."""

from collections.abc import Callable

import numpy as np

from .contour import ways
from .field import Grid


def streamlines(grid: Grid, velocity: np.ndarray, apart: float, step: float = 2.5, shortest: float = 40.0, nearest: float = 0.55, slowest: float = 0.01,
                longest: int = 700, first: tuple[float, float] | None = None) -> list[np.ndarray]:
    """Lines along a velocity over a grid, each begun where no other is nearer than ``apart`` and ended where one is nearer than a share of that.

    A new line is tried first on both sides of those there are, so the page fills outward from the first with lines that keep their
    distance, and then at places that chance picks, for what was left over. A line that comes round to its own beginning is closed.
    """
    left, top, cell = float(grid.x[0]), float(grid.y[0]), grid.cell
    rows, columns = velocity.shape[:2]
    # Plain numbers: a line is walked place by place, and one place is slow to read from an array.
    across, down = velocity[..., 0].tolist(), velocity[..., 1].tolist()
    right, foot = grid.left + grid.width, grid.top + grid.height
    held: dict[tuple[int, int], list[tuple[float, float]]] = {}

    def crowded(x: float, y: float, reach: float) -> bool:
        i, j = int(x // apart), int(y // apart)
        return any((a - x) ** 2 + (b - y) ** 2 < reach * reach
                   for near in (i - 1, i, i + 1) for under in (j - 1, j, j + 1) for a, b in held.get((near, under), ()))

    def heading(x: float, y: float) -> tuple[float, float] | None:
        u, v = (x - left) / cell, (y - top) / cell
        i, j = int(u), int(v)
        if not (0 <= i < columns - 1 and 0 <= j < rows - 1):
            return None
        u, v = u - i, v - j
        a, b, c, d = (1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v
        x = across[j][i] * a + across[j][i + 1] * b + across[j + 1][i] * c + across[j + 1][i + 1] * d
        y = down[j][i] * a + down[j][i + 1] * b + down[j + 1][i] * c + down[j + 1][i + 1] * d
        fast = (x * x + y * y) ** 0.5
        return None if fast < slowest else (x / fast, y / fast)

    def walk(start: tuple[float, float], way: float) -> tuple[list[tuple[float, float]], bool]:
        x, y = start
        line: list[tuple[float, float]] = []
        for count in range(longest):
            here = heading(x, y)
            half = here and heading(x + way * step / 2 * here[0], y + way * step / 2 * here[1])
            if not half:
                break
            x, y = x + way * step * half[0], y + way * step * half[1]
            if not (grid.left - 4 < x < right + 4 and grid.top - 4 < y < foot + 4) or crowded(x, y, apart * nearest):
                break
            if count > 8 and (x - start[0]) ** 2 + (y - start[1]) ** 2 < 1.2 * step * step:
                return [*line, start], True
            # It spirals in where it meets itself after leaving the start behind.
            if count > 40 and count % 4 == 0 and any((x - a) ** 2 + (y - b) ** 2 < (apart * nearest) ** 2 for a, b in line[:-int(3 * apart / step):4]):
                break
            line.append((x, y))
        return line, False

    chance = np.random.default_rng(3)
    spare = [tuple(place) for place in chance.uniform((grid.left, grid.top), (right, foot), (int(3 * grid.width * grid.height / apart ** 2), 2)).tolist()]
    tried = [first or (grid.left + grid.width / 2, grid.top + grid.height * 0.2)]
    found = []
    while tried or spare:
        place = tried.pop(0) if tried else spare.pop()
        if not (grid.left <= place[0] < right and grid.top <= place[1] < foot) or heading(*place) is None or crowded(*place, 0.98 * apart):
            continue
        ahead, is_closed = walk(place, 1.0)
        line = [place, *ahead] if is_closed else [*walk(place, -1.0)[0][::-1], place, *ahead]
        if len(line) * step < shortest:
            continue
        for x, y in line:
            held.setdefault((int(x // apart), int(y // apart)), []).append((x, y))
        line = np.array(line)
        found.append(line)
        beside = np.column_stack([-ways(line)[:, 1], ways(line)[:, 0]])[::8] * 1.02 * apart
        tried += [tuple(place) for place in np.concatenate([line[::8] + beside, line[::8] - beside]).tolist()]
    return found


def swelling(line: np.ndarray, widths: np.ndarray) -> np.ndarray:
    """The outline of a line that is as wide at each of its places as is said for it. A pen has one width for the whole of a line."""
    way = ways(line)
    beside = np.column_stack([-way[:, 1], way[:, 0]]) * np.asarray(widths)[:, None] / 2
    return np.concatenate([line + beside, (line - beside)[::-1]])


def followed(velocity: Callable[[np.ndarray, float], np.ndarray], places: np.ndarray, start: float, end: float, steps: int, every: int = 1) -> np.ndarray:
    """Where things that are carried come to: each step tries half of itself first, and goes by what the velocity is there.

    What is answered has a row for each ``every`` steps, the first where they began and the last where they end.
    """
    places, length = np.asarray(places, dtype=float), (end - start) / steps
    kept = [places]
    for count in range(steps):
        time = start + count * length
        half = places + length / 2 * velocity(places, time)
        places = places + length * velocity(half, time + length / 2)
        if (count + 1) % every == 0 or count + 1 == steps:
            kept.append(places)
    return np.array(kept)
