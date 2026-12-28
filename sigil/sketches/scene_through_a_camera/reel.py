"""Six shots of the square, one after another, and the same square from outside with the camera at work in it."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from math import atan, atan2, degrees, hypot, pi

import numpy as np

from sigil import kit
from sigil.elements import Element, box, column, row, text
from sigil.signals import Readable, computed
from sigil.world import Mesh, camera, cylinder, group, instances, material, model, scene, sphere

from scene_through_a_camera.held import LEVEL, lens_that_holds
from scene_through_a_camera.lens import FILM_HIGH, axes, fov, turns
from scene_through_a_camera.masonry import Form, block, joined, rod, sheets
from scene_through_a_camera.page import INK, PAPER, RED, framed
from scene_through_a_camera.square import AIR, ON_A_SLAB, SLAB, SLAB_STONE, TREE, alive, lights, standing, swifts

WIDE, HIGH, BESIDE, OUT = 904, 603, 432, 394    # the picture, on a film three wide and two high, and how wide and how high the one from outside is
LASTS, SHEET = 6.0, 1.5                         # seconds to a shot, and how many times as high as the frame the picture is taken
STANDS = (-3.9, 1.15, 4.4)                      # where the camera of the first shot stands
BIRD = 0                                        # the swift that carries it


@dataclass
class At:
    """A camera at an instant of a shot. ``rise`` is how far its lens is raised, from 0 to 1 of what the sheet has room for."""
    eye: Sequence[float]
    toward: Sequence[float]
    millimetres: float
    up: Sequence[float] = (0, 1, 0)
    rise: float = 0.0


def smooth(share: float) -> float:
    return share * share * (3 - 2 * share)


def still(seconds: float) -> At:
    return At(STANDS, (-7.32, STANDS[1], -5.0), 17, rise=1.0)


def round_it(seconds: float) -> At:
    turn = pi / 2 - 2 * pi * seconds / 40
    x, z = TREE
    return At((x + 8.5 * np.sin(turn), 2.0 + 0.6, z + 8.5 * np.cos(turn)), (x, 2.0, z), 28)


def along(seconds: float) -> At:
    z = 8.0 - 2.4 * seconds
    return At((-21.2, 1.7, z), (-6.0, 2.4, z - 8.0), 24)


def up(seconds: float) -> At:
    share = smooth(seconds / LASTS)
    return At((7.5, 1.0 + 15.5 * share, 11.0 + 2.0 * share), (-3.5, 2.2 + 0.8 * share, -4.0), 24)


def carried(seconds: float) -> At:
    places, leaning = swifts(seconds + 4 * LASTS)
    about = matrix(leaning[BIRD])
    return At(places[BIRD] + about @ PERCH, places[BIRD] + about @ AHEAD, 20, tuple(about @ (0, 1, 0)))


def held(seconds: float) -> At:
    distance = 3.6 * (14.8 / 3.6) ** (0.5 - 0.5 * np.cos(pi * seconds / LASTS))
    return At((TREE[0], LEVEL, TREE[1] + distance), (TREE[0], LEVEL, TREE[1]), lens_that_holds(distance))


PERCH, AHEAD = np.array([0.0, 0.42, 1.15]), np.array([0.0, -0.55, -3.5])      # behind the bird's shoulders, looking past its head
SHOTS = [("Still", "the lens raised", still), ("Round", "kit.orbit_camera", round_it), ("Along", "position", along), ("Up", "position", up), ("Carried", "group(swift, camera)", carried), ("Held", "position and fov", held)]


def matrix(turned) -> np.ndarray:
    """The turns of a body about x, then y, then z, as one."""
    (cx, sx), (cy, sy), (cz, sz) = ((np.cos(turn), np.sin(turn)) for turn in turned)
    return np.array([[cy * cz, sx * sy * cz - cx * sz, cx * sy * cz + sx * sz], [cy * sz, cx * cz + sx * sy * sz, cx * sy * sz - sx * cz], [-sy, sx * cy, cx * cy]])


def struts(ends: np.ndarray, thick: float) -> dict:
    """Rods from point to point, as places, turns and sizes for so many of one rod a unit long."""
    ends = np.asarray(ends, float)
    way = ends[:, 1] - ends[:, 0]
    long = np.maximum(np.linalg.norm(way, axis=1), 1e-6)
    x, y, z = (way / long[:, None]).T
    # A rod stands along y: leaning it about x and then turning it about z brings it along any way.
    return dict(position=ends.mean(axis=1), rotation=np.column_stack([np.arcsin(np.clip(z, -1, 1)), np.zeros(len(x)), np.arctan2(-x, y)]), scale=np.column_stack([np.full(len(x), thick), long, np.full(len(x), thick)]))


def kept(at: At) -> float:
    """The angle from the bottom of the frame to its top, which is narrower the farther the frame lies from the middle of the scene."""
    head = 0.5 + at.rise * (SHEET - 1) / 2
    return atan(FILM_HIGH / at.millimetres * head) + atan(FILM_HIGH / at.millimetres * (1 - head))


def cone(at: At, reach: float) -> tuple[np.ndarray, list[tuple[np.ndarray, np.ndarray]]]:
    """What is kept, from the eye out to ``reach``, and closed there or where it meets the ground: its faces as triangles, and its edges.

    Each side of it is what lies between its upper ray and its lower one. A ray that would go under the paving ends on it, and the frame at
    the far end stands on the paving where its foot would be below.
    """
    ahead, right, above = axes(at.eye, at.toward, at.up)
    high = FILM_HIGH / at.millimetres * reach
    head, half, eye = high * (0.5 + at.rise * (SHEET - 1) / 2), high * 0.75, np.asarray(at.eye, float)
    middle, floor = eye + ahead * reach, 0.09

    def down_to_it(start: np.ndarray, end: np.ndarray) -> np.ndarray:
        return end if end[1] >= floor else start + (end - start) * (start[1] - floor) / (start[1] - end[1])

    sides = []
    for side in (-1, 1):
        upper, lower = (middle + side * half * right + level * above for level in (head, head - high))
        top, foot = down_to_it(eye, upper), down_to_it(eye, lower)
        # Where both rays are stopped by the ground there is no upright frame, and the far end is what lies between them.
        stands = down_to_it(upper, lower) if upper[1] > floor else foot
        sides.append([top, stands, foot])
    (one, one_stands, one_foot), (other, other_stands, other_foot) = sides
    faces = [(eye, one, other), (eye, one_foot, other_foot), *((eye, top, stands) for top, stands, _ in sides), *((eye, stands, foot) for _, stands, foot in sides), (one_foot, one_stands, other_stands), (one_foot, other_stands, other_foot)]
    edges = [(eye, one), (eye, other), (eye, one_foot), (eye, other_foot), (one, other), (one, one_stands), (other, other_stands), (one_stands, other_stands), (one_foot, one_stands), (other_foot, other_stands)]
    return np.array(faces), edges


def triangles(faces: np.ndarray) -> Mesh:
    return Mesh.triangles(faces.reshape(-1, 3).tolist(), list(range(3 * len(faces))))


def body() -> tuple[Form, Form, Form]:
    """A camera with a bellows, its lens at the origin and looking to -z: its boards, the folds between them, and the edges of both as rods."""
    folds, lines = [], []
    square = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for fold in range(8):
        for near, far in (((fold / 8, 0.0), ((fold + 0.5) / 8, 0.06)), (((fold + 0.5) / 8, 0.06), ((fold + 1) / 8, 0.0))):
            rings = [[(x * (0.24 + 0.16 * share + out), y * (0.24 + 0.16 * share + out), share * 0.95) for x, y in square] for share, out in (near, far)]
            folds += [[rings[0][side], rings[0][(side + 1) % 4], rings[1][(side + 1) % 4], rings[1][side]] for side in range(4)]
            if near[1]:
                lines += [rod(rings[0][side], rings[0][(side + 1) % 4], 0.014, 4) for side in range(4)]
    sizes = [(0, -0.36, -0.04, 0.72, 0.72, 0.09), (0, -0.52, 0.98, 1.04, 1.04, 0.14), (0, -0.7, 0.42, 0.18, 0.12, 1.5), (0, -0.16, -0.22, 0.32, 0.32, 0.32)]
    for x, y, z, wide, high, deep in sizes:
        corner = lambda a, b, c: (x + a * wide / 2, y + b * high, z + c * deep / 2)
        lines += [rod(corner(a, b, -1), corner(a, b, 1), 0.02, 4) for a in (-1, 1) for b in (0, 1)] + [rod(corner(a, 0, c), corner(a, 1, c), 0.02, 4) for a in (-1, 1) for c in (-1, 1)] + [rod(corner(-1, b, c), corner(1, b, c), 0.02, 4) for b in (0, 1) for c in (-1, 1)]
    return joined([block(*size) for size in sizes]), sheets(folds), joined(lines)


BODY = [(form.mesh(), worn) for form, worn in zip(body(), (material(RED, unlit=True, double_sided=True), material("#a3001f", unlit=True, double_sided=True), material(INK, unlit=True)))]
INK_RED, FAINT, VEIL = material(RED, unlit=True), material("#e07a86", unlit=True), material(RED + "30", unlit=True, alpha_mode="blend", double_sided=True)
OUTSIDE = dict(position=(-20.4, 111.5, 95.2), target=(4.8, 3.6, -5.9), fov="23.2deg")
REACHES = (13, 8.5, 12, 14, 9, None)            # how far each shot's cone is drawn, and the last as far as the tree


def reel(time: Readable[float]) -> list[Element]:
    place = computed(lambda: int(time() / LASTS) % len(SHOTS))
    seconds = computed(lambda: time() % LASTS)
    now = computed(lambda: SHOTS[place()][2](seconds()))
    x, z = TREE

    # A camera for each shot. The scene is seen through whichever of them camera= names.
    def through(number: int):
        shown = computed(lambda: SHOTS[number][2](seconds()))
        return camera(computed(lambda: tuple(shown().eye)), computed(lambda: tuple(shown().toward)), fov=computed(lambda: fov(shown().millimetres, SHEET)))

    on_the_bird = camera(tuple(PERCH), tuple(AHEAD), fov=fov(20, SHEET))
    flown = computed(lambda: swifts(time()))
    carrier = group(on_the_bird, position=computed(lambda: tuple(flown()[0][BIRD])), rotation=computed(lambda: tuple(flown()[1][BIRD])))
    orbit = kit.orbit_camera(seconds, 8.5, 0.6, period=-40, target=(x, 2.0, z), azimuth="90deg", fov=fov(28, SHEET))
    cameras = [through(0), orbit, through(2), through(3), on_the_bird, through(5)]
    tall = round(HIGH * SHEET)
    picture = scene(*standing(), *alive(time, lambda: now().eye), *lights(), carrier, *(one for one in cameras if one is not on_the_bird), camera=computed(lambda: cameras[place()]), width=WIDE, height=tall,
                    position="absolute", left=0, top=computed(lambda: (now().rise - 1) / 2 * (tall - HIGH)), **AIR)

    # The same instant from outside.
    outside = camera(OUTSIDE["position"], OUTSIDE["target"], fov=OUTSIDE["fov"])
    taken_in = computed(lambda: cone(now(), REACHES[place()] or now().eye[2] - z))
    edges = computed(lambda: struts(np.array([*taken_in()[1], (now().eye, (now().eye[0], 0, now().eye[2]))]), 0.09))
    ways = [np.array([shot(moment).eye for moment in np.linspace(0, LASTS, 61)], float) for _, _, shot in SHOTS]
    legs, others = ([struts(np.stack([way[:-1], way[1:]], axis=1), thick) for way in ways] for thick in (0.2, 0.1))
    faint = {name: np.concatenate([leg[name] for leg in others[1:]]) for name in others[0]}
    rods = lambda ends, worn=INK_RED: instances(cylinder(1, 1, material=worn), computed(lambda: ends()["position"]), rotation=computed(lambda: ends()["rotation"]), scale=computed(lambda: ends()["scale"]), cast_shadow=False)
    at_work = computed(lambda: legs[place()])
    dots = instances(sphere(0.34, material=INK_RED), computed(lambda: ways[place()][::10]), cast_shadow=False)
    veil = model(computed(lambda: triangles(taken_in()[0])), material=VEIL, cast_shadow=False)
    worker = group(*(model(mesh, material=worn, cast_shadow=False) for mesh, worn in BODY), position=computed(lambda: tuple(now().eye)), rotation=computed(lambda: turns(now().eye, now().toward, now().up)), scale=3.0)
    set_out = scene(*standing(land=False, ground=ON_A_SLAB), model(SLAB, material=SLAB_STONE), *alive(time, lambda: OUTSIDE["position"]), *lights(), outside, rods(edges), rods(lambda: faint, FAINT), rods(at_work), dots, veil, worker, width=BESIDE, height=OUT,
                    **{**AIR, "background": PAPER})

    def current(number: int):
        return computed(lambda: RED if place() == number else INK)

    away = computed(lambda: hypot(now().eye[0] - x, now().eye[2] - z))
    tilt = computed(lambda: degrees(atan2(now().toward[1] - now().eye[1], hypot(now().toward[0] - now().eye[0], now().toward[2] - now().eye[2]))))
    signed = lambda degrees_: f"{degrees_:+.0f}°".replace("+0", "0").replace("-0", "0").replace("-", "\N{MINUS SIGN}")
    figures = [("lens", computed(lambda: f"{now().millimetres:.0f} mm")), ("fov=, bottom to top of the scene", computed(lambda: f"{degrees(fov(now().millimetres, SHEET)):.0f}°")), ("the same, of what the frame keeps", computed(lambda: f"{degrees(kept(now())):.0f}°")),
               ("height of the lens", computed(lambda: f"{now().eye[1]:.1f} m")), ("to the tree", computed(lambda: f"{away():.1f} m")), ("tilt", computed(lambda: signed(tilt())))]
    captions = ("Level, with the lens raised, so that a tower stands up straight.", "Round the tree. What is behind it goes by.", "Outside the west wall. The piers go by fastest.", "A crane. The horizon goes up with it, and the ground opens.",
                "On the back of a swift, leaning as it leans.", "In and out against the lens.")
    return [
        row(framed(box(picture, width=WIDE, height=HIGH, position="relative", overflow="hidden"), WIDE, HIGH),
            column(framed(set_out, BESIDE, OUT), text(f"The red camera is as large as a hut, to be seen. It goes along the red line, a dot to each second, and the pale lines are the other shots. The scene is {SHEET:g} times as high as its frame, so that the lens can be raised in it.", classes="caption"),
                   column(*(row(text(name, classes="note", flex_grow=1), text(value, font_weight=700, font_size=15), padding=(3, 0), border_top=(1, "solid", kit.PALETTE.rule), align_items="baseline") for name, value in figures), gap=0), width=BESIDE, justify_content="space-between"), gap=24),
        column(kit.timeline([(number / 6, "") for number in range(7)], at=computed(lambda: (time() / LASTS % 6) / 6)),
               row(*(column(text(name, font_weight=700, font_size=15, color=current(number)), text(code, classes="code", color=current(number)), text(caption, classes="caption"), gap=3, flex_grow=1, flex_basis=0, padding_right=16)
                     for number, ((name, code, _), caption) in enumerate(zip(SHOTS, captions))), gap=0), gap=6),
    ]
