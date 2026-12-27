"""Outlines, and what a finish asks of one: its lines, which way they face, and how deep its thickest stroke is.

An outline is the edge of what a path fills. A path may be written so that
its parts overlap or run either way round, which moves no edge that is seen,
so everything here starts from the union, whose lines are that edge and
nothing else.
"""

from collections.abc import Iterable
from functools import lru_cache

import numpy as np

from sigil import Graphics, Path, io, paths, render_cpu
from sigil.text import layout

SMOOTH = np.cos(np.radians(24))                 # two lines that turn by less than this are one curve
FINE = 0.03                                     # how far a line may stray from its curve, in units


def lettered(words: str, *, size: float, **type) -> Path:
    """The outline of some words, with the top left corner of their ink at 0, 0."""
    outline = paths.union(layout(words, font_size=size, **type).outline())
    left, top, _, _ = outline.bounds()
    return moved(outline, -left, -top)


def moved(outline: Path, across: float, down: float) -> Path:
    return outline.transformed((1, 0, 0, 1, across, down))


def pill(width: float, height: float) -> Path:
    return Path.rounded_rect(0, 0, width, height, min(width, height) / 2)


def fitted(outline: Path, width: float, height: float) -> Path:
    """An outline as large as fits a box without being stretched, from the corner at 0, 0."""
    left, top, wide, high = outline.bounds()
    scale = min(width / wide, height / high)
    return outline.transformed((scale, 0, 0, scale, -scale * left, -scale * top))


def rows(outline: Path) -> tuple[list, list]:
    """The lines of an outline, each by its two ends, and which way is out at either end of each.

    Along a curve the way out turns evenly from line to line, so that a
    mirror laid along it has no facets. At a corner it jumps.
    """
    return _rows(outline.to_svg())


@lru_cache(maxsize=512)
def _rows(drawn: str) -> tuple[list, list]:
    outline = paths.union(Path.from_svg(drawn))
    way = 1 if outline.area() >= 0 else -1      # an outer ring runs one way, and a hole the other
    lines, outward = [], []
    for ring in outline.subpaths():
        points = np.array(ring.points(FINE), float)
        points = points[np.linalg.norm(points - np.roll(points, 1, 0), axis=1) > 1e-4]
        if len(points) < 3:
            continue
        along = np.roll(points, -1, 0) - points
        along /= np.linalg.norm(along, axis=1)[:, None]
        out = way * np.stack([along[:, 1], -along[:, 0]], 1)
        joint = out + np.roll(out, 1, 0)        # at the start of each line, halfway between it and the one before
        joint /= np.maximum(np.linalg.norm(joint, axis=1), 1e-6)[:, None]
        curved = (out * np.roll(out, 1, 0)).sum(1) > SMOOTH
        first = np.where(curved[:, None], joint, out)
        last = np.where(np.roll(curved, -1)[:, None], np.roll(joint, -1, 0), out)
        lines += np.hstack([points, np.roll(points, -1, 0)]).tolist()
        outward += np.hstack([first, last]).tolist()
    return lines, outward


def deepest(outline: Path) -> float:
    """How far in from its edge an outline goes at most: half its thickest stroke. It is thinned until nothing is left."""
    return _deepest(outline.to_svg())


@lru_cache(maxsize=512)
def _deepest(drawn: str) -> float:
    outline = paths.union(Path.from_svg(drawn))
    low, high = 0.0, min(outline.bounds()[2:]) / 2 + 0.1
    while high - low > 0.05:
        middle = (low + high) / 2
        thinned = paths.offset(outline, -middle)
        low, high = (middle, high) if abs(thinned.area()) > 1e-3 else (low, middle)
    return low


def silhouette(drawing: Graphics, width: int, height: int, least: float = 0.5, density: int = 3) -> Path | None:
    """The edge of what was only drawn: the line along which it is ``least`` opaque, or nothing where it nowhere is.

    Nothing in the library answers a drawing's edge as a path. The line is
    followed from square to square of the drawing's own pixels, with what is
    drawn on its right hand, and lies between two pixels as far as their
    opacities say.
    """
    cover = np.pad(io.to_array(render_cpu(drawing.finish(), width, height, pixel_ratio=density))[..., 3] / 255, 2)
    if not (cover >= least).any():
        return None
    for axis in (0, 1, 0, 1):                   # softened by a pixel, so that the line has no steps in it
        cover = (np.roll(cover, 1, axis) + 2 * cover + np.roll(cover, -1, axis)) / 4
    inside = cover >= least
    count = inside[:-1, :-1] * 1 + inside[:-1, 1:] + inside[1:, 1:] + inside[1:, :-1]
    follows = {}
    for y, x in zip(*np.nonzero((count > 0) & (count < 4))):
        corners = [(y, x), (y, x + 1), (y + 1, x + 1), (y + 1, x)]
        leaves, enters = [], []
        for here, there in zip(corners, corners[1:] + corners[:1]):
            if inside[here] != inside[there]:
                share = (least - cover[here]) / (cover[there] - cover[here])
                at = tuple(round(float(a + share * (b - a)), 4) for a, b in zip(here, there))
                (leaves if inside[here] else enters).append(at)
        follows.update(zip(leaves, enters))
    rings = []
    while follows:
        first, at = follows.popitem()
        ring = [first]
        while at != first and at in follows:
            ring.append(at)
            at = follows.pop(at)
        points = np.array(ring)[:, ::-1]
        for _ in range(3):                      # and evened along the line, or a mirror shows where every pixel was
            points = (np.roll(points, 1, 0) + points + np.roll(points, -1, 0)) / 3
        rings.append(Path.polygon(((points - 1.5) / density).tolist()))
    return joined(ring for ring in rings if abs(ring.area()) > 1)


def joined(rings: Iterable[Path]) -> Path:
    whole = Path()
    for ring in rings:
        whole.extend(ring)
    return whole
