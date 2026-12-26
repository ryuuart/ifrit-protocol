"""The heads of the people: a skull with a brow, a nose and a jaw, ears, and what is worn on it, which is hair in one of four ways or
a cap over it.

What a draughtsman puts into a face a few strokes high is what the lamps over it do: one coat where the brow keeps the light
off, one on the side of the nose that is turned from it, a stroke where the lips meet, and the shadow of the jaw. Hair is a
dark mass, with a few strokes the way it is combed.
"""

from collections import namedtuple
from functools import lru_cache
from math import pi, tau

import numpy as np

#: Something drawn on a surface and not a surface: a ``line``, a ``strand`` of hair, or a ``shade``, which is so many coats more
#: within a ring; with the way the surface faces at each place of it, and how far each is from where it is covered.
Mark = namedtuple("Mark", "kind places normals kept coats", defaults=(1,))

HALF = np.array([0.076, 0.118, 0.094])                       # half a head: across, up and forward


def toward(turn, up):
    """The way from the middle of a head to a place on it, given by its turn from the front and its height, from -1 to 1."""
    turn, up = np.broadcast_arrays(np.asarray(turn, float), np.asarray(up, float))
    level = np.sqrt(np.maximum(1 - up**2, 0))
    return np.stack([level * np.sin(turn), up, level * np.cos(turn)], -1)


def breadth(up, ahead):
    """Half as wide and half as deep as a skull is at a height: the jaw is narrower, and the nape comes in."""
    low = np.clip(-up, 0, 1)
    wide = 0.074 * (1 - 0.30 * low**1.2) * (1 + 0.04 * np.clip(up, 0, 1))
    return wide, np.where(ahead > 0, 0.088 * (1 + 0.06 * low), 0.100 * (1 - 0.32 * low))


def bone(way):
    """The skin of a head where a way out of its middle meets it."""
    x, y, z = np.moveaxis(np.asarray(way, float), -1, 0)
    turn, (wide, deep) = np.arctan2(x, z), breadth(y, z)
    deep = deep * np.where(z > 0, 1 - 0.10 * np.exp(-((y - 0.02) / 0.09)**2), 1)  # the eyes lie in a hollow
    nose = 0.023 * np.exp(-((y + 0.20) / 0.13)**2 - turn**2 / 0.040) + 0.010 * np.exp(-((y - 0.02) / 0.12)**2 - turn**2 / 0.030)
    lips = 0.004 * np.exp(-((y + 0.52) / 0.07)**2 - turn**2 / 0.10)
    chin = 0.010 * np.exp(-((y + 0.82) / 0.16)**2) * np.clip(z, 0, 1)**2
    return np.stack([x * wide, y * HALF[1], z * deep + nose + lips + chin], -1)


def shell(way, thick=1.06):
    """Hair, a little outside the skin, and more behind than before."""
    x, y, z = np.moveaxis(np.asarray(way, float), -1, 0)
    wide, deep = breadth(y, z)
    return np.stack([x * wide * thick, y * HALF[1] * thick, z * deep * np.where(z > 0, thick - 0.03, thick + 0.02)], -1)


#: Where hair stops, by the turn from the front, from 0 to half a turn: over the brow, before the ear, behind it and at the nape.
TURNS = (0, 0.7, 1.05, 1.35, 1.75, 2.2, pi)
STOPS = {"parted": (0.60, 0.46, 0.40, 0.02, 0.12, -0.52, -0.72), "thin": (1.2, 1.2, 0.62, 0.06, 0.12, -0.48, -0.66),
         "grey": (0.66, 0.54, 0.36, -0.10, -0.05, -0.74, -0.95), "cropped": (0.62, 0.50, 0.42, 0.10, 0.22, -0.40, -0.58)}


def covered(kind, way):
    """How far a place is within the hair, less than nothing where there is none."""
    turn, up = np.arctan2(way[..., 0], way[..., 2]), way[..., 1]
    within = up - np.interp(np.abs(turn), TURNS, STOPS[kind]) + 0.018 * np.sin(6 * turn + 1) * (np.abs(turn) > 1.2)
    if kind == "thin":                                       # nothing is left on the crown
        within = np.minimum(within, 0.60 + 0.05 * np.sin(5 * turn) - up - 0.25 * np.clip(way[..., 2], 0, 1))
    return within


def combed(kind, chance):
    """A few strokes the way the hair goes, as ways out of the middle of the head."""
    made, along = [], np.linspace(0, 1, 9)
    if kind == "parted":                                     # from a parting at one side over the head, and down the near side
        for deep in np.linspace(0.62, -0.62, 11) + chance.uniform(-0.05, 0.05, 11):
            wide = (1 - deep**2)**0.5
            root = np.arcsin(min(0.40 / wide, 0.95))
            for end in (-1.30, 1.25):
                turn = root + (end - root) * (0.06 + chance.uniform(0.0, 0.25) + along * chance.uniform(0.45, 0.70))
                back = deep - 0.16 * along
                level = np.sqrt(1 - back**2)
                made.append(np.column_stack([level * np.sin(turn), level * np.cos(turn), back]))
    elif kind == "grey":                                     # back from the brow, and over the collar
        for side in np.linspace(-0.82, 0.82, 12) + chance.uniform(-0.05, 0.05, 12):
            turn = -0.75 + chance.uniform(0, 0.9) + along * chance.uniform(0.9, 1.5)
            level = (1 - side**2)**0.5
            made.append(np.column_stack([side + 0 * turn, level * np.cos(turn), -level * np.sin(turn)]))
    else:                                                    # short, round the head from the temple to the nape
        for side in (-1, 1):
            for up in np.linspace(0.62, -0.45, 6):
                start = chance.uniform(1.2, 2.1)
                made.append(toward(side * (start + along * chance.uniform(0.35, 0.7)), up - 0.16 * along))
    return made


