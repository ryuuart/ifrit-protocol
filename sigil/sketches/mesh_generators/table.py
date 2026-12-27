"""What stands on the table, each a group of the meshes it is made of, in what they are made of. Each stands at y = 0 about its own middle."""

from math import atan2, pi, tau

from sigil import Path, curves, shapes, solids
from sigil.world import cylinder, group, instances, model, sphere, torus

from .carving import across, cut, moved
from .things import (
    BALUSTER, BRASS, CHROME, CROSS, DRAWN, FACE, FOOT, GLAZE, GOLDEN, IVORY, KING, KNURL, NEWEL, NUT, PIPE, PLINTH, POST, RAIL, RESIN, SHELL,
    SPOUT, STRING,
    blown, castle, die, hanging, helix, horse_head, lowest, numerals, profile, ring_at, shell, tread, twisted_leg,
)
from .wood import BOXWOOD, WALNUT, bent, grown

PITH = 1.1                                      # turnings are from near the middle of the tree, where a cove shows its rings as loops


def turned(line, segments: int = 64):
    return grown(solids.lathe(line, segments=segments), pith=PITH)


def lying(outline: Path, thick: float, bevel: float, fibres: str = "x"):
    """An outline pushed up into a board from y = 0, as it is seen from above."""
    return grown(moved(solids.extrude(outline, thick, bevel_size=bevel), lambda points: points[:, [0, 2, 1]] * (1, 1, -1) + (0, thick / 2, 0)),
                 fibres, (0.45, 1))


START, LEAD = -0.75, 1.6                        # where round the post the stair begins, and how many steps before it the rail does


def climb(radius: float, rise: float, turns: float, steps: int, up: float = 0, before: float = 0) -> curves.Curve:
    """The stair's helix at a height, begun some steps before the first."""
    more = 1 + before / steps
    return helix(radius, rise * more, turns * more, up - rise * (more - 1), START - tau * turns * (more - 1))


def stair(radius: float, rise: float, turns: float, steps: int, swept: str):
    """A cabinetmaker's model. One helix at three heights is the string, the soffit, the rail and where each tread and baluster stands."""
    foot, turn = 2.9, tau * turns / steps
    string, edge, rail, over = (climb(radius, rise, turns, steps, foot + up, before) for up, before in ((0, 0), (1.35, 0), (8.2, LEAD), (8.45, LEAD)))
    treads = curves.along(string, steps + 1)[:-1]
    half = edge.length() / steps / 4
    ends = curves.along(edge, 2 * steps, start=half, end=edge.length() - half)
    rest = curves.curve([place.position for place in curves.along(over, 40, start=swept)])
    newel, soffit = rail.points[0], shapes.xywh(-7.4, 1, 7.3, 0.16)
    return group(
        model(grown(solids.lathe(PLINTH, segments=128), "x", (0.45, 1)), material=WALNUT),
        model(turned(POST), position=(0, 1.6, 0), material=BOXWOOD),
        model(bent(curves.sweep(rail, RAIL, end=swept, segments=3), rail, float(swept.rstrip("%")) / 100), material=WALNUT),
        model(curves.tube(rest, 0.13), material=DRAWN),
        model(bent(curves.sweep(string, STRING, segments=3), string), material=BOXWOOD),
        model(bent(curves.sweep(string, soffit, segments=3), string, round_it=15), material=BOXWOOD),
        instances(model(lying(tread(radius - 0.1, turn), 0.42, 0.14), material=WALNUT),
                  [(0, place.position[1] + 0.54, 0) for place in treads],
                  rotation=[(0, atan2(place.position[0], place.position[2]) - pi / 2 + turn / 2, 0) for place in treads]),
        instances(model(turned(BALUSTER, 20), material=BOXWOOD), [place.position for place in ends]),
        model(turned(NEWEL), position=(newel[0], 1.6, newel[2]), material=BOXWOOD),
    )


def leg():
    whole, level, raised = grown(twisted_leg(), pith=2.4), 16.2, (0, 1.7, 0)
    block = lying(shapes.xywh(-2.3, -2.3, 4.6, 4.6, corner_radius=0.16), 7, 0.16, "y")
    lower, upper = (cut(whole, across((0, level, 0), (0, way, 0))) for way in (-1, 1))
    return group(
        *(model(part, material=worn, position=raised) for part, worn in zip(upper, (WALNUT, DRAWN))),
        *(model(part, material=worn) for part, worn in zip(lower, (WALNUT, DRAWN))),
        model(block, position=(0, 22.3 + raised[1], 0), material=WALNUT),
    )


