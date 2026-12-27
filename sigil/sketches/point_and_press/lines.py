"""Lines in space, and what lies on them. A place and a direction are three numbers each."""

from collections.abc import Callable, Container, Iterable, Sequence
from math import acos, atan2, cos, dist, hypot, sin, sqrt, tau

from sigil.world import Intersection

Triple = Sequence[float]
Pair = tuple[float, float]


def along(place: Triple, way: Triple, distance: float) -> tuple[float, float, float]:
    x, y, z = place
    return x + distance * way[0], y + distance * way[1], z + distance * way[2]


def between(start: Triple, end: Triple, share: float) -> tuple[float, ...]:
    return tuple(a + share * (b - a) for a, b in zip(start, end))


def toward(start: Triple, end: Triple) -> tuple[float, ...]:
    """The way from one place to another, one unit long."""
    length = dist(start, end) or 1.0
    return tuple((b - a) / length for a, b in zip(start, end))


def aimed(yaw: float, pitch: float) -> tuple[float, float, float]:
    """The way a telescope looks that is turned by ``yaw`` about the upright and raised by ``pitch``."""
    return sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)


def upright_to(way: Triple) -> tuple[float, float, float, float]:
    """The turn that brings the y of a thing, the length of a pole or the axis of a disc, to lie along ``way``."""
    # workaround: no word of the library turns one direction to another, so the four numbers of the turn are worked out here.
    x, y, z = way
    if y < -0.999999:
        return 1.0, 0.0, 0.0, 0.0
    length = sqrt(2 * (1 + y))
    return z / length, 0.0, -x / length, length / 2


def round_of(place: Triple, normal: Triple, radius: float, count: int = 72) -> list[tuple[float, float, float]]:
    """A flat ring of points about a place, square to a normal."""
    x, y, z = normal
    level = hypot(x, z)
    side = (z / level, 0.0, -x / level) if level > 1e-6 else (1.0, 0.0, 0.0)
    up = (y * side[2], z * side[0] - x * side[2], -y * side[0])
    return [along(along(place, side, radius * cos(tau * step / count)), up, radius * sin(tau * step / count)) for step in range(count)]


def draped(cast: Callable[[Triple, Triple], list[Intersection]], place: Triple, normal: Triple, radius: float,
           falls: float, count: int = 72) -> list[tuple[float, ...] | None]:
    """The same ring laid down on whatever is there: each point is looked for by a ray back along the normal.

    One that would fall farther than ``falls`` is ``None``, so the ring is open where the thing under it ends.
    """
    back, lift = tuple(-part for part in normal), 0.08
    laid: list[tuple[float, ...] | None] = []
    for point in round_of(place, normal, radius, count):
        met = cast(along(point, normal, lift), back)
        laid.append(along(met[0].point, normal, 0.004) if met and met[0].distance <= lift + falls else None)
    return laid


def pieces(points: Iterable[object]) -> list[list]:
    """The runs of what is there, parted wherever there is a ``None``."""
    runs: list[list] = [[]]
    for point in points:
        if point is None:
            runs.append([])
        else:
            runs[-1].append(point)
    return [run for run in runs if len(run) > 1]


def angles(way: Triple) -> Pair:
    """How far round a direction lies, as the engraved circle has it, and how far it is from straight up, which a surveyor calls the zenith.

    The nought of the circle is away from who looks at the yard, and it goes round as a clock does, seen from above.
    """
    x, y, z = way
    return atan2(x, -z) % tau, acos(max(-1.0, min(1.0, y)))


def first(met: Iterable[Intersection], without: Container[object] = ()) -> Intersection | None:
    """What is met first of all whose key is not in ``without``."""
    return next((each for each in met if each.body.key not in without), None)


def runs_seen(space, points: Sequence[Triple], place: Callable[[Triple], Pair], passes: Sequence[str] = ("shade", "glass"), near: float = 0.03) -> list[tuple[bool, list[Pair]]]:
    """A line of the scene as the eye has it: runs of places on the page, each with whether nothing stands before it.

    ``project`` says of a point only that it is before the eye, so whether something hides it is asked by a ray from there.
    """
    eye = space.ray(*space.to_global(1, 1)).origin
    runs: list[tuple[bool, list[Pair]]] = []
    for point in points:
        far = dist(eye, point)
        is_open = not any(met.distance < far - near and met.body.key not in passes for met in space.raycast(eye, toward(eye, point)))
        at = place(point)
        if not runs or runs[-1][0] != is_open:
            runs.append((is_open, [runs[-1][1][-1]] if runs else []))
        runs[-1][1].append(at)
    return runs
