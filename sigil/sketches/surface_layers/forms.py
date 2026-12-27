"""Forms that can be covered in part, and what lays coats on them, one over another."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from math import pi, tau
from typing import NamedTuple

import numpy as np

from sigil.world import Material, Mesh, group, model


@dataclass(frozen=True)
class Form:
    """A surface through ``at(u, v)``, arrays from 0 to 1, whose front is where u runs to the right while v runs down.

    A coat goes on along one of the two, ``along``, and its end leans by ``slant`` of the way across. ``body`` is how far the
    bare thing goes along it, which may be past what a coat is ever laid on: the inside of a neck, the underside of a foot.
    """

    at: Callable
    along: str = "v"
    slant: float = 0.0
    body: tuple[float, float] = (0.0, 1.0)
    fine: tuple[int, int] = (140, 90)           # how many steps along, and across
    side: tuple[float, float] = (0.0, 1.0)      # how much of the way across there is


def facing(at: Callable, u, v):
    step = 1e-3
    right, down = np.stack(at(u + step, v)) - np.stack(at(u - step, v)), np.stack(at(u, v + step)) - np.stack(at(u, v - step))
    normal = np.cross(down, right, axis=0)
    return normal / np.maximum(np.linalg.norm(normal, axis=0), 1e-12)


@lru_cache(maxsize=512)
def skin(form: Form, start: float, end: float, out: float = 0.0, thick: float = 0.0) -> Mesh:
    """The part of a form from ``start`` to ``end``, standing ``out`` from it, with an edge that goes ``thick`` down to what is under.

    Where it begins with the form it is closed too, all the way down to the bare thing.
    A drawing spans the whole of the form's ``body`` whatever part of it this is, so it lies alike on every coat.
    """
    long, wide = form.fine
    way, side = np.linspace(start, end, long + 1), np.linspace(*form.side, wide + 1)
    stands = np.full_like(way, out)
    if thick:                                   # the edge is turned over in four steps, and lit as one
        turns = np.linspace(0, pi / 2, 5)[1:]
        way = np.concatenate([way, end + 0.4 * thick * np.sin(turns)])
        stands = np.concatenate([stands, out - thick * (1 - np.cos(turns))])
        if start == 0:
            way, stands = np.concatenate([-0.4 * out * np.sin(turns[::-1]), way]), np.concatenate([out * np.cos(turns[::-1]), stands])
    way, side = np.meshgrid(way, side, indexing="ij")
    lean = form.slant * (side - 0.5) * np.sin(pi * way.clip(0, 1)) ** 0.5
    u, v = (side, way + lean) if form.along == "v" else (way + lean, side)
    normal = facing(form.at, u, v)
    places = np.stack(form.at(u, v)) + normal * stands[:, None]
    first, last = form.body
    drawn = np.stack([u, (v - first) / (last - first)] if form.along == "v" else [(u - first) / (last - first), v])
    rows = [each if form.along == "v" else each.transpose(0, 2, 1) for each in (places, normal, drawn)]
    down, across = rows[0].shape[1:]
    corner = (np.arange(down - 1)[:, None] * across + np.arange(across - 1)).ravel()
    corners = np.stack([corner, corner + across, corner + 1, corner + 1, corner + across, corner + across + 1], 1)
    flat = [each.reshape(len(each), -1).T.tolist() for each in rows]
    return Mesh.triangles(flat[0], corners.ravel().tolist(), flat[1], flat[2])


def through(points, count: int = 400):
    """A smooth line through pairs, as many evenly spaced as asked for."""
    points = np.array(points, float)
    before, after = np.vstack([2 * points[0] - points[1], points[:-1]]), np.vstack([points[1:], 2 * points[-1] - points[-2]])
    slope, line = (after - before) / 2, []
    for index in range(len(points) - 1):
        t = np.linspace(0, 1, 40, endpoint=False)[:, None]
        line.append((2 * t ** 3 - 3 * t ** 2 + 1) * points[index] + (t ** 3 - 2 * t ** 2 + t) * slope[index]
                    + (3 * t ** 2 - 2 * t ** 3) * points[index + 1] + (t ** 3 - t ** 2) * slope[index + 1])
    line = np.vstack([*line, points[-1:]])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    even = np.linspace(0, far[-1], count)
    return np.stack([np.interp(even, far, line[:, axis]) for axis in (0, 1)], 1)


def turned(points, inside: int = 0, under: int = 0, **said) -> Form:
    """What a lathe leaves of pairs of a radius and a height, from the lip down.

    The first ``inside`` of the pairs are of the hollow and the last ``under`` of the foot, where no coat goes.
    """
    line = through(points)
    knots = [np.argmin(np.linalg.norm(line - np.array(point), axis=1)) / (len(line) - 1) for point in points]
    first, last = knots[inside], knots[len(points) - 1 - under]

    def at(u, v):
        along = (first + (last - first) * v) * (len(line) - 1)
        radius, height = (np.interp(along, np.arange(len(line)), line[:, axis]) for axis in (0, 1))
        around = tau * (u - 0.5)
        return radius * np.sin(around), height, radius * np.cos(around)
    return Form(at, body=(-first / (last - first), (1 - first) / (last - first)), **said)


class Coat(NamedTuple):
    """One layer: its name, the call that makes its material, and how far over the form it goes, from 0 to 1."""

    name: str
    call: Callable[[], Material]
    reach: float
    micrometres: float = 0                      # about how thick a real one is


APART, CLOSE = 0.011, 0.002                     # how far a coat stands over the one before, and one that is seen through


def laid(form: Form, *coats: Coat, **placed):
    """A form in the first of its coats, which is what it is made of, and every other over the one before as far as it reaches.

    Of coats that are seen through, each ends where the next begins, so that of what is dyed twice there is one body and not
    two: of two on one form only one is sure to be drawn.
    """
    ground, *over = coats
    parts, stands, covered = [model(skin(form, *form.body), material=ground.call())], 0.0, {0.0}
    made = [(coat, coat.call()) for coat in over]
    covered |= {coat.reach for coat, material in made if material.transmission}
    for coat, material in made:
        clear = bool(material.transmission)
        stands += 0 if clear else APART
        start = max(reach for reach in covered if reach < coat.reach) if clear else 0.0
        parts.append(model(skin(form, start, coat.reach, stands + clear * CLOSE, CLOSE if clear else APART), material=material,
                           cast_shadow=not clear))
    return group(*parts, **placed)


# A tea jar with a full shoulder, and the half drop that a paint shop sprays to judge a colour by: a blunt nose at the right, a
# long tail, and a ridge down the middle of its back.

JAR = turned([(0.30, 1.40), (0.305, 1.66), (0.325, 1.76), (0.37, 1.785), (0.395, 1.75), (0.375, 1.67), (0.42, 1.585), (0.62, 1.47),
              (0.775, 1.25), (0.80, 1.0), (0.765, 0.72), (0.65, 0.38), (0.53, 0.13), (0.515, 0.0), (0.40, 0.0), (0.02, 0.03)],
             inside=3, under=2, fine=(110, 140))


def eased(value, power: float):
    """A power that keeps the sign of what it is of."""
    return np.sign(value) * np.abs(value) ** power


def drop(u, v):
    along, across = pi * np.clip(u, 0, 1), pi * v
    x = -np.cos(along)
    wide = 0.50 * np.maximum(np.sin(along), 0) ** 0.72 * (1 + 0.24 * x)
    high = 0.50 * np.maximum(np.sin(along), 0) ** 0.80 * (1 + 0.30 * x)
    ridge = 0.06 * high * np.exp(-((v - 0.5) / 0.035) ** 2 * 0.5)
    return x, high * eased(np.sin(across), 0.86) + ridge, -wide * eased(np.cos(across), 0.86)


DROP = Form(drop, along="u", slant=0.10, body=(0.002, 0.998))
