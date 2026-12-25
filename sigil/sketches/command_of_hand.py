"""A writing master's plate: the word Aurelia, and round it one line that is a worm, its covering and a fly.

An aurelia was the word for a chrysalis. The word is written first with a
broad pen, stroke by stroke. Then a finer one comes on at the worm, goes out
from it in three great ovals, crests the word, winds the aurelia, runs back
beneath and out again through itself, and ends in four wings. The hands of a
copy-book fill the rest of the plate: verses, rules, nine figures to be
practised, and a line to be copied, which a scholar copies in his own ink.
When all is done the hand goes over the line again now and then, the ink wet
where it bears, and where it comes to the fly the wings beat twice.

A pen here is a slope, which never changes, and a breadth. How wide a stroke is
follows from the way it runs, so that all the fulls lie one way. The line is
said as wheels that turn one way or the other; an S on the line that touches
both is what joins two that turn against each other.

EDIT THESE FIRST
  WHEELS: the great line, as the middles and radii the arm goes round.
  FULL, HAIR, SLOPE: the pen.
  VERSES, RULES, COPY: what is written.
"""

import bisect
import math

import numpy as np

from sigil import Graphics, Path, motion, sketch, use_time
from sigil.elements import box, canvas, rule, span, text
from sigil.glyphs import Move
from sigil.signals import computed

WIDTH, HEIGHT = 1900, 1400
PAPER, PLATE, INK = "#efe9dc", "#ebe5d7", "#1e1c18"
EDGE, LAID, PLUMMET = "#cfc6b2", "#e3dbc9", "#b3a68c"         # the plate's mark, the wires of the mould, a ruled line
GALL, WET = "#7b5231", "#050504"                             # a scholar's ink, and ink that has not dried
PLATE_MARK = 40
HEADING, RULE_1, RULE_2, RULE_3 = 836, 882, 1094, 1236
SPINE, DIVIDE = 672, 1238
COPY_LINES, IMPRINT = (1255, 1277, 1304, 1328), 1337
SLOPE = math.radians(-45)
FULL, HAIR = 7.4, 1.15


# ---- the arm: wheels that roll into one another, and the S between two that turn against each other

def wheels(sense, laps, *keys):
    """Wheels turned one way: each key is a middle and a radius, or two radii and a tilt."""
    rows = [(k[0], k[1], k[2], k[3] if len(k) > 3 else k[2], k[4] if len(k) > 4 else 0) for k in keys]
    return sense, laps, np.array(rows, dtype=float)


def blend(rows, share):
    """The row at each share of the way through the keys, by Catmull and Rom's cubic."""
    if len(rows) == 1:
        return np.repeat(rows, len(share), axis=0)
    padded = np.concatenate([2 * rows[:1] - rows[1:2], rows, 2 * rows[-1:] - rows[-2:-1]])
    place = np.clip(share, 0, 1) * (len(rows) - 1)
    first = np.minimum(place.astype(int), len(rows) - 2)
    t = (place - first)[:, None]
    a, b, c, d = (padded[first + i] for i in range(4))
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)


def tangent(one, sense, other, other_sense):
    """Where a wheel is left, and the next met, by the line that touches both."""
    across = other[:2] - one[:2]
    reach = math.hypot(*across)
    apart = one[2] * sense - other[2] * other_sense
    if abs(apart) > reach:
        raise ValueError(f"wheels at {one[:3]} and {other[:3]} lie too close for an S between them")
    share = apart / reach
    unit = across / reach
    best = None
    for side in (1, -1):
        normal = unit * share + side * math.sqrt(1 - share ** 2) * np.array([-unit[1], unit[0]])
        if np.dot((-normal[1], normal[0]), across) > 0:
            best = normal
    return (math.atan2(sense * best[1], sense * best[0]), math.atan2(other_sense * best[1], other_sense * best[0]))


def velocity(theta, phi):
    st, ct, sp, cp = math.sin(theta), math.cos(theta), math.sin(phi), math.cos(phi)
    top = 2 + math.sqrt(2) * (st - sp / 16) * (sp - st / 16) * (ct - cp)
    return min(4.0, max(0.15, top / (3 * (1 + 0.5 * (math.sqrt(5) - 1) * ct + 0.5 * (3 - math.sqrt(5)) * cp))))


def stroke(*knots, spacing=2.4):
    """The curve METAFONT would draw through knots, each a place and a heading in degrees."""
    points = []
    for (x0, y0, a0), (x1, y1, a1) in zip(knots, knots[1:]):
        a0, a1 = math.radians(a0), math.radians(a1)
        length, chord = math.hypot(x1 - x0, y1 - y0), math.atan2(y1 - y0, x1 - x0)
        theta = (a0 - chord + math.pi) % math.tau - math.pi
        phi = (chord - a1 + math.pi) % math.tau - math.pi
        u, v = velocity(theta, phi) * length, velocity(phi, theta) * length
        t = np.linspace(0, 1, max(4, round(1.3 * length / spacing)), endpoint=False)[:, None]
        b0, b3 = np.array([x0, y0]), np.array([x1, y1])
        b1 = b0 + u * np.array([math.cos(a0), math.sin(a0)])
        b2 = b3 - v * np.array([math.cos(a1), math.sin(a1)])
        points.append((1 - t) ** 3 * b0 + 3 * (1 - t) ** 2 * t * b1 + 3 * (1 - t) * t ** 2 * b2 + t ** 3 * b3)
    points.append(np.array([knots[-1][:2]], dtype=float))
    return np.concatenate(points)


