"""The pictures of the sheet, each drawn once as an outline: it is what is filled, and what the type keeps clear of.

The whale is cut as a block of end-grain wood is. The block prints black and what is cut away is white: lines along
the body that swell where light falls on it, lines across them where it turns into its shade, and folds left black.
"""

from functools import cache
from math import cos, exp, hypot, pi, sin

from sigil import Path, Transform, brush, paths, shapes
from sigil.motion import noise, smoothstep

# A sperm whale that swims to the left, corner by corner, round from the top of its snout. Each part is a smooth curve
# through its points, and two parts meet in a corner.
BACK = [(14, 62), (18, 34), (40, 20), (120, 13), (205, 11), (290, 11), (360, 17), (430, 23), (492, 24), (524, 13), (548, 17), (572, 32), (590, 33),
        (606, 43), (624, 45), (642, 56), (662, 60), (690, 74), (726, 92), (758, 102)]
FAR_FLUKE = [(758, 102), (786, 84), (806, 50), (838, 14), (880, -14), (912, -22)]
FAR_EDGE = [(912, -22), (898, 8), (890, 44), (876, 78), (850, 104)]
NEAR_EDGE = [(850, 104), (880, 116), (906, 146), (924, 188), (934, 236)]
NEAR_FLUKE = [(934, 236), (900, 226), (858, 206), (822, 178), (792, 150), (762, 136)]
BELLY = [(762, 136), (716, 146), (664, 158), (600, 178), (530, 196), (468, 206), (420, 211)]
FLIPPER = [(420, 211), (424, 236), (412, 262), (390, 274), (372, 262), (356, 238), (342, 211)]
THROAT = [(342, 211), (312, 205), (284, 198), (256, 192)]
JAW = [(256, 192), (200, 196), (140, 199), (84, 198), (58, 190)]
GAPE = [(58, 190), (100, 184), (150, 182), (200, 180), (238, 172)]
LIP = [(238, 172), (190, 170), (130, 164), (74, 154), (38, 146)]
SNOUT = [(38, 146), (24, 128), (16, 96), (14, 62)]
MIDDLE, EYE = (470, 110), (268, 152)

# What the lines of the cut run between, from the snout to the root of the tail: the back, and the under edge as it
# would be with neither flipper nor jaw.
UNDER = [(14, 62), (18, 110), (38, 144), (74, 154), (130, 165), (190, 175), (238, 186), (284, 198), (342, 208), *BELLY[::-1]]


def joined(*parts) -> Path:
    """One closed outline of curves that meet in corners."""
    runs = [shapes.curve(part).to_svg() for part in parts]
    return Path.from_svg(runs[0] + "".join("L" + run[1:] for run in runs[1:]) + "Z")


@cache
def whale() -> Path:
    return joined(BACK, FAR_FLUKE, FAR_EDGE, NEAR_EDGE, NEAR_FLUKE, BELLY, FLIPPER, THROAT, JAW, GAPE, LIP, SNOUT)


@cache
def edges(steps: int = 150) -> list:
    """The back and the under edge at so many places along the body, side by side."""
    found = []
    for points in (BACK, UNDER):
        curve = shapes.curve(points)
        long = curve.length()
        found.append([curve.point_at_length(long * at / steps)[:2] for at in range(steps + 1)])
    return list(zip(*found))


def on_body(along: float, round_it: float) -> tuple[float, float]:
    """A place on the skin: how far along from the snout, and how far round from the back to the belly, each from 0 to 1.

    The body is round, so even steps about it come closer together towards either edge.
    """
    rows = edges()
    at = min(along * (len(rows) - 1), len(rows) - 1.001)
    (back, under), (back_on, under_on), part = rows[int(at)], rows[int(at) + 1], at % 1
    down = (1 - cos(pi * round_it)) / 2
    x, y = ((1 - down) * (a + (c - a) * part) + down * (b + (d - b) * part) for a, b, c, d in zip(back, under, back_on, under_on))
    return x, y


