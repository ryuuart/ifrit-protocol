"""The same surface in fewer triangles, and how far it has moved. The library has no word for either, so both are done here.

Two points that an edge joins are drawn together into one, where the sum of the squares of its distances to all the planes that met
at the two is least (Garland and Heckbert, 1997). The cheapest edges go first. Many that are far from each other go at once.
"""

import numpy as np


def edges_of(triangles, count: int):
    """Every edge once, as one number that holds both of its points."""
    pairs = np.sort(np.concatenate([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]]), axis=1)
    return np.unique(pairs[:, 0].astype("i8") * count + pairs[:, 1])


def crossed(points, triangles):
    """The way each triangle faces, as long as twice its area."""
    first, second, third = points[triangles].swapaxes(0, 1)
    return np.cross(second - first, third - first)


def fewer(points, triangles, goal: int):
    """A closed surface with no more than so many triangles, and points of its own."""
    points, triangles, count = np.array(points, float), np.array(triangles), len(points)
    across = crossed(points, triangles)
    twice = np.linalg.norm(across, axis=1, keepdims=True)
    planes = np.column_stack([across, -(across * points[triangles[:, 0]]).sum(1)]) / np.maximum(twice, 1e-20)
    # The ten numbers of each plane's square, and of a sum of them.
    row, column = np.triu_indices(4)
    squares = planes[:, row] * planes[:, column] * twice
    held = np.stack([sum(np.bincount(triangles[:, corner], squares[:, part], count) for corner in range(3)) for part in range(10)], axis=1)
    refused, idle = np.zeros(0, "i8"), 0
    for turn in range(400):
        if len(triangles) <= goal:
            break
        keys = edges_of(triangles, count)
        around = np.column_stack([keys // count, keys % count])
        if turn % 12 == 0:
            refused = refused[:0]
        # A point that would come to know too many others would hold up all of them, and stand in a fan of splinters.
        known = np.bincount(around.ravel(), minlength=count)
        keys = np.setdiff1d(keys[known[around[:, 0]] + known[around[:, 1]] <= 14], refused, assume_unique=True)
        one, two = keys // count, keys % count
        both = held[one] + held[two]
        full = np.empty((len(keys), 4, 4))
        full[:, row, column] = full[:, column, row] = both
        matrix, middle = full[:, :3, :3], (points[one] + points[two]) / 2
        # Along a flat place or a straight ridge many points serve as well, and the one nearest to the middle is taken.
        ridge = 1e-3 * np.trace(matrix, axis1=1, axis2=2)[:, None, None] * np.eye(3) + 1e-30 * np.eye(3)
        place = middle + np.linalg.solve(matrix + ridge, (-full[:, :3, 3] - np.einsum("nij,nj->ni", matrix, middle))[..., None])[..., 0]
        length = np.linalg.norm(points[one] - points[two], axis=1)
        strayed = ~(np.linalg.norm(place - middle, axis=1) <= length)
        place[strayed] = middle[strayed]
        whole = np.column_stack([place, np.ones(len(place))])
        cost = np.einsum("ni,nij,nj->n", whole, full, whole) + 2e-6 * length ** 4

        # The cheapest go, but no two that have a neighbour in common, so that none that goes knows of another.
        order = np.empty(len(keys), int)
        order[np.argsort(cost)] = np.arange(len(keys))
        chosen, closed = np.zeros(0, int), np.zeros(count, bool)
        for _ in range(6):
            free = np.flatnonzero(~(closed[one] | closed[two]))
            lowest = np.full(count, len(keys))
            np.minimum.at(lowest, one[free], order[free])
            np.minimum.at(lowest, two[free], order[free])
            near = lowest.copy()
            for corner in range(3):
                np.minimum.at(near, triangles[:, corner], lowest[triangles].min(1))
            found = free[(near[one[free]] == order[free]) & (near[two[free]] == order[free])]
            chosen = np.concatenate([chosen, found])
            for _ in range(2):
                closed[one[found]] = closed[two[found]] = True
                closed[triangles[closed[triangles].any(1)].ravel()] = True
        chosen = chosen[np.argsort(order[chosen])]
        chosen = chosen[:min(max(len(chosen) // 2, 3), (len(triangles) - goal) // 2 + 1)]

        # The two ends may know exactly two points in common, or the surface would be pinched.
        at_one, at_two = np.full(count, -1), np.full(count, -1)
        at_one[one[chosen]] = at_two[two[chosen]] = np.arange(len(chosen))
        pairs = np.concatenate([around, around[:, ::-1]])
        known = [at[pairs[:, 0]] for at in (at_one, at_two)]
        shared = np.intersect1d(*(which[which >= 0].astype("i8") * count + pairs[which >= 0, 1] for which in known))
        fine = np.bincount(shared // count, minlength=len(chosen)) == 2

        # And no triangle may turn over.
        moved, into = points.copy(), np.arange(count)
        moved[one[chosen]] = moved[two[chosen]] = place[chosen]
        into[two[chosen]] = one[chosen]
        after = into[triangles]
        stands = (after[:, 0] != after[:, 1]) & (after[:, 1] != after[:, 2]) & (after[:, 2] != after[:, 0])
        before_way, after_way = crossed(points, triangles), crossed(moved, triangles)
        was, is_now = np.linalg.norm(before_way, axis=1), np.linalg.norm(after_way, axis=1)
        turned = stands & (was > 1e-12) & ((before_way * after_way).sum(1) <= 0.25 * was * is_now)
        bad = np.zeros(count, bool)
        bad[triangles[turned].ravel()] = True
        fine &= ~(bad[one[chosen]] | bad[two[chosen]])
        refused = np.union1d(refused, keys[chosen[~fine]])
        chosen = chosen[fine]
        if not len(chosen):
            idle += 1
            if idle > 12:
                break
            continue
        idle = 0
        points[one[chosen]] = place[chosen]
        held[one[chosen]] += held[two[chosen]]
        into = np.arange(count)
        into[two[chosen]] = one[chosen]
        triangles = into[triangles]
        triangles = triangles[(triangles[:, 0] != triangles[:, 1]) & (triangles[:, 1] != triangles[:, 2]) & (triangles[:, 2] != triangles[:, 0])]
        used, places = np.unique(triangles, return_inverse=True)
        if len(used) < 0.8 * count:                         # the points that are gone are let go of
            refused = refused[:0]
            points, held, triangles, count = points[used], held[used], places.reshape(-1, 3), len(used)
    used, places = np.unique(triangles, return_inverse=True)
    return points[used], places.reshape(-1, 3)


def away(places, points, triangles, many: int = 48):
    """How far each place lies from a surface: from the nearest point of the nearest triangle, and not from its corners."""
    corners = points[triangles]
    low, high = corners.min(1), corners.max(1)
    # The places are taken in small boxes, halved along their longest side until each holds few.
    boxes, found = [np.arange(len(places))], np.zeros(len(places))
    while boxes:
        box = boxes.pop()
        some = places[box]
        if len(box) > many:
            order = box[np.argsort(some[:, np.argmax(np.ptp(some, axis=0))])]
            boxes += [order[:len(order) // 2], order[len(order) // 2:]]
            continue
        least, most = some.min(0), some.max(0)
        # Some corner is so near to the middle of the box, so no triangle that stays farther off than that from all of it is the nearest.
        near = np.sqrt(((points - (least + most) / 2) ** 2).sum(1).min()) + np.linalg.norm(most - least) / 2
        near = corners[(np.maximum(np.maximum(low - most, least - high), 0) ** 2).sum(1) <= near ** 2]
        found[box] = _to_triangles(some[:, None], *(near[None, :, corner] for corner in range(3))).min(1)
    return found


def _to_triangles(place, first, second, third):
    """The distance from places to triangles, one each."""
    def dot(one, other):
        return (one * other).sum(-1)

    def to_edge(start, end):
        way = end - start
        share = np.clip(dot(place - start, way) / np.maximum(dot(way, way), 1e-30), 0, 1)
        return np.linalg.norm(place - start - share[..., None] * way, axis=-1)

    normal = np.cross(second - first, third - first)
    length = np.linalg.norm(normal, axis=-1, keepdims=True)
    normal = normal / np.maximum(length, 1e-30)
    over = np.broadcast_to(length[..., 0] > 0, np.broadcast_shapes(place.shape, first.shape)[:-1])
    for start, end in ((first, second), (second, third), (third, first)):
        over = over & (dot(np.cross(end - start, place - start), normal) >= 0)
    edge = np.minimum(np.minimum(to_edge(first, second), to_edge(second, third)), to_edge(third, first))
    return np.where(over, np.abs(dot(place - first, normal)), edge)