def ease(other, own, trim, turned):
    """How much of a wheel gives way to the S: less of a small one that is met from afar."""
    apart = math.hypot(*(other[:2] - own[:2]))
    return min(math.radians(trim) * min(1, 3.2 * own[2] / apart), 0.45 * turned)


def run(*groups, start=0.0, end=0.0, trim=42):
    """One line through groups of wheels: its points, and how far the hand bears on each."""
    points, press = [], []
    entry = math.radians(start)
    for index, (sense, laps, rows) in enumerate(groups):
        last = index == len(groups) - 1
        if last:
            leave, meet = math.radians(end), 0
        else:
            leave, meet = tangent(rows[-1], sense, groups[index + 1][2][0], groups[index + 1][0])
        turned = ((leave - entry) * sense) % math.tau + math.tau * laps
        head = 0 if index == 0 else ease(groups[index - 1][2][-1], rows[0], trim, turned)
        tail = 0 if last else ease(groups[index + 1][2][0], rows[-1], trim, turned)
        size = rows[:, 2:4].mean()
        count = max(24, round(turned * size / 2.4), round(turned / 0.12))
        angle = np.linspace(head, turned - tail, count)
        row = blend(rows, angle / turned)
        a = entry + sense * angle
        c, s = np.cos(np.radians(row[:, 4])), np.sin(np.radians(row[:, 4]))
        px, py = row[:, 2] * np.cos(a), row[:, 3] * np.sin(a)
        curve = np.stack([row[:, 0] + px * c - py * s, row[:, 1] + px * s + py * c], axis=1)
        if points:
            before = points[-1]
            h0 = math.degrees(math.atan2(*(before[-1] - before[-2])[::-1]))
            h1 = math.degrees(math.atan2(*(curve[1] - curve[0])[::-1]))
            join = stroke((*before[-1], h0), (*curve[0], h1))[1:-1]
            swell = np.sin(np.linspace(0, math.pi, len(join))) ** 2
            reach = np.linalg.norm(curve[0] - before[-1])
            points.append(join)
            press.append(np.linspace(press[-1][-1], np.clip(row[0, 2] / 130, .25, 1) ** .55, len(join))
                         + swell * min(.55, reach / 420))
        points.append(curve)
        press.append(np.clip((row[:, 2] + row[:, 3]) / 2 / 130, 0.12, 1) ** 0.55)
        entry = meet
    return np.concatenate(points), np.concatenate(press)


def eased(points, press, reach=22):
    """The same line by an arm that has weight: no bend begins at once. Tight work is left to the fingers."""
    walked = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    even = np.linspace(0, walked[-1], round(walked[-1] / 2.4))
    line = np.stack([np.interp(even, walked, points[:, axis]) for axis in (0, 1)], axis=1)
    press = np.interp(even, walked, press)
    span = round(3 * reach / 2.4)
    weights = np.exp(-0.5 * (np.arange(-span, span + 1) * 2.4 / reach) ** 2)
    padded = np.pad(line, ((span, span), (0, 0)), "edge")
    smooth = np.stack([np.convolve(padded[:, axis], weights / weights.sum(), "valid") for axis in (0, 1)], axis=1)
    free = np.convolve(np.pad(np.clip((press - .50) / .10, 0, 1), span, "edge"), weights / weights.sum(), "valid")
    free *= np.clip(np.minimum(even, walked[-1] - even) / 60, 0, 1)
    return line + (smooth - line) * free[:, None], press


# ---- the pen

def edges(points, press, full=FULL, hair=HAIR):
    along = np.gradient(points, axis=0)
    along /= np.maximum(np.linalg.norm(along, axis=1), 1e-9)[:, None]
    across = np.stack([-along[:, 1], along[:, 0]], axis=1)
    lie = np.abs(along[:, 0] * math.sin(SLOPE) - along[:, 1] * math.cos(SLOPE))
    width = hair + np.maximum(full * press - hair, 0) * lie ** 2.1
    return points + across * width[:, None] / 2, points - across * width[:, None] / 2


def band(left, right):
    return Path.polygon(np.concatenate([left, right[::-1]]))


# ---- the letters, in widths of a stem, y upwards from the line

STEM = 30.0
NIB = np.array([math.cos(math.radians(42)), -math.sin(math.radians(42))]) * STEM / math.cos(math.radians(42))


def swept(points, scale=1.0):
    """What a broad pen covers that is carried along points and never turned."""
    n = NIB * scale / 2
    a, b = points[:-1], points[1:]
    quads = np.stack([a - n, a + n, b + n, b - n], axis=1)
    d = b - a
    flip = d[:, 0] * n[1] - d[:, 1] * n[0] > 0
    quads[flip] = quads[flip][:, ::-1]
    return quads


def placed(x, y, knots):
    return stroke(*[(x + STEM * a, y - STEM * b, -h) for a, b, h in knots], spacing=2)


