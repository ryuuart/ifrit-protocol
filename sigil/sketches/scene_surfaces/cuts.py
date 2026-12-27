"""The stand and its sightlines drawn as a builder draws them: from above, from the front and in section, to scale and in ink."""

from math import atan2, cos, degrees, hypot, pi, radians, sin, tau

import numpy as np

from sigil import Graphics, Path, curves, kit

from scene_surfaces import stand
from scene_surfaces.mirror import View, lacquer

INK, ASH, RED, CELL = kit.PALETTE.foreground, kit.PALETTE.ash, kit.PALETTE.warm, kit.PALETTE.cell


def words(pen: Graphics, at, said: str, *, size=11.5, color=INK, align="left", weight=400, baseline="alphabetic"):
    pen.no_stroke()
    pen.fill(color)
    pen.text_style(font_family=kit.SANS, font_size=size, font_weight=weight)
    pen.text_align(align, baseline)
    pen.text(said, *at)


def tagged(pen: Graphics, at, letter: str, color=INK):
    pen.no_stroke()
    pen.fill(color)
    pen.circle(*at, 8)
    words(pen, at, letter, size=10.5, color="white", align="center", weight=700, baseline="middle")


def lined(pen: Graphics, points, color=INK, width=1.0, dash=()):
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_dasharray(dash or None)
    path = Path()
    path.move_to(*points[0])
    for point in points[1:]:
        path.line_to(*point)
    pen.path(path)
    pen.stroke_dasharray(None)


FACES = {                                       # each face that gives off a page: where its middle is and which way it looks, round from the front
    "A": ((0, stand.WALL_AT[2]), 0.0), "C": ((0, stand.DESK_MIDDLE + stand.BAND_BOW), 0.0),
    "D": ((stand.TOTEM_AT[0], stand.TOTEM_AT[2]), stand.TOTEM_TURN), "E": ((stand.LECTERN_AT[0], stand.LECTERN_AT[2]), radians(6)),
    "G": ((stand.TOTEM_AT[0], stand.TOTEM_AT[2]), stand.TOTEM_TURN + pi), "H": ((0, stand.WALL_AT[2] - 0.07), pi),
}


def faced(eye) -> str:
    """The letters of the faces that an eye sees by less than 60 degrees off square, the globe among them, which has no back."""
    def off(letter):
        (x, z), turn = FACES[letter]
        away = atan2(eye[0] - x, eye[2] - z) - turn
        return abs((away + pi) % tau - pi)
    return " ".join(sorted(["B", *(letter for letter in FACES if off(letter) < radians(60))]))


def from_above(pen: Graphics, scale: float, view: View):
    """The plan, the front of the hall down, with the way of the eye in red."""
    middle = pen.width / 2, 0.47 * pen.height

    def at(x, z):
        return middle[0] + scale * x, middle[1] + scale * z

    pen.no_fill()
    pen.stroke(kit.PALETTE.rule)
    pen.stroke_width(1)
    pen.circle(*at(0, 0.45), scale * stand.FLOOR_WIDE)
    for place in range(8):
        turn = radians(15) + tau * place / 8
        x, z = 4.52 * sin(turn), 0.45 + 4.52 * cos(turn)
        words(pen, at(x, z), f"{place + 1}", color=ASH, align="center", baseline="middle", weight=700)
    turns = np.linspace(-0.5, 0.5, 41) * stand.WALL_WIDE / stand.WALL_BOW
    lined(pen, [at(*stand.on_wall(turn)) for turn in turns], width=4)
    lined(pen, [at(*stand.on_wall(turn, -0.3)) for turn in turns], ASH, 0.75)
    pen.stroke(INK)
    pen.stroke_width(1.25)
    pen.fill(CELL)
    pen.path(stand.outline().transformed((scale, 0, 0, scale, *middle)))
    band = np.linspace(-0.5, 0.5, 31) * stand.BAND_WIDE / stand.BAND_BOW
    lined(pen, [at(stand.BAND_BOW * sin(turn), stand.DESK_MIDDLE + stand.BAND_BOW * cos(turn)) for turn in band], width=4)
    lined(pen, [at(x, z) for x, _, z in (place.position for place in curves.along(stand.RIBBON_LINE, 160))], ASH, 1.25, (5, 3))
    pen.fill(CELL)
    pen.stroke(INK)
    pen.stroke_width(1.25)
    pen.circle(*at(stand.GLOBE_AT[0], stand.GLOBE_AT[2]), scale * stand.GLOBE)
    for x, z in stand.STOOLS:
        pen.circle(*at(x, z), scale * 0.18)
    for letter, wide in (("D", stand.TOTEM_WIDE), ("E", stand.LECTERN_WIDE)):
        (x, z), turn = FACES[letter]
        lined(pen, [at(x + side * wide / 2 * cos(turn), z - side * wide / 2 * sin(turn)) for side in (-1, 1)], width=4)
    # How far round each face reads: 60 degrees to either side of square.
    for letter, reach in (("A", 1.15), ("C", 0.75), ("D", 0.75), ("E", 0.55), ("G", 0.75), ("H", 0.75)):
        (x, z), turn = FACES[letter]
        lined(pen, [at(x + reach * sin(turn + off), z + reach * cos(turn + off)) for off in np.radians(np.linspace(-60, 60, 21))], ASH, 0.75)
    for letter, (x, z) in {"A": (-1.7, -1.05), "B": (stand.GLOBE_AT[0], stand.GLOBE_AT[2]), "C": (-0.55, 2.22), "D": (2.62, 1.15), "E": (0.72, 0.72),
                           "F": (-3.45, 2.05), "G": (3.35, 0.35), "H": (0, -2.05)}.items():
        tagged(pen, at(x, z), letter)
    turn = atan2(view.eye[0] - 0.1, view.eye[2] - 0.3)
    far = [at(0.1 + reach * sin(turn), 0.3 + reach * cos(turn)) for reach in (4.45, 5.05)]
    lined(pen, far, RED, 1.5, (4, 3))           # the eye is farther off than there is room for
    pen.no_stroke()
    pen.fill(RED)
    pen.circle(*far[1], 4)
    side = -1 if far[1][0] > middle[0] + 100 else 1
    away = hypot(view.eye[0] - view.target[0], view.eye[2] - view.target[2])
    words(pen, (far[1][0] + 10 * side, far[1][1] + 4), f"the eye, {away:.1f} m from the middle", color=RED, align="left" if side > 0 else "right")
    lined(pen, [at(-6.4, 5.1), at(-5.4, 5.1)], width=2)
    words(pen, (at(-6.4, 5.1)[0], at(0, 5.1)[1] - 7), "1 m")