def lit(along: float, round_it: float) -> float:
    """How much light a place on the skin has, from 0 to 1: most high on the flank, some of it again low on the belly."""
    high = smoothstep(0.02, 0.24, round_it) * (1 - smoothstep(0.26, 0.7, round_it))
    ends = smoothstep(0.015, 0.13, along) * (1 - 0.5 * smoothstep(0.72, 1, along))
    # The case of the head ends in a hollow, and behind it the skin is folded like a dried plum's.
    hollow = 1 - 0.85 * exp(-((along - 0.375 - 0.05 * sin(2.4 * round_it)) / 0.011) ** 2)
    fold = 0.74 + 0.26 * sin(95 * along + 5 * round_it) if along > 0.41 else 1
    x, y = on_body(along, round_it)
    socket = smoothstep(11, 26, hypot((x - EYE[0]) * 0.8, y - EYE[1]))
    return high * ends * hollow * fold * socket


@cache
def cut(lines: int = 44) -> list[Path]:
    """All that is cut away of the block, as outlines to fill in the colour of the paper."""
    found = []

    def strokes(places, light, widest, seed):
        """A line through the places, as wide as each is light, let go of wherever the graver lifts."""
        run, widths = [], []
        for order, place in enumerate([*places, None]):
            wide = 0 if place is None else widest * light(order) * (0.86 + 0.28 * noise((order * 0.31, seed), 0, 1))
            if wide > 0.24:
                run.append(place)
                widths.append(wide)
            elif run:
                if len(run) > 2:
                    found.append(brush.ribbon(Path.polygon(run, closed=False), [0.2, *widths[1:-1], 0.2]))
                run, widths = [], []

    for line in range(1, lines):
        round_it = line / lines
        steps = [step / 150 for step in range(3, 150)]
        # Every other line stops where the body narrows, or they would run together at the tail.
        stop = 1 if line % 2 == 0 else 0.86 + 0.06 * noise(line * 1.7, 0, 1)
        strokes([on_body(step, round_it) for step in steps],
                lambda order: lit(steps[order], round_it) * (steps[order] < stop) * (noise((steps[order] * 26, line * 7.3), 0, 1) > 0.14), 2.5, line)
    # Across the lines, where the flank turns under, each let in between the last of them as far as it likes.
    for step in range(15, 146):
        first = 0.56 + 0.09 * noise(step * 2.3, 0, 1) + 0.07 * (step % 2)
        rounds = [first + place * (0.945 - first) / 17 for place in range(18)]
        strokes([on_body(step / 150 + 0.016 * (turn - 0.7), turn) for turn in rounds],
                lambda order: 0.42 * sin(pi * (order + 0.6) / 18) * (0.6 if step > 110 else 1) * smoothstep(12, 24, hypot(
                    on_body(step / 150, rounds[order])[0] - EYE[0], on_body(step / 150, rounds[order])[1] - EYE[1])), 2.4, step)
    return found


def leaf(front, rear, count: int, seed: int) -> list[Path]:
    """White lines from the root of a fluke or a fin out to its edge, between the curve it leads with and the one it trails."""
    first, last = shapes.curve(front), shapes.curve(rear)
    found = []
    for line in range(1, count):
        share = line / count
        places = []
        for step in range(3, 19):
            at = step / 20
            (x0, y0), (x1, y1) = (curve.point_at_length(curve.length() * at)[:2] for curve in (first, last))
            places.append((x0 + (x1 - x0) * share, y0 + (y1 - y0) * share))
        light = 2.1 * (1 - share) ** 0.7
        found.append(brush.ribbon(Path.polygon(places, closed=False), [0.2, *(light * sin(pi * step / 15) ** 0.5 * noise((step * 0.4, line + seed), 0.7, 1.1) for step in range(1, 15)), 0.2]))
    return found


