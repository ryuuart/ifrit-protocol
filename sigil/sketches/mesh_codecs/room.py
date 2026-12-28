"""The room the stone is seen in, and the steel that holds its pieces where they belong."""

from collections.abc import Sequence
from dataclasses import replace
from math import cos, sin

import numpy as np

from sigil import kit
from sigil.kit import LightPanel
from sigil.world import Mesh, camera, cuboid, cylinder, group, lumens, material, model, sphere, spot_light

from mesh_codecs.relief import FINE, FOOT, HEART, LEFT, heights
from mesh_codecs.stone import APART

PAPER = "#6f6a63"                       # what everything stands on, which goes up behind it as one sheet
#: A small warm lamp from far round to the side, which every hollow answers, and a cool strip across from it for the other edges.
PANELS = {
    "Key": LightPanel("-78deg", "31deg", 4.0, 0.9, 1.5, "#fff3e0", 6400, shadows=True),
    "Strip": LightPanel("72deg", "10deg", 4, 0.6, 4.4, "#dde7ff", 900),
    "Rim": LightPanel("152deg", "34deg", 4.5, 1.6, 2.4, "#ffffff", 1500, shadows=True),
    "Fill": LightPanel("14deg", "24deg", 7, 8, 5, "#ffeedd", 150),
}


def sweep(floor: float, back: float, reach: float, turned: float = 0.0):
    """A sheet that lies on the floor, bends and hangs behind, so that no line runs between the two."""
    bend = np.linspace(0, np.pi / 2, 14)
    round_by = 1.6 * reach
    down = np.concatenate([[(12 * reach, back)], np.column_stack([floor + round_by * (1 - np.sin(bend)), back + round_by * (1 - np.cos(bend))]), [(floor, 7 * reach)]])
    points = [[(x, y, z) for x in (-14 * reach, 14 * reach)] for y, z in down]
    # Each row faces the way the sheet does there.
    normals = [[(0, 0, 1)] * 2, *([(0, float(np.sin(each)), float(np.cos(each)))] * 2 for each in bend), [(0, 1, 0)] * 2]
    return model(Mesh.grid(points, normals), rotation=(0, turned, 0), material=material(PAPER, roughness=1, specular=0))


def lamps(panels, reach: float, target):
    """The panels' lamps. What a chisel leaves lies so slant to the key that it would shade itself, and is lifted off itself a little more."""
    return [replace(lamp, shadow_normal_bias=2.0) for lamp in kit.studio_lamps(panels, reach=reach, target=target)]


def lit(*things, view, target: Sequence[float] = (0, 0.3, 0.03), reach: float = 0.36, floor: float | None = 0.0, turned: float = 0.0, panels=PANELS, **said):
    """Things under the lamps of the sheet, on a paper that goes up behind them, where a lamp of its own makes a pool of light."""
    if floor is None:                       # seen against one colour, for what hangs free
        return kit.studio(*things, view, panels=panels, lamps=lamps(panels, reach, target), reach=reach, target=target, ground=PAPER, **{"background": PAPER} | said)
    wash = spot_light((target[0] + 0.2 * reach, target[1] + 0.35 * reach, -0.6 * reach), (target[0] + 0.45 * reach, target[1] + 0.7 * reach, -2.6 * reach),
                      intensity=lumens(2600, 2.0 * reach), color="#fff1dd", inner_cone_angle="0deg", outer_cone_angle="66deg")
    return kit.studio(*things, sweep(floor, -2.6 * reach, reach, turned), wash, view, panels=panels, lamps=lamps(panels, reach, target), reach=reach, target=target, ground=PAPER, **{"background": PAPER} | said)


STEEL = material("#2a2b2d", metallic=0.9, roughness=0.42)
FELT = material("#101010", roughness=1)
BACK = -0.020                           # how far behind the stone the steel runs


def height_at(x: float, y: float) -> float:
    """How far forward the whole carving comes at a place of its plan."""
    return float(heights()[round((x - LEFT) / FINE), round((y - FOOT) / FINE)])


def rod(start, end, thick: float, stuff=STEEL):
    """A round bar from one place to another."""
    start, end = np.array(start, float), np.array(end, float)
    way = end - start
    length = float(np.linalg.norm(way))
    x, y, z = way / length
    turn = np.array([z, 0, -x, 1 + y])                       # carries the upright into the way it goes
    turn = turn / np.linalg.norm(turn) if np.linalg.norm(turn) > 1e-6 else (1, 0, 0, 0)
    return cylinder(thick, length, position=tuple((start + end) / 2), rotation=tuple(turn), material=stuff)


def claw(x: float, y: float, behind: float, grip: tuple[float, float], by):
    """A finger that comes round the edge of the stone at a place where there is none, and is bent in over it to rest on felt."""
    front = height_at(*grip) + 0.0022
    to_x, to_y = grip[0] + by[0], grip[1] + by[1]
    return [rod((x, y, behind), (x, y, front + 0.0022), 0.0021), rod((x, y, front + 0.0022), (to_x, to_y, front + 0.0022), 0.0021),
            cuboid(0.009, 0.009, 0.0026, radius=0.001, position=(to_x, to_y, front - 0.0004), material=FELT)]


def measure(x: float, y: float, z: float):
    """A bar of ten centimetres in black and white, as is laid beside whatever is photographed."""
    return [cuboid(0.02, 0.004, 0.014, position=(x + 0.02 * place, y + 0.002, z), material=material("#f1efe9" if place % 2 else "#141414", roughness=0.7)) for place in range(5)]


def seen(from_x: float = 0.60, from_y: float = 0.44, from_z: float = 1.98, target=(0.0, 0.300, 0.03), lens: str = "21deg"):
    return camera((from_x, from_y, from_z), target, fov=lens)


def notch(between: float, far: float, by=(0, 0, 0)) -> tuple[float, float]:
    """A place between two lobes of the palmette, so many of them round from the upright and so far from the heart."""
    return HEART[0] + far * sin(0.372 * between) + by[0], HEART[1] + far * cos(0.372 * between) + by[1]


def mount():
    """A plate, a post behind the stone, and for every piece that does not stand by itself an arm with fingers at its notches."""
    held = [cuboid(0.520, 0.020, 0.135, radius=0.002, position=(0.004, -0.0135, 0.040), material=STEEL),
            rod((0.02, -0.004, BACK), (0.02, 0.420, BACK), 0.0062), sphere(0.0064, position=(0.02, 0.420, BACK), material=STEEL)]
    for name, arm, fingers in (("crown", 0.395, ((-1.5, 0.232), (-0.5, 0.262), (0.5, 0.262))), ("right", 0.330, ((2.5, 0.222), (3.5, 0.196)))):
        by, start = APART[name], (0.02, arm, BACK)
        for between, far in fingers:
            place = notch(between, far, by)
            held += [rod(start, (*place, BACK), 0.0030), *claw(*place, BACK, notch(between, far - 0.024), by)]
    return group(*held)