def bottle(sections):
    rings = [model(curves.tube(ring_at(sections, height), 0.06, segments=2), material=DRAWN) for height, *_ in sections[1:4]]
    thread = helix(1.42, 1.5, 2.6, 21.3)
    return group(
        model(blown(sections), material=GLAZE), *rings,
        model(curves.sweep(thread, Path.polygon([(-0.06, -0.2), (0.2, -0.06), (0.2, 0.06), (-0.06, 0.2)]), segments=3), material=GLAZE),
    )


def cap():
    return model(lying(KNURL, 2, 0.18), material=WALNUT)


def tap():
    body = profile((0, 0), (2.7, 0), (2.7, 0.4), (1.9, 0.9, -0.4), (1.75, 6.6), (2.1, 6.8), (2.1, 7.4, 0.8), (1.6, 7.6), (0.95, 8.6, 0.4), (0, 8.6))
    nozzle = profile((0.6, 0), (1, 0), (1.12, 0.2, 0.5), (1.12, 1.3), (0.98, 1.4), (0.98, 1.6), (0.86, 1.9), (0.6, 1.9), (0.6, 0))
    arm = profile((0, 0), (0.42, 0), (0.28, 0.5, -0.3), (0.28, 1.9), (0.42, 2.05), (0.42, 2.25), (0.3, 2.4), (0.3, 3.2, 1.1), (0, 3.2))
    boss = profile((0, 0), (0.85, 0), (0.85, 0.5), (0.7, 0.7), (0.8, 0.9), (0.8, 1.6), (0, 2, 0.4))
    out = 1.7
    return group(
        model(solids.lathe(body), material=CHROME), model(curves.sweep(SPOUT, PIPE, segments=3), material=CHROME),
        model(solids.lathe(nozzle), position=(9.6, 14.8, 0), material=CHROME),
        group(
            model(solids.extrude(NUT, 1, bevel_size=0.16, bevel_segments=1), position=(0, 0, out), material=BRASS),
            cylinder(0.55, 2, position=(0, 0, out + 0.6), rotation=(pi / 2, 0, 0), material=CHROME),
            model(solids.lathe(boss), position=(0, 0, out + 1.1), rotation=(pi / 2, 0, 0), material=CHROME),
            instances(model(solids.lathe(arm, segments=32), material=CHROME), [(0, 0, out + 2.1)] * 4,
                      rotation=[(0, 0, 0.35 + at * pi / 2) for at in range(4)]),
            position=(0, 4, 0)),
    )


def chain(start, end, longer=1.25):
    line = hanging(start, end, longer)
    line = curves.curve([(x, max(y, 0.2), z) for x, y, z in line.points])
    beads = [place.position for place in curves.along(line, spacing=0.46)]
    return group(instances(sphere(0.19, material=CHROME), beads), model(curves.tube(line, 0.05, segments=3), material=CHROME))


def plug():
    return model(solids.lathe(profile((0, 0), (1.5, 0), (1.9, 0.7), (2.1, 0.75), (2.1, 1, 0.8), (0.6, 1.2), (0.3, 1.3), (0.3, 1.9, 1), (0, 1.9))), material=CHROME)


def shell_on_a_ring():
    whole = shell()
    return group(model(whole, position=(0, 0.2, 0) - lowest(whole), material=SHELL), torus(0.75, 0.17, position=(0, 0.17, 0), material=BRASS))


def twelve_sided():
    """The die, its numbers let into it."""
    return group(model(die(), material=RESIN), *(model(number, material=IVORY) for number in numerals()), position=(0, FACE * GOLDEN ** 2 / 2, 0))


def king_cross():
    return grown(solids.extrude(CROSS, 0.46, bevel_size=0.07), "y", (1, 0.3))


def king():
    return group(model(turned(KING), material=BOXWOOD), model(king_cross(), position=(0, 9.1, 0), material=BOXWOOD))


def rook():
    walls, *faces = castle()
    return group(model(grown(walls, pith=PITH), material=BOXWOOD), *(model(each, material=DRAWN) for each in faces))


def knight():
    return group(model(turned(FOOT), material=WALNUT), model(grown(horse_head(), "y", (1, 0.35)), position=(0.05, 1.35, 0), material=WALNUT))


def board(columns=3, rows=2, size=5.4, thick=0.9):
    squares = [model(lying(shapes.xywh(-size / 2, -size / 2, size, size), thick, 0.03), material=wood) for wood in (BOXWOOD, WALNUT)]
    places = [(column, line) for column in range(columns) for line in range(rows)]
    return [instances(square, [(size * column, 0, size * line) for column, line in places if (column + line) % 2 == colour])
            for colour, square in enumerate(squares)]
