"""Ways to give an outline a body. Each takes a path about (0, 0) in millimetres and answers a ``Piece``.

A piece lies on z = 0 and faces z. Beside its mesh it says two things of itself, which are all that a surface may ask: how many
millimetres its one sheet of texture is across and down, and where on that sheet its edges are. Which outline it was, and which of
these made it, it does not say.
"""

from collections.abc import Callable
from functools import lru_cache
from math import ceil, pi, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Image, Path, curves, io, paths, shapes, solids
from sigil.world import Mesh, group, instances, material, model, sphere

FADES = 3.0             # millimetres from an edge at which its mark on the sheet has gone down to a third
GRAIN = 0.9             # millimetres from one point of a carved face to the next


class Piece(NamedTuple):
    mesh: Mesh
    sheet: tuple[float, float]                      # millimetres across it and down it
    edge: Image                                     # red near an edge that stands out, green near a hollow
    held: Callable = lambda mesh, worn: model(mesh, material=worn)

    def wearing(self, worn):
        return self.held(self.mesh, worn)


def sized(outline: Path, times: float, x: float = 0, y: float = 0) -> Path:
    return outline.transformed((times, 0, 0, times, x, y))


def reach(outline: Path) -> float:
    """How far from (0, 0) it comes, across or up."""
    x, y, wide, high = outline.bounds()
    return max(-x, x + wide, -y, y + high)


def outer(outline: Path) -> Path:
    """Its longest line. Carried right round, what is within that is a hollow inside the body, where nobody sees it."""
    return max(outline.subpaths(), key=Path.length)


# Arrays for meshes and back. ``Mesh.measures`` holds the places, the way each faces, where on a texture it is, and the triangles.

def taken(mesh: Mesh) -> list[np.ndarray]:
    return [np.array(each) for each in mesh.measures]


def body(places, facing, shares, corners) -> Mesh:
    return Mesh.triangles(places.tolist(), np.ravel(corners).tolist(), None if facing is None else facing.tolist(), shares.tolist())


def marked(out, hollow) -> Image:
    """Two amounts from 0 to 1 at each place of a sheet, as one picture."""
    levels = np.zeros((*np.shape(out), 3), np.uint8)
    levels[..., 0], levels[..., 1] = (np.rint(255 * np.clip(each, 0, 1)) for each in (out, hollow))
    return io.image(levels)


def fading(distance):
    return np.exp(-np.maximum(distance, 0) / FADES)


def over(places, facing, top: float, half: float) -> np.ndarray:
    """Where each place of a body lies on a sheet laid over it as leaf is: what is below the face lies as far out as it is down."""
    level = np.hypot(*facing[:, :2].T)
    out = facing[:, :2] / np.maximum(level, 1e-6)[:, None] * np.where(level > 0.05, top - places[:, 2], 0)[:, None]
    return on_sheet(places[:, :2] + out, half)


def on_sheet(across_and_up, half: float) -> np.ndarray:
    return 0.5 + across_and_up * (1, -1) / 2 / half


# How far from an outline.

@lru_cache(maxsize=64)
def _sides(written: str) -> np.ndarray:
    runs = (np.array(each.points(0.05)) for each in Path.from_svg(written).subpaths())
    sides = np.concatenate([np.stack([run, np.roll(run, -1, axis=0)], axis=1) for run in runs])
    return sides[(sides[:, 0] != sides[:, 1]).any(axis=1)]


def inward(outline: Path, x, y) -> np.ndarray:
    """How far inside an outline each place is, in millimetres, and less than 0 outside it."""
    nearest, crossed = np.full(np.shape(x), np.inf), np.zeros(np.shape(x), int)
    for (ax, ay), (bx, by) in _sides(outline.to_svg()):
        along_x, along_y = bx - ax, by - ay
        share = np.clip(((x - ax) * along_x + (y - ay) * along_y) / (along_x ** 2 + along_y ** 2), 0, 1)
        nearest = np.minimum(nearest, (x - ax - share * along_x) ** 2 + (y - ay - share * along_y) ** 2)
        if ay != by:
            left_of = (x - ax) * abs(along_y) < (y - ay) * along_x * np.sign(along_y)
            crossed += np.where(((ay <= y) != (by <= y)) & left_of, int(np.sign(along_y)), 0)
    return np.where(crossed != 0, 1, -1) * np.sqrt(nearest)


def lattice(half: float, step: float = GRAIN):
    """Places in even rows over a square sheet, y down as an outline has it."""
    across = np.linspace(-half, half, ceil(2 * half / step) + 1)
    return np.meshgrid(across, across)


# Pushed out of plate, with a flat face.

