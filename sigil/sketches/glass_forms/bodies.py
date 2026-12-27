"""Bodies of glass that have a name, each both as a mesh and as the cells that light is followed through."""

from collections.abc import Sequence
from itertools import combinations
from math import atan2, cos, pi, sin, sqrt, tau
from typing import NamedTuple

import numpy as np

from sigil import solids
from sigil.world import Mesh

from .light import AIR, Cell, Side, Stuff, ball, flat, moved, round_y, turned

SMOOTH = 160                                    # how many sides a round body has


class Body(NamedTuple):
    mesh: Mesh
    cells: list[Cell]
    deep: float                                 # from its front to its back


def joined(*meshes: Mesh) -> Mesh:
    points, normals, places, corners = [], [], [], []
    for mesh in meshes:
        at, facing, where, triangles = mesh.measures
        corners += [corner + len(points) for corner in triangles]
        points += at
        normals += facing
        places += where
    return Mesh.triangles(points, corners, normals, places)


def carried(mesh: Mesh, turn=np.eye(3), by=(0, 0, 0)) -> Mesh:
    """A mesh turned by a matrix and moved."""
    points, normals, places, corners = mesh.measures
    return Mesh.triangles((np.array(points) @ np.transpose(turn) + by).tolist(), corners, (np.array(normals) @ np.transpose(turn)).tolist(), places)


def about(axis: int, angle: float) -> np.ndarray:
    """The matrix of a turn about x, y or z."""
    one, two = [(1, 2), (2, 0), (0, 1)][axis]
    turn = np.eye(3)
    turn[one, one] = turn[two, two] = cos(angle)
    turn[one, two], turn[two, one] = -sin(angle), sin(angle)
    return turn


def faceted(cell: Cell) -> Mesh:
    """The mesh of a cell whose sides are all planes: a face to each, with hard edges."""
    facing = np.array([side.line for side in cell.sides])
    reach = np.array([-side.level for side in cell.sides])
    threes = np.array(list(combinations(range(len(facing)), 3)))
    three = facing[threes]
    solved = np.abs(np.linalg.det(three)) > 1e-6
    points = np.linalg.solve(three[solved], reach[threes[solved]][..., None])[..., 0]
    points = points[(points @ facing.T <= reach + 1e-7).all(1)]
    at, normals, corners = [], [], []
    for way, far in zip(facing, reach):
        face = np.unique(points[np.abs(points @ way - far) < 1e-6].round(7), axis=0)
        if len(face) < 3:
            continue
        middle = face.mean(0)
        right = np.cross((0, 1, 0) if abs(way[1]) < 0.9 else (1, 0, 0), way)
        above = np.cross(way, right)
        face = face[np.argsort([atan2((point - middle) @ above, (point - middle) @ right) for point in face])]
        for step in range(1, len(face) - 1):
            corners += [len(at), len(at) + step, len(at) + step + 1]
        at += face.tolist()
        normals += [way.tolist()] * len(face)
    return Mesh.triangles(at, corners, normals)


def of_planes(*cells: Cell, deep: float) -> Body:
    return Body(joined(*map(faceted, cells)), list(cells), deep)


def box_of(wide: float, high: float, deep: float, stuff: Stuff, cut: float = 0.02, turn: float = 0) -> Cell:
    """A slab with its edges cut off, turned about z."""
    ways = [(1, 0, wide / 2), (-1, 0, wide / 2), (0, 1, high / 2), (0, -1, high / 2)]
    sides = [flat((0, 0, way), deep / 2) for way in (1, -1)] + [flat((x, y, 0), reach) for x, y, reach in ways]
    sides += [flat((x, y, way), (reach + deep / 2 - cut) / sqrt(2)) for x, y, reach in ways for way in (1, -1) if cut]
    return turned([Cell(sides, stuff)], about(2, turn))[0]


def pane(stuff: Stuff, wide: float = 0.78, high: float = 0.86, deep: float = 0.22) -> Body:
    return of_planes(box_of(wide, high, deep, stuff, cut=0.09), deep=deep)


