"""The screen as the desktop of 1996 drew it: whole pixels, four greys for an edge, and letters that are there or not.

A thing that stands up has light along its top and left and shade along its bottom and right, two pixels of each; one
that is let in has them the other way round. The system's face is eleven pixels tall and every outline is pulled onto
the pixels by the face's own instructions, which is why nothing of it is smooth.
"""

from functools import cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FACE, LIGHT, WHITE, SHADE, BLACK = "#c0c0c0", "#dfdfdf", "#ffffff", "#808080", "#000000"
NAVY, TEAL, RED, YELLOW = "#000080", "#008080", "#ff0000", "#ffff00"
# What a letter in a mark stands for.
TONES = {"#": "#000099", "k": BLACK, "w": WHITE, "s": "#cccccc", "b": "#3366cc", "c": "#99ccff", "r": "#ff3333", "g": "#33cc33",
         "y": YELLOW, "o": "#ffcc33"}
MARKS = {name: rows for name, *rows in map(str.split, Path(__file__).with_name("marks.txt").read_text(encoding="utf-8").split("\n\n"))}


def face(size, *names):
    """The first of these faces that the machine has."""
    for name in names:
        try:
            return ImageFont.truetype(name, size, layout_engine=ImageFont.Layout.BASIC)
        except OSError:
            continue
    return ImageFont.load_default(size)


SYSTEM = face(11, "Microsoft Sans Serif.ttf", "Tahoma.ttf", "Arial.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf")
LITTLE = face(10, "Microsoft Sans Serif.ttf", "Tahoma.ttf", "Arial.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf")
ROMAN = face(13, "Times New Roman.ttf", "LiberationSerif-Regular.ttf", "DejaVuSerif.ttf")
TYPED = face(12, "Courier New.ttf", "LiberationMono-Regular.ttf", "DejaVuSansMono.ttf")
GREAT = face(44, "Times New Roman.ttf", "LiberationSerif-Regular.ttf", "DejaVuSerif.ttf")


@cache
def rgb(color):
    return np.array([*bytes.fromhex(color[1:])], np.uint8)


@cache
def typeset(words, face=SYSTEM):
    """Words as pixels that are a letter's or not, the first column kept for what leans out to the left."""
    wide, (above, below) = length(words, face) + 3, face.getmetrics()
    picture = Image.new("1", (wide + length("   OQ", face) + 3, above + below + 2))
    pen = ImageDraw.Draw(picture)
    pen.fontmode = "1"
    # workaround: the text's row depends on whether a round letter is in it, so one always is, and is cut off again.
    pen.text((1, above + 1), f"{words}   OQ", fill=1, font=face, anchor="ls")
    return np.array(picture)[:, :wide - 1]


def length(words, face=SYSTEM):
    return round(face.getlength(words, "1"))


@cache
def bold(words):
    """The system's bold: each letter struck twice, a pixel apart, and set a pixel wider."""
    across = 0
    out = np.zeros((16, length(words) + 2 * len(words) + 6), bool)
    for letter in words:
        shown = typeset(letter)
        for shift in (0, 1):
            part = out[:shown.shape[0], across + shift:across + shift + shown.shape[1]]
            part |= shown[:part.shape[0], :part.shape[1]]
        across += length(letter) + 1
    return out[:, :across + 2]