def struck(outline: Path, depth: float = 20, bevel: float = 7, steps: int = 6) -> Piece:
    """Cut from plate and its edge turned over. The bevel is as large as the narrowest place of the outline lets it be."""
    places, facing, _, corners = taken(solids.extrude(outline, depth, bevel_size=bevel, bevel_segments=steps, crease_angle="40deg"))
    top, half = depth / 2, reach(outline) + depth
    x, y = lattice(half)
    inside, turned = inward(outline, x, y), fitted(outline, depth, bevel, steps)
    hollow = fading(np.abs(inside + depth))
    for corner in paths.corners(outline):
        if corner.turn * turning(outline, corner) < 0:
            hollow = np.maximum(hollow, fading(np.hypot(x - corner.point[0], y - corner.point[1]) - turned / 3))
    return Piece(body(places + (0, 0, top), facing, over(places, facing, top, half), corners), (2 * half, 2 * half),
                 marked(fading(np.abs(inside - turned / 2) - turned / 4) * (1 - hollow), hollow))


def turning(outline: Path, corner) -> float:
    """Which way the outline goes round at a corner: above 0 where it is clockwise about what it encloses."""
    middle = (corner.before + corner.after) / 2
    x, y = corner.point
    right = inward(outline, np.array(x - 0.5 * np.sin(middle)), np.array(y + 0.5 * np.cos(middle)))
    return 1 if right > 0 else -1


def fitted(outline: Path, depth: float = 20, bevel: float = 7, steps: int = 6) -> float:
    """The bevel that an outline had room for."""
    places, facing, *_ = taken(solids.extrude(outline, depth, bevel_size=bevel, bevel_segments=steps, crease_angle="40deg"))
    face = places[(facing[:, 2] > 0.999) & (places[:, 2] > depth / 2 - 1e-6)]
    return float(inward(outline, face[:, 0], -face[:, 1]).min())


# Carved: a face with points all over it, each lifted by how far it is from the outline.

def carved(edge: Path, height: Callable, deep: float, step: float = GRAIN) -> Piece:
    """A block with this outline and walls ``deep``, whose face is ``height(x, y, inside)`` over them.

    ``solids.extrude`` fills a face from rim to rim, with no point within it to lift, so the face is a lattice cut off at the
    outline here.
    """
    half = reach(edge) + deep
    x, y = lattice(half, step)
    inside = inward(edge, x, y)
    lifted = height(x, y, inside)
    down, across = np.gradient(lifted, x[0, 1] - x[0, 0])
    facing = np.stack([-across, down, np.ones_like(x)], axis=2)
    lanes = np.concatenate([np.stack([x, -y, lifted + deep], axis=2), facing / np.linalg.norm(facing, axis=2, keepdims=True),
                            np.stack([0.5 + x / 2 / half, 0.5 + y / 2 / half], axis=2), inside[..., None]], axis=2)
    a, b, c, d = lanes[1:, :-1], lanes[1:, 1:], lanes[:-1, 1:], lanes[:-1, :-1]
    face = kept(np.concatenate([np.stack([a, b, c], axis=2), np.stack([a, c, d], axis=2)]).reshape(-1, 3, 9))
    places, turned, _, corners = taken(solids.extrude(edge, deep, parts=("sides", "back")))
    count = len(face) * 3
    mesh = body(np.concatenate([face[..., :3].reshape(-1, 3), places + (0, 0, deep / 2)]),
                np.concatenate([face[..., 3:6].reshape(-1, 3), turned]),
                np.concatenate([face[..., 6:8].reshape(-1, 2), over(places, turned, deep / 2, half)]),
                np.concatenate([np.arange(count), np.ravel(corners) + count]))
    # What stands over the mean of what is near it is an edge, and what lies under that is a hollow.
    proud = (lifted - softened(lifted, FADES, x[0, 1] - x[0, 0])) / FADES
    rim = fading(np.abs(inside))
    return Piece(mesh, (2 * half, 2 * half), marked(np.maximum(3.2 * proud * (inside > 1), rim), -4 * proud * (inside > 1) * (1 - rim)))


def kept(triangles: np.ndarray) -> np.ndarray:
    """The part of each triangle where its last number is more than 0."""
    within = triangles[..., -1] > 0
    count = within.sum(axis=1)
    parts = [triangles[count == 3]]
    for many in (1, 2):
        cut, odd = triangles[count == many], within[count == many] == (many == 1)
        first = np.argmax(odd, axis=1)
        a, b, c = (cut[np.arange(len(cut)), (first + turn) % 3] for turn in range(3))
        on_b, on_c = (a + (other - a) * (a[:, -1:] / (a[:, -1:] - other[:, -1:])) for other in (b, c))
        parts += [np.stack([a, on_b, on_c], axis=1)] if many == 1 else \
            [np.stack([b, c, on_c], axis=1), np.stack([b, on_c, on_b], axis=1)]
    return np.concatenate(parts)


