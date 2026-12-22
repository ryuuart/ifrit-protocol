"""Points that push on each other and are tied together, stepped on a fixed step.

:class:`Points` is the one body there is: arrays of positions and
velocities, one row a point, that a sketch holds and moves on in
``update`` with :meth:`Points.advance`. What moves them is said in that
call, so a force can follow the pointer or the clock by being written
with it. A crowd of particles, a flock, a rope and a cloth differ only in
the forces they are given and the links between their points.

A force is a function of positions and velocities, two arrays of rows
``(x, y)``, that answers an acceleration for every point, or one for them
all. :func:`gravity`, :func:`drag`, :func:`attract`, :func:`wind` and
:func:`flock` make the stock ones, and any function of that shape stands
beside them. A constraint is a function of positions that answers where
the points may be.

An :class:`Emitter` says how points are born; one that has a life is
retired at the end of it. :meth:`Points.connect` keeps points a distance
apart and :attr:`Points.pinned` holds them where they are, from which
:func:`rope` and :func:`cloth` are made.

Lengths are in the surface's units with y running down, times in seconds
and angles in radians. Chance is :func:`sigil.motion.random`'s, so the
same calls give the same motion in every run.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import TypeAlias

try:
    import numpy as np
    from numpy.typing import ArrayLike, NDArray
except ImportError:
    raise ImportError("sigil.physics needs NumPy: install it with `pip install numpy`") from None

from .clock import Clock
from .motion import noise, random

__all__ = [
    "Array", "Constraint", "Emitter", "Force", "Points", "Range", "attract", "cloth", "drag", "flock", "gravity",
    "neighbors", "rope", "wind",
]

Array: TypeAlias = NDArray[np.float64]
#: Answers an acceleration for each point, or one for all, from their positions and velocities.
Force: TypeAlias = Callable[[Array, Array], ArrayLike]
#: Answers where the points may be from where they are.
Constraint: TypeAlias = Callable[[Array], ArrayLike]
#: A number, or the lowest and highest it may be.
Range: TypeAlias = float | tuple[float, float]


@dataclass(frozen=True, kw_only=True)
class Emitter:
    """How points are born: each number is one for all, or a lowest and highest that chance draws between."""

    #: Where, as ``(x, y)``: a range of either makes the mouth a line, of both a box.
    at: tuple[Range, Range]
    #: How many are born a second.
    rate: float = 60.0
    #: The way they set off, clockwise from three o'clock: every way until given.
    angle: Range = (0.0, math.tau)
    speed: Range = 100.0
    #: How long each lives.
    life: Range = 1.0
    #: More numbers each point carries, by name, found in :attr:`Points.values`.
    values: Mapping[str, Range] = field(default_factory=dict)
    seed: int | str = 0


class Points:
    """Points with positions and velocities, some pinned and some linked, moved on in steps of one length.

    The arrays are the sketch's to read and to write between steps, one
    row or number a point. Their order holds until points are removed.
    """

    def __init__(self, positions: ArrayLike = (), velocities: ArrayLike = 0.0, *, step: float = 1 / 120,
                 iterations: int = 8):
        self.positions: Array = np.empty((0, 2))
        self.velocities: Array = np.empty((0, 2))
        #: Which points stay where they are put, whatever pushes or pulls them.
        self.pinned: NDArray[np.bool_] = np.empty(0, dtype=bool)
        #: Seconds since each was born.
        self.ages: Array = np.empty(0)
        #: The age at which each is retired.
        self.lives: Array = np.empty(0)
        #: The other numbers the points carry, an array for each name.
        self.values: dict[str, np.ndarray] = {}
        #: How many times a step goes over the links and constraints: more is stiffer.
        self.iterations = iterations
        #: The shortest and longest each link may be.
        self.lengths: Array = np.empty((0, 2))
        #: The share of a link's error one iteration takes out, from 0 to 1.
        self.stiffness: Array = np.empty(0)
        self._links: NDArray[np.intp] = np.empty((0, 2), dtype=np.intp)
        self._batches: list[NDArray[np.intp]] | None = None
        self._clock = Clock(step)
        self._steps = 0
        self._born = 0
        self.add(positions, velocities)

    def __len__(self) -> int:
        return len(self.positions)

    @property
    def step(self) -> float:
        """Seconds a step lasts."""
        return self._clock.step

    @property
    def time(self) -> float:
        """Seconds of motion taken so far, in whole steps."""
        return self._steps * self.step

    @property
    def progress(self) -> Array:
        """How much of its life each point has lived, from 0 to 1."""
        return np.divide(self.ages, self.lives, out=np.ones(len(self)), where=self.lives > 0.0).clip(0.0, 1.0)

    @property
    def links(self) -> NDArray[np.intp]:
        """The two points each link joins, a row a link: ``positions[links]`` is their ends."""
        return self._links

    # Points that come and go.

    def add(self, positions: ArrayLike, velocities: ArrayLike = 0.0, *, life: ArrayLike = math.inf,
            age: ArrayLike = 0.0, **values: ArrayLike) -> NDArray[np.intp]:
        """Adds points, each with a life if it is given one and any numbers of its own, and answers their indices."""
        placed = np.array(positions, dtype=float).reshape(-1, 2)
        before, count = len(self), len(placed)
        self.positions = np.concatenate([self.positions, placed])
        self.velocities = np.concatenate([self.velocities, np.broadcast_to(velocities, (count, 2))])
        self.pinned = np.concatenate([self.pinned, np.zeros(count, dtype=bool)])
        self.ages = np.concatenate([self.ages, np.broadcast_to(age, count)])
        self.lives = np.concatenate([self.lives, np.broadcast_to(life, count)])
        carried = {name: np.asarray(value) for name, value in values.items()}
        carried = {name: value if value.ndim else np.full(count, value) for name, value in carried.items()}
        # A number only some of the points were given is 0 for the others.
        self.values = {
            name: np.concatenate([
                self.values[name] if name in self.values else np.zeros((before, *carried[name].shape[1:])),
                carried[name] if name in carried else np.zeros((count, *self.values[name].shape[1:])),
            ])
            for name in [*self.values, *(name for name in carried if name not in self.values)]
        }
        return np.arange(before, before + count)

    def emit(self, emitter: Emitter, count: int) -> NDArray[np.intp]:
        """Adds ``count`` points at once, born as ``emitter`` says, and answers their indices."""
        return self._bear(emitter, np.zeros(count))

    def _bear(self, emitter: Emitter, late: Array) -> NDArray[np.intp]:
        """Adds a point for each of the times gone by since it was born, moved on by that time."""
        index = np.arange(self._born, self._born + len(late))
        self._born += len(late)

        def drawn(name: str, between: Range) -> Array:
            if isinstance(between, tuple):
                return random(index, *between, seed=f"{emitter.seed} {name}")
            return np.full(len(index), between, dtype=float)

        angle, speed = drawn("angle", emitter.angle), drawn("speed", emitter.speed)
        velocities = np.column_stack([np.cos(angle) * speed, np.sin(angle) * speed])
        places = np.column_stack([drawn("x", emitter.at[0]), drawn("y", emitter.at[1])])
        return self.add(places + velocities * late[:, None], velocities, life=drawn("life", emitter.life), age=late,
                        **{name: drawn(f"value {name}", between) for name, between in emitter.values.items()})

    def keep(self, which: ArrayLike) -> None:
        """Removes every point ``which`` is false for, with the links that held it."""
        which = np.asarray(which, dtype=bool)
        if which.all():
            return
        whole = which[self._links].all(axis=1)
        self._links = (np.cumsum(which) - 1)[self._links]
        self._keep_links(whole)
        self.positions, self.velocities = self.positions[which], self.velocities[which]
        self.pinned, self.ages, self.lives = self.pinned[which], self.ages[which], self.lives[which]
        self.values = {name: value[which] for name, value in self.values.items()}

    # Links.

    def connect(self, first: ArrayLike, second: ArrayLike, length: Range | None = None, *,
                stiffness: float = 1.0) -> None:
        """Keeps points a ``length`` apart, or between a shortest and a longest, or as far apart as they are now.

        ``first`` and ``second`` are an index each or a run of them.
        """
        links = np.column_stack(np.broadcast_arrays(np.atleast_1d(first), second)).astype(np.intp)
        links = np.arange(len(self))[links]  # an index below 0 counts from the last point
        if length is None:
            shortest = longest = np.hypot(*(self.positions[links[:, 1]] - self.positions[links[:, 0]]).T)
        else:
            shortest, longest = length if isinstance(length, tuple) else (length, length)
        between = np.empty((len(links), 2))
        between[:, 0], between[:, 1] = shortest, longest
        self._links = np.concatenate([self._links, links])
        self.lengths = np.concatenate([self.lengths, between])
        self.stiffness = np.concatenate([self.stiffness, np.full(len(links), min(max(stiffness, 0.0), 1.0))])
        self._batches = None

    def disconnect(self, which: ArrayLike) -> None:
        """Cuts every link ``which`` is true for."""
        self._keep_links(~np.asarray(which, dtype=bool))

    def _keep_links(self, which: NDArray[np.bool_]) -> None:
        if not which.all():
            self._links, self.lengths, self.stiffness = self._links[which], self.lengths[which], self.stiffness[which]
            self._batches = None

    def _batched(self) -> list[NDArray[np.intp]]:
        """The links in runs that no point is in twice, so each run can be solved at once."""
        if self._batches is None:
            taken = [0] * len(self)
            runs: list[list[int]] = []
            for link, (first, second) in enumerate(self._links.tolist()):
                busy = taken[first] | taken[second]
                run = (~busy & (busy + 1)).bit_length() - 1
                taken[first] |= 1 << run
                taken[second] |= 1 << run
                if run == len(runs):
                    runs.append([])
                runs[run].append(link)
            self._batches = [np.array(run) for run in runs]
        return self._batches

    # Motion.

    def advance(self, seconds: float, *forces: Force, emitters: Iterable[Emitter] = (),
                constraints: Iterable[Constraint] = ()) -> None:
        """Moves the points on by ``seconds``, a whole step at a time; what is left over waits for the next call.

        Each step adds up the forces, moves the points, goes over the
        links and constraints, and retires and bears points. A point that
        a link or a constraint stopped loses the speed it was stopped at.
        """
        emitters, constraints = tuple(emitters), tuple(constraints)
        for _ in self._clock.steps_to(self._clock.time + seconds):
            self._steps += 1
            self._move(forces, constraints)
            self.ages = self.ages + self.step
            self.keep(self.ages < self.lives)
            for emitter in emitters:
                # Counted from the start, so a rate that is no whole number a step is kept to.
                first, last = (math.floor(emitter.rate * steps * self.step) for steps in (self._steps - 1, self._steps))
                if last > first:
                    self._bear(emitter, (self.time - np.arange(first + 1, last + 1) / emitter.rate).clip(0.0))

    def _move(self, forces: tuple[Force, ...], constraints: tuple[Constraint, ...]) -> None:
        if not len(self):
            return
        free = ~self.pinned[:, None]
        push = np.zeros_like(self.velocities)
        for force in forces:
            push += force(self.positions, self.velocities)
        start = self.positions
        self.velocities = (self.velocities + push * self.step) * free
        self.positions = start + self.velocities * self.step
        if len(self._links) or constraints:
            self._constrain(start, constraints)
            self.velocities = (self.positions - start) / self.step

    def _constrain(self, start: Array, constraints: tuple[Constraint, ...]) -> None:
        """Moves the points until the links and constraints agree, or the iterations run out."""
        runs = []
        for run in self._batched():
            first, second = self._links[run].T
            weight_first, weight_second = 1.0 - self.pinned[first], 1.0 - self.pinned[second]
            share = self.stiffness[run] / np.maximum(weight_first + weight_second, 1.0)
            shortest, longest = self.lengths[run].T
            runs.append((first, second, share * weight_first, share * weight_second, shortest, longest))
        positions = self.positions
        for _ in range(max(self.iterations, 1)):
            for first, second, share_first, share_second, shortest, longest in runs:
                offset = positions[second] - positions[first]
                length = np.hypot(offset[:, 0], offset[:, 1])
                # Two points in one place have no way to be moved apart along.
                error = (length - np.minimum(np.maximum(length, shortest), longest)) / np.where(length > 0, length, 1)
                positions[first] += offset * (error * share_first)[:, None]
                positions[second] -= offset * (error * share_second)[:, None]
            for constraint in constraints:
                positions = np.array(constraint(positions), dtype=float)
                positions[self.pinned] = start[self.pinned]
        self.positions = positions


# Forces.


def gravity(y: float = 980.0, *, x: float = 0.0) -> Force:
    """One acceleration for every point, down by ``y`` and to the right by ``x``."""
    pull = np.array([x, y], dtype=float)
    return lambda positions, velocities: pull


def drag(amount: float = 1.0) -> Force:
    """Slows every point by ``amount`` of its speed a second."""
    return lambda positions, velocities: -amount * velocities


def attract(x: float, y: float, strength: float = 400.0, *, radius: float = math.inf) -> Force:
    """Pulls points to ``(x, y)``, or pushes them away when ``strength`` is negative.

    ``strength`` is the acceleration at the middle, which falls to none at
    ``radius``; without one it is the same however far a point is.
    """
    def pull(positions: Array, velocities: Array) -> Array:
        offset = (x, y) - positions
        distance = np.hypot(offset[:, 0], offset[:, 1])
        # Within one unit of the middle the pull eases to none, so a point can rest there.
        return offset * (strength * np.maximum(1.0 - distance / radius, 0.0) / np.maximum(distance, 1.0))[:, None]

    return pull


#: The ways across which the wind's gusts run, evenly over half a turn.
_GUSTS = [(math.cos(math.pi * (gust + 0.5) / 5), math.sin(math.pi * (gust + 0.5) / 5)) for gust in range(5)]


def wind(strength: float = 200.0, *, frequency: float = 0.005, seed: int | str = 0) -> Force:
    """Pushes each point by about ``strength``, a way that turns smoothly from place to place.

    The field is made of :func:`sigil.motion.noise`, making for a new push
    ``frequency`` times a unit, and swirls without gathering points or
    thinning them. It stands still: to have it drift, read it at places
    that move.
    """
    def push(positions: Array, velocities: Array) -> Array:
        total = np.zeros_like(positions)
        for gust, (across, down) in enumerate(_GUSTS):
            # A push square to the way it varies along has no source and no sink.
            level = noise(positions @ (across, down) + 1000.5 * gust / frequency, frequency=frequency,
                          seed=f"{seed} wind {gust}")
            total += level[:, None] * (-down, across)
        return total * strength

    return push


def neighbors(positions: ArrayLike, radius: float) -> tuple[NDArray[np.intp], NDArray[np.intp]]:
    """Every pair of points nearer each other than ``radius``, both ways round, as two arrays of indices."""
    positions = np.asarray(positions, dtype=float).reshape(-1, 2)
    if not len(positions) or not radius > 0:
        return np.empty(0, dtype=np.intp), np.empty(0, dtype=np.intp)
    # Cells as wide as the radius, numbered along rows: the three cells a
    # point can reach in one row are a single run of the numbers in order.
    column, row = ((positions - positions.min(axis=0)) // radius).astype(np.int64).T + 1
    width = column.max() + 2
    cell = row * width + column
    order = np.argsort(cell, kind="stable")
    ordered = cell[order]
    pairs = []
    for reached in (cell - width, cell, cell + width):
        start = np.searchsorted(ordered, reached - 1, "left")
        count = np.searchsorted(ordered, reached + 1, "right") - start
        first = np.repeat(np.arange(len(positions)), count)
        within = np.arange(len(first)) - np.repeat(np.cumsum(count) - count, count)
        pairs.append((first, order[np.repeat(start, count) + within]))
    first, second = (np.concatenate(side) for side in zip(*pairs))
    offset = positions[second] - positions[first]
    near = (first != second) & (offset[:, 0] ** 2 + offset[:, 1] ** 2 < radius * radius)
    return first[near], second[near]


def flock(*, separation: float = 1.5, alignment: float = 1.0, cohesion: float = 1.0, radius: float = 50.0,
          separation_radius: float = 25.0, max_speed: float = 120.0, max_force: float = 240.0) -> Force:
    """Steers each point away from those too close, along with those near it and towards the middle of them.

    ``separation``, ``alignment`` and ``cohesion`` weigh the three against
    each other and against the way the point is already going, which counts
    1. The first looks as far as ``separation_radius``, the others as far
    as ``radius``. Each point then steers that way at ``max_speed``, by an
    acceleration of ``max_force`` at most.
    """
    def steer(positions: Array, velocities: Array) -> Array:
        first, second = neighbors(positions, max(radius, separation_radius))
        offset = positions[second] - positions[first]
        distance = np.hypot(offset[:, 0], offset[:, 1])

        def total(amount: Array, weight: Array) -> Array:
            """For each point, the weighted sum of a row for each of its neighbours."""
            return np.column_stack([np.bincount(first, amount[:, axis] * weight, len(positions)) for axis in (0, 1)])

        near = (distance < radius) / np.maximum(np.bincount(first, distance < radius, len(positions)), 1.0)[first]
        # From nothing at the edge of the reach to a whole push where the two meet.
        close = np.maximum(1.0 - distance / separation_radius, 0.0) / np.maximum(distance, 1e-9)
        way = (_unit(velocities) + alignment * _unit(total(velocities[second], near))
               + cohesion * total(offset, near) / radius - separation * total(offset, close))
        steering = _unit(way) * max_speed - velocities
        return steering * np.minimum(1.0, max_force / np.maximum(_length(steering), 1e-9))

    return steer


def _length(rows: Array) -> Array:
    """The length of each row, as a column."""
    return np.hypot(rows[:, 0], rows[:, 1])[:, None]


def _unit(rows: Array) -> Array:
    """Each row at a length of 1, and a row of no length as it is."""
    return rows / np.maximum(_length(rows), 1e-9)


# Things made of links.


def rope(start: tuple[float, float], end: tuple[float, float], count: int, *, length: float | None = None,
         pins: Iterable[int] = (0,), step: float = 1 / 120, iterations: int = 8) -> Points:
    """A run of ``count`` points from ``start`` to ``end``, each linked to the next, held by its first.

    A ``length`` longer than the way between them hangs slack. ``pins``
    are the points that hold, so ``(0, -1)`` holds both ends.
    """
    points = Points(np.linspace(start, end, count), step=step, iterations=iterations)
    points.connect(np.arange(count - 1), np.arange(1, count), None if length is None else length / max(count - 1, 1))
    points.pinned[list(pins)] = True
    return points


def cloth(x: float, y: float, width: float, height: float, *, columns: int, rows: int,
          pins: Iterable[int] | None = None, step: float = 1 / 120, iterations: int = 8) -> Points:
    """A rectangle of ``columns`` by ``rows`` points, each linked to those beside, above and below it.

    The points run along the top row first and then along each row under
    it. ``pins`` are the points that hold, the whole top row until given.
    """
    across, down = np.meshgrid(np.linspace(x, x + width, columns), np.linspace(y, y + height, rows))
    points = Points(np.column_stack([across.ravel(), down.ravel()]), step=step, iterations=iterations)
    index = np.arange(columns * rows).reshape(rows, columns)
    points.connect(index[:, :-1].ravel(), index[:, 1:].ravel())
    points.connect(index[:-1].ravel(), index[1:].ravel())
    points.pinned[list(range(columns) if pins is None else pins)] = True
    return points
