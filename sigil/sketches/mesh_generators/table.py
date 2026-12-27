"""What stands on the table, each a group of the meshes it is made of, in what they are made of. Each stands at y = 0 about its own middle."""

from math import atan2, pi, tau

from sigil import Path, curves, shapes, solids
from sigil.world import cuboid, cylinder, group, instances, model, sphere

from .carving import across, cut
from .things import (
    BALUSTER, BOXWOOD, BRASS, CHROME, CROSS, DRAWN, FOOT, GLAZE, KING, KNURL, NEWEL, NUT, PLINTH, POST, RAIL, SPOUT, WALNUT,
    blown, castle, hanging, helix, horse_head, profile, ring_at, tread, twisted_leg,
)


def stair(radius: float, rise: float, turns: float, steps: int, swept: str):
    """A cabinetmaker's model. One helix at three heights is the string, the soffit, the rail and where each tread and baluster stands."""
    foot, start = 2.9, -2.3

    def climb(up):
        return helix(radius, rise, turns, up, start)

    treads, ends = curves.along(climb(foot), steps + 1)[:-1], curves.along(climb(foot + 1.35), 2 * steps + 1)
    turned = tau * turns / steps
    rest = curves.curve([place.position for place in curves.along(climb(foot + 8.45), 40, start=swept)])
    bottom = climb(0).points[0]
    return group(
        model(solids.lathe(PLINTH, segments=128), material=WALNUT),
        model(solids.lathe(POST), position=(0, 1.6, 0), material=BOXWOOD),
        model(curves.sweep(climb(foot + 8.2), RAIL, end=swept, segments=3), material=WALNUT),
        model(curves.tube(rest, 0.11), material=DRAWN),
        model(curves.sweep(climb(foot), shapes.xywh(-0.22, -1.35, 0.44, 2.6), segments=3), material=BOXWOOD),
        model(curves.sweep(climb(foot), shapes.xywh(-7.4, 1, 7.3, 0.16), segments=3), material=BOXWOOD),
        instances(model(solids.extrude(tread(radius - 0.1, turned), 0.42, bevel_size=0.14), material=WALNUT),
                  [(0, place.position[1] + 0.75, 0) for place in treads],
                  rotation=[(-pi / 2, atan2(place.position[0], place.position[2]) - pi / 2 + turned / 2, 0) for place in treads]),
        instances(model(solids.lathe(BALUSTER, segments=20), material=BOXWOOD), [place.position for place in ends[1:]]),
        model(solids.lathe(NEWEL), position=(bottom[0], 1.6, bottom[2]), material=BOXWOOD),
    )


def leg():
    whole = twisted_leg()
    level = 16.2
    lower = cut(whole, across((0, level, 0), (0, -1, 0)))
    upper = cut(whole, across((0, level, 0), (0, 1, 0)))
    raised = (0, 1.7, 0)
    return group(
        model(upper[0], material=WALNUT, position=raised), model(upper[1], material=DRAWN, position=raised),
        model(lower[0], material=WALNUT), model(lower[1], material=DRAWN),
        cuboid(4.6, 7, 4.6, radius=0.16, position=(0, 25.8 + 1.7, 0), material=WALNUT),
    )


def bottle(sections):
    rings = [model(curves.tube(ring_at(sections, height), 0.06, segments=2), material=DRAWN) for height, *_ in sections[1:4]]
    thread = helix(1.42, 1.5, 2.6, 21.3)
    return group(
        model(blown(sections), material=GLAZE), *rings,
        model(curves.sweep(thread, Path.polygon([(-0.06, -0.2), (0.2, -0.06), (0.2, 0.06), (-0.06, 0.2)]), segments=3), material=GLAZE),
    )


def cap():
    return model(solids.extrude(KNURL, 2, bevel_size=0.18, bevel_segments=1), position=(0, 1, 0), rotation=(-pi / 2, 0, 0), material=WALNUT)


def tap():
    body = profile((0, 0), (2.7, 0), (2.7, 0.4), (1.9, 0.9, -0.4), (1.75, 6.6), (2.1, 6.8), (2.1, 7.4, 0.8), (1.6, 7.6), (0.95, 8.6, 0.4), (0, 8.6))
    nozzle = profile((0.6, 0), (1, 0), (1.12, 0.2, 0.5), (1.12, 1.3), (0.98, 1.4), (0.98, 1.6), (0.86, 1.9), (0.6, 1.9), (0.6, 0))
    arm = profile((0, 0), (0.42, 0), (0.28, 0.5, -0.3), (0.28, 1.9), (0.42, 2.05), (0.42, 2.25), (0.3, 2.4), (0.3, 3.2, 1.1), (0, 3.2))
    boss = profile((0, 0), (0.85, 0), (0.85, 0.5), (0.7, 0.7), (0.8, 0.9), (0.8, 1.6), (0, 2, 0.4))
    out = 1.7
    return group(
        model(solids.lathe(body), material=CHROME), model(curves.tube(SPOUT, 0.85, radial_segments=40, segments=3), material=CHROME),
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


def king():
    return group(model(solids.lathe(KING), material=BOXWOOD),
                 model(solids.extrude(CROSS, 0.42, bevel_size=0.07), position=(0, 9.1, 0), material=BOXWOOD))


def rook():
    walls, *faces = castle()
    return group(model(walls, material=BOXWOOD), *(model(each, material=DRAWN) for each in faces))


def knight():
    return group(model(solids.lathe(FOOT), material=WALNUT), model(horse_head(), position=(0.05, 1.35, 0), material=WALNUT))


def board(columns=3, rows=2, size=5.4, thick=0.9):
    return [cuboid(size, thick, size, radius=0.03, position=(size * column, thick / 2, size * line), material=(BOXWOOD, WALNUT)[(column + line) % 2])
            for column in range(columns) for line in range(rows)]