def from_the_front(pen: Graphics, scale: float, eye: float):
    """The elevation: how high each thing stands, how high the pictures are taken from, and the eye of a person."""
    middle, ground = pen.width / 2, pen.height - 8

    def at(x, y):
        return middle + scale * x, ground - scale * y

    pen.fill("transparent")
    half = stand.on_wall(stand.WALL_WIDE / stand.WALL_BOW / 2)[0]
    pen.stroke(INK)
    pen.stroke_width(1.5)
    pen.rect(*at(-half, stand.WALL_AT[1] + stand.WALL_HIGH / 2), 2 * scale * half, scale * stand.WALL_HIGH)
    lined(pen, [at(-half, 0.6), at(-half, 0), at(half, 0), at(half, 0.6)], ASH, 0.75)
    lined(pen, [at(x, y) for x, y, _ in (place.position for place in curves.along(stand.RIBBON_LINE, 160)) if y > 0], ASH, 1.25, (5, 3))
    left, _, wide, _ = stand.outline().bounds()
    pen.fill(CELL)
    pen.stroke(INK)
    pen.stroke_width(1.25)
    pen.rect(*at(left, stand.DESK_TOP), scale * wide, scale * stand.DESK_TOP)
    reach = stand.BAND_BOW * sin(stand.BAND_WIDE / stand.BAND_BOW / 2)
    pen.rect(*at(-reach, 0.53 + stand.BAND_HIGH / 2), 2 * scale * reach, scale * stand.BAND_HIGH)
    high = stand.LECTERN_WIDE / stand.BOARD.proportion
    pen.rect(*at(stand.LECTERN_AT[0] - stand.LECTERN_WIDE / 2, stand.LECTERN_AT[1] + high / 2), scale * stand.LECTERN_WIDE, scale * high)
    pen.rect(*at(stand.TOTEM_AT[0] - stand.TOTEM_WIDE / 2, stand.TOTEM_AT[1] + stand.TOTEM_HIGH / 2), scale * stand.TOTEM_WIDE, scale * stand.TOTEM_HIGH)
    pen.circle(*at(stand.GLOBE_AT[0], stand.GLOBE_AT[1]), scale * stand.GLOBE)
    lined(pen, [at(-6.4, 0), at(6.4, 0)], width=1.5)
    lined(pen, [at(-6.4, 1.6), at(6.4, 1.6)], RED, 0.75, (2, 3))
    words(pen, (at(-6.4, 1.6)[0], at(0, 1.6)[1] - 5), "someone standing, 1.6 m", color=RED)
    lined(pen, [at(5.75, eye), at(6.4, eye)], RED, 1.5, (4, 3))
    pen.no_stroke()
    pen.fill(RED)
    pen.circle(*at(5.75, eye), 4)
    words(pen, (at(6.4, eye)[0], at(0, eye)[1] - 9), f"the eye, {eye:.1f} m", color=RED, align="right")
    for letter, place in {"A": (-0.6, 2.4), "B": stand.GLOBE_AT[:2], "C": (-0.2, 0.53), "D": stand.TOTEM_AT[:2], "E": stand.LECTERN_AT[:2], "F": (0.1, 3.43)}.items():
        tagged(pen, at(*place), letter)
    for x, low, top, side in ((-3.75, 0, 3.07, -1), (5.4, 0, stand.TOTEM_AT[1] + stand.TOTEM_HIGH / 2, 1), (4.45, 0, stand.DESK_TOP, 1)):
        lined(pen, [at(x, low), at(x, top)], ASH, 0.75)
        for y in (low, top):
            lined(pen, [at(x - 0.06, y), at(x + 0.06, y)], ASH, 0.75)
        words(pen, (at(x, 0)[0] + 6 * side, at(0, 0.5 * top + (0.8 if side < 0 else 0))[1]), f"{top:.2f} m", color=ASH, align="right" if side < 0 else "left")


