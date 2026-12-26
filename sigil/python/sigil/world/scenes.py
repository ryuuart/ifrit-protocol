"""A scene as one value, and the world that renders it."""

from __future__ import annotations

import math
from collections.abc import Hashable
from dataclasses import dataclass
from functools import cached_property
from typing import TYPE_CHECKING, Any, Unpack

from sigil import _native
from sigil._bound import bind
from sigil._device import device
from sigil.compositor import Drawing
from sigil.elements import Element
from sigil.elements.keywords import BoxKeywords, Classes, Steps
from sigil.painter import Painter, Staged, sources
from sigil.signals import Readable
from sigil.signals import owner as owners
from .element import standing
from .lights import DirectionalLight, DiskLight, PointLight, RectLight, SpotLight
from .materials import Texture, Tint
from .objects import Object
from .setting import UNSTATED, lowered, samples_at, setting_described, settled
from .surroundings import Environment
from .thing import Amount
from .view import Camera
from .wearing import Wearing

if TYPE_CHECKING:
    from .element import SceneElement

__all__ = ["Scene", "World", "scene"]


@dataclass(frozen=True, eq=False)
class Scene:
    """Everything a render of the world shows."""

    objects: tuple[Object, ...] = ()
    lights: tuple = ()
    camera: Camera = Camera()
    #: What is seen where no object is: a colour, the scene's
    #: ``environment``, or ``None`` to leave the frame see-through there for
    #: what a composition puts under the world.
    background: object | None = None
    #: Light that reaches every surface from every side, in candela per
    #: square metre; ``None`` where an ``environment`` is all of it.
    ambient_intensity: float | None = 80.0
    ambient_color: object = "white"
    #: How many times brighter what is lit, and what gives off light, is
    #: seen, before the bloom and the tonemap. The background and unlit
    #: surfaces keep their colours.
    exposure: float = 1.0
    #: How strongly bright light spreads past its edges, or ``None`` for none.
    bloom: float | None = None
    #: How light brighter than a screen can show is brought into range.
    #: The background and unlit surfaces keep their colours under every
    #: tonemap, unless there is a bloom, which the whole frame's follows.
    tonemap: str = "tony"
    #: With a colour the ambient light is of two, as under a sky:
    #: ``ambient_color`` from above and this from below.
    ambient_ground_color: object | None = None
    #: The surroundings as a panorama, which light the scene in place of the
    #: ambient light and are what a smooth surface mirrors.
    environment: Environment | None = None

    #: In how many places each pixel is looked at, or ``None`` for as many as its edges need.
    samples: int | None = None

    @property
    def _setting(self) -> dict[str, Any]:
        """What it states beside the things in it, settled."""
        return {name: getattr(self, name) for name in UNSTATED}

    @cached_property
    def _keys(self) -> list[str]:
        """Each object's key: its own, or its place among the objects."""
        keys = [item.key if item.key is not None else f"#{index}" for index, item in enumerate(self.objects)]
        seen: set[str] = set()
        for key in keys:
            if key in seen:
                raise ValueError(f"two objects in the scene are keyed '{key}'")
            seen.add(key)
        return keys

    def _staged(self, painter) -> tuple[dict, dict[str, object]]:
        """The scene as the renderer reads it, and what each texture it names is, as :class:`Wearing` has it."""
        wearing = Wearing(painter)
        objects = [{"key": key, "mesh": item.mesh._lower(), "translation": item.position, "rotation": item.rotation,
                    "scale": item.scale, "instances": None if item.instances is None else item.instances._native,
                    "cast_shadow": item.cast_shadow is not False, "receive_shadow": item.receive_shadow is not False,
                    "material": wearing.material(item.material)} for key, item in zip(self._keys, self.objects)]
        setting = lowered(self._setting, wearing)
        return ({**setting, "camera": self.camera._lower(), "lights": [light._lower() for light in self.lights],
                 "objects": objects}, wearing.wears)

    def describe(self) -> str:
        """The scene as text, for reading and for comparing."""
        lines = [setting_described(self._setting), self.camera.describe()]
        lines += [light.describe() for light in self.lights]
        lines += [item.describe(key) for key, item in zip(self._keys, self.objects)]
        return "\n".join(lines)


