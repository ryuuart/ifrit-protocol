"""The table: nine things that a potter has a name for, each a form, a coat, a recipe, a clay and an air."""

from collections.abc import Callable
from math import pi, radians, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import use_time
from sigil.signals import computed
from sigil.world import camera, cuboid, group, material

from .ash import ashed
from .carved import petals
from .flaws import crawled, pitted
from .coat import Coat
from .flow import FINE, fired
from .forms import BASIN, BOTTLE, BOWL, JAR, MALLET, SHINO_BOWL, TEA_BOWL, VASE, Form, noise
from .light import lit, sweep
from .nets import cracks, crystals, drawn, grown, spots
from .recipe import GLAZES, OXIDATION, PORCELAIN
from .ware import CRYSTAL, DUST
from .worn import glazed, picture

TURNED = Form(BOWL.outline, bare=0.105, ringed=0.12)            # wiped higher than the others, as its foot is what is looked at
LOOP, TURN = 16, 25                             # seconds of a round, and how many degrees each pot turns to either side in it


def brushed(coat: Coat) -> np.ndarray:
    """Copper brushed on a bowl in one stroke, over the inside and down the front."""
    x, y, z = np.moveaxis(coat.grid.places, -1, 0)
    inside = ~coat.grid.outside[:, None]
    over = np.hypot((x - 0.16 + 0.5 * (z + 0.2)) / 0.13, (z + 0.18) / 0.26)
    front = np.hypot((np.arctan2(x, z) - 0.55) / 0.36, (y - 0.38) / 0.13)
    mask = np.clip((1.05 - np.where(inside, over, front) - 1.6 * (noise(coat.grid.places * 8, 31) - 0.5)) / 0.8 * (0.4 + 1.2 * coat.streaks), 0, 1)
    return np.stack([0 * mask, 0 * mask, mask], -1).astype(np.float32)


class Stands(NamedTuple):
    said: str                                   # what it is of
    cause: str
    at: tuple[float, float]                     # across, and toward the front
    form: Form
    made: Callable[..., object]                 # given where it is placed


def oxblood(**placed):
    return glazed(fired(BOTTLE, 0.8, 9), GLAZES["Oxblood"], PORCELAIN, **placed)


def ash_jar(**placed):
    coat, crust = ashed(JAR, 1.0, 3, seed=12, fine=FINE)
    return glazed(coat, GLAZES["Ash"], "#ad8b72", event=picture(crust), **DUST, **placed)


def crystal_vase(**placed):
    coat = fired(VASE, 0.75, 6)
    return glazed(coat, GLAZES["Crystal"], PORCELAIN, OXIDATION, event=grown(picture(crystals(coat)), 3), **CRYSTAL, **placed)


def celadon_vase(**placed):
    return glazed(fired(MALLET, 0.75, 6, carved=petals), GLAZES["Celadon"], PORCELAIN, **placed)


def hares_fur(**placed):
    coat = fired(TEA_BOWL, 0.85, 4.5, uneven=0.45)
    return glazed(coat, GLAZES["Iron black"], "#5d4a3e", event=picture(spots(coat, 0.009, amount=0.85)), bloom="rgb(158 112 58 / 0.7)",
                  turned="rgb(120 66 28 / 0.7)", **placed)


def crackled(**placed):
    coat = fired(BASIN, 1.3, 3)
    return glazed(coat, GLAZES["Celadon"]._replace(iron=0.7, milk=0.7, grains=0.35), "#6d5648", net=drawn(coat, cracks(coat, 0.085, seed=2)), **placed)


def splashed(**placed):
    coat = fired(BOWL, 1.05, 1.4, uneven=0.4)
    return glazed(coat, GLAZES["Jun"], "#c5b195", event=picture(brushed(coat)), brushed=0.5, **placed)


def shino(**placed):
    coat = pitted(pitted(crawled(fired(SHINO_BOWL, 1.2, 0.8, uneven=0.3), 0.16, 0.022), 0.010, 0.30), 0.016, 0.06, seed=16)
    return glazed(coat, GLAZES["Shino"], "#b98a68", OXIDATION, flashed=0.4, grained=5, **placed)


