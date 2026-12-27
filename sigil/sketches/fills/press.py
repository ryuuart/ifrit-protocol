"""Printing a picture with one ink, which is there or is not: a screen, a rule that is light in one place and dark in the next, decides where.

A place is inked where the picture is darker than the screen is there. So any soft fill is a screen, and how its lightness is shared out is the tone
that it gives.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import cache
from math import acos, pi, radians, sin

import numpy as np

from sigil import Image, Path, io, kit
from sigil.compositor import layer, shader, solid, stack
from sigil.fills import dots, region, rings, stripes, turbulence
from sigil.kit import LightPanel
from sigil.solids import lathe
from sigil.world import camera, material, model, parametric, sphere, texture

from .cloth import cloth
from .measured import LIGHT, array, pixels, taken

PAPER, BLACK = "#f8f5ec", "#17150f"
SHEET = 320, 240                                                # the picture, in units; every print of it here is this large or a part of it
PITCH = 5.0                                                     # from one dot to the next

CUT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let light = dot(sample(input0, uv).rgb, params.by);
    let hill = sample(input1, uv).r;
    let edge = max(fwidth(hill), 0.004);
    return params.ink * smoothstep(-edge, edge, hill - light);
}
"""


def printed(picture, screen, ink=BLACK, by=LIGHT):
    """A picture in one ink, laid wherever the picture is darker than the screen."""
    return shader(CUT, picture, screen, ink=ink, by=by)


SCREENS: dict[str, Callable] = {
    "Dots at 45": lambda p=PITCH, **at: dots("white", background="black", spacing=p, radius=p * 0.35, softness=p * 0.7, angle="45deg", **at),
    "Dots at 0": lambda p=PITCH, **at: dots("white", background="black", spacing=p, radius=p * 0.35, softness=p * 0.7, **at),
    "Lines": lambda p=PITCH, **at: stripes("black", "white", size=p * 0.45, softness=p * 0.45, angle="20deg", **at),
    "Rings": lambda p=PITCH, x=0.0, y=0.0: rings("black", "white", size=p * 0.45, softness=p * 0.45, x=x + 27.2 * p, y=y + 18.4 * p),
    "Noise": lambda p=PITCH, **at: turbulence(("black", 0.28), ("white", 0.72), type="fractalNoise", base_frequency=2.2 / p, num_octaves=2, **at),
}


# The picture: a pear, a plum and a cloth, in the light of one window.

OUTLINE = Path.from_svg("M 0 -1.0 C 0.30 -1.02 0.56 -0.98 0.72 -0.80 C 0.92 -0.58 0.90 -0.22 0.74 0.05 C 0.58 0.32 0.42 0.44 0.36 0.72 "
                        "C 0.33 0.92 0.22 1.06 0.10 1.05 C 0.05 1.045 0.02 1.02 0 0.99")


def still_life():
    skin = turbulence(("#c7b23c", 0.30), ("#d9c755", 0.5), ("#c3b03a", 0.62), ("#a8963a", 0.80), type="fractalNoise", base_frequency=(0.03, 0.02),
                      num_octaves=5)
    line = [(x, y) for x, y in OUTLINE.points(0.004)]
    pear = model(lathe(line, segments=128, crease_angle="80deg"), rotation=(0, 0, -0.06), position=(-0.42, 0.0, 0),
                 material=material(color_texture=texture(skin, 512, 256, density=2), roughness=0.42, clearcoat=0.3, clearcoat_roughness=0.2))
    stalk = model(lathe([(0.0, 0.34), (0.045, 0.33), (0.030, 0.16), (0.040, 0.0)], segments=24), rotation=(0, 0, -0.32), position=(-0.36, 1.0, 0),
                  material=material("#4b3420", roughness=0.8))

    def fold(u, v):
        x, z = (u - 0.5) * 9, (v - 0.5) * 5 - 0.6
        return x, -1.02 + 0.05 * sin(2.1 * x + 0.8 * z) * min(1.0, max(0.0, 0.2 + 0.5 * z)) + 0.02 * sin(4.7 * x - 1.7 * z), z
    spread = parametric(fold, width_segments=160, height_segments=80,
                        material=material(color_texture=texture(cloth("Gingham", "Plain", 2.6, (1500, 830)), 1500, 830), roughness=1, specular=0.1))
    plum = sphere(0.60, position=(0.98, -0.43, 0.42), material=material("#4a2350", roughness=0.34, clearcoat=0.4, clearcoat_roughness=0.25))
    panels = {"Window": LightPanel("-58deg", "32deg", 5, 2.2, 3.0, "#fff7ea", illuminance=5200, shadows=True),
              "Fill": LightPanel("60deg", "15deg", 6, 4, 4, "#dfe8ff", illuminance=420)}
    return kit.studio(pear, stalk, plum, spread, camera((0.15, 1.15, 6.4), target=(0.16, -0.12, 0), fov="25deg"), panels=panels, reach=1.5,
                      ground="#9aa3a8", background="linear-gradient(#8fa0a3, #c9c8b8)", width="100%", height="100%")


