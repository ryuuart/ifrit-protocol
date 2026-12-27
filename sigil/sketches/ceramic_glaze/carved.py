"""Drawings that a knife cuts in clay: how high it stands at every place, in millimetres."""

from math import tau

import numpy as np

from .forms import Grid


def slant(inside: np.ndarray, deep: float, out: float) -> np.ndarray:
    """A knife held flat: straight down along the outline, and up again on one long slope that is ``out`` wide."""
    return -deep * np.clip(1 - np.maximum(inside, 0) / out, 0, 1) ** 1.2 * np.clip(inside / 0.004 + 1, 0, 1)


def half_cut(inside: np.ndarray, deep: float, out: float) -> np.ndarray:
    """A knife held aslant: deepest along the outline, and let out to nothing inside it. ``inside`` is how far in from the outline it is."""
    return -deep * np.exp(-np.maximum(inside, 0) / out) * np.clip(inside / 0.004 + 1, 0, 1)


def from_lip(grid: Grid) -> np.ndarray:
    """How far down its outside each row is."""
    return (np.arange(len(grid.line)) - grid.lip)[:, None] * grid.step


def petals(grid: Grid) -> np.ndarray:
    """Two rows of petals round the belly of a vase, the lower in front of the upper. Each has a rib down its middle, and falls from it on
    either side to where the knife went straight in, so that a glaze grades across it."""
    down, clay, covered = from_lip(grid), np.zeros((len(grid.line), len(grid.around))), np.zeros((len(grid.line), len(grid.around)), bool)
    foot = 0.955 * (len(grid.line) - grid.lip) * grid.step - 0.21
    for tier, tall in enumerate((0.27, 0.375)):
        aside = (12 * grid.around[None] / tau + 0.5 * (tier % 2)) % 1 - 0.5
        up = foot - down
        wide = grid.round[:, None] / 12
        # How far in from the outline: aside where it stands up and along the wall where it closes over.
        closes = np.clip(up / tall, 0, 1) ** 4.5
        inside = np.minimum((0.5 * (1 - 0.03 - closes) - np.abs(aside)) * wide, (tall - up) * 0.6)
        within = (inside > -0.004) & (up > 0) & grid.outside[:, None]
        clay = np.where(within & ~covered, slant(inside, 1.15, 0.062), clay)
        covered |= within
    return clay.astype(np.float32)


def lotus(grid: Grid) -> np.ndarray:
    """A flower seen from over it, in a ring, on the front of a tile."""
    x, y = grid.places[..., 0], from_lip(grid) - 0.45
    out, turn = np.hypot(x, y), np.arctan2(x, y)
    clay, covered = np.zeros_like(out), np.zeros(out.shape, bool)
    for tier, (reach, count) in enumerate(((0.10, 1), (0.19, 8), (0.275, 8))):
        aside = (count * turn / tau + 0.5 * (tier % 2)) % 1 - 0.5
        edge = reach * (1 - (0.30 * np.abs(2 * aside) ** 2.6 if count > 1 else 0))
        inside = edge - out
        within = (inside > -0.004) & grid.outside[:, None]
        comb = -0.10 * (0.5 + 0.5 * np.cos(tau * 7 * aside)) * np.clip(inside / 0.02, 0, 1) if count > 1 else 0
        clay = np.where(within & ~covered, half_cut(inside, 1.2, 0.028) + comb, clay)
        covered |= within
    seeds = np.hypot(((x + 0.5) / 0.045) % 1 - 0.5, ((y + 0.5) / 0.045) % 1 - 0.5)
    clay = np.where(out < 0.085, -0.7 * np.exp(-(seeds / 0.24) ** 4), clay)
    ring = np.where(np.abs(out - 0.325) < 0.012, -0.9 * np.sqrt(np.clip(1 - ((out - 0.325) / 0.012) ** 2, 0, 1)), 0)
    return (clay + ring * grid.outside[:, None]).astype(np.float32)
