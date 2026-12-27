"""An address as a QR code, which a phone's camera opens: up to 106 bytes, as one outline of its dark modules.

An address of up to 42 bytes is written so that a camera reads it with 15 in a
hundred of its modules spoiled (level M), and a longer one with 7 (level L).
The library has no word for a code, so its words, their correction and where
each bit stands are reckoned here.
"""

from functools import cache

from sigil import Path

# Of each version: codewords of data and of correction, and the fifteen bits that say its level and its mask.
MEDIUM, LOW = 0b101010000010010, 0b111011111000100
ROOM = [(1, 16, 10, MEDIUM), (2, 28, 16, MEDIUM), (3, 44, 26, MEDIUM), (4, 80, 20, LOW), (5, 108, 26, LOW)]
QUIET = 4                       # modules of paper that have to stand round a code


def product(a: int, b: int) -> int:
    """In the field of 256 that the code is reckoned in."""
    answer = 0
    while b:
        answer ^= a * (b & 1)
        a, b = (a << 1) ^ (0x11D * (a >> 7)), b >> 1
    return answer


def correction(data: list[int], count: int) -> list[int]:
    divisor, root = [1], 1
    for _ in range(count):
        divisor = [a ^ product(b, root) for a, b in zip([*divisor, 0], [0, *divisor])]
        root = product(root, 2)
    rest = [*data, *[0] * count]
    for place in range(len(data)):
        lead = rest[place]
        for step, each in enumerate(divisor):
            rest[place + step] ^= product(each, lead)
    return rest[-count:]


@cache
def modules(words: str) -> list[list[bool]]:
    said = words.encode()
    version, room, corrected, kind = next(each for each in ROOM if len(said) + 2 <= each[1])
    bits = f"0100{len(said):08b}" + "".join(f"{byte:08b}" for byte in said) + "0000"
    bits = bits[:8 * room]
    data = [int(bits[at:at + 8], 2) for at in range(0, len(bits), 8)]
    data += [(0xEC, 0x11)[place % 2] for place in range(room - len(data))]
    stream = iter("".join(f"{word:08b}" for word in data + correction(data, corrected)) + "0" * 7)
    size = 17 + 4 * version
    grid: list[list[bool | None]] = [[None] * size for _ in range(size)]
    for top, left in ((0, 0), (0, size - 7), (size - 7, 0)):                        # the three eyes
        for y in range(max(top - 1, 0), min(top + 8, size)):
            for x in range(max(left - 1, 0), min(left + 8, size)):
                grid[y][x] = max(abs(y - top - 3), abs(x - left - 3)) in (0, 1, 3)
    if version > 1:
        for y in range(-2, 3):
            for x in range(-2, 3):
                grid[size - 7 + y][size - 7 + x] = max(abs(y), abs(x)) != 1
    for place in range(8, size - 8):
        grid[6][place] = grid[place][6] = place % 2 == 0
    for place in range(15):
        dark = bool(kind >> (14 - place) & 1)
        grid[8][(0, 1, 2, 3, 4, 5, 7, *range(size - 8, size))[place]] = dark
        grid[(*range(size - 1, size - 8, -1), 8, 7, 5, 4, 3, 2, 1, 0)[place]][8] = dark
    grid[size - 8][8] = True
    across, up = size - 1, True
    while across > 0:
        across -= across == 6
        for y in (range(size - 1, -1, -1) if up else range(size)):
            for x in (across, across - 1):
                if grid[y][x] is None:
                    grid[y][x] = (next(stream) == "1") ^ ((x + y) % 2 == 0)
        across, up = across - 2, not up
    return [[bool(each) for each in line] for line in grid]


def code(words: str, unit: float = 1) -> Path:
    """The dark modules as one outline, each ``unit`` wide."""
    path = Path()
    for y, line in enumerate(modules(words)):
        for x, dark in enumerate(line):
            if dark:
                path.extend(Path.rect(x * unit, y * unit, unit, unit))
    return path
