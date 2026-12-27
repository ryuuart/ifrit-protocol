"""Where the strokes of the picture go: a wheat field that runs to one point under a gilded sun, a ditch, ploughed land and poplars.

Each function answers the marks of one pass, in units of the panel, and each
mark says how much it holds of the paints that its pass names, in their order.
"""

from collections.abc import Callable
from math import atan2, cos, hypot, pi, sin, tau

import numpy as np

from sigil import Path

from painted_fields.laying import Mark, bowed

WIDE, HIGH, BARE = 1600, 1000, 30               # the panel, and the wood left bare round it
FIRST, STEP = 30, 40                            # where the first coat ends at the left, and how much further in each after it ends
WHOLE = FIRST + 5 * STEP                        # from here on every coat lies
AWAY = 1020, 372                                # the point that everything on the ground runs to
SUN, ROUND = (1180, 190), 62
FIRST_SUN = 1030, 226                          # where it was drawn at first, before it was moved


def ends(coat: int) -> float:
    return FIRST + coat * STEP


def ditch(y: float) -> tuple[float, float]:
    """The middle of the ditch at a height of the picture, and half of how wide it is."""
    down = y - AWAY[1]
    return AWAY[0] + 0.6 * down, 1.5 + 0.062 * down


def horizon(x: float) -> float:
    return AWAY[1] + 4 * sin(x / 170)


def furrow(x: float, y: float) -> float:
    """The way to the vanishing point."""
    return atan2(AWAY[1] - y, AWAY[0] - x)


def path(*points, bend: float = 0.0) -> np.ndarray:
    (x, y), (to_x, to_y) = points
    return bowed((x + to_x) / 2, (y + to_y) / 2, atan2(to_y - y, to_x - x), hypot(to_x - x, to_y - y), bend)


def numbered(first: int, made) -> list[Mark]:
    return [mark._replace(seed=first + at) for at, mark in enumerate(made)]


def coats(first: int, coat: int, apart: float, crossed: bool = True) -> Callable[[], list[Mark]]:
    """Long strokes from side to side over the panel, and then from top to foot."""
    def made():
        chance = np.random.default_rng(first)
        left, right, top, foot = ends(coat), WIDE - BARE, BARE, HIGH - BARE
        for y in np.arange(top + apart / 2, foot, apart):
            yield Mark(path((left + chance.uniform(-4, 4), y), (right + chance.uniform(-5, 5), y + chance.uniform(-6, 6))), 0)
        if crossed:
            for x in np.arange(left + apart * 0.62, right - apart * 0.3, apart):
                yield Mark(path((x, top + chance.uniform(-4, 4)), (x + chance.uniform(-5, 5), foot + chance.uniform(-5, 5))), 0, load=0.8)
    return lambda: numbered(first, made())


def drawing() -> list[Mark]:
    """The underdrawing: the horizon, the furrows, the ditch, the trees, the cloud, and the sun, which was first drawn lower and to the left."""
    lines, left = [], ends(2)
    chance = np.random.default_rng(300)
    lines.append(np.array([(x, horizon(x)) for x in np.arange(left, WIDE - BARE, 1.0)]))
    for to_x in (-2600, -1500, -820, -330, 60, 400, 700, 960):
        start = 0.04
        full = path((AWAY[0] + start * (to_x - AWAY[0]), AWAY[1] + start * (HIGH - BARE - AWAY[1])), (to_x, HIGH - BARE), bend=0.008)
        lines.append(full[full[:, 0] > left])
    for side in (-1, 1):
        lines.append(np.array([(ditch(y)[0] + side * ditch(y)[1], y) for y in np.arange(384, HIGH - BARE, 1.0)]))
    for x, foot, high in TREES:
        turn = np.linspace(-pi / 2, 1.5 * pi, 90)
        lines.append(np.stack([x + 0.11 * high * np.cos(turn), foot - high * (0.5 - 0.5 * np.sin(-turn))], -1))
    turn = np.linspace(0, tau, 220)
    lines.append(np.stack([SUN[0] + ROUND * np.cos(turn), SUN[1] + ROUND * np.sin(turn)], -1))
    for radius in (48, 51):
        lines.append(np.stack([FIRST_SUN[0] + radius * np.cos(turn), FIRST_SUN[1] + radius * np.sin(turn + 0.05)], -1))
    for turn in np.arange(0, tau, tau / 14):
        lines.append(np.stack([FIRST_SUN[0] + np.linspace(60, 84, 24) * cos(turn), FIRST_SUN[1] + np.linspace(60, 84, 24) * sin(turn)], -1))
    along = np.linspace(0, 1, 300)
    for up, bulge in ((96, 9), (188, 7)):
        lines.append(np.stack([560 + 560 * along, up + 70 * along + bulge * np.abs(np.sin(along * 26)) * np.sin(pi * along)], -1))
    return numbered(3000, (Mark(line, 0, size=chance.uniform(0.8, 1.3), load=1.6) for line in lines if len(line) > 4))


