"""Photographs of the square: one world of each size, rendered as often as there are places to look from."""

from collections.abc import Sequence
from functools import cache

import numpy as np

from sigil import Image
from sigil.world import Object, Scene, World

from scene_through_a_camera.square import AIR, ON_A_SLAB, SLAB, SLAB_STONE, SOUTH_WALL, lights, moving, standing

DENSITY = 2                                     # pixels to a unit of the page
AT = 7.0                                        # the second that every still is of


@cache
def _world(width: float, height: float) -> World:
    return World(width, height)


def still(mesh, worn, **said) -> Object:
    """A part of the square as a value, that any number of photographs may hold."""
    return Object(mesh, worn, **said)


@cache
def coloured() -> tuple[Object, ...]:
    return tuple(standing(still))


@cache
def open_to_the_south() -> tuple[Object, ...]:
    """The square without its south wall, and so without its shadow, for a camera that stands beyond it."""
    return tuple(standing(still, without=SOUTH_WALL))


@cache
def alone() -> tuple[Object, ...]:
    """The square without the country round it, for a camera that has no horizon."""
    return tuple(standing(still, land=False))


@cache
def modelled() -> tuple[Object, ...]:
    """The square as a model on a slab, for one who looks at it from outside."""
    return (*standing(still, land=False, ground=ON_A_SLAB), Object(SLAB, SLAB_STONE))


def photographed(view, width: float, height: float, things: Sequence[Object] | None = None, *, density: float = DENSITY, moved: bool = True, lit: Sequence | None = None, also: Sequence = (), at: float = AT, **said) -> Image:
    """What a camera sees of the square, as an image.

    What a component makes stands in one scene of the page. A World has no part in the page and shows a Scene of values, so the few
    things that differ from picture to picture are made here and handed over as what they come to.
    """
    # A drawing that a wall wears is made larger with the pixel ratio, an image too, which has no more in it: so the world is larger in its place.
    world = _world(width * density, height * density)
    made = [*(moving(at, tuple(view.position)) if moved else []), *also]
    bodies = [Object(body.mesh, body.material, tuple(body.position), tuple(body.quaternion), tuple(body.scale), instances=body.instances) for body in made]
    world.render(Scene(objects=(*(coloured() if things is None else things), *bodies), lights=tuple(lights() if lit is None else lit), camera=view, **{**AIR, "ambient_intensity": None, **said}))
    return world.image()


def pixels(image: Image) -> np.ndarray:
    """Red, green and blue from 0 to 1, rows from the top."""
    return np.frombuffer(image.rgba8(), np.uint8).reshape(image.height, image.width, 4)[..., :3] / 255
