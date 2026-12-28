"""The paper: hills that a dry stick catches on, water that settles between them, and what is left on it, read back.

``brush`` lays a stroke and a paper meets it afterwards. Here it is the other way about. The strokes of a dry tool are laid
once on nothing, and how much they cover at a place is taken for how hard the hand pressed there. What the stick then
touches is decided by the paper: a light hand the tops of the hills, a heavy one everything down to the pinholes.
"""

from collections.abc import Callable, Sequence
from functools import lru_cache
from math import ceil

import numpy as np

from sigil import Graphics, Image, Path, render_cpu
from sigil.color import rgba

FINE = 2                                        # pixels of a sheet to a unit
CREAM, TONED, NIGHT = "#f3ecdb", "#c4b89f", "#141518"
TOOTH, SOFT, LAID = 0.25, 0.24, 0.16            # how fine the hills are, how steep, and how far the wires of the mould show


def rolling(side: int, fine: float, seed: int) -> np.ndarray:
    """Chance smoothed down to hills of one size, that meets itself at every edge."""
    field = np.random.default_rng(seed).normal(size=(side, side))
    waves = np.hypot(*np.meshgrid(np.fft.fftfreq(side), np.fft.fftfreq(side)))
    field = np.fft.ifft2(np.fft.fft2(field) * np.exp(-((waves / fine) ** 2))).real
    return field / field.std()


@lru_cache(maxsize=1)
def hills(side: int = 1024) -> np.ndarray:
    """How high the paper stands at every pixel, from 0 to 1, as many places at one height as at any other."""
    wires = np.sin(2 * np.pi * np.arange(side) / (side / 160))[:, None]
    field = rolling(side, TOOTH, 5) + LAID * wires + 0.35 * rolling(side, 0.03, 6)
    order = np.empty(field.size, np.float32)
    order[field.ravel().argsort()] = np.linspace(0, 1, field.size, dtype=np.float32)
    return order.reshape(field.shape)


def baked(draw: Callable[[Graphics], object], width: float, height: float, fine: float = FINE) -> Image:
    """What a drawing leaves on nothing, as a picture."""
    pen = Graphics(width, height)
    draw(pen)
    return render_cpu(pen.finish(), width, height, pixel_ratio=fine, reference=False)


def covered(picture: Image) -> np.ndarray:
    """How much of every pixel something covers, from 0 to 1."""
    return np.frombuffer(picture.rgba8(), np.uint8)[3::4].reshape(picture.height, picture.width).astype(np.float32) / 255


def read_between(found: np.ndarray) -> np.ndarray:
    """A picture of one pixel to a unit made as fine as a sheet, each pixel read off between the four nearest."""
    for axis in (0, 1):
        wide = np.pad(found, [(1, 1) if each == axis else (0, 0) for each in (0, 1)], mode="edge")
        length, parts = found.shape[axis], []
        for part in range(FINE):
            place = (part + 0.5) / FINE + 0.5
            first, share = int(place), place % 1
            parts.append(wide.take(range(first, first + length), axis) * (1 - share) + wide.take(range(first + 1, first + 1 + length), axis) * share)
        found = np.stack(parts, axis + 1).reshape(*found.shape[:axis], length * FINE, *found.shape[axis + 1:])
    return found


def land(height: int, width: int, x: float = 0, y: float = 0) -> np.ndarray:
    """The hills under a sheet whose corner lies so many units along the one paper that every sheet is cut from."""
    side = hills().shape[0]
    return hills()[np.ix_((np.arange(height) + round(y * FINE)) % side, (np.arange(width) + round(x * FINE)) % side)]


# workaround: the paper of a ``Brush`` is a stencil on the finished stroke, and no pressure gets into its hollows.
def touched(pressure: np.ndarray, ground: np.ndarray) -> np.ndarray:
    """What of the paper a dry stick meets: where the hill stands higher than the hand is light."""
    return np.clip((pressure * (1 + SOFT) + ground - 1) / SOFT, 0, 1)


#: What a paper makes of the cover that strokes left at a place, and of how high it stands there.
MEETS = {
    "dry": touched,
    "lifted": touched,                                                              # a kneaded eraser takes from the hills alone
    "wet": lambda cover, ground: np.clip(cover * (1.22 - 0.44 * ground), 0, 1),     # a wash settles in the hollows
    "ink": lambda cover, ground: cover,                                             # and ink minds neither
}