FOOT = [(.0, 1.15, -90), (.62, .36, -42), (.74, .26, 40), (1.28, .74, 42)]
MINIM = [(-.62, 4.62, -42), (0, 4.0, -78), *FOOT]
LETTERS = {
    "u": (4.35, [MINIM, [(a + 2.05, b, h) for a, b, h in MINIM]]),
    "r": (3.2, [MINIM, [(.55, 4.1, 42), (1.02, 4.62, -20), (1.7, 4.12, -44)]]),
    "e": (3.0, [[(.05, 3.8, -95), (0, 1.35, -90), (.72, .32, -30), (.85, .26, 40), (1.62, .98, 42)],
                [(.05, 3.75, 42), (.74, 4.5, -5), (1.36, 3.78, -48), (1.24, 3.5, -138), (.05, 2.42, -138)]]),
    "l": (2.3, [[(-1.0, 6.75, 42), (-.42, 7.35, -40), (0, 6.7, -82), *FOOT]]),
    "i": (2.3, [MINIM, [(-.2, 6.35, -48), (.12, 6.0, -48), (.2, 6.02, 42), (.75, 6.55, 42)]]),
    "a": (3.9, [[(.1, 3.75, -98), (0, 1.3, -90), (.66, .34, -42), (.74, .3, 40), (1.95, 1.4, 44)],
                [(.1, 3.7, 42), (.92, 4.6, 0), (1.92, 3.9, -72), (2.0, 1.15, -90), (2.62, .36, -42), (2.74, .26, 40), (3.3, .76, 42)]]),
}
CAPITAL = [
    [(-1.75, 7.9, -100), (-.75, 6.75, -6), (1.7, 6.75, -14), (3.2, 4.5, -84), (2.2, 1.7, -128)],
    [(-2.0, .3, 44), (-.4, 1.5, 0), (1.0, .75, -40), (1.7, .22, -42), (1.8, .16, 42), (2.6, .95, 46)],
    [(6.1, 9.0, 226), (4.75, 6.6, -108), (4.95, 3.4, -86), (4.75, 1.2, -92), (5.4, .34, -42), (5.5, .26, 40), (6.2, .9, 44)],
    [(3.0, 3.95, 0), (4.7, 3.95, 0)],
]


def word(x, y):
    parts = [placed(x, y, k) for k in CAPITAL]
    x += STEM * 7.5
    for letter in "urelia":
        advance, knots = LETTERS[letter]
        parts += [placed(x, y, k) for k in knots]
        x += STEM * advance
    return parts


WORD = word(566, 520)


# ---- the line

FLY = 1716, 306, 116


WORM = [(262 + 21 * i, 418 - 34 * math.sin(math.pi * i / 8), 9 + 12 * math.sin(math.pi * (.1 + .8 * i / 8)),
         14 + 19 * math.sin(math.pi * (.1 + .8 * i / 8)), 12) for i in range(9)]
PUPA = [(1478 + 5 * math.sin(i), 345 + 40 * i, r, max(r * .35, 9), -9)
        for i, r in enumerate((13, 44, 60, 66, 62, 52, 38, 22, 10))]
#: Which way each wheel is turned, how often more than it must be, and its middles and radii.
WHEELS = [
    (1, 9, [(362, 427, 179), (396, 332, 184), (289, 433, 217), (388, 377, 281)]),
    (-1, 2, [(761, 165, 66), (773, 207, 133), (776, 244, 72), (839, 231, 89)]),
    (1, 2, [(985, 184, 60), (904, 211, 142), (1057, 211, 121), (1079, 219, 67)]),
    (-1, 2, [(1210, 214, 45), (1140, 200, 97), (1283, 183, 103), (1253, 197, 52)]),
    (1, 1, [(1390, 191, 42), (1371, 156, 111), (1489, 157, 57)]),
    (-1, 13, []),
    (1, 2, [(1379, 696, 91), (1289, 712, 103), (1233, 683, 97), (1282, 699, 78)]),
    (-1, 2, [(1114, 679, 75), (1126, 663, 122), (1041, 696, 108), (1044, 660, 48)]),
    (1, 2, [(906, 701, 42), (915, 669, 100), (808, 717, 95), (817, 693, 60)]),
    (-1, 1, [(704, 702, 50), (685, 660, 113), (697, 668, 57)]),
    (1, 0, [(1254, 679, 49)]),
    (-1, 0, [(748, 698, 50)]),
    (1, 0, [(1207, 706, 42)]),
    (-1, 0, [(1637, 665, 128)]),
]


def line(rows=WHEELS):
    drawn = [[*WORM, (424, 424, 46), *keys] if index == 0 else keys or PUPA for index, (_, _, keys) in enumerate(rows)]
    return run(*(wheels(sense, laps, *keys) for (sense, laps, _), keys in zip(rows, drawn)), start=200, end=-8)