def softened(field: np.ndarray, radius: float, step: float) -> np.ndarray:
    down, across = (np.fft.fftfreq(count, step) for count in field.shape)
    left = np.exp(-2 * (pi * radius) ** 2 * (down[:, None] ** 2 + across[None] ** 2))
    return np.fft.ifft2(np.fft.fft2(field) * left).real


def faceted(outline: Path, slope: float = 0.55) -> Piece:
    """Filed down from the middle of every limb to its edge, at one slope, so that two sides meet in a ridge."""
    return carved(outline, lambda x, y, inside: slope * inside, 9)


COIN = 76               # how far a medal reaches from its middle, in millimetres


def struck_up(high: float, inside):
    """How high metal is pushed up: steep at the outline and nearly level within, so a broad stroke stands over a thin one. It leaves
    the field in a small round and not in a line, which a lattice would cut into teeth."""
    return high * (1 - np.exp(-SOFT * np.logaddexp(0, inside / SOFT) / 6))


SOFT = 0.7              # how wide that round is, in millimetres


def rim(outside):
    return 2.6 * np.exp(-((outside - 4.2) / 2.1) ** 2)


def raised(outline: Path, high: float = 10, coin: float = COIN) -> Piece:
    """Struck up from a round blank with a rim, as a medal is."""
    drawn = sized(outline, 0.76 * coin / COIN)
    return carved(shapes.circle(radius=coin), lambda x, y, inside: struck_up(high, inward(drawn, x, y)) + rim(inside * COIN / coin), 7,
                  GRAIN * coin / COIN)


def sunk(outline: Path, high: float = 10, coin: float = COIN) -> Piece:
    """The die that strikes it: the same outline, turned over and cut in as deep as the medal is high. Its lips are seen against what is
    under them, so its face has more points than a medal's."""
    drawn = outline.transformed((-0.76 * coin / COIN, 0, 0, 0.76 * coin / COIN, 0, 0))
    return carved(shapes.circle(radius=coin + 8),
                  lambda x, y, inside: -struck_up(high, inward(drawn, x, y)) - rim(inside - 8), 24,
                  0.6 * GRAIN * coin / COIN)


def celled(outline: Path, wall: float = 3.2, deep: float = 10) -> Piece:
    """A wall that follows the outline round a sunken floor, which is where enamel goes. Wall and floor are on one sheet, all the wall
    marked as what stands out, and the floor beside it as a hollow."""
    within, half = paths.offset(outline, -wall, linejoin="round"), reach(outline) + deep
    places, facing, _, corners = taken(solids.extrude(paths.subtract(outline, within), deep, bevel_size=wall / 3, crease_angle="40deg"))
    # The side of the wall that looks at the floor has no room on the sheet but the wall's own, and is worked as its top is.
    looks_in = inward(outline, places[:, 0], -places[:, 1]) > wall / 2
    shares = np.where(looks_in[:, None], on_sheet(places[:, :2] - facing[:, :2] * wall / 2, half), over(places, facing, deep / 2, half))
    floor = carved(within, lambda x, y, inside: 0.7 * np.exp(-np.maximum(inside, 0) / 1.5), 0.62 * deep)
    low, faces, on_floor, triangles = taken(floor.mesh)
    x, y = lattice(half, GRAIN / 2)
    inside, outside = inward(within, x, y), -inward(outline, x, y)
    ends = GRAIN / 2                                # the wall's mark ends as far short of the floor as one place of the sheet is wide
    return Piece(body(np.concatenate([places + (0, 0, deep / 2), low]), np.concatenate([facing, faces]),
                      np.concatenate([shares, 0.5 + (on_floor - 0.5) * floor.sheet[0] / 2 / half]),
                      np.concatenate([np.ravel(corners), np.ravel(triangles) + len(places)])), (2 * half, 2 * half),
                 marked(np.where(inside < -ends, 0.85 - 0.15 * (outside > 0), 0),
                        np.maximum(np.where(inside < -ends, 0, fading(inside)), fading(np.abs(outside - deep)))))


# Carried round: the outline is a section.

