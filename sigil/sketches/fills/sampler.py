"""A sampler chart: eight marks of eight stitches a side in one small image, and what may be cut from it."""

from __future__ import annotations

from sigil import Graphics, Image

#: Eight marks, a number to a row of stitches: a rose, a heart, a tree, a cross, a bird, a star, a house and a crown.
MARKS = [
    (0x24, 0x5A, 0xBD, 0x66, 0x66, 0xBD, 0x5A, 0x24), (0x00, 0x66, 0xFF, 0xFF, 0x7E, 0x3C, 0x18, 0x00),
    (0x18, 0x3C, 0x7E, 0x3C, 0x7E, 0xFF, 0x18, 0x18), (0x18, 0x18, 0x3C, 0xFF, 0xFF, 0x3C, 0x18, 0x18),
    (0x30, 0x70, 0xB0, 0x3F, 0x3E, 0x1C, 0x08, 0x18), (0x99, 0x5A, 0x3C, 0xFF, 0xFF, 0x3C, 0x5A, 0x99),
    (0x18, 0x3C, 0x7E, 0xFF, 0x42, 0x5A, 0x5A, 0x7E), (0x00, 0x99, 0xDB, 0xFF, 0xFF, 0x7E, 0x00, 0x7E),
]
INKS = (0xA3, 0x35, 0x2B, 255), (0x22, 0x46, 0x6E, 255)
GROUNDS = (0xF1, 0xE8, 0xD4, 255), (0xE3, 0xD6, 0xB8, 255)
SIZE = 8


def chart() -> Image:
    """The marks side by side, one pixel to a stitch, on a ground of two tones so that each part's edge shows."""
    pixels = bytearray()
    for line in range(SIZE):
        for at, mark in enumerate(MARKS):
            for stitch in range(SIZE):
                pixels.extend((INKS if mark[line] >> (SIZE - 1 - stitch) & 1 else GROUNDS)[at % 2])
    return Image.from_rgba8(SIZE * len(MARKS), SIZE, bytes(pixels))


CHART = chart()


def band(order=(5, 2, 4, 1, 3, 1, 4, 2, 5), side: float = 28):
    """A border worked from the chart: a mark cut by its rectangle, and another beside it."""
    def draw(pen: Graphics):
        left = (pen.width - len(order) * side) / 2
        for place, mark in enumerate(order):
            pen.image(CHART, left + place * side, (pen.height - side) / 2, side, side, source_rect=(mark * SIZE, 0, SIZE, SIZE),
                      image_rendering="pixelated")
    return draw
