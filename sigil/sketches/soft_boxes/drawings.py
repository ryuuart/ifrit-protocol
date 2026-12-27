"""The drawings beside the pictures. Each is worked out from the same numbers as the scene that it explains. Lengths are metres."""

from math import cos, radians, sin

import numpy as np

from sigil import Graphics, kit

INK, ASH, RED, SKY = (getattr(kit.PALETTE, name) for name in ("figure", "ash", "warm", "sky"))


def written(pen: Graphics, words: str, x: float, y: float, align: str = "left", color=INK, bold: bool = False, size: float = 11):
    pen.no_stroke()
    pen.fill(color)
    pen.text_align(align)
    pen.text_style(kit.SANS, size, font_weight=700 if bold else 400)
    pen.text(words, x, y)


def ruled(pen: Graphics, color=INK, width: float = 1.0):
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)


def lamp_from_above(pen: Graphics, x: float, y: float, turn: float, wide: float, color=INK):
    """A face as a bar across the way it shines, with its housing behind it. ``turn`` is that way, clockwise from down the sheet."""
    with pen.state():
        pen.translate(x, y)
        pen.rotate(-turn)
        ruled(pen, color, 1.2)
        pen.polygon([(-wide / 2, 0), (wide / 2, 0), (0.16 * wide, -0.4 * wide), (-0.16 * wide, -0.4 * wide)])
        ruled(pen, color, 3)
        pen.line(-wide / 2, 0, wide / 2, 0)


def head_from_above(pen: Graphics, x: float, y: float, long: float, color=INK):
    """A head looking down the sheet, by its nose."""
    pen.no_stroke()
    pen.fill(color)
    pen.ellipse(x, y, 0.39 * long, 0.5 * long)
    pen.polygon([(x - 0.1 * long, y + 0.42 * long), (x + 0.1 * long, y + 0.42 * long), (x, y + 0.64 * long)])


def little_plan(pen: Graphics, azimuth: float, others: tuple = ()):
    """Where the key stands round a face, and what else does."""
    high = pen.height
    away = 0.40 * high
    pen.translate(pen.width / 2, 0.42 * high)
    head_from_above(pen, 0, 0, 0.26 * high)
    for name, turn, wide, lit in (("key", azimuth, 0.2, True), *others):
        out = np.array([sin(radians(turn)), cos(radians(turn))]) * away
        color = RED if name == "key" else INK
        if lit:
            lamp_from_above(pen, *out, radians(turn) + np.pi, wide * high, color)
        else:
            with pen.state():
                pen.translate(*out)
                pen.rotate(-radians(turn))
                ruled(pen, INK, 3)
                pen.line(-wide * high / 2, 0, wide * high / 2, 0)


def plan_of(pen: Graphics, round_: float, stops: dict):
    """The way the key goes round a face, seen from above, with a mark where each kind of portrait light is and its name inside of it."""
    away = 0.68 * pen.height
    pen.translate(pen.width - 50, 0.12 * pen.height)
    ruled(pen, SKY, 1)
    pen.arc(0, 0, away, away, np.pi / 2, np.pi, "open")
    head_from_above(pen, 0, 0, 0.22 * pen.height)
    for name, turn in stops.items():
        way = np.array([-sin(radians(turn)), cos(radians(turn))])
        ruled(pen, INK, 1)
        pen.line(*(way * (away - 6)), *(way * (away + 4)))
        written(pen, name, *(way * (away - 9) + (0 if turn < 20 else 2, 3 if turn > 60 else 0)), "center" if turn < 20 else "left", size=10)
    lamp_from_above(pen, *((away + 5) * np.array([-sin(radians(round_)), cos(radians(round_))])), np.pi - radians(round_), 0.24 * pen.height, RED)


