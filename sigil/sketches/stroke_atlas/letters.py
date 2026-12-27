"""Capitals of one line each, for whatever writes with a stroke: a fillet in gold, or a tube bent over a flame."""

from sigil import Path

HIGH = 30
LETTERS = {
    "A": "M0 30L11 0L22 30M4 19H18", "B": "M0 0V30M0 0H11C20 0 20 14 11 14H0M11 14C23 14 23 30 11 30H0",
    "D": "M0 0V30M0 0H8C24 0 24 30 8 30H0", "E": "M17 0H0V30H17M0 14.5H14", "I": "M0 0V30", "L": "M0 0V30H15",
    "M": "M0 30L4 0L14 25L24 0L28 30", "N": "M0 30V0L18 30V0", "R": "M0 30V0H11C21 0 21 15 11 15H0M10 15L19 30",
    "S": "M16 5C13 -2 1 -1 1 7.5C1 16 17 13 17 22C17 31.5 3 32 0 24.5", "T": "M0 0H22M11 0V30", "V": "M0 0L11 30L22 0",
    "Y": "M0 0L10 15L20 0M10 15V30",
}


def lettered(word: str, x: float, y: float, high: float, apart: float) -> list[Path]:
    """A word from its top left corner, a line for each letter, so ``high`` and so far ``apart``."""
    made, size = [], high / HIGH
    for letter in word:
        path = Path.from_svg(LETTERS[letter]).transformed((size, 0, 0, size, x, y))
        made.append(path)
        x += path.bounds()[2] + apart
    return made
