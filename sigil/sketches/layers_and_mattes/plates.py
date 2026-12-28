"""What was shot to be cut: a chart, embers on black, a leaf drawn on nothing, and a spray before a blue wall and before a green one."""

from functools import cache

from sigil import Gradient, Graphics, Image, Path
from sigil.compositor import layer, solid, stack

from .form import FINE, over, shown
from .look import still
from .shot import BLUE, HEIGHT, MOMENT, WIDTH, berry, cut, growth, pen, shine, sparks

SIZE = 440, 330
GREEN = "#3aa957"
FROM = 446, 0                                   # which part of the frame the spray was shot in
FIRE = 594, 22                                  # and the embers


@cache
def card() -> Image:
    """The left half is opaque and goes from white to black. The right half is white all down, and goes clear."""
    drawing, (width, height) = pen(*SIZE), SIZE
    drawing.fill(Gradient.linear(0, 0, 0, height, [("white", 0), ("black", 1)]))
    drawing.rect(0, 0, width / 2, height)
    drawing.fill(Gradient.linear(0, 0, 0, height, [("white", 0), ((1, 1, 1, 0), 1)]))
    drawing.rect(width / 2, 0, width / 2, height)
    return still(drawing, *SIZE)


@cache
def embers() -> Image:
    """The berry and its sparks on black: the black is as opaque as the fire."""
    return cut(still(stack(solid("black"), layer(shine(), opacity=0.8), berry(), layer(sparks(MOMENT), blend_mode="plus-lighter")), WIDTH, HEIGHT), *FIRE, *SIZE)


@cache
def leaf_on_nothing() -> Image:
    return cut(shown(growth()["lit"]), *FROM, *SIZE)


@cache
def sprig() -> Image:
    """The two leaves by the lantern, the stem they are on, and the thin stalk that the lantern will hang by."""
    things = growth()
    return still(stack(shown(over([things["stem"], things["back"], things["lit"]]))), WIDTH, HEIGHT, fine=FINE)


@cache
def shot_before(wall: str, held: bool = True) -> Image:
    """The spray before a wall that ends within the frame, held by a clamp on a stand, or the same with no spray in the clamp."""
    drawing, (width, height) = pen(*SIZE), SIZE
    drawing.fill("#1d1c1b")
    drawing.rect(0, 0, width, height)
    drawing.fill(wall)
    drawing.polygon([(8, 0), (404, 0), (398, height), (2, height)])
    if held:
        drawing.image(sprig(), -FROM[0], -FROM[1], WIDTH, HEIGHT)
    # The stand is in the dark past the wall, and its arm comes in to the stem.
    drawing.fill(Gradient.linear(417, 0, 425, 0, [("#77736c", 0), ("#34322f", 1)]))
    drawing.rect(417, 8, 8, height)
    drawing.fill("#8d887f")
    drawing.rect(398, 28, 27, 5)
    drawing.fill("#b9b3a8")
    drawing.rect(394, 20, 9, 24, 2)
    drawing.fill("#4b4844")
    drawing.circle(421, 30.5, 7)
    return still(drawing, *SIZE)


def shot_on_blue() -> Image:
    return shot_before(BLUE)


def bare_wall() -> Image:
    return shot_before(BLUE, held=False)


def shot_on_green() -> Image:
    return shot_before(GREEN)


# A line drawn by hand round what is wanted, well clear of it.
LOOSE = Path.from_svg("M 12 -6 L 391 -6 L 392 66 L 398 122 L 366 130 L 350 62 L 292 66 L 300 226 L 262 320 L 168 306 L 48 226 L 14 130 Z")


@cache
def garbage() -> Graphics:
    drawing = pen(*SIZE)
    drawing.path(LOOSE)
    return drawing