def fly(x, y, size, open=1.0):
    """The wings in one line: right upper, left upper, right lower, left lower, thrice, each time less."""
    knots = [(0, -.02, 60)]
    for turn, reach in enumerate((1, .72, .46)):
        lift = .05 * turn
        upper = [(.60, .80, 30), (1.02, .74, -75), (.66, .26, -160)]
        lower = [(.30, -.66, -28), (.70, -.58, 58), (.55, -.16, 158)]
        for half in (upper, lower):
            rise = .06 - lift if half is upper else -.08 + lift
            knots += [(a * reach, b * reach, h) for a, b, h in half]
            knots.append((0, rise, 180))
            knots += [(-a * reach, b * reach, -h) for a, b, h in half[::-1]]
            knots.append((0, 0, -58) if half is upper else (0, .02 * turn, 58))
    return stroke(*[(x + size * open * a, y - size * b,
                     math.degrees(math.atan2(-math.sin(math.radians(h)), open * math.cos(math.radians(h)))))
                    for a, b, h in knots], spacing=2)


def join(points, press, more, bear):
    h0 = math.degrees(math.atan2(*(points[-1] - points[-2])[::-1]))
    h1 = math.degrees(math.atan2(*(more[1] - more[0])[::-1]))
    link = stroke((*points[-1], h0), (*more[0], h1))[1:-1]
    return (np.concatenate([points, link, more]),
            np.concatenate([press, np.linspace(press[-1], bear, len(link)), np.full(len(more), bear)]))


def echo(points, *aside, trim=(.06, .94)):
    """Hairs that keep a stroke company, each so far to one side of it."""
    cut = points[int(len(points) * trim[0]):int(len(points) * trim[1])]
    along = np.gradient(cut, axis=0)
    along /= np.linalg.norm(along, axis=1)[:, None]
    normal = np.stack([-along[:, 1], along[:, 0]], axis=1)
    fade = np.sin(np.linspace(0, math.pi, len(cut)))[:, None] ** .6
    return [cut + normal * d * (.45 + .55 * fade) for d in aside]


def tadpole(x, y, size, turned=0.0, sense=1):
    """A dot with a hair to it, that stands in a white."""
    a = np.linspace(0, 1, 26)
    angle = math.radians(turned) + sense * 4.4 * a
    radius = size * (.42 + 1.0 * a)
    hair = np.stack([x + radius * np.cos(angle), y + radius * np.sin(angle)], axis=1)
    return hair, (x + size * .30 * math.cos(math.radians(turned)), y + size * .30 * math.sin(math.radians(turned)), size * .30)


# ---- what is struck, and when

class Struck:
    """A piece of ink with the second at which the pen passes each point of it."""

    def __init__(self, times, outline):
        self.times, self.outline = times, outline

    def until(self, time):
        """What of it is on the paper, or None."""
        count = len(self.times) if time >= self.times[-1] else int(np.searchsorted(self.times, time))
        return self.outline(count) if count > 1 else None


def paced(points, begins, ends):
    """The times of a hand that goes faster in the open than in a tight turn, by the cube root of the radius."""
    step = np.diff(points, axis=0)
    length = np.maximum(np.linalg.norm(step, axis=1), 1e-6)
    heading = np.unwrap(np.arctan2(step[:, 1], step[:, 0]))
    bend = np.convolve(np.abs(np.gradient(heading)), np.ones(15) / 15, "same") / length
    spent = np.concatenate([[0], np.cumsum(length * np.clip(bend, 1 / 320, 1 / 8) ** (1 / 3))])
    return begins + (ends - begins) * spent / spent[-1]


def pieces(points, press, begins, ends, full=FULL, hair=HAIR, size=320, taper=26):
    """One stroke of the pen, cut into lengths that dry one after another. It comes on moving and goes off moving."""
    walked = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    press = press * np.clip(np.minimum(walked, walked[-1] - walked) / min(taper, walked[-1] / 3), 0.02, 1)
    left, right = edges(points, press, full, hair)
    times = paced(points, begins, ends)
    return [Struck(times[i:i + size + 2], lambda count, l=left[i:i + size + 2], r=right[i:i + size + 2]: band(l[:count], r[:count]))
            for i in range(0, max(1, len(points) - 2), size)]


def broad(points, begins, ends, scale=1.0):
    quads = swept(points, scale)
    step = points[1:] - points[:-1]
    aside = np.stack([-step[:, 1], step[:, 0]], axis=1) / np.maximum(np.linalg.norm(step, axis=1), 1e-9)[:, None] * .6
    hairs = [np.stack([a - aside, b - aside, b + aside, a + aside], axis=1)
             for corner in (NIB / 2, -NIB / 2) for a, b in [(points[:-1] + corner, points[1:] + corner)]]
    laid = np.stack([quads, *hairs], axis=1).reshape(-1, 4, 2)
    return Struck(np.linspace(begins, ends, len(quads)), lambda count: Path.polygons(laid[:3 * count]))


def plain(points, begins, ends, full=3.4, hair=.9, taper=26):
    return pieces(points, np.ones(len(points)), begins, ends, full, hair, len(points) + 9, taper)


def dots(places, begins, ends):
    marks = [Path.circle(*place) for place in places]
    return [Struck(np.array([at, at + .01]), lambda _, mark=mark: mark)
            for at, mark in zip(np.linspace(begins, ends, len(marks)), marks)]


def comma(x, y, size, sense=1):
    """The fat little wave that stands in a white."""
    return stroke((x - size, y + .30 * size * sense, -62 * sense), (x - .45 * size, y - .22 * size * sense, 8),
                  (x + .45 * size, y + .22 * size * sense, 8), (x + size, y - .30 * size * sense, -62 * sense), spacing=1)


