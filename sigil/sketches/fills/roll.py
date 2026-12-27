"""A length of printed paper coming off its roll. What it is printed with is four words, and at each red line one of them is another.

The words are gone through so that each change is of one alone and the last leads back to the first, so the paper has no end. It carries them in
print along its near edge, as wallpaper carries the names of its makers.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import cache
from math import cos, pi, sin, tau

import numpy as np

from sigil import Graphics, Path, Transform, kit
from sigil.compositor import layer, solid, stack
from sigil.fills import grain, stripes, tile
from sigil.kit import LightPanel
from sigil.signals import computed
from sigil.solids import extrude, lathe
from sigil.world import camera, cuboid, group, material, model, parametric, texture

from .blocks import CREAM, SIDE, STRAW, block, pomegranate, sprig

RED, INK = kit.PALETTE.warm, kit.PALETTE.figure
PRINT = 160                                                     # of the paper, the side of one impression
STRETCH = 4 * PRINT                                             # after how much of it a word changes
NEAR, FAR = 46, 14                                              # the plain edges: the near one carries the words
HIGH = FAR + 3 * PRINT + NEAR                                   # how wide the paper is
UNIT = 2.2 / HIGH                                               # what one unit of the drawing is on the bench


@dataclass(frozen=True)
class Printed:
    """What a paper is printed with, in four words."""

    motif: str = "sprig"
    repeat: str = "straight"
    ground: str = "plain"
    grain: str = "smooth"


MOTIFS = {"sprig": sprig, "pomegranate": pomegranate}
REPEATS = {"straight": "", "half drop": "half", "brick": "brick"}
GROUNDS = {"plain": lambda: solid(CREAM), "stripe": lambda: stripes((STRAW, PRINT / 4), (CREAM, PRINT / 4), angle="90deg", x=PRINT / 8)}
GRAINS = {"smooth": None,
          "laid": lambda: stack(stripes(("#ffffff", 1.1), ("#ddd3bd", 0.9)), stripes(("#c9bc9f80", 1.2), ("transparent", 38.8), angle="90deg"))}
OTHER = Printed("pomegranate", "half drop", "stripe", "laid")
WORDS = "motif", "repeat", "ground", "grain"


def turns() -> list[tuple[Printed, str]]:
    """Every stretch of the paper with the word that is new in it: there word by word, and word by word back."""
    now, found = Printed(), []
    for other in (OTHER, Printed()):
        for word in WORDS:
            now = replace(now, **{word: getattr(other, word)})
            found.append((now, word))
    return found


def paper(printed: Printed, side: float = PRINT):
    """The whole paper as one fill: the ground, the block over it again and again, and the grain of the stuff over both."""
    drawn = tile(block(MOTIFS[printed.motif], REPEATS[printed.repeat], side=side, pins=True))
    grained = GRAINS[printed.grain]
    return stack(GROUNDS[printed.ground](), layer(drawn, blend_mode="multiply"), *([layer(grained(), blend_mode="multiply")] if grained else []))


@cache
def length() -> Graphics:
    """All eight stretches end to end, with a red line at each join and the words along the near edge."""
    stretches = turns()
    pen = Graphics(len(stretches) * STRETCH, HIGH)
    pen.no_stroke()
    pen.fill(CREAM)
    pen.rect(0, 0, pen.width, HIGH)
    for at, (printed, changed) in enumerate(stretches):
        with pen.state():
            pen.translate(at * STRETCH, 0)
            pen.image(paper(printed), 0, FAR, STRETCH, 3 * PRINT)
            pen.fill(CREAM)
            pen.rect(0, FAR + 3 * PRINT, STRETCH, NEAR)
            pen.fill(RED)
            pen.rect(-1.5, 0, 3, HIGH)
            x = 18
            for word in WORDS:
                said = getattr(printed, word)
                pen.text_style(kit.SANS, 27, font_weight=700 if word == changed else 400)
                pen.fill(RED if word == changed else INK)
                pen.text(said, x, HIGH - 15)
                x += pen.text_layout(said).width + 26
    return pen


# Its way through the air.

ROUND, THICK, LAPS = 0.46, 0.045, 3.2                          # the roll: its radius, from lap to lap, and how many there are
LEFT, DROP, FLAT = -3.15, 2.0, 8.4                             # where its middle is, how far it takes to come down, and how much lies flat


@cache
def way() -> tuple[np.ndarray, np.ndarray]:
    """The line that the paper runs along seen from its edge, and how far along it each place is."""
    turned = np.linspace(-tau * LAPS, 0, 900)
    out = ROUND + THICK * turned / tau
    share = np.linspace(0, 1, 120)[1:]
    along = np.linspace(0, FLAT, 300)[1:]
    line = np.concatenate([
        np.stack([LEFT + out * np.sin(turned), ROUND + out * np.cos(turned)], 1),
        np.stack([LEFT + DROP * share, 0.012 + (2 * ROUND - 0.012) * (1 + np.cos(pi * share ** 0.85)) / 2], 1),
        np.stack([LEFT + DROP + along, 0.012 + 0.018 * (1 - np.cos(along * 2.1)) * np.exp(-along / 5)], 1)])
    return line, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])


def laid(under: float = 0.0):
    """The paper as a body, or what lies so far under it. ``u`` runs along it from the core of the roll, and ``v`` toward the viewer."""
    line, far = way()
    ahead = np.gradient(line, axis=0)
    line = line - under * np.stack([-ahead[:, 1], ahead[:, 0]], 1) / np.linalg.norm(ahead, axis=1)[:, None]

    def point(u, v):
        s = u * far[-1]
        x, y = (float(np.interp(s, far, line[:, axis])) for axis in (0, 1))
        lies = min(1.0, max(0.0, (s - far[-1] + FLAT) / 1.5))
        lift = 0.035 * lies * lies * max(0.0, (v - 0.8) / 0.2) ** 2 * (1 + sin(2.3 * x))
        return x, y + lift, (v - 0.5) * HIGH * UNIT
    return point, float(far[-1])


def running(shift):
    """The paper on the bench, printed with as much of the length as has come off by ``shift``, in units of the drawing."""
    point, long = laid()
    whole = length()
    wide = long / UNIT
    worn = computed(lambda: texture(tile(whole, position=(shift(), 0)), wide, HIGH))
    back, _ = laid(0.006)
    return [parametric(point, width_segments=620, height_segments=24, material=material(color_texture=worn, roughness=0.82, specular=0.4)),
            parametric(back, width_segments=620, height_segments=24, material=material("#e9dfca", roughness=0.95, double_sided=True))]


# What printed it.

WOOD = PRINT * UNIT * 1.22                                       # the side of the wood that a block is cut on

def cut_block(ink: str, parts: list[Path], **placed):
    """One block of pearwood: what it prints stands out of it the other way round, wet, and as large as it is on the paper.

    The wood goes on past the square that comes round again, so that a leaf that reaches over it is backed. The pins stand at the corners of
    that square, where the next impression has its own.
    """
    side, size = WOOD, PRINT * UNIT / SIDE
    wood = material("#b98c5e",
                    color_texture=texture(grain("#ffffff", amount=0.16, size=(60, 1.6), angle="3deg", seed=len(parts)), 200, 200, density=2),
                    roughness=0.55)
    dark = material("#94683f", roughness=0.7)
    wet = material(ink, roughness=0.12, clearcoat=1, clearcoat_roughness=0.05)
    faces = [model(extrude(part.transformed(Transform.scale(-size, size) @ Transform.translate(-SIDE / 2, -SIDE / 2)), 0.05), position=(0, 0, 0.105),
                   material=wet) for part in parts]
    pins = [model(lathe([(0.0, 0.10), (0.012, 0.09), (0.014, 0.0)], segments=16), rotation=(pi / 2, 0, 0),
                  position=(x * size * SIDE / 2, y * size * SIDE / 2, 0.08),
                  material=material("#d9b46a", metallic=1, roughness=0.25)) for x in (-1, 1) for y in (-1, 1)]
    return group(cuboid(side, side, 0.16, material=wood), cuboid(side * 0.98, side * 0.98, 0.04, position=(0, 0, -0.1), material=dark), *faces, *pins,
                 **placed)


def printer():
    """The three blocks of one motif, one for each ink, turned up to be seen."""
    cut = list(sprig().items())
    lean, side = -1.02, WOOD
    middle = 0.5 * side * cos(lean) + 0.10
    return [cuboid(3.3, 0.34, 0.14, position=(1.62, 0.17, 1.66), material=material("#c9a77c", roughness=0.7)),
            *(cut_block(ink, parts, position=(x, middle, 2.08), rotation=(lean, 0, turn))
              for (ink, parts), x, turn in zip(cut, (0.55, 1.62, 2.70), (0.03, -0.02, 0.025)))]


def dish(ink: str, x: float, z: float, size: float = 0.34):
    """A white dish with ink in it."""
    white = material("#efece4", roughness=0.25, clearcoat=0.6)
    bowl = [(0.0, 0.03), (0.52, 0.03), (0.60, 0.0), (0.66, 0.0), (0.92, 0.36), (1.0, 0.44), (0.95, 0.45), (0.86, 0.36), (0.62, 0.09), (0.0, 0.07)]
    return group(model(lathe([(size * r, size * y) for r, y in bowl], segments=96, crease_angle="50deg"), material=white),
                 model(lathe([(size * 0.80, size * 0.285), (0.0, size * 0.285)], segments=64), material=material(ink, roughness=0.06, clearcoat=1)),
                 position=(x, 0, z))


def inks():
    return [dish(ink, x, z) for ink, x, z in zip(sprig(), (0.9, 1.75, 2.6), (-1.95, -2.05, -1.9))]


PANELS = {
    "Window": LightPanel("-78deg", "24deg", 5, 3.0, 2.2, "#fff6e8", illuminance=3600, shadows=True),
    "Over": LightPanel("170deg", "66deg", 6, 5, 2.0, "#f4f7ff", illuminance=1300, shadows=True),
    "Fill": LightPanel("35deg", "30deg", 6, 5, 3.4, "#fff5ea", illuminance=320),
    "Strip": LightPanel("70deg", "14deg", 6, 0.6, 4, "#ffffff", illuminance=500),
}


def bench(shift):
    return kit.studio(*running(shift), *printer(), *inks(), camera((0.45, 5.3, 7.7), target=(0.02, 0.12, 0.34), fov="24.5deg"),
                      panels=PANELS, reach=2.6, floor=0.0, ground="#a59c8c", width="100%", height="100%")
