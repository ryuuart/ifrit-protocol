"""The things that the rules stand for, on one shelf and at arm's length. Each wears the very fill that its section shows close."""

from __future__ import annotations

from math import cos, pi, sin

import numpy as np

from sigil import Graphics, Path, Transform, kit
from sigil.compositor import solid, stack
from sigil.fills import grain, tile
from sigil.kit import LightPanel
from sigil.solids import extrude, lathe
from sigil.world import camera, cuboid, group, material, model, parametric, plane, sphere, texture

from . import floor, marble, press, sign, timber
from .cloth import cloth
from .dial import gauge, lit

LEATHER = "#5a2e22"


def worn(fill, wide: float, high: float, **said):
    return material(color_texture=texture(fill, wide, high, density=2), **said)


def drawn(wide: float, high: float, draw) -> Graphics:
    pen = Graphics(wide, high)
    draw(pen)
    return pen


def book(**placed):
    """A half-bound book: marbled paper on its boards, and leather where hands and shelves wear it, on the spine and the corners."""
    def binding(pen):
        pen.image(marble.combed(), -60, -60, 420, 520)
        pen.no_stroke()
        pen.fill(grain(LEATHER, amount=0.10, size=2.4))
        pen.rect(0, 0, 58, 400)
        for corner in ([(300, 0), (240, 0), (300, 60)], [(300, 400), (240, 400), (300, 340)]):
            pen.polygon(corner)
        pen.fill("#c9a04e")
        pen.rect(60, 0, 1.6, 400)
    cover = worn(drawn(300, 400, binding), 300, 400, roughness=0.5, clearcoat=0.25, clearcoat_roughness=0.35)
    hide = material(LEATHER, roughness=0.55)
    wide, high, thick = 0.96, 1.28, 0.26
    return group(
        cuboid(wide - 0.05, high - 0.06, thick - 0.05, position=(-0.01, 0, 0),
               material=worn(grain("#ece2cb", amount=0.10, size=(120, 1.2)), 200, 200, roughness=0.95)),
        cuboid(wide, high, 0.03, position=(0, 0, thick / 2), material=hide), cuboid(wide, high, 0.03, position=(0, 0, -thick / 2), material=hide),
        plane(wide, high, position=(0, 0, thick / 2 + 0.0165), material=cover),
        model(lathe([(thick / 2 + 0.014, -high / 2), (thick / 2 + 0.014, high / 2)], start="-180deg", end="0deg", segments=32),
              position=(-wide / 2 + 0.01, 0, 0),
              material=material(LEATHER, roughness=0.5, double_sided=True)),
        *(model(lathe([(thick / 2 + 0.014, at - 0.022), (thick / 2 + 0.032, at - 0.008), (thick / 2 + 0.032, at + 0.008),
                       (thick / 2 + 0.014, at + 0.022)],
                      start="-180deg", end="0deg", segments=32), position=(-wide / 2 + 0.01, 0, 0), material=hide) for at in (-0.42, -0.14, 0.14,
                                                                                                                              0.42)),
        **placed)


def board(**placed):
    """A board of the quartered log. What is met at its head are the same rings, and the rays run along it."""
    wide, high, thick = 0.92, 1.42, 0.16
    head = timber.across(230, -700)
    return group(cuboid(wide, high, thick, material=material("#b07d46", roughness=0.7)),
                 plane(wide, high, position=(0, 0, thick / 2 + 0.001),
                       material=worn(marbled(timber.quarter(), 230, 355), 230, 355, roughness=0.5, clearcoat=0.2, clearcoat_roughness=0.4)),
                 plane(wide, thick, position=(0, high / 2 + 0.001, 0), rotation=(-pi / 2, 0, 0),
                       material=worn(marbled(head, 230, 40), 230, 40, roughness=0.8)), **placed)


def marbled(fill, wide: float, high: float, bleed: float = 40):
    """A fill that was pushed, laid larger than it is worn and cut."""
    pen = Graphics(wide, high)
    pen.image(fill, -bleed, -bleed, wide + 2 * bleed, high + 2 * bleed)
    return pen


def bolster(**placed):
    profile = [(0.0, -0.70), (0.13, -0.69), (0.24, -0.63), (0.285, -0.50), (0.295, -0.2), (0.297, 0.0), (0.295, 0.2), (0.285, 0.50), (0.24, 0.63),
               (0.13, 0.69), (0.0, 0.70)]
    line = Path.polygon(profile, closed=False)
    ticking = cloth("Ticking", "Herringbone", 2.0, (420, 300))
    return model(lathe(line, segments=96, crease_angle="70deg"), rotation=(0, 0, pi / 2),
                 material=worn(ticking, 420, 300, roughness=1, specular=0.2, sheen_color="#6b665c", sheen_roughness=0.6), **placed)


def folded(sett: str = "Gingham", **placed):
    """A cloth folded over and over: one length, seen from its edge a line that goes there and back."""
    laps, wide, rise = 6, 1.04, 0.062
    line = []
    for lap in range(laps):
        way = 1 if lap % 2 == 0 else -1
        for share in np.linspace(-0.5, 0.5, 12):
            line.append((way * share * wide, lap * rise + 0.004 * sin(9 * share + lap)))
        if lap < laps - 1:
            for turn in np.linspace(-pi / 2, pi / 2, 9)[1:-1]:
                line.append((way * (wide / 2 + rise / 2 * cos(turn)), (lap + 0.5) * rise + rise / 2 * sin(turn)))
    line = np.array(line)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    deep = 0.86

    def point(u, v):
        s = u * far[-1]
        return (*(float(np.interp(s, far, line[:, axis])) for axis in (0, 1)), (v - 0.5) * deep)
    long = 230 * far[-1]
    return parametric(point, width_segments=360, height_segments=4,
                      material=worn(cloth(sett, "Plain", 1.7, (long, 230 * deep)), long, 230 * deep, roughness=1, specular=0.15, double_sided=True,
                                    sheen_color="#5a5450", sheen_roughness=0.7), **placed)


