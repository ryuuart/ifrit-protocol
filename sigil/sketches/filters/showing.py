"""How a picture is stood on the sheet, and how what is in it is read."""

import gc
from collections.abc import Callable, Sequence

import numpy as np

from sigil import Session, kit, sketch
from sigil.elements import Element, box, canvas, image, text

from filters.street import HEIGHT, WIDTH, Part

GROUND = "#08090c"                              # what is under a light that is shown by itself


def now(value):
    """A value as it is, or what a signal holds."""
    return value() if callable(value) else value


def framed(node, width: float, *over, window: tuple[float, float, float, float] = (0, 0, WIDTH, HEIGHT), size=(WIDTH, HEIGHT), **declared) -> Element:
    """What a window of a picture shows, at any width. The filters run over the whole picture, and are cut after."""
    x, y, across, down = window
    scale = width / across

    def draw(pen):
        pen.scale(scale)
        pen.translate(-x, -y)
        pen.image(now(node), 0, 0, *size)

    return box(canvas(draw, width=width, height=down * scale), *over, width=width, height=down * scale, overflow="hidden",
               **{"background": GROUND, "position": "relative"} | declared)


def piece(node, part: Part, width: float, *over, **declared) -> Element:
    """A part of the picture that was filtered with the room round it, and shown without."""
    room = part.room
    return framed(node, width, *over, window=(room, room, part.width, part.height), size=(part.width + 2 * room, part.height + 2 * room), **declared)


def plate(*content, label=None, code: str | None = None, caption=None) -> Element:
    """What a call made, under its name and over its words, so that pictures side by side start at one height."""
    return kit.figure(*content, code and text(code, classes="code"), label=label, caption=caption)


def cutout(node, size: tuple[float, float], width: float, height: float, *, scale: float = 1, ground=None, under=None) -> Element:
    """Something cut out, in the middle of a field of its own: a colour, or a picture that lies ``under`` it."""
    across, down = size[0] * scale, size[1] * scale

    def draw(pen):
        pen.translate((width - across) / 2, (height - down) / 2)
        pen.scale(scale)
        pen.image(now(node), 0, 0, *size)

    return box(under, canvas(draw, position="absolute", inset=0), width=width, height=height, position="relative", overflow="hidden",
               background=ground or kit.PALETTE.cell)


def read(made: Callable[[], Element] | Sequence, width: int, height: int, at: float | None = None, stylesheet=()) -> np.ndarray:
    """The pixels of an element, or of several filtered pictures of one size, each from 0 to 255: red, green and blue."""
    several = not callable(made)
    count = len(made) if several else 1

    @sketch(size=(width, height * count), fps=60)
    def one():
        return box(*(image(node, width=width, height=height) for node in made), background="#000000") if several else box(made(), stylesheet=list(stylesheet))

    session = Session(one)
    drawn = (session.frame(0) if at is None else session.run_to(at)).draw("device", pixel_ratio=1).image()
    pixels = np.frombuffer(drawn.rgba8(), np.uint8).reshape(drawn.height, drawn.width, 4)[..., :3].astype(int)
    del session
    gc.collect()
    return pixels.reshape(count, height, width, 3) if several else pixels
