"""Cuts the hand of the astrolabe and of its book, the fonts beside this file.

A broad nib held at one angle writes textura: a letter is a few straight
moves of the pen, and its ink is what the edge of the nib sweeps. So a
letter here is the moves alone, in widths of the nib: across from its first
upright, and down from the head of the small letters, whose feet stand at 5.
Capitals are Lombardic, a bow beside a hairline, and the numerals are of the
fourteenth century, 4 a ribbon crossed at its foot, 5 a y and 7 a tent.

It writes three weights, a graver's, a pen's, and that of a point of lead,
which has no breadth to speak of. Needs fonttools; from `sigil/`:

    python sketches/chaucer_astrolabe/cut_hand.py
"""

from math import cos, radians, sin
from pathlib import Path as File

import numpy as np
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

from sigil import Path, paths

UNIT = 100                                          # a nib-width in the units of the font, ten of them to the em
SLANT = radians(-42)
WEIGHTS = {"hand.ttf": (400, 1.0), "hand-pen.ttf": (700, 1.2), "hand-lead.ttf": (300, 0.42)}


def lozenge(x, y, size=1.0):
    return [(x - 0.34 * size, y - 0.37 * size), (x + 0.34 * size, y + 0.37 * size)]


def upright(x, top=0.5, foot=4.5):
    """A minim: a lozenge, a straight stem, a lozenge."""
    return [lozenge(x, top), [(x, top), (x, foot)], lozenge(x, foot)]


def tall(x, foot=4.5):
    return [[(x - 0.55, -2.0), (x, -2.55), (x, foot)], lozenge(x, foot)]


def bend(*points):
    """A move that curves through its points."""
    points = np.array(points, float)
    held = np.concatenate([2 * points[:1] - points[1:2], points, 2 * points[-1:] - points[-2:-1]])
    along = np.linspace(0, 1, 7)[:, None]
    run = [0.5 * (2 * b + (c - a) * along + (2 * a - 5 * b + 4 * c - d) * along**2 + (3 * b - a - 3 * c + d) * along**3)
           for a, b, c, d in zip(held, held[1:], held[2:], held[3:])]
    return [tuple(point) for point in np.concatenate(run)]


BOWL = [(0, 1.2), (0.95, 0.35), (1.8, 1.15), (1.8, 3.85), (0.9, 4.7), (0, 3.9)]
RING = [(0.9, 0.35), (0, 1.15), (0, 3.85), (0.9, 4.7), (1.8, 3.85), (1.8, 1.15), (0.9, 0.35)]
ARCH = [(0.15, 1.15), (1.05, 0.3)]
CURL = [(1.55, 0.95), (0.95, 0.35), (0, 1.15), (0, 3.85), (0.85, 4.7), (1.6, 4.0)]
NINE = [(1.75, 1.9), (0.9, 2.7), (0, 1.9), (0, 0.4), (0.9, -0.4), (1.75, 0.4), (1.75, 2.8), (0.4, 5.6)]
TICK = [(0.05, -1.15), (0.5, -1.7)]
BOW = bend((3.3, -1.0), (2.1, -2.0), (0.6, -1.0), (0, 1.4), (0.6, 3.8), (2.2, 4.7), (3.4, 3.7))


class Hair(list):
    """A move made on the corner of the nib, which leaves a hairline whichever way it goes."""


HAIR = Hair([(1.35, -1.7), (1.35, 4.4)])


def moved(strokes, x=0.0, y=0.0, size=1.0, wide=1.0):
    return [type(stroke)((x + size * wide * a, y + size * b) for a, b in stroke) for stroke in strokes]


def minims(count):
    strokes = []
    for index in range(count):
        strokes += upright(1.8 * index)
        if index:
            strokes += moved([ARCH], 1.8 * (index - 1))
    return strokes


