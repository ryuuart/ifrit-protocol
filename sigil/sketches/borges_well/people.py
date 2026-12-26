"""Those at the rails, from the third floor down: the bodies that were tailored for the section of the same library, given a skin
that light falls on. One of them walks, round and round the well.
"""

from functools import cache
from math import atan2, cos, pi, radians, sin

import numpy as np
from borges_library.bodies import DOES, STANDS, body, walking

from sigil.signals import computed
from sigil.world import Mesh, group, material, model

from .sight import level

STUFFS = {"skin": ("#7d6450", 0.8), "throat": ("#7d6450", 0.8), "hair": ("#241c15", 0.8), "grey": ("#8d897e", 0.8), "cloth": ("#23221f", 1), "shoe": ("#14110e", 0.5),
          "felt": ("#2f302c", 1), "leaf": ("#a89f83", 1), "calf": ("#5a4029", 0.6)}
COATS = {"dust": "#5f5b4f", "pale": "#7d7869", "slate": "#364046", "umber": "#41372d", "brown": "#372f27"}


@cache
def skins(does, dress, phase=None):
    """The surfaces of a body, one mesh to a stuff."""
    pose = dict(walking(phase)) if does == "walks" else STANDS | DOES[does]
    nets = {}
    for part in body(pose, 0.8, dress, (0, 9, 0)):
        nets.setdefault(part.stuff, []).append(part)
    made = {}
    for stuff, parts in nets.items():
        points, normals, faces, count = [], [], [], 0
        for part in parts:
            places = np.asarray(part.net, float)
            rows, columns = places.shape[:2]
            normal = np.cross(np.gradient(places, axis=0), np.gradient(places, axis=1))
            normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-12)
            corner = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
            if part.kept is not None and stuff in ("hair", "grey"):  # hair stops at a line
                kept = np.asarray(part.kept).ravel() > 0
                corner = corner[kept[corner] & kept[corner + 1] & kept[corner + columns] & kept[corner + columns + 1]]
            faces.append(np.stack([corner, corner + columns, corner + 1, corner + 1, corner + columns, corner + columns + 1], -1) + count)
            points.append(places.reshape(-1, 3))
            normals.append(normal.reshape(-1, 3))
            count += rows * columns
        made[stuff] = Mesh.triangles(np.concatenate(points).tolist(), np.concatenate(faces).ravel().tolist(), normals=np.concatenate(normals).tolist())
    return made


def person(does, dress, phase=None, **placing):
    """One of them, in what he does and at which part of his step."""
    parts = []
    for stuff, mesh in skins(does, dress, phase).items():
        paint, rough = (COATS[dress.coat], 1) if stuff == "coat" else STUFFS[stuff]
        parts.append(model(mesh, material=material(paint, roughness=rough, specular=0.3, double_sided=True)))
    return group(parts, **placing)


def stands(place, toward):
    """Where a body is put and how it is turned, by a place and where it looks, both across the sheet and up it from the axis."""
    here, there = level(*place), level(*toward)
    away = there - here
    return here, atan2(away[0], away[2])


def at_rails(of, cast, shown):
    """Those who stay where they are: by floor what each does, his dress, at which angle of the sheet, how far out, and how far
    from the way to the axis he is turned."""
    people = []
    for floor, does, dress, turn, out, aside in cast:
        way = radians(turn)
        place = np.array([cos(way), sin(way)]) * out
        here, facing = stands(place, (0, 0))
        people.append(person(does, dress, position=tuple(here - (0, of.storey * floor, 0)), rotation=(0, facing + radians(aside), 0), visible=shown(floor)))
    return people


PHASES, STRIDE = 10, 0.90                                    # pictures to two steps, and the metres that those take him


def walker(of, floor, dress, time, shown, pace=0.75):
    """One who walks round a well for ever, by the way that all feet go."""
    lane = (of.rim + 0.20) * 3**0.5 / 2 + 0.21
    turns = np.linspace(0, 2 * pi, 721)
    within = np.abs(turns % (pi / 3) - pi / 6)              # how far he is from the middle of a side
    far = lane / np.cos(within) * (1 - 0.35 * (1 / np.cos(within) - 1))  # he cuts the corners a little
    line = level(far * np.cos(turns), far * np.sin(turns))
    gone = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])

    def at():
        along = (pace * time()) % gone[-1]
        return np.array([np.interp(along, gone, line[:, part]) for part in range(3)]), np.array([np.interp((along + 0.2) % gone[-1], gone, line[:, part]) for part in range(3)])

    def turned():
        here, there = at()
        return (0, atan2(there[0] - here[0], there[2] - here[2]), 0)

    phase = computed(lambda: int(pace * time() / STRIDE * PHASES) % PHASES)
    steps = [person("walks", dress, index / PHASES, visible=computed(lambda index=index: phase() == index)) for index in range(PHASES)]
    return group(steps, position=computed(lambda: tuple(at()[0] - (0, of.storey * floor, 0))), rotation=computed(turned), visible=shown)
