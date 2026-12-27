"""A cord has a length: how it hangs between ends that are nearer and farther, and how it comes to rest."""

from math import pi

import numpy as np

from sigil import Graphics, kit, physics, route, shapes
from sigil.color import with_alpha
from sigil.elements import Element, canvas
from wires_function.cords import Look, cord, hung, sag, straight
from wires_function.modules import socket

PALETTE = kit.PALETTE
LENGTH = 300                                    # millimetres
APART = [60, 120, 180, 240, 285, 300, 315]      # how far its two ends are from each other


def family(look: Look) -> Element:
    """One cord from one jack to each of seven in turn. The last is farther than it is long, and so it hangs by the one."""
    scale, left, top = 1, 30, 46

    def draw(pen: Graphics):
        with pen.state():
            pen.translate(left, top)
            pen.scale(scale)
            for x in (0, *APART):
                socket(pen, x, 0)
        with pen.state():
            pen.translate(left, top)
            pen.no_fill()
            pen.stroke(PALETTE.sky)
            pen.stroke_dasharray((3, 4))
            pen.arc(0, 0, LENGTH * scale, LENGTH * scale, 0.03, pi / 2 - 0.04)     # the way a plug falls that has come out
            pen.stroke_dasharray(None)
            for apart in sorted(APART, key=lambda apart: apart != LENGTH):       # the taut one lies under the rest
                end = (apart * scale, 0.0)
                if apart > LENGTH:
                    points = straight((0, 0), (0, LENGTH * scale), 48)
                elif apart == LENGTH:
                    points = straight((0, 0), end, 48)
                else:
                    points = hung((0, 0), end, LENGTH * scale, count=48)
                cord(pen, points, look, wide=6, free=(False, apart > LENGTH))
        pen.no_stroke()
        pen.text_style(kit.SANS, 11)
        pen.text_align("center")
        for apart in APART:
            pen.fill(PALETTE.warm if apart > LENGTH else PALETTE.foreground)
            pen.text(f"{apart}", left + apart * scale + {285: -9, 315: 9}.get(apart, 0), top - 18)
        pen.text_align("left")
        pen.text("too far: it is out,", left + 22, top + LENGTH * scale + 18)
        pen.text("and hangs by the other", left + 22, top + LENGTH * scale + 32)

    return canvas(draw)


def two_lengths() -> Element:
    """How long a wire is, which is whatever it needs, and how long a cord is."""
    return kit.table([
        ("a wire, route.wire(kind=\"arc\")", *(f"{route.wire((0, 0, 0, 0), (apart, 0, 0, 0), kind='arc').length():.0f}" for apart in APART)),
        ("a cord", *(f"{LENGTH}" for _ in APART)),
        ("and hangs", *(f"{sag(apart, LENGTH):.0f}" for apart in APART[:-1]), "out"),
    ], heads=("apart, mm", *(f"{apart}" for apart in APART)))


def one_curve() -> Element:
    """How deep a cord hangs between two level ends. As shares of its length, every cord is on the same line."""
    def dots(pen: Graphics, field) -> None:
        pen.no_stroke()
        pen.fill(PALETTE.warm)
        for apart in APART[:-1]:
            pen.circle(field.x(apart / LENGTH), field.y(sag(apart, LENGTH) / LENGTH), 4)

    return kit.chart([(share, sag(1000 * share, 1000) / 1000) for share in np.linspace(0.005, 0.99999, 120)], dots, x=(0, 1), y=(0.5, 0),
                     x_ticks={0: "together", 0.5: "half its length", 1: "taut"}, y_ticks={0: "0", 0.25: "0.25", 0.5: "0.5"}, height=250)


def settling(look: Look) -> Element:
    """A rope whose right end was carried to where it is, every fifteenth of a second until it hangs still."""
    start, end, length, every = (36.0, 34.0), (290.0, 34.0), 410.0, 8
    rope = physics.rope(*start, *end, count=30, length=length, pins=(0, -1), iterations=40)
    rope.positions[:] = hung(start, (150.0, 64.0), length, count=30)
    rope.velocities[:] = 0
    seen = [rope.positions.copy()]
    for step in range(200):
        share = min(1, step / 30)
        rope.positions[-1] = 150 + 140 * share, 64 - 30 * share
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
