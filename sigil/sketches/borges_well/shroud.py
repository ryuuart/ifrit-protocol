"""One of the dead in his sheet.

A body is laid on linen, which is folded over him from one side and then from the other, gathered over his crown and past his
feet, and tied. A cord that is drawn tight takes in more cloth than there is room for, so the cloth stands up in folds; they
are many and small at the cord, and the farther from it the fewer are left, until the body fills the sheet again. The same
rule makes the surface, its light and what lies dark in it.
"""

from functools import cache
from math import pi, tau

import numpy as np

from sigil import io
from sigil.world import group, material, model

from .surface import faced, folded, net, rope

TALL = 1.70
#: Where he is tied, in metres from his crown: over it, at the neck, the breast, the hips, the knees, the ankles and past the feet.
TIES = (-0.045, 0.245, 0.53, 0.93, 1.29, 1.57, 1.745)
#: What is under the linen: how far from the crown, half as broad there, half as deep, and how far its middle lies over the back.
BODY = np.array([
    (-0.135, .034, .034, .100), (-0.095, .031, .031, .098), (-0.045, .017, .017, .094), (-0.015, .030, .032, .094), (0.010, .052, .058, .094), (0.045, .074, .084, .095), (0.110, .084, .100, .098), (0.175, .078, .094, .100),
    (0.215, .068, .076, .096), (0.245, .062, .064, .090), (0.275, .098, .076, .088), (0.315, .182, .092, .092), (0.360, .216, .104, .096), (0.440, .222, .118, .104), (0.530, .200, .118, .106), (0.620, .196, .124, .110),
    (0.740, .172, .108, .102), (0.850, .178, .108, .098), (0.930, .176, .106, .098), (1.030, .176, .108, .096), (1.160, .150, .094, .090), (1.290, .110, .078, .086), (1.420, .112, .078, .078), (1.500, .092, .066, .074),
    (1.570, .066, .056, .072), (1.625, .076, .080, .092), (1.690, .070, .092, .112), (1.720, .046, .056, .112), (1.745, .018, .018, .110), (1.785, .030, .028, .108), (1.820, .034, .030, .106)])


def hem(along):
    """Where round him the edge lies that was folded over last."""
    return 0.42 + 0.16 * np.sin(along * 2.3 + 0.5)


