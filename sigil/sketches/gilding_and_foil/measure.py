"""What is read back from the drawings and the pictures of a sheet."""

from dataclasses import replace
from functools import lru_cache
from math import ceil, sqrt

import numpy as np

from sigil import Graphics, Path, render, sketch
from sigil.elements import canvas
from sigil.finishing import COTTON, FOIL, SMOOTH, sheet
from sigil.text import layout

POINT = 25.4 / 72 * 4                   # units in a point, a unit being a quarter of a millimetre
ROUGH = replace(COTTON, tooth=0.9)      # a sheet that was dried on a coarse felt
FOILED = replace(FOIL, reach=0.24, struck=-0.35)       # small work is pressed harder than a solid is, and not so deep
FINE = 48                               # pixels to a unit where small type is measured: with fewer, the soft edge of the film heals what is broken


def pixels(drawing, wide: float, high: float, fine: float) -> np.ndarray:
    """One drawing of a material, how light each place of it is, from 0 to 1."""
    @sketch(size=(round(wide), round(high)), pixel_ratio=fine)
    def shown():
        def draw(pen: Graphics) -> None:
            pen.image(drawing.source, 0, 0, wide, high)
        return canvas(draw, width=wide, height=high)

    drawn = render(shown)
    return np.frombuffer(drawn.rgba8(), np.uint8).reshape(drawn.height, drawn.width, 4)[..., 0] / 255


TURNS = 180                             # how many ways one looks out of the eye of a letter, and so how fine a share of the way round is
PLACES = ((0, 0), (0.7, 0.4), (1.3, 2.1), (2.2, 1.1))  # where on the grain each count lies, in units


@lru_cache(maxsize=4)
def ring(face: str) -> tuple[Path, np.ndarray]:
    """The letter e of a face, 100 units large, and for every way out of its eye twelve places across the stroke that shuts it there."""
    letter = layout("e", font_family=face, font_size=100).outline()
    left, top, wide, high = min(letter.subpaths(), key=lambda part: abs(part.area())).bounds()
    x, y, reach, across = left + wide / 2, top + high / 2, np.arange(0.3, 60, 0.3), []
    for way in np.linspace(0, 2 * np.pi, TURNS, endpoint=False):
        inside = np.array([letter.contains(x + far * np.cos(way), y + far * np.sin(way)) for far in reach])
        begins = int(np.argmax(inside))
        ends = begins + max(int(np.argmin(inside[begins:])), 1)
        # What is seen at the very edge is part foil and part sheet, so neither is asked.
        far = np.linspace(reach[begins], reach[ends - 1], 14)[1:-1]
        across.append(np.column_stack([x + far * np.cos(way), y + far * np.sin(way)]))
    return letter, np.array(across)


@lru_cache(maxsize=128)
def broken(face: str, size: float, rough: bool, place: tuple[float, float], count: int = 240) -> np.ndarray:
    """The longest break round the eye of each of some hundreds of letters e in foil, as a share of the way round it.

    It is broken in a direction where no foil is left across the whole stroke there. A letter with none has a ring of metal round its eye."""
    letter, across = ring(face)
    em = size * POINT
    left, top, wide, high = (em * each / 100 for each in letter.bounds())
    step, line = wide + 2, high + 2
    columns = ceil(sqrt(count * line / step))
    rows = ceil(count / columns)
    whole, stands = Path(), []
    for number in range(columns * rows):
        x, y = 1 + (number % columns) * step + place[0] - left, 1 + (number // columns) * line + place[1] - top
        stands.append((x, y))
        whole.extend(letter.transformed((em / 100, 0, 0, em / 100, x, y)))
    width, height = ceil(columns * step + 4), ceil(rows * line + 4)
    fine = min(FINE, max(4, 480 / em))
    metal = pixels(sheet((whole, FOILED), stock=ROUGH if rough else SMOOTH, width=width, height=height).metallic_texture, width, height, fine)
    at = ((np.array(stands)[:, None, None] + across[None] * em / 100) * fine).astype(int)
    bare = ~(metal[at[..., 1], at[..., 0]] > 0.5).any(axis=-1)
    run, longest = np.zeros(len(bare), dtype=int), np.zeros(len(bare), dtype=int)
    for way in range(2 * TURNS):        # twice round, for a break may lie where the count began
        run = np.where(bare[:, way % TURNS], run + 1, 0)
        longest = np.maximum(longest, run)
    return np.minimum(longest, TURNS) / TURNS