def dead() -> list[Mark]:
    """The first colours: broad, lean, and no more than where each thing is to be."""
    chance = np.random.default_rng(400)

    def made():
        for y in np.arange(44, 372, 38):
            for x in np.arange(ends(4) + 110, WIDE, 180):
                x += chance.uniform(-30, 30)
                yield Mark(bowed(x, y, chance.normal(0, 0.12), min(250, 2 * (x - ends(4))), chance.normal(0, 0.04)), 0, load=0.42, parts=(0.85, 0.15, 0, 0))
        for y in np.arange(398, HIGH - 46, 37):
            middle, half = ditch(y)
            for x in np.arange(ends(4) + 95, WIDE - 40, 150):
                if x < middle - half:
                    x = min(x, middle - half - 90)
                    yield Mark(bowed(x, y, chance.normal(0, 0.1), 200, 0), 0, load=0.42, parts=(0.12, 0, 0.88, 0.05))
                else:
                    x = max(x + chance.uniform(-40, 40), middle + half + 112)
                    yield Mark(bowed(x, y, 0.06, 230, 0), 0, load=0.42, parts=(0, 0.3, 0.15, 0.7))
    return numbered(4000, made())


def sky() -> list[Mark]:
    """Short strokes, wet into wet, that lie along the wind and bend round the sun."""
    chance, made = np.random.default_rng(500), []
    for y in np.arange(38, 366, 16.0):
        for x in np.arange(WHOLE + 34, WIDE - 10, 58.0):
            x, y_here = x + chance.uniform(-26, 26), y + chance.uniform(-9, 9)
            from_sun = hypot(x - SUN[0], 1.15 * (y_here - SUN[1]))
            if from_sun < ROUND + 9:
                continue
            near = np.exp(-((from_sun - ROUND) / 95) ** 2)
            wind = 0.34 * sin(x / 150 + y_here / 85) - 0.08
            round_it = atan2(y_here - SUN[1], x - SUN[0]) + pi / 2
            round_it = (round_it - wind + pi / 2) % pi - pi / 2 + wind
            angle = wind + (round_it - wind) * min(1, 1.4 * near) + chance.normal(0, 0.09)
            deep = np.clip(1 - y_here / 390, 0, 1) ** 1.3
            blue = np.clip(0.03 + 0.34 * deep + chance.normal(0, 0.1) + 0.1 * sin(x / 95 - y_here / 38), 0.015, 0.8) * (1 - near) ** 4
            yellow = 0.45 * near ** 1.3 + 0.05 * (chance.random() < 0.2)
            long = chance.uniform(62, 118) * (1 - 0.35 * near)
            x = max(x, WHOLE + long / 2)
            made.append((chance.random(), Mark(bowed(x, y_here, angle, long, chance.normal(0.03, 0.05) + 0.09 * near), 0,
                                               size=chance.uniform(0.75, 1.15) * (1 - 0.3 * near), load=chance.uniform(0.75, 1.1),
                                               parts=(blue, 1 - blue - yellow * 0.6, yellow))))
    # Those at the left first and at random after, so that none lies in a row.
    return numbered(5000, (mark for _, mark in sorted(made, key=lambda each: each[0])))


def cloud() -> list[Mark]:
    """White lead put on with the knife, in heaps that lean on one another."""
    chance = np.random.default_rng(600)
    heaps = [(610, 196, -0.1, 120, 1.0), (700, 178, -0.42, 110, 1.05), (770, 140, -0.3, 105, 1.1), (850, 112, 0.05, 120, 1.15), (930, 128, 0.42, 110, 1.0),
             (985, 168, 0.38, 100, 0.9), (690, 206, 0.02, 150, 0.8), (800, 184, -0.12, 135, 1.1), (900, 172, 0.12, 135, 1.05), (840, 210, 0.03, 170, 0.8),
             (985, 206, 0.03, 130, 0.7), (760, 164, -0.5, 80, 0.8), (880, 136, 0.3, 80, 0.8), (1050, 214, 0.05, 70, 0.55), (545, 214, 0, 70, 0.55),
             (420, 120, -0.12, 90, 0.6), (480, 108, 0.05, 95, 0.55), (1390, 118, -0.08, 100, 0.55), (1465, 108, 0.08, 90, 0.5)]
    return numbered(6000, (Mark(bowed(x, y, angle + chance.normal(0, 0.05), long, chance.normal(0, 0.05)), 0, size=size,
                                load=chance.uniform(0.85, 1.15), parts=(1, 0.004 + 0.03 * (y > 180), 0.012 + 0.025 * (y < 150)))
                           for x, y, angle, long, size in heaps))


