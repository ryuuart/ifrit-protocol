"""Level, tilted, rolled and risen: what becomes of a tower's two edges, which are parallel, by how the film stands."""

from math import atan2, cos, degrees, hypot, pi, sin, tan

import numpy as np

from sigil import kit
from sigil.elements import Element, box, canvas, column, text
from sigil.world import camera

from scene_through_a_camera.lens import Seen
from scene_through_a_camera.page import ASH, INK, RED, framed, red
from scene_through_a_camera.square import SHAFT, TOWER, TOWER_WIDE
from scene_through_a_camera.stills import photographed

WIDE, HIGH = 256, 384                           # the film stood on its short side
EYE, LENS = (9.9, 1.55, 7.8), 24                # one standpoint and one lens for all five
ANGLE = 2 * atan2(18, LENS)
AWAY = hypot(TOWER[0] - EYE[0], TOWER[1] - EYE[2])
AHEAD = np.array([TOWER[0] - EYE[0], 0, TOWER[1] - EYE[2]]) / AWAY
TILT, ROLL = 23.0, 11.0
RISE = 0.30                                     # how far the lens is raised, as a share of the film's height

FACE = TOWER[1] + TOWER_WIDE / 2
EDGES = [[(TOWER[0] + side * TOWER_WIDE / 2, 10.0, FACE), (TOWER[0] + side * TOWER_WIDE / 2, SHAFT, FACE)] for side in (-1, 1)]


def view(tilt: float = 0, roll: float = 0, share: float = 1):
    """The camera at the one place: tipped by so many degrees, leant over by so many, or with a sheet of film ``share`` times as high."""
    turn = tilt * pi / 180
    toward = np.array(EYE) + 20 * (AHEAD * cos(turn) + np.array([0, sin(turn), 0]))
    beside = np.cross(AHEAD, (0, 1, 0))
    lean = roll * pi / 180
    return camera(EYE, tuple(toward), up=tuple(np.array([0, cos(lean), 0]) + beside * sin(lean)), fov=2 * atan2(18 * share, LENS))


def meeting(lines: np.ndarray) -> tuple[float, tuple[float, float] | None]:
    """The angle between the two edges as they are drawn, and where they come together."""
    (one, two), (three, four) = lines
    first, second = two - one, four - three
    angle = degrees(atan2(first[0] * second[1] - first[1] * second[0], first @ second))
    if abs(angle) < 0.05:
        return 0.0, None
    along = ((three - one)[0] * second[1] - (three - one)[1] * second[0]) / (first[0] * second[1] - first[1] * second[0])
    return abs(angle), tuple(one + along * first)


def standpoint(tilt: float, rise: float = 0, roll: float = 0):
    """The camera from the side, or from behind where it is rolled: its film, its lens and what it takes in."""
    def draw(pen):
        pen.translate(66, 74)
        pen.stroke(ASH)
        pen.stroke_width(1)
        pen.stroke_dasharray((3, 3))
        pen.line(-60, 0, 184, 0)
        pen.stroke_dasharray(None)
        pen.rotate((roll or -tilt) * pi / 180)
        if roll:
            pen.no_fill()
            pen.stroke(RED)
            pen.stroke_width(2)
            pen.rect(-20, -30, 40, 60)
            pen.circle(0, 0, 9)
            return
        up = -rise * 60
        half = ANGLE / 2
        pen.no_stroke()
        pen.fill(RED + "1c")
        pen.triangle(0, up, 184, up - 184 * tan(half) * (1 + 2 * rise), 184, up + 184 * tan(half) * (1 - 2 * rise))
        red(pen, 1)
        pen.line(0, up, 184, up - 184 * tan(half) * (1 + 2 * rise))
        pen.line(0, up, 184, up + 184 * tan(half) * (1 - 2 * rise))
        pen.stroke_width(1)
        for fold in range(6):
            x, share = -40 + fold * 40 / 5, fold / 5
            pen.line(x, -30 + share * (18 + up), x, 30 + share * (-18 + up))
        pen.stroke_width(3)
        pen.line(-40, -30, -40, 30)
        pen.line(0, up - 12, 0, up + 12)

    return draw


def upright() -> Element:
    cells = []
    for name, code, tilt, roll, rise, caption in (
            ("Level", "target at the height of the eye", 0, 0, 0, "The film is upright, so the edges are parallel. The horizon is in the middle, and the tower is not all there."),
            ("Tilted up", f"target {TILT:.0f}° above", TILT, 0, 0, "All of it, falling back. The film leans, so what is higher is farther along the look."),
            ("Tilted down", "target 12° below", -12, 0, 0, "The other way: the edges draw together below."),
            ("Rolled", f"up= leant {ROLL:.0f}° about the look", 0, ROLL, 0, "All turns by one angle. The edges are parallel still."),
            ("Risen", "level, on a taller sheet, hung higher", 0, 0, RISE, "Level, with the lens raised before the film. All of the tower, and it stands.")):
        share = 1 + 2 * rise
        looking, tall = view(tilt, roll, share), round(HIGH * share)
        picture, seen = photographed(looking, WIDE, tall), Seen(looking, WIDE, tall)
        level = seen(np.array(EYE) + 5000 * np.array([AHEAD + side * np.cross(AHEAD, (0, 1, 0)) for side in (-0.9, 0.9)]))
        lines = np.array([seen(edge) for edge in EDGES])
        angle, point = meeting(lines)

        def over(pen, level=level, lines=lines, point=point):
            red(pen, 1.5)
            pen.line(*level[0], *level[1])
            pen.stroke_width(1)
            for one, two in lines:
                along = (two - one) / np.linalg.norm(two - one)
                pen.line(*(one - along * 900), *(two + along * 900))

        whole = framed(picture, WIDE, tall, drawn=over, margin_bottom=HIGH - tall)
        cells.append(kit.figure(column(framed(whole, WIDE, HIGH), box(canvas(standpoint(tilt, rise, roll), width=WIDE, height=148), width=WIDE, height=148, overflow="hidden"), gap=0), label=name, code=code,
                                caption=caption))
        cells[-1] = column(cells[-1], text(f"{angle:.1f}°", font_weight=700, font_size=26, letter_spacing=-0.6, color=INK), text("between the edges" + (f", which meet {abs(point[1] - HIGH / 2) / HIGH:.1f} frames {'over' if point[1] < 0 else 'under'} the middle" if point else ""), classes="caption"), gap=4)
    return kit.comparison(*cells)
