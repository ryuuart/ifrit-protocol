"""Glaze as a depth at every place of a form: laid on, melted, run down, drawn off what bulges and level over what is cut."""

from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np

from .forms import Form, Grid, clouds, down_the_wall, noise

FINE = 640, 1280                                # the places that the drawings of a coat are made at
PACE = 1 / 26                                   # how far a glaze a millimetre deep runs down a wall in a minute, in units, times three
LEVEL, GATHER = 0.013, 0.006                    # how strongly its own slope levels it, and how strongly its skin draws it off a bulge

BREAKS = 1.9                                    # how deep a roll is when it can be held no longer
DEEP = 2.4                                      # a pool deeper than this is moved as one this deep, or its steps would be too many


def moved(depth, steepness, pace):
    """How much glaze goes by a place in a minute. Twice as deep is eight times as much."""
    return pace * depth ** 3 / 3 * steepness


def flow(grid: Grid, laid: np.ndarray, times: tuple[float, ...], stiff: float = 0.93) -> list[np.ndarray]:
    """The depth after each of some minutes. No glaze is made or lost: what leaves a place comes to the next one down.

    ``stiff`` is how much more slowly it runs in the last centimetre over the foot, where a pot is coolest.
    """
    depth, step = laid.astype(np.float32).copy(), grid.step
    reach = np.maximum(grid.round, 0.35)[:, None]
    across = np.maximum(grid.round / depth.shape[1], step)[:, None]
    fall = -grid.along[:, 1]
    bend = np.convolve(np.pad(grid.bend, 4, "edge"), np.ones(9) / 9, "valid")
    skin = np.clip(-np.gradient(bend, step) * GATHER, -1.6, 1.6)
    drive = (fall + skin)[:, None].astype(np.float32)
    drive = (drive[:-1] + drive[1:]) / 2
    cool = 1 - stiff * np.exp(-np.maximum(grid.line[:, 1] - max(grid.form.bare, 0) - 0.012, 0) / 0.05) * grid.outside
    pace = (PACE * 3 * (cool[:-1] + cool[1:]) / 2)[:, None].astype(np.float32)
    dry = ((grid.line[1:, 1] < grid.form.bare + 0.004) & grid.outside[1:])[:, None]
    # Some places are wetter than others, and there it breaks out first.
    breaks = BREAKS * (0.62 + 1.1 * noise(down_the_wall(grid, 26, 400), 17)[1:])
    kept, now = [], 0.0
    for until in times:
        while now < until - 1e-6:
            steepness = drive - LEVEL * np.diff(depth, axis=0) / step
            from_ = np.minimum(np.where(steepness > 0, depth[:-1], depth[1:]), DEEP)
            deepest = min(float(depth.max()), DEEP)
            least = min(0.35 * step / (float((pace * from_ ** 2 * np.abs(steepness)).max()) + 1e-9),
                        0.35 * step ** 2 / (PACE * LEVEL * deepest ** 3 + 1e-9), until - now, 1.0)
            now += least
            # Clay that was wiped is not wetted: glaze stops there and piles up, until it is so deep that it breaks out in a drop.
            held = np.where(dry, 0.02 + np.clip((from_ - breaks) / 0.4, 0, 1), 1)
            gone = moved(from_, steepness, pace) * held * np.where(steepness > 0, reach[:-1], reach[1:])
            change = np.zeros_like(depth)
            change[:-1] -= gone
            change[1:] += gone
            depth = np.maximum(depth + least / step * change / reach, 0)
            beside = np.minimum(least * PACE * LEVEL * np.minimum(depth, DEEP) ** 3 / across ** 2, 0.24)
            over = (beside + np.roll(beside, -1, 1)) / 2 * (np.roll(depth, -1, 1) - depth)
            if grid.form.width:
                over[:, -1] = 0
            depth = depth + over - np.roll(over, 1, 1)
        kept.append(depth.copy())
    return kept


@dataclass(frozen=True, eq=False)
class Coat:
    """A glaze on a form as it came out of the kiln: how deep it is at every place, in millimetres, and how high the clay is under it."""

    grid: Grid
    depth: np.ndarray
    clay: np.ndarray                            # what is carved or thrown into it, in millimetres, less than 0 where it is cut
    streaks: np.ndarray                         # how the melt was drawn out as it ran, about 0.5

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


