"""A body sawn through by a level plane, and the face of the cut. The library cuts no mesh, so it is done here."""

import numpy as np

from sigil import Path


def sawn(points, triangles, level: float):
    """What of a surface lies under a height, open where it was cut: its points and triangles, and the lines of the cut, two ends a line."""
    points, high = np.asarray(points, float), np.asarray(points)[:, 1] - level
    under = high[triangles] < 0
    many = under.sum(1)
    whole = triangles[many == 3]
    kept, cut = [points[whole].reshape(-1, 3)], []
    for count in (1, 2):
        # The corner that is alone on its side comes first, and the turn of the three is kept.
        some, sides = triangles[many == count], under[many == count]
        first = np.argmax(sides if count == 1 else ~sides, axis=1)
        some = np.take_along_axis(some, (first[:, None] + np.arange(3)) % 3, 1)
        alone, one, two = points[some].swapaxes(0, 1)
        at_alone, at_one, at_two = high[some].T[..., None]
        to_one, to_two = alone + (one - alone) * at_alone / (at_alone - at_one), alone + (two - alone) * at_alone / (at_alone - at_two)
        if count == 1:
            kept.append(np.stack([alone, to_one, to_two], 1).reshape(-1, 3))
            cut.append(np.stack([to_one, to_two], 1))
        else:
            kept += [np.stack([to_one, one, two], 1).reshape(-1, 3), np.stack([to_one, two, to_two], 1).reshape(-1, 3)]
            cut.append(np.stack([to_two, to_one], 1))
    corners = np.concatenate(kept)
    return corners, np.arange(len(corners)).reshape(-1, 3), np.concatenate(cut)


def outlines(cut) -> list:
    """The lines of a cut joined end to end into closed outlines, each as places across and toward the viewer."""
    ends = np.round(cut[..., [0, 2]] * 1e7).astype("i8")
    after = {tuple(start): tuple(end) for start, end in ends.tolist() if start != end}
    found = []
    while after:
        start, place = after.popitem()
        around = [start]
        while place in after:
            around.append(place)
            place = after.pop(place)
        if len(around) > 8:
            found.append(np.array(around) / 1e7)
    return found


def face(cut) -> Path:
    """What the plane goes through, as a path seen from above, to be made a face of."""
    return Path.from_svg(" ".join("M" + "L".join(f"{x:.6f} {z:.6f}" for x, z in outline) + "Z" for outline in outlines(cut)))


def area(cut) -> float:
    """How large the cut face is."""
    return abs(sum(float((outline[:, 0] * np.roll(outline[:, 1], -1) - outline[:, 1] * np.roll(outline[:, 0], -1)).sum()) / 2 for outline in outlines(cut)))
