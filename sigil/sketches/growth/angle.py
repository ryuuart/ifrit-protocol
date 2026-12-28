"""The rule of a seed head: each seed is dealt the same angle past the last, and is pushed out by those that come after it."""

from collections.abc import Callable
from math import pi, radians, sqrt, tau

import numpy as np

from sigil import Graphics, Path, Transform, kit, paths, shapes
from sigil.elements import Element, box
from sigil.plot import label as named
from sigil.plot import area, rules

from growth.drawing import FAINT, GOLDEN, INK, RED, broken, filled, line, pictured, stroked

ANGLES = (137.3, 137.4, 137.5, 137.6, 137.7)
FRACTIONS = ((1, 3), (1, 4), (2, 5), (3, 8), (5, 13), (8, 21))
SEEDS = 1000


def head(count: int, angle: float = GOLDEN, power: float = 0.5) -> np.ndarray:
    """Where the seeds stand, the oldest first, in units in which each has an area of pi: at the root of its age, for equal room."""
    age = np.arange(count) + 0.5
    away, turned = age ** power, radians(angle) * age
    return np.stack([away * np.cos(turned), away * np.sin(turned)], axis=1)


def arms(count: int, angle: float = GOLDEN, most: int = 3) -> list[int]:
    """The spirals that are seen at the rim: how many seeds before a seed its nearest neighbours were dealt, the nearest first.

    Seeds that many apart lie in a row, and there are that many such rows.
    """
    seeds = head(count, angle)
    rim = np.arange(max(count // 2, count - 160), count)
    apart = {lag: float(np.hypot(*(seeds[rim] - seeds[rim - lag]).T).mean()) for lag in range(1, min(count // 2, 260))}
    return sorted(apart, key=apart.__getitem__)[:most]


def held(angles, count: int) -> np.ndarray:
    """The share of a head that equal discs hold when the two seeds nearest each other touch, for each of many angles.

    Two seeds of ages n and n - d are apart by the root of n + (n - d) - 2 root(n (n - d)) cos(d a). Along n that is least where
    it comes to d sin(d a), or at one end of the head, so each d is asked once and not each pair of seeds.
    """
    angles = np.radians(np.asarray(angles, dtype=float))
    least = np.full(angles.shape, np.inf)
    for lag in range(1, min(count - 1, 400)):
        across = np.cos(lag * angles)
        with np.errstate(divide="ignore"):
            best = np.where(across > 0, lag / 2 * (1 + 1 / np.sqrt(np.maximum(1 - across ** 2, 1e-12))), 0)
        age = np.clip(best, lag + 0.5, count - 0.5)
        least = np.minimum(least, 2 * age - lag - 2 * np.sqrt(age * (age - lag)) * across)
    return least / 4


def seed_head(angle: float, count: int = SEEDS, power: float = 0.5, single: bool = False, size: float = 1.0, pad: float = 8) -> Callable:
    """A head from above, the seeds larger with age as they swell, and in red one arm of each family of spirals that is seen."""
    seeds = head(count, angle, power)
    first, second = sorted(arms(count, angle)[:2])
    # Two families are drawn only where neither is a part of the other.
    rows = [np.arange(count - 1 - lag // 3, 0, -lag)[::-1] for lag in ((first,) if second % first == 0 or single else (first, second))]
    share = np.sqrt((np.arange(count) + 0.5) / count)

    def draw(pen: Graphics) -> None:
        reach = min(pen.width, pen.height) / 2 - pad
        unit = reach / np.hypot(*seeds.T).max()
        at = seeds * unit + (pen.width / 2, pen.height / 2)
        swell = size * reach / sqrt(count) * (0.34 + 0.38 * share)
        filled(pen, INK)
        pen.instances(shapes.circle(), at, scale=swell)
        for arm in rows:
            stroked(pen, RED, 1.2)
            line(pen, at[arm])
            filled(pen, RED)
            pen.instances(shapes.circle(), at[arm], scale=swell[arm] * 1.15)
    return draw


def counted(angle: float, count: int = SEEDS) -> str:
    """The arms of a head in words, as many families as are seen as near to one another."""
    first, second = sorted(arms(count, angle)[:2])
    return f"{first} arms" if second % first == 0 else f"{first} and {second}"


def one_word() -> Element:
    """The golden head, and the same call at five angles a tenth of a degree apart."""
    share = held([GOLDEN, *ANGLES], SEEDS)
    small = (kit.figure(pictured(seed_head(angle), 196), label=f"{angle}°", code=counted(angle),
                        caption=f"Holds {share[at + 1]:.3f} of its disc.") for at, angle in enumerate(ANGLES))
    return box(
        kit.figure(pictured(seed_head(GOLDEN, pad=12), 412), label=f"{GOLDEN:.3f}°", code=f"on_ring(x, y, sqrt(age), {GOLDEN:.3f} * age)",
                   caption=f"A thousand seeds, larger as they are older. Two families of spirals cross at the rim, {counted(GOLDEN)}. Discs that just touch "
                           f"would hold {share[0]:.3f} of it, and only angles within a hundredth of a degree hold as much."),
        box(kit.comparison(*small),
            kit.comparison(*(kit.figure(pictured(seed_head(360 * part / whole, 420, size=0.8), 128), label=f"{part}/{whole} of a turn",
                                        code=f"{360 * part / whole:.2f}°", caption=f"{arms(420, 360 * part / whole)[0]} spokes") for part, whole in FRACTIONS)),
            gap=16),
        display="grid", grid_template_columns="412px 1fr", gap=20)


def comb() -> Element:
    """The share that is held, for every angle there is."""
    angles = np.arange(60, 180.001, 0.02)
    small, large = held(angles, 300), held(angles, 1000)
    top = angles[int(np.argmax(np.where(np.abs(angles - GOLDEN) > 3, large, 0)))]
    return kit.figure(
        kit.chart(area(list(zip(angles, small)), fill=FAINT), area(list(zip(angles, large)), fill=INK), rules(x=list(ANGLES), stroke=RED, stroke_width=0.6),
                  named(f"{GOLDEN:.1f}°", GOLDEN, held([GOLDEN], 1000)[0], text_align="right", offset=(-9, -7), color=RED, font_weight=700),
                  named(f"{top:.1f}°", top, held([top], 1000)[0], text_align="center", offset=(0, -8)),
                  x=(60, 180), y=(0, 0.68), y_ticks=(0, 0.2, 0.4, 0.6), x_ticks=[60, 80, 100, 120, 140, 160, 180], height=170),
        label="Every angle", code="min(2 n - d - 2 sqrt(n (n - d)) cos(d a)) / 4",
        caption=f"The share held, from 60° to 180° by fiftieths of a degree. Every fraction of a turn cuts it to nothing, and the more seeds, the finer the "
                f"fractions that do. The tallest tooth stands. The next, {top:.1f}°, is the angle of 1, 3, 4, 7, 11. Black is a thousand seeds, grey three hundred. In red, the five angles above.")


LEAF = Path.from_svg("M 0 0 C 10 -14, 34 -19, 62 -4 C 66 -2, 66 2, 62 4 C 34 19, 10 14, 0 0 Z")


def rosette(share: float, count: int) -> tuple[list[Path], float]:
    """Leaves up a stem as they are seen from above, and the ground that they shade, in leaves."""
    leaves = [LEAF.transformed(Transform.rotate(tau * share * at - pi / 2)) for at in range(count)]
    return leaves, paths.union(*leaves).area() / LEAF.area()


def leaf_figure(share: float, name: str, count: int = 8) -> Element:
    leaves, shaded = rosette(share, count)

    def draw(pen: Graphics) -> None:
        pen.translate(pen.width / 2, pen.height / 2)
        pen.scale(0.94)
        for at, leaf in enumerate(leaves):
            level = 205 - 150 * at / (count - 1)
            pen.fill(f"rgb({level} {level} {level - 8})")
            pen.stroke(kit.PALETTE.cell)
            pen.stroke_width(1)
            pen.path(leaf)
    return kit.figure(pictured(draw, 150), label=name, code=f"{shaded:.1f} of {count} leaves", caption="")


def up_a_stem() -> Element:
    return kit.figure(kit.comparison(leaf_figure(1 / PHI_TURN, "Golden"), leaf_figure(1 / 3, "1/3"), leaf_figure(1 / 2, "1/2"), gap=8),
                      caption="The same angle up a stem, eight leaves from above, the youngest darkest. Under each is the ground they shade.")


PHI_TURN = 360 / GOLDEN


def section() -> list[Element]:
    crowded = seed_head(GOLDEN, power=1.0, size=0.55)
    return [
        one_word(),
        box(comb(), up_a_stem(), broken(pictured(crowded, 150), label="No room made", code="r = age, for sqrt(age)",
                                        caption="The angle is right. Each is pushed out by one step, however much ground it has: a crowd, and a bare rim."),
            display="grid", grid_template_columns="1fr 400px 190px", gap=20),
    ]
