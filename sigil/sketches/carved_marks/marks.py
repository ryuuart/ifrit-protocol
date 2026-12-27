"""The drawings: letters, a seal, a mason's mark, a wedge sign. A mark is a path about the middle of its sheet, with y down."""

from functools import cache
from math import cos, pi, sin, tau

from sigil import Path, paths, text

__all__ = ["ROMAN", "SEAL", "beads", "coin", "letter", "line_of", "mason", "medal", "planks", "seal", "wedges"]

ROMAN = "Palatino, 'Palatino Linotype', 'Book Antiqua', 'TeX Gyre Pagella', serif"
SEAL = "'Songti SC', 'Noto Serif CJK SC', STSong, serif"

LARGE = 1000                                    # a mark is drawn large and made smaller, since what joins paths counts in tenths of a unit


def sized(path: Path, size: float) -> Path:
    return path.transformed((size, 0, 0, size, 0, 0))


@cache
def outline(words: str, family: str, weight: int) -> Path:
    # Strokes that lie over one another are made one, since the distance to an edge is asked of every line of an outline.
    return paths.union(text.layout(words, font_size=LARGE, font_family=family, font_weight=weight).outline())


@cache
def letter(words: str, high: float, family: str = ROMAN, weight: int = 400) -> Path:
    """Letters as high as is said, about the middle."""
    drawn = outline(words, family, weight)
    x, y, wide, tall = drawn.bounds()
    size = high / tall
    return drawn.transformed((size, 0, 0, size, -size * (x + wide / 2), -size * (y + tall / 2)))


OPEN = {"A": 0.35, "V": 0.35, "T": 0.45, "L": 0.7, "O": 0.75, "Q": 0.75, "P": 0.8, "S": 0.85, "R": 0.8, "E": 0.9}      # room at a side of its own


def line_of(words: str, high: float, gap: float) -> list[tuple[str, Path, float, float]]:
    """Roman capitals in a line about the middle, set by eye and not by the fount, standing on one foot line: each letter, its path, and where it begins and ends."""
    _, top, _, tall = outline("E", ROMAN, 400).bounds()
    size, x, placed = high / tall, 0.0, []
    for before, name in zip(" " + words, words):
        drawn = outline(name, ROMAN, 400)
        left, _, wide, _ = drawn.bounds()
        x += gap * (OPEN.get(before, 1) + OPEN.get(name, 1)) / 2 if before != " " else 0
        placed.append((name, drawn, x - size * left, x, x + size * wide))
        x += size * wide
    return [(name, drawn.transformed((size, 0, 0, size, at - x / 2, -size * (top + tall / 2))), first - x / 2, last - x / 2) for name, drawn, at, first, last in placed]


def moved(path: Path, x: float, y: float) -> Path:
    return path.transformed((1, 0, 0, 1, x, y))


@cache
def seal(high: float) -> Path:
    """Good fortune, in a frame, as it is cut on a seal."""
    if high != LARGE:
        return sized(seal(LARGE), high / LARGE)
    frame = paths.subtract(Path.rect(-high / 2, -high / 2, high, high), Path.rect(-high * 0.44, -high * 0.44, high * 0.88, high * 0.88))
    return paths.union(frame, letter("福", 0.76 * high, SEAL, 900))


def bar(x: float, y: float, to_x: float, to_y: float, wide: float) -> Path:
    length = ((to_x - x) ** 2 + (to_y - y) ** 2) ** 0.5
    across, down = wide * (y - to_y) / length / 2, wide * (to_x - x) / length / 2
    return Path.polygon([(x + across, y + down), (to_x + across, to_y + down), (to_x - across, to_y - down), (x - across, y - down)])


@cache
def mason(high: float) -> Path:
    """Five straight strokes of one width, which is what a man paid by the stone had time for."""
    if high != LARGE:
        return sized(mason(LARGE), high / LARGE)
    half, wide = high / 2, 0.11 * high
    return paths.union(*(bar(*(half * part for part in ends), wide) for ends in
                         ((0, -1, 0, 1), (-0.62, 1, 0, 0.1), (0.62, 1, 0, 0.1), (-0.62, -0.95, 0.62, -0.1), (0.62, -0.95, -0.62, -0.1))))


@cache
def wedges(high: float) -> Path:
    """Four wedges across one another, the old star that stands for a god. Each is one push of the corner of a reed: a head, and a tail."""
    if high != LARGE:
        return sized(wedges(LARGE), high / LARGE)

    def wedge(turn: float, long: float) -> Path:
        head, along = 0.17 * high, (cos(turn), sin(turn))

        def at(on: float, off: float):
            return along[0] * on - along[1] * off, along[1] * on + along[0] * off
        return Path.polygon([at(-long / 2, -head), at(-long / 2 + 1.25 * head, -0.2 * head), at(long / 2, 0), at(-long / 2 + 1.25 * head, 0.2 * head),
                             at(-long / 2, head)])
    return paths.union(wedge(0, high), wedge(pi / 2, high), wedge(pi / 4, 0.95 * high), wedge(3 * pi / 4, 0.95 * high))


def beads(radius: float, count: int, size: float) -> list[Path]:
    return [Path.circle(radius * cos(tau * at / count), radius * sin(tau * at / count), size) for at in range(count)]


def ring(outer: float, inner: float) -> Path:
    return paths.subtract(Path.circle(0, 0, outer), Path.circle(0, 0, inner))


@cache
def coin(radius: float) -> Path:
    """An R in a ring of beads, and a rim."""
    if radius != LARGE:
        return sized(coin(LARGE), radius / LARGE)
    return paths.union(letter("R", 0.98 * radius), *beads(0.80 * radius, 48, 0.026 * radius), ring(1.2 * radius, 0.93 * radius))


@cache
def medal(radius: float) -> Path:
    """The field of a medal round an &, which is left standing in it."""
    if radius != LARGE:
        return sized(medal(LARGE), radius / LARGE)
    return paths.subtract(Path.circle(0, 0, 0.84 * radius), letter("&", 1.02 * radius))


def planks(wide: float, high: float, each: float, gap: float) -> Path:
    """The joints between boards."""
    count = int(high / each) + 1
    top = -high / 2 - gap / 2
    return Path.polygons([[(-wide, top + each * at), (wide, top + each * at), (wide, top + gap + each * at), (-wide, top + gap + each * at)]
                          for at in range(1, count)])
