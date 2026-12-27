"""A studio for a subject in a world: light panels, each of which is a lamp and is mirrored where it stands."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING, Any, ClassVar

from sigil._angle import read as angle
from sigil._checked import _vector, number
from sigil.color import Color, mix, rgba
from sigil.compositor import shader
from sigil.signals import computed
from sigil.world.lights import RectLight, lumens, rect_light
from sigil.world.materials import Texture, material, texture
from sigil.world.objects import plane
from sigil.world.scenes import scene
from sigil.world.surroundings import Environment, environment
from sigil.world.thing import Amount, is_following
from sigil.world.values import Read, read_fields
from .look import PALETTE

if TYPE_CHECKING:
    from sigil.world.element import SceneElement

__all__ = ["LIGHT_PANELS", "LightPanel", "studio", "studio_lamps", "studio_surroundings"]


def _length(name: str, value: Any) -> float:
    length = number(name, value)
    if not length > 0:
        raise ValueError(f"a light panel's {name} is more than 0, not {value!r}")
    return length


@dataclass(frozen=True)
class LightPanel:
    """A flat face of light that stands somewhere round a subject and is turned to it, as a soft box or a window is.

    ``azimuth`` is where it stands around the subject, zero in front of it
    and positive to the viewer's right, and ``elevation`` how high, each a
    number of radians or CSS's text. ``distance``, ``width`` and ``height``
    are lengths, of which a studio makes as many times more as its subject
    reaches. ``illuminance`` is how much light it brings to the subject, in
    lux, so a larger face of as many is a softer light and a dimmer thing to
    mirror. With ``shadows`` it casts them, as soft as it is large.
    """

    azimuth: float | str
    elevation: float | str
    distance: float
    width: float
    height: float
    color: Color = "white"
    illuminance: float = 2000.0
    shadows: bool = False

    _reads: ClassVar[Mapping[str, Read]] = {
        "azimuth": angle, "elevation": angle, "distance": _length, "width": _length, "height": _length,
        "color": lambda _, color: rgba(color),
        "illuminance": lambda name, lux: number(name, lux, "a number of lux, 0 or more", least=0.0),
        "shadows": lambda _, casts: bool(casts)}

    def __post_init__(self) -> None:
        read_fields(self)

    @property
    def direction(self) -> tuple[float, float, float]:
        """Which way it stands from the subject, a step 1 unit long."""
        return self._toward(0.0)

    def _toward(self, turned: float) -> tuple[float, float, float]:
        around, level = self.azimuth + turned, math.cos(self.elevation)
        return math.sin(around) * level, math.sin(self.elevation), math.cos(around) * level


#: The panels a studio has where it is given none, for a subject that reaches 1 unit from the middle: a key at the left with a
#: tall strip across from it, a strip behind for an edge of light, a bank overhead and a broad dim fill at the right. The camera
#: looks in between the key and the fill, so that what is flat and faces it mirrors the dark there and keeps its colour.
LIGHT_PANELS: Mapping[str, LightPanel] = {
    "Key": LightPanel("-40deg", "36deg", 6, 1.4, 2.4, "#fff9f1", 3300, shadows=True),
    "Strip": LightPanel("62deg", "12deg", 6, 0.5, 5, "#eef3ff", 900),
    "Rim": LightPanel("-128deg", "32deg", 6, 0.5, 4, "#ffffff", 700),
    "Over": LightPanel("180deg", "62deg", 6, 6, 1.2, "#f6f8ff", 600, shadows=True),
    "Fill": LightPanel("28deg", "20deg", 6, 5, 3.4, "#fff5ea", 160),
}

#: How many times its distance from the subject the light of a panel reaches, so that one behind the subject ends before the wall.
_REACHES = 1.75
#: What is left at the subject of the light of a lamp that ends there.
_LEFT = (1.0 - _REACHES ** -4) ** 2
#: How large the picture of the surroundings is.
_SHEET = 2048, 1024

# Each panel is a rectangle that a line of sight meets or passes, so one overhead is mirrored as whole as one on the level.
_ROOM = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    var light = mix(params.ceiling.rgb, params.wall.rgb, smoothstep(0.05, 0.5, uv.y));
    if (uv.y > 0.5) { light = mix(params.ground.rgb, params.underfoot.rgb, smoothstep(0.56, 0.80, uv.y)); }
    let around = (uv.x - 0.5) * 6.2831853;
    let down = uv.y * 3.14159265;
    let sight = vec3(sin(around) * sin(down), cos(down), -cos(around) * sin(down));
    for (var index = 0u; index < params.panels_count; index++) {
        let panel = params.panels[index];
        let level = vec3(cos(panel.x), 0.0, -sin(panel.x));
        let toward = vec3(sin(panel.x) * cos(panel.y), sin(panel.y), cos(panel.x) * cos(panel.y));
        let ahead = dot(sight, toward);
        if (ahead <= 0.0) { continue; }
        let off = abs(vec2(dot(sight, level), dot(sight, cross(toward, level)))) / ahead;
        let inward = min(1.0 - off.x / panel.z, 1.0 - off.y / panel.w);
        let past = max(off.x - panel.z, off.y - panel.w);
        let face = params.colors[index].rgb * mix(0.7, 1.0, smoothstep(0.0, 0.4, inward));
        light = mix(light, face, smoothstep(0.006, -0.006, past));
    }
    return vec4(light, 1.0);
}
"""


