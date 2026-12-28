"""The shape of the land: strokes down its slope in rows, and how thick each is."""

import numpy as np

from .contour import along, contours
from .field import RANGE, Grid

ROWS = (RANGE + 0.6, 7.0, 10.5, 14.5, 19.0, 24.0, 29.5, 35.5, 42.0, 49.0, 56.5, 64.5, 73.0, 82.0, 92.0)    # metres: where one row of strokes gives way to the next
LIGHT = np.array([0.62, 0.78])                  # away from the north west, where the light on a map comes from by custom
CORNERS = 6                                     # places along a stroke
LONGEST = 13.0                                  # units


def hachures(grid: Grid, height: np.ndarray, apart: float = 2.1, wide: float = 2.3, rows: tuple[float, ...] = ROWS) -> np.ndarray:
    """Strokes down the slope of the land, each from a level to the next one under it, as closed outlines, a row ``(corners, 2)`` for each.

    How thick one is comes of how steep it is there, and a little of whether it faces away from the light. Ground that is nearly
    level has none, so the tops and the flats are left as paper.
    """
    slope = -grid.slope(height)
    found = []
    for row, (foot, top) in enumerate(zip(rows, rows[1:])):
        for line in contours(grid, height, top, least=18):
            starts = along(line, apart)
            starts = np.roll(starts, -1, 0) * 0.5 + starts * 0.5 if row % 2 else starts      # each row begins between the strokes of the last
            place, trail, alive = starts, [starts], np.ones(len(starts), dtype=bool)
            for _ in range(int(LONGEST / 1.2)):
                way = grid.at(slope, place)
                alive &= grid.at(height, place) > foot + 0.05 * (top - foot)
                place = np.where(alive[:, None], place + 1.2 * way / np.maximum(np.hypot(*way.T), 1e-6)[:, None], place)
                trail.append(place)
            trail = np.stack(trail, axis=1)
            steep = (top - foot) / np.maximum(np.hypot(*np.diff(trail, axis=1).T).T.sum(1), 1.2)
            goes = np.hypot(*np.diff(trail, axis=1).T).T > 1e-6
            last = goes.sum(1)
            kept = (last >= 2) & (steep > 0.18)
            if not kept.any():
                continue
            trail, last, steep = trail[kept], last[kept], steep[kept]
            # Every stroke is read at as many places, however long it is.
            at = np.linspace(0, 1, CORNERS)[None] * last[:, None]
            low = np.minimum(at.astype(int), trail.shape[1] - 2)
            share, index = (at - low)[..., None], np.arange(len(trail))[:, None]
            stroke = trail[index, low] * (1 - share) + trail[index, low + 1] * share
            facing = stroke[:, -1] - stroke[:, 0]
            shade = 0.5 + 0.5 * (facing @ LIGHT) / np.maximum(np.hypot(*facing.T), 1e-6)
            thick = wide * np.clip(steep / 1.7, 0.16, 1) ** 0.75 * (0.36 + 0.84 * shade)
            along_it = np.gradient(stroke, axis=1)
            along_it /= np.maximum(np.hypot(along_it[..., 0], along_it[..., 1]), 1e-6)[..., None]
            beside = np.stack([-along_it[..., 1], along_it[..., 0]], axis=-1) * (thick[:, None] * np.array([1.0, 1.0, 0.86, 0.66, 0.42, 0.14]) / 2)[..., None]
            found.append(np.concatenate([stroke + beside, (stroke - beside)[:, ::-1]], axis=1))
    return np.concatenate(found) if found else np.empty((0, 2 * CORNERS, 2))
