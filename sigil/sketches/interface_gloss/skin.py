"""What a skinner had: a handful of pictures of fixed sizes, a few colours, and tools that lay whole pixels.

A picture here is an array of the numbers of colours in one short list, so no
pixel can be a mix of two. What looks like a tone between is one of the list,
chosen for the ground it lies on, or a dither: whole pixels of two colours in
the order of a small square of thresholds, which the eye mixes.

No picture may be see-through. A round key is therefore a round key and the
square of body it stands on, and ``Book.ground`` paints that square into every
piece before the piece is painted: it copies out of the window what the piece
will cover. A skin asks for its pieces by name, and does not say where one
lands.
"""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import cached_property

import numpy as np

from sigil import io

from interface_gloss import skeleton
from interface_gloss.letters import SIGNS, spelled
from interface_gloss.skeleton import CELLS, CUTS, DIGIT, FILES, FRAME, HANDLE, THUMBS, Cut

MOST = 32                                       # the colours a skin may have over all its pictures
ORDER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32      # the thresholds of the dither


class Cel:
    """Rows of pixels to paint on, or a part of them. A colour is the name it has in the skin's list."""

    def __init__(self, pixels: np.ndarray, numbers: dict):
        self.pixels, self.numbers = pixels, numbers

    @property
    def width(self) -> int:
        return self.pixels.shape[1]

    @property
    def height(self) -> int:
        return self.pixels.shape[0]

    def part(self, x: int, y: int, width: int, height: int) -> "Cel":
        return Cel(self.pixels[y:y + height, x:x + width], self.numbers)

    def rect(self, x: int, y: int, width: int, height: int, color: str):
        self.pixels[max(y, 0):max(y + height, 0), max(x, 0):max(x + width, 0)] = self.numbers[color]

    def fill(self, color: str):
        self.pixels[:] = self.numbers[color]

    def rows(self, *colors: str, first: int = 0):
        """One colour to a row, from the ``first`` down."""
        for row, color in enumerate(colors, first):
            self.rect(0, row, self.width, 1, color)

    def stamp(self, mask: np.ndarray, x: int, y: int, color: str):
        """A colour where a mask is true. What reaches past an edge is cut off there."""
        top, left = max(-y, 0), max(-x, 0)
        under = self.pixels[y + top:, x + left:]
        there = mask[top:top + under.shape[0], left:left + under.shape[1]]
        under[:there.shape[0], :there.shape[1]][there] = self.numbers[color]

    def tones(self, level, *colors: str, where=None):
        """How bright each pixel is, from 0 for the first colour to 1 for the last, dithered between the two that it falls between."""
        level = np.clip(np.broadcast_to(level, self.pixels.shape), 0, 1) * (len(colors) - 1)
        order = np.tile(ORDER, (self.height // 4 + 1, self.width // 4 + 1))[:self.height, :self.width]
        chosen = np.array([self.numbers[color] for color in colors], np.uint8)[np.minimum((level + order).astype(int), len(colors) - 1)]
        self.pixels[:] = chosen if where is None else np.where(where, chosen, self.pixels)

    def edge(self, head: str, foot: str, left: str = "", right: str = ""):
        """One pixel all round: the two sides are as the head and the foot are, where they are not said."""
        self.rect(0, 0, 1, self.height, left or head)
        self.rect(self.width - 1, 0, 1, self.height, right or foot)
        self.rect(0, 0, self.width, 1, head)
        self.rect(0, self.height - 1, self.width, 1, foot)

    def write(self, words: str, letters: dict, x: int, y: int, color: str, apart: int = 1):
        self.stamp(spelled(words, letters, apart), x, y, color)

    def sign(self, name: str, color: str, dx: int = 0, dy: int = 0):
        """A sign in the middle of the piece."""
        mask = SIGNS[name]
        self.stamp(mask, (self.width - mask.shape[1]) // 2 + dx, (self.height - mask.shape[0]) // 2 + dy, color)

    def turned(self, change: dict):
        """Each colour that is named becomes another."""
        table = np.arange(256, dtype=np.uint8)
        for color, other in change.items():
            table[self.numbers[color]] = self.numbers[other]
        self.pixels[:] = table[self.pixels]


def rounded(width: int, height: int, radius: float) -> np.ndarray:
    """How many pixels in from the edge of a box with round corners the middle of each of its pixels is."""
    x, y = np.abs(np.arange(width) + 0.5 - width / 2), np.abs(np.arange(height) + 0.5 - height / 2)[:, None]
    past_x, past_y = x - width / 2 + radius, y - height / 2 + radius
    return radius - np.hypot(np.maximum(past_x, 0), np.maximum(past_y, 0)) - np.minimum(np.maximum(past_x, past_y), 0)


class Book:
    """The pictures of one skin while they are painted."""

    def __init__(self, colors: dict[str, str]):
        self.colors = colors
        self.numbers = {name: number for number, name in enumerate(colors)}
        self.sheets = {name: Cel(np.zeros((height, width), np.uint8), self.numbers) for name, (width, height) in FILES.items()}
        self.main = self.sheets["main"]

    def ground(self):
        """Paints under every piece what it will cover in the window, as each form of it has to have it."""
        for name, cut in CUTS.items():
            for form in range(len(cut.forms)):
                self.piece(name, form).pixels[:] = self.place(name).pixels

    def place(self, name: str) -> Cel:
        """The part of the window that a piece will cover."""
        cut = CUTS[name]
        return self.main.part(*cut.lands, cut.width, cut.height)

    def piece(self, name: str, form: int = 0) -> Cel:
        return self.form(CUTS[name], form)

    def form(self, cut: Cut, form: int = 0) -> Cel:
        return self.sheets[cut.file].part(*cut.forms[form], cut.width, cut.height)

    def forms(self, name: str) -> Iterator[tuple[int, Cel]]:
        return ((form, self.piece(name, form)) for form in range(len(CUTS[name].forms)))

    @contextmanager
    def spread(self, names: tuple, form: int = 0) -> Iterator[Cel]:
        """The pieces that lie side by side in the window as one, to paint across them. They are cut apart again afterwards."""
        cuts = [CUTS[name] for name in names]
        left, top = min(cut.lands[0] for cut in cuts), min(cut.lands[1] for cut in cuts)
        right, foot = max(cut.lands[0] + cut.width for cut in cuts), max(cut.lands[1] + cut.height for cut in cuts)
        whole = Cel(self.main.pixels[top:foot, left:right].copy(), self.numbers)
        yield whole
        for name, cut in zip(names, cuts):
            self.piece(name, form).pixels[:] = whole.part(cut.lands[0] - left, cut.lands[1] - top, cut.width, cut.height).pixels

    def across(self, names: tuple, name: str) -> tuple[int, int]:
        """Where a piece begins along such a spread, and how wide it is."""
        return CUTS[name].lands[0] - min(CUTS[each].lands[0] for each in names), CUTS[name].width

    def letters(self, letters: dict, ink: str, ground: str, down: int = 0):
        """Every letter in its cell. A cell cannot know what it will lie on, so all have the ground of the well."""
        sheet = self.sheets["text"]
        sheet.fill(ground)
        for letter, (x, y) in CELLS.items():
            if letter in letters:
                sheet.part(x, y, 5, 6).stamp(letters[letter], 0, down, ink)

    def digits(self, paint: Callable):
        """Every digit in its cell: ``paint`` is given the cell and the digit."""
        for digit in range(10):
            paint(self.sheets["numbers"].part(DIGIT[0] * digit, 0, *DIGIT), digit)

    def finished(self, name: str, made_of: str, view: list[str], listed: tuple, face: tuple, region: np.ndarray | None = None) -> "Skin":
        """The skin, once it is painted. ``view`` is the 24 colours of the bars, ``listed`` the four of the list, and ``region`` what is not cut away."""
        for file, size in FILES.items():
            sheet = self.sheets[file]
            if file in ("volume", "balance"):
                size = size[0], sheet.height
            assert (sheet.width, sheet.height) == size, f"{name}: {file} is {sheet.width} by {sheet.height}, and has to be {size[0]} by {size[1]}"
        assert len(view) == 24, f"{name}: the bars have {len(view)} colours, and have to have 24"
        skin = Skin(name, made_of, {file: sheet.pixels for file, sheet in self.sheets.items()}, np.array([rgb(color) for color in self.colors.values()], np.uint8),
                    np.array([rgb(self.colors.get(color, color)) for color in view], np.uint8), tuple(self.colors.get(color, color) for color in listed), face, region)
        assert skin.colors <= MOST, f"{name}: {skin.colors} colours, and at most {MOST} may be had"
        return skin


def rgb(color: str) -> tuple[int, ...]:
    return tuple(bytes.fromhex(color[1:]))


class Skin:
    """A skin as the program has it: the pictures, the two lists of colours, a face for the list, and what is cut away."""

    def __init__(self, name, made_of, sheets, palette, view, listed, face, region):
        self.name, self.made_of, self.sheets, self.palette = name, made_of, sheets, palette
        self.view, self.listed, self.face, self.region = view, listed, face, region

    @cached_property
    def colors(self) -> int:
        """How many colours the pictures have, all together."""
        return len(np.unique(np.concatenate([self.palette[np.unique(sheet)] for sheet in self.sheets.values()]), axis=0))

    def there(self, x: int, y: int) -> bool:
        """Whether a pixel of the window is in it, or was cut away."""
        return 0 <= x < skeleton.WIDTH and 0 <= y < skeleton.HEIGHT and (self.region is None or bool(self.region[y, x]))

    @cached_property
    def rectangles(self) -> int:
        """How many rectangles the region comes to: runs of pixels along a row, those that are alike in the rows under them taken as one."""
        if self.region is None:
            return 1
        there = np.pad(self.region, 1).astype(np.int8)
        before, count = set(), 0
        for row in there[1:]:
            steps = np.flatnonzero(np.diff(row))
            runs = set(zip(steps[::2], steps[1::2]))
            count += len(runs - before)
            before = runs
        return count

    @cached_property
    def pictures(self) -> dict:
        """The sheets for a pen. What the region cuts away is cut out of each piece already, by where the piece lands: whole pixels, there or not."""
        made = {}
        for file, sheet in self.sheets.items():
            there = np.ones(sheet.shape, np.uint8)
            if self.region is not None:
                if file == "main":
                    there[:] = self.region
                for cut in CUTS.values():
                    x, y = cut.lands
                    for left, top in cut.forms if cut.file == file else ():
                        there[top:top + cut.height, left:left + cut.width] = self.region[y:y + cut.height, x:x + cut.width]
            made[file] = io.image(np.dstack([self.palette[sheet] * there[..., None], 255 * there]))
        return made


def frame(book: Book, paint: Callable):
    """The list's frame. ``paint`` is given a whole window of the list, lit or not, and it is cut from that into corners and tiles.

    A tile meets itself, over and over, so what is painted where the tiles are
    taken from has to be alike at both of its ends.
    """
    for form in 0, 1:
        whole = Cel(np.zeros((skeleton.LIST_HEIGHT, skeleton.WIDTH), np.uint8), book.numbers)
        paint(whole, form == 0)
        for cut in FRAME.values():
            if form < len(cut.forms):
                book.form(cut, form).pixels[:] = whole.part(*cut.lands, cut.width, cut.height).pixels


def handles(book: Book, paint: Callable):
    for form in 0, 1:
        paint(book.form(HANDLE, form), form == 1)


def thumbs(book: Book, name: str, paint: Callable):
    for form in 0, 1:
        paint(book.form(THUMBS[name], form), form == 1)
