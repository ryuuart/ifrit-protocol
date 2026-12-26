"""How an open book lies and how a leaf of it goes over, from how many leaves it has, how thick they are and how stiff.

All of it is worked out in the plane across the back, with x to the right from the fold and y up from the desk, in centimetres.
The back of either part is a straight piece from its outer corner up to the fold. Every leaf leaves it square, turns about that
corner and lies down, so a leaf that lies higher goes round a wider bend and ends short of the one under it. The topmost has
nothing on it and stands off by its own stiffness as far as its weight lets it.
"""

from functools import cache
from math import asin, atan2, cos, pi, sin, sqrt

import numpy as np
from borges_library.numbering import PAGES

from .surface import lengths

STRETCHES, WEIGHS = 3e9, 800                                 # paper: how hard it is to stretch, in pascals, and what a cubic metre weighs
LEAVES = PAGES // 2


class Lying:
    """A volume of so thick a ``leaf`` and so large a ``page``, in metres, on boards of so many centimetres."""

    def __init__(self, leaf, page, board):
        self.leaf, self.wide, self.long, self.board = leaf * 100, page[0] * 100, page[1] * 100, board
        self.block = LEAVES * self.leaf
        #: How long a leaf is before it droops: its stiffness against its weight.
        self.stands = (STRETCHES * leaf**3 / 12 / (WEIGHS * leaf * 9.81))**(1 / 3) * 100
        self.lies, self.turning = cache(self.lies), cache(self.turning)

    def part(self, leaves):
        """One part of the open book: how thick it is, how far out its corner is, how far the back throws up at the fold, and at
        what angle its leaves leave the back."""
        thick = leaves * self.leaf
        up = min(0.8, 0.85 * thick)
        out = sqrt(max(thick**2 - up**2, 0))
        return thick, out, up, atan2(out, up) if thick else 0.0

    def settle(self, root, angle, clear, held=None, start=None, segments=72):
        """The curve of a leaf that is held at its root and lies on what is under it: least bending and least height together,
        found by Newton's steps from ``start``. ``clear`` answers how far places are above what is under them, and the slope of
        that; ``held`` is where the edge of the leaf is held."""
        step, stiff, hard = self.wide / segments, self.stands**3, 60.0
        turned = np.full(segments, angle) if start is None else start.copy()
        lower = np.tril(np.ones((segments, segments)))
        first = np.zeros(segments)
        first[0] = 1
        bend = np.diff(np.eye(segments), axis=0)
        bending = stiff / step * (bend.T @ bend + 2 * np.outer(first, first))
        places = lambda: (root[0] + step * np.cumsum(np.cos(turned)), root[1] + step * np.cumsum(np.sin(turned)))
        for _ in range(200):
            x, y = places()
            across, up = -step * np.sin(turned) * lower, step * np.cos(turned) * lower
            gap, slope = clear(x, y)
            push = hard * np.minimum(gap, 0) * step
            pull = bending @ turned - 2 * stiff / step * first * angle + step * up.sum(0) + (push * slope[0]) @ across + (push * slope[1]) @ up
            into = slope[0][:, None] * across + slope[1][:, None] * up
            curved = bending + into.T @ (into * (hard * step * (gap < 0))[:, None])
            if held is not None:
                strong = 400.0
                pull = pull + strong * ((x[-1] - held[0]) * across[-1] + (y[-1] - held[1]) * up[-1])
                curved = curved + strong * (np.outer(across[-1], across[-1]) + np.outer(up[-1], up[-1]))
            change = np.linalg.solve(curved + np.eye(segments) * 5e-4 * stiff / step, pull)
            change *= min(1, 0.25 / max(np.abs(change).max(), 1e-9))
            turned = turned - change
            if np.abs(change).max() < 1e-5:
                break
        x, y = places()
        return np.column_stack([np.concatenate([[root[0]], x]), np.concatenate([[root[1]], y])]), turned

    def over(self, leaves, side):
        """How far a place is above so many leaves that lie on one side."""
        thick, corner, _, _ = self.part(leaves)

        def clear(x, y):
            out, up = x * side - corner, y - self.board
            near = np.maximum(np.hypot(out, up), 1e-6)
            inside = out < 0
            return np.where(inside, near, up) - thick, (np.where(inside, out / near, 0) * side, np.where(inside, up / near, 1))
        return clear

    def lies(self, leaves, side):
        """The curves of the leaves of one part, the one on the board first and the one on top last: ``side`` is -1 at the left
        and 1 at the right."""
        thick, corner, up, angle = self.part(leaves)
        root = np.array([0.0, self.board + up])
        along = np.linspace(0, self.wide, 73)

        def fan(reach):
            bent = angle - np.minimum(along / max(reach, 1e-9), angle)
            round_ = np.column_stack([side * (corner - reach * np.sin(bent)), self.board + reach * np.cos(bent)])
            flat = np.column_stack([side * (corner + along - reach * angle), np.full(len(along), self.board + reach)])
            return np.where((along < reach * angle)[:, None], round_, flat)

        if not leaves:
            return np.array([fan(0.0)])
        top, _ = self.settle(root, angle if side > 0 else pi - angle, self.over(leaves, side))
        lifted = top - fan(thick)
        return np.array([fan(index * self.leaf) + lifted * (index / leaves)**2.2 for index in range(leaves + 1)])

    def slant(self, page, along):
        """How steep a page of the open book is so far from the back, as an angle: one with an odd number lies on the right."""
        side = 1 if page % 2 else -1
        curve = self.lies(LEAVES - page // 2 if side > 0 else page // 2, side)[-1]
        return asin(min(abs(sin(along_leaf(curve, along)[1])), 1.0))

    def turning(self, left):
        """How a leaf goes over when it is drawn by its edge from the right to lie on ``left`` others: at each moment the curve
        that bends it least while its edge is held so high and its foot stays in the back."""
        right = LEAVES - left
        first, last = self.lies(right, 1)[-1], self.lies(left + 1, -1)[-1]
        begins, ends = self.part(right)[3], pi - self.part(left + 1)[3]
        from_right, from_left = self.over(right - 1, 1), self.over(left, -1)

        def clear(x, y):
            (one, slope), (other, back) = from_right(x, y), from_left(x, y)
            return np.where(x < 0, other, one), tuple(np.where(x < 0, b, a) for a, b in zip(slope, back, strict=True))

        curves, bent = [first], None
        for share in np.linspace(0, 1, 37)[1:-1]:
            blend = 0.5 - 0.5 * cos(pi * share)
            edge = first[-1] * (1 - blend) + last[-1] * blend
            if 0.12 < share < 0.88:
                edge[0] = 0.95 * self.wide * cos(pi * share)
            edge[1] += 0.83 * self.wide * sin(pi * share)
            curve, bent = self.settle(first[0], begins + (ends - begins) * blend, clear, held=edge, start=bent)
            curves.append(curve)
        return np.array([*curves, last])

    def going_over(self, left, share, back=False, rows=15):
        """The leaf on its way, a curve for each of so many places from its head to its tail. Whichever way it goes, the corner at
        the tail, by which it is taken, is ahead of the one at the head."""
        curves, behind = self.turning(left), 0.16 * (1 - np.linspace(0, 1, rows))
        at = np.clip(share * 1.16 - behind, 0, 1)
        at = (1 - at if back else at) * (len(curves) - 1)
        low = np.minimum(at.astype(int), len(curves) - 2)
        part = (at - low)[:, None, None]
        return curves[low] * (1 - part) + curves[low + 1] * part


def along_leaf(curve, share):
    """The place on a leaf at a distance from the back, and how the leaf slopes there."""
    gone = lengths(curve)
    at = lambda distance: np.array([np.interp(distance, gone, column) for column in curve.T])
    ahead = at(share + 0.3) - at(share - 0.3)
    return at(share), atan2(ahead[1], ahead[0])
