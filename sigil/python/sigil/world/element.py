"""A scene as an element of the page: what the body of a component gets of :func:`~sigil.world.scene`.

It is laid out, bordered, clipped and faded as any element is, and shows the
:class:`~sigil.world.stage.Stage` that keeps what stands in it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, overload

from sigil.elements import Element, Kind, following
from sigil.elements import paint as painting
from sigil.elements import style
from sigil.elements.element import _described, _new
from sigil.elements.style import PAINT
from sigil.elements.thing import over
from sigil.painter import Painter
from sigil.signals import Readable
from .measuring import ANSWERS, raycast
from .setting import READ, UNSTATED, settled
from .stage import Stage
from .surroundings import Environment
from .thing import gathered
from .values import _color
from .view import CameraThing

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sigil.arrange import Rectangle
    from sigil.draw import Graphics
    from sigil.elements import Placed
    from sigil.elements._declared import Attribute
    from .measuring import Intersection, Projected, Ray
    from .thing import Shade, Size, Vector3

    class SceneElement(Element):
        """The element a scene is in the body of a component, for an editor: an element that states these besides."""

        camera: Attribute[CameraThing | None, CameraThing | Readable[Any] | None]
        ambient_intensity: Size
        ambient_color: Shade
        ambient_ground_color: Shade
        environment: Attribute[Any, Environment | Readable[Any] | None]
        exposure: Size
        bloom: Size
        tonemap: Attribute[Any, str | Readable[Any] | None]
        samples: Attribute[int | None, int | Readable[Any] | None]

        def project(self, point: Sequence[float] | Vector3) -> Projected:
            """The point of the page where a point of the scene is seen, ``x, y``, and whether it is ``in_front`` of the camera."""
            ...

        def ray(self, x: float, y: float) -> Ray:
            """All of the scene that may be seen at a point of the page: its ``origin`` and its ``direction``."""
            ...

        @overload
        def raycast(self, x: float, y: float, /) -> list[Intersection]:
            """The bodies at a point of the page, seen or behind another, the nearest first."""
            ...

        @overload
        def raycast(self, origin: Sequence[float] | Vector3, direction: Sequence[float] | Vector3, /) -> list[Intersection]:
            """The bodies that a ray from a point of the scene meets, the nearest first."""
            ...

__all__ = ["SCENE", "SceneElement", "standing"]


class _Surrounded(tuple):
    """The background of a scene that shows its surroundings: of the element's own, nothing at all."""

    environment: Environment


def _background(name: str, value: Any) -> Any:
    if isinstance(value, Environment):
        seen = _Surrounded()
        seen.environment = value
        return seen
    return style.read(name, value)


def _camera(_: str, value: Any) -> CameraThing:
    if not isinstance(value, CameraThing):
        raise TypeError(f"'camera' takes a camera, as camera(...) makes one in the body, not {value!r}")
    return value


class _Scene(Kind):
    """The things of a scene, seen through its camera in the room the element's box leaves."""

    name = "scene"
    # It fills what holds it, as a canvas of React Three Fiber does.
    layout = {"width": "100%", "height": "100%"}
    declares = PAINT | (UNSTATED.keys() | {"camera"})
    _sets_out = True
    _shows_a_maker = True
    _reads = {**READ, "background": _background, "camera": _camera}
    _answers = ANSWERS
    _unsaid = {**{name: value for name, value in UNSTATED.items() if name != "background"}, "camera": None}

    def check_content(self, content: Any) -> None:
        if not isinstance(content, Stage):
            raise TypeError("what a scene shows are the things it was given: change those, and have each(...) or "
                            "when(...) answer what comes and goes")

    def _given_to_hold(self, element: Element) -> tuple[Any, ...]:
        # They are no elements, so the element has no children of its own.
        return element.content.children

    def _met(self, placed: Placed, x: float, y: float) -> list[tuple[tuple[Any, ...], Intersection]]:
        found = []
        for met in raycast(placed._thing, x, y):
            path = tuple(each.thing for each in met.body._place.outward())
            passed = next((said for each in path if (said := each._passed_over()) is not None),
                          placed.inherited.get("pointer_events"))
            if passed != "none":
                found.append((path, met))
        return found

    def _stand_in(self, placed: Placed) -> list[Any]:
        return [each.thing for each in placed.element.content.every()]

    def volatile(self, placed: Placed) -> bool:
        return True

    def _shows(self, placed: Placed) -> tuple[Stage, Rectangle]:
        """The stage of an element, told how it is seen there, and the room it is seen in, which may be none."""
        room, own, stage = placed.place.inner, placed.own, placed.element.content
        if room.width > 0 and room.height > 0:
            stage.show(room.width, room.height, own.get("camera"), {
                **{name: own[name] for name in READ if name in own}, "background": _behind(own.get("background"))})
        return stage, room

    def paint(self, graphics: Graphics, placed: Placed) -> None:
        stage, room = self._shows(placed)
        if room.width <= 0 or room.height <= 0:
            return
        shown = Painter.current(placed._tree._time).content(stage)
        if painting._cuts_content(placed):
            with graphics.layer(clip=painting.content_outline(placed)):
                graphics.image(shown, *room)
        else:
            graphics.image(shown, *room)


def _behind(background: Any) -> Any:
    """What the scene itself is drawn over: its surroundings, or the one opaque colour the element has behind it.

    Glass in the scene is seen to have that behind it. Any other background
    is under the picture, which is see-through where nothing stands.
    """
    if isinstance(background, _Surrounded):
        return background.environment
    try:
        return background if background is not None and _color(background)[3] == 1.0 else None
    except (TypeError, ValueError):
        return None


#: A scene that is an element.
SCENE = _Scene()


def standing(things: tuple[Any, ...], stated: dict[str, Any], key: Any, classes: Any, paint: Any,
             declared: dict[str, Any]) -> Any:
    """The scene that holds ``things``, made in the body of a component."""
    if "content" in declared:
        SCENE.check_content(declared["content"])
    plain = {name: value for name, value in stated.items() if name != "camera" and not following.holds(value)}
    if len(plain) == len(stated.keys() - {"camera"}):
        # What does not go together is refused where it is written.
        settled(plain)
    stage = Stage(gathered(things, "scene(...)"))
    return over(_described(_new(Element), SCENE, None, stage, None, {**declared, **stated}, paint, key, None, classes))