SMALL = {                                           # how far it is to the next letter, and the moves
    "a": (3.65, [[(0.15, 1.05), (0.95, 0.35), (1.8, 1.15), (1.8, 4.5)], lozenge(1.85, 4.5),
                 [(1.7, 2.1), (0, 2.9), (0, 3.9), (0.8, 4.7), (1.75, 3.8)]]),
    "b": (3.6, [[(-0.55, -2.0), (0, -2.55), (0, 3.9), (0.9, 4.7), (1.8, 3.85), (1.8, 1.15), (0.95, 0.35), (0, 1.2)]]),
    "c": (3.1, [CURL]),
    "d": (3.6, [[(-0.35, -1.9), (0.3, -1.5), (1.8, 1.15), (1.8, 3.85), (0.9, 4.7), (0, 3.85), (0, 1.15), (0.85, 0.4)]]),
    "e": (3.15, [[(1.55, 4.0), (0.85, 4.7), (0, 3.85), (0, 1.15), (0.9, 0.35), (1.65, 1.1), (0.1, 2.75)]]),
    "f": (2.7, [[(0, -1.4), (0, 4.9)], [(0, -1.4), (0.65, -2.4), (1.4, -1.7)], [(-0.75, 0.6), (1.25, 0.6)]]),
    "g": (3.6, [[(1.8, 1.1), (0.9, 0.35), (0, 1.15), (0, 3.5), (0.8, 4.3), (1.8, 3.4)],
                [(1.8, 0.6), (1.8, 5.5), (0.9, 6.4), (-0.1, 5.6)], [(1.4, 0.45), (2.5, 0.45)]]),
    "h": (3.6, [*tall(0), [(0, 1.2), (1.0, 0.35), (1.8, 1.15), (1.8, 4.0), (1.0, 5.9)]]),
    "i": (1.85, [*upright(0), TICK]),
    "\u0131": (1.85, upright(0)),
    "k": (3.3, [*tall(0), [(0, 2.5), (1.0, 0.4), (1.7, 1.0), (0.3, 2.6), (1.5, 4.1)], lozenge(1.65, 4.5)]),
    "l": (1.85, tall(0)),
    "m": (5.45, minims(3)),
    "n": (3.65, minims(2)),
    "o": (3.6, [RING]),
    "p": (3.6, [[(-0.35, 0.1), (0, 0.5), (0, 6.9)], BOWL]),
    "q": (3.6, [[(1.8, 1.2), (0.95, 0.35), (0, 1.15), (0, 3.85), (0.85, 4.7), (1.8, 3.9)], [(1.8, 0.5), (1.8, 6.9)]]),
    "r": (2.75, [*upright(0), ARCH, lozenge(1.25, 0.6)]),
    "s": (3.45, [[(1.75, 1.05), (1.0, 0.35), (0.05, 1.15), (0.05, 1.7), (1.75, 3.25), (1.75, 3.85), (0.9, 4.7), (0, 4.0)]]),
    "t": (2.75, [[(0.35, -0.9), (0.05, -0.1), (0.05, 3.85), (0.8, 4.7), (1.45, 4.05)], [(-0.6, 0.6), (1.35, 0.6)]]),
    "u": (3.65, [*upright(0), *upright(1.8), [(0.35, 4.8), (1.7, 3.8)]]),
    "v": (3.6, [[(-0.35, 0.15), (0, 0.55), (0, 3.85), (0.85, 4.7), (1.8, 3.7), (1.8, 1.15), (0.95, 0.35)]]),
    "w": (5.4, [[(-0.35, 0.15), (0, 0.55), (0, 3.85), (0.85, 4.7), (1.8, 3.8), (1.8, 0.4)],
                [(1.8, 3.85), (2.65, 4.7), (3.6, 3.7), (3.6, 1.15), (2.75, 0.35)]]),
    "x": (3.1, [[(0, 0.35), (0.75, 1.15), (0.75, 3.85), (1.5, 4.7)], [(0.75, 1.15), (1.6, 0.35)],
                [(0.75, 3.85), (-0.3, 5.2)], [(0, 2.6), (1.55, 2.6)]]),
    "y": (3.6, [[(-0.35, 0.15), (0, 0.55), (0, 3.85), (0.8, 4.6), (1.8, 3.7)], [(1.45, 0.15), (1.8, 0.55), (1.8, 4.0), (0.2, 6.5)],
                moved([TICK], 0.7)[0]]),
    "z": (3.2, [[(0, 0.6), (1.6, 0.6), (0, 4.5), (1.65, 4.5)], [(0.1, 2.6), (1.4, 2.6)]]),
    "\u00fe": (3.6, [[(-0.55, -2.0), (0, -2.55), (0, 6.9)], BOWL]),
    "0": (3.6, [RING]),
    "1": (1.9, [[(-0.6, 0.0), (0, -0.6), (0, 4.5)], lozenge(0, 4.5)]),
    "2": (3.5, [[(0, 0.4), (0.9, -0.5), (1.7, 0.35), (1.6, 1.5), (0, 4.45), (1.9, 4.45)]]),
    "3": (3.3, [[(-0.1, 0.35), (0.8, -0.5), (1.55, 0.3), (0.5, 1.9), (1.7, 2.9), (1.55, 4.2), (0, 5.7)]]),
    "4": (3.8, [[(-0.1, 4.75), (1.9, 1.0), (0.95, -0.5), (0.05, 1.0), (2.1, 4.75)]]),
    "5": (3.6, [[(-0.1, -0.5), (0, 2.3), (0.7, 3.1), (1.8, 2.0)], [(1.8, -0.7), (1.8, 4.0), (0.9, 5.6)]]),
    "6": (3.6, [[(1.5, -1.2), (0, 1.0), (0, 3.85), (0.9, 4.7), (1.8, 3.85), (1.8, 2.6), (0.95, 1.8), (0, 2.6)]]),
    "7": (3.7, [[(-0.1, 4.8), (0.95, -0.5), (2.1, 4.8)]]),
    "8": (3.6, [[(1.65, 0.3), (0.85, -0.5), (0.1, 0.4), (1.8, 3.1), (1.8, 3.9), (0.9, 4.7), (0, 3.9), (0, 3.1), (1.6, 1.1), (1.65, 0.3)]]),
    "9": (3.6, [NINE]),
    "\ua770": (2.9, moved([NINE], 0, -0.6, 0.8)),   # -us, which is one sign
    "\u204a": (3.0, [[(0, 0.6), (1.6, 0.6), (0.5, 5.2)]]),
    ".": (1.9, [lozenge(0, 4.5)]),
    "\u00b7": (1.9, [lozenge(0, 2.7)]),
    "\u2026": (4.4, [lozenge(0, 4.5), lozenge(1.3, 4.5), lozenge(2.6, 4.5)]),
    ":": (1.9, [lozenge(0, 1.3), lozenge(0, 4.3)]),
    ",": (1.9, [[(-0.2, 4.2), (0.2, 4.7), (-0.4, 5.9)]]),
    "/": (1.7, [[(-0.5, 5.4), (1.1, -0.4)]]),
    "'": (1.3, [[(0.45, -2.4), (0.1, -1.1)]]),
    "-": (2.6, [[(0, 3.3), (1.2, 2.2)], [(0, 4.1), (1.2, 3.0)]]),
    "\u00b6": (5.2, [BOW, HAIR, Hair([(2.1, -1.9), (2.1, 4.6)]), bend((1.4, -1.9), (2.8, -2.3), (4.4, -1.9))]),
    "+": (3.6, [[(0, 2.5), (2.2, 2.5)], [(1.1, 0.5), (1.1, 4.5)]]),
}
CAPITALS = {
    "A": (4.9, [bend((-0.5, -1.1), (0.6, -2.0), (2.0, -1.7), (3.0, -2.1)), [(2.75, -1.9), (2.75, 4.5)], lozenge(2.85, 4.5),
                bend((0.6, -1.9), (0.2, 1.0), (0.6, 3.6), (-0.4, 4.8)), [(0.4, 1.6), (2.7, 1.6)], Hair([(1.3, -1.7), (1.3, 1.5)])]),
    "B": (5.0, [[(0.4, -1.9), (0.4, 4.5)], bend((-0.6, -1.3), (0.5, -2.1), (2.3, -1.8), (2.9, -0.3), (1.4, 1.1)),
                bend((1.4, 1.1), (3.1, 1.7), (3.3, 3.5), (1.9, 4.7), (-0.4, 4.4)), HAIR]),
    "C": (4.7, [BOW, HAIR, Hair([(3.35, -1.9), (3.35, 0.2)])]),
    "D": (5.1, [bend((-0.4, -1.4), (1.6, -2.1), (3.3, -0.6), (3.5, 2.0), (2.5, 4.3), (0.6, 4.7), (-0.4, 4.2)),
                [(0.5, -1.7), (0.5, 4.5)], HAIR]),
    "E": (4.6, [BOW, HAIR, [(0.2, 1.4), (3.1, 1.4)], Hair([(3.1, 0.7), (3.1, 2.2)])]),
    "F": (4.5, [bend((-0.4, -1.3), (0.9, -2.1), (2.3, -1.6), (3.4, -2.2)), [(0.6, -1.9), (0.6, 5.2)], Hair([(1.35, -1.7), (1.35, 5.0)]),
                [(0.6, 1.4), (2.7, 1.4)], Hair([(2.7, 0.7), (2.7, 2.2)])]),
    "G": (5.0, [bend((3.3, -1.0), (2.1, -2.0), (0.6, -1.0), (0, 1.4), (0.6, 3.8), (2.2, 4.7), (3.6, 3.3), (3.3, 1.5), (2.2, 1.1),
                     (1.6, 2.1), (2.3, 2.9)), Hair([(1.0, -1.6), (1.0, 4.2)])]),
    "H": (4.9, [[(-0.4, -1.7), (0.4, -2.4), (0.4, 4.5)], lozenge(0.4, 4.5), HAIR,
                bend((1.35, 1.0), (2.4, 0.4), (3.3, 1.5), (3.1, 4.0), (2.1, 5.8))]),
    "I": (3.4, [[(1.2, -1.9), (1.2, 3.8), (0.1, 5.2)], bend((-0.5, -1.2), (0.6, -2.1), (2.1, -1.6)),
                Hair([(0.55, -1.7), (0.55, 3.9)])]),
    "K": (5.0, [[(-0.4, -1.7), (0.4, -2.4), (0.4, 4.5)], lozenge(0.4, 4.5), HAIR, bend((1.35, 1.5), (2.2, -0.6), (3.2, -0.4)),
                bend((1.35, 1.5), (2.4, 1.9), (2.6, 3.8), (3.6, 4.6))]),
    "L": (4.6, [[(-0.4, -1.7), (0.4, -2.4), (0.4, 4.3)], HAIR, bend((-0.5, 4.8), (0.9, 4.2), (2.3, 4.8), (3.4, 3.4))]),
    "M": (5.9, [bend((2.1, -1.8), (0.4, -0.8), (0, 1.8), (0.7, 4.6)), [(2.1, -2.0), (2.1, 4.6)], Hair([(2.8, -1.7), (2.8, 4.2)]),
                bend((2.8, -1.6), (4.3, -0.6), (4.3, 2.4), (3.0, 5.7))]),
    "N": (5.0, [[(-0.4, -1.5), (0.4, -2.1), (0.4, 4.5)], lozenge(0.4, 4.5), HAIR,
                bend((0.5, -1.0), (2.0, -2.0), (3.2, -0.7), (3.2, 2.8), (2.2, 5.7))]),
    "O": (4.9, [bend((1.8, -2.0), (0.4, -0.9), (0, 1.4), (0.5, 3.7), (1.8, 4.7), (3.1, 3.7), (3.5, 1.4), (3.1, -0.9), (1.8, -2.0)),
                HAIR]),
    "P": (4.9, [[(0.4, -1.9), (0.4, 6.4)], HAIR, bend((-0.6, -1.3), (0.8, -2.1), (2.6, -1.6), (3.3, 0.2), (2.6, 2.0), (1.3, 2.4))]),
    "Q": (5.1, [bend((1.8, -2.0), (0.4, -0.9), (0, 1.4), (0.5, 3.7), (1.8, 4.7), (3.1, 3.7), (3.5, 1.4), (3.1, -0.9), (1.8, -2.0)),
                HAIR, bend((1.7, 4.3), (2.8, 5.2), (4.2, 5.2))]),
    "R": (5.0, [[(0.4, -1.9), (0.4, 4.5)], lozenge(0.4, 4.5), HAIR, bend((-0.6, -1.3), (0.8, -2.1), (2.6, -1.6), (2.9, 0.1), (1.35, 1.3)),
                bend((1.35, 1.3), (2.5, 2.0), (2.7, 3.9), (3.7, 4.6))]),
    "S": (4.6, [bend((3.1, -1.1), (1.9, -2.0), (0.4, -1.2), (0.6, 0.4), (2.5, 1.7), (3.1, 3.2), (1.9, 4.7), (0, 3.8)),
                Hair([(3.1, -1.8), (3.1, 0.0)]), Hair([(0.1, 2.6), (0.1, 4.4)])]),
    "T": (4.9, [bend((-0.5, -1.2), (0.9, -2.1), (2.4, -1.6), (3.7, -2.3)),
                bend((1.4, -1.7), (0.3, -0.3), (0.1, 2.0), (0.9, 4.1), (2.2, 4.7), (3.4, 3.7)), Hair([(1.75, -1.6), (1.75, 4.5)])]),
    "V": (5.0, [bend((-0.5, -1.3), (0.4, -2.0), (0.8, -0.4), (0.4, 2.4), (1.6, 4.7), (3.1, 3.2), (3.4, 0.2), (2.4, -2.0)),
                Hair([(1.5, -0.6), (1.5, 4.2)])]),
    "X": (4.7, [bend((-0.4, -1.3), (0.5, -2.0), (1.6, 1.4), (2.6, 4.6), (3.6, 3.9)), bend((3.3, -1.9), (1.8, 0.6), (-0.3, 5.0)),
                [(0.4, 1.4), (2.9, 1.4)]]),
    "Y": (4.8, [bend((-0.4, -1.3), (0.4, -2.0), (0.7, 0.6), (1.6, 2.0), (2.9, 0.8)),
                bend((2.6, -2.1), (3.2, -0.4), (2.9, 2.8), (0.4, 6.0)), Hair([(1.3, -1.4), (1.3, 1.5)])]),
    "Z": (4.7, [bend((-0.3, -1.2), (0.8, -2.0), (2.2, -1.5), (3.2, -1.9)), [(3.1, -1.8), (0, 4.4)],
                bend((-0.2, 4.5), (1.2, 4.0), (2.4, 4.8), (3.4, 3.7)), [(0.7, 1.4), (2.7, 1.4)]]),
}
CAPITALS["J"], CAPITALS["U"] = CAPITALS["I"], CAPITALS["V"]
CAPITALS["W"] = (6.6, [*CAPITALS["V"][1], bend((3.1, 3.2), (4.0, 4.7), (5.0, 3.0), (5.2, 0.2), (4.3, -2.0))])
#: A bar over a vowel is an n or an m the scribe leaves out.
BARRED = {letter: (SMALL[plain][0], [*SMALL[plain][1], [(-0.1, -1.1), (1.9, -1.1)]])
          for letter, plain in zip("\u0101\u0113\u014d\u016b", "aeou")}


