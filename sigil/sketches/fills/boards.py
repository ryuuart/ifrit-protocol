"""One drawing given to three words of a material: what colour it is, how high it stands and how rough it is."""

from __future__ import annotations

from math import pi, sin, tau

from sigil import kit
from sigil.fills import tile
from sigil.kit import LightPanel
from sigil.signals import computed
from sigil.world import camera, material, plane, texture

from . import floor, timber
from .timber import Wood

LONG, TALL = 150, 84                                           # the piece of the board, in units of its drawing
FINE = 8                                                        # pixels a unit, for the maps
DEEP = 1.6                                                      # how far down a pore is, in units of the drawing
SWING = 12.0                                                    # how many seconds the lamp takes there and back


def map_of(fill):
    return texture(fill, LONG, TALL, density=FINE)


#: The board in greys: how high each part of it stands, and how rough it is. The rays are hard, and take a polish that the wood round them does not.
HEIGHT = Wood(spring="#ffffff", later=("#ffffff",) * 4, pore="#000000")
ROUGH = Wood(spring="#b0b0b0", later=("#a4a4a4", "#9c9c9c", "#949494", "#8c8c8c"), pore="#d0d0d0", ray="#141414")


def sunk(seed: int = 9):
    return timber.lines(HEIGHT, timber.pores(HEIGHT, seed=seed))


def shine(seed: int = 5):
    return timber.quartered(ROUGH, rays_seed=seed)


def pieces():
    """Four of one board: a word more in each, and in the last the same three words from drawings that know nothing of one another."""
    return {
        "Colour": (material(color_texture=map_of(timber.quarter()), roughness=0.55), "color_texture",
                   "A photograph of a board. The lamp goes over it and nothing in it answers."),
        "+ height": (material(color_texture=map_of(timber.quarter()), relief=map_of(sunk()), relief_depth=DEEP, relief_shoulder=0.5, roughness=0.55),
                     "relief", "The same board in black and white is how high it stands, so a pore is sunk where a pore is drawn."),
        "+ roughness": (material(color_texture=map_of(timber.quarter()), relief=map_of(sunk()), relief_depth=DEEP, relief_shoulder=0.5,
                                 roughness_texture=map_of(shine()), clearcoat=0.25, clearcoat_roughness=0.45), "roughness_texture",
                        "And in greys how rough: the rays take the polish. A joiner calls them silver grain, since they light up as the board is "
                        "turned."),
        "Three that disagree": (material(color_texture=map_of(timber.quarter()), relief=map_of(sunk(31)), relief_depth=DEEP, relief_shoulder=0.5,
                                         roughness_texture=map_of(shine(44)), clearcoat=0.25, clearcoat_roughness=0.45), "seed=31, seed=44",
                                "The same three with other seeds. Pores where none are drawn, and shine on no ray: a skin over a photograph."),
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


LONG_SLAB, DEEP_SLAB, THICK_SLAB = 6.4, 5.2, 0.24                # a slab of floor, in lengths of a hundred units of its drawing


def slab(time):
    """A slab of floor before three tall windows: one block in its colours, in white on black for how high it stands and in greys for how rough.

    The windows stand behind it, as high as the eye does on this side, which is where a floor mirrors to the eye. Stone was polished and shows
    them, and cement was not.
    """
    def print_(stones, cement, long=LONG_SLAB, tall=DEEP_SLAB):
        return texture(tile(floor.block(stones, cement)), 100 * long, 100 * tall, density=3)
    stone = material(color_texture=print_(floor.STONES, floor.CEMENT), relief=print_(("white",), "black"), relief_depth=0.4, relief_shoulder=0.6,
                     roughness_texture=print_(("#141414",), "#dcdcdc"))
    front = material(color_texture=print_(floor.STONES, floor.CEMENT, LONG_SLAB, THICK_SLAB), roughness=0.75)
    end = material(color_texture=print_(floor.STONES, floor.CEMENT, DEEP_SLAB, THICK_SLAB), roughness=0.75)
    swing = computed(lambda: 0.13 * sin(tau * time() / SWING))
    windows = {f"Window {at}": LightPanel(f"{180 + 15 * at}deg", "20deg", 6, 0.5, 2.7, "#fffaf0", illuminance=250) for at in (-1, 0, 1)}
    return kit.studio(
        plane(LONG_SLAB, DEEP_SLAB, material=stone, rotation=(-pi / 2, 0, 0)),
        plane(LONG_SLAB, THICK_SLAB, material=front, position=(0, -THICK_SLAB / 2, DEEP_SLAB / 2)),
        *(plane(DEEP_SLAB, THICK_SLAB, material=end, position=(way * LONG_SLAB / 2, -THICK_SLAB / 2, 0),
                rotation=(0, way * pi / 2, 0)) for way in (-1, 1)),
        camera((-1.5, 4.6, 11.5), target=(-0.10, -0.24, 0.72), fov="12.6deg"),
        panels={**windows, "Over": LightPanel("-50deg", "62deg", 6, 4, 4, "#fff6e8", illuminance=2000, shadows=True),
                "Fill": LightPanel("20deg", "12deg", 6, 5, 2, "#fff5ea", illuminance=900)},
        turn=swing, reach=3.2, floor=-THICK_SLAB, ground="#8d8678", background="#6d675c", width="100%", height="100%")