class Screen:
    """Rows of pixels and what is drawn on them, counted from their own corner and cut at their own edges."""

    def __init__(self, width, height, color=FACE):
        self.pixels = np.empty((height, width, 3), np.uint8)
        self.pixels[:] = rgb(color)

    def part(self, x, y, width, height):
        part = Screen.__new__(Screen)
        part.pixels = self.pixels[max(0, y):max(0, y + height), max(0, x):max(0, x + width)]
        return part

    @property
    def size(self):
        return self.pixels.shape[1], self.pixels.shape[0]

    def copy(self):
        copy = Screen.__new__(Screen)
        copy.pixels = self.pixels.copy()
        return copy

    def rect(self, x, y, width, height, color):
        self.part(x, y, width, height).pixels[:] = rgb(color)

    def stamp(self, mask, x, y, color):
        """A colour laid where a mask is true."""
        top, left = max(0, -y), max(0, -x)
        mask = mask[top:, left:]
        part = self.part(x + left, y + top, mask.shape[1], mask.shape[0]).pixels
        part[mask[:part.shape[0], :part.shape[1]]] = rgb(color)

    def show(self, pixels, x, y):
        """A picture laid on what is there, but for those of its pixels that are nothing."""
        part = self.part(x, y, pixels.shape[1], pixels.shape[0]).pixels
        pixels = pixels[:part.shape[0], :part.shape[1]]
        part[:] = pixels if pixels.shape[2] == 3 else np.where(pixels[..., 3:] > 0, pixels[..., :3], part)

    def edge(self, x, y, width, height, light, shade):
        self.rect(x, y, width, 1, light), self.rect(x, y, 1, height, light)
        self.rect(x, y + height - 1, width, 1, shade), self.rect(x + width - 1, y, 1, height, shade)

    def raised(self, x, y, width, height, color=FACE):
        self.rect(x, y, width, height, color)
        self.edge(x, y, width, height, WHITE, BLACK)
        self.edge(x + 1, y + 1, width - 2, height - 2, LIGHT, SHADE)

    def sunken(self, x, y, width, height, color=WHITE):
        self.rect(x, y, width, height, color)
        self.edge(x, y, width, height, SHADE, WHITE)
        self.edge(x + 1, y + 1, width - 2, height - 2, BLACK, LIGHT)

    def field(self, x, y, width, height):
        self.edge(x, y, width, height, SHADE, WHITE)

    def ridge(self, y):
        self.rect(2, y, self.size[0] - 4, 1, SHADE), self.rect(2, y + 1, self.size[0] - 4, 1, WHITE)

    def mark(self, name, x, y, is_dim=False):
        """One of the marks; one that cannot be had is its own shade, over a white copy a pixel down and right."""
        signs = np.array([list(row.ljust(max(map(len, MARKS[name])), ".")) for row in MARKS[name]])
        if is_dim:
            for shift, color in ((1, WHITE), (0, SHADE)):
                self.stamp((signs == "#") | (signs == "r"), x + shift, y + shift, color)
            return
        for sign in np.unique(signs[signs != "."]):
            self.stamp(signs == sign, x, y, TONES[sign])

    def write(self, words, x, y, color=BLACK, face=SYSTEM, *, is_dim=False):
        if is_dim:
            self.stamp(typeset(words, face), x, y + 1, WHITE)
        self.stamp(typeset(words, face), x - 1, y, SHADE if is_dim else color)

    def button(self, words, x, y, width, height, is_pressed=False):
        (self.sunken if is_pressed else self.raised)(x, y, width, height, FACE)
        self.write(words, x + (width - length(words)) // 2 + is_pressed, y + (height - 13) // 2 + is_pressed)

    def window(self, title, is_active=False, mark="page"):
        """The frame of a window as large as this, and its caption."""
        width, height = self.size
        self.rect(0, 0, width, height, FACE)
        self.edge(0, 0, width, height, LIGHT, BLACK), self.edge(1, 1, width - 2, height - 2, WHITE, SHADE)
        self.caption(title, is_active, mark)

    def caption(self, title, is_active, mark="page"):
        width = self.size[0]
        self.rect(4, 4, width - 8, 18, NAVY if is_active else SHADE)
        self.mark(mark, 7, 7)
        self.stamp(bold(title), 22, 6, WHITE if is_active else FACE)
        for name, x in (("minimise", width - 54), ("maximise", width - 38), ("close", width - 20)):
            self.raised(x, 6, 16, 14)
            self.mark(name, x + 3, 9)
