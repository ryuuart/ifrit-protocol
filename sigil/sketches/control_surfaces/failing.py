"""One pad and one fader on a wire of their own that fails: what the hand does, what the picture has, and what the light in the pad has.

A pad has two wires, since what it is told comes back another way than what
it says. So a release that is lost leaves the picture and the light on, and an
answer that is lost leaves the light alone. The device says what was lost, and
the names in the plot are of that.
"""

from collections import deque
from itertools import groupby

import numpy as np

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, canvas
from sigil.signals import Readable, signal
from control_surfaces.devices import LOOP, TRIAL
from control_surfaces.lanes import GREY, HAIR, INK, RED
from control_surfaces.taking import Ears, level, placed
from control_surfaces.wires import osc_packet

FAILS = {"sent": ("As it was sent", "Out of step for as long as a message and its answer take."),
         "lost": ("One in five is lost", "A cross is what was lost. The fader is right again with its next message. A release has none, "
                                         "so the picture stays lit until the next strike, and so does an answer's light."),
         "late": ("Up to 120 ms late, and out of order", "The fader steps back. What came last is not what was said last."),
         "again": ("One in five is lost, and all is said twice a second", "A lost release stands until it is said again, and no longer.")}
ROUND = TRIAL
AGAIN = 0.5
ROWS = (("finger", 63), ("picture", 77), ("light", 91))


def trial(tick: Readable[float], ears: Ears, wire, name: str, held: Readable[dict]) -> tuple[Element, Readable[float]]:
    """The plot of one wire, and for how long of its six seconds the light was not what the finger did."""
    away = signal(0.0)
    pad, slid = level(ears, placed(f"/{name}/pad", 1)), level(ears, placed(f"/{name}/fader", 1))
    rows, lost = deque(maxlen=60 * ROUND[1]), []

    @use_frame
    def follow(frame: Frame):
        nonlocal lost
        wire.hold(pad.by(), "lamp", pad(), lambda: osc_packet(f"/{name}/lamp", pad()), again=AGAIN if name == "again" else 1e9)
        device, at = held().get(name), frame.time % LOOP - ROUND[0]
        if device and slid.by() and 0 <= at < ROUND[1]:
            rows.append((at, device["fader"], slid(), device["down"], pad(), device["lamp"]))
            away.set(sum(row[3] != row[5] for row in rows) / 60)
            began = frame.time - at
            lost = [(what, when - began) for what, when in device["lost"] if when >= began]

    def draw(pen: Graphics):
        tick()
        came, left = np.array(rows or [(0,) * 6], dtype=float), 74
        came = came[np.argsort(came[:, 0])]

        def across(at):
            return left + (pen.width - left) * at / ROUND[1]

        def spans(on) -> list[tuple[float, float, tuple]]:
            """From when to when a row is on, and what the finger, the picture and the light were as it began."""
            found = []
            for is_on, some in groupby(range(len(came)), key=lambda index: bool(on[index])):
                some = list(some)
                if is_on:
                    found.append((came[some[0], 0], came[some[-1], 0] + 1 / 60, tuple(came[some[len(some) // 2], 3:6])))
            return found

        pen.no_stroke()
        pen.text_style(kit.SANS, 11)
        for second in range(ROUND[1] + 1):
            pen.fill(HAIR)
            pen.rect(min(pen.width - 1, across(second)), 0, 1, 118)
        for column, color in ((1, GREY), (2, INK)):
            pen.no_fill()
            pen.stroke(color)
            pen.stroke_width(1.25 if column == 1 else 1.75)
            pen.polygon(np.stack([across(came[:, 0]), 6 + 48 * (1 - came[:, column])], 1), closed=False)
        pen.no_stroke()
        pen.fill(kit.PALETTE.foreground)
        pen.text("fader", 0, 26)
        for column, (row, y) in enumerate(ROWS, 3):
            pen.fill(kit.PALETTE.foreground)
            pen.text(row, 0, y + 8)
            pen.fill(INK)
            for start, end, _ in spans(came[:, column] > 0):
                pen.rect(across(start), y, across(end) - across(start), 9)
        pen.fill(RED)
        pen.text("out of step", 0, 115)
        last = -1.0
        for start, end, (finger, picture, light) in spans(came[:, 3] != came[:, 5]):
            pen.rect(across(start), 107, across(end) - across(start), 9)
            if end - start > 0.25 and name in ("lost", "again") and start > last:
                what = "a lost answer" if picture == finger else "a lost strike" if finger else "a lost release"
                pen.text(what, across(start), 129)
                last = start + 1
        pen.stroke(RED)
        pen.stroke_width(1.5)
        for what, at in lost:                       # a cross where it was lost: on the finger's row what it said, on the light's what it was told
            if what != "fader":
                x, y = across(at), 95.5 if what == "answer" else 67.5
                pen.line(x - 3.5, y - 3.5, x + 3.5, y + 3.5)
                pen.line(x - 3.5, y + 3.5, x + 3.5, y - 3.5)

    label, caption = FAILS[name]
    return kit.figure(canvas(draw, height=132), label=label, caption=caption), away