INK_DOWN, TITLE, THREAD, WRITTEN = .3, 3.6, 13.6, 17.8      # when the word, the line and all the rest begin and are done


def struck_title():
    marks, weights = [], np.array([len(part) for part in WORD], dtype=float)
    ends = INK_DOWN + (TITLE - INK_DOWN) * np.cumsum(weights) / weights.sum()
    for part, begin, end in zip(WORD, ends - (TITLE - INK_DOWN) * weights / weights.sum(), ends):
        marks.append(broad(part, begin, end - .03))
    arch, foot, stem, _ = WORD[:4]
    hairs = [*echo(arch, -23, -28.5, 25), *echo(stem, 22, 27.5, -21, trim=(.1, .8)), *echo(foot, -21, trim=(.1, .7))]
    for index, hair in enumerate(hairs):
        marks += plain(hair, TITLE + .12 * index, TITLE + .12 * index + .3, full=1.6, hair=.8)
    beads = echo(arch, 37, trim=(.24, .74))[0]
    walked = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(beads, axis=0), axis=1))])
    beads = [[np.interp(at, walked, beads[:, axis]) for axis in (0, 1)] for at in np.linspace(0, walked[-1], 15)]
    marks += dots([(x, y, .8 + 2.1 * math.sin(math.pi * i / 14)) for i, (x, y) in enumerate(beads)], TITLE + .9, TITLE + 1.5)
    return marks


#: Where the pen is lifted a little, so that one full does not lie over another.
LIFTS = [(437, 241), (408, 522), (1026, 695), (216, 392)]
#: The dots with a hair and the commas that fill the whites: a place, a size, a turn, a sense.
TADPOLES = [(612, 440, 13, 200, 1), (588, 408, 9, 20, -1), (600, 262, 17, 210, 1),
            (1252, 148, 13, 200, 1), (1110, 214, 14, 20, -1), (1412, 198, 14, 200, 1), (890, 128, 11, 20, 1),
            (682, 600, 11, 200, 1), (1168, 700, 10, 200, 1), (820, 682, 9, 200, 1)]
COMMAS = [(745, 128, 21, 1), (958, 156, 18, 1), (1326, 140, 15, 1), (1494, 164, 18, 1), (1062, 276, 15, 1),
          (664, 668, 17, 1), (918, 622, 17, 1), (1110, 612, 12, 1)]


def struck_line():
    points, press = eased(*line())
    entry = fly(*FLY)[:2]
    head = math.degrees(math.atan2(*(points[-1] - points[-2])[::-1]))
    last = stroke((*points[-1], head), (*entry[0], -60))
    points = np.concatenate([points, last[1:]])
    press = np.concatenate([press, np.linspace(press[-1], .5, len(last) - 1)])
    for x, y in LIFTS:
        away = np.linalg.norm(points - (x, y), axis=1)
        later = int(np.flatnonzero(away < 4)[-1])
        near = np.abs(np.arange(len(away)) - later) < 90
        press = np.where(near, press * (1 - .5 * np.exp(-(away / 70) ** 2)), press)
    return points, press


LINE, BEAR = struck_line()


def turns(points):
    """How often a line goes about with the sun, and how often against it."""
    step = np.diff(points, axis=0)
    turned = np.diff(np.unwrap(np.arctan2(step[:, 1], step[:, 0]))) / math.tau
    return round(turned[turned > 0].sum()), round(-turned[turned < 0].sum())


FLY_BEGINS = THREAD - 1.9


def wings(open):
    points = fly(*FLY, open)
    root = np.linalg.norm(points - np.array(FLY[:2]), axis=1) / FLY[2]
    return points, .62 * np.clip(root / .45, .12, 1)


def struck_fly_body():
    x, y, size = FLY
    body = run(wheels(1, 9, *[(x + .6 * math.sin(i), y - 15 + 9.2 * i, r, 5.5, -10) for i, r in enumerate((3, 6, 6.5, 5, 5.5, 5.5, 5, 4.2, 3.2, 2))]), start=200)
    marks = plain(body[0], THREAD, THREAD + .5, full=3, hair=1)
    for side in (1, -1):
        feeler = stroke((x + 2 * side, y - 20, -90 + 12 * side), (x + 20 * side, y - 78, -90 + 30 * side),
                        (x + 40 * side, y - 92, 90 - 60 * side), spacing=1.5)
        marks += plain(feeler, THREAD + .5, THREAD + .7, full=2, hair=.9)
        marks += dots([(*feeler[-1], 2.4)], THREAD + .7, THREAD + .7)
    return marks


def struck_whites():
    x, y = SPINE, RULE_1 + 30
    spine = run(wheels(1, 11, *[(x + 1.5 * math.sin(i * 2), y + 15.6 * i, 9.5, 6.5, -6) for i in range(11)]), start=250, end=60)
    marks = pieces(*spine, 7.4, 9.6, full=6.5, hair=.8, size=9999)
    for index, (x, y, size, turned, sense) in enumerate(TADPOLES):
        hair, dot = tadpole(x, y, size, turned, sense)
        at = THREAD + .3 + .09 * index
        marks += dots([dot], at, at) + plain(hair, at, at + .08, full=1.8, hair=.8)
    for index, (x, y, size, sense) in enumerate(COMMAS):
        at = THREAD + .5 + .1 * index
        marks += plain(comma(x, y, size, sense), at, at + .09, full=8.5, hair=.8)
    return marks


