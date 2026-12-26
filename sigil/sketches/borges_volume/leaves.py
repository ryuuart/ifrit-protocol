"""The leaves as bodies: one of them as it is bent, and all that lie on one side."""

import numpy as np

from .lying import LEAVES
from .surface import sheet


def leaf(lying, curve, recto, rows=None):
    """A leaf as a surface from its head to its tail, seen from its front or its back. ``rows`` bend it otherwise at each place."""
    rows = [curve, curve] if rows is None else rows
    down = np.linspace(-lying.long / 2, lying.long / 2, len(rows))
    places = np.array([np.column_stack([row, np.full(len(row), z)]) for z, row in zip(down, rows, strict=True)])
    along = np.linspace(0, 1, len(curve))
    return sheet(places, np.dstack(np.meshgrid(along if recto else 1 - along, np.linspace(0, 1, len(rows)))), flip=not recto)


def pile(lying, curves, side):
    """The leaves that lie on one side, seen at their tail, their head and their fore edge."""
    count = len(curves) - 1
    if not count:
        curves, count = np.concatenate([curves, curves]), 1
    kept = np.unique(np.append(np.arange(0, count, 8), count))
    rows = curves[kept][:, ::2]
    v = kept / LEAVES if side < 0 else 1 - kept / LEAVES
    along = rows.shape[1]
    uv = np.dstack(np.meshgrid(np.linspace(0, 1, along), v))
    ends = [sheet(np.dstack([rows, np.full(rows.shape[:2], z)]), uv, flip=flip) for z, flip in ((lying.long / 2, side > 0), (-lying.long / 2, side < 0))]
    edge = np.stack([np.column_stack([rows[:, -1], np.full(len(rows), z)]) for z in (-lying.long / 2, lying.long / 2)], axis=1)
    return *ends, sheet(edge, np.dstack(np.meshgrid((0, 1), v)))
