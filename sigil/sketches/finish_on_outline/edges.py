"""Outlines, and what a finish asks of one: its lines, which way they face, and how deep its thickest stroke is.

An outline is the edge of what a path fills. A path may be written so that
its parts overlap or run either way round, which moves no edge that is seen,
so everything here starts from the union, whose lines are that edge and
nothing else.
"""

import re
from collections.abc import Iterable
from functools import lru_cache

import numpy as np

from sigil import Graphics, Path, io, paths, render_cpu
from sigil.text import layout

SMOOTH = np.cos(np.radians(14))                 # two curves that meet at less than this are one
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


def rows(outline: Path) -> tuple[list, list, list]:
    """The lines of an outline, each by its two ends, which way is out at either end of each, and which ends are corners.

    Along a curve the way out turns evenly from line to line, so that a
    mirror laid along it has no facets. At a corner it jumps.
    """
    return _rows(outline.to_svg())


@lru_cache(maxsize=512)
def _rows(drawn: str) -> tuple[list, list, list]:
    lines, outward, corners = [], [], []
    for points, before, after in _rings(drawn):
        curved = (before * after).sum(1) > SMOOTH   # what comes in and what goes out here are one curve
        both = _unit(before + after)
        first = np.where(curved[:, None], both, after)
        last = np.roll(np.where(curved[:, None], both, before), -1, 0)
        lines += np.hstack([points, np.roll(points, -1, 0)]).tolist()
        outward += np.hstack([first, last]).tolist()
        corners += np.stack([~curved, np.roll(~curved, -1)], 1).astype(float).tolist()
    return lines, outward, corners


def rings(outline: Path) -> list[tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Each ring of an outline: its points, the way out just before each of them, and the way out just after."""
    return _rings(outline.to_svg())


@lru_cache(maxsize=512)
def _rings(drawn: str) -> list[tuple[np.ndarray, np.ndarray, np.ndarray]]:
    outline = paths.union(Path.from_svg(drawn))
    way = 1 if outline.area() >= 0 else -1      # an outer ring runs one way, and a hole the other
    found = []
    for ring in outline.subpaths():
        points, leaves, arrives = [], [], []
        for bent in _bends(ring.to_svg()):
            at, along = _along(bent, np.linspace(0, 1, _pieces(bent) + 1)[:, None])
            points.append(at[:-1])
            leaves.append(along[:-1])
            arrives.append(along[1:])
        if points:
            before, after = np.roll(np.concatenate(arrives), 1, 0), np.concatenate(leaves)
            found.append((np.concatenate(points), *(way * np.stack([along[:, 1], -along[:, 0]], 1) for along in (before, after))))
    return found


def _bends(drawn: str) -> list[np.ndarray]:
    """The lines and curves of one closed ring, each by its two, three or four points."""
    bends, start, at = [], None, None
    for command, numbers in re.findall(r"([MLQCZ])([^MLQCZ]*)", drawn):
        places = np.array(re.findall(r"[-+.\de]+", numbers), float).reshape(-1, 2)
        if command == "M":
            start = at = places[0]
            continue
        bent = np.vstack([at, start if command == "Z" else places])
        at = bent[-1]
        if np.linalg.norm(np.diff(bent, axis=0), axis=1).max() > 1e-3:
            bends.append(bent)
    return bends


def _pieces(bent: np.ndarray) -> int:
    """How many lines a curve is cut into, so that none strays from it."""
    order = len(bent) - 1
    if order == 1:
        return 1
    turning = order * (order - 1) * np.linalg.norm(np.diff(bent, 2, axis=0), axis=1).max()
    return max(2, int(np.ceil(np.sqrt(turning / 8 / FINE))))


def _along(bent: np.ndarray, share: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Where a curve is at each share of it, and which way it runs there."""
    def at(points, share):
        while len(points) > 1:
            points = [(1 - share) * a + share * b for a, b in zip(points, points[1:])]
        return points[0] * np.ones_like(share)

    ways = list(np.diff(bent, axis=0))
    way = at(ways, share)
    still = np.linalg.norm(way, axis=1) < 1e-6  # an end that a control point lies on, whose way is that of the curve beside it
    if still.any():
        way = np.where(still[:, None], at(ways, share + np.where(share < 0.5, 1e-3, -1e-3)), way)
    return at(list(bent), share), _unit(way)


def _unit(ways: np.ndarray) -> np.ndarray:
    return ways / np.maximum(np.linalg.norm(ways, axis=1), 1e-9)[:, None]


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
