"""Drawings that a knife cuts in clay: how high it stands at every place, in millimetres."""

from math import tau

import numpy as np

from .forms import Grid


def half_cut(inside: np.ndarray, deep: float, out: float) -> np.ndarray:
    """A knife held aslant: deepest along the outline, and let out to nothing inside it. ``inside`` is how far in from the outline it is."""
    return -deep * np.exp(-np.maximum(inside, 0) / out) * np.clip(inside / 0.004 + 1, 0, 1)


def from_lip(grid: Grid) -> np.ndarray:
    """How far down its outside each row is."""
    return (np.arange(len(grid.line)) - grid.lip)[:, None] * grid.step


def petals(grid: Grid) -> np.ndarray:
    """Three rows of petals round the belly of a vase, the lower in front of the upper, each combed."""
    down, clay, covered = from_lip(grid), np.zeros((len(grid.line), len(grid.around))), np.zeros((len(grid.line), len(grid.around)), bool)
    foot = 0.955 * (len(grid.line) - grid.lip) * grid.step - 0.21
    for tier, tall in enumerate((0.20, 0.30, 0.385)):
        aside = (14 * grid.around[None] / tau + 0.5 * (tier % 2)) % 1 - 0.5
        up = foot - down
        wide = grid.round[:, None] / 14
        inside = np.minimum(tall * (1 - np.abs(2 * aside) ** 2.4) - up, 1) * 0.5
        within = (inside > -0.004) & (up > 0) & grid.outside[:, None]
        comb = -0.09 * (0.5 + 0.5 * np.cos(tau * aside * wide / 0.012)) * np.clip(inside / 0.03, 0, 1) * np.exp(-np.maximum(inside, 0) / 0.06)
        clay = np.where(within & ~covered, half_cut(inside, 1.15 - 0.15 * tier, 0.024) + comb, clay)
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