# ---- the exercises, each struck at its own time in a room of the width of ROOM

ROOM, FIGURES_X, FIGURES_Y = 184, 122, 1160


def ring(x, y, turns, *keys, sense=1, start=180, end=180):
    return run(wheels(sense, turns, *[(x + a, y + b, *rest) for a, b, *rest in keys]), start=start, end=end)


def exercises():
    """The figures: what is struck, and the name of it."""
    def direct(x, y):
        return [ring(x, y, 4, (0, 0, 62, 34, -14), (0, 0, 45, 24, -14), (0, 0, 26, 13, -14))]

    def back(x, y):
        return [ring(x, y, 4, (0, 0, 62, 34, 14), (0, 0, 45, 24, 14), (0, 0, 26, 13, 14), sense=-1, start=0, end=0)]

    def screw(x, y):
        return [ring(x, y, 8, (-64, 4, 14, 27, 22), (0, 0, 16, 31, 22), (64, -4, 14, 27, 22), start=180, end=-20)]

    def column(x, y):
        return [ring(x, y, 7, (0, -37, 7, 5, -8), (0, -22, 25, 8, -8), (0, -6, 33, 9, -8), (0, 10, 30, 9, -8), (0, 25, 18, 7, -8), (0, 37, 5, 4, -8), sense=-1, start=200, end=0)]

    def spiral(x, y):
        return [run(wheels(1, 2, (x - 36, y, 5), (x - 36, y, 20), (x - 34, y + 1, 33)),
                    wheels(-1, 2, (x + 34, y - 1, 33), (x + 36, y, 20), (x + 36, y, 5)), start=0, end=180)]

    def eight(x, y):
        return [run(wheels(1, 0, (x + 48, y, 27)), wheels(-1, 0, (x - 48, y, 27)), wheels(1, 0, (x + 48, y + 1, 21)),
                    wheels(-1, 0, (x - 48, y + 1, 21)), wheels(1, 0, (x + 48, y, 15)), start=-160, end=170)]

    def great(x, y):
        a = stroke((x - 78, y + 12, -88), (x - 40, y - 26, 0), (x, y, 47), (x + 40, y + 26, 0), (x + 78, y - 12, -88))
        b = stroke((x - 64, y + 16, -88), (x - 38, y - 14, 0), (x - 4, y + 10, 47), (x + 26, y + 38, 14))
        return [(a, np.full(len(a), 1.2)), (b, np.full(len(b), .5))]

    def points(x, y):
        return [(comma(x - 58 + 39 * i, y + 16, 15, 1), 1.15) for i in range(4)]
    return [(direct, "the Oval direct"), (back, "the Oval reverse"), (screw, "the Screw, or Worm"), (column, "the Column, or Aurelia"),
            (spiral, "the Volute, in & out"), (eight, "the Eight, laid down"), (great, "the great Stroke"), (points, "Commas for the Whites")]


def struck_exercises():
    marks = []
    for index, (figure, _) in enumerate(exercises()):
        x, y = FIGURES_X + ROOM * (index + .5), FIGURES_Y
        begins = 8.2 + .78 * index
        drawn = figure(x, y)
        for part, (points, press) in enumerate(drawn):
            press = np.full(len(points), press) if np.isscalar(press) else press
            span = .8 / len(drawn)
            marks += pieces(points, np.clip(press * 1.3, .3, 1.2), begins + span * part, begins + span * (part + 1), full=5, hair=1, size=9999)
        if index == 7:
            for k in range(4):
                hair, dot = tadpole(x - 56 + 38 * k, y - 18, 11, 60 + 90 * k, 1 if k % 2 else -1)
                marks += dots([dot], begins + .8, begins + .8) + plain(hair, begins + .8 + .04 * k, begins + .86 + .04 * k, full=1.8, hair=.8)
    return marks


ROSE = FIGURES_X + ROOM * 8.5, FIGURES_Y, 37


def struck_rose():
    """Sixteen strokes out of one middle, as wide as the slope of the nib makes them."""
    x, y, radius = ROSE
    marks = []
    for index in range(16):
        angle = math.tau * index / 16
        way = np.array([math.cos(angle), math.sin(angle)])
        spoke = np.array([x, y]) + way * np.linspace(8, radius, 24)[:, None]
        marks += plain(spoke, 14.4 + .05 * index, 14.44 + .05 * index, full=6, hair=.9, taper=.4)
    return marks


MARKS = sorted([*struck_title(), *pieces(LINE, BEAR, TITLE + .3, FLY_BEGINS), *struck_fly_body(), *struck_whites(),
                *struck_exercises(), *struck_rose()], key=lambda mark: mark.times[-1])
DRY = [float(mark.times[-1]) for mark in MARKS]
WINGS_TIMES = paced(fly(*FLY), FLY_BEGINS, THREAD)


REST, ROUND_AGAIN, GOING = 20.0, 15.0, 10.0                  # the line is gone over again from the first, every so often
GONE = paced(LINE, 0, 1)