def studio(*things: Any, panels: Mapping[str, LightPanel] = LIGHT_PANELS, reach: float = 2.0,
           target: Sequence[float] = (0.0, 0.0, 0.0), turn: Amount | str = 0.0, floor: float | None = None,
           ground: Color = PALETTE.cell, lamps: Any = True, **stated: Any) -> SceneElement:
    """A scene among light panels, each of which lights it, and is mirrored by whatever is smooth where its lamp stands.

    ``panels`` are what light there is, by name: :data:`LIGHT_PANELS`
    unless it is given others, a key, a strip, a rim, an overhead bank and a
    fill. One that is left out is gone from the light, from the shadows and
    from every mirror. ``turn`` turns them all about the subject, to the
    viewer's right, and may be a signal or a computed.

    ``reach`` is how far the subject comes from its middle, ``target``, in
    units. The panels are as many times farther off and larger, so a subject
    of any size is lit alike; at 1 their lengths are units of the scene.
    ``floor`` is the height of a ground for it to stand on and throw its
    shadow on, in the colour ``ground``; left out there is none, for a scene
    that brings its own or whose subject hangs free, and ``ground`` is what
    a mirror sees below. What else is stated is what
    :func:`sigil.world.scene` takes, a camera among it::

        kit.studio(sphere(0.8, material=clay), camera((0, 3, 6), fov="28deg"), reach=1.5, floor=-0.8)
        kit.studio(ball, view, panels={"Window": LightPanel("-70deg", "20deg", 4, 3, 3, illuminance=4000, shadows=True)})

    ``lamps`` and ``environment`` are the two halves, made by
    :func:`studio_lamps` and :func:`studio_surroundings`. Each may be given
    in the place of its own, or as ``None`` for none: with ``lamps=None``
    the panels are only mirrored, with ``environment=None`` they only light.
    """
    if lamps is True:
        lamps = studio_lamps(panels, reach=reach, target=target, turn=turn)
    if "environment" not in stated:
        stated["environment"] = studio_surroundings(panels, turn=turn, ground=ground)
    return scene(
        *things, lamps,
        plane(20 * reach, 20 * reach, position=(0, floor, 0), rotation=(-math.pi / 2, 0, 0),
              material=material(ground, roughness=1, specular=0)) if floor is not None else None,
        **{"tonemap": "neutral", **stated},
    )


