"""Wood ash, which the draught of a kiln lays on whatever stands in its way: a dry crust where little fell, and glass that runs where much did."""

from dataclasses import replace

import numpy as np

from .coat import Coat
from .flow import fired
from .forms import Form, Grid, clouds, noise
from .runs import Run, fingers

SMALL = 256, 512


def landed(grid: Grid, seed: int) -> np.ndarray:
    """How much ash has come down at each place: most on what looks up and on what looks at the fire, which is at the left and in front."""
    toward = np.clip(0.72 * -grid.facing[..., 0] + 0.30 * grid.facing[..., 2] + 0.85 * grid.facing[..., 1], 0, 1)
    if grid.form.width:
        # On a slab that stands up it lands along the top edge, and is carried down from there.
        toward = np.maximum(toward, 0.72 * np.exp(-np.abs(np.arange(len(grid.line)) - grid.lip)[:, None] * grid.step / 0.22))
    drifts = clouds(grid.places * 3.4 + 3, seed + 4) - 0.5
    return np.clip(1.15 * toward - 0.34 + 2.2 * drifts, 0, 1.2) * grid.sky[:, None] * (0.3 + 1.4 * clouds(grid.places * 17 + 3, seed + 5))


def melts(grid: Grid, seed: int) -> np.ndarray:
    """What of it became glass. Ash alone hardly melts: it wants to lie so deep that it takes enough of the clay's own rock into it."""
    return np.clip(landed(grid, seed) - 0.30, 0, 1) * 2


def ashed(form: Form, coat: float = 1.6, minutes: float = 5, *, seed: int = 3, fine: tuple[int, int] = SMALL) -> tuple[Coat, np.ndarray]:
    """A form that no glaze was laid on, after days in the draught: the glass on it, and the crust of ash that did not melt."""
    made = fired(form, coat, minutes, seed=seed, uneven=0.4, fall=melts, fine=fine)
    grid, depth, chance = made.grid, made.depth, np.random.default_rng(seed + 70)
    outer = np.flatnonzero(grid.outside & (grid.line[:, 1] > 0.12))
    much = depth[outer].sum(0) * grid.step
    runs: list[Run] = []
    count, room = (4, 0.13) if form.width else (6, 0.42)
    for _ in range(count):
        # The next goes down where the most is that no other has drained yet.
        column = int((much * (0.8 + 0.4 * chance.random(len(much)))).argmax())
        wet = outer[depth[outer, column] > 0.3]
        if len(wet) and much[column] > 0.02:
            start = float(wet[-1] * grid.step) - 0.05
            left = (outer[-1] * grid.step - start) if len(outer) else 0
            runs.append(Run(float(grid.around[column]), start, min(left, 0.10 + 0.36 * chance.random() ** 1.3), 0.62 + 0.42 * chance.random()))
        aside = np.abs(grid.around - grid.around[column])
        much = np.where((aside if form.width else np.minimum(aside, 2 * np.pi - aside)) < room, 0, much)
    drawn = fingers(grid, runs, seed)
    # It was never stirred as a glaze is in its bucket, so it is flecked with what melted less.
    flecked = 0.5 + 0.8 * (clouds(grid.places * 34, seed + 11) - 0.5) + 0.35 * (noise(grid.places * 95, seed + 12) - 0.5)
    made = replace(made, depth=np.maximum(depth * np.clip(0.4 + 1.2 * flecked, 0, 2), drawn) + 0.3 * np.minimum(depth, drawn),
                   streaks=np.clip(flecked, 0, 1).astype(np.float32))
    dry = np.clip((landed(grid, seed) - 0.02) / 0.16, 0, 1) * np.clip(1 - made.depth / 0.12, 0, 1)
    speckled = np.clip((clouds(grid.places * 60, seed + 8) - 0.62 + 0.42 * dry) / 0.10, 0, 1) * np.clip(dry * 3, 0, 1)
    return made, np.stack([speckled, 0.35 + 0.35 * noise(grid.places * 110, seed), clouds(grid.places * 8, seed + 9)], -1).astype(np.float32)