def inked(strokes, width):
    """What the edge of the nib sweeps, as one area."""
    swept = []
    for stroke in strokes:
        across = np.array([cos(SLANT), sin(SLANT)]) * (0.32 if isinstance(stroke, Hair) else width) / 2
        for start, end in zip(np.array(stroke), np.array(stroke)[1:]):
            swept.append(Path.polygon([start - across, start + across, end + across, end - across]))
    # The nib has a little thickness, without which a move along its own edge would leave no ink.
    return paths.offset(paths.union(*swept), 0.07, linejoin="miter")


def glyph(strokes, width):
    pen = TTGlyphPen(None)
    if strokes:
        for ring in inked(strokes, width).subpaths():
            corners = [(round(x * UNIT), round((5 - y) * UNIT)) for x, y in ring.points(0.01)]
            corners = [corner for corner, before in zip(corners, corners[-1:] + corners) if corner != before]
            if len(corners) > 2:
                pen.moveTo(corners[0])
                for corner in corners[1:]:
                    pen.lineTo(corner)
                pen.closePath()
    return pen.glyph()


def cut(name, weight, width):
    capitals = {letter: (1.2 * advance, moved(strokes, wide=1.24)) for letter, (advance, strokes) in CAPITALS.items()}
    letters = {" ": (2.3, []), **SMALL, **capitals, **BARRED}
    names = {letter: f"u{ord(letter):04X}" for letter in letters}
    outlines = {names[letter]: glyph(moved(strokes, 0.95), width) for letter, (_, strokes) in letters.items()}
    empty = TTGlyphPen(None).glyph()
    font = FontBuilder(10 * UNIT, isTTF=True)
    font.setupGlyphOrder([".notdef", *outlines])
    font.setupCharacterMap({ord(letter): names[letter] for letter in letters})
    font.setupGlyf({".notdef": empty, **outlines})
    # The first stroke stands 0.95 in, so that half of the white between two letters is on each side of it.
    font.setupHorizontalMetrics({".notdef": (3 * UNIT, 0), **{
        names[letter]: (round(advance * UNIT), getattr(outlines[names[letter]], "xMin", 0))
        for letter, (advance, _) in letters.items()}})
    font.setupHorizontalHeader(ascent=8 * UNIT, descent=-2 * UNIT)
    font.setupNameTable({"familyName": "Astrolabe Textura", "styleName": {300: "Light", 400: "Regular", 700: "Bold"}[weight]})
    font.setupOS2(sTypoAscender=8 * UNIT, sTypoDescender=-2 * UNIT, sTypoLineGap=0, usWinAscent=8 * UNIT,
                  usWinDescent=2 * UNIT, usWeightClass=weight, sxHeight=5 * UNIT, sCapHeight=7 * UNIT)
    font.setupPost()
    font.save(File(__file__).with_name(name))


if __name__ == "__main__":
    for name, (weight, width) in WEIGHTS.items():
        cut(name, weight, width)