@lru_cache(maxsize=256)
def _run(form: Form, coat: float, times: tuple, seed: int, uneven: float, ash: bool, places: tuple[int, int]) -> tuple[np.ndarray, ...]:
    grid = form.grid(*places)
    laid = coat * (1 + uneven * (2 * clouds(down_the_wall(grid, 60, 5), seed) - 1) + 0.6 * uneven * (2 * noise(grid.places * 5 + 7, seed + 9) - 1))
    if ash:
        # What the fire carried: it lands on what faces the fire and on what faces up.
        toward = np.clip(0.75 * -grid.facing[..., 0] + 0.35 * grid.facing[..., 2] + 0.75 * grid.facing[..., 1], 0, 1)
        drifts = clouds(grid.places * 4 + 3, seed + 4) + 0.6 * clouds(grid.places * 19 + 3, seed + 5) - 0.8
        gathers = noise(down_the_wall(grid, 34, 60), seed + 6)
        laid = laid * np.clip(1.6 * toward - 0.62 + 2.6 * drifts, 0, 1.4) * grid.sky[:, None] * (0.12 + 4.5 * gathers ** 4)
    waver = 0.022 * (noise(np.stack([3 * grid.places[..., 0], 0 * grid.places[..., 0], 3 * grid.places[..., 2]], -1) + 4, seed) - 0.5)
    wiped = grid.outside[:, None] & (grid.line[:, 1:] < form.bare + waver)
    under = grid.outside & (grid.along[:, 0] < -0.5) & (grid.line[:, 1] < form.bare + 0.03)
    laid = np.where(wiped | under[:, None], 0, laid)
    return tuple(flow(grid, laid, times))


def fired(form: Form, coat: float = 0.7, minutes: float = 15, *, carved=None, seed: int = 3, uneven: float = 0.22, ash: bool = False,
          fine: tuple[int, int] = FINE, times: tuple = ()) -> Coat:
    """A form dipped in a glaze so many millimetres thick, and held for so many minutes at the heat it is runny at.

    ``carved`` is a function of a :class:`Grid` that answers how high the clay stands, in millimetres. ``times`` are further moments to
    be worked out on the way, for one that asks for several.
    """
    times = tuple(sorted({*times, minutes}))
    places = (176, 240) if fine[1] > 700 else (104, 136)         # where the run is worked out, which has no fine parts
    depth = enlarged(_run(form, coat, times, seed, uneven, ash, places)[times.index(minutes)], *fine)
    grid = form.grid(*fine)
    clay = thrown(grid) if not form.width else np.zeros(fine, np.float32)
    if carved is not None:
        clay = clay + carved(grid)
    streaks = 0.62 * clouds(down_the_wall(grid, 330, 14), seed + 20) + 0.38 * clouds(down_the_wall(grid, 90, 9), seed + 21)
    return level(Coat(grid, depth, clay, streaks))


def level(coat: Coat, reach: float = 0.022) -> Coat:
    """The glaze level over its clay: deep in what is cut and thin on what stands up, as much in the one as it is less on the other."""
    grid, columns = coat.grid, coat.depth.shape[1]
    down, across = round(reach / grid.step), round(reach / (float(np.median(grid.round)) / columns))
    pooled = blurred(coat.clay, down, across, not grid.form.width) - coat.clay
    wet = np.clip(coat.depth / 0.25, 0, 1)
    return replace(coat, depth=np.maximum(coat.depth + pooled * wet, np.minimum(coat.depth, 0.035)))


def thrown(grid: Grid) -> np.ndarray:
    """The marks of the fingers that drew the wall up, which climb as they go round."""
    far = np.arange(len(grid.line))[:, None] * grid.step
    turn = grid.around[None] / (2 * np.pi)

    def along(times: float, seed: int) -> np.ndarray:
        return noise(np.stack([far * times + seed, 0 * far, 0 * far], -1), seed)
    deep = 0.045 + 0.09 * along(5, 5)
    return (grid.form.ringed * deep * np.sin(2 * np.pi * (far / 0.052 + turn + 2.2 * along(3, 6)))).astype(np.float32)

