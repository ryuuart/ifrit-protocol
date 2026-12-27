"""One drawing given to three words of a material: what colour it is, how high it stands and how rough it is."""

from __future__ import annotations

from math import sin, tau

from sigil import kit
from sigil.compositor import solid, stack
from sigil.fills import tile, turbulence
from sigil.kit import LightPanel
from sigil.signals import computed
from sigil.world import camera, material, plane, texture

from . import floor, timber

LONG, TALL = 150, 84                                           # the piece of the board, in units of its drawing
FINE = 8                                                        # pixels a unit, for the maps
DEEP = 1.6                                                      # how far down a pore is, in units of the drawing
SWING = 12.0                                                    # how many seconds the lamp takes there and back


def map_of(fill):
    return texture(fill, LONG, TALL, density=FINE)


def sunk(seed: int = 9):
    """How high the wood stands, from its own pores: white where it is whole, black down in a pipe."""
    return turbulence(("black", 0.27), ("white", 0.33), type="fractalNoise", base_frequency=(0.8, 0.045), num_octaves=2, seed=seed)


def shine(seed: int = 5):
    """How rough it is, from its own rays: they are hard, and take a polish that the wood round them does not."""
    return turbulence(("#a8a8a8", 0.585), ("#2c2c2c", 0.615), type="fractalNoise", base_frequency=(0.012, 0.095), angle="-13deg", num_octaves=2,
                      seed=seed)


def color():
    # Pushed by a noise the rings have no colour in the last units of their room, so a stain lies under them.
    return stack(solid(timber.SUMMER), timber.quarter())


def pieces():
    """Four of one board: a word more in each, and in the last the same three words from drawings that know nothing of one another."""
    return {
        "Colour": (material(color_texture=map_of(color()), roughness=0.55), "color_texture",
                   "A photograph of a board. The lamp goes over it and nothing in it answers."),
        "+ height": (material(color_texture=map_of(color()), relief=map_of(sunk()), relief_depth=DEEP, relief_shoulder=0.5, roughness=0.55),
                     "relief", "The pores are sunk where the pores are drawn, by the same noise and the same seed."),
        "+ roughness": (material(color_texture=map_of(color()), relief=map_of(sunk()), relief_depth=DEEP, relief_shoulder=0.5,
                                 roughness_texture=map_of(shine()), clearcoat=0.25, clearcoat_roughness=0.45), "roughness_texture",
                        "And the rays take the polish. Silver grain is the joiner’s name for it: it lights up as the board is turned."),
        "Three that disagree": (material(color_texture=map_of(color()), relief=map_of(sunk(31)), relief_depth=DEEP, relief_shoulder=0.5,
                                         roughness_texture=map_of(shine(44)), clearcoat=0.25, clearcoat_roughness=0.45), "seed=31, seed=44",
                                "The same three fills with other seeds. Pores where none are drawn, and shine on no ray: a skin over a photograph."),
    }


def lamps(time):
    """One low window that swings, and little else, so that what lies deep is seen by its shadow."""
    turn = computed(lambda: 0.30 * sin(tau * time() / SWING))
    panels = {"Low": LightPanel("-74deg", "10deg", 4, 0.8, 1.0, "#fff4e2", illuminance=2600, shadows=False),
              "Window": LightPanel("-6deg", "24deg", 5, 2.4, 1.1, "#ffffff", illuminance=1500),
              "Fill": LightPanel("60deg", "50deg", 6, 5, 3, "#e8eeff", illuminance=500)}
    return dict(panels=panels, turn=turn, reach=1.0)


def piece(worn, time):
    return kit.studio(plane(3.0, 1.68, material=worn), camera((0, -1.4, 3.75), target=(0, 0, 0), fov="19deg"), ground="#6d675c", background="#6d675c",
                      width="100%", height="100%", **lamps(time))


def slab(time):
    """A floor under the same lamp: the stones polished, the cement duller and a hair lower, from one block in other colours."""
    long, tall = 960, 600
    print_ = lambda stones, cement: texture(tile(floor.block(stones, cement)), long, tall, density=2)
    stone = material(color_texture=print_(floor.STONES, floor.CEMENT), relief=print_(("white",), "black"), relief_depth=0.16, relief_shoulder=0.8,
                     roughness_texture=print_(("#2a2a2a",), "#c0c0c0"))
    return kit.studio(plane(9.6, 6.0, material=stone, rotation=(-0.98, 0, 0)), camera((0, 0.6, 7.4), target=(0, -0.1, 0), fov="16deg"),
                      panels={"Window": LightPanel("172deg", "24deg", 5, 2.6, 1.5, "#fff6e8", illuminance=2600, shadows=False),
                              "Side": LightPanel("-60deg", "35deg", 5, 2, 2, "#ffffff", illuminance=3000)},
                      turn=computed(lambda: 0.35 * sin(tau * time() / SWING)), reach=2.2, ground="#6d675c", background="#6d675c", width="100%",
                      height="100%")