def hills() -> list[Mark]:
    chance = np.random.default_rng(700)

    def made():
        for layer, (rise, blue) in enumerate(((34, 0.34), (17, 0.2))):
            for x in np.arange(WHOLE + 26, WIDE - 20, 27):
                x += chance.uniform(-8, 8)
                top = rise * (0.62 + 0.38 * sin(x / 128 + 2.2 * layer)) + 5
                for up in np.arange(2, top, 11):
                    yield Mark(bowed(x, horizon(x) - up, -0.22 * cos(x / 128 + 2.2 * layer) + chance.normal(0, 0.06), chance.uniform(38, 62),
                                     chance.normal(0.03, 0.03)), 0, size=0.5, load=chance.uniform(0.7, 1),
                               parts=(blue + chance.uniform(-0.08, 0.08), 0.5 - blue + chance.uniform(-0.12, 0.12), 0.32 + 0.12 * layer, 0.06 * layer))
    return numbered(7000, made())


def wheat() -> list[Mark]:
    """Short thick strokes that follow the furrows, small far off and long before one's feet, in rows of light and shade."""
    chance, made, y = np.random.default_rng(800), [], 384.0
    while y < HIGH - 12:
        down = (y - AWAY[1]) / 628
        long, size = 13 + 74 * down ** 0.85, 0.24 + 0.74 * down ** 0.9
        middle, half = ditch(y)
        for x in np.arange(WHOLE + 8, middle - half - 6, 27 * size):
            x, at = x + chance.normal(0, 7 * size), y + chance.uniform(-0.3, 0.3) * long
            to_edge = middle - half - 4 - x
            if to_edge < 0 or x - 0.35 * long < WHOLE:
                continue
            along = furrow(x, at)
            row = sin(5.4 * (x - AWAY[0]) / (at - AWAY[1] + 14) + 0.5 * sin(x / 210))
            # The nearer, the more the ears stand and lean with the wind.
            stands = -1.28 + 0.34 * sin(x / 190 + at / 130)
            share = np.clip(0.15 + 0.75 * down + chance.normal(0, 0.2), 0, 1)
            along = (along - stands + pi / 2) % pi - pi / 2 + stands
            angle = along + (stands - along) * share + chance.normal(0, 0.13)
            light = np.clip(0.55 + 0.4 * row + chance.normal(0, 0.2), 0, 1)
            green = 0.35 * (chance.random() < 0.07 + 0.12 * (row < -0.4))
            made.append((at + chance.uniform(-0.2, 0.2) * long, Mark(
                bowed(x, at, angle, long * chance.uniform(0.75, 1.3), chance.normal(0, 0.07)), 0, size=size * chance.uniform(0.7, 1.2),
                load=chance.uniform(0.75, 1.15),
                parts=(0.3 + 0.7 * light, 0.6 - 0.5 * light, 0.3 * (1 - light) ** 2, 0.5 * light ** 2 + 0.03, green))))
        y += 0.36 * long
    return numbered(8000, (mark for _, mark in sorted(made, key=lambda each: each[0])))


def land(first: int, across: bool) -> Callable[[], list[Mark]]:
    """The ploughed field: dark ridges that run to the vanishing point, or a dry brush drawn across them."""
    chance = np.random.default_rng(first)

    def ridges():
        # They end along the foot of the picture and then up its right side, ever closer.
        ends_at, up = [(to_x, HIGH - BARE) for to_x in np.arange(1420, WIDE - BARE, 60)], HIGH - BARE
        while up > AWAY[1] + 22:
            ends_at.append((WIDE - BARE, up))
            up -= 8 + 0.1 * (up - AWAY[1])
        for at, (to_x, to_y) in enumerate(ends_at):
            # Every other one starts further out, for there is no room for all where they meet.
            near = (0.03, 0.2, 0.09, 0.2)[at % 4]
            whole = path((AWAY[0] + near * (to_x - AWAY[0]), AWAY[1] + near * (to_y - AWAY[1])), (to_x, to_y))
            whole = whole[[x > sum(ditch(y)) + 3 for x, y in whole]]
            # Laid in lengths, for no brush holds enough to run the whole way.
            for start in range(0, len(whole) - 20, 120):
                part = whole[start:start + 135]
                far = hypot(part[:, 0].mean() - AWAY[0], part[:, 1].mean() - AWAY[1]) / 700
                yield Mark(part, 0, size=0.16 + 1.15 * far * (0.35 + 0.65 * abs(sin(atan2(to_y - AWAY[1], to_x - AWAY[0])))),
                           parts=(0.75 + chance.uniform(-0.15, 0.15), 0.12, 0.13))

    def dragged():
        # Across the furrows and round the point they run to, so that it breaks on each.
        far = 60.0
        while far < 850:
            down = far / 700
            for turn in np.arange(0.1 + chance.uniform(0, 0.12), 1.05, 0.11 + 5 / far):
                x, y = AWAY[0] + far * cos(turn), AWAY[1] + 8 + far * sin(turn)
                long = (30 + 150 * down) * chance.uniform(0.7, 1.2)
                if x < WIDE - BARE - 6 and y < HIGH - BARE - 6 and x > sum(ditch(y)) + 12 and y - 0.5 * long * cos(turn) > AWAY[1] + 6:
                    yield Mark(bowed(x, y, turn + pi / 2 + chance.normal(0, 0.05), long, 0.06), 0,
                               size=0.25 + 0.95 * down, load=chance.uniform(1.2, 1.9), parts=(0.98, chance.uniform(0, 0.03)))
            far += 7 + 23 * down
    return lambda: numbered(first, dragged() if across else ridges())


