"""Four cuts through a sheet and what is pressed on it, all at one scale: type, a hot die, a die and its counter, and leaf on its ground."""

import numpy as np

from sigil import Graphics, kit
from sigil.elements import box, canvas, text

from gilding_and_foil.look import ASH, BRASS, INKED, filled, stroked, words

WIDE, HIGH = 325, 196
MM = 210                                # units of the page to a millimetre
SHEET = 0.24 * MM                       # how thick the paper is
PULP, LEAD, CLAY, GESSO, GOLD = "#ddd3bd", "#8d8f94", "#8a3320", "#f7f3e8", "#e0a92e"


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def grain(x, seed: float = 0.0):
    """The top of a sheet of cotton, in units of the page from its middle, less than nothing being up."""
    return 2.3 * np.sin(x / 5.3 + seed) + 1.7 * np.sin(x / 2.9 + 2 * seed + 1) + 1.1 * np.sin(x / 1.55 + 3 + seed)


def field(pen: Graphics, x, above, below, color) -> None:
    """All that lies between two lines."""
    filled(pen, color)
    pen.polygon(np.concatenate([np.column_stack([x, above]), np.column_stack([x, below])[::-1]]))


def line(pen: Graphics, x, y, color=INKED, width: float = 1.0) -> None:
    stroked(pen, color, width)
    pen.polygon(np.column_stack([x, y]), closed=False)


def named(pen: Graphics, said: str, x: float, y: float, to_x: float, to_y: float, align: str = "left", color=INKED) -> None:
    """A word beside what it is the name of, and a hair from one to the other."""
    words(pen, said, x, y, 10.5, color, 500, align)
    stroked(pen, color, 0.7)
    pen.line(x + (-4 if align == "left" else 4), y - 3.5, to_x, to_y)
    filled(pen, color)
    pen.circle(to_x, to_y, 1.5)


def ruler(pen: Graphics) -> None:
    long = MM / 2
    stroked(pen, INKED, 1)
    pen.line(WIDE - 8 - long, HIGH - 6, WIDE - 8, HIGH - 6)
    for x in (WIDE - 8 - long, WIDE - 8):
        pen.line(x, HIGH - 9, x, HIGH - 3)
    words(pen, "½ mm", WIDE - 14 - long, HIGH - 3, 9.5, ASH, align="right")


X = np.linspace(0, WIDE, 700)


def type_(pen: Graphics) -> None:
    """A stroke of a letter, driven in: the sheet gives way under it and the ink goes to its sides."""
    middle, half, bite, top = 165, 46, 24, 100
    under = np.abs(X - middle)
    sunk = bite * (1 - smooth((under - half) / 17))
    rim = -7 * np.exp(-((under - half - 14) / 9) ** 2)
    face = top + sunk + rim + grain(X) * np.clip((under - half) / 14, 0.10, 1)
    field(pen, X, face, np.full_like(X, top + SHEET) + 0.42 * sunk, PULP)
    on = (under < half + 13)
    thick = 2.4 + 6.4 * np.exp(-((under - half - 3) / 5) ** 2)
    field(pen, X[on], (face - thick)[on], face[on] + 1.2, INKED)
    lift = 40
    filled(pen, LEAD)
    pen.polygon([(middle - half, top + bite - lift), (middle + half, top + bite - lift), (middle + half + 17, 14), (middle - half - 17, 14)])
    field(pen, np.array([middle - half, middle + half]), np.array([top + bite - lift - 1] * 2), np.array([top + bite - lift + 2.2] * 2), INKED)
    named(pen, "type, just lifted", 238, 26, middle + half + 9, 36)
    named(pen, "ink squeezed out", 238, 70, middle + half + 6, top + 11)
    named(pen, "the bite", 88, 70, middle - half - 10, top + 2, "right")
    words(pen, "cotton", 12, top + 34, 10.5, INKED, 500)


