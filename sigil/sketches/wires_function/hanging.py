"""A cord has a length: how it hangs between ends that are nearer and farther, and how it comes to rest."""

import numpy as np

from sigil import Graphics, kit, physics, route, shapes
from sigil.color import with_alpha
from sigil.elements import Element, canvas
from wires_function.cords import Look, cord, hung, sag
from wires_function.modules import socket

PALETTE = kit.PALETTE
LENGTH = 300                                    # millimetres
APART = [60, 120, 180, 240, 285, 300, 315]      # how far its two ends are from each other


def family(look: Look) -> Element:
    """One cord from one jack to each of seven in turn."""
    scale, left, top = 1.6, 30, 44

    def draw(pen: Graphics):
        pen.fill(PALETTE.foreground)
        with pen.state():
            pen.translate(left, top)
            pen.scale(scale)
            for x in (0, *APART):
                socket(pen, x, 0)
        for apart in APART[:-1]:
            points = hung((0, 0), (apart * scale, 0), LENGTH * scale + (0.3 if apart == LENGTH else 0), count=48)
            with pen.state():
                pen.translate(left, top)
                cord(pen, points, look, wide=6, opacity=1)
        pen.no_stroke()
        pen.fill(PALETTE.foreground)
        pen.text_style(kit.SANS, 11)
        pen.text_align("center")
        for apart in APART[:-1]:
            pen.text(f"{apart}", left + apart * scale, top - 18)
        pen.fill(PALETTE.warm)
        pen.text("315, out", left + 315 * scale + 4, top + 26)

    return canvas(draw)


def two_lengths() -> Element:
    """How long a wire is, which is whatever it needs, and how long a cord is."""
    return kit.table([
        ("apart, mm", *(f"{apart}" for apart in APART)),
        ("a wire, route.wire(kind=\"arc\")", *(f"{route.wire((0, 0, 0, 0), (apart, 0, 0, 0), kind='arc').length():.0f}" for apart in APART)),
        ("a cord", *(f"{LENGTH}" for _ in APART[:-1]), "out"),
        ("and hangs", *(f"{sag(apart, LENGTH):.0f}" for apart in APART[:-1]), ""),
    ])


def one_curve() -> Element:
    """How deep a cord hangs between two level ends. As shares of its length, every cord is on the same line."""
    def dots(pen: Graphics, field) -> None:
        pen.no_stroke()
        pen.fill(PALETTE.warm)
        for apart in APART[:-1]:
            pen.circle(field.x(apart / LENGTH), field.y(sag(apart, LENGTH) / LENGTH), 4)

    return kit.chart([(share, sag(1000 * share, 1000) / 1000) for share in np.linspace(0.005, 0.99999, 120)], dots, x=(0, 1), y=(0.5, 0),
                     x_ticks={0: "together", 0.5: "half its length", 1: "taut"}, y_ticks={0: "0", 0.25: "0.25", 0.5: "0.5"}, height=298)


def settling(look: Look) -> Element:
    """A rope whose right end was carried to where it is, every fifteenth of a second until it hangs still."""
    start, end, length, every = (22.0, 40.0), (252.0, 40.0), 400.0, 8
    rope = physics.rope(*start, *end, count=30, length=length, pins=(0, -1), iterations=40)
    rope.positions[:] = hung(start, (120.0, 70.0), length, count=30)
    rope.velocities[:] = 0
    seen = [rope.positions.copy()]
    for step in range(200):
        share = min(1, step / 30)
        rope.positions[-1] = 120 + 132 * share, 70 - 30 * share
        rope.step(1 / 120, physics.gravity(2600), physics.drag(4))
        if step % every == every - 1:
            seen.append(rope.positions.copy())

    def draw(pen: Graphics):
        pen.no_fill()
        pen.stroke_width(1.6)
        for index, points in enumerate(seen[:-1]):
            pen.stroke(with_alpha(PALETTE.foreground, 0.12 + 0.5 * index / len(seen)))
            pen.path(shapes.curve(points.tolist()))
        cord(pen, seen[-1], look, wide=6)

    return canvas(draw)