class Sheet:
    """A piece of the paper that keeps what is laid on it, pixel by pixel.

    What is laid belongs to a passage: one going over with one tool in one ink. More may be laid in the passage while it
    is watched, and it comes to what laying all of it at once would.
    """

    def __init__(self, width: int, height: int, ground: str = CREAM, x: float = 0, y: float = 0):
        self.width, self.height = int(width), int(height)
        self.land = land(self.height * FINE, self.width * FINE, x, y)
        # The light comes a little from one side, so the side of a hill that faces it is paler.
        slope = np.roll(self.land, 1, 1) - self.land + np.roll(self.land, 1, 0) - self.land
        self.bare = np.clip(np.array(rgba(ground)[:3], np.float32) + 0.035 * slope[..., None], 0, 1)
        self.pixels, self.drawn = self.bare.copy(), np.full((*self.land.shape, 4), 255, np.uint8)
        self.passage("ink", "black").show(np.s_[:, :])

    def copy(self) -> "Sheet":
        other = object.__new__(Sheet)
        other.__dict__.update(self.__dict__, pixels=self.pixels.copy(), drawn=self.drawn.copy())
        other.passage("ink", "black")
        return other

    def tone(self, region: np.ndarray, ground: str) -> None:
        """Gives some of a sheet that nothing lies on yet another ground."""
        self.bare = self.bare + region[..., None] * (np.array(rgba(ground)[:3], np.float32) - np.array(rgba(CREAM)[:3], np.float32))
        self.pixels[:] = self.bare
        self.passage("ink", "black").show(np.s_[:, :])

    def passage(self, how: str, color: str, strength: float = 0.94, multiply: bool = False, flat: bool = False) -> "Sheet":
        """Begins another going over, on top of what is there. One that is ``flat`` is no darker where it crosses itself, as a felt pen is."""
        self.how, self.strength, self.multiply, self.flat = how, strength, multiply, flat
        self.ink, self.under, self.cover = np.array(rgba(color)[:3], np.float32), self.pixels.copy(), np.zeros_like(self.land)
        return self

    def lay(self, draw: Callable[[Graphics], object], box: tuple[float, float, float, float] | None = None) -> "Sheet":
        """Lays strokes, painted in white, in this passage. ``box`` is where they are, where little of the sheet is meant."""
        x, y, width, height = (0, 0, self.width, self.height) if box is None else box
        left, top = max(int(x), 0), max(int(y), 0)
        right, foot = min(ceil(x + width), self.width), min(ceil(y + height), self.height)
        if right <= left or foot <= top:
            return self

        def moved(pen: Graphics):
            pen.translate(-left, -top)
            draw(pen)

        # A pressure changes slowly, so that of a dry tool is asked once a unit and read off between.
        dry = self.how in ("dry", "lifted")
        laid = covered(baked(moved, right - left, foot - top, 1 if dry else FINE))
        here = np.s_[top * FINE:foot * FINE, left * FINE:right * FINE]
        laid = read_between(laid) if dry else laid
        self.cover[here] = np.maximum(self.cover[here], laid) if self.flat else 1 - (1 - self.cover[here]) * (1 - laid)
        self.show(here)
        return self

    def show(self, here) -> None:
        """Works out again what a part of the sheet looks like."""
        under = self.under[here]
        ink = self.bare[here] if self.how == "lifted" else self.ink * under if self.multiply else self.ink
        share = self.strength * MEETS[self.how](self.cover[here], self.land[here])
        self.pixels[here] = under + share[..., None] * (ink - under)
        self.drawn[here][..., :3] = np.clip(self.pixels[here] * 255 + 0.5, 0, 255)

    def share(self) -> np.ndarray:
        """How much of each pixel this passage hides, from 0 to 1."""
        return self.strength * MEETS[self.how](self.cover, self.land)

    def image(self) -> Image:
        return picture(self.drawn)

    def changed(self) -> np.ndarray:
        """How far each pixel is from the bare paper, from 0 to 1."""
        return np.abs(self.pixels - self.bare).max(-1)


def picture(pixels: np.ndarray) -> Image:
    return Image.from_rgba8(pixels.shape[1], pixels.shape[0], pixels.tobytes())


def uncut(rows: Sequence[Sequence[Sheet]]) -> Image:
    """Sheets that lie beside and under one another as one picture, so that no seam shows between them."""
    return picture(np.concatenate([np.concatenate([sheet.drawn for sheet in row], 1) for row in rows]))


def inside(region: Path, width: int, height: int, fill_rule: str = "evenodd") -> np.ndarray:
    """Which pixels of a sheet a region covers."""
    def whole(pen: Graphics):
        pen.no_stroke()
        pen.fill("black")
        pen.fill_rule(fill_rule)
        pen.path(region)
    return covered(baked(whole, width, height))