def die(pen: Graphics) -> None:
    """A hot die through a web, in a glass: the film is broken where the die ends, and bridges what is low between."""
    middle, half, top = 150, 62, 118
    face = top + grain(X, 1.7)
    field(pen, X, face, np.full_like(X, top + SHEET), PULP)
    under = np.abs(X - middle) < half
    level = top - 1.6
    # The size flows down as far as it is hot, and the metal is held up by it.
    field(pen, X[under], np.full(int(under.sum()), level - 5.5), np.minimum(face, level + 3.4)[under] + 0.5, "#b9a98a")
    field(pen, X[under], np.full(int(under.sum()), level - 10), np.full(int(under.sum()), level - 5.5), GOLD)
    away = np.maximum(np.abs(X - middle) - half, 0)
    lifted = level - 10 - 0.30 * np.maximum(away - 1.5, 0) - np.where(away > 0, 1.5, 0)
    for below, above, color in ((0, 3, "#efd9a2"), (3, 5, INKED), (5, 13, "#b8c4cc")):
        field(pen, X, lifted - above, lifted - below, color)
    for side in (away > 1.5,):
        for part in (side & (X < middle), side & (X > middle)):
            field(pen, X[part], lifted[part], lifted[part] + 4.5, GOLD)
            field(pen, X[part], lifted[part] + 4.5, lifted[part] + 9, "#b9a98a")
    bottom = level - 23.4
    filled(pen, BRASS)
    pen.polygon([(middle - half, bottom), (middle + half, bottom), (middle + half + 14, 10), (middle - half - 14, 10)])
    words(pen, "die, 105°", middle, 40, 10.5, INKED, 500, "center")
    for said, y, to in (("carrier", 14, -9), ("release", 26, -4), ("lacquer", 38, -1.5), ("aluminium", 50, 2.2), ("size", 62, 6.8)):
        at = 230 + (y - 14) * 0.40
        named(pen, said, 264, y, at, float(np.interp(at, X, lifted)) + to)
    named(pen, "a valley, bridged", 86, HIGH - 8, 133, 124, "right")


def counter(pen: Graphics) -> None:
    """The sheet between two shapes that fit but for its own thickness: its shoulder is as wide as the gap leaves it."""
    middle, half, high = 158, 58, 33
    def rise(soft: float, edge: float):
        return high * (1 - smooth((np.abs(X - middle) - edge) / soft))

    sheet_top = 92 - rise(30, half - 8) + 0.5 * grain(X, 0.8) * (np.abs(np.abs(X - middle) - half - 4) > 14)
    sheet_foot = 92 + SHEET - rise(30, half - 14)
    field(pen, X, np.full_like(X, 4), 84 - rise(22, half - 1) - 5, "#4b463d")
    field(pen, X, 98 + SHEET - rise(22, half - 16) + 5, np.full_like(X, HIGH - 14), BRASS)
    field(pen, X, sheet_top, sheet_foot, PULP)
    words(pen, "counter", 12, 24, 10.5, "#f4eee1", 500)
    words(pen, "sheet", middle, 88, 10.5, INKED, 500, "center")
    words(pen, "die", 12, HIGH - 22, 10.5, INKED, 500)
    named(pen, "shoulder", 262, 56, middle + half + 12, 76, color="#f4eee1")


def leaf(pen: Graphics) -> None:
    """Gesso in a cushion, clay over it, and gold too thin to draw, lapped and torn, with a point struck into it at the last."""
    middle, half, top = 158, 104, 128
    dome = np.sqrt(np.clip(1 - (np.abs(X - middle) / half) ** 2.6, 0, 1))
    point = 10 * np.exp(-((X - 206) / 5.5) ** 2)
    on = np.abs(X - middle) <= half
    gesso, clay, gold = top - 44 * dome + point, top - 52 * dome + point, top - 53.5 * dome + point
    field(pen, X, top + grain(X, 2.4) * (~on + 0.15 * on), np.full_like(X, top + SHEET), PULP)
    field(pen, X[on], gesso[on], np.full(int(on.sum()), top + 1), GESSO)
    field(pen, X[on], clay[on], gesso[on], CLAY)
    for left, right, lift in ((56, 128, 0), (120, 176, 2.6), (184, 260, 0)):
        some = (X >= left) & (X <= right)
        line(pen, X[some], gold[some] - lift - 0.8, GOLD, 2.6)
    named(pen, "lap", 96, 36, 124, float(np.interp(124, X, gold)) - 3, "right")
    named(pen, "tear", 188, 36, 180, float(np.interp(180, X, gold)))
    named(pen, "point", 232, 50, 206, float(np.interp(206, X, gold)) - 2)
    words(pen, "gesso", middle, 116, 10.5, INKED, 500, "center")
    named(pen, "red clay", 284, 88, 247, float(np.interp(247, X, clay)) + 5)


CUTS = [
    (type_, "Type", "The sheet gives way and its edge turns down with it. Ink is pushed to the sides, where it lies thicker and spreads."),
    (die, "A hot die", "Heat goes through the web to the size, which melts and sticks. The film tears at the edge of the die, and bridges what is narrow. The films are drawn far too thick."),
    (counter, "A die and its counter", "Nothing is added. The sheet is as thick as before, and has a shoulder as wide as the gap lets it."),
    (leaf, "Leaf", "Gold is a ten-thousandth of a millimetre, and is drawn over a hundred times too thick. What is seen as relief is the gesso."),
]


def cuts():
    def one(draw):
        def drawing(pen: Graphics) -> None:
            draw(pen)
            ruler(pen)
        return drawing

    return kit.comparison(*(box(canvas(one(draw), width=WIDE, height=HIGH), text(name, classes="small"), text(said, classes="caption"), gap=5) for draw, name, said in CUTS))