def opened(now):
    """How far the wings stand open: two slow beats when the line comes to them, and a breath between."""
    since = (now - REST) % ROUND_AGAIN - GOING if now > REST else now - THREAD
    beat = math.sin(math.pi * since / .62) ** 2 * math.exp(-since / 1.5) if 0 < since < 3.1 else 0
    return 1 - .62 * beat


# ---- the hands that are not struck but written

ROUND, ROMAN, CASLON = "'Snell Roundhand', cursive", "Baskerville, serif", "'Big Caslon', Baskerville, serif"
VERSES = ["""Wound in one Thread the patient Worm shall lie,
Till Time unwinds it, and sends forth the Fly;
So from one Stroke, that neither lifts nor stays,
The Pen draws out its long and winding Ways.""",
          """Full never crosses Full, but each to each
Gives Answer, fair as far as Arm can reach;
And what seems Maze the Eye may yet unwind:
One Line it is, and one the Hand and Mind."""]
RULES = [
    ("I", "Hold the Pen full to the Paper, and turn it not: the Nib, lying always one Way, makes its own Fulls and Smalls."),
    ("II", "Swing from the Shoulder, Arm and Hand together, and let nothing touch the Paper but the Pen."),
    ("III", "Cut every Oval through the Middle, and croſs as ſquare as you can."),
    ("IV", "Lead no two Strokes through one Point, nor lay one Full over another."),
    ("V", "Fill the Whites alike; here crowded, there bare, is a Learner’s Mark."),
    ("VI", "Come upon the Paper moving, and ſo go off it; a Pen that ſtands will blot."),
    ("VII", "Mend nothing. What is once ſtruck is ſtruck; take a new Sheet."),
]
COPY = "Let not the Pen be turn’d in the Stroke."