def mirrored_eye(pen: Graphics, eye: tuple[float, float], scale: float):
    """The section through the desk: an eye, a screen on it, and the screen as it is seen to hang under the lacquer.

    ``eye`` is how far before the screen it is and how high over the floor.
    """
    top, high = stand.DESK_TOP, stand.LECTERN_WIDE / stand.BOARD.proportion
    back, front = -0.24, 0.96                   # the desk's edges, from the screen
    foot = stand.LECTERN_AT[1] - high / 2
    ground, start = pen.height * 0.6, 200

    def at(z, y):
        return start + scale * z, ground - scale * (y - top)

    pen.no_stroke()
    pen.fill(INK)
    x, y = at(back, top)
    pen.rect(x, y, scale * (front - back), 5)
    lined(pen, [at(back - 0.6, top), at(eye[0] + 0.15, top)], ASH, 0.6, (2, 3))
    lined(pen, [at(0, foot), at(0, foot + high)], width=5)
    lined(pen, [at(0, 2 * top - foot), at(0, 2 * top - foot - high)], ASH, 5, (4, 3))
    under = eye[0], 2 * top - eye[1]
    for height in (foot, foot + high):
        # The mirror gives the light back where the straight line from the eye to the image goes through it.
        depth = 2 * top - height
        share = (eye[1] - top) / (eye[1] - depth)
        meet = eye[0] * (1 - share), top
        color = RED if meet[0] <= front else ASH
        lined(pen, [at(*eye), at(*meet), at(0, height)], color, 1.25)
        lined(pen, [at(*meet), at(0, depth)], color, 0.75, (3, 3))
        pen.no_stroke()
        pen.fill(color)
        pen.circle(*at(*meet), 3)
    lined(pen, [at(*under), at(0, 2 * top - foot - high)], ASH, 0.6, (1, 3))
    for place, name in ((eye, "the eye"), (under, "the eye the lacquer puts under it")):
        pen.no_stroke()
        pen.fill(INK if place is eye else ASH)
        pen.circle(*at(*place), 5)
        words(pen, (at(*place)[0], at(*place)[1] + (-12 if place is eye else 20)), name, color=INK if place is eye else ASH, align="right")
    need = eye[0] * (1 - (eye[1] - top) / (eye[1] - (2 * top - foot - high)))
    words(pen, (at(0, foot + high)[0] - 12, at(0, foot + 0.5 * high)[1]), "the screen", align="right", weight=700)
    words(pen, (at(0, 0)[0] - 12, at(0, 2 * top - foot - 0.5 * high)[1]), "its image", color=ASH, align="right", weight=700)
    y = at(0, top)[1] + 24
    lined(pen, [(at(0, 0)[0], y), (at(need, 0)[0], y)], RED, 1)
    for z in (0, need):
        lined(pen, [(at(z, 0)[0], y - 4), (at(z, 0)[0], y + 4)], RED, 1)
    words(pen, (at(need, 0)[0] + 8, y + 4), f"{need:.2f} m of desk before the screen would show it whole", color=RED)
    angle = degrees(atan2(eye[1] - top, eye[0] - need))
    words(pen, (at(eye[0], 0)[0], at(0, top)[1] - 10), f"{angle:.0f}° over the desk: {lacquer(angle):.0%} comes back", align="right", color=ASH)


def of_a_corner(pen: Graphics, spot, half: float, scale: float):
    """Two panels at a corner from above, and what a window in the place of each would show to the one spot."""
    middle = pen.width / 2, 0.36 * pen.height

    def at(x, z):
        return middle[0] + scale * x, middle[1] + scale * z

    side = half * sin(pi / 4)
    lined(pen, [at(-side, -side), at(-side, -2 * side), at(side, -2 * side), at(side, -side)], ASH, 0.75, (3, 3))
    pen.fill(CELL)
    pen.stroke(ASH)
    pen.stroke_width(1)
    pen.circle(*at(0, -0.8), scale * 0.36)
    lined(pen, [at(-side, -side), at(0, 0), at(side, -side)], width=4)
    far = np.array([spot[0], spot[2]], float)
    for edge in (-1, 1):
        away = np.array([0, -0.8]) - far
        turn = atan2(away[0], away[1]) + edge * np.arcsin(0.36 / hypot(*away))
        reach = hypot(*away)
        lined(pen, [at(*far), at(*(far + np.array([sin(turn), cos(turn)]) * reach))], RED, 1)
    pen.no_stroke()
    pen.fill(RED)
    pen.circle(*at(*far), 5)
    words(pen, (at(*far)[0] + 12, at(*far)[1] + 4), "the one spot", color=RED)
    words(pen, (at(side, -side)[0] + 10, at(0, -side)[1] + 8), "two panels", weight=700)
    words(pen, (at(0, 0)[0], at(0, -2 * side)[1] - 9), "the room that is not there", color=ASH, align="center")
