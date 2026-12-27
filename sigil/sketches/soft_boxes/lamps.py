"""A light and what it comes out of as one word: its face, which shines, is mirrored and is seen, and its housing, which is only seen.

A lamp is made looking along z from the origin. ``placed`` meters it and stands
it round a subject by what a gaffer says: how far round, how high, how far off,
and how many lux it is to bring there. Lengths are metres.
"""

from collections.abc import Callable
from math import atan2, cos, hypot, pi, radians, sin, tan, tau
from typing import NamedTuple

import numpy as np

from sigil import Gradient, Graphics, shapes, solids
from sigil.color import mix, rgba
from sigil.signals import computed
from sigil.world import cuboid, cylinder, group, lumens, material, model, rect_light, sphere

CLOTH = lambda: material("#0d0d0e", roughness=0.85, double_sided=True)
STEEL = lambda: material("#6a6b6e", metallic=1, roughness=0.35)


class Lamp(NamedTuple):
    """What ``visible`` answers. The light may be of several parts, all of one brightness."""
    rig: object
    parts: list
    faces: list
    area: float                                 # of its face, or of its outline where it is a ball; 0 where it has no size
    wide: float                                 # how wide it is
    most: float                                 # how wide the upright band is that holds the middle eight tenths of its light
    is_ball: bool


def is_ball(light) -> bool:
    return not hasattr(light, "target") or hasattr(light, "outer_cone_angle")


def outline(light):
    """The outline of what a light comes from, or None of a light that has no size."""
    if hasattr(light, "width"):
        return shapes.xywh(-light.width / 2, -light.height / 2, light.width, light.height)
    return shapes.circle(radius=light.radius) if light.radius else None


def flat(color):
    """A face as it is seen: in its colour, a little brighter where the bulb behind the cloth is."""
    shown = Graphics(128, 128)
    shown.no_stroke()
    shown.fill(Gradient.radial(64, 64, 90, [(color, 0.2), (mix("black", color, 0.72, "srgb-linear"), 1)]))
    shown.rect(0, 0, 128, 128)
    return material(color_texture=shown, unlit=True)


class Part(NamedTuple):
    """One of the lights that a face is made of, where it lies on the face and how it is turned there."""
    light: object
    x: float = 0
    y: float = 0
    turn: float = 0


class Face(NamedTuple):
    """A face laid out of several lights. ``seen`` is the outline it is seen by, and with None each light is seen by its own."""
    parts: list[Part]
    seen: object = None


def spread_over(light, turn: float) -> np.ndarray:
    """How far to the side places lie that are spread evenly over what a light comes from."""
    x, y = (each.ravel() for each in np.meshgrid(*[np.linspace(-0.995, 0.995, 200)] * 2))
    if hasattr(light, "width"):
        return cos(turn) * light.width / 2 * x - sin(turn) * light.height / 2 * y
    return light.radius * x[np.hypot(x, y) <= 1]


def visible(light, housing: Callable | None = None, body: Callable | None = flat) -> Lamp:
    """A light, or a face laid out of several, with what is seen of it, in its housing, turned to look along z.

    Shape, size and colour are read from the light, so none of them is said twice. ``body`` makes what the face is seen as,
    and with None it lights and is mirrored but is not seen. ``housing`` is given the width and the height of the whole.
    """
    parts, whole = light if isinstance(light, Face) else Face([Part(light)])
    stood, faces, places, area, reached = [], [], [], 0.0, np.zeros(2)
    for part, x, y, turn in parts:
        part.position = 0, 0, 0
        if hasattr(part, "target"):
            part.target = 0, 0, 1
        shape, face = outline(part), None
        if shape:
            area += shape.area()
            places.append(x + spread_over(part, turn))
            edge = shape.transformed((cos(turn), sin(turn), -sin(turn), cos(turn), 0, 0)).points()
            reached = np.maximum(reached, np.abs(np.add(edge, (x, y))).max(0))
            if body and not whole:
                worn = body(part.color)
                face = sphere(part.radius, material=worn, cast_shadow=False) if is_ball(part) else \
                    model(solids.extrude(shape, 0.001, parts="front"), material=worn, cast_shadow=False)
                faces.append(face)
        stood.append(group(part, face, position=(x, y, 0), rotation=(0, 0, turn)))
    if body and whole:
        faces = [model(solids.extrude(whole, 0.001, parts="front"), material=body(parts[0].light.color), cast_shadow=False)]
    wide, high = 2 * reached
    rig = group(*stood, *faces[:1 if whole else 0], group(*housing(wide, high)) if housing else None)
    most = np.ptp(np.quantile(np.concatenate(places), (0.1, 0.9))) if places else 0
    return Lamp(rig, [part.light for part in parts], faces, area, float(wide), float(most), is_ball(parts[0].light))