def scene(*things: Any, key: Hashable | object = None, classes: Classes | object = None, paint: Steps | object = None,
          camera: Camera | Readable[Any] | None = None, ambient_intensity: Amount | None = None,
          ambient_color: Tint = "white", ambient_ground_color: Tint | None = None,
          environment: Environment | Texture | Drawing | Readable[Any] | None = None, exposure: Amount = 1.0,
          bloom: Amount | None = None, tonemap: str | Readable[Any] = "tony",
          samples: int | Readable[Any] | None = None,
          **declared: Unpack[BoxKeywords]) -> SceneElement:
    """A scene of objects and lights, in any order; lists of them are taken apart and ``None`` is skipped.

    ``ambient_intensity`` is how much light reaches every surface from every
    side, in candela per square metre and 80 unless given. With an
    ``ambient_ground_color`` it is of two colours, as under a sky:
    ``ambient_color`` from straight above and the ground's from straight
    below, and a surface is lit by each as far as it faces it.

    ``environment`` is the surroundings as a panorama, as
    :func:`~sigil.world.environment` makes one or as whatever that takes. It
    lights the scene in place of the ambient light, and a smooth surface
    mirrors it. Given as the ``background`` too, it is seen where no
    object is, through the exposure and the tonemap as its reflections are;
    a camera with no perspective looks one way everywhere and sees the one
    colour that lies there. A background is otherwise a colour, or ``None``
    for a frame that is see-through there.

    ``exposure`` is how many times brighter the light in the scene is
    seen: 0.5 is half of it, which leaves room for what would be brighter
    than white. The background and unlit surfaces keep their colours. It
    also sets the unit the lights are stated in. At 998 a light that
    delivers 1 shows a white matte surface that faces it at 1 part in pi of
    white, so ``scene(..., exposure=998)`` is lit by
    ``directional_light(intensity=2)`` or ``point_light(place,
    intensity=lumens(2, 4))``; ``ambient_intensity`` and what a material
    gives off are then as many times brighter and are stated as many times
    less.

    ``tonemap`` is the curve that brings light brighter than white into
    range: ``tony``, ``aces`` and ``agx`` as film does, ``neutral`` with a
    colour nearly as it is until it nears white, ``reinhard`` red, green
    and blue each on its own and ``reinhard-luminance`` by how bright the
    colour is, or ``none``, which cuts it off at white. The background and
    unlit surfaces keep their colours under each of them. With a ``bloom``,
    which spreads light brighter than white, the curve is over the whole
    frame once the light has spread, and they are taken through it too.

    ``samples`` is in how many places each pixel is looked at, which is how
    smooth the edge of a body is: 1, 4 or 16. Left out it is as many as an
    edge needs, 16 where a unit of the page is less than two pixels and 4
    where it is two or more, as on a dense display. With 16 every surface is
    lit four times a pixel, which also calms small highlights and costs up to
    four times as much: a scene that is slow to draw says ``samples=4``, and
    one meant to show its pixels ``samples=1``.

    In a sketch that is a class it answers a :class:`Scene`, which a
    :class:`World` renders. In the body of a component the scene is an
    element of the page itself. It fills what holds it, unless it is given
    a ``width`` and a ``height`` as any element is, and takes every
    declaration a box does. What it is given to hold are the bodies, groups,
    lights and cameras the body made, which are there from then on, and
    whatever :func:`~sigil.signals.each` and :func:`~sigil.signals.when`
    answer. What it states here is followed where a signal or a computed
    holds it, and is assigned to: ``stage.exposure = 2``. Its ``background``
    is that of any element, or its own ``environment``, seen.
    """
    place = owners._place
    if place is not None:
        place.making("scene")
    stated = {"camera": camera, "ambient_intensity": ambient_intensity, "ambient_color": ambient_color,
              "ambient_ground_color": ambient_ground_color, "environment": environment, "exposure": exposure,
              "bloom": bloom, "tonemap": tonemap, "samples": samples}
    if place is owners.BODY:
        return standing(things, {name: value for name, value in stated.items() if value is not UNSTATED.get(name)},
                        key, classes, paint, dict(declared))
    background = declared.pop("background", None)
    beside = {**declared, "key": key, "classes": classes, "paint": paint}
    for name in [name for name, value in beside.items() if value is not None]:
        raise TypeError(f"scene() was given '{name}', which is of an element: in a sketch that is a class a scene is a "
                        "value, which a World shows, and what shows the world states it")
    objects: list[Object] = []
    lights: list = []
    seen: Any = camera

    def take(thing) -> None:
        nonlocal seen
        if thing is None:
            return
        if isinstance(thing, Object):
            objects.append(thing)
        elif isinstance(thing, (DirectionalLight, PointLight, SpotLight, RectLight, DiskLight)):
            lights.append(thing)
        elif isinstance(thing, Camera):
            seen = thing
        elif isinstance(thing, (list, tuple)) or hasattr(thing, "__next__"):
            for inner in thing:
                take(inner)
        elif isinstance(thing, Environment):
            raise TypeError("a scene has one environment, and it is given by name: scene(..., environment=...)")
        else:
            raise TypeError(f"a scene is made of objects, lights and a camera, not {thing!r}")

    take(things)
    del stated["camera"]
    setting = settled({**stated, "background": background})
    made = Scene(tuple(objects), tuple(lights), seen or Camera(), **setting)
    _ = made._keys  # Two objects of one key are refused where the scene is made.
    return made  # type: ignore[return-value]