@cache
def picture() -> Image:
    return taken(still_life, *SHEET)


def part(picture: Image, x: float, y: float, side: tuple[float, float]) -> Image:
    """A piece of the picture, by its corner and its sides in units."""
    fine = picture.width / SHEET[0]
    return region(picture, *(round(each * fine) for each in (x, y, *side)))


# Tone.

GREYS = np.linspace(0, 1, 18)


@cache
def curve(screen: str) -> list[tuple[float, float]]:
    """How much of the paper a screen inks for each darkness that is asked of it."""
    sheets = pixels([stack(solid("white"), printed(solid([1 - dark] * 3), SCREENS[screen](6), "black")) for dark in GREYS], 120, 60)
    return [(100 * dark, 100 * (1 - found.mean())) for dark, found in zip(GREYS, sheets)]


@cache
def answered(screen: str) -> Image:
    """The picture in grey, made lighter or darker beforehand by as much as the screen will get it wrong."""
    asked, laid = np.array(curve(screen)).T / 100
    dark = 1 - array(picture()) @ LIGHT
    level = 1 - np.interp(dark, np.maximum.accumulate(laid) + 1e-6 * np.arange(len(laid)), asked)
    return io.image(np.repeat((level * 255).round().astype(np.uint8)[..., None], 3, 2))


def beat(pitch: float, degrees: float) -> float:
    """How far apart two equal screens agree again where one is turned by so much."""
    return pitch / (2 * sin(radians(degrees) / 2)) if degrees else float("inf")


def two(degrees: float, pitch: float = 6.0):
    """Two screens of one pitch, one turned from the other."""
    lay = lambda angle, ink: layer(dots(ink, spacing=pitch, radius=pitch * 0.33, angle=f"{angle}deg"), blend_mode="multiply")
    return stack(solid(PAPER), lay(45, "#17150f"), lay(45 + degrees, "#17150f"))


# Four inks.

SEPARATED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let lack = 1.0 - sample(input0, uv).rgb;
    let grey = min(lack.r, min(lack.g, lack.b));
    let black = saturate((grey - 0.35) / 0.65);
    let ink = saturate((lack - vec3(black)) / (1.0 - black + 0.0001));
    return vec4<f32>(vec3<f32>(1.0 - mix(dot(ink, params.plate), black, params.key)), 1.0);
}
"""
# An ink, what of the picture it stands for, and the angle that its screen is turned to.
PLATES = {"Yellow": ("#f7dc00", (0, 0, 1), 0, 0), "Magenta": ("#d8127d", (0, 1, 0), 0, 75), "Cyan": ("#00a0dc", (1, 0, 0), 0, 15),
          "Black": ("#1a1717", (0, 0, 0), 1, 45)}


def separated(picture, plate: str):
    _, channel, key, _ = PLATES[plate]
    return shader(SEPARATED, picture, plate=channel, key=float(key))


def proof(picture, *plates: str, pitch: float = 3.6, x: float = 0, y: float = 0):
    """As many of the four inks as are named, one over the other on white paper."""
    lay = [layer(printed(separated(picture, name), dots("white", background="black", spacing=pitch, radius=pitch * 0.35, softness=pitch * 0.7,
                                                       angle=f"{PLATES[name][3]}deg", x=x, y=y), PLATES[name][0], (1, 0, 0)), blend_mode="multiply")
           for name in plates]
    return stack(solid(PAPER), *lay)


def inked(radius: float, spacing: float) -> float:
    """The share of its square that a dot covers. Past the touch four caps of it lie over the sides, and are not of this square."""
    half = spacing / 2
    if radius >= half * 2 ** 0.5:
        return 1.0
    cap = radius ** 2 * acos(half / radius) - half * (radius ** 2 - half ** 2) ** 0.5 if radius > half else 0.0
    return (pi * radius ** 2 - 4 * cap) / spacing ** 2
