"""Chance with an address: the same number for the same place, whoever asks and in whatever order, and how well a mixer hides the place it was given."""

from collections.abc import Callable

import numpy as np

from sigil import Graphics, io, kit, motion
from sigil.elements import Element, canvas, image, text

from .pen import ASH, INK, PAPER, RED, ROSE, broken, filled, pictured, words

SEED = 20260903                                 # what every mixer is started from
SIDE = 176                                      # units: a mixer's field
CELLS = 64                                      # samples along a side of it
CELL = 6                                        # samples along a side of a cell of the lattice
CHOSEN = (7, 2)                                 # the one place of the lattice that is asked for
DOWN, ACROSS = np.indices((CELLS, CELLS), "uint32")
INDEX = DOWN * CELLS + ACROSS

GAMMA = 0x9E3779B97F4A7C15
OFFSET, PRIME, WORD = 1469598103934665603, 1099511628211, 2 ** 64 - 1


# The mixers. An array of unsigned words wraps round at its width, which is the arithmetic each is stated in.


def mix64(word):
    word = (word ^ (word >> 30)) * 0xBF58476D1CE4E5B9
    word = (word ^ (word >> 27)) * 0x94D049BB133111EB
    return word ^ (word >> 31)


def unit(word):
    """The top 24 bits of a 32-bit word, as a number from 0 up to 1."""
    return (word >> 8) / 2 ** 24


def counter(index, down=None):
    return (mix64((SEED << 32 | (index * 0x9E3779B9).astype("uint64")) + GAMMA) & 0xFFFFFF) / 2 ** 24


def stream(index, down=None):
    return unit(mix64(SEED + index.astype("uint64") + GAMMA) >> 32)


def pcg(index, down=None):
    word = (SEED + index) * 747796405 + 2891336453
    word = ((word >> ((word >> 28) + 4)) ^ word) * 277803737
    return ((word >> 22 ^ word) & 0xFFFFFF) / 2 ** 24


def xorshift(index, down=None):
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


def multiply(x, y):
    return unit(SEED + x * 374761393 + y * 668265263)


def sine(x, y):
    """What is passed round for a shader, in the arithmetic of one."""
    with np.errstate(over="ignore"):
        turned = np.sin(x.astype("float32") * np.float32(12.9898) + y.astype("float32") * np.float32(78.233)) * np.float32(43758.5453)
    return turned - np.floor(turned)


MIXERS: list[tuple[str, str, Callable, bool, str, bool]] = [      # a name, its call, whether it is given a place and not a count, what is said, and whether it is broken
    ("Counter", "counter(index)", counter, False, "Every bit of the count is spread over 64.", False),
    ("Stream", "stream(index)", stream, False, "The state that a stream of draws begins with.", False),
    ("PCG", "pcg(index)", pcg, False, "A word is shifted by as much as its own top says.", False),
    ("Lattice", "lattice(x, y)", lattice, True, "Given a place: a multiply for each way, then mixed.", False),
    ("Xorshift", "xorshift(index)", xorshift, False, "Two steps are too few for counts so near each other, and they show as bands.", True),
    ("Sine", "fract(sin(...))", sine, True, "It looks well, and has few values. Far from the middle fewer still.", True),
    ("Multiply", "x * a + y * b", multiply, True, "Not mixed at all: one slope, over and over.", True),
]


def judged(values: np.ndarray) -> tuple[np.ndarray, float, float, int]:
    """The strength of every frequency in a field, its loudest over its mean, how alike neighbours are, and how many values there are."""
    centred = values - values.mean()
    power = np.abs(np.fft.fft2(centred)) ** 2
    loudest = float(power.max() / power.ravel()[1:].mean())
    alike = float((centred[:, 1:] * centred[:, :-1]).mean() / (centred ** 2).mean())
    return np.fft.fftshift(power), loudest, alike, len(np.unique(values))


