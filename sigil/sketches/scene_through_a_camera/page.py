"""How a photograph of the square is stood on the sheet, what is drawn over it, and the square as a plan in ink with the camera in red."""

from collections.abc import Callable, Sequence
from math import tan

import numpy as np

from sigil import Image, kit
from sigil.elements import Element, box, canvas, image, text

from scene_through_a_camera.square import BALL, BALL_AT, BALLS, SOUTH, TREE, cut

INK, RED, ASH, PAPER, CELL = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.background, kit.PALETTE.cell
WALLS = cut()


def framed(picture: Image | Element, width: float, height: float, *over, drawn: Callable | None = None, **declared) -> Element:
    """A photograph at the size it was taken for, with what is ``drawn`` over it by a function of a graphics."""
    shown = image(picture, width=width, height=height) if isinstance(picture, Image) else picture
    return box(shown, drawn and canvas(drawn, position="absolute", left=0, top=0, width=width, height=height), *over,
               width=width, height=height, position="relative", overflow="hidden", flex_shrink=0, **declared)


def words(content, x: float, y: float, *, color: str = INK, align: str = "left", **style) -> Element:
    """A few small words at a place over a picture."""
    across = {"left": {"left": x}, "right": {"right": x}}[align]
    return text(content, position="absolute", top=y, **across, color=color, **{"font_size": 11, "line_height": 1.3, "white_space": "nowrap"} | style)


def tab(content, x, y, **style) -> Element:
    """The same in ink on a slip of paper, where the picture under them is of every colour."""
    return words(content, x, y, background=PAPER, padding=(2, 6), font_weight=700, **style)


def red(pen, width: float = 1.5) -> None:
    pen.no_fill()
    pen.stroke(RED)
    pen.stroke_width(width)


def bracket(pen, x: float, top: float, foot: float, side: float = 4) -> None:
    """An upright measure, turned in at both ends."""
    pen.lines([(x, top, x, foot), (x, top, x + side, top), (x, foot, x + side, foot)])


class Plan:
    """The square seen from above, north at the top or, laid on its side, at the left."""

    def __init__(self, unit: float, left: float, top: float, *, lying: bool = False):
        # What x and z of the upper left corner are, and how many units a metre is.
        self.unit, self.left, self.top, self.lying = unit, left, top, lying

    def at(self, x: float, z: float) -> tuple[float, float]:
        across, down = (z, -x) if self.lying else (x, z)
        return (across - self.left) * self.unit, (down - self.top) * self.unit

    def walls(self, pen, color: str = INK, *, south: bool = True) -> None:
        """Every wall, and without ``south`` that one only as a trace of where it stands."""
        pen.no_stroke()
        for x, z, right, front in WALLS:
            pen.fill(color if south or z < SOUTH else ASH + "70")
            (one, two), (three, four) = self.at(x, z), self.at(right, front)
            pen.rect(min(one, three), min(two, four), abs(three - one), abs(four - two))
        pen.fill(color)
        for x in BALLS:
            pen.circle(*self.at(x, BALL_AT), max(BALL * self.unit, 1))
        pen.no_fill()
        pen.stroke(color)
        pen.stroke_width(1)
        pen.circle(*self.at(*TREE), 0.8 * self.unit)
        pen.no_stroke()
        pen.fill(color)
        pen.circle(*self.at(*TREE), max(0.3 * self.unit, 1.2))

    def camera(self, pen, eye: Sequence[float], toward: Sequence[float], angle: float, reach: float, *, aspect: float = 1.5, size: float = 6, filled: bool = True) -> None:
        """A camera where it stands, the way it looks, and how much it sees from side to side, as far as ``reach``."""
        x, z = eye[0], eye[2]
        ahead = np.array([toward[0] - x, toward[2] - z], float)
        ahead /= max(np.linalg.norm(ahead), 1e-9)
        beside, half = np.array([-ahead[1], ahead[0]]), tan(angle / 2) * aspect
        one, other = (np.array([x, z]) + reach * (ahead + side * half * beside) for side in (-1, 1))
        here = self.at(x, z)
        if filled:
            pen.no_stroke()
            pen.fill(RED + "1f")
            pen.triangle(*here, *self.at(*one), *self.at(*other))
        red(pen, 1)
        pen.lines([(*here, *self.at(*one)), (*here, *self.at(*other))])
        back = np.array([x, z]) - ahead * size / self.unit
        width = beside * size * 0.55 / self.unit
        pen.no_stroke()
        pen.fill(RED)
        pen.polygon([self.at(*(back - width)), self.at(*(back + width)), self.at(*(np.array([x, z]) + width)), self.at(*(np.array([x, z]) - width))])

    def path(self, pen, places: Sequence[Sequence[float]], width: float = 1.5) -> None:
        red(pen, width)
        pen.polygon([self.at(place[0], place[-1]) for place in places], closed=False)
