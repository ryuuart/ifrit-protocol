"""A sheet of whole pixels with its two faces and its icons, and the elements that show it."""

import json
from functools import cache
from pathlib import Path

import numpy as np

from sigil import Gradient, io
from sigil.elements import box, image
from sigil.signals import computed

from .amounts import ROUND, colour

INK, DIM, SLATE, GLASS = "#f4f1e8", "#aab4b4", "#5b8488", "#0a0f12"
HAND = json.loads(Path(__file__).with_name("hand.json").read_text(encoding="utf-8"))


@cache
def letters(face, words):
    """Words as rows of pixels that are a letter's or not, one pixel between them."""
    return np.hstack([np.array([[mark == "#" for mark in line + "."] for line in HAND[face][letter].split()]) for letter in words])


TONES = {name: colour(text) for name, text in dict(s="#c6ccd8", l="#eef1f8", w="#ffffff", d="#6d7386", g="#d8a83c", r="#aa3232", o="#e65a1e", y="#fac83c",
         i="#78bef0", p="#5ac85a", c="#78dcdc", b="#3c6ebe", k="#1e1e28", n="#464660", t="#8c5f37", e="#5a3296", v="#965ae6").items()}


class Plate:
    """A sheet of pixels that things are laid on, and an element that shows it.

    ``sigil.text`` sets the outlines of a font file, whose edges fall between pixels; these letters are whole pixels.
    """

    def __init__(self, width, height):
        self.pixels = np.zeros((int(height), int(width), 4))

    def lay(self, rows, columns, color, alpha=1.0):
        under = self.pixels[rows, columns]
        whole = alpha + under[..., 3:] * (1 - alpha)
        self.pixels[rows, columns] = np.concatenate([np.divide(color * alpha + under[..., :3] * under[..., 3:] * (1 - alpha), np.maximum(whole, 1e-6)), whole], -1)
        return self

    def rect(self, x, y, width, height, color, alpha=1.0):
        return self.lay(slice(y, y + height), slice(x, x + width), colour(color), alpha)

    def frame(self, x, y, width, height, color=SLATE, alpha=1.0, notch=1):
        """A hairline whose corners are left out."""
        for one in ((x + notch, y, width - 2 * notch, 1), (x + notch, y + height - 1, width - 2 * notch, 1),
                    (x, y + notch, 1, height - 2 * notch), (x + width - 1, y + notch, 1, height - 2 * notch)):
            self.rect(*one, color, alpha)
        return self

    def mark(self, mask, x, y, color, alpha=1.0):
        rows, columns = np.nonzero(mask)
        there = (rows + y >= 0) & (columns + x >= 0) & (rows + y < self.pixels.shape[0]) & (columns + x < self.pixels.shape[1])
        return self.lay(rows[there] + y, columns[there] + x, colour(color), alpha)

    def write(self, words, x, y, color=INK, face="small", scale=1, edged=False):
        """Words over their own hard shadow, a pixel right and down, or in an edge all round, for what stands over leaves."""
        mask = np.kron(letters(face, words), np.ones((scale, scale), bool))
        for down, right in ROUND if edged else [(1, 1)]:
            self.mark(mask, x + scale * right, y + scale * down, "#000000", 0.85)
        return self.mark(mask, x, y, color)

    def icon(self, name, x, y, scale=1, tone=None, edge=None):
        """An icon, its colours its own or, but for its lights, of one tone, with an edge round it if one is given."""
        signs = np.array([list(line) for line in HAND["icons"][name].split()]).repeat(scale, 0).repeat(scale, 1)
        if edge:
            shape = np.pad(signs != ".", scale)
            for down, right in ROUND:
                self.mark(np.roll(shape, (down * scale, right * scale), (0, 1)), x - scale, y - scale, edge)
        for sign in np.unique(signs[signs != "."]):
            rows, columns = np.nonzero(signs == sign)
            self.lay(rows + y, columns + x, colour(tone) if tone and sign not in "wy" else TONES[sign])
        return self

    def image(self):
        return io.image(self.pixels)

    def element(self, x, y, **said):
        height, width = self.pixels.shape[:2]
        return image(self.image(), position="absolute", left=x, top=y, width=width, height=height, **said)


def written(words, x, y, color=INK, face="small", scale=1, **said):
    mask = letters(face, words)
    return Plate((mask.shape[1] + 1) * scale, (len(mask) + 1) * scale).write(words, 0, 0, color, face, scale).element(x, y, **said)


def centred(words, x, y, color=INK, face="small", scale=1, **said):
    return written(words, round(x - letters(face, words).shape[1] * scale / 2), y, color, face, scale, **said)


def reading(words, x, y, width, color=INK, scale=1, **said):
    """Words that change, in the middle of a room of a stated width."""
    def shown():
        plate, text = Plate(width, 10 * scale), words()
        return (plate.write(text, (width - letters("small", text).shape[1] * scale) // 2, 0, color, scale=scale) if text else plate).image()

    return image(computed(shown), position="absolute", left=x, top=y, width=width, height=10 * scale, **said)


def liquid(color, height):
    """What fills a bar: four flat bands of its colour, lit above."""
    tone = colour(color)
    bands = [(0, 1, tone * 0.55 + 0.45), (1, height // 2, tone * 0.88 + 0.12), (height // 2, height - 2, tone), (height - 2, height, tone * 0.62)]
    stops = [(tuple(band.tolist()), edge / height) for start, end, band in bands for edge in (start, end)]
    return Gradient.linear(0, 0, 0, height, stops)


def level_of(x, y, width, height, background, share, **said):
    """A fill that begins at its left edge and is as long as a share says, in whole pixels."""
    return box(position="absolute", left=x, top=y, width=width, height=height, background=background, transform_origin="0% 50%",
               scale_x=computed(lambda: max(0, round(width * share())) / width), **said)
