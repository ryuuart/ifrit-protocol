"""What a fill answers, read from its own pixels: when it comes round, how much of it is of each colour, and how far apart two neighbours are."""

from __future__ import annotations

import gc
from collections.abc import Callable, Mapping
from functools import cache

import numpy as np

from sigil import Image, Session, sketch
from sigil.color import rgba
from sigil.elements import box

LIGHT = 0.2126, 0.7152, 0.0722


def taken(make: Callable, width: float, height: float, ratio: float = 2) -> Image:
    """What a function makes, drawn once by a renderer that is then let go. An element is drawn by a sketch and by nothing smaller."""
    @sketch(size=(round(width), round(height)))
    def one():
        return make()

    drawn = Session(one).frame(0).draw("device", pixel_ratio=ratio).image()
    gc.collect()
    return Image.from_rgba8(drawn.width, drawn.height, drawn.rgba8())


def array(picture: Image) -> np.ndarray:
    return np.frombuffer(picture.rgba8(), np.uint8).reshape(picture.height, picture.width, 4)[..., :3] / 255


def pixels(fills: list, width: float, height: float, ratio: float = 2, ground: str = "white") -> list[np.ndarray]:
    """The red, green and blue of some fills, each laid over a ground, from 0 to 1."""
    sheet = taken(lambda: box(*(box(background=fill, width=width, height=height) for fill in fills), background=ground),
                  width, height * len(fills), ratio)
    return np.split(array(sheet), len(fills))


def lightness(found: np.ndarray) -> np.ndarray:
    return found @ LIGHT


def comes_round(levels: np.ndarray, ratio: float = 2) -> float | None:
    """After how many units down its rows a picture is itself again: 0 where they are all alike, None if it never is."""
    shifts = np.arange(4, len(levels) * 3 // 4)
    apart = np.array([np.abs(levels[shift:] - levels[:-shift]).mean() for shift in shifts])
    if apart.max() < 1e-3:
        return 0
    low = [shift for shift, before, here, after in zip(shifts[1:], apart, apart[1:], apart[2:])
           if here < 0.25 * apart.max() and before >= here < after]
    # The last return, shared among all of them, is finer than a pixel.
    return low[-1] / round(low[-1] / low[0]) / ratio if low else None


def again(found: np.ndarray, ratio: float = 2) -> tuple[str, np.ndarray]:
    """How a pattern repeats, in words, and as many whole repeats of it as were read."""
    levels = lightness(found)
    across, down = comes_round(levels.T, ratio), comes_round(levels, ratio)
    rows, columns = (int(side / ratio // length * length * ratio) if length else side for side, length in zip(levels.shape, (down, across)))
    ways = ", ".join(f"{round(length, 1):g} {way}" for length, way in ((across, "across"), (down, "down")) if length)
    return f"Again every {ways}" if ways else "Never comes round", found[:rows, :columns]


def shares(found: np.ndarray, colors: Mapping[str, str]) -> dict[str, float]:
    """How much of a pattern is of each colour: every pixel goes to the one that it is nearest to."""
    apart = np.stack([np.linalg.norm(found - np.array(rgba(color)[:3]), axis=-1) for color in colors.values()])
    return dict(zip(colors, (np.bincount(apart.argmin(0).ravel(), minlength=len(colors)) / apart[0].size).tolist()))


def step_over(found: np.ndarray, column: int) -> tuple[float, float]:
    """How many levels of 255 neighbours are apart over an upright join, and over any other line."""
    apart = np.abs(np.diff(lightness(found), axis=1)).mean(0) * 255
    return float(apart[column - 1]), float(np.median(np.delete(apart, column - 1)))


def written(color) -> str:
    """A colour as three numbers from 0 to 255."""
    return " ".join(f"{round(float(part) * 255):d}" for part in color[:3])


@cache
def mean_of(key: str, make: Callable) -> tuple[float, ...]:
    """The colour that the page gives a fill on the whole. ``key`` is what it is kept by."""
    return tuple(pixels([make()], 60, 60, 1)[0].mean((0, 1)))
