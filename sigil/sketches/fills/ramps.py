"""Gradients: what lies past their ends, a light that moves on a ball, a colour that fills a part of a turn, and three ways of mixing two."""

from __future__ import annotations

from math import cos, hypot, radians, sin, tau

import numpy as np

from sigil import Graphics, kit
from sigil.color import mix, rgba
from sigil.elements import canvas, conic_gradient, linear_gradient, radial_gradient

from .dial import FROM, TO, ball, gauge, lit, swept

INK, RED, PAPER, ASH = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.background, kit.PALETTE.ash
BLUE, YELLOW = "#1d3fbb", "#f2c511"
SPREADS = "pad", "repeat", "reflect"
STOPS = (BLUE, 0.36), ("#e9e2d0", 0.5), (YELLOW, 0.64)
TURN = (BLUE, "0deg"), ("#e9e2d0", "36deg"), (YELLOW, "72deg")

MADE = {
    "Along a line": lambda spread: linear_gradient("to right", *STOPS, spread_method=spread),
    "Out from a point": lambda spread: radial_gradient((BLUE, 0), ("#e9e2d0", 0.16), (YELLOW, 0.32), spread_method=spread),
    "Round a point": lambda spread: conic_gradient(*TURN, spread_method=spread),
}


def handles(made: str, wide: float, high: float):
    """The two ends of a gradient, and the line between them."""
    if made == "Along a line":
        ends = (0.36 * wide, high / 2), (0.64 * wide, high / 2)
    elif made == "Out from a point":
        ends = (wide / 2, high / 2), (wide / 2 + 0.32 * wide / 2 ** 0.5, high / 2)
    else:
        ends = (wide / 2, 8), (wide / 2 + (high / 2 - 8) * sin(radians(72)), high / 2 - (high / 2 - 8) * cos(radians(72)))

    def draw(pen: Graphics):
        pen.no_fill()
        pen.stroke([(INK, 1.1), (PAPER, 3)])
        if made == "Round a point":
            pen.arc(wide / 2, high / 2, high / 2 - 8, high / 2 - 8, radians(-90), radians(-18))
        else:
            pen.line(*ends[0], *ends[1])
        pen.fill(PAPER)
        pen.stroke([(INK, 1.2)])
        for end in ends:
            pen.circle(*end, 3)
    return canvas(draw, position="absolute", inset=0)


# The ball.

LAMPS = (0.0, 0.0), (-0.42, -0.40), (-0.74, -0.60)


def lamped(pen: Graphics, lamp, live: bool = False) -> None:
    """A ball with a lamp so far from its middle, in radii, the line from the lamp to its light, and the circle that never moves."""
    x, y, radius = pen.width / 2, pen.height / 2, 52
    focus = ball(pen, x, y, radius, lamp)
    pen.no_fill()
    pen.stroke(RED)
    pen.stroke_width(1)
    pen.circle(x, y, radius + 3)
    away = hypot(*lamp)
    if away:
        reach = 1.3 * radius / away
        at = x + lamp[0] * reach, y + lamp[1] * reach
        pen.stroke_dasharray([2, 3])
        pen.line(*focus, *at)
        pen.stroke_dasharray(None)
        pen.no_stroke()
        pen.fill("#f0c94a")
        pen.circle(*at, 5)
        pen.no_fill()
        pen.stroke(INK)
        pen.circle(*at, 5)
    pen.no_stroke()
    pen.fill(RED if live else INK)
    pen.circle(*focus, 2)


def going_round(time):
    def draw(pen: Graphics):
        turn = tau * time() / 10 - 2.2
        lamped(pen, (0.78 * cos(turn), 0.62 * sin(turn)), live=True)
    return draw


def cone(pen: Graphics) -> None:
    """The focus drawn out of the circle: the colours no longer close round it, and are a beam."""
    x, y, radius = pen.width * 0.62, pen.height / 2, 40
    pen.no_stroke()
    pen.fill(lit(x, y, radius, (x - 118, y - 26), [("#fff3d0", 0), ("#e2b64c", 0.45), ("#6d5320", 1)]))
    pen.rect(0, 0, pen.width, pen.height)
    pen.no_fill()
    pen.stroke(RED)
    pen.stroke_width(1)
    pen.circle(x, y, radius)
    pen.no_stroke()
    pen.fill(RED)
    pen.circle(x - 118, y - 26, 2.4)


# The dial.

WINDOWS = {
    f"Gradient.conic(x, y, radians({FROM}), radians({TO}), …)": (FROM, TO,
                                                                 "The gap lies over the seam at the right of the turn, so all of it is the last "
                                                                 "colour."),
    "Gradient.conic(x, y, radians(45), radians(315), …)": (45, 315,
                                                           "The gap is open to the right, and is one colour as far as the seam and the other from "
                                                           "there on."),
}


def windowed(start: float, end: float):
    def draw(pen: Graphics):
        x, y = pen.width / 2, pen.height / 2
        pen.no_stroke()
        pen.fill(swept(x, y, start, end))
        pen.rect(0, 0, pen.width, pen.height)
        pen.stroke([(PAPER, 1.4)])
        long = 0.46 * pen.height
        for turn in (radians(start), radians(end)):
            pen.line(x, y, x + long * cos(turn), y + long * sin(turn))
        pen.stroke_dasharray([2, 3])
        pen.no_fill()
        pen.arc(x, y, long * 0.8, long * 0.8, radians(end), radians(start) + (tau if start < end else 0))
        pen.stroke_dasharray(None)
    return draw


def reading(time):
    """The gauge, warming up and cooling."""
    def draw(pen: Graphics):
        gauge(pen, pen.width / 2, pen.height / 2, min(pen.width, pen.height) / 2 - 3, 0.55 + 0.33 * sin(tau * time() / 9))
    return draw


# Three spaces.

PAIRS = {"Blue, yellow": (BLUE, YELLOW), "Red, green": ("#d0202e", "#1f8f4a"), "Black, white": ("#000000", "#ffffff")}
SPACES = {"oklab": "as the eye", "srgb": "as numbers", "srgb-linear": "as light"}
COUNT = 17


def mixed(one: str, other: str, space: str):
    """A ramp in a space that no gradient has a word for: many colours mixed there first, and laid close."""
    return linear_gradient("to right", *(mix(one, other, at / (COUNT - 1), space) for at in range(COUNT)))


def how_light(color) -> float:
    """How light a colour looks, from 0 to 100: CIE's L*."""
    parts = np.array(rgba(color)[:3])
    linear = np.where(parts <= 0.04045, parts / 12.92, ((parts + 0.055) / 1.055) ** 2.4) @ (0.2126, 0.7152, 0.0722)
    return float(116 * np.cbrt(linear) - 16) if linear > 0.008856 else float(903.3 * linear)


def curves(one: str, other: str) -> dict[str, list[tuple[float, float]]]:
    return {f"{space}, {said}": [(at, how_light(mix(one, other, at, space))) for at in np.linspace(0, 1, 25).tolist()] for space,
            said in SPACES.items()}
