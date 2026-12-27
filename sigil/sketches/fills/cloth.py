"""Cloth: runs of dyed thread one way, runs the other, and a small square of which thread lies on top. The colours between are never dyed."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from sigil import Image, io
from sigil.compositor import layer, stack
from sigil.fills import stripes, tile
from sigil.masks import mask

ECRU, NAVY, RED, WHITE = "#efe6d2", "#28406b", "#c8202f", "#f8f4ea"
Runs = Sequence[tuple[str, float]]

# A run is a colour and how many threads of it. A name has the runs of the warp, and those of the weft.
STRIPED: Runs = [(ECRU, 12), (NAVY, 2), (ECRU, 2), (NAVY, 6), (ECRU, 2), (NAVY, 2)]
CHECKED: Runs = [(RED, 12), (WHITE, 12)]
CLAN: Runs = [("#1f4a37", 16), ("#12181c", 4), ("#23407a", 12), (RED, 3), ("#23407a", 12), ("#12181c", 4), ("#e8bd45", 2), ("#12181c", 3)]
SETTS: dict[str, tuple[Runs, Runs]] = {"Ticking": (STRIPED, [(ECRU, 8)]), "Gingham": (CHECKED, CHECKED), "Tartan": (CLAN, CLAN)}


def steps(threads: int) -> np.ndarray:
    """A twill: over two and under two, a thread farther along on every row."""
    return np.array([[(row - column) % threads < threads // 2 for column in range(threads)] for row in range(threads)])


# A draft is a row for a weft thread and a column for a warp thread, white where the warp lies on top.
WEAVES: dict[str, np.ndarray] = {
    "Plain": np.array([[1, 0], [0, 1]], bool), "Twill, 2 over 2": steps(4),
    "Herringbone": np.concatenate([np.tile(steps(4), (1, 2)), np.tile(steps(4), (1, 2))[:, ::-1]], 1)}


def draft(weave: str) -> Image:
    """A weave as the small picture that it is, a pixel to a crossing."""
    return io.image(np.repeat(WEAVES[weave][..., None] * np.uint8(255), 3, 2))


def round_thread(angle: str, thread: float):
    """The light on threads that lie side by side: each is dark where it meets the next."""
    return layer(stripes(("#ffffff", 0.62 * thread), ("#8f8a86", 0.38 * thread), softness=0.36 * thread, angle=angle, x=0.31 * thread,
                         y=0.31 * thread),
                 blend_mode="multiply")


def cloth(sett: str, weave: str, thread: float, room: tuple[float, float], lit: bool = False, start: int = 0):
    """Any sett in any weave: the weft, and over it the warp wherever the draft has it on top. ``thread`` is how wide one is,
    and ``start`` the thread of both setts that lies in the corner."""
    warp, weft = SETTS[sett]
    down, across = stripes(*warp, angle="90deg", scale=thread, x=-start * thread), stripes(*weft, scale=thread, y=-start * thread)
    if lit:
        down, across = stack(down, round_thread("90deg", thread)), stack(across, round_thread("180deg", thread))
    high, wide = WEAVES[weave].shape
    # workaround: a tile enlarged by its nearest pixel reads one place in each pixel of the page, so threads finer than those are read smoothly.
    on_top = tile(draft(weave), size=(wide * thread, high * thread), image_rendering="pixelated" if thread >= 1 else "auto")
    return stack(across, mask(down, on_top, mode="luminance", size=room))