def mixer(name: str, call: str, made: Callable, is_placed: bool, said: str, is_broken: bool) -> Element:
    shown = made(ACROSS, DOWN) if is_placed else made(INDEX)
    side = np.indices((128, 128), "uint32")
    large = made(side[1], side[0]) if is_placed else made(side[0] * 128 + side[1])
    power, loudest, alike, values = judged(large)
    # What is loud on paper is dark, by the root of the root, or one loud frequency would be all there is to see.
    loud = np.clip((power / power.max()) ** 0.25, 0, 1) if loudest > 100 else np.clip(power / power.mean() / 12, 0, 1) ** 0.5
    field = image(io.image(shown, colors=(INK, PAPER)), width="100%", height=SIDE, image_rendering="pixelated")
    spectrum = image(io.image(loud, colors=(PAPER, INK)), width="100%", height=SIDE, image_rendering="pixelated")
    table = kit.table([("loudest", text(f"{loudest:,.0f}", color=RED if loudest > 100 else INK)), ("next to it", text(f"{abs(alike) if abs(alike) < 0.005 else alike:.2f}", color=RED if abs(alike) > 0.1 else INK)),
                       ("values", text(f"{values:,}", color=RED if values < 12000 else INK))], font_size=11)
    inside = (kit.well(field, height=SIDE), kit.well(spectrum, height=SIDE), table)
    return broken(*inside, label=name, code=call, caption=said) if is_broken else kit.figure(*inside, label=name, code=call, caption=said)


# One cell, one draw.


def lattice_of_draws() -> Element:
    columns, rows = 18, 5

    def draw(pen: Graphics) -> None:
        left, top, side = 24, 20, (pen.width - 28) / columns
        for column in range(columns):
            words(pen, column, left + (column + 0.5) * side, 13, 10, RED if column == CHOSEN[0] else ASH, 700 if column == CHOSEN[0] else 400, "center")
        for down in range(rows):
            words(pen, down, 10, top + (down + 0.5) * side + 4, 10, RED if down == CHOSEN[1] else ASH, 700 if down == CHOSEN[1] else 400, "center")
            for column in range(columns):
                value = float(motion.random((column, down), seed="a map"))
                is_it = (column, down) == CHOSEN
                filled(pen, RED if is_it else tuple(np.array([20, 20, 16]) / 255 * (1 - value) + np.array([244, 242, 237]) / 255 * value))
                pen.rect(left + column * side, top + down * side, side - 1, side - 1)
                if is_it:
                    words(pen, f"{value:.2f}"[1:], left + (column + 0.5) * side, top + (down + 0.5) * side + 4, 11, PAPER, 700, "center")
    return kit.figure(pictured(draw, 262, background="transparent"), label="One cell, one draw", code='random((column, row), seed="a map")',
                      caption="Nothing is kept: a cell is told its column and its row and works its number out. So it has the same one in every frame, and when the cells about it are drawn or are not.")


def asked_three_ways() -> Element:
    column, down = CHOSEN
    alone = float(motion.random((column, down), seed="a map"))
    backward = {(c, r): float(motion.random((c, r), seed="a map")) for r in range(4, -1, -1) for c in range(17, -1, -1)}[CHOSEN]
    everywhere = float(motion.random((np.arange(100)[None], np.arange(100)[:, None]), seed="a map")[down, column])
    other = float(motion.random((down, column), seed="a map"))
    second = float(motion.random((column, down), seed="another"))
    rows = [("alone", f"random(({column}, {down}))", f"{alone:.12f}"), ("one of 90, asked from the far end", "for row in reversed(...)", f"{backward:.12f}"),
            ("among ten thousand at once", "random((columns, rows))", f"{everywhere:.12f}"), ("with its two numbers changed round", f"random(({down}, {column}))", f"{other:.12f}"),
            ("with another word for a seed", 'seed="another"', f"{second:.12f}")]
    return kit.figure(kit.table([(name, text(code, classes="code"), text(value, color=RED if place < 3 else INK, font_weight=700 if place < 3 else 400))
                                 for place, (name, code, value) in enumerate(rows)], heads=("asked", "", "the number"), left=(1,)),
                      label="The same number, however it is asked", caption="To the last figure. That is what lets a sheet draw one mark of a thousand again, or start in the middle, or be drawn by two machines.")