def round_ball(stuff: Stuff, radius: float = 0.46, bubbles=()) -> Body:
    """A ball, with bubbles of air in it, each a place and a radius."""
    return Body(solids.superellipsoid((radius,) * 3, 2, width_segments=SMOOTH, height_segments=SMOOTH // 2),
                [Cell([ball((0, 0, 0), radius)], stuff), *(Cell([ball(place, size)], AIR) for place, size in bubbles)], 2 * radius)


def lens(stuff: Stuff, radius: float = 0.48, curve: float = 0.62, rim: float = 0.02) -> Body:
    """Two caps of balls of radius ``curve`` back to back, facing the eye."""
    middle = sqrt(curve ** 2 - radius ** 2) - rim / 2
    around = Side(np.diag([1.0, 1, 0]), np.zeros(3), -radius ** 2)
    cap = [(radius * sin(pi / 2 * at / 24), sqrt(curve ** 2 - (radius * sin(pi / 2 * at / 24)) ** 2) - middle) for at in range(25)]
    mesh = solids.lathe([*cap, *((out, -up) for out, up in reversed(cap))], segments=SMOOTH)
    return Body(carried(mesh, about(0, pi / 2)), [Cell([ball((0, 0, -middle), curve), ball((0, 0, middle), curve), around], stuff)],
                2 * (curve - middle))


def tumbler(stuff: Stuff, high: float = 1.0, foot: float = 0.34, mouth: float = 0.42, wall: float = 0.035, floor: float = 0.12,
            holds: Stuff | None = None, level: float = 0.66, climb: float = 0.035, inside: tuple[Cell, ...] = ()) -> Body:
    """A glass that stands on y = 0, with a thick foot, and what is poured into it and stands in it."""
    def out(y):
        return foot + (mouth - foot) * y / high
    cells = [round_y((foot, 0), (mouth, high), stuff), round_y((out(floor) - wall, floor), (mouth - wall + 0.002, high + 0.02), AIR)]
    if holds:
        edge = out(level) - wall                # the liquid climbs the wall it wets, and lies hollow in its own rim
        cells += [round_y((out(floor) - wall, floor), (out(level + climb) - wall, level + climb), holds),
                  round_y((edge - 1.4 * climb, level), (edge + 0.002, level + climb + 0.001), AIR)]
    mesh = solids.lathe([(0, 0), (foot, 0), (mouth, high), (mouth - wall, high), (out(floor) - wall, floor), (0, floor)], segments=SMOOTH)
    return Body(mesh, [*cells, *inside], 2 * mouth)


def flask(stuff: Stuff, wide: float = 0.47, shoulder: float = 0.78, neck: float = 0.13, high: float = 1.12, wall: float = 0.03,
          floor: float = 0.09) -> Body:
    """A cone with a neck and a lip, its floor thicker than its wall."""
    slope = (neck - wide) / shoulder
    inner = wide + slope * floor - wall * sqrt(1 + slope ** 2)
    top = floor + (inner - neck + wall) / -slope
    cells = [round_y((wide, 0), (neck, shoulder), stuff), round_y((neck, shoulder), (neck, high - 0.05), stuff),
             round_y((neck + 0.035, high - 0.05), (neck + 0.035, high), stuff),
             round_y((inner, floor), (neck - wall, top), AIR), round_y((neck - wall, top), (neck - wall, high + 0.1), AIR)]
    mesh = solids.lathe([(0, 0), (wide, 0), (neck, shoulder), (neck, high - 0.05), (neck + 0.035, high - 0.05), (neck + 0.035, high),
                         (neck - wall, high), (neck - wall, top), (inner, floor), (0, floor)], segments=SMOOTH)
    return Body(mesh, cells, 2 * wide)


def prism(stuff: Stuff, side: float = 0.6, high: float = 0.8, turn: float = 0, cut: float = 0) -> Body:
    """Three faces at 60 degrees, standing on end about the origin, with so much cut off each edge."""
    reach, ways = side / (2 * sqrt(3)), [(sin(turn + tau * at / 3), cos(turn + tau * at / 3)) for at in range(3)]
    sides = [flat((x, 0, z), reach) for x, z in ways] + [flat((0, way, 0), high / 2) for way in (1, -1)]
    if cut:
        sides += [flat((-x, 0, -z), 2 * reach - cut) for x, z in ways]
        sides += [flat((x, way, z), (reach + high / 2 - cut) / sqrt(2)) for x, z in ways for way in (1, -1)]
    return of_planes(Cell(sides, stuff), deep=side * sqrt(3) / 2)


def cut(stuff: Stuff, size: float = 0.44, sides: int = 8) -> Body:
    """A decanter's stopper: a flat top, three rings of faces, and a flat foot."""
    rings = (0.62, 0.0, 0.86), (0.05, 0.5, 0.94), (-0.62, 0.0, 0.88)
    faces = [flat((sqrt(1 - up * up) * sin(tau * (at + step) / sides), up, sqrt(1 - up * up) * cos(tau * (at + step) / sides)), reach * size)
             for up, step, reach in rings for at in range(sides)]
    return of_planes(Cell([*faces, flat((0, 1, 0), 0.72 * size), flat((0, -1, 0), 0.8 * size)], stuff), deep=2 * size)


def letter(stuff: Stuff, thick: float = 0.17, deep: float = 0.24) -> Body:
    """An A of three bars whose edges are cut off, so that light finds a slope along each."""
    lean = 0.33
    bars = [Cell([*moved_sides(box_of(thick, 1.1, deep, stuff, cut=0.08, turn=-way * lean), (-way * 0.185, 0, 0)),
                  flat((0, 1, 0), 0.45), flat((0, -1, 0), 0.45)], stuff) for way in (-1, 1)]
    across = Cell([*moved_sides(box_of(0.4, thick * 0.9, deep, stuff, cut=0.08), (0, -0.17, 0))], stuff)
    return of_planes(*bars, across, deep=deep)


def moved_sides(cell: Cell, by) -> list[Side]:
    return [flat(side.line, -side.level + side.line @ np.asarray(by, float)) for side in cell.sides]


FOUR = [((-0.2, 0.2), 0.23), ((0.27, 0.27), 0.15), ((0.16, -0.2), 0.27), ((-0.3, -0.27), 0.13)]


def drops(stuff: Stuff, places: Sequence[tuple[tuple[float, float], float]] = tuple(FOUR), deep: float = 0.55) -> Body:
    """Drops that hang on a pane, each half of a ball that is squeezed to a part of its radius."""
    meshes, cells = [], []
    for (x, y), radius in places:
        round_ = solids.superellipsoid((radius, radius, radius * deep), 2, width_segments=80, height_segments=48)
        meshes.append(carried(round_, by=(x, y, 0)))
        cells.append(Cell([ball((x, y, 0), (radius, radius, radius * deep)), flat((0, 0, -1), 0)], stuff))
    return Body(joined(*meshes), cells, deep * max(radius for _, radius in places))


def lowered(body: Body, by: float = 0.5) -> Body:
    return Body(carried(body.mesh, by=(0, -by, 0)), moved(body.cells, (0, -by, 0)), body.deep)


def turning(body: Body, *turns: tuple[int, float]) -> Body:
    """A body turned about its middle, each turn about x, y or z."""
    turn = np.eye(3)
    for axis, angle in turns:
        turn = about(axis, angle) @ turn
    return Body(carried(body.mesh, turn), turned(body.cells, turn), body.deep)