def studio_lamps(panels: Mapping[str, LightPanel] = LIGHT_PANELS, *, reach: float = 2.0,
                 target: Sequence[float] = (0.0, 0.0, 0.0), turn: Amount | str = 0.0) -> list[RectLight]:
    """The light of a studio's panels, a rectangle of light for each in their order, for a scene that has its own surroundings.

    ``reach``, ``target`` and ``turn`` are as :func:`studio` takes them.
    What a panel brings to the target is its ``illuminance``; past it the
    light dies away, and ends at not twice the distance.
    """
    if not (math.isfinite(reach) and reach > 0):
        raise ValueError(f"a subject reaches more than 0 units from the middle of a studio, not {reach!r}")
    middle = _vector(target, "a studio's target")

    def lamp(panel: LightPanel) -> RectLight:
        away = panel.distance * reach
        size = {"width": panel.width * reach, "height": panel.height * reach}

        def stands(turned: float | str) -> tuple[float, ...]:
            return tuple(at + away * part for at, part in zip(middle, panel._toward(angle("turn", turned))))

        return rect_light(computed(lambda: stands(turn())) if is_following(turn) else stands(turn), middle, **size,
                          color=panel.color, intensity=lumens(panel.illuminance, away, **size) / _LEFT, range=_REACHES * away,
                          shadows=panel.shadows)

    return [lamp(panel) for panel in _read(panels).values()]


def studio_surroundings(panels: Mapping[str, LightPanel] = LIGHT_PANELS, *, turn: Amount | str = 0.0,
                        ground: Color = PALETTE.cell, ceiling: Color = "#1d1e20", wall: Color = "#4e4e50",
                        white: float = 2600.0, diffuse: Amount = 0.55, specular: Amount = 1.0) -> Environment:
    """What is round a subject in a studio: each panel in a dim room, over the ground, for a scene that has its own lamps.

    Every panel is drawn where its lamp stands, as large as it is seen from
    the subject and as bright as its face is, up to white. ``white`` is what
    white stands for, in candela per square metre, and the rest of the room
    is a share of it: a scene whose ``exposure`` is 1000 times as high, and
    its lamps as many times weaker, says a ``white`` of 2.6. Between the
    panels the room goes from ``ceiling`` overhead to ``wall`` at the level
    of the eye, and is dark there, since it is by the dark beside it that a
    panel is seen in a mirror. Below lies the ``ground``, lit.

    ``turn``, ``diffuse`` and ``specular`` are the ``rotation`` and the two
    weights of :func:`sigil.world.environment`, and the drawing is
    ``texture.source`` of what is answered while ``turn`` is a number. With
    ``{}`` for the panels it is the room alone.
    """
    white = number("white", white, "candela per square metre, more than 0")
    if not white > 0:
        raise ValueError(f"'white' is more than 0 candela per square metre, not {white!r}")
    return environment(_drawn(tuple(_read(panels).values()), rgba(ground), rgba(ceiling), rgba(wall), white),
                       intensity=white, rotation=turn, diffuse=diffuse, specular=specular)


def _read(panels: Mapping[str, LightPanel]) -> Mapping[str, LightPanel]:
    """Panels, once they are known to be some."""
    if not isinstance(panels, Mapping) or not all(isinstance(panel, LightPanel) for panel in panels.values()):
        raise TypeError(f"a studio's panels are a mapping of a name to each LightPanel, not {panels!r}")
    return panels


@lru_cache(maxsize=32)
def _drawn(panels: tuple[LightPanel, ...], ground: Color, ceiling: Color, wall: Color, white: float) -> Texture:
    """The panorama of a studio.

    One is kept for each list of panels, set of colours and white, so that a
    scene described anew in every frame is given the same drawing, and the
    one asked for longest ago goes when there are 32.
    """
    def lit(color: Color, share: float) -> tuple[float, ...]:
        return mix("black", color, share, "srgb-linear")

    def shown(panel: LightPanel) -> tuple[float, ...]:
        size = {"width": panel.width, "height": panel.height}
        face = lumens(panel.illuminance, panel.distance, **size) / _LEFT / (math.pi * panel.width * panel.height)
        return lit(panel.color, min(1.0, face / white))

    return texture(shader(
        _ROOM, ceiling=ceiling, wall=wall, ground=lit(ground, 0.57), underfoot=lit(ground, 0.13),
        panels=[(panel.azimuth, panel.elevation, panel.width / 2 / panel.distance, panel.height / 2 / panel.distance)
                for panel in panels],
        colors=[shown(panel) for panel in panels]), *_SHEET)
