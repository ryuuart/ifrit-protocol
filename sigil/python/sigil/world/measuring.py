"""What a scene that is an element answers of where its things are seen: a place on the page, and a ray under one.

The scene is an element, so it is asked on the page: a point of space comes
to the point of the frame where it is seen, through the camera and then
through the place and the transforms of the element, and a point of the frame
to the ray of space that is seen there.
"""

from __future__ import annotations

import numbers
from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, NamedTuple

from sigil._checked import Vector
from sigil._checked import numbers as checked
from sigil.elements import measuring
from sigil.elements import paint as painting
from sigil.signals import owner as owners
from .thing import Vector3
from .thing import point as a_point

if TYPE_CHECKING:
    from sigil.arrange import Rectangle
    from sigil.elements import Placed
    from sigil.elements.thing import Thing
    from sigil.geometry import Transform
    from .objects import Body
    from .stage import Stage

__all__ = ["ANSWERS", "Intersection", "Projected", "Ray"]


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


class Intersection(NamedTuple):
    """Where a ray meets a body, as ``scene.raycast(...)`` answers it."""

    #: How far along the ray it is, in units of the scene.
    distance: float
    #: Where it is in the scene.
    point: Vector
    #: Which way the side that is met faces there, one unit long, as it is shaded.
    normal: Vector
    body: Body
    #: Which of its places it is met at, counted from 0, where it is many of one body, and ``None`` otherwise.
    instance: int | None


def _seen(scene: Thing, name: str) -> tuple[Stage, Transform, Rectangle]:
    """The stage of a scene, how its element comes to the page, and the room in that it is seen in."""
    placed: Placed = scene._where(name)
    stage, room = placed.element.kind._shows(placed)
    if room.width <= 0 or room.height <= 0:
        raise ValueError(f"'{name}' is asked of {scene!r}, which has no room on the page and shows nothing: give it, or what "
                         "holds it, a width and a height")
    return stage, measuring.standing(placed), room


def _within(scene: Thing, name: str, x: float, y: float, whole: Transform, room: Rectangle) -> tuple[float, float]:
    """A point of the page counted from the upper left corner of the room a scene is seen in."""
    try:
        across, down = whole.inverse().apply(x, y)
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
    stage, whole, room = _seen(scene, "project")
    (x, y), in_front = stage.seen().project(a_point(point), room.width, room.height)
    return Projected(*whole.apply(room.x + x, room.y + y), in_front)


def ray(scene: Thing, x: float, y: float) -> Ray:
    """All of the scene that may be seen at a point of the page, as where it starts and which way it goes.

    It starts at the camera, or on the plane that is on where it has no
    perspective. three.js has it as ``raycaster.setFromCamera(point, camera)``.
    """
    checked(x=x, y=y)
    stage, whole, room = _seen(scene, "ray")
    origin, direction = stage.seen().ray(*_within(scene, "ray", x, y, whole, room), room.width, room.height)
    return Ray(tuple(origin), tuple(direction))


def raycast(scene: Thing, x: float | Sequence[float] | Vector3, y: float | Sequence[float] | Vector3, /) -> list[Intersection]:
    """The bodies at a point ``x, y`` of the page, or those a ray meets, given as its ``origin`` and its ``direction``.

    The nearest comes first, and a body comes once, where it is met first;
    many of one body come once for each of their places that is met. At a
    point of the page what the camera shows nothing of is passed over, and a
    scene that is not seen there, or is cut off there, has none. In the body
    no scene stands on the page yet, and either is refused.
    """
    if owners._place is owners.BODY and scene._standing("raycast") is None:
        scene._where("raycast")
    if isinstance(x, numbers.Real) and isinstance(y, numbers.Real):
        checked(x=x, y=y)
        placed: Placed | None = scene._standing("raycast")
        if (placed is None or measuring.flattened(placed) is not None or not measuring.displayed(placed)
                or measuring.reached(placed, x, y) is None):
            return []
        stage, room = placed.element.kind._shows(placed)
        across, down = _within(scene, "raycast", x, y, measuring.standing(placed), room)
        if not (0.0 <= across < room.width and 0.0 <= down < room.height) or (
                painting._cuts_content(placed) and not painting.content_outline(placed).contains(room.x + across, room.y + down)):
            return []
        found = stage.seen(bodies=True).raycast_from(across, down, room.width, room.height)
    elif isinstance(x, numbers.Real) or isinstance(y, numbers.Real):
        raise TypeError(f"'raycast' takes a point of the page, raycast(x, y), or a ray, raycast(origin, direction), not {x!r} "
                        f"and {y!r}")
    else:
        stage = scene.content
        kept = stage.met()
        # What was written may be what ends it.
        if stage.ended:
            raise ValueError(f"'raycast' is asked of {scene!r}, whose component has ended, and nothing stands in it any more: "
                             "ask while it is there, in the component that made it")
        found = kept.raycast(a_point(x), a_point(y))
    return [Intersection(distance, tuple(point), tuple(normal), stage.thing(body), instance)
            for distance, point, normal, body, instance in found]


#: What a scene that is an element is asked, by name.
ANSWERS: Mapping[str, Callable[..., Any]] = {"project": project, "ray": ray, "raycast": raycast}