# -- rendering -------------------------------------------------------------


class World:
    """A maker: the scene it was last handed, rendered ``width`` by ``height`` units.

    ``scale`` is pixels a unit on top of the pixel ratio of whatever shows
    the world, for a world shown smaller than it should be rendered. A world
    renders on the graphics device everything else in a frame is drawn
    on: what it wears is read there as textures, and its frame is a
    texture there for whatever shows it.
    """

    def __init__(self, width: float, height: float, *, scale: float = 1.0):
        if not (width > 0 and height > 0 and scale > 0):
            raise ValueError("a world is more than zero units each way, at more than zero pixels a unit")
        self.width, self.height, self.scale = float(width), float(height), float(scale)
        #: The scene shown, as :meth:`render` was last given it.
        self.scene: Scene | None = None
        self._renderer: _native.World | None = None

    def render(self, scene: Scene | SceneElement) -> None:
        """Sets the scene the world shows from now on."""
        if isinstance(scene, Element):
            raise TypeError("a world renders the Scene of a sketch that is a class, and in the body of a component a scene "
                            "is an element: give it to the page as it is, as in box(scene(...))")
        if not isinstance(scene, Scene):
            raise TypeError(f"a world renders a Scene, as scene(...) makes one, not {scene!r}")
        self.scene = scene

    def image(self, pixel_ratio: float = 1.0, time: float = 0.0) -> _native.Image:
        """The world on its own as an image of ``pixel_ratio`` pixels a unit, read back from the graphics device."""
        painter = Painter(time, pixel_ratio)
        shown = painter.composition(self)
        return device().render(shown._native(), sources(painter.surfaces, pixel_ratio), self.width, self.height,
                  pixel_ratio, time, 0).image()

    def _paint(self, painter) -> "Staged":
        if self.scene is None:
            raise ValueError("a world shown before it was given a scene: call world.render(scene) in draw()")
        return Staged(self, self.scene, *self.scene._staged(painter))

    def _stage(self, lowered: dict, wears: dict[str, object], scale: float) -> _native.World:
        """The renderer readied with a scene at ``scale`` pixels a unit, for a frame on the device to draw."""
        pixels = (max(1, math.ceil(self.width * scale)), max(1, math.ceil(self.height * scale)))
        if self._renderer is None:
            # A world renders on the device everything else in a frame is
            # drawn on, which is what lets each read the other's textures.
            self._renderer = _native.World(device(), *pixels)
            bind(self, self._renderer)
        self._renderer.stage(lowered, wears, *pixels, samples_at(self.scene._setting, scale, *pixels))
        return self._renderer
