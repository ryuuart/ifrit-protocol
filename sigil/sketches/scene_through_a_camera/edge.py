"""A ball near the edge of a wide frame, read from the pixels, and the two ways to make it round again."""

from math import atan, cos, degrees, pi

import numpy as np

from sigil.elements import Element, box, canvas, column, row, text
from sigil.world import Object, camera, material, sphere

from scene_through_a_camera.lens import Seen, fov
from scene_through_a_camera.page import INK, RED, framed, red
from scene_through_a_camera.square import BALL, BALL_AT
from scene_through_a_camera.stills import photographed, pixels

WIDE, LENS, STANDS, EYE_X = 1360, 12, 9.0, -2.0  # the strip, its lens, how far from the row the camera is, and which ball it stands before
HIGH, CLOSE = 236, 148
LEVEL = 1.0


def cut_out(view, width: float, height: float, x: float, density: float) -> tuple[float, float]:
    """How wide and how high one ball is in a picture, counted in pixels of it alone in white on black."""
    ball = sphere(BALL, position=(x, BALL, BALL_AT), material=material("white", unlit=True))
    alone = [Object(ball.mesh, ball.material, (x, BALL, BALL_AT))]
    shown = pixels(photographed(view, width, height, alone, density=density, moved=False, lit=[], environment=None, background="black", ambient_intensity=0, tonemap="none", samples=4))[..., 0]
    return shown.max(axis=0).__gt__(0.5).sum() / density, shown.max(axis=1).__gt__(0.5).sum() / density


def ring(view, width: float, height: float, x: float) -> np.ndarray:
    """The outline of a ball: where the cone of sight to it touches it."""
    middle, eye = np.array([x, BALL, BALL_AT]), np.array(tuple(view.position))
    toward = eye - middle
    away = np.linalg.norm(toward)
    toward = toward / away
    side = np.cross(toward, (0, 1, 0))
    side /= np.linalg.norm(side)
    head, turns = np.cross(side, toward), np.linspace(0, 2 * pi, 73)
    near, reach = BALL**2 / away, BALL * np.sqrt(1 - (BALL / away) ** 2)
    return Seen(view, width, height)(middle + toward * near + reach * (np.cos(turns)[:, None] * side + np.sin(turns)[:, None] * head))


def close(view, width: float, height: float, x: float, label: str, caption: str, expected: float | None) -> Element:
    """One ball cut out of a picture and enlarged, with its outline in red and how much longer it is than high."""
    outline = ring(view, width, height, x)
    middle, zoom = (outline.max(axis=0) + outline.min(axis=0)) / 2, 100 / np.ptp(outline[:, 0])
    zoom = min(zoom, 78 / np.ptp(outline[:, 1]))
    whole = photographed(view, width, height, density=4)
    wide, high = cut_out(view, width, height, x, 6)

    def over(pen):
        pen.translate(CLOSE / 2, CLOSE / 2)
        pen.scale(zoom)
        pen.translate(-middle[0], -middle[1])
        pen.image(whole, 0, 0, width, height)
        red(pen, 1.5 / zoom)
        pen.polygon(outline)

    return column(box(canvas(over, width=CLOSE, height=CLOSE), width=CLOSE, height=CLOSE, overflow="hidden"), text(label, font_weight=700, font_size=12), text(f"{wide / high:.2f}", font_weight=700, font_size=26, letter_spacing=-0.6, color=RED if wide / high > 1.05 else INK),
                  text(caption if expected is None else f"{caption}, and 1 / cos is {expected:.2f}", classes="caption"), gap=3, width=CLOSE)


def cone(width: float, height: float):
    def draw(pen):
        flat, eye = 78.0, np.array([width / 2 - 96, height - 16.0])
        film = eye[1] - flat
        pen.stroke(INK)
        pen.stroke_width(2)
        pen.line(eye[0] - 26, film, eye[0] + 212, film)
        for turn, color in ((0.0, INK), (54.0, RED)):
            way = np.array([np.sin(turn * pi / 180), -np.cos(turn * pi / 180)])
            middle, half = eye + way * 150, 0.115
            pen.no_fill()
            pen.stroke(color)
            pen.stroke_width(1.5)
            pen.circle(*middle, 150 * np.sin(half))
            reached = []
            for side in (-1, 1):
                lean = turn * pi / 180 + side * half
                reached.append(eye[0] + flat * np.tan(lean))
                pen.stroke_width(1)
                pen.line(*eye, *(eye + 172 * np.array([np.sin(lean), -np.cos(lean)])))
            pen.stroke_width(5)
            pen.line(reached[0], film, reached[1], film)
        pen.no_stroke()
        pen.fill(INK)
        pen.circle(*eye, 3)

    return draw


def edge() -> list[Element]:
    view = camera((EYE_X, LEVEL, BALL_AT + STANDS), (EYE_X, LEVEL, BALL_AT), fov=2 * atan(18 / LENS * HIGH / WIDE))
    picture = photographed(view, WIDE, HIGH)
    balls = [EYE_X + 4 * step for step in range(-3, 4)]

    def over(pen):
        red(pen, 1.5)
        for x in balls:
            pen.polygon(ring(view, WIDE, HIGH, x))

    tests = [close(view, WIDE, HIGH, x, f"{degrees(atan((x - EYE_X) / STANDS)):.0f}° off", "wide over high", 1 / cos(atan((x - EYE_X) / STANDS))) for x in balls[3:]]
    outer = balls[-1]
    turned = camera((EYE_X, LEVEL, BALL_AT + STANDS), (outer, BALL, BALL_AT), fov=fov(LENS))
    far = camera((outer - 3.1, LEVEL, BALL_AT + 12), (outer - 3.1, LEVEL, BALL_AT), fov=fov(50))
    tests.append(close(turned, 360, 240, outer, "53° off, looked at", "the camera turned to it, the lens the same", None))
    tests.append(close(far, 360, 240, outer, "50 mm, from 12 m", "14° off, by the edge of a longer lens", None))
    return [framed(picture, WIDE, HIGH, drawn=over),
            row(*tests, column(canvas(cone(352, 188), width=352, height=188), text("A ball is seen as a round cone. The film is flat, and cuts the outer cone slantwise. Seen from where the lens stood, the print is right again: no lens is at fault.", classes="caption"), gap=6, width=352),
                gap=16, justify_content="space-between")]