TREES = [(1548, 548, 318), (1452, 506, 236), (1377, 474, 178), (1318, 450, 134), (1272, 432, 102), (1236, 418, 78)]


def poplars() -> list[Mark]:
    """Commas that rise and close on a point, dark on the side away from the sun."""
    chance = np.random.default_rng(1000)

    def made():
        for x, foot, high in reversed(TREES):
            for up in np.linspace(0, 1, 22):
                for side in (-1, -0.35, 0.35, 1) if high > 120 else (-0.6, 0.6):
                    broad = 0.1 * high * sin(pi * min(1, 0.12 + 0.86 * up)) ** 0.7
                    lit = side < 0 and chance.random() < 0.6
                    long = high * chance.uniform(0.16, 0.24) * (1 - 0.4 * up)
                    yield Mark(bowed(min(x + side * broad * chance.uniform(0.7, 1), WIDE - 44), foot - high * (0.03 + 0.9 * up) - long / 4,
                                     -pi / 2 + 0.2 * side * (1 - 1.7 * up) + chance.normal(0, 0.08), long, 0.1 * side), 0,
                               size=np.clip(high / 330, 0.3, 0.8) * chance.uniform(0.7, 1), load=chance.uniform(0.8, 1.1),
                               parts=(0.5, 0.36 - 0.26 * lit, 0.22 * (not lit), 0.45 * lit + 0.02))
    return numbered(10000, made())


def water() -> list[Mark]:
    """The sky again, lengthwise and light, for a glaze to lie over."""
    chance = np.random.default_rng(1100)

    def made():
        for y in np.arange(392, HIGH, 34):
            middle, half = ditch(y)
            for aside in np.arange(-half + 4, half - 1, 9) if half > 7 else (0,):
                light = chance.uniform(0.35, 0.9)
                yield Mark(bowed(middle + aside, y, atan2(1, 0.6 + 0.062 * aside / half), 62, chance.normal(0, 0.015)), 0, size=min(0.5, half / 11),
                           load=0.75, parts=(0.16 * (1 - light) + 0.02, light, 0.06))
    return numbered(11000, made())


def stalks() -> list[Mark]:
    """Lines scratched with the wrong end of the brush where the wheat is still wet."""
    chance = np.random.default_rng(1200)

    def made():
        for _ in range(64):
            y = chance.uniform(660, 930)
            x, long = chance.uniform(WHOLE + 40, ditch(y)[0] - 90), chance.uniform(50, 120)
            yield Mark(bowed(x, y, -1.3 + 0.34 * sin(x / 190 + y / 130) + chance.normal(0, 0.12), long, chance.normal(0.05, 0.05)), 0)
    return numbered(12000, made())


def signature() -> list[Mark]:
    """The painter's name, in one hand and one line, along the middles of its letters."""
    letters = {"F": ["M1 20 L1 0 L11 0", "M1 9 L8 9"], "I": ["M1 0 L1 20"], "E": ["M11 0 L1 0 L1 20 L11 20", "M1 10 L8 10"],
               "L": ["M1 0 L1 20 L11 20"], "D": ["M1 0 L1 20", "M1 20 C15 20 15 0 1 0"], "S": ["M12 2 C4 -3 -2 6 6 9.5 C16 14 8 23 0 18"]}

    def made():
        x = 1050.0
        for letter in "FIELDS":
            for line in letters[letter]:
                drawn = Path.from_svg(line)
                points = np.array([drawn.point_at_length(at)[:2] for at in np.linspace(0, drawn.length(), max(12, int(drawn.length())))])
                yield Mark(points * (1.05, 1.05) + (x, 934), 0, size=1.1, load=2)
            x += {"I": 9, "S": 19}.get(letter, 19)
    return numbered(13000, made())
