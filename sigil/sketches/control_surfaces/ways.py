"""One way of taking a message, drawn: a dot for each message, and the line that a value made of them."""

from collections import deque
from collections.abc import Callable
from typing import NamedTuple

import numpy as np

from sigil import Frame, Graphics, kit, use_frame, use_time
from sigil.elements import Element, canvas
from sigil.motion import clamp
from sigil.signals import Readable
from control_surfaces.devices import LOOP
from control_surfaces.lanes import ASH, GREY, HAIR, INK, RED
from control_surfaces.taking import Ears, Source, Value, hear
from control_surfaces.wires import Said


class Way(NamedTuple):
    """A way of taking a message, and the part of the devices' round that shows it."""
    label: str
    taken: Callable[[], Value]
    source: Source
    span: tuple[float, float]
    caption: str
    ghost: Callable[[], Value] | None = None        # what another way would make of the same
    between: tuple[float, float] = (0, 1)
    torn: bool = False
    named: tuple = ()                               # words on the lines: each with its moment, its share and its colour


def way(tick: Readable[float], ears: Ears, given: Way) -> Element:
    """It stands still until the devices come to that part of their round again. A step that moved nothing is red."""
    now, value, ghost = use_time(), given.taken(), given.ghost and given.ghost()
    said, shown, torn = deque(maxlen=600), deque(maxlen=1500), deque(maxlen=200)

    reached = value.share.peek()                   # where the messages have brought it, which the value is still on its way to

    def came(share: float, message: Said):
        nonlocal reached
        said.append((now(), share, given.source.kind == "step" and share == reached))
        reached = share

    hear(ears, given.source, came, lambda: reached)
    if given.torn:
        halves = {}

        def half(message: Said):
            """What stands between the two halves: the new coarse one, with the fine one of before."""
            halves[message.address] = message.arguments[0]
            if message.address == given.source.addresses[0] and len(halves) == 2:
                torn.append((now(), (128 * message.arguments[0] + halves[given.source.addresses[1]]) / 16383))
        for address in given.source.addresses:
            ears.listen(address, half)

    @use_frame
    def follow(frame: Frame):
        shown.append((frame.time, value(), ghost() if ghost else 0))

    def draw(pen: Graphics):
        start, end = given.span
        start += LOOP * max(0, (tick() - start) // LOOP)
        end += start - given.span[0]
        low, high = given.between

        def across(at):
            return pen.width * (at - start) / (end - start)

        def up(share):
            return pen.height - 18 - (pen.height - 26) * (clamp(share, low, high) - low) / (high - low)

        def within(points) -> np.ndarray:
            return np.array([each for each in points if start <= each[0] <= end] or [(start, low, low)])

        pen.no_stroke()
        pen.text_style(kit.SANS, 10)
        step = 0.2 if end - start < 1 else 0.5 if end - start < 3 else 1 if end - start < 7 else 2
        for index in range(int((end - start) / step) + 1):
            at = (int(start / step) + 1 + index) * step
            if at < end:
                pen.fill(HAIR)
                pen.rect(across(at), 0, 1, pen.height)
                if across(at) < pen.width - 24:
                    pen.fill(ASH)
                    pen.text(f"{at:g} s", across(at) + 4, pen.height - 2)
        pen.fill(HAIR)
        pen.rect(0, up(low), pen.width, 1)
        points = within(shown)
        pen.no_fill()
        if ghost:
            pen.stroke(GREY)
            pen.stroke_width(1.25)
            pen.polygon(np.stack([across(points[:, 0]), [up(share) for share in points[:, 2]]], 1), closed=False)
        pen.stroke(INK)
        pen.stroke_width(2)
        pen.polygon(np.stack([across(points[:, 0]), [up(share) for share in points[:, 1]]], 1), closed=False)
        pen.no_stroke()
        for at, share, swallowed in said:
            if start <= at <= end:
                pen.fill(RED if swallowed else GREY)
                pen.circle(across(at), up(share), 2.5 if not given.torn else 1.8)
        pen.fill(RED)
        for at, share in torn:
            if start <= at <= end:
                pen.rect(across(at) - 0.75, up(share) - 4, 1.5, 8)
        pen.text_style(kit.SANS, 11)
        for words, at, share, color in given.named:
            pen.fill(color)
            pen.text(words, across(start + at - given.span[0]), up(share))

    return kit.figure(canvas(draw, height=124), label=given.label, code=kit.source(given.taken), caption=given.caption)
