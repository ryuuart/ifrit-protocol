"""A glaze on a form as it came out of the kiln: how deep it lies at every place, and what else is known of it there."""

from dataclasses import dataclass

import numpy as np

from .forms import Form, Grid


@dataclass(frozen=True, eq=False)
class Coat:
    """A glaze on a form as it came out of the kiln: how deep it is at every place, in millimetres, and how high the clay is under it."""

    grid: Grid
    depth: np.ndarray
    clay: np.ndarray                            # what is carved or thrown into it, in millimetres, less than 0 where it is cut
    streaks: np.ndarray                         # how the melt was drawn out as it ran, about 0.5
    slid: np.ndarray                            # how far its face has moved past each row, in units
    spilt: tuple[tuple[float, float], ...] = ()  # what came down to the shelf: round where, and how much, in units of space

    @property
    def form(self) -> Form:
        return self.grid.form

    def at(self, height: float, inside: bool = False) -> float:
        """How deep it is, on the whole, at a height of its wall."""
        rows = np.flatnonzero(self.grid.outside != inside)
        row = rows[np.abs(self.grid.line[rows, 1] - height).argmin()]
        return float(self.depth[row].mean())


def enlarged(values: np.ndarray, rows: int, columns: int) -> np.ndarray:
    """A sheet of numbers at more places, each between its neighbours'."""
    down, across = np.linspace(0, values.shape[0] - 1, rows), np.linspace(0, values.shape[1] - 1, columns)
    row, column = (np.minimum(each.astype(int), size - 2) for each, size in zip((down, across), values.shape))
    share, side = (down - row)[:, None].astype(np.float32), (across - column)[None].astype(np.float32)
    upper = values[row][:, column] * (1 - side) + values[row][:, column + 1] * side
    lower = values[row + 1][:, column] * (1 - side) + values[row + 1][:, column + 1] * side
    return upper * (1 - share) + lower * share


def blurred(values: np.ndarray, down: int, across: int, wraps: bool) -> np.ndarray:
    """The middle of what stands about each place, taken twice, so that no edge is left in it."""
    for _ in range(2):
        for axis, reach, mode in ((0, down, "edge"), (1, across, "wrap" if wraps else "edge")):
            if reach > 0:
                pad = [(0, 0), (0, 0)]
                pad[axis] = (reach + 1, reach)
                total = np.cumsum(np.pad(values, pad, mode), axis, dtype=np.float64)
                size = values.shape[axis]
                ends = np.arange(size) + 2 * reach + 1
                values = ((np.take(total, ends, axis) - np.take(total, ends - 2 * reach - 1, axis)) / (2 * reach + 1)).astype(np.float32)
    return values
