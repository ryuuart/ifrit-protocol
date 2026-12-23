"""A scene as one value, and the world that renders it."""

from __future__ import annotations

import math
from dataclasses import dataclass

from sigil import _native
from sigil import compositor as composition
from sigil._bound import bind
from sigil._device import device
from sigil.painter import Painter, Staged, sources
from .lights import Lamp, Spot, Sun
from .materials import _SURFACE_MAP, NORMALS, Material, Texture, _is_maker
from .objects import Object
from .values import _color, _hex
from .view import Camera

__all__ = ["Scene", "TONEMAPS", "World", "scene"]

#: How light brighter than a screen can show may be brought into range. ``reinhard`` takes red, green and blue each on
#: its own, which pales a bright colour, and ``reinhard-luminance`` how bright the colour is, which keeps its hue;
#: ``neutral`` is the Khronos group's curve, which leaves a colour nearly as it is until it nears white.
TONEMAPS = ("none", "reinhard", "reinhard-luminance", "aces", "agx", "tony", "neutral")


@dataclass(frozen=True, eq=False)
class Scene:
    """Everything a render of the world shows."""

    objects: tuple[Object, ...] = ()
    lights: tuple = ()
    camera: Camera = Camera()
    #: What is seen where no object is, or ``None`` to leave the frame
    #: see-through there for what a composition puts under the world.
    background: object | None = None
    #: Light that reaches every surface from every side.
    ambient: float = 80.0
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

    def _keys(self) -> list[str]:
        """Each object's key: its own, or its place among the objects."""
        keys = [item.key if item.key is not None else f"#{index}" for index, item in enumerate(self.objects)]
        repeated = {key for key in keys if keys.count(key) > 1}
        if repeated:
            raise ValueError(f"two objects in the scene are keyed '{sorted(repeated)[0]}'")
        return keys

    def _worn(self) -> dict[str, Texture]:
        """Every drawing the scene's materials wear, under the name it is rasterised by.

        A drawing is named for the first object that wears it and the part
        it plays there, and shared by every object that wears it.
        """
        named: dict[str, Texture] = {}
        seen: dict[tuple, str] = {}
        for key, item in zip(self._keys(), self.objects):
            for part, worn in _parts(item.material):
                if worn is None:
                    continue
                identity = _identity(worn)
                if identity not in seen:
                    seen[identity] = f"{key} {part}"
                    named[seen[identity]] = worn
        return named

    def _staged(self, painter) -> tuple[dict, dict[str, object]]:
        """The scene as the renderer reads it, and what each texture it names is.

        A texture is an image, or the name of a surface among the
        painter's: a drawing at the size and density it is worn at, the
        map of roughness and metal made from one or two drawings, or the
        normals made from a drawing of heights. Each of those is a
        composition, so it is made on the graphics device and read there.
        """
        worn = self._worn()
        names = {_identity(texture): name for name, texture in worn.items()}
        shown: dict[str, composition.Node] = {}
        wears: dict[str, object] = {}

        def source(texture: Texture) -> composition.Node:
            """A drawing as a composition reads it: itself, the maker painted, or the picture or image held."""
            if isinstance(texture.source, composition.Node):
                return texture.source
            name = names[_identity(texture)]
            if name not in shown:
                held = texture.source
                shown[name] = composition.Source(painter.name(held) if _is_maker(held) else painter.hold(held))
            return shown[name]

        def surface(node: composition.Node, sized: Texture) -> str:
            """The surface a composition makes at the size and density a drawing is worn at."""
            held = sized.source
            # An image's pixel is a unit, since it has no others.
            width, height = (held.width, held.height) if isinstance(held, _native.Image) else (
                sized.width, sized.height)
            name = painter.show(node, width, height, sized.density, "texture")
            wears[name] = name
            return name

        def drawing(texture: Texture | None) -> str | None:
            if texture is None:
                return None
            if isinstance(texture.source, _native.Image):
                name = "image of " + names[_identity(texture)]
                wears[name] = texture.source
                return name
            return surface(source(texture), texture)

        def surface_map(rough: Texture | None, metal: Texture | None) -> str | None:
            sized = rough or metal
            if sized is None:
                return None
            # A drawing left out counts as white everywhere, which leaves
            # the material's own number to stand alone.
            amounts = [composition.solid("white") if texture is None else source(texture)
                       for texture in (rough, metal)]
            return surface(composition.shader(_SURFACE_MAP, *amounts), sized)

        def normals(made: Material) -> str | None:
            if made.normal_texture is not None:
                return surface(source(made.normal_texture), made.normal_texture)
            if made.relief is None:
                return None
            heights = source(made.relief)
            if made.relief_shoulder > 0:
                # A blur of this spread rounds an edge over the shoulder.
                heights = heights.blurred(made.relief_shoulder / 2)
            return surface(composition.shader(NORMALS, heights, depth=made.relief_depth), made.relief)

        objects = []
        for key, item in zip(self._keys(), self.objects):
            made = item.material
            objects.append({
                "key": key, "mesh": item.mesh._lower(), "translation": item.at,
                "rotation": item.rotation, "scale": item.scale,
                "instances": None if item.instances is None else item.instances._native,
                "material": {
                    "color": _color(made.color),
                    "texture": drawing(made.texture),
                    "emissive": made._glow(),
                    "emissive_texture": drawing(made.emissive_texture),
                    "metallic": made.metallic, "roughness": made.roughness,
                    "surface_texture": surface_map(made.roughness_texture, made.metallic_texture),
                    "normal_texture": normals(made),
                    "unlit": made.unlit, "double_sided": made.double_sided, "alpha": made.alpha,
                },
            })
        lowered = {
            "camera": self.camera._lower(),
            "background": (0.0, 0.0, 0.0, 0.0) if self.background is None else _color(self.background),
            "ambient": {"color": _color(self.ambient_color), "brightness": self.ambient},
            "lights": [light._lower() for light in self.lights],
            "objects": objects,
            "exposure": self.exposure,
            "bloom": self.bloom,
            "tonemap": self.tonemap,
        }
        return lowered, wears

    def describe(self) -> str:
        """The scene as text, for reading and for comparing."""
        notes = ["background " + ("none" if self.background is None else _hex(self.background)),
                 f"ambient {_hex(self.ambient_color)} {self.ambient:g}", f"tonemap {self.tonemap}"]
        if self.exposure != 1.0:
            notes.append(f"exposure {self.exposure:g}")
        if self.bloom is not None:
            notes.append(f"bloom {self.bloom:g}")
        lines = ["scene " + ", ".join(notes), self.camera.describe()]
        lines += [light.describe() for light in self.lights]
        lines += [item.describe(key) for key, item in zip(self._keys(), self.objects)]
        return "\n".join(lines)


