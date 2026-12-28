"""What every part of the sheet is shown with."""

from collections.abc import Callable
from functools import cache
from pathlib import Path

import numpy as np

from sigil import Graphics, Image, kit, render, sketch
from sigil.compositor import Drawing
from sigil.elements import Element, box, canvas, image
from sigil.io import to_array
from sigil.video import Video

RED, INK, ASH, HAIR = kit.PALETTE.warm, kit.PALETTE.figure, kit.PALETTE.ash, kit.PALETTE.rule
NIGHT = "#0c0c0b"                               # what a thing that gives off light, or is seen by it, stands on
GOLD = "#ffcf7a"
WIDTH = 1280                                    # of the sheet, between its margins


def still(shown: Drawing | Element, width: float, height: float, *, fine: float = 1, at: float = 0, ground: str | None = None) -> Image:
    """What is shown as the pixels it comes to. A frame of a film has none that a program can ask for, and this is how it gets some."""
    @sketch(size=(round(width), round(height)))
    def alone():
        return box(shown if isinstance(shown, Element) else image(shown, width=width, height=height), width=width, height=height, background=ground)

    return render(alone, time=at, pixel_ratio=fine)



# workaround: a file is read at eight moments at once and no more. Shown at a ninth it has the nearest of the eight there in a window, and in an export it
# reads them all again for every picture, though none of them moves. So where more than eight moments of a film stand, each is taken out of it once.
@cache
def taken(path: Path, moment: float) -> Image:
    """The frame of a film at a moment, as a picture that no longer needs the film."""
    film = Video(path, loop=True)
    return still(film.frame(moment), film.width, film.height)


def settled(drawing: Element, width: float, height: float) -> Element:
    """A drawing of many moments that never changes, drawn once, three pixels to a unit."""
    return image(still(drawing, width, height, fine=3), width=width, height=height, flex_shrink=0)


def numbers(picture: Image) -> np.ndarray:
    """A picture's pixels from 0 to 1, by row, by column and by channel."""
    return np.asarray(to_array(picture), dtype=float)[..., :4] / 255


def light(shown: np.ndarray) -> np.ndarray:
    """The light that the numbers of a screen stand for."""
    return np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4)


def screen(light: np.ndarray) -> np.ndarray:
    """The numbers of a screen that some light is shown by."""
    light = np.clip(light, 0, 1)
    return np.where(light <= 0.0031308, 12.92 * light, 1.055 * light ** (1 / 2.4) - 0.055)


def shown(picture, width: float, height: float, *, ground=NIGHT, fit: str = "cover", marked: bool = False, **declared) -> Element:
    """A picture on the ground it is judged on, with a red edge where it is the one that is spoken of."""
    return image(picture, width=width, height=height, object_fit=fit, background=ground, flex_shrink=0, outline=(2, "solid", RED) if marked else None,
                 outline_offset=1 if marked else None, **declared)


def pen(draw: Callable[[Graphics], None], width: float, height: float, background: str | None = None, **declared) -> Element:
    """A drawing in a room of its own, which cuts it at its edges.

    A canvas is not cut by its own ``overflow``, so a box round it is. The ground is the canvas's: what is added as light inside a box that cuts meets
    only what is in the box, and not what the box stands on.
    """
    return box(canvas(draw, width=width, height=height, background=background), width=width, height=height, flex_shrink=0, overflow="hidden", **declared)


def words(graphics: Graphics, size: float = 11, color: str = ASH, weight: int = 400) -> None:
    """Sets a pen to write small words in."""
    graphics.no_stroke()
    graphics.fill(color)
    graphics.text_style(kit.SANS, size, font_weight=weight)