# A key folded. A key is one 64-bit word, and what is folded into it is bytes or another word.


def fnv1a(key: int, data: bytes) -> int:
    for byte in data:
        key = (key ^ byte) * PRIME & WORD
    return key


def combine(key: int, value: int) -> int:
    return key ^ ((value ^ value >> 32) + 0x9E3779B9 + (key << 6) + (key >> 2) & WORD)


def spread(key: int) -> int:
    """A key put through the mixer once more, so that whatever was folded last reaches every bit of it too."""
    with np.errstate(over="ignore"):
        return int(mix64(np.array([key], dtype="uint64"))[0])


def keys() -> Element:
    seven, stamp = (7).to_bytes(8, "little"), fnv1a(OFFSET, b"stamp")
    stamq, letters = fnv1a(OFFSET, b"stamq"), [fnv1a(OFFSET, b"stam" + bytes([letter])) for letter in range(ord("a"), ord("z") + 1) if letter != ord("p")]
    last, mixed = (float(np.mean([(make(stamp) ^ make(other)).bit_count() for other in letters])) for make in (int, spread))
    pairs = [('fnv1a(offset, "stamp")', stamp, 'fnv1a(offset, "stomp")', fnv1a(OFFSET, b"stomp")),
             ('fnv1a(offset, "stamp")', stamp, 'fnv1a(offset, "stamq")', stamq),
             ('mix64(fnv1a(offset, "stamp"))', spread(stamp), 'mix64(fnv1a(offset, "stamq"))', spread(stamq)),
             ("fnv1a(offset, 7)", fnv1a(OFFSET, seven), "fnv1a(offset, 6)", fnv1a(OFFSET, (6).to_bytes(8, "little"))),
             ("fnv1a(stamp, 7)", fnv1a(stamp, seven), "fnv1a(7, stamp)", fnv1a(fnv1a(OFFSET, seven), stamp.to_bytes(8, "little"))),
             ("combine(stamp, 7)", combine(stamp, 7), "combine(stamp, 6)", combine(stamp, 6)),
             ("combine(0, 7)", combine(0, 7), "combine(0, 6)", combine(0, 6))]

    def bits(one: int, other: int) -> Callable[[Graphics], None]:
        def draw(pen: Graphics) -> None:
            places = np.array([(index * 13 + (index // 8) * 6, 0) for index in range(64)], dtype=float)
            for key, y in ((one, 1), (other, 12)):
                on = np.array([key >> (63 - index) & 1 for index in range(64)], dtype=bool)
                differs = np.array([(one ^ other) >> (63 - index) & 1 for index in range(64)], dtype=bool)
                for index in range(64):
                    is_changed = bool(differs[index]) and y > 1
                    filled(pen, (RED if is_changed else INK) if on[index] else (ROSE if is_changed else "#d8d3c6"))
                    pen.rect(places[index, 0], y, 12, 9)
        return draw

    rows = [(text(f"{first}\n{second}", classes="code", line_height="11px"), text(f"{one:016x}\n{other:016x}", classes="code", color=INK, line_height="11px"),
             canvas(bits(one, other), width=876, height=22), f"{(one ^ other).bit_count()}") for first, one, second, other in pairs]
    return kit.figure(kit.table(rows, heads=("folded", "the key", "its 64 bits, and in red those that are others now", "changed"), left=(1, 2), grid_template_columns="230px 160px 1fr auto"),
                      label="A key, and one letter of it changed",
                      caption="What a cache finds a picture by is a word that its name and numbers are folded into. A good key has about half of its bits changed by any change at all. This fold reaches that for a letter that others follow, since each multiplies what came before it. "
                              f"The last letter is multiplied once: another in its place changes {last:.0f} bits in the mean, and {mixed:.0f} once the key is put through a mixer. The short one, combine, changes few, and is meant for words that are mixed already.")


def section() -> list[Element]:
    return [kit.columns(lattice_of_draws(), asked_three_ways(), spans=(8, 4)),
            kit.comparison(*(mixer(*each) for each in MIXERS), gap=18),
            keys()]
