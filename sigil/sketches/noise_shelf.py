"""Five ways to scramble a whole number, one field each, and the fold a cache key is made by.

Each mixer turns a number into another that looks owed to nothing, and
gives the same one for the same input every time. Four are handed how far
along the field a sample is, and the fifth where it stands, by its cell of
a lattice, so neighbouring samples share a value. The last well is no
field: it is what a key comes to when words and text are folded into it.
Nothing moves.

EDIT THESE FIRST
  SEED  — the seed every field is drawn from.
  BLOCK — how many units one sample is drawn at.
  CELLS — the lattice's cell, in samples.
"""

import numpy

from sigil import Image, kit, sketch
from sigil.color import rgba
from sigil.elements import Tree, image, row, rule, text

SEED = 20260903
BLOCK = 4
CELLS = 6

WIDTH, HEIGHT = 240, 208
DOWN, ACROSS = numpy.indices((HEIGHT // BLOCK, WIDTH // BLOCK), "uint32")
INDEX = DOWN * (WIDTH // BLOCK) + ACROSS

GAMMA = 0x9E3779B97F4A7C15
OFFSET, PRIME, WORD = 1469598103934665603, 1099511628211, 2**64 - 1

SHEET = [
    kit.PLAIN_SHEET,
    rule(":root", family="system-ui"),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4),
    rule(".content", gap=30),
    rule(".note", margin_top=3),
    rule(".well", height=HEIGHT),
]


# The mixers. An array of unsigned words wraps round at its width, which is the arithmetic each is stated in.


def mix64(word):
    word = (word ^ (word >> 30)) * 0xBF58476D1CE4E5B9
    word = (word ^ (word >> 27)) * 0x94D049BB133111EB
    return word ^ (word >> 31)


def unit(word):
    """The top 24 bits of a 32-bit word, as a number from 0 up to 1."""
    return (word >> 8) / 2**24


def counter(index):
    """From -1 up to 1, so half of the samples are below black."""
    word = mix64((SEED << 32 | (index * 0x9E3779B9).astype("uint64")) + GAMMA)
    return (word & 0xFFFFFF) / 2**23 - 1


def stream(index):
    return unit(mix64(SEED + index.astype("uint64") + GAMMA) >> 32)


def pcg(index):
    word = (SEED + index) * 747796405 + 2891336453
    word = ((word >> ((word >> 28) + 4)) ^ word) * 277803737
    return ((word >> 22 ^ word) & 0xFFFFFF) / 2**24


def xorshift(index):
    state = SEED + index * 7
    for _ in range(2):
        state = state ^ state << 13
        state = state ^ state >> 17
        state = state ^ state << 5
    return unit(state)


def lattice(x, y):
    word = SEED + x * 374761393 + y * 668265263
    word = (word ^ word >> 13) * 1274126177
    return unit(word ^ word >> 16)


# The folds. A key is one 64-bit word, and what is folded into it is bytes or another word.


def fnv1a(key, data):
    for byte in data:
        key = (key ^ byte) * PRIME & WORD
    return key


def combine(key, value):
    return key ^ ((value ^ value >> 32) + 0x9E3779B9 + (key << 6) + (key >> 2) & WORD)


SEVEN = (7).to_bytes(8, "little")
STAMP = fnv1a(OFFSET, b"stamp")
KEYS = {
    "fnv1a(offset, 7)": fnv1a(OFFSET, SEVEN),
    'fnv1a(offset, "stamp")': STAMP,
    "fnv1a(previous, 7)": fnv1a(STAMP, SEVEN),
    "combine(0, 7)": combine(0, 7),
}


def field(values, label, code, caption):
    """A sample a value, each a square of the figure colour as bright as the value is."""
    rows, columns = values.shape
    pixels = numpy.rint(values.clip(0, 1)[..., None] * rgba(kit.PALETTE.figure) * 255).astype("uint8")
    pixels[..., 3] = 255
    shown = image(Image.from_rgba8(columns, rows, pixels.tobytes()), width=WIDTH, height=HEIGHT,
                  image_rendering="pixelated")
    return kit.figure(kit.well(shown), label=label, code=code, caption=caption)


@sketch(size=(1100, 880), capture_at=0.05, tags=("Patterns/Noise",))
class NoiseShelf:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET)
        self.sheet = kit.stage(
            kit.section("COUNTER AND STATE", kit.comparison(
                field(counter(INDEX), "HASH / COUNTER", "noise::hash(seed, i)",
                      "A 64-bit avalanche reduced to a unit float."),
                field(stream(INDEX), "MIX64 / STREAM", "Mix64Stream(seed).unit()",
                      "A stream state initialized from each sample index."),
                field(pcg(INDEX), "PCG / WORD", "noise::pcgUnit(x)",
                      "A PCG word, shared by CPU and device operators."),
                field(xorshift(INDEX), "XORSHIFT / STATE", "xorshiftUnitNext(state)",
                      "Two state advances per sample."),
            ), note="Same seed · four pixels per sample · equal windows"),
            row(
                kit.section("A POSITION INSTEAD", field(
                    lattice(ACROSS // CELLS, DOWN // CELLS), "LATTICE / POSITION", "lattice(seed, x, y, 0)",
                    "One draw per lattice cell; neighbouring samples share a value."), width=WIDTH),
                kit.section("A KEY IS A DIFFERENT OUTPUT", kit.well(
                    [row(text(call, width=280), text(f"{key:016x}"), gap=28) for call, key in KEYS.items()],
                    padding=(22, 24), gap=16, ink=kit.PALETTE.figure, size=11, letter_spacing=0.5,
                ), note="The fold addresses a cache; it is read as a word, rather than plotted as a field.", width=760),
                gap=20, align_items="start",
            ),
            title="Random fields and stable addresses",
            subtitle="Separate the kind of input from the kind of result",
            footer="The constants define reproducible output. They are part of the algorithm, rather than visual "
                   "tuning controls.",
            ruled=True,
        )

    def draw(self):
        self.tree.render(self.sheet)
        return self.tree
