"""What is done to a mesh once it is made: its points moved, a plane put through it, a tool taken out of it, its volume counted.

The makers of sigil.solids and sigil.curves answer a mesh and are done. These
start from one. A mesh is read as triangles, three corners each, and what
comes back is a mesh again, so any of these may follow any maker or one another.

A plane is a sigil.curves.Frame: it goes through the position, forward is out
of it, and right and up are the page that is seen by one who looks that way.
"""

from collections import Counter
from collections.abc import Callable, Iterable
from functools import reduce

import numpy as np

from sigil import Path, solids
from sigil.curves import Frame
from sigil.world import Mesh

NEAR = 1e-5                                     # what is nearer than this share of a body's size is one place


def unit(vectors) -> np.ndarray:
    vectors = np.asarray(vectors, float)
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-30)


def one_place(points: np.ndarray, size: float) -> np.ndarray:
    """A number for each point, the same for those that lie together. What is round in the scene's units lies off the edge of a cell."""
    return np.unique(np.floor(points / size / NEAR + 0.317), axis=0, return_inverse=True)[1].ravel()


def across(point, normal, up=(0, 1, 0)) -> Frame:
    """The plane through a point that a direction stands out of."""
    forward = unit(normal)
    if abs(forward @ unit(up)) > 0.99:
        up = (0, 0, -1)
    right = unit(np.cross(forward, up))
    return Frame(*(tuple(map(float, way)) for way in (point, forward, np.cross(right, forward), right)))


def corners(*meshes: Mesh) -> np.ndarray:
    """Every triangle of some meshes: three corners each, and of each its place, the way it faces and where on a texture it is."""
    read = [np.concatenate([np.asarray(lane, float) for lane in mesh.measures[:3]], axis=1)[np.asarray(mesh.measures[3])]
            for mesh in meshes if mesh.measures[3]]
    return np.concatenate(read).reshape(-1, 3, 8)


def made(triangles: np.ndarray) -> Mesh:
    points, place = np.unique(np.round(triangles.reshape(-1, 8), 9), axis=0, return_inverse=True)
    return Mesh.triangles(points[:, :3].tolist(), place.ravel().tolist(), points[:, 3:6].tolist(), points[:, 6:].tolist())


def joined(*meshes: Mesh) -> Mesh:
    return made(corners(*meshes))


def moved(mesh: Mesh, rule: Callable[[np.ndarray], np.ndarray]) -> Mesh:
    """A mesh with its points where a rule puts them, and lit anew.

    The rule is given all of them at once, a row each, as
    ``Path.transformed`` gives an outline's. Corners that were at one place
    and faced one way are one to the light again, so what was a curve is lit
    as one and what was an edge is an edge.
    """
    points, facing, uvs, indices = mesh.measures
    points, indices = np.asarray(points, float), np.asarray(indices).reshape(-1, 3)
    size = np.ptp(points, axis=0).max()
    _, one = np.unique(np.round(np.concatenate([points / size, np.asarray(facing, float)], axis=1), 4), axis=0, return_inverse=True)
    one = one.ravel()
    points = np.asarray(rule(points), float)
    a, b, c = points[indices.T]
    facing = np.zeros((one.max() + 1, 3))
    for corner in indices.T:
        np.add.at(facing, one[corner], np.cross(b - a, c - a))
    return Mesh.triangles(points.tolist(), indices.ravel().tolist(), unit(facing)[one].tolist(), uvs)