# A light has no word for what is drawn on its face, and what stands before one is not seen in a mirror. So a face with bars across
# it, or a hole in it, is laid out of several lights here, which are mirrored as they lie.

def panes(light, across: int, down: int, bar: float, samples: int = 128) -> Face:
    """A rectangle of light parted by bars. ``samples`` are those of its shadow, shared among the panes."""
    width, height = (light.width - bar * (across - 1)) / across, (light.height - bar * (down - 1)) / down
    return Face([Part(rect_light(width=width, height=height, color=light.color, shadows=light.shadows,
                                 shadow_samples=samples // (across * down), shadow_normal_bias=light.shadow_normal_bias),
                      (width + bar) * (column - (across - 1) / 2), (height + bar) * (line - (down - 1) / 2))
                 for column in range(across) for line in range(down)])


def ring(light, hole: float, count: int = 12) -> Face:
    """A disc of light whose middle is hidden, as a cup hides that of a dish. It is laid out of ``count`` straight ones."""
    middle, deep = (light.radius + hole) / 2, light.radius - hole
    seen = shapes.circle(radius=light.radius)
    seen.extend(shapes.circle(radius=hole).reversed())
    return Face([Part(rect_light(width=2 * middle * tan(pi / count), height=deep, color=light.color, shadows=light.shadows,
                                 shadow_samples=max(8, 128 // count)), middle * sin(turn), middle * cos(turn), -turn)
                 for turn in (tau * at / count for at in range(count))], seen)


def luminance(color) -> float:
    """How much of white light a colour lets through, to the eye."""
    shown = np.array(rgba(color)[:3])
    linear = np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4)
    return float(linear @ (0.2126, 0.7152, 0.0722))


def metered(lamp: Lamp, lux: float, away: float) -> float:
    """Has a lamp bring so many lux to what is so far before it, whatever its size and its colour, and answers how bright its face is
    then, in times the white of a sheet of paper that is as well lit as can be shown."""
    for part in lamp.parts:
        size = {word: getattr(part, word) for word in ("width", "height", "radius") if hasattr(part, word)} if not lamp.is_ball else {}
        part.intensity = lumens(lux / len(lamp.parts), away, **size) / luminance(part.color)
    if not lamp.area:
        return 0.0
    given = sum(part.intensity * luminance(part.color) for part in lamp.parts)
    return given / (pi * lamp.area * (4 if lamp.is_ball else 1))


# Where one stands.

def toward(azimuth: float, elevation: float) -> np.ndarray:
    """The step from a subject to what stands so many degrees round it, to the right of the camera, and so many up."""
    around, level = radians(azimuth), cos(radians(elevation))
    return np.array([sin(around) * level, sin(radians(elevation)), cos(around) * level])


def facing(position, target) -> tuple[float, float, float]:
    """The turns that bring what looks along z to look from one point toward another."""
    x, y, z = (to - at for to, at in zip(target, position))
    return atan2(-y, hypot(x, z)), atan2(x, z), 0


def placed(lamp: Lamp, azimuth, elevation: float, away: float, lux: float, target=(0, 0, 0), feather: float = 0,
           on: Callable | None = None):
    """A lamp round a subject, metered there and turned to it, or ``feather`` degrees past it, on what carries it.

    ``azimuth`` may be a computed, and the lamp then goes round. With no lux at all it is switched off.
    """
    metered(lamp, lux, away)
    if not lux:
        for part in lamp.parts:
            part.shadows = False
        for face in lamp.faces:
            face.material = material("#8f8c86", roughness=0.7)

    def at():
        return tuple(np.add(target, away * toward(azimuth() if callable(azimuth) else azimuth, elevation)))

    def turned():
        up, around, _ = facing(at(), target)
        return up, around + radians(feather), 0

    place, turn = (computed(at), computed(turned)) if callable(azimuth) else (at(), turned())
    lamp.rig.position, lamp.rig.rotation = place, turn
    return group(lamp.rig, group(*on(target[1] + away * sin(radians(elevation))), position=place) if on else None)


# Housings: what stands behind a face, for the width and the height of it.

def cloth_box(wide, high, proud: float = 0.04):
    """A black cloth box that narrows behind the face and stands a little proud of it."""
    out, deep = 2 ** 0.5, min(0.38, 0.65 * max(wide, high))
    walls = solids.lathe([(out, proud), (out * 1.03, proud), (out * 1.03, -0.01), (0.3 * out, -deep), (0, -deep)],
                         segments=4, start="-135deg", end="225deg")
    yield model(walls, rotation=(pi / 2, 0, 0), scale=(wide / 2, 1, high / 2), material=CLOTH(), cast_shadow=False)
    yield cylinder(0.055, 0.16, position=(0, 0, -deep - 0.07), rotation=(pi / 2, 0, 0), material=CLOTH(), cast_shadow=False)


def bowl(wide, high):
    """The dish: a white bowl with a cup before the middle of it."""
    yield model(solids.lathe([(1, 0.01), (1.03, 0.01), (0.96, -0.12), (0.34, -0.42), (0, -0.42)], segments=96, crease_angle="50deg"),
                rotation=(pi / 2, 0, 0), scale=wide / 2, material=material("#c9c7c2", roughness=0.5, double_sided=True), cast_shadow=False)
    yield cylinder(0.36 * wide / 2, 0.02, position=(0, 0, 0.03), rotation=(pi / 2, 0, 0), cast_shadow=False,
                   material=material("#8e8c88", roughness=0.5))
    yield cylinder(0.055, 0.16, position=(0, 0, -0.42 * wide / 2 - 0.07), rotation=(pi / 2, 0, 0), material=CLOTH(), cast_shadow=False)


def holder(wide, high):
    """What a bare bulb is screwed into."""
    yield cylinder(0.028, 0.12, position=(0, 0, -wide / 2 - 0.055), rotation=(pi / 2, 0, 0), material=CLOTH(), cast_shadow=False)


def tube(wide, high):
    """The snoot: a tube over the bulb, which is why its light ends."""
    yield model(solids.lathe([(0.062, 0.2), (0.066, 0.2), (0.07, -0.04), (0.055, -0.16), (0, -0.16)], segments=64),
                rotation=(pi / 2, 0, 0), material=CLOTH(), cast_shadow=False)


def board(wide, high):
    """A white card, just behind the light that stands for what it gives back."""
    yield cuboid(wide, high, 0.004, position=(0, 0, -0.012), material=material("#f4f2ed", roughness=1, specular=0), cast_shadow=False)


def frame(wide, high, across: int = 2, down: int = 3, bar: float = 0.05):
    """The wood of a window, its bars and what goes round it."""
    painted = material("#5d5a55", roughness=0.7)
    for column in range(1, across):
        yield cuboid(bar, high, 0.05, position=(wide * (column / across - 0.5), 0, -0.02), material=painted, cast_shadow=False)
    for line in range(1, down):
        yield cuboid(wide, bar, 0.05, position=(0, high * (line / down - 0.5), -0.02), material=painted, cast_shadow=False)
    for side in (-1, 1):
        yield cuboid(0.07, high + 0.14, 0.08, position=(side * (wide / 2 + 0.035), 0, 0), material=painted, cast_shadow=False)
        yield cuboid(wide, 0.07, 0.08, position=(0, side * (high / 2 + 0.035), 0), material=painted, cast_shadow=False)


# What carries one that hangs so high, from where it hangs.

def stand(high):
    """A pole down to the ground, on three legs."""
    yield cylinder(0.018, high, position=(0, -high / 2, 0), material=STEEL(), cast_shadow=False)
    for turn in (0.5, 0.5 + tau / 3, 0.5 + 2 * tau / 3):
        yield cylinder(0.014, 0.36, position=(0.15 * sin(turn), 0.1 - high, 0.15 * cos(turn)), cast_shadow=False, material=STEEL(),
                       rotation=(1.0 * cos(turn), 0, -1.0 * sin(turn)))


def boom(high):
    """An arm from above, out of the picture."""
    yield cylinder(0.012, 1.8, position=(0, 0.9, 0), material=STEEL(), cast_shadow=False)
