"""A picture as the file it travelled in, and how much of it a reader can show when so many bytes of the file are in.

A GIF has a table of at most 256 colours and a number of a colour for every pixel. One of the numbers may stand for
nothing, so a pixel is there or it is not, and the edge of a planet is steps. The numbers are packed by LZW: a code
stands for a run of pixels that came before, so a flat sky is a few bytes and a grain costs dear, and the rows do not
arrive evenly. An interlaced file has its rows in four passes, every eighth, those half way between, and so on, and the
browser pulls each row down over those that are not there yet.
"""

import io
from dataclasses import dataclass

import numpy as np
from PIL import Image

PASSES = [(0, 8, 8), (4, 8, 4), (2, 4, 2), (1, 2, 1)]       # the first row, from one to the next, and how many each covers

# The eight by eight order that a screen of 256 colours scatters its rounding by.
ORDER = np.array([[0]])
for _ in range(3):
    ORDER = np.block([[4 * ORDER, 4 * ORDER + 2], [4 * ORDER + 3, 4 * ORDER + 1]])


@dataclass
class Gif:
    data: bytes
    table: np.ndarray           # its colours, a row to each
    numbers: np.ndarray         # of a colour for each pixel; the last of the table is nothing at all
    rows: list                  # in the order they come, each with how many it covers till better is known
    arrived: np.ndarray         # how many pixels are out, for every count of bytes of the file
    codes: int                  # how many LZW codes the pixels are packed in

    @property
    def pixels(self):
        """Red, green, blue and whether it is there, for each pixel of the whole picture."""
        there = self.numbers < len(self.table) - 1
        return np.dstack([self.table[self.numbers], 255 * there]).astype(np.uint8)

    def rows_at(self, share):
        """How many rows are out when so much of the file is in."""
        return int(self.arrived[int(share * (len(self.arrived) - 1))]) // self.numbers.shape[1]

    def bytes_at(self, rows):
        """How much of the file is in when so many rows are out."""
        return int(np.searchsorted(self.arrived, rows * self.numbers.shape[1]))

    def shown(self, rows, pixels):
        """The picture with so many of its rows out, each pulled down over those still to come."""
        source = np.full(len(self.numbers), -1)
        for row, covers in self.rows[:rows]:
            source[row:row + covers] = row
        pixels = pixels[source]
        pixels[source < 0] = 0
        return pixels


def saved(pixels, interlaced, most=64):
    """A drawing saved as a GIF of at most so many colours, matted on black: a pixel half covered is there, whole."""
    alpha = pixels[..., 3:].astype(float) / 255
    matted = Image.fromarray((pixels[..., :3] * alpha).round().astype(np.uint8))
    reduced = matted.quantize(most - 1, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    numbers = np.array(reduced)
    count = numbers.max() + 1
    table = np.array(reduced.getpalette()[:3 * count]).reshape(-1, 3)
    on_cube = np.rint(table / 51) * 51              # a colour that is all but one of the screen's is made it, and is never scattered
    table = np.where(abs(table - on_cube).max(1, keepdims=True) <= 14, on_cube, table).astype(int)
    numbers[alpha[..., 0] < 0.5] = count
    table = np.vstack([table, [0, 0, 0]])

    height, width = numbers.shape
    indexed = Image.frombytes("P", (width, height), numbers.tobytes())
    indexed.putpalette(table.astype(np.uint8).tobytes())
    file = io.BytesIO()
    indexed.save(file, "GIF", transparency=int(count), interlace=int(interlaced), optimize=False)
    rows = [(row, covers) for first, step, covers in PASSES for row in range(first, height, step)] if interlaced else \
        [(row, 1) for row in range(height)]
    return Gif(file.getvalue(), table, numbers.astype(int), rows, *unpacked(file.getvalue()))


def unpacked(data):
    """How many pixels are out after each byte of a GIF, and in how many codes: its LZW read for the lengths of the runs."""
    at = 13 + (3 << (data[10] & 7) + 1 if data[10] & 0x80 else 0)
    while data[at] == 0x21:                     # an extension: its label, then blocks until an empty one
        at += 2
        while data[at]:
            at += data[at] + 1
        at += 1
    at += 10 + (3 << (data[at + 9] & 7) + 1 if data[at + 9] & 0x80 else 0)
    bits, at = data[at], at + 1
    clear, arrived, out, codes = 1 << bits, np.zeros(len(data) + 1, int), 0, 0
    runs, wide, before = [1] * clear + [0, 0], bits + 1, 0
    held, has, left = 0, 0, 0
    for index in range(at, len(data)):
        if not left:
            left = data[index]                  # how long the next block is
            arrived[index + 1:] = out
            continue
        held, has, left = held | data[index] << has, has + 8, left - 1
        while has >= wide:
            code, held, has = held & (1 << wide) - 1, held >> wide, has - wide
            codes += 1
            if code == clear:
                runs, wide, before = [1] * clear + [0, 0], bits + 1, 0
            elif code != clear + 1:
                if before and len(runs) < 4096:
                    runs.append(before + 1)     # what came before, and the first pixel of this
                before = runs[code]
                out += before
                if len(runs) == 1 << wide and wide < 12:
                    wide += 1
        arrived[index + 1:] = out
    return arrived, codes


def on_screen(colors, dithered=True, x=0, y=0):
    """Colours as a screen of 256 has them: each of the three on one of six levels, the rounding scattered over the
    pixels where that is asked for."""
    height, width = colors.shape[:2]
    down, across = np.ogrid[y:y + height, x:x + width]
    lift = (ORDER[down % 8, across % 8][..., None] + 0.5) / 64 if dithered else 0.5
    return (np.floor(colors / 51 + lift) * 51).clip(0, 255).astype(np.uint8)