LEFT_EDGE, RIGHT_EDGE = 122, 1778
STYLESHEET = [
    rule(":root", background=PAPER, color=INK, font_family=ROMAN, font_size=16),
    rule(".at", position="absolute"),
    rule(".heading", font_family=CASLON, font_size=24, letter_spacing=3, white_space="nowrap"),
    rule(".verse", font_family=ROUND, font_size=29, line_height="43px", white_space="pre"),
    rule(".rules", font_size=16, line_height="20.6px"),
    rule(".caption", font_size=15.5, font_style="italic", text_align="center"),
    rule(".key", font_family=ROUND, font_size=22, white_space="nowrap"),
    rule(".copy", font_family=ROUND, font_size=54, white_space="nowrap"),
    rule(".scholar", color=GALL),
    rule(".imprint", font_size=14.5, white_space="nowrap"),
    rule(".number", font_family=CASLON, font_size=27),
    rule(".arrives", transition="opacity 260ms", starting_style=dict(opacity=0)),
]


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=19, duration=46)
def command_of_hand():
    clock = use_time()
    sunwise, against = turns(np.concatenate([LINE, fly(*FLY)]))
    time = computed(lambda: min(clock(), WRITTEN))
    dried = computed(lambda: bisect.bisect_right(DRY, time()))

    def sheet(pen: Graphics):
        """The plate's own mark in the paper, the rules, and the lines a scholar writes between."""
        pen.no_stroke()
        pen.fill(PLATE)
        pen.rect(PLATE_MARK, PLATE_MARK, WIDTH - 2 * PLATE_MARK, HEIGHT - 2 * PLATE_MARK)
        pen.no_fill()
        pen.stroke(LAID)
        pen.stroke_width(.6)
        pen.lines(np.array([(x, 0, x, HEIGHT) for x in range(38, WIDTH, 76)]))
        pen.stroke(EDGE)
        pen.stroke_width(1)
        pen.rect(PLATE_MARK, PLATE_MARK, WIDTH - 2 * PLATE_MARK, HEIGHT - 2 * PLATE_MARK)

    def ruled(pen: Graphics):
        pen.no_stroke()
        pen.fill(INK)
        for y, begins in ((RULE_1, 4.6), (RULE_2, 7.6), (RULE_3, 12.4)):
            length = (RIGHT_EDGE - LEFT_EDGE) * motion.tween(time(), 0, 1, .7, delay=begins, easing="cubic-in-out")
            pen.rect(LEFT_EDGE, y, length, 2.6)
            pen.rect(LEFT_EDGE, y + 5.6, length, .8)
        grown = motion.tween(time(), 0, 1, .4, delay=6)
        pen.rect(DIVIDE, RULE_1 + 26, .8, (RULE_2 - RULE_1 - 46) * grown)
        pen.fill(PLUMMET)
        for y in COPY_LINES:
            pen.rect(LEFT_EDGE, y, (RIGHT_EDGE - LEFT_EDGE) * motion.tween(time(), 0, 1, .5, delay=12.6), .8)

    def dry(pen: Graphics):
        pen.no_stroke()
        pen.fill(INK)
        for mark in MARKS[:dried()]:
            pen.path(mark.until(math.inf))

    def wet(pen: Graphics):
        """What the pen is in the middle of."""
        pen.no_stroke()
        pen.fill(INK)
        for mark in MARKS[dried():]:
            if mark.times[0] < time() and (shape := mark.until(time())):
                pen.path(shape)

    spread = computed(lambda: round(opened(clock()), 3))
    flown = computed(lambda: int(np.searchsorted(WINGS_TIMES, clock())))
    place = computed(lambda: min(2.0, (clock() - REST) % ROUND_AGAIN / GOING) if clock() > REST else 2.0)

    def winged(pen: Graphics):
        points, press = wings(spread())
        count = min(len(points), flown() + (len(points) if flown() >= len(WINGS_TIMES) else 0))
        if count > 2:
            left, right = edges(points[:count], press[:count], FULL, HAIR)
            pen.no_stroke()
            pen.fill(INK)
            pen.path(band(left, right))

    def gone_over(pen: Graphics):
        """The hand goes over the line again, and where it bears the line is wet and fuller."""
        if place() >= 1.06:
            return
        at = np.interp(place(), GONE, np.arange(len(GONE)))
        first, last = max(0, int(at) - 520), min(len(LINE), int(at) + 1)
        if last - first < 4:
            return
        fresh = np.linspace(0, 1, last - first) ** 1.5
        left, right = edges(LINE[first:last], BEAR[first:last] * (1 + .5 * fresh), FULL, HAIR + .5 * fresh)
        pen.no_stroke()
        pen.fill(WET)
        pen.path(band(left, right))

    def written(begins, speed=520, leading=43.0, pause=.12, width=520):
        """A hand that writes on: each letter when the pen comes to it, each line when the one before it is done."""
        def move(piece):
            x, y, *_ = piece.bounds
            row = int(y // leading)
            return Move(opacity=motion.clamp((time() - begins - row * (width / speed + pause) - x / speed) / .05))
        return move

    def unsure(piece):
        """The scholar: the same letters, not one of them quite where it should be."""
        x = piece.bounds[0]
        lean, rise = math.sin(piece.index * 2.4) + math.sin(piece.index * 5.1), math.sin(piece.index * 1.7 + 1)
        return Move((.9 * lean, 1.5 * rise), rotate=f"{1.5 * lean}deg",
                    opacity=motion.clamp((time() - 15.1 - x / 330) / .05))

    def joined(words):
        return span(words, font_family=ROMAN, font_style="italic", font_size=27, letter_spacing=1.2)

    def placed_text(words, x, y, classes, **more):
        return text(words, classes=["at", *classes.split()], left=x, top=y, **more)

    figures = [text([span(f"{index + 1}. "), name], classes="at caption arrives", left=FIGURES_X + ROOM * index, top=FIGURES_Y + 44, width=ROOM,
                    transition_delay=8.4 + .78 * index) for index, (_, name) in enumerate([*exercises(), (None, "the Nib, & its Fulls")])]
    keys = [(296, 446, "a. the Worm", 5.2), (1540, 588, "b. the Aurelia", 9.2), (1732, 424, "c. the Fly", 13.9)]
    return box(
        canvas(sheet, position="absolute", inset=0),
        canvas(ruled, position="absolute", inset=0),
        canvas(dry, position="absolute", inset=0),
        canvas(wet, position="absolute", inset=0),
        canvas(winged, position="absolute", inset=0),
        canvas(gone_over, position="absolute", inset=0),
        [placed_text(words, x, y, "key arrives", transition_delay=at) for x, y, words, at in keys],
        text(["THE WORM,", joined(" its "), "COVERING,", joined(" and the "), "FLY;", joined(" ſtruck in "), "ONE CONTINUED LINE", joined(" by "), "COMMAND", joined(" of "), "HAND."], classes="at heading arrives", left=0, right=0, top=HEADING, text_align="center", transition_delay=4.2),
        placed_text(VERSES[0], LEFT_EDGE + 8, RULE_1 + 22, "verse", move=written(5.0)),
        placed_text(VERSES[1], 698, RULE_1 + 22, "verse", move=written(7.4)),
        [text([piece for number, words in chosen for piece in (span(f"{number}. ", font_style="italic"), words + "\n")],
              classes="at rules arrives", left=DIVIDE + 18 + 270 * column, width=252, top=RULE_1 + 23, transition_delay=9 + column)
         for column, chosen in enumerate((RULES[:3], RULES[3:]))],
        text([span("Note. ", font_style="italic"), f"The Line comes on at a. and goes off at c. Between them it goes {sunwise} times about with the Sun and "
              f"{against} against it, and croſſes itſelf upwards of 200 times; yet the Pen never quits the Paper."],
             classes="at rules arrives", left=LEFT_EDGE + 8, top=726, width=430, transition_delay=THREAD),
        figures,
        placed_text(COPY, LEFT_EDGE + 12, COPY_LINES[2] - 52, "copy", move=written(12.9, speed=430)),
        placed_text(COPY, 962, COPY_LINES[2] - 52, "copy scholar", move=unsure),
        placed_text("Nº V.", LEFT_EDGE, IMPRINT, "imprint arrives", transition_delay=14),
        text("Invented, Written and Struck by the Author, for the Uſe of Schools.", classes="at imprint arrives", left=0, right=0, top=IMPRINT, text_align="center", transition_delay=14.2),
        text("Place this after Page 26.", classes="at imprint arrives", right=WIDTH - RIGHT_EDGE, top=IMPRINT, transition_delay=14.4),
        text("27", classes="at number arrives", right=WIDTH - RIGHT_EDGE - 30, top=54, transition_delay=.2),
        stylesheet=STYLESHEET)
