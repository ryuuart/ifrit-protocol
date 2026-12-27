"""What goes wrong with a glaze, as what each does to its depth: it draws back, a bubble breaks in it, it springs off an edge."""

from dataclasses import replace
from functools import lru_cache

import numpy as np

from .flow import Coat
from .forms import clouds, noise
from .nets import cells


@lru_cache(maxsize=32)
def crawled(coat: Coat, island: float = 0.12, gap: float = 0.22, *, seed: int = 5, everywhere: bool = False) -> Coat:
    """A coat that cracked as it dried and drew back when it melted, into islands with fat round edges and bare clay between.

    None of it is lost: what has left the gaps stands on the islands.
    """
    places = coat.grid.places / island
    bent = places + 0.35 * np.stack([noise(places * 2.3 + 11 * part, seed + part) - 0.5 for part in range(3)], -1)
    near, second, _ = cells(bent.astype(np.float32), seed)
    open_ = np.clip((clouds(coat.grid.places * 3.0 + 1, seed + 5) - 0.40) / 0.16, 0, 1) * gap if not everywhere else np.full(coat.depth.shape, gap)
    inward = (second - near) / 2 - open_ / 2
    edge = np.clip(inward / 0.13, 0, 1)
    shape = np.sqrt(np.clip(1 - (1 - edge) ** 2, 0, 1)) * (1 + 0.75 * np.exp(-((inward - 0.12) / 0.09) ** 2) * (open_ > 0.01))
    shape = np.where(open_ > 0.01, shape, 1)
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