def card(**placed):
    face = stack(solid(press.PAPER), press.printed(press.picture(), press.SCREENS["Dots at 45"](3.4)))
    return group(cuboid(1.16, 0.90, 0.02, material=material("#efeadd", roughness=0.9)),
                 plane(1.04, 0.78, position=(0, 0, 0.0115), material=worn(face, 320, 240, roughness=0.75)), **placed)


def slab(wide: float = 1.10, high: float = 1.10, **placed):
    """Ground flat and polished: the stones as smooth as each other, and the cement duller."""
    long, tall = wide * 260, high * 260
    dull = floor.block(("#262626",), "#9a9a9a")
    return cuboid(wide, high, 0.12, material=worn(tile(floor.block()), long, tall, roughness_texture=texture(tile(dull), long, tall, density=2)),
                  **placed)


def number(**placed):
    x, y, wide, high = sign.PLATE.bounds()
    size = 1.42 / wide
    plate = sign.PLATE.transformed(Transform.scale(size, size) @ Transform.translate(-x - wide / 2, -y - high / 2))
    face = Graphics(wide, high)
    face.image(sign.sign(wall=False), -x, -y, sign.WIDE, sign.HIGH)

    def domed(u, v):
        return ((u - 0.5) * 1.42, (0.5 - v) * 1.42 * high / wide, 0.012 + 0.10 * (1 - (2 * u - 1) ** 4) * (1 - (2 * v - 1) ** 4))
    shown = Graphics(wide, high)
    with shown.layer(clip=sign.PLATE.transformed(Transform.translate(-x, -y))):
        shown.draw(face)
    return group(model(extrude(plate, 0.02), material=material("#2e2b29", roughness=0.6)),
                 parametric(domed, width_segments=60, height_segments=40,
                            material=worn(shown, wide, high, roughness=0.12, clearcoat=1, clearcoat_roughness=0.04, alpha_mode="mask")), **placed)


def balls(**placed):
    """A ball, and a disc with a ball painted on it by one gradient."""
    disc = Graphics(200, 200)
    disc.no_stroke()
    disc.fill(lit(100, 100, 100, (62, 58)))
    disc.rect(0, 0, 200, 200)
    return group(sphere(0.36, position=(-0.40, 0.36, 0.05), material=material("#a82a20", roughness=0.16, clearcoat=1, clearcoat_roughness=0.05)),
                 model(extrude(Path.circle(0, 0, 0.36), 0.02), position=(0.42, 0.36, 0.1), material=worn(disc, 200, 200, unlit=True)), **placed)


def instrument(share: float = 0.62, **placed):
    face = Graphics(300, 300)
    gauge(face, 150, 150, 150, share)
    brass = material("#c79a45", metallic=1, roughness=0.22)
    return group(model(lathe([(0.52, -0.16), (0.60, -0.16), (0.62, -0.10), (0.62, 0.06), (0.60, 0.10), (0.55, 0.10), (0.51, 0.02), (0.50, -0.02)],
                             segments=128),
                       rotation=(pi / 2, 0, 0), material=brass),
                 model(extrude(Path.circle(0, 0, 0.515), 0.02), position=(0, 0, -0.01), material=worn(face, 300, 300, roughness=0.6)),
                 cuboid(0.5, 0.10, 0.26, position=(0, -0.64, 0), material=brass), **placed)


PANELS = {
    "Window": LightPanel("-52deg", "38deg", 5, 2.4, 2.6, "#fff6e8", illuminance=4300, shadows=True),
    "Over": LightPanel("175deg", "64deg", 6, 7, 1.6, "#f4f7ff", illuminance=1500, shadows=True),
    "Strip": LightPanel("66deg", "14deg", 6, 0.6, 5, "#ffffff", illuminance=900),
    "Fill": LightPanel("24deg", "18deg", 6, 6, 3.0, "#fff5ea", illuminance=420),
}
NAMES = (("A half-bound book", 5), ("A quartered board", 6), ("A bolster and a cloth", 3), ("A printed card", 4), ("A slab of floor", 7),
         ("A house number", 8), ("A ball, and one painted", 9), ("A gauge", 9))


def scene():
    pitch = 1.46
    at = [(place - 3.5) * pitch for place in range(8)]
    lean = -0.16
    things = [book(position=(at[0], 0.64, 0), rotation=(0, 0.42, 0)), board(position=(at[1], 0.71, 0), rotation=(0, -0.28, 0)),
              folded(position=(at[2], 0.03, 0.10), rotation=(0, 0.20, 0)), bolster(position=(at[2], 0.66, 0.02)),
              card(position=(at[3], 0.47, 0.1), rotation=(lean, 0.10, 0)), slab(position=(at[4], 0.56, 0), rotation=(lean, -0.25, 0)),
              number(scale=0.86, position=(at[5], 0.42, 0.05), rotation=(lean, 0.12, 0)), balls(scale=0.86, position=(at[6], 0, 0)),
              instrument(position=(at[7], 0.69, 0), rotation=(0, -0.22, 0))]
    return kit.studio(*things, camera((0, 3.0, 21), target=(0, 0.66, 0), fov="6.0deg"), panels=PANELS, reach=3.2, floor=0.0, ground="#aaa293",
                      background="#5a554c", width="100%", height="100%")
