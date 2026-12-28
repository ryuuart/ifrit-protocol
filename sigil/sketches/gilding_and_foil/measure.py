"""What is read back from the drawings and the pictures of a sheet."""

from dataclasses import replace
from functools import lru_cache

import numpy as np

from sigil import Graphics, render
from sigil import sketch
from sigil.elements import Tree, canvas
from sigil.finishing import COTTON, FOIL, SMOOTH, sheet

from gilding_and_foil.artwork import GILT

POINT = 25.4 / 72 * 4                   # units in a point, a unit being a quarter of a millimetre
ROUGH = replace(COTTON, tooth=0.9)      # a sheet that was dried on a coarse felt
FOILED = replace(FOIL, reach=0.24, struck=-0.35)       # small work is pressed harder than a solid is, and not so deep
FINE = 24                               # pixels to a unit where a sheet is measured: with fewer, a stroke and a hole share one


def pixels(drawing, wide: float, high: float, fine: float) -> np.ndarray:
    """One drawing of a material, how light each place of it is, from 0 to 1."""
    @sketch(size=(round(wide), round(high)), pixel_ratio=fine)
    def shown():
        def draw(pen: Graphics) -> None:
            pen.image(drawing.source, 0, 0, wide, high)
        return canvas(draw, width=wide, height=high)

    drawn = render(shown)
    return np.frombuffer(drawn.rgba8(), np.uint8).reshape(drawn.height, drawn.width, 4)[..., 0] / 255


def pieces(on: np.ndarray) -> np.ndarray:
    """A number for each place of a plan, the same for all that hang together and 0 where there is nothing."""
    runs, owner, before = [], [], []

    def head(run: int) -> int:
        while owner[run] != run:
            owner[run] = owner[owner[run]]
            run = owner[run]
        return run

    for row, line in enumerate(on):
        turns = np.flatnonzero(np.diff(np.concatenate([[False], line, [False]]).astype(np.int8)))
        now = []
        for start, end in zip(turns[::2], turns[1::2]):
            place = len(runs)
            runs.append((row, start, end))
            owner.append(place)
            for other in before:
                if runs[other][1] < end and runs[other][2] > start:
                    owner[head(place)] = head(other)
            now.append(place)
        before = now
    marked = np.zeros(on.shape, dtype=np.int32)
    for place, (row, start, end) in enumerate(runs):
        marked[row, start:end] = head(place) + 1
    return marked


@lru_cache(maxsize=64)
def closed(face: str, size: float, rough: bool) -> float:
    """Of a few dozen letters e, the share whose eye is still shut. One cut anywhere round it lets the sheet outside in, and the letter is a c."""
    em = size * POINT
    across, down = (12, 6) if size < 24 else (8, 4)
    step, line = 0.66 * em + 2, 0.80 * em + 2
    wide, high = across * step, down * line
    page = Tree(wide, high)

    def draw(pen: Graphics) -> None:
        pen.fill(GILT)
        for place in range(across * down):
            pen.text("e", (place % across) * step + 1 + 0.06 * em, (place // across + 1) * line - 1 - 0.12 * em, font_family=face, font_size=em)

    page.render([canvas(draw, width=wide, height=high)])
    fine = max(4, min(FINE, 480 / em))
    metal, intact = (pixels(sheet((page, {GILT: finish}), stock=ROUGH if rough else SMOOTH).metallic_texture, wide, high, fine) > 0.5
                     for finish in (FOILED, replace(FOILED, reach=None)))
    fields, now = pieces(~intact), pieces(~metal)
    sizes = np.bincount(fields.ravel())
    outside = fields[0, 0]
    eyes = [field for field in np.flatnonzero(sizes) if field not in (0, outside) and sizes[field] > (0.05 * em * fine) ** 2]
    out = now[0, 0]
    return sum(not np.any(now[fields == eye] == out) for eye in eyes) / len(eyes)