def section(pen: Graphics, cases: list, fall: float):
    """Rays from both ends of a light past the edge of what stands before a wall: between them lies the edge of its shadow.

    ``cases`` are a name, how wide the light is and how far from the edge it stands. ``fall`` is how far the wall is behind it.
    """
    unit, line = (pen.width - 16) / (max(away for *_, away in cases) + fall), pen.height / len(cases)
    for at, (name, wide, away) in enumerate(cases):
        edge_x, y = pen.width - 8 - fall * unit, line * (at + 0.5)
        lamp_x, half = edge_x - away * unit, wide / 2 * unit
        reach = half * fall / away
        pen.no_stroke()
        pen.fill(kit.PALETTE.rose)
        pen.polygon([(edge_x, y), (edge_x + fall * unit, y - reach), (edge_x + fall * unit, y + reach)])
        ruled(pen, SKY, 1)
        for side in (-1, 1):
            pen.line(lamp_x, y + side * half, edge_x + fall * unit, y - side * reach)
        ruled(pen, INK, 2)
        pen.line(edge_x, y, edge_x, y + 0.36 * line)
        pen.line(edge_x + fall * unit, y - 0.42 * line, edge_x + fall * unit, y + 0.42 * line)
        ruled(pen, INK, 4)
        pen.line(lamp_x, y - half, lamp_x, y + half)
        ruled(pen, RED, 4)
        pen.line(edge_x + fall * unit, y - reach, edge_x + fall * unit, y + reach)
        near = lamp_x > 100                     # there is room for the name behind it, off the rays
        written(pen, name, lamp_x + (-8 if near else 10), y + 4, "right" if near else "left", bold=True)


def profile(pen: Graphics, along: np.ndarray):
    """The light across the edge of a shadow, and in red the part of the way that it takes to come back."""
    wide, high = pen.width, pen.height - 4
    xs = np.linspace(0, wide, len(along))
    rising = np.maximum.accumulate(along)
    pen.no_stroke()
    pen.fill("#c9c5ba")
    pen.polygon([(0, high + 2), *zip(xs, 2 + high * (1 - along)), (wide, high + 2)])
    inside = (rising >= 0.1) & (rising <= 0.9)
    pen.fill(RED)
    pen.polygon([(xs[inside][0], high + 2), *zip(xs[inside], 2 + high * (1 - along[inside])), (xs[inside][-1], high + 2)])


def rims(pen: Graphics, dark: bool):
    """A round glass from above, with the eye below it, and where each ray that comes to the eye has come from."""
    wide, high = pen.width, pen.height
    middle, y, radius, ratio = wide / 2, 0.56 * high, 0.17 * high, 1.5
    panel = 0.16 * high
    ruled(pen, SKY, 3)
    reach, hidden = 0.54 * high if dark else 0.21 * high, 0.3 * high
    pen.line(middle - reach, panel, middle + reach, panel)
    if dark:
        ruled(pen, INK, 5)
        pen.line(middle - hidden, panel + 8, middle + hidden, panel + 8)
    ruled(pen, INK, 1.5)
    pen.circle(middle, y, radius)
    for share in (-0.94, -0.8, -0.4, 0.0, 0.4, 0.8, 0.94):
        # A ray is followed from the eye, up the sheet, into the ball and out of it.
        at = np.array([share, (1 - share * share) ** 0.5])
        way = np.array([0.0, -1.0])
        inside = bent(way, at, 1 / ratio)
        out = at - 2 * (inside @ at) * inside
        left = bent(inside, -out, ratio)
        far = out + left * 9 if left[1] >= -0.05 else out + left * (out[1] + (y - panel) / radius) / -left[1]
        x_far = middle + radius * far[0]
        lit = left[1] < -0.05 and abs(x_far - middle) < reach and not (dark and abs(x_far - middle) < hidden)
        ruled(pen, RED if lit == dark else ASH, 1.2)
        pen.lines([(middle + share * radius, high - 2, middle + at[0] * radius, y + at[1] * radius),
                   (middle + at[0] * radius, y + at[1] * radius, middle + out[0] * radius, y + out[1] * radius),
                   (middle + out[0] * radius, y + out[1] * radius, min(max(x_far, 0), wide), y + far[1] * radius)])


def bent(way: np.ndarray, facing: np.ndarray, ratio: float) -> np.ndarray:
    """A ray as it goes on through a surface that faces it."""
    across = -way @ facing
    past = 1 - ratio * ratio * (1 - across * across)
    if past < 0:
        return way + 2 * across * facing
    return ratio * way + (ratio * across - past ** 0.5) * facing