def _parts(made: Material) -> tuple:
    """The drawings a material wears, each with the part it plays."""
    return (("color", made.texture), ("glow", made.emissive_texture), ("rough", made.roughness_texture),
            ("metal", made.metallic_texture), ("relief", made.relief), ("facing", made.normal_texture))


def _identity(worn: Texture) -> tuple:
    return (id(worn.source), worn.width, worn.height, worn.density)


def scene(*things, camera: Camera | None = None, background=None, ambient: float = 80.0,
          ambient_color="white", exposure: float = 1.0, bloom: float | None = None,
          tonemap: str = "tony") -> Scene:
    """A scene of objects and lights, in any order; lists of them are taken apart and ``None`` is skipped.

    ``exposure`` is how many times brighter the light in the scene is
    seen: 0.5 is half of it, which leaves room for what would be brighter
    than white. The background and unlit surfaces keep their colours. It
    also sets the unit the lights are stated in. At 998 a light that
    delivers 1 shows a white matte surface that faces it at 1 part in pi of
    white, so ``scene(..., exposure=998)`` is lit by ``sun(illuminance=2)``
    or ``lamp(place, intensity=lumens(2, 4))``; ``ambient`` and what a
    material gives off are then as many times brighter and are stated as
    many times less.

    ``tonemap`` is the curve that brings light brighter than white into
    range: ``tony``, ``aces`` and ``agx`` as film does, ``neutral`` with a
    colour nearly as it is until it nears white, ``reinhard`` red, green
    and blue each on its own and ``reinhard-luminance`` by how bright the
    colour is, or ``none``, which cuts it off at white. The background and
    unlit surfaces keep their colours under each of them. With a ``bloom``,
    which spreads light brighter than white, the curve is over the whole
    frame once the light has spread, and they are taken through it too.
    """
    objects: list[Object] = []
    lights: list = []
    seen = camera

    def take(thing) -> None:
        nonlocal seen
        if thing is None:
            return
        if isinstance(thing, Object):
            objects.append(thing)
        elif isinstance(thing, (Sun, Lamp, Spot)):
            lights.append(thing)
        elif isinstance(thing, Camera):
            seen = thing
        elif isinstance(thing, (list, tuple)) or hasattr(thing, "__next__"):
            for inner in thing:
                take(inner)
        else:
            raise TypeError(f"a scene is made of objects, lights and a camera, not {thing!r}")

    take(things)
    if tonemap not in TONEMAPS:
        raise ValueError(f"'{tonemap}' is not a tonemap: use {', '.join(TONEMAPS)}")
    if not 0 < exposure < math.inf:
        raise ValueError(f"a scene's exposure is more than 0, not {exposure!r}")
    if background is not None:
        _color(background)
    made = Scene(tuple(objects), tuple(lights), seen or Camera(), background, float(ambient),
                 ambient_color, float(exposure), None if bloom is None else float(bloom), tonemap)
    made._keys()
    return made


# -- rendering -------------------------------------------------------------


class World:
    """A maker: the scene it was last handed, rendered ``width`` by ``height`` units.

    ``scale`` is pixels a unit on top of the scale of whatever shows the
    world, for a world shown smaller than it should be rendered. A world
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

    def render(self, scene: Scene) -> None:
        """Sets the scene the world shows from now on."""
        if not isinstance(scene, Scene):
            raise TypeError(f"a world renders a Scene, as scene(...) makes one, not {scene!r}")
        self.scene = scene

    def image(self, scale: float = 1.0, time: float = 0.0) -> _native.Image:
        """The world on its own as an image of ``scale`` pixels a unit, read back from the graphics device."""
        painter = Painter(time, scale)
        shown = painter.composition(self)
        return device().render(shown._native(), sources(painter.surfaces, scale), self.width, self.height, scale,
                               time, 0).image()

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
        self._renderer.stage(lowered, wears, *pixels)
        return self._renderer
