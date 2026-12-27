"""Glaze as a depth at every place of a form: laid on, melted, run down, drawn off what bulges and level over what is cut."""

from collections.abc import Callable
from dataclasses import replace
from functools import lru_cache

import numpy as np

from .coat import Coat, blurred, enlarged
from .forms import MILLIMETRE, Form, Grid, clouds, down_the_wall, noise
from .runs import run_over

FINE = 640, 1280                                # the places that the drawings of a coat are made at
PACE = 1 / 26                                   # how far a glaze a millimetre deep runs down a wall in a minute, in units, times three
LEVEL, GATHER = 0.013, 0.006                    # how strongly its own slope levels it, and how strongly its skin draws it off a bulge
DEEP = 2.4                                      # a pool deeper than this is moved as one this deep, or its steps would be too many


def moved(depth, steepness, pace):
    """How much glaze goes by a place in a minute. Twice as deep is eight times as much."""
    return pace * depth ** 3 / 3 * steepness


def flow(grid: Grid, laid: np.ndarray, dry: np.ndarray, times: tuple[float, ...], stiff: float = 0.85) -> list[tuple[np.ndarray, np.ndarray]]:
    """The depth after each of some minutes, and how far its face has slid by at each row. No glaze is made or lost: what leaves a place
    comes to the next one down.

    ``dry`` is where the clay was wiped. It is not wetted: glaze stops at its edge and piles up in a roll. ``stiff`` is how much more slowly it runs in
    the last centimetre over the foot, where a pot is coolest.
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
    open_ = ~(dry[1:] | dry[:-1])
    beside_open = ~(dry | np.roll(dry, -1, 1))
    kept, now, slid = [], 0.0, np.zeros(len(depth), np.float32)
    for until in times:
        while now < until - 1e-6:
            steepness = drive - LEVEL * np.diff(depth, axis=0) / step
            from_ = np.minimum(np.where(steepness > 0, depth[:-1], depth[1:]), DEEP)
            deepest = min(float(depth.max()), DEEP)
            least = min(0.35 * step / (float((pace * from_ ** 2 * np.abs(steepness)).max()) + 1e-9),
                        0.35 * step ** 2 / (PACE * LEVEL * deepest ** 3 + 1e-9), until - now, 1.0)
            now += least
            gone = moved(from_, steepness, pace) * open_ * np.where(steepness > 0, reach[:-1], reach[1:])
            # The face of a layer moves half as fast again as the whole of it.
            slid[1:] += least * 1.5 * (gone / np.where(steepness > 0, reach[:-1], reach[1:]) / np.maximum(from_, 0.02)).mean(1)
            change = np.zeros_like(depth)
            change[:-1] -= gone
            change[1:] += gone
            depth = np.maximum(depth + least / step * change / reach, 0)
            beside = np.minimum(least * PACE * LEVEL * np.minimum(depth, DEEP) ** 3 / across ** 2, 0.24)
            over = (beside + np.roll(beside, -1, 1)) / 2 * (np.roll(depth, -1, 1) - depth)
            over *= beside_open
            if grid.form.width:
                over[:, -1] = 0
            depth = depth + over - np.roll(over, 1, 1)
        kept.append((pooled(grid, depth, 1 - float(np.exp(-until / 2))), slid.copy()))
    return kept


def pooled(grid: Grid, depth: np.ndarray, settled: float) -> np.ndarray:
    """The glaze that lies on the floor inside a pot, level: as much of it as there is, from the middle out to where that much comes to.

    ``settled`` is how far it has got with that, from 0 to 1. A pool is so much deeper than a coat that it levels in a few minutes.
    """
    if grid.form.width:
        return depth
    inside, high = slice(0, grid.lip), grid.line[:grid.lip, 1] / MILLIMETRE
    film, ring = depth[inside].mean(1) * grid.round[inside] * grid.step, grid.round[inside] * np.maximum(np.gradient(grid.line[inside, 0]), 0)
    low, top = high.min(), high.min() + 20
    for _ in range(24):
        # How much would lie under a level face, against what has come down to where it would reach.
        level = (low + top) / 2
        low, top = (level, top) if (np.maximum(level - high, 0) * ring).sum() < film[high < level].sum() else (low, level)
    upright = np.maximum(grid.along[inside, 0], 0.35)
    pool = np.clip(level - high, 0, None) / upright
    # Where its edge comes to the wall it runs into the coat that is still on its way down.
    pool = np.maximum(pool, float(depth[inside][high >= level][:3].mean()) if (high >= level).any() else 0)
    return np.concatenate([np.where((high < level)[:, None], depth[inside] + settled * (pool[:, None] - depth[inside]), depth[inside]),
                           depth[grid.lip:]]).astype(np.float32)


@lru_cache(maxsize=256)
def _run(form: Form, coat: float, times: tuple, seed: int, uneven: float, fall: Callable | None, places: tuple[int, int]) -> tuple[tuple[np.ndarray, np.ndarray], ...]:
    grid = form.grid(*places)
    laid = coat * (1 + uneven * (2 * clouds(down_the_wall(grid, 60, 5), seed) - 1) + 0.6 * uneven * (2 * noise(grid.places * 5 + 7, seed + 9) - 1))
    if fall is not None:
        laid = laid * fall(grid, seed)
    waver = 0.022 * (noise(np.stack([3 * grid.places[..., 0], 0 * grid.places[..., 0], 3 * grid.places[..., 2]], -1) + 4, seed) - 0.5)
    wiped = grid.outside[:, None] & (grid.line[:, 1:] < form.bare + waver)
    under = grid.outside & (grid.along[:, 0] < -0.5) & (grid.line[:, 1] < form.bare + 0.03)
    dry = wiped | under[:, None]
    return tuple(flow(grid, np.where(dry, 0, laid), dry, times))


def fired(form: Form, coat: float = 0.7, minutes: float = 15, *, carved=None, seed: int = 3, uneven: float = 0.22,
          fall: Callable[[Grid, int], np.ndarray] | None = None, fine: tuple[int, int] = FINE, times: tuple = ()) -> Coat:
    """A form dipped in a glaze so many millimetres thick, and held for so many minutes at the heat it is runny at.

    ``carved`` is a function of a :class:`Grid` that answers how high the clay stands, in millimetres. ``fall`` is one that answers, of a grid
    and a seed, how much of the coat lands at each place, where it is not dipped. ``times`` are further moments to be worked out on the way.
    """
    times = tuple(sorted({*times, minutes}))
    places = (176, 240) if fine[1] > 700 else (104, 136)         # where the run is worked out, which has no fine parts
    depth, slid = _run(form, coat, times, seed, uneven, fall, places)[times.index(minutes)]
    depth, slid = enlarged(depth, *fine), np.interp(np.linspace(0, 1, fine[0]), np.linspace(0, 1, places[0]), slid)
    grid = form.grid(*fine)
    clay = thrown(grid) if not form.width else np.zeros(fine, np.float32)
    if carved is not None:
        clay = clay + carved(grid)
    streaks = 0.62 * clouds(down_the_wall(grid, 330, 14), seed + 20) + 0.38 * clouds(down_the_wall(grid, 90, 9), seed + 21)
    return level(run_over(Coat(grid, depth, clay, streaks, slid), seed))


def level(coat: Coat, reach: float = 0.022) -> Coat:
    """The glaze level over its clay: deep in what is cut and thin on what stands up, as much in the one as it is less on the other."""
    grid, columns = coat.grid, coat.depth.shape[1]
    down, across = round(reach / grid.step), round(reach / (float(np.median(grid.round)) / columns))
    pooled = blurred(coat.clay, down, across, not grid.form.width) - coat.clay
    wet = np.clip(coat.depth / 0.25, 0, 1)
    return replace(coat, depth=np.maximum(coat.depth + pooled * wet, np.minimum(coat.depth, 0.035 + 0.22 * coat.depth)))


def thrown(grid: Grid) -> np.ndarray:
    """The marks of the fingers that drew the wall up, which climb as they go round."""
    far = np.arange(len(grid.line))[:, None] * grid.step
    turn = grid.around[None] / (2 * np.pi)

    def along(times: float, seed: int) -> np.ndarray:
        return noise(np.stack([far * times + seed, 0 * far, 0 * far], -1), seed)
    deep = 0.045 + 0.09 * along(5, 5)
    return (grid.form.ringed * deep * np.sin(2 * np.pi * (far / 0.052 + turn + 2.2 * along(3, 6)))).astype(np.float32)

