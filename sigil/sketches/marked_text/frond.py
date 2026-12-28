"""A fern frond that uncoils, by one rule used twice.

A stem runs nearly straight as far as it is open, and from there turns the more the less of it is left, which is a coil that
tightens to its tip. A leaflet is a stem of its own by the same rule, and is as far open as the frond has been open at the
place where it stands.
"""

from typing import NamedTuple

import numpy as np

from sigil import Graphics, Path, brush, shapes

STEPS = 420                                     # places along the stem
PAIRS = 27                                      # leaflets on each side of it
LOBES = 22                                      # lobes on each side of a leaflet
WINDS = 4.3                                     # radians the coil turns for each time that what is left of it falls to an e-th
#: One lobe, a unit long, from the leaflet outward and leaning to its tip.
LOBE = Path.from_svg("M0,-0.17 C0.35,-0.26 0.86,-0.2 1,0.05 C0.8,0.2 0.35,0.24 0,0.17 Z")


class Frond(NamedTuple):
    """Where everything of a frond stands: its stem, its leaflets as runs of places, and the lobes on them."""

    stem: np.ndarray
    widths: np.ndarray
    leaflets: np.ndarray
    lobes: np.ndarray
    turns: np.ndarray
    sizes: np.ndarray


def heading(open_: np.ndarray, along: np.ndarray, winds: float, bend: float) -> np.ndarray:
    """How far a stem has turned at each share of its length, when it is open as far as ``open_``."""
    left = np.clip(1.012 - along, 0.012, None)
    onset = np.clip((along - open_) / 0.16, 0, 1)
    turning = bend + winds * onset * onset * (3 - 2 * onset) / left
    step = along[..., 1:2] - along[..., :1]
    return np.cumsum(turning, axis=-1) * step


def run(start: np.ndarray, toward: np.ndarray, length: np.ndarray, turned: np.ndarray) -> np.ndarray:
    """The places a line goes through that sets out from ``start`` and turns as it is told."""
    way = np.asarray(toward)[..., None] + turned
    step = np.asarray(length)[..., None] / (turned.shape[-1] - 1)
    steps = np.stack([np.cos(way) * step, np.sin(way) * step], axis=-1)
    steps[..., 0, :] = 0
    return np.asarray(start)[..., None, :] + np.cumsum(steps, axis=-2)


def frond(root: tuple[float, float], length: float, open_: float, lean: float, bend: float = 0.3, reach: float = 0.2) -> Frond:
    """A frond that sets out from ``root``, ``lean`` radians from upright, its longest leaflet ``reach`` of its length."""
    along = np.linspace(0, 1, STEPS)
    thick = max(length / 1200, 0.35)            # a young one is stouter for its size
    turned = heading(open_, along, WINDS, bend)
    stem = run(np.array(root), lean - np.pi / 2, length, turned)

    # Leaflets crowd toward the tip, as they do on a frond.
    at = 0.13 + 0.85 * (1 - (1 - np.linspace(0, 1, PAIRS)) ** 1.25)
    index = np.clip((at * (STEPS - 1)).astype(int), 0, STEPS - 1)
    way = lean - np.pi / 2 + turned[index]
    # A leaflet is longest a third of the way up, and none is longer than the coil about it leaves room for.
    full = reach * length * np.sin(np.pi * np.clip(at * 0.86 + 0.1, 0, 1)) ** 0.8
    room = 0.62 * np.clip(1.012 - at, 0.02, None) * length / WINDS
    inside = np.clip((at - open_) / 0.12, 0, 1)
    long = full * (1 - inside) + np.minimum(full, room) * inside
    unrolled = np.clip((open_ + 0.05 - at) / 0.3, 0.02, 1.2)

    share = np.linspace(0, 1, LOBES)
    leaflets, turnings = [], []
    for side in (-1, 1):
        inner = heading(unrolled[:, None], np.broadcast_to(share, (PAIRS, LOBES)), 2.3, 0.35) * -side
        leaflets.append(run(stem[index], way + side * np.radians(74), long, inner))
        turnings.append((way + side * np.radians(74))[:, None] + inner)
    leaflets, turnings = np.concatenate(leaflets), np.concatenate(turnings)

    # A lobe reaches half way to the next leaflet, less a gap that shows them apart, and is as wide as the next one lets it be.
    apart = np.gradient(at) * length
    long, apart = np.concatenate([long, long])[:, None], np.concatenate([apart, apart])[:, None]
    fades = 1 - share ** 2
    lengths = np.minimum(apart * 0.56, long * 0.2) * fades + 0.7 * thick
    wide = np.broadcast_to(np.clip(2.35 * long / LOBES, 1.2 * thick, None), lengths.shape) * (0.35 + 0.65 * fades)
    lobes, turns, scales = [], [], []
    for side in (-1, 1):
        lobes.append(leaflets[:, 1:])
        turns.append(turnings[:, 1:] + side * np.radians(66))
        scales.append(np.stack([lengths, wide * side], axis=-1)[:, 1:])
    widths = (11 * (1 - along) ** 0.8 + 1.4) * thick
    return Frond(stem, widths, leaflets, np.concatenate(lobes).reshape(-1, 2), np.concatenate(turns).reshape(-1), np.concatenate(scales).reshape(-1, 2))


def draw(pen: Graphics, grown: Frond, ink: str) -> None:
    with pen.state():
        pen.no_stroke()
        pen.fill(ink)
        pen.instances(LOBE, grown.lobes, rotate=grown.turns, scale=grown.sizes)
        # Fewer places do for the stem than for the coil, whose tip turns within a few units.
        stem = np.concatenate([grown.stem[:-90:9], grown.stem[-90::2]])
        pen.path(brush.ribbon(shapes.curve(stem.tolist()), [*grown.widths[::30], grown.widths[-1]]))
        pen.no_fill()
        pen.stroke(ink)
        pen.stroke_width(0.11 * grown.widths[0])
        pen.stroke_linecap("round")
        for leaflet in grown.leaflets:
            pen.path(shapes.curve(leaflet[::3].tolist()))


def outline(grown: Frond, clear: float, edge: float, least: float) -> Path:
    """What the words keep off: in each low band of the page the frond from its first leaf to its last, and ``clear`` round it.

    Where less than ``least`` would be left of a line between ``edge`` and the frond, the band goes on to the edge.
    """
    band = 5
    tips = grown.lobes + np.stack([np.cos(grown.turns), np.sin(grown.turns)], -1) * grown.sizes[:, :1]
    places = np.concatenate([tips, grown.stem])
    row = np.floor(places[:, 1] / band).astype(int)
    rooms = []
    for number in range(row.min(), row.max() + 1):
        near = places[np.abs(row - number) <= clear / band, 0]
        if near.size:
            left, right = near.min() - clear, near.max() + clear
            if left - edge < least:
                left = min(left, edge - 1)
            rooms.append([(left, number * band), (right, number * band), (right, (number + 1) * band), (left, (number + 1) * band)])
    return Path.polygons(np.array(rooms))
