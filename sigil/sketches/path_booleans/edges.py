"""Edges dressed for a reason, and rules of x and y that bend a whole outline."""

from collections.abc import Callable
from math import pi

import numpy as np

from path_booleans.workshop import lettered, placed, widened
from sigil import Path, motion, paths, shapes


def waved(outline: Path, reach: float, wavelength: float, wave: Callable = motion.sine, base: float = 0) -> Path:
    """The edge moved out and in by a wave, a whole number of them round each contour.

    ``displace`` counts along all of a path's contours as one length, so each is moved by itself.
    """
    moved = Path()
    for contour in outline.subpaths():
        length = contour.length()
        count = max(1, round(length / wavelength))
        moved.extend(paths.displace(contour, lambda along: base + reach * wave(along / length * count, -1, 1),
                                    step=length / count / 24))
    return paths.union(moved)


def pinked(outline: Path, deep: float, wide: float) -> Path:
    """Teeth cut into an edge, as shears with toothed blades do: nothing is added."""
    return paths.intersect(outline, waved(outline, deep / 2, wide, motion.triangle, base=-deep / 2))


COLLAR = paths.subtract(shapes.sector(start="-10deg", end="190deg", inner_radius=0.55, radius=112), Path.rect(-200, -200, 400, 200))


def scalloped(collar: Path, radius: float, reach: float, count: int) -> Path:
    """A round of lace on the outer side alone: a half disc for each scallop, a hole in each, and the inner side as it was."""
    turns = (np.arange(count) + 0.5) * pi / count
    places = np.stack([radius * np.cos(turns), radius * np.sin(turns)], 1)
    lobes, eyes = pi * radius / count / 2 * 1.04, reach * 0.4
    return paths.subtract(paths.union(collar, *(Path.circle(x, y, lobes) for x, y in places)), *(Path.circle(x, y, eyes) for x, y in places))


def torn(sheet: Path, side: float, reach: float, seed: int) -> Path:
    """What is left of a sheet that was torn down one side: chance, in steps that halve as they go finer."""
    left, top, width, height = sheet.bounds()
    down = np.linspace(0, 1, 260)
    ragged = sum(reach / 2 ** octave * np.interp(down, np.linspace(0, 1, 5 * 2 ** octave), motion.random(np.arange(5 * 2 ** octave), -1, 1, seed=seed + octave))
                 for octave in range(5))
    away = Path.polygon([(left + width + 9, top - 9), *zip(left + side + ragged, top - 1 + down * (height + 2)), (left + width + 9, top + height + 9)])
    return paths.subtract(sheet, away)


def rolled(radius: float) -> Callable:
    """The flat of a cone, for a strip whose middle line keeps its length: as far down as up, so the area stays what it was."""
    return lambda x, y: ((radius - y) * np.sin(x / radius), radius - (radius - y) * np.cos(x / radius))


def spun(by: float, inner: float, outer: float) -> Callable:
    """Each place turned about 0, 0 by its share of the way from an inner circle to an outer one."""
    def rule(x, y):
        far = np.hypot(x, y)
        turn = np.arctan2(y, x) + by * np.clip((far - inner) / (outer - inner), 0, 1)
        return far * np.cos(turn), far * np.sin(turn)
    return rule


def bottle(y, half: float = 33.0, waist: float = 0.34):
    """How wide a bottle is at a height, as a share of its widest."""
    return 1 - waist * np.exp(-(y / 17.0) ** 2)


def drawn_in(x, y):
    """Where film goes that shrinks onto the bottle, seen flat: every row comes in to as wide as the bottle is there."""
    return x * bottle(y), y


def let_out(x, y):
    """The other way about: what is printed on the film for the bottle to show what was wanted."""
    return x / bottle(y), y


SLEEVE = paths.subtract(Path.rect(-80, -30, 160, 60), lettered("FILTER", 34, font_weight=700))
MARK = paths.union(paths.subtract(Path.circle(0, 0, 18), Path.circle(0, 0, 13.6)), lettered("R", 20, font_weight=700))
FILM = Path.rect(-33, -40, 66, 80)


def printed(mark: Path, film: Path) -> Path:
    """A mark let out for the bottle. One that is then wider than its film is refused."""
    wide = mark.transformed(let_out, step=0.6)
    if paths.subtract(wide, film).area() > 1e-6:
        raise ValueError("the mark runs off the film once it is let out: make it smaller, or the waist of the bottle less deep")
    return wide


SLOT = 3.4                                      # how wide the cutter is that makes the slots of the disc


def disc(slots: int = 9) -> tuple[Path, list[Path]]:
    """A brake disc's ring, and the middle line of each of its slots, as straight as a spoke."""
    ring = paths.subtract(Path.circle(0, 0, 70), Path.circle(0, 0, 38), *(Path.circle(*at, 3) for at in _round(6, 44)))
    return ring, [placed(Path.line(0, -63.3, 0, -51.7), turn=2 * pi * at / slots) for at in range(slots)]


def slotted(lines: list[Path], rule: Callable, bent_first: bool = True) -> Path:
    """Slots along bent lines: each line bent and then cut as wide as its cutter, or cut out straight and then bent, width and all."""
    if bent_first:
        return paths.union(*(widened(line.transformed(rule, step=0.5), SLOT) for line in lines))
    return paths.union(*(widened(line, SLOT) for line in lines)).transformed(rule, step=0.5)


def _round(count: int, radius: float) -> list[tuple[float, float]]:
    turns = np.arange(count) * 2 * pi / count
    return [*zip(radius * np.cos(turns), radius * np.sin(turns))]