def turned_over(**placed):
    return glazed(fired(TURNED, 0.85, 4.5, uneven=0.45, seed=8), GLAZES["Honey"], "#c2a683", OXIDATION, flashed=0.35, grained=2, scars=3, **placed)


STANDING = {
    "Langyao bottle": Stands("Copper red", "The surface has lost its copper. Where the glaze is no deeper than that, at the lip, it is white.",
                             (-1.95, -0.85), BOTTLE, oxblood),
    "Shigaraki jar": Stands("Wood ash", "Ash fell on the shoulder, toward the fire. Where it lay thin it is a grey crust. Where it lay deep it melted, and ran.",
                            (-0.72, -1.05), JAR, ash_jar),
    "Crystalline vase": Stands("Zinc and cobalt", "Held hot on its way down, it grew discs of needles from a few seeds, until they met.",
                               (0.62, -0.95), VASE, crystal_vase),
    "Mallet vase": Stands("Celadon", "One glaze, pale on the edge of a cut and dark at its foot, where it is deepest.",
                          (1.75, -0.8), MALLET, celadon_vase),
    "Jian tea bowl": Stands("Iron black", "Bubbles brought up iron, and as the glaze ran it drew each spot out into a hair.",
                            (-2.1, 0.72), TEA_BOWL, hares_fur),
    "Guan basin": Stands("Celadon, thick", "It shrank more than its clay. The first cracks took in ink, and the later ones tea.",
                         (-0.98, 0.62), BASIN, crackled),
    "Jun bowl": Stands("Iron and milk", "No blue is in it: fine drops in the melt send back blue, as a sky does. The purple is copper.",
                       (0.22, 0.80), BOWL, splashed),
    "Shino bowl": Stands("Feldspar", "Thick, stiff and barely melted. It drew back from its cracks with a fat edge, and is pitted where bubbles broke.",
                         (1.22, 0.66), SHINO_BOWL, shino),
    "Bowl, turned over": Stands("Honey", "What a potter looks at first: the ring wiped bare, a roll that stopped short of it, and three scars of what it stood on.",
                                (2.2, 0.72), BOWL, turned_over),
}
TIPPED, LEANS, STEP = radians(24), radians(48), 0.30


def table(wide: float, high: float):
    time = use_time()
    things, feet = [cuboid(5.3, STEP, 1.5, radius=0.02, position=(0.05, STEP / 2, -0.95), material=material("#3f3d3a", roughness=0.8))], []
    for place, (name, stands) in enumerate(STANDING.items()):
        x, z = stands.at
        swing = computed(lambda place=place: radians(TURN) * sin(tau * (time() / LOOP + 0.37 * place)))
        if name == "Bowl, turned over":
            # On the front of its rim, and leaning back on a block that it hides, so that its foot is seen.
            rim = float(stands.form.outline[8][0])
            things += [group(group(stands.made(position=(0, stands.form.high, 0), rotation=(pi, 0, 0)), rotation=(0, swing, 0)),
                             position=(x, rim * sin(LEANS), z), rotation=(LEANS, 0, 0)),
                       cuboid(0.4, 0.5, 0.08, radius=0.01, position=(x, 0.25, z - 0.27), material=material("#1a1917", roughness=0.4))]
        elif name == "Guan basin":
            # On a stand, tipped to the front, so that its floor is seen.
            things += [group(group(stands.made(), rotation=(0, swing, 0)), position=(x, 0.16, z), rotation=(TIPPED, 0, 0)),
                       cuboid(0.62, 0.05, 0.05, radius=0.01, position=(x, 0.025, z + 0.40), material=material("#1a1917", roughness=0.4)),
                       cuboid(0.62, 0.30, 0.05, radius=0.01, position=(x, 0.15, z - 0.38), material=material("#1a1917", roughness=0.4))]
        else:
            things.append(group(stands.made(), position=(x, STEP if z < 0 else 0, z), rotation=(0, swing, 0)))
        out = stands.form.smooth[0][:, 0]
        ring = float(out.max()) if name == "Bowl, turned over" else float(out[stands.form.smooth[0][:, 1] < 0.02].max())
        if z > 0:
            feet.append((x, z, ring, 0.16))
    return lit(*things, sweep(feet), camera((0, 2.85, 9.0), (0.05, 0.66, 0), fov="18.4deg"), samples=16, width=wide, height=high)