def profiled(mesh: Mesh, column: int, length: float) -> Image:
    """Where a section has its edges, read off the body: how sharply its surface turns, and which way, all down one line of it."""
    places, facing, shares, _ = taken(mesh)
    line = np.flatnonzero(np.abs(shares[:, 0] - shares[column, 0]) < 1e-9)
    line = line[np.argsort(shares[line, 1], kind="stable")]
    places, facing, down = places[line], facing[line], shares[line, 1] * length
    apart = np.linalg.norm(np.diff(places, axis=0), axis=1)
    turn = np.arccos(np.clip((facing[1:] * facing[:-1]).sum(axis=1), -1, 1))
    after = np.array([next((places[on] - places[at] for on in range(at + 1, len(places)) if (places[on] != places[at]).any()),
                           places[1] - places[0]) for at in range(len(places) - 1)])
    # Where two faces share a point the one that lies along what comes next says nothing of which way they turn.
    turns = np.where((apart < 1e-6)[:, None], facing[:-1] + facing[1:], facing[:-1])
    out = (turns * after).sum(axis=1) < 0
    at, share = (down[1:] + down[:-1]) / 2, turn / (pi / 2)
    rows = (np.arange(1024) + 0.5) / 1024 * length
    away = np.abs(rows[:, None] - at)
    near = fading(np.minimum(away, length - away))
    amounts = [np.repeat((near * share * way).sum(axis=1)[:, None], 4, axis=1) for way in (out, ~out)]
    return marked(*amounts)


def swept(outline: Path, wide: float = 53, high: float = 42, thick: float = 37) -> Piece:
    """Carried round an oval, its right side out and its top toward you, as a moulding makes a frame."""
    oval = curves.curve([(wide * np.cos(turn), high * np.sin(turn), 0) for turn in np.arange(12) * tau / 12], closed=True, up=(0, 0, 1))
    return carried(oval, outline, thick)


def carried(curve: curves.Curve, outline: Path, thick: float, segments: int = 12) -> Piece:
    section = outer(sized(outline, thick / 2 / reach(outline)))
    x, y, _, high = section.bounds()
    mesh = curves.sweep(curve, section, segments=segments)
    places, facing, shares, corners = taken(mesh)
    return Piece(body(places + (0, 0, y + high), facing, shares, corners), (curve.length(), section.length()),
                 profiled(mesh, 0, section.length()))


def turned(outline: Path, across: float = 58, deep: float | None = None) -> Piece:
    """Turned about an axis that stands at its left, and laid with that axis toward you: ``across`` from there, and ``deep``."""
    x, y, wide, high = outline.bounds()
    broad, tall = across / wide, deep / high if deep else across / wide
    section = outer(outline.transformed((broad, 0, 0, tall, 4 - x * broad, -(y + high) * tall)))
    mesh = solids.lathe(section, segments=120, crease_angle="30deg")
    places, facing, shares, corners = taken(mesh)
    upright = np.array([(1, 0, 0), (0, 0, 1), (0, -1, 0)])          # y becomes z
    x, _, wide, _ = section.bounds()
    return Piece(body(places @ upright, facing @ upright, shares, corners), (tau * (x + wide / 2), section.length()),
                 profiled(mesh, 0, section.length()))


# Laid as tiles.

DOME = 66               # how large a dome is that tiles are laid on


def laid(outline: Path, pitch: float = 31, radius: float = DOME) -> Piece:
    """Made small and thin, and set in rings over a dome, each flat on it and the right way up."""
    tile = struck(sized(outline, 0.54 * pitch / reach(outline)), 3, 1)
    stands = []
    for ring in range(4):
        lean = ring * pitch / (radius + 2)
        around = max(1, int(tau * sin(lean) * radius / pitch))
        for turn in (np.arange(around) + 0.5 * (ring % 2)) * tau / around:
            out = np.array((np.sin(lean) * np.sin(turn), np.sin(lean) * np.cos(turn), np.cos(lean)))
            up = np.array((0, 1, 0)) - out[1] * out
            up /= np.linalg.norm(up)
            stands.append(curves.Frame(tuple(out * (radius - 0.4)), tuple(np.cross(up, out)), tuple(up), tuple(out)))

    def held(mesh, worn):
        return group(sphere(radius, material=material("#35322e", metallic=0.6, roughness=0.34)),
                     instances(model(mesh, material=worn), [stand.position for stand in stands],
                               rotation=[stand.rotation for stand in stands]))
    return tile._replace(held=held)


def bowed(shaped: Piece, radius: float) -> Piece:
    """The piece bent over a ball: each place keeps its distance from the middle, and goes round by it. A mesh has no rule of place as
    an outline has, so its places and the way each faces are turned here."""
    places, facing, shares, corners = taken(shaped.mesh)
    away = np.maximum(np.hypot(*places[:, :2].T), 1e-6)
    out_x, out_y, turn = places[:, 0] / away, places[:, 1] / away, away / radius
    sine, cosine, far = np.sin(turn), np.cos(turn), radius + places[:, 2]
    along = facing[:, 0] * out_x + facing[:, 1] * out_y
    tipped = along * cosine + facing[:, 2] * sine
    moved = np.stack([out_x * sine * far, out_y * sine * far, cosine * far], axis=1)
    faces = np.stack([facing[:, 0] + (tipped - along) * out_x, facing[:, 1] + (tipped - along) * out_y,
                      facing[:, 2] * cosine - along * sine], axis=1)
    return shaped._replace(mesh=body(moved, faces, shares, corners))
