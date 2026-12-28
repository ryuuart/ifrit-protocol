"""Six shots of the square, one after another, and the same square from outside with the camera at work in it."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from math import atan2, degrees, hypot, pi

import numpy as np

from sigil import kit
from sigil.elements import Element, box, column, row, text
from sigil.signals import Readable, computed
from sigil.world import camera, cylinder, group, instances, material, model, scene, sphere

from scene_through_a_camera.held import LEVEL, lens_that_holds
from scene_through_a_camera.lens import FILM_HIGH, axes, fov, turns
from scene_through_a_camera.masonry import block, joined, sheets
from scene_through_a_camera.page import INK, PAPER, RED, framed
from scene_through_a_camera.square import AIR, SLAB, SLAB_STONE, TREE, alive, lights, standing, swifts

WIDE, HIGH, BESIDE = 904, 603, 432              # the picture, on a film three wide and two high, and the one from outside beside it
LASTS, SHEET = 6.0, 1.5                         # seconds to a shot, and how many times as high as the frame the picture is taken
STANDS = (-6.9, 1.55, 11.2)                     # where the camera of the first shot stands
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
    return At(STANDS, (-2.9, STANDS[1], -10), 20, rise=1.0)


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


def cone(at: At, reach: float) -> np.ndarray:
    """The eye and the four corners of what is kept, so far off."""
    ahead, right, above = axes(at.eye, at.toward, at.up)
    high = FILM_HIGH / at.millimetres * reach
    head, half = high * (0.5 + at.rise * (SHEET - 1) / 2), high * 0.75
    middle = np.asarray(at.eye, float) + ahead * reach
    return np.array([at.eye, *(middle + side * half * right + level * above for side, level in ((-1, head), (1, head), (1, head - high), (-1, head - high)))])


def body() -> object:
    """A camera with a bellows, its lens at the origin and looking to -z: two boards and the folds between them, on a rail."""
    folds = []
    for fold in range(10):
        one, two = fold / 10, (fold + 1) / 10
        for near, far in (((one, 0.0), ((one + two) / 2, 0.05)), (((one + two) / 2, 0.05), (two, 0.0))):
            rings = [[(x * (0.24 + 0.16 * share + out), y * (0.24 + 0.16 * share + out), share * 0.95) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for share, out in (near, far)]
            folds += [[rings[0][side], rings[0][(side + 1) % 4], rings[1][(side + 1) % 4], rings[1][side]] for side in range(4)]
    boards = [block(0, -0.36, -0.04, 0.72, 0.72, 0.09), block(0, -0.52, 0.98, 1.04, 1.04, 0.12), block(0, -0.68, 0.42, 0.16, 0.1, 1.5), block(0, -0.14, -0.2, 0.28, 0.28, 0.3), block(0, -0.62, 0, 0.1, 0.3, 0.1), block(0, -0.62, 1.0, 0.1, 0.2, 0.1)]
    return joined([*boards, sheets(folds)]).mesh()


CAMERA_BODY = body()
ENAMEL = material(RED, roughness=0.55, double_sided=True)
INK_RED, VEIL = material(RED, unlit=True), material(RED + "2a", unlit=True, alpha_mode="blend", double_sided=True)
OUTSIDE = dict(position=(49, 88, 62), target=(-0.2, 3.2, -3.4), fov=fov(35))
REACHES = (17, 8.5, 12, 14, 9, None)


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
    reach = computed(lambda: REACHES[place()] or now().eye[2] - z)
    corners = computed(lambda: cone(now(), reach()))
    edges = computed(lambda: struts(np.array([(corners()[0], corners()[corner]) for corner in range(1, 5)] + [(corners()[corner], corners()[corner % 4 + 1]) for corner in range(1, 5)]
                                            + [(now().eye, (now().eye[0], 0, now().eye[2]))]), 0.07))
    walked = computed(lambda: np.array([SHOTS[place()][2](moment).eye for moment in np.linspace(0, LASTS, 61)], float))
    path = computed(lambda: struts(np.stack([walked()[:-1], walked()[1:]], axis=1), 0.1))
    corner = [(-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1)]
    faces = sheets([[(0, 0, 0), corner[side], corner[(side + 1) % 4], (0, 0, 0)] for side in range(4)])

    def veil_size() -> tuple[float, float, float]:
        deep, high = reach(), FILM_HIGH / now().millimetres * reach()
        return high * 0.75, high / 2, deep

    turned = computed(lambda: turns(now().eye, now().toward, now().up))
    veil = model(faces.mesh(), material=VEIL, cast_shadow=False, position=computed(lambda: tuple(now().eye)), rotation=turned, scale=computed(veil_size), visible=computed(lambda: now().rise == 0))
    worker = model(CAMERA_BODY, material=ENAMEL, position=computed(lambda: tuple(now().eye)), rotation=turned, scale=2.6, cast_shadow=False)
    rods = lambda ends: instances(cylinder(1, 1, material=INK_RED), computed(lambda: ends()["position"]), rotation=computed(lambda: ends()["rotation"]), scale=computed(lambda: ends()["scale"]), cast_shadow=False)
    dots = instances(sphere(0.24, material=INK_RED), computed(lambda: walked()[::10]), cast_shadow=False)
    set_out = scene(*standing(land=False, ground=7), model(SLAB, material=SLAB_STONE), *alive(time, lambda: OUTSIDE["position"]), *lights(), outside, rods(edges), rods(path), dots, veil, worker, width=BESIDE, height=HIGH,
                    **{**AIR, "background": PAPER})

    def current(number: int):
        return computed(lambda: RED if place() == number else INK)

    away = computed(lambda: hypot(now().eye[0] - x, now().eye[2] - z))
    tilt = computed(lambda: degrees(atan2(now().toward[1] - now().eye[1], hypot(now().toward[0] - now().eye[0], now().toward[2] - now().eye[2]))))
    figures = [("lens", computed(lambda: f"{now().millimetres:.0f} mm")), ("fov=", computed(lambda: f"{degrees(fov(now().millimetres)):.0f}°")), ("height", computed(lambda: f"{now().eye[1]:.1f} m")),
               ("to the tree", computed(lambda: f"{away():.1f} m")), ("tilt", computed(lambda: f"{tilt():+.0f}°".replace("-", "\N{MINUS SIGN}").replace("+0", "0").replace("\N{MINUS SIGN}0", "0")))]
    captions = ("Level, with the lens raised, so that a tower stands up straight.", "Round the tree. What is behind it goes by.", "Outside the west wall. The piers go by fastest.", "A crane. The horizon goes up with it, and the ground opens.",
                "On the back of a swift, leaning as it leans.", "In and out against the lens.")
    return [
        row(framed(box(picture, width=WIDE, height=HIGH, position="relative", overflow="hidden"), WIDE, HIGH),
            column(framed(set_out, BESIDE, HIGH), width=BESIDE), gap=24),
        column(kit.timeline([(number / 6, "") for number in range(7)], at=computed(lambda: (time() / LASTS % 6) / 6)),
               row(*(column(text(name, font_weight=700, font_size=15, color=current(number)), text(code, classes="code", color=current(number)), text(caption, classes="caption"), gap=3, flex_grow=1, flex_basis=0, padding_right=16)
                     for number, ((name, code, _), caption) in enumerate(zip(SHOTS, captions))), gap=0), gap=6),
        row(*(row(text(name, classes="note", flex_grow=0), text(value, font_weight=700, font_size=26, letter_spacing=-0.6), gap=8, align_items="baseline", justify_content="flex-start", width=218) for name, value in figures), text("The red camera is as large as a cart, to be seen. A dot to each second of its path.", classes="caption", flex_grow=1, flex_basis=0), gap=8, align_items="baseline"),
    ]
