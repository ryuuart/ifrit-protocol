"""The same plant by day, picked and laid on a table: a whole husk, a leaf and a berry, each lit by one sun from above and to the left."""

from functools import cache

import numpy as np

from sigil import Image
from sigil.compositor import stack

from .form import FINE, numbers, over, picture, shown, tube
from .husk import Husk, by_a_light, left_over, whole
from .leaf import Leaf
from .look import still
from .shot import HEIGHT, LANTERN, LEAVES, NOON, SIZE, STALKS, STEM, WIDTH, pond

SUN = -0.55, -0.70, 0.62                        # which way it is: to the left, up, and toward the viewer
WARM, BLUE_SKY = np.array([1.0, 0.95, 0.86]), np.array([0.82, 0.92, 1.0])


def in_the_sun(hung: Husk, size: tuple[float, float], skin):
    return hung.half_of_it(False, size, by_a_light(None, 0, sky_strength=0.42, sky=BLUE_SKY, sun=SUN, sun_strength=1.5), skin)


@cache
def husk(size: tuple[float, float], hung: Husk) -> Image:
    """A husk that has all of its skin, in the sun."""
    return shown(in_the_sun(hung, size, whole)[0])


@cache
def gaps(size: tuple[float, float], hung: Husk) -> Image:
    """Where the same husk has no skin at the end of a winter, as a black that covers."""
    cast, gap = in_the_sun(hung, size, left_over)
    return picture(np.zeros((*gap.shape, 3)), gap * cast.cover)


@cache
def leaf(size: tuple[float, float], held: Leaf) -> Image:
    return shown(held.cast(size, sky=WARM, sky_from=SUN, sky_strength=3.6))


@cache
def berry(size: tuple[float, float], x: float, y: float, radius: float) -> Image:
    """A ripe one, that gives no light: a ball with a skin that shines."""
    down, across = (np.mgrid[0:int(size[1] * FINE), 0:int(size[0] * FINE)] + 0.5) / FINE
    one, other = (across - x) / radius, (down - y) / radius
    away = np.hypot(one, other)
    facing = np.dstack([one, other, np.sqrt(np.clip(1 - away ** 2, 0, 1))])
    sun = np.array(SUN) / np.linalg.norm(SUN)
    halfway = (sun + (0, 0, 1)) / np.linalg.norm(sun + (0, 0, 1))
    light = (1.9 * np.clip(facing @ sun, 0, 1) + 0.30 - 0.16 * other)[..., None] * np.array([0.72, 0.060, 0.016]) + 2.4 * (np.clip(facing @ halfway, 0, 1) ** 90)[..., None] * WARM
    return picture(numbers(light), np.clip((1 - away) * radius * FINE + 0.5, 0, 1))


@cache
def against_the_light(size: tuple[float, float], held: Leaf) -> Image:
    """A leaf on a table of light: only what comes through it, as a share of what falls on its back."""
    cast = held.cast(size, sky=np.ones(3), sky_from=(0, 0, -1), sky_strength=1.0)
    return picture(np.power(np.clip(cast.light / np.maximum(cast.cover, 1e-4)[..., None], 0, 1), 1 / 2.2), cast.cover)


def twig(places, facing):
    return (0.25 + 1.5 * np.clip(facing @ (np.array(SUN) / np.linalg.norm(SUN)), 0, 1))[..., None] * np.array([0.20, 0.17, 0.09])


@cache
def by_day() -> Image:
    """The shot at noon in the autumn before: the pond in the sun, the leaves, and the husk with its skin whole."""
    stems = [tube(*each, SIZE, twig) for each in (STEM, *STALKS)]
    leaves = over([LEAVES[name].cast(SIZE, sky=WARM, sky_from=SUN, sky_strength=3.0) for name in ("beyond", "behind", "far", "back", "lit")])
    return still(stack(pond(NOON), shown(over([*stems, leaves])), husk(SIZE, LANTERN)), WIDTH, HEIGHT, fine=FINE)
