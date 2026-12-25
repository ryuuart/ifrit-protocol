"""What a scene that is an element answers of where its things are seen: a place on the page, and a ray under one.

The scene is an element, so it is asked on the page: a point of space comes
to the point of the frame where it is seen, through the camera and then
through the place and the transforms of the element, and a point of the frame
to the ray of space that is seen there.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, NamedTuple

from sigil import _native
from sigil._checked import Vector
from sigil._length import number
from sigil.elements import measuring
from .thing import Vector3
from .thing import point as a_point

if TYPE_CHECKING:
    from sigil.arrange import Rectangle
    from sigil.elements import Placed
    from sigil.elements.thing import Thing
    from sigil.geometry import Transform

__all__ = ["ANSWERS", "Projected", "Ray"]


class Projected(NamedTuple):
    """Where on the page a point of a scene is seen, as ``scene.project(point)`` answers it: ``x, y, in_front``."""

    x: float
    y: float
    #: Whether the point is in front of the camera, and no nearer than its ``near``. ``x`` and ``y`` say nothing of one
    #: that is not.
    in_front: bool


class Ray(NamedTuple):
    """All that lies one way from a point of a scene, as ``scene.ray(x, y)`` answers it: ``origin, direction``."""

    origin: Vector
    #: Which way it goes, one unit long.
    direction: Vector


def _seen(scene: Thing, name: str) -> tuple[_native.KeptScene, Transform, Rectangle]:
    """A scene as the engine keeps it with all that was written until now, how its element comes to the page, and the room
    in that it is seen in."""
    placed: Placed = scene._where(name)
    stage, room = placed.element.kind._shows(placed)
    if room.width <= 0 or room.height <= 0:
        raise ValueError(f"'{name}' is asked of {scene!r}, which has no room on the page and shows nothing: give it, or what "
                         "holds it, a width and a height")
    return stage.seen(), measuring.standing(placed), room


def _within(scene: Thing, name: str, x: float, y: float, whole: Transform, room: Rectangle) -> tuple[float, float]:
    """A point of the page counted from the upper left corner of the room a scene is seen in."""
    try:
        across, down = whole.inverse().apply(number("x", x), number("y", y))
    except ValueError:
        raise ValueError(f"'{name}' is asked of {scene!r}, which is flattened on the page by a scale of 0, so nothing is seen "
                         "at a point of it: ask while its scale is another") from None
    return across - room.x, down - room.y


def project(scene: Thing, point: Sequence[float] | Vector3) -> Projected:
    """The point of the page where a point of the scene is seen, and whether that is in front of the camera.

    A label with ``left`` and ``top`` of these in the whole page sits on
    what is there. three.js has it as ``vector.project(camera)``, in a
    frame that goes from -1 to 1.
    """
    kept, whole, room = _seen(scene, "project")
    (x, y), in_front = kept.project(a_point(point), room.width, room.height)
    return Projected(*whole.apply(room.x + x, room.y + y), in_front)


def ray(scene: Thing, x: float, y: float) -> Ray:
    """All of the scene that may be seen at a point of the page, as where it starts and which way it goes.

    It starts at the camera, or on the plane that is on where it has no
    perspective. three.js has it as ``raycaster.setFromCamera(point, camera)``.
    """
    kept, whole, room = _seen(scene, "ray")
    origin, direction = kept.ray(*_within(scene, "ray", x, y, whole, room), room.width, room.height)
    return Ray(tuple(origin), tuple(direction))


#: What a scene that is an element is asked, by name.
ANSWERS: Mapping[str, Callable[..., Any]] = {"project": project, "ray": ray}