@cache
def details() -> tuple[list[Path], list[Path]]:
    """What is cut besides, and what stands black by itself: the flukes and the fin, the jaw, the eye, old scars, and the teeth."""
    x, y = EYE
    white = [*leaf(FAR_FLUKE, FAR_EDGE[::-1], 9, 3), *leaf(NEAR_FLUKE[::-1], NEAR_EDGE, 9, 40),
             *leaf([(420, 200), *FLIPPER[1:4]], [(346, 200), *FLIPPER[-2:3:-1], (390, 274)], 8, 70),
             brush.ribbon(shapes.curve(JAW[1:]).transformed((1, 0, 0, 1, 0, -5)), [0.3, 2.2, 2.2, 1.4, 0.3]),
             brush.ribbon(shapes.curve([(x - 10, y + 2), (x - 3, y - 4), (x + 5, y - 2), (x + 10, y + 3)]), [0.3, 1.8, 1.6, 0.3]),
             brush.ribbon(shapes.curve([(x - 8, y + 4), (x, y + 5.5), (x + 9, y + 5)]), [0.3, 1.1, 0.3]),
             brush.ribbon(shapes.curve([(x - 15, y - 7), (x - 2, y - 11), (x + 15, y - 5)]), [0.2, 1.3, 0.2]),
             Path.circle(x + 1, y + 0.6, 1.4)]
    # A squid leaves rings, and a tooth of another whale a pair of long lines.
    for a, b, radius in ((66, 118, 4.2), (80, 126, 3.4), (92, 134, 4), (108, 138, 2.8)):
        white.append(paths.subtract(Path.circle(a, b, radius), Path.circle(a, b, radius - 1)))
    for points in ([(150, 128), (190, 122), (228, 128)], [(156, 136), (192, 131), (222, 136)]):
        white.append(brush.ribbon(shapes.curve(points), [0.2, 1.5, 1.2, 0.2]))
    gum = shapes.curve(GAPE)
    teeth = []
    for tooth in range(15):
        at, down, _ = gum.point_at_length(12 + tooth * 9.6)
        teeth.append(Path.polygon([(at - 2.3, down + 1), (at + 0.4, down - 6.5), (at + 2.3, down + 1)]))
    return white, teeth


@cache
def tail() -> tuple[Path, list[Path]]:
    """The flukes of a whale that goes down, seen from behind, and what is cut in them: a hundred units to either side, 170 deep."""
    lead, trail = [(12, 96), (24, 72), (52, 48), (82, 34), (100, 14)], [(100, 14), (78, 6), (48, 8), (22, 16), (0, 34)]
    stock = [(30, 170), (20, 146), (13, 120), (12, 96)]
    half = [shapes.curve(part) for part in (stock, lead, trail)]
    outline = Path.from_svg(half[0].to_svg() + "".join("L" + run.to_svg()[1:] for run in half[1:]) + "".join(
        "L" + run.reversed().transformed((-1, 0, 0, 1, 0, 0)).to_svg()[1:] for run in half[::-1]) + "Z")
    cuts = leaf([(6, 118), *lead[1:]], [(0, 34), (22, 20), (48, 13), (78, 11), (100, 14)], 11, 5)
    cuts += [cut.transformed((-1, 0, 0, 1, 0, 0)) for cut in cuts]
    for line in range(1, 8):
        across = (line - 4) * 6.4
        cuts.append(brush.ribbon(shapes.curve([(across * 1.05, 164), (across * 0.62, 132), (across * 0.42, 112 - abs(across) * 0.5)]), [0.3, 2.2 - 0.2 * line, 0.2]))
    return outline, cuts


def set_down(paths_of: tuple[Path, ...], width: float, turn: float = 0) -> tuple[list[Path], float, float]:
    """Paths turned together by a share of a whole turn and brought to a scale of ``width`` to 1000, the first with its corner at 0.

    With them is how wide and how high the first of them then is.
    """
    turned = Transform.rotate(turn * 2 * pi) @ Transform.scale(width / 1000)
    x, y, wide, high = paths_of[0].transformed(turned).bounds()
    whole = Transform.translate(-x, -y) @ turned
    return [path.transformed(whole) for path in paths_of], wide, high


@cache
def sounding(width: float, turn: float) -> tuple[list[Path], float, float]:
    """The whale and everything cut in it: the outline, the white, the black over the white."""
    white, black = Path(), Path()
    for part in [*cut(), *details()[0]]:
        white.extend(part)
    for part in details()[1]:
        black.extend(part)
    return set_down((whale(), white, black), width, turn)
