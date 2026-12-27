"""Two things that are painted by a gradient of the pen: a ball, whose light is a focus that moves, and a gauge, whose colour is a part of a turn."""

from __future__ import annotations

from math import cos, hypot, radians, sin

import numpy as np

from sigil import Gradient, Graphics, kit, shapes

INK, RED, PAPER = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.background
LACQUER = [("#fff3e6", 0), ("#f2a48a", 0.10), ("#d2452f", 0.32), ("#8e1a18", 0.70), ("#3d0a10", 1)]
COLD, MILD, HOT = "#1c5a8c", "#e8c35a", "#c8401f"
SWEEP = [(COLD, 0), ("#5b93a8", 0.3), (MILD, 0.62), (HOT, 1)]
FROM, TO = 135, 405                                             # the part of the turn that a gauge has, in degrees clockwise from the right


def lit(x: float, y: float, radius: float, focus: tuple[float, float], stops=LACQUER, **said) -> Gradient:
    """The colours of a ball: its outline is where it was, and its light stands at the focus."""
    return Gradient.radial(x, y, radius, stops, focus=focus, **said)


def ball(pen: Graphics, x: float, y: float, radius: float, lamp: tuple[float, float]) -> tuple[float, float]:
    """A painted ball with the lamp so far from its middle, in radii. Past the edge the light stays just within it."""
    away = hypot(*lamp)
    inside = min(1.0, 0.92 / away) if away else 1.0
    focus = x + radius * lamp[0] * inside, y + radius * lamp[1] * inside
    pen.no_stroke()
    pen.fill(lit(x, y, radius, focus))
    pen.circle(x, y, radius)
    return focus


def swept(x: float, y: float, start: float = FROM, end: float = TO, stops=SWEEP) -> Gradient:
    return Gradient.conic(x, y, radians(start), radians(end), stops)


#: What is seen of a disc that is brushed round its middle: two bright ways and two dark ones, run there and back.
BRUSHED = [("#f7f3e8", 0), ("#e4dccb", 0.16), ("#c3bbaa", 0.42), ("#aba392", 0.62), ("#cfc7b6", 0.80), ("#b4ac9b", 1)]


def gauge(pen: Graphics, x: float, y: float, radius: float, share: float, words: bool = True) -> None:
    """A gauge: a face brushed round, a scale whose colour is a part of a turn, its marks and its hand at a share of it."""
    pen.no_stroke()
    pen.fill(Gradient.conic(x, y, radians(-20), radians(70), BRUSHED, spread_method="reflect"))
    pen.circle(x, y, radius)
    pen.fill(swept(x, y))
    pen.path(shapes.sector(start=radians(FROM), end=radians(TO), inner_radius=0.84, radius=radius * 0.92, x=x, y=y))
    pen.stroke(INK)
    for count, inner, weight in ((55, 0.78, 0.008), (11, 0.70, 0.018)):
        pen.stroke_width(weight * radius)
        turns = np.radians(np.linspace(FROM, TO, count))
        pen.lines(np.stack([x + inner * radius * np.cos(turns), y + inner * radius * np.sin(turns),
                            x + 0.835 * radius * np.cos(turns), y + 0.835 * radius * np.sin(turns)], 1))
    pen.no_stroke()
    pen.fill(INK)
    if words:
        pen.text_style(kit.SANS, 0.12 * radius, font_weight=600)
        pen.text_align("center", "middle")
        for at in range(0, 11, 2):
            turn = radians(FROM + (TO - FROM) * at / 10)
            pen.text(f"{at * 12}", x + 0.56 * radius * cos(turn), y + 0.56 * radius * sin(turn))
        pen.text_style(kit.SANS, 0.085 * radius, font_weight=500)
        pen.text("°C", x, y + 0.62 * radius)
    with pen.state():
        pen.translate(x, y)
        pen.rotate(radians(FROM + (TO - FROM) * share))
        pen.fill("#1d1b18")
        pen.polygon([(-0.18 * radius, -0.028 * radius), (0.80 * radius, -0.006 * radius), (0.80 * radius, 0.006 * radius),
                     (-0.18 * radius, 0.028 * radius)])
        pen.circle(0, 0, 0.075 * radius)
        pen.fill("#c9a04e")
        pen.circle(0, 0, 0.032 * radius)
