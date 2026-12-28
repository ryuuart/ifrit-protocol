"""What every part of the sheet is shown with: a composition as a picture that is done, and the ground a thing is judged on."""

from sigil import Image, kit, render, sketch
from sigil.compositor import Drawing
from sigil.elements import Element, box, image
from sigil.fills import checker

RED, INK = kit.PALETTE.warm, kit.PALETTE.figure
CHECKER = checker("#dcd8cc", "#faf8f3", size=7)     # shows through wherever nothing covers it


def still(drawing: Drawing | Element, width: float, height: float, *, fine: float = 1, at: float = 0) -> Image:
    """A drawing as the pixels it comes to, so many to a unit, on nothing.

    A drawing is made anew at whatever size it is shown at, and has no pixels to show or to count. A picture has.
    """
    @sketch(size=(round(width), round(height)))
    def alone():
        return box(drawing if isinstance(drawing, Element) else image(drawing, width=width, height=height))

    return render(alone, time=at, pixel_ratio=fine)


def pixel(picture: Image, x: int, y: int) -> tuple[int, int, int, int]:
    """One pixel of a picture: red, green, blue and coverage, each of 255."""
    first = 4 * (y * picture.width + x)
    return tuple(picture.rgba8()[first:first + 4])


def reduced(drawing: Drawing, width: float, size: tuple[float, float], ground=CHECKER, **declared) -> Element:
    """A composition made at one size and shown at a smaller width.

    A graphics in a composition keeps its own units whatever the size it is shown at, so to ask for a smaller one would cut it.
    """
    share = width / size[0]
    return box(image(drawing, width=size[0], height=size[1], scale=share, transform_origin="0 0", flex_shrink=0), width=width, height=int(size[1] * share),
               background=ground, flex_shrink=0, **{"overflow": "hidden", **declared})


def shown(drawing: Drawing, width: float, height: float, ground=CHECKER, **declared) -> Element:
    """A picture on the ground it is judged on."""
    return box(image(drawing, width=width, height=height), width=width, height=height, background=ground, flex_shrink=0,
               **{"overflow": "hidden", **declared})