def between(first: Path, last: Path, share: Callable[[np.ndarray], np.ndarray], count: int = 720):
    """The rule of a loft: a point on the first outline goes to its place on the last, by a share worked out from its height.

    Its place is as far round, contour by contour, from the right of both.
    Both lie level and are read from above, x to the right and y toward
    the viewer.
    """
    def dealt(contour: Path) -> np.ndarray:
        points = np.array([contour.point_at_length(contour.length() * at / count)[:2] for at in range(count)])
        ways = points - points.mean(axis=0)
        if contour.area() < 0:
            points, ways = points[::-1], ways[::-1]
        return np.roll(points, -int(np.argmin(np.abs(np.arctan2(ways[:, 1], ways[:, 0])))), axis=0)

    starts, ends = (np.concatenate([dealt(contour) for contour in outline.subpaths()]) for outline in (first, last))

    def rule(points: np.ndarray) -> np.ndarray:
        level = points[:, [0, 2]]
        nearest = np.concatenate([np.argmin(((some[:, None] - starts) ** 2).sum(axis=2), axis=1)
                                  for some in np.array_split(level, len(level) // 2000 + 1)])
        part = share(points[:, 1])[:, None]
        level = level + (ends[nearest] - starts[nearest]) * part
        return np.stack([level[:, 0], points[:, 1], level[:, 1]], axis=1)
    return rule


def parted(triangles: np.ndarray, plane: Frame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Triangles before a plane, those behind it, and where it met them: the two ends of a line a row, the body on its left."""
    away = (triangles[:, :, :3] - plane.position) @ np.asarray(plane.forward)
    before = away > 1e-9 * max(1.0, np.abs(away).max(initial=0))
    many = before.sum(axis=1)
    met = (many == 1) | (many == 2)
    split, away, before, alone = triangles[met], away[met], before[met], many[met] == 1
    # The corner that is by itself on its side comes first, and the two others keep their order.
    first = np.argmax(before == alone[:, None], axis=1)
    order = (first[:, None] + np.arange(3)) % 3
    split, away = np.take_along_axis(split, order[:, :, None], axis=1), np.take_along_axis(away, order, axis=1)
    a, b, c = split.transpose(1, 0, 2)
    p, q = (a + (end - a) * (away[:, 0] / (away[:, 0] - away[:, at]))[:, None] for end, at in ((b, 1), (c, 2)))
    tip, rest = np.stack([a, p, q], axis=1), np.concatenate([np.stack([p, b, c], axis=1), np.stack([p, c, q], axis=1)])
    twice = np.concatenate([alone, alone])
    line = np.where(alone[:, None, None], np.stack([p, q], axis=1)[:, :, :3], np.stack([q, p], axis=1)[:, :, :3])
    return (np.concatenate([triangles[many == 3], tip[alone], rest[~twice]]),
            np.concatenate([triangles[many == 0], tip[~alone], rest[twice]]), line)


def section(mesh: Mesh, plane: Frame) -> Path:
    """The outline of what a plane finds inside a closed mesh, its holes run the other way round.

    A plane makes a line of every triangle it meets, and each line begins
    where another ends.
    """
    triangles = corners(mesh)
    size = np.ptp(triangles[:, :, :3].reshape(-1, 3), axis=0).max()
    page = np.stack([plane.right, -np.asarray(plane.up)], axis=1)
    lines = (parted(triangles, plane)[2] - plane.position) @ page
    places = one_place(lines.reshape(-1, 2), size)
    ways: dict[int, list[tuple[int, tuple]]] = {}
    for (start, end), (point, _) in zip(places.reshape(-1, 2).tolist(), lines.tolist()):
        if start != end:
            ways.setdefault(start, []).append((end, tuple(point)))
    found = Path()
    while ways:
        at, ring = next(iter(ways)), []
        while at in ways:
            here = at
            at, point = ways[here].pop()
            if not ways[here]:
                del ways[here]
            ring.append(point)
        if len(ring) > 2:
            found.extend(Path.polygon(ring))
    return found


def face(outline: Path, plane: Frame, lifted: float = 0) -> Mesh:
    """What an outline encloses, laid on a plane and turned to one who looks forward through it, or lifted that far off it."""
    flat = solids.extrude(outline, 0, parts="front")
    points = np.asarray(flat.measures[0], float)[:, :2] @ np.array([plane.right, plane.up])
    facing = -np.asarray(plane.forward)
    points = points + plane.position + lifted * facing
    return Mesh.triangles(points.tolist(), flat.measures[3], [facing.tolist()] * len(points))


def cut(parts: Mesh | Iterable[Mesh], *tool: Frame) -> list[Mesh]:
    """A closed body less a tool with flat faces and no hollow, each a plane whose forward is out of the tool.

    A body may be in several parts, each to wear its own, and what is left
    of every one is answered, with the new faces as a part of their own at
    the end. What lies before any of the planes is kept. A new face is the
    section by one of them, as far as it is behind all the others. One plane
    alone is a saw.
    """
    parts = [parts] if isinstance(parts, Mesh) else list(parts)
    whole, left, new = joined(*parts), [], []
    for part in parts:
        kept, rest = [], corners(part)
        for plane in tool:
            before, rest, _ = parted(rest, plane)
            kept.append(before)
        left.append(made(np.concatenate(kept)))
    for plane in tool:
        found = section(whole, plane)
        if found.to_svg():
            new.append(reduce(lambda some, other: parted(some, other)[1], (each for each in tool if each is not plane),
                              corners(face(found, plane))))
    return [*left, made(np.concatenate(new))]


def volume(*meshes: Mesh) -> float:
    """What closed meshes hold: a pyramid from the origin on every triangle, less where it faces back."""
    a, b, c = corners(*meshes)[:, :, :3].transpose(1, 0, 2)
    return float(np.einsum("ij,ij->", a, np.cross(b, c)) / 6)


def surface(*meshes: Mesh) -> float:
    a, b, c = corners(*meshes)[:, :, :3].transpose(1, 0, 2)
    return float(np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2)


def flats(mesh: Mesh) -> tuple[int, int, int]:
    """How many corners, edges and faces a body of flat faces has: triangles in one plane are one face, and an edge is where two faces meet."""
    triangles = corners(mesh)[:, :, :3]
    size = np.ptp(triangles.reshape(-1, 3), axis=0).max()
    a, b, c = triangles.transpose(1, 0, 2)
    facing = unit(np.cross(b - a, c - a))
    planes = one_place(np.column_stack([facing, (a * facing).sum(axis=1) / size]), 10)
    places, edges = one_place(triangles.reshape(-1, 3), size), {}
    for (a, b, c), plane in zip(places.reshape(-1, 3).tolist(), planes.tolist()):
        for side in ((a, b), (b, c), (c, a)):
            edges.setdefault(frozenset(side), set()).add(plane)
    return len(set(places.tolist())), sum(len(both) == 2 for both in edges.values()), len(set(planes.tolist()))


def open_edges(mesh: Mesh) -> int:
    """How many edges have a triangle on one side alone."""
    points = np.asarray(mesh.measures[0], float)
    triangles = one_place(points, np.ptp(points, axis=0).max())[np.asarray(mesh.measures[3]).reshape(-1, 3)]
    sides = Counter()
    for a, b, c in triangles.tolist():
        if a != b and b != c and c != a:
            sides.update(((a, b), (b, c), (c, a)))
    return sum(times != sides[end, start] for (start, end), times in sides.items() if start < end or (end, start) not in sides)
