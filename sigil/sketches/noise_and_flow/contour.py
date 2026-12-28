"""Where a field has one value: closed lines, found square by square and joined, and a line that is made round or read along its length."""

import numpy as np

from .field import Grid

# The sides of a square are its top, right, bottom and left, 0 to 3. For each way its corners may lie over the level (1 for the
# top left, 2, 4 and 8 on clockwise) the side a line comes in by and the one it goes out by, with what is over at its left hand.
_WAYS = {1: [(3, 0)], 2: [(0, 1)], 3: [(3, 1)], 4: [(1, 2)], 6: [(0, 2)], 7: [(3, 2)], 8: [(2, 3)], 9: [(2, 0)], 11: [(2, 1)], 12: [(1, 3)], 13: [(1, 0)], 14: [(0, 3)],
         5: [(3, 0), (1, 2)], 10: [(0, 1), (2, 3)], 21: [(1, 0), (3, 2)], 26: [(0, 3), (2, 1)]}


def contours(grid: Grid, values: np.ndarray, level: float, least: float = 0.0, rounded: int = 2) -> list[np.ndarray]:
    """The closed lines along which an array over a grid has a value, each as rows ``(x, y)``.

    What runs off the grid comes back along its edge, which lies outside the window. ``least`` is the area in square units under
    which a line is left out, and ``rounded`` how often its corners are cut.
    """
    above = np.pad(values[1:-1, 1:-1] - level, 1, constant_values=-1e3)
    above = np.where(above == 0, 1e-9, above)
    over = above > 0
    rows, columns = above.shape
    with np.errstate(divide="ignore", invalid="ignore"):
        across = above[:, :-1] / (above[:, :-1] - above[:, 1:])
        down = above[:-1] / (above[:-1] - above[1:])
    code = over[:-1, :-1] + 2 * over[:-1, 1:] + 4 * over[1:, 1:] + 8 * over[1:, :-1]
    middle = above[:-1, :-1] + above[:-1, 1:] + above[1:, 1:] + above[1:, :-1] > 0
    code = np.where(((code == 5) | (code == 10)) & middle, code + 16, code)
    level_sides = rows * (columns - 1)
    after = {}
    for kind, ways in _WAYS.items():
        row, column = np.nonzero(code == kind)
        sides = (row * (columns - 1) + column, level_sides + row * columns + column + 1, (row + 1) * (columns - 1) + column, level_sides + row * columns + column)
        for come, go in ways:
            after.update(zip(sides[come].tolist(), sides[go].tolist()))
    found = []
    while after:
        first, side = after.popitem()
        line = [first]
        while side != first:
            line.append(side)
            side = after.pop(side)
        line = np.array(line)
        is_level = line < level_sides
        row, column = np.where(is_level, line // (columns - 1), (line - level_sides) // columns), np.where(is_level, line % (columns - 1), (line - level_sides) % columns)
        along = np.where(is_level, across[row, np.minimum(column, columns - 2)], down[np.minimum(row, rows - 2), column])
        places = np.column_stack([grid.x[0] + grid.cell * (column + along * is_level), grid.y[0] + grid.cell * (row + along * ~is_level)])
        if len(places) > 3 and abs(area(places)) >= least:
            found.append(round_off(places, rounded))
    return found


def area(outline: np.ndarray) -> float:
    """How much a closed line holds, below nothing where it goes round the other way."""
    x, y = (outline - outline[0]).T
    return float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum() / 2)


def round_off(line: np.ndarray, times: int) -> np.ndarray:
    """A closed line with its corners cut at a quarter of each side, so many times over."""
    for _ in range(times):
        ahead = np.roll(line, -1, 0)
        line = np.stack([0.75 * line + 0.25 * ahead, 0.25 * line + 0.75 * ahead], axis=1).reshape(-1, 2)
    return line


def along(line: np.ndarray, apart: float, closed: bool = True) -> np.ndarray:
    """Places on a line at even distances of about ``apart``."""
    if closed:
        line = np.vstack([line, line[:1]])
    gone = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    at = np.linspace(0, gone[-1], max(2, round(gone[-1] / apart)) + 1)
    if closed:
        at = at[:-1]
    return np.column_stack([np.interp(at, gone, line[:, 0]), np.interp(at, gone, line[:, 1])])


def ways(line: np.ndarray) -> np.ndarray:
    """The heading of a line at each of its places, as rows of length 1."""
    ahead = np.gradient(line, axis=0)
    return ahead / np.maximum(np.hypot(*ahead.T), 1e-9)[:, None]