@cache
def lies(rows, columns):
    """The linen as it lies on him: rows of places from the crown to the feet, how high its folds stand there, and how far along
    him and round him each place is."""
    along = np.linspace(BODY[0, 0], BODY[-1, 0], rows)[:, None]
    round_ = np.linspace(0, tau, columns)[None, :]
    broad, deep, middle = (np.interp(along, BODY[:, 0], BODY[:, part]) for part in (1, 2, 3))
    for _ in range(max(rows // 90, 1)):                      # cloth goes straight over what is hollow and round what is sharp
        for each in (broad, deep, middle):
            each[1:-1] = (each[:-2] + 2 * each[1:-1] + each[2:]) / 4
    near = np.exp(-(np.min(np.abs(along - np.array(TIES)), axis=1, keepdims=True) / 0.09)**2)
    folds = np.zeros((rows, columns))
    for index, tie in enumerate(TIES):
        # What a cord takes in is what the girth of the body beside it is more than the cord's own.
        gone = along - tie
        ends, large = index in (0, len(TIES) - 1), 0.4 < tie < 1.2  # over the crown and past the feet all of the sheet is gathered, and its folds run on far
        for many, high, long, start in (((25, 0.0075, 0.21, 0.008), (9, 0.0120, 0.30, 0.03)) if ends else ((29 if large else 19, 0.0100, 0.055, 0.010), (11 if large else 7, 0.0165, 0.130, 0.030))):
            wander = 0.35 * np.sin(3 * round_ + index) * np.tanh(gone / 0.1) + 0.8 * gone * np.sin(round_ + 2 * index)
            stands, higher, longer = folded(many * round_ / tau + wander + 64, 7 * index + many)
            far = np.abs(gone) / (long * (0.45 + 1.5 * longer))
            folds += high * (0.35 + 0.9 * higher) * stands * (1 - 0.6 * np.exp(-(gone / start)**2)) * np.exp(-far**1.4) * np.clip(broad / 0.09, 0.5, 1.1)
    # Between two ties the sheet hangs in a few slack folds, each on its way from a high place on one side to a low one on the other.
    for turns, slope, high, seed in ((3, 5.2, 0.0075, 50), (3, -4.1, 0.0065, 51)):
        stands, higher, _ = folded(turns * round_ / tau + slope * along + 0.25 * np.sin(2 * round_ + 5 * along) + 64, seed)
        folds += high * stands**1.6 * higher * (1 - near) * np.clip(np.cos(round_ / 2)**2 + 0.25, 0, 1)
    over = (hem(along) - round_) % tau                       # the last fold lies over the one under it, and ends in an edge
    folds += 0.0075 * np.exp(-over / 0.9)
    ahead = np.clip(np.cos(round_), 0, 1)
    under = 0.014 * ahead**10 * np.exp(-((along - 0.128) / 0.018)**2) + 0.008 * ahead**4 * np.exp(-((along - 0.185) / 0.016)**2) + 0.006 * ahead**3 * np.exp(-((along - 0.065) / 0.02)**2)  # nose, chin and brow
    slant = along - 0.60 + 0.10 * np.sin(round_)             # the arms are crossed on the breast
    under += 0.034 * ahead**1.3 * np.exp(-(slant / 0.042)**2) + 0.026 * ahead**1.3 * np.exp(-((along - 0.67 - 0.10 * np.sin(round_)) / 0.042)**2)
    under += 0.012 * np.exp(-((np.abs(np.sin(round_)) - 0.55) / 0.22)**2) * ahead**0.5 * np.exp(-((along - 1.28) / 0.06)**2)  # knees
    out = folds + under
    x, y = np.sin(round_), np.cos(round_)
    x, y = np.sign(x) * np.abs(x)**0.92, np.where(y > 0, y, -np.abs(y)**0.8)
    places = np.stack([(broad + out) * x, middle + (deep + out) * y, np.broadcast_to(along, folds.shape) - TALL / 2], -1)
    return places, folds, along, round_


def smoothed(field, rows, columns):
    """A field gone over with a soft brush so many places wide, round and along."""
    for axis, wide in ((0, rows), (1, columns)):
        for _ in range(2):
            ends = np.concatenate([field.take(range(-wide, 0), axis) if axis else np.repeat(field[:1], wide, 0), field, field.take(range(wide), axis) if axis else np.repeat(field[-1:], wide, 0)], axis)
            total = np.cumsum(ends, axis)
            total = np.concatenate([np.zeros_like(total.take([0], axis)), total], axis)
            field = (total.take(range(2 * wide, total.shape[axis] - 1), axis) - total.take(range(0, total.shape[axis] - 2 * wide - 1), axis)) / (2 * wide)
    return field


def linen():
    """The sheet by its colour: undyed, darker down between two folds, where less light comes and more dust, worn thin where it is
    stretched, stained where he lay longest; and the stitches that hold the edge down."""
    rows, columns = 1500, 900
    _, folds, along, round_ = lies(rows, columns)
    chance = np.random.default_rng(4)
    deep = smoothed(folds, 12, 14) - folds                   # how far a place is under what is round it
    shade = np.clip(1 - 105 * np.clip(deep, 0, 0.006), 0.36, 1) * np.clip(1 + 26 * np.clip(-deep, 0, 0.004), 1, 1.1)
    threads = 1 + 0.035 * chance.normal(size=(rows, 1)) + 0.03 * chance.normal(size=(1, columns))  # no two threads are of one thickness
    cloud = smoothed(chance.normal(size=(rows, columns)), 60, 45)
    cloud = cloud / np.abs(cloud).max()
    paint = np.array([0.560, 0.520, 0.430]) * (shade * threads)[..., None] * (1 - np.array([0.10, 0.16, 0.24]) * np.clip(cloud + 0.15, 0, 1)[..., None])
    apart = (round_ - hem(along) + pi) % tau - pi            # beside the edge, on the cloth that it lies over
    paint *= (1 - 0.55 * np.exp(-np.clip(apart, 0, None) / 0.05) * (apart > 0))[..., None]
    stitch = (np.abs(apart + 0.035 - 0.25 * ((along / 0.026) % 1 - 0.5) * 0.12) < 0.005) & ((along / 0.026) % 1 < 0.55)
    paint = np.where(stitch[..., None], (0.17, 0.14, 0.10), paint)
    return np.clip(paint, 0, 1)


def shrouded():
    """Him, on his back along z with his breast up, his crown first; and how far out he reaches, with the ends of his cords."""
    places, _, along, _ = lies(420, 289)
    cloth = material(roughness=1, specular=0.12, double_sided=True, color_texture=io.image(linen()))
    cord = material("#5d4c33", roughness=1, specular=0.2)
    drawn_in = lambda row, down: np.broadcast_to(row[:, :-1].mean(1, keepdims=True) + (0, 0, down), row.shape)
    parts = [model(net(np.concatenate([drawn_in(places[:1], 0.05), places, drawn_in(places[-1:], -0.05)]), True), material=cloth)]
    chance = np.random.default_rng(12)
    for tie in TIES:
        thick = 0.0052 if 0.2 < tie < 1.6 else 0.0042
        for turn in (-1, 1):
            row = int(np.argmin(np.abs(along[:, 0] - tie - turn * thick)))
            ring = around_all(places[max(row - 2, 0):row + 3], thick * 0.7)
            z = tie + turn * thick - TALL / 2 + turn * 0.002 * np.sin(np.linspace(0, tau, len(ring)) * 2 + tie)
            parts.append(model(net(rope(np.column_stack([ring, z]), thick, 8, True, len(ring) * 0.16), True), material=cord))
        front = int(np.argmax(ring[:, 1]))
        knot = np.array([*(ring[front] + (0, thick * 0.8)), tie - TALL / 2])
        t, size = np.linspace(0, tau, 60), 0.0062 * thick / 0.005
        trefoil = np.column_stack([np.sin(t) + 2 * np.sin(2 * t), -0.8 * np.sin(3 * t), np.cos(t) - 2 * np.cos(2 * t)]) * size
        parts.append(model(net(rope(trefoil + knot, thick * 0.92, 8, True, 14), True), material=cord))
        for way in (-1, 1):                                  # the wind of the fall is from his feet, and lifts what is loose
            long = chance.uniform(0.06, 0.11)
            s = np.linspace(0, 1, 26)
            wave = np.column_stack([way * (0.012 + 0.045 * s**0.8) + 0.006 * np.sin(9 * s + tie * 9), 0.004 + 0.030 * np.sin(1.9 * s), -long * s])
            parts.append(model(net(rope(knot + wave, thick * 0.8 * (1 - 0.25 * s), 7, False, 9)), material=cord))
    return group(parts), places[::6, ::8] + 0.03 * faced(places, True)[::6, ::8]


def around_all(rows, room):
    """A line round all the places of some rows, as a cord lies that is drawn tight: straight over what is hollow."""
    flat = np.unique(np.round(rows[..., :2].reshape(-1, 2), 6), axis=0)
    halves = []
    for points in (flat, flat[::-1]):
        kept = []
        for x, y in points.tolist():
            while len(kept) > 1 and (kept[-1][0] - kept[-2][0]) * (y - kept[-2][1]) - (kept[-1][1] - kept[-2][1]) * (x - kept[-2][0]) <= 0:
                kept.pop()
            kept.append((x, y))
        halves += kept[:-1]
    hull = np.array([*halves, halves[0]])
    gone = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(hull, axis=0), axis=1))])
    even = np.linspace(0, gone[-1], max(int(gone[-1] / 0.004), 24))
    line = np.column_stack([np.interp(even, gone, hull[:, part]) for part in (0, 1)])
    way = np.roll(line[:-1], -1, 0) - np.roll(line[:-1], 1, 0)
    out = np.column_stack([way[:, 1], -way[:, 0]]) / np.linalg.norm(way, axis=1, keepdims=True)
    line[:-1] += out * room
    line[-1] = line[0]
    return line
