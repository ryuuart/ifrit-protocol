"""Values that wander: over the lattice of three axes, where there are millions of places, or at places that lie anywhere."""

from itertools import product

import numpy as np

#: What the places are turned by from one octave to the next, so that no two have a direction in common and none has the page's.
TURN = np.linalg.qr(np.array([[0.62, -0.51, 0.60], [0.71, 0.66, -0.23], [-0.33, 0.55, 0.77]]))[0]


def noise(axes, size: float, seed: int):
    """Values between -1 and 1 that wander over lengths of ``size``, on the lattice of three axes."""
    chance = np.random.default_rng(seed)
    places = [np.asarray(axis) / size for axis in axes]
    lows = [int(np.floor(place.min())) for place in places]
    counts = [int(np.floor(place.max())) - low + 2 for place, low in zip(places, lows)]
    # The knots are numbered from one corner far away, so that a part of the lattice has the same noise as the whole.
    values = chance.random((64, 64, 64), "f4")[np.ix_(*((low + np.arange(count)) % 64 for low, count in zip(lows, counts)))] * 2 - 1
    for place, low, count in zip(places, lows, counts):
        cell = np.floor(place).astype(int)
        share = place - cell
        share = share * share * (3 - 2 * share)
        weights = np.zeros((len(place), count), "f4")
        row = np.arange(len(place))
        weights[row, cell - low], weights[row, cell - low + 1] = 1 - share, share
        values = np.moveaxis(np.tensordot(weights, values, (1, 0)), 0, -1)      # each axis in turn comes round to its own place
    return values


def wandering(x, y, z=0.0, *, size: float, seed: int, octaves: int = 4):
    """Values mostly between -1 and 1 at places anywhere, that wander over lengths of ``size``, of half of it, of half of that and so on."""
    places = np.stack(np.broadcast_arrays(np.asarray(x, "f4"), y, z), axis=-1).astype("f4") / size
    chance, total = np.random.default_rng(seed), np.zeros(places.shape[:-1], "f4")
    for octave in range(octaves):
        places = places @ TURN.astype("f4").T + chance.uniform(0, 20, 3).astype("f4")
        slopes = chance.normal(size=(24, 24, 24, 3)).astype("f4")
        slopes /= np.linalg.norm(slopes, axis=-1, keepdims=True)
        cell = np.floor(places)
        within, cell = places - cell, cell.astype("i4")
        ease = within ** 3 * (within * (6 * within - 15) + 10)
        for corner in product((0, 1), repeat=3):
            knot = (cell + corner) % 24
            weight = np.prod(np.where(np.array(corner) == 1, ease, 1 - ease), axis=-1)
            total += weight * (slopes[knot[..., 0], knot[..., 1], knot[..., 2]] * (within - np.array(corner, "f4"))).sum(-1) * 1.5 * 0.55 ** octave
        places = places * 2
    return total


def between(values, start, cell: float, *at):
    """What a lattice of values has at places between its own, by as many numbers to a place as the lattice has axes."""
    places = [np.clip((np.asarray(each) - first) / cell, 0, size - 1.001) for each, first, size in zip(at, start, values.shape)]
    lows = [np.floor(place).astype("i4") for place in places]
    shares = [(place - low).astype("f4") for place, low in zip(places, lows)]
    total = 0
    for corner in product((0, 1), repeat=len(at)):
        weight = 1
        for share, side in zip(shares, corner):
            weight = weight * (share if side else 1 - share)
        total = total + weight * values[tuple(low + side for low, side in zip(lows, corner))]
    return total
