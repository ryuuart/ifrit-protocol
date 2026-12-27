"""What goes wrong with a glaze, as what each does to its depth: it draws back, a bubble breaks in it, it springs off an edge."""

from dataclasses import replace
from functools import lru_cache

import numpy as np

from .coat import Coat
from .forms import clouds, noise
from .nets import cells, edges


@lru_cache(maxsize=32)
def crawled(coat: Coat, island: float = 0.12, gap: float = 0.03, *, seed: int = 5, everywhere: bool = False) -> Coat:
    """A coat that cracked as it dried and drew back from the cracks when it melted, with a fat round edge along each.

    Where it was held less well the gap is up to ``gap`` wide on either side. Where it was held better the crack healed, and is a furrow or
    nothing. None of it is lost: what has left the gaps stands beside them.
    """
    places, round_ = coat.grid.places, 0.036
    bent = places / island + 0.55 * np.stack([noise(places * 2.1 / island + 11 * part, seed + part) - 0.5 for part in range(3)], -1)
    held = np.full(coat.depth.shape, 0.75, np.float32) if everywhere else 5.5 * (clouds(places * 2.6 + 1, seed + 5) - 0.57)
    # The skin of the melt pulled every edge into short bows.
    open_ = gap * np.clip(held, -2, 1) + 0.16 * island * (noise(places * 4.2 / island, seed + 6) - 0.5)
    inward = np.clip((edges(bent.astype(np.float32), seed) * island - open_) / round_, 0, 1)
    shape = (1 - (1 - inward) ** 2) ** 0.62 * (1 + 0.25 * np.clip(held, 0, 1) * np.exp(-((inward - 0.9) / 0.5) ** 2))
    return replace(coat, depth=(coat.depth * shape * coat.depth.sum() / max((coat.depth * shape).sum(), 1e-6)).astype(np.float32))


@lru_cache(maxsize=32)
def pitted(coat: Coat, size: float = 0.018, amount: float = 0.12, *, seed: int = 6, whole: bool = False) -> Coat:
    """Bubbles that broke too late to heal: a bare floor and a raised lip. With ``whole`` they did not break, and stand as blisters."""
    near, _, luck = cells((coat.grid.places / (size * 3.4)).astype(np.float32), seed, amount)
    away = near * 3.4 / (0.35 + 0.75 * luck)
    if whole:
        dome = np.sqrt(np.clip(1 - away ** 2, 0, 1)) * size * (0.35 + 0.75 * luck) / 0.008
        return replace(coat, depth=(coat.depth + 0.9 * dome * np.clip(coat.depth / 0.2, 0, 1)).astype(np.float32))
    shape = np.clip((away - 0.62) / 0.35, 0, 1) + 0.55 * np.exp(-((away - 1.12) / 0.22) ** 2)
    return replace(coat, depth=(coat.depth * np.where(near < 2, shape, 1)).astype(np.float32))


@lru_cache(maxsize=32)
def shivered(coat: Coat, *, seed: int = 7) -> Coat:
    """A glaze that is squeezed by its clay, and has sprung off the lip in flakes with sharp edges."""
    grid = coat.grid
    from_lip = np.abs(np.arange(len(grid.line)) - grid.lip)[:, None] * grid.step
    near, second, luck = cells((grid.places / 0.055).astype(np.float32), seed)
    off = (luck > 0.42 + from_lip / 0.13) & (second - near > 0.05)
    return replace(coat, depth=np.where(off, 0, coat.depth).astype(np.float32))