@lru_cache(maxsize=64)
def skull(fine, kind):
    """The skin of a head and the hair on it, as nets about the middle of the head, and how far each place of the hair is within
    the line where hair stops."""
    down, turn = np.meshgrid(np.linspace(0.004, pi - 0.12, fine), np.linspace(0, tau, 2 * fine + 1), indexing="ij")
    way = toward(turn, np.cos(down))
    return bone(way), shell(way, 1.10 if kind == "grey" else 1.06), covered(kind, way)


@lru_cache(maxsize=16)
def drawn_on(kind, asleep):
    """What is drawn on a head once its surfaces are laid: on the skin, and on the hair."""
    chance = np.random.default_rng(sum(map(ord, kind)))

    def mark(what, places, coats=1):
        turns, ups = np.array(places, float).T
        many = np.linspace(0, len(turns) - 1, 4 * len(turns))
        way = toward(np.interp(many, np.arange(len(turns)), turns), np.interp(many, np.arange(len(turns)), ups))
        normal = way / HALF
        return Mark(what, bone(way) * 1.01, normal / np.linalg.norm(normal, axis=-1, keepdims=True), -covered(kind, way), coats)

    face = []
    for side in (-1, 1):
        turned = lambda places, side=side: [(side * turn, up) for turn, up in places]
        face.append((side, mark("shade", turned([(0.10, 0.12), (0.34, 0.17), (0.68, 0.10), (0.62, -0.05), (0.36, -0.12), (0.13, -0.05), (0.10, 0.12)]), 2)))
        face.append((side, mark("line", turned([(0.13, 0.13), (0.34, 0.18), (0.66, 0.11)]))))
        face.append((side, mark("line", turned([(0.20, -0.02), (0.36, -0.09), (0.54, -0.01)] if asleep else [(0.20, 0.0), (0.36, 0.035), (0.54, -0.01)]))))
        face.append((side, mark("nose", turned([(0.02, 0.10), (0.16, 0.02), (0.30, -0.22), (0.18, -0.31), (0.02, -0.30), (0.02, 0.10)]), 2)))
        face.append((side, mark("ridge", turned([(0.05, 0.08), (0.07, -0.10), (0.16, -0.22), (0.12, -0.29), (0.0, -0.31)]))))
    face.append((0, mark("shade", [(-0.16, -0.31), (0.16, -0.31), (0.08, -0.42), (-0.08, -0.42), (-0.16, -0.31)], 2)))
    face.append((0, mark("line", [(-0.27, -0.51), (-0.06, -0.525), (0.0, -0.54), (0.06, -0.525), (0.27, -0.51)])))
    face.append((0, mark("shade", [(-0.18, -0.60), (0.18, -0.60), (0.10, -0.68), (-0.10, -0.68), (-0.18, -0.60)])))
    hair = []
    for way in combed(kind, chance):
        normal = way / HALF
        hair.append(Mark("strand", shell(way, 1.115 if kind == "grey" else 1.075), normal / np.linalg.norm(normal, axis=-1, keepdims=True), covered(kind, way) - 0.03))
    return face, hair


def seen_past(places, eye):
    """How far the look from an eye to places beside a head goes by the head, less than nothing where the head is before them."""
    start = np.asarray(places) / (HALF * (0.98, 1, 1.02))
    way = eye / HALF - start
    share = np.clip(-(start * way).sum(-1) / (way * way).sum(-1), 0, 1)
    return np.where(share > 0, np.linalg.norm(start + way * share[..., None], axis=-1) - 1, 1.0)


@lru_cache(maxsize=8)
def cap(around):
    """A flat cap: the crown of cloth over its band, and the peak before it, as two nets about the middle of the head."""
    turn = np.linspace(0, tau, around + 1)
    rows = [(0.004, 0.138), (0.45, 0.135), (0.85, 0.118), (1.0, 0.094), (0.96, 0.072), (0.86, 0.060)]
    crown = np.stack([np.stack([0.094 * far * np.sin(turn), up - 0.016 * far * np.cos(turn), 0.112 * far * np.cos(turn) - 0.004], -1) for far, up in rows])
    ahead = np.linspace(-0.95, 0.95, max(around // 3, 5))
    peak = np.stack([np.stack([0.088 * far * np.sin(ahead), up - 0.016 * (far - 1) + 0 * ahead, 0.098 * np.cos(ahead) + reach * np.cos(ahead)**0.5], -1)
                     for far, up, reach in ((1.0, 0.052, -0.006), (1.05, 0.048, 0.030), (1.0, 0.036, 0.060))])
    return crown, peak
