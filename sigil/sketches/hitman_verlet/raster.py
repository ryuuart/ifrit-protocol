"""The letters of the console: five dots by seven, each letter five columns of a byte, its lowest bit on top."""

from functools import cache

import numpy as np

from sigil import Path

COLUMNS = dict(zip(" !%'()*+,-./0123456789:<=>?ABCDEFGHIJKLMNOPQRSTUVWXYZ[]^_abcdefghijklmnopqrstuvwxyz|", bytes.fromhex("""
0000000000 00005f0000 2313086462 0005030000 001c224100 0041221c00 14083e0814 08083e0808 0050300000 0808080808 0060600000 2010080402
3e5149453e 00427f4000 4261514946 2141454b31 1814127f10 2745454539 3c4a494930 0171090503 3649494936 064949291e
0036360000 0814224100 1414141414 0041221408 0201510906
7e1111117e 7f49494936 3e41414122 7f4141221c 7f49494941 7f09090901 3e4149497a 7f0808087f 00417f4100 2040413f01 7f08142241 7f40404040 7f020c027f
7f0408107f 3e4141413e 7f09090906 3e4151215e 7f09192946 4649494931 01017f0101 3f4040403f 1f2040201f 3f4038403f 6314081463 0708700807 6151494543
007f414100 0041417f00 0402010204 4040404040
2054545478 7f48444438 3844444420 384444487f 3854545418 087e090102 0c5252523e 7f08040478 00447d4000 2040443d00 7f10284400 00417f4000 7c04180478
7c08040478 3844444438 7c14141408 081414187c 7c08040408 4854545420 043f444020 3c4040207c 1c2040201c 3c4030403c 4428102844 0c5050503c 4464544c44
00007f0000""".replace("\n", " ").replace(" ", "")).hex(" ", 5).split()))
WIDE, HIGH = 6, 9                                            # from one letter to the next, and from line to line, in dots


@cache
def dots(words):
    """Where the dots of some words are."""
    return np.array([
        (WIDE * index + column, row)
        for index, letter in enumerate(words)
        for column, byte in enumerate(bytes.fromhex(COLUMNS[letter]))
        for row in range(8) if byte >> row & 1
    ], float).reshape(-1, 2)


def write(pen, words, x, y, color, size=2, align=0.0):
    """Words from a place on, with their shadow a dot down and to the right; ``align`` is how much of them stands to the left of it."""
    places = dots(words)
    if len(places):
        x = round(x - align * (WIDE * len(words) - 1) * size)
        square = Path.rect(0, 0, size, size)
        pen.no_stroke()
        for off, paint in ((size / 2, "#000000b0"), (0, color)):
            pen.fill(paint)
            pen.instances(square, places * size + (x + off, round(y) + off))
