"""What came down a wire and what went back, as lanes under one another over the last twelve seconds.

A lane is drawn as what it carries is. A place holds until another is said,
so it is filled for as long as it stood. An event is over as it comes, so it is
a tick and nothing after. An answer is a red tick: a lane of answers that is
bare is a device that is told nothing.
"""

from collections import deque
from collections.abc import Callable
from typing import Literal, NamedTuple

import numpy as np

from sigil import Frame, Graphics, kit, use_frame
from sigil.color import with_alpha
from sigil.elements import Element, canvas
from sigil.motion import clamp
from sigil.signals import Readable, untrack

SPAN = 12                           # the seconds that a lane goes back
INK, GREY, RED, PALE, HAIR, ASH = (getattr(kit.PALETTE, name) for name in ("figure", "sky", "warm", "rose", "rule", "ash"))
LEFT, RIGHT = 92, 96                # the room for a name before a lane, and for what it says now and what it moves behind it

Told = list[tuple[float, float]]    # when each was said, and what


class Lane(NamedTuple):
    name: str
    told: Callable[[], Told]
    moves: str = ""
    high: float = 1
    drawn: Literal["held", "level", "event", "step", "number", "answer"] = "held"      # a level is held, and said too often for a line at each
    said: Callable[[float], str] = "{:.0f}".format
    under: tuple = ()                                       # what others said of the same, each with its colour
    noted: Callable[[], list[tuple[float, str]]] = list     # words in red at moments of it


def seconds(pen: Graphics, now: float, left: float, right: float, every: int = 2) -> Callable:
    """Where each moment of the last seconds stands, with a hairline at every other one, now at the right."""
    def across(at):
        return right - (right - left) * (now - at) / SPAN

    pen.no_stroke()
    pen.text_style(kit.SANS, 10)
    for second in range(max(0, int(now - SPAN) + 1), int(now) + 1):
        if second % every == 0:
            pen.fill(HAIR)
            pen.rect(across(second), 0, 1, pen.height)
            if across(second) < right - 22:
                pen.fill(ASH)
                pen.text(f"{second} s", across(second) + 4, pen.height - 2)
    return across


def stepped(told: Told, now: float, across: Callable, up: Callable, left: float) -> list[tuple[float, float]]:
    """The outline of what was told, each as long as it stood."""
    points = []
    for (at, number), until in zip(told, [*(at for at, _ in list(told)[1:]), now]):
        if across(until) > left:
            points += [(max(left, across(at)), up(number)), (across(until), up(number))]
    return points


def lanes(tick: Readable[float], rows: list[Lane], height: float = 21,
          shaded: Callable[[], list[tuple[float, float]]] = list, shade: str = "") -> Element:
    """A lane for every number on a wire: what it was told up to the last tick, and what it moves. ``shaded`` is the times at which nobody was there,
    and what was sent then is grey. It is drawn at each tick alone, so what it reads is not followed."""
    def draw(pen: Graphics):
        end, time = pen.width - RIGHT, tick()
        gone = [(start, until) for start, until in untrack(shaded) if until > time - SPAN]
        across, ground = seconds(pen, time, LEFT, end), 0
        for start, until in gone:
            pen.fill(with_alpha(PALE, 0.55))
            pen.rect(max(LEFT, across(start)), 0, across(until) - max(LEFT, across(start)), height * len(rows))
        for row in rows:
            ground += height
            told = [each for each in untrack(row.told) if time - SPAN - 1 < each[0] <= time]
            ink = RED if row.drawn == "answer" else INK if row.moves else GREY
            pen.fill(HAIR)
            pen.rect(0, ground, pen.width, 0.5)

            def high(number: float) -> float:
                return max(0.8, (height - 6) * clamp(number / row.high))

            def up(number: float) -> float:
                return ground - high(number)

            for others, color in row.under:
                outline = stepped([each for each in untrack(others) if time - SPAN - 1 < each[0] <= time], time, across, up, LEFT)
                if outline:
                    pen.fill(color)
                    pen.polygon([(outline[0][0], ground), *outline, (outline[-1][0], ground)])
            seen = [(at, number) for at, number in told if across(at) >= LEFT]
            if row.drawn == "answer":
                for at, _ in seen:
                    pen.fill(GREY if any(start <= at < until for start, until in gone) else RED)
                    pen.rect(across(at), ground - height + 6, 1, height - 8)
            elif row.drawn == "event":
                pen.fill(ink)
                for at, number in seen:
                    pen.rect(across(at) - 1, up(number), 2, high(number))
            elif row.drawn == "step":                       # up from the middle of its lane, or down
                pen.fill(ink)
                for at, number in seen:
                    pen.rect(across(at) - 0.5, ground - (height - 6) / 2 - (height - 8) / 2 * (number > 0), 1.25, (height - 8) / 2)
            elif row.drawn == "number":
                pen.text_style(kit.SANS, 11, font_weight=700)
                for (at, number), until in zip(told, [*(at for at, _ in told[1:]), time]):
                    if across(until) > LEFT:
                        start = max(LEFT, across(at))
                        pen.fill(with_alpha(INK, 0.12 if number == 1 else 0.3))
                        pen.rect(start, ground - height + 7, across(until) - start, height - 8)
                        pen.fill(INK)
                        pen.rect(start, ground - height + 7, 1, height - 8)
                        pen.text(f"{number}", start + 6, ground - height / 2 + 4)
            elif told:
                outline = stepped(told, time, across, up, LEFT)
                if outline and row.under:
                    pen.no_fill()
                    pen.stroke(ink)
                    pen.stroke_width(1.25)
                    pen.polygon(outline, closed=False)
                    pen.no_stroke()
                elif outline:
                    pen.fill(with_alpha(ink, 0.22))
                    pen.polygon([(outline[0][0], ground), *outline, (outline[-1][0], ground)])
                    if row.drawn == "held":
                        pen.fill(ink)
                        for at, number in seen:
                            pen.rect(across(at), up(number), 1, high(number))
            pen.text_style(kit.SANS, 10)
            pen.fill(RED)
            for at, words in untrack(row.noted):
                if across(at) >= LEFT:
                    pen.text(words, across(at) + 18, ground - height / 2 + 4)
            pen.fill(RED if row.drawn == "answer" else kit.PALETTE.foreground if row.moves else ASH)
            if row.drawn == "answer":
                pen.text_style(kit.SANS, 11, font_weight=400)
            else:
                pen.text_style(kit.MONO, 10, font_weight=400)
            pen.text(row.name, 0, ground - 5)
            reading = f"{len(seen)}" if row.drawn == "answer" else row.said(told[-1][1]) if told else ""
            pen.text(reading.replace("-", "\N{MINUS SIGN}"), end + 8, ground - 5)
            pen.text_style(kit.SANS, 11)
            pen.text(row.moves or "nobody", pen.width - 50, ground - 5)
        pen.fill(RED)
        pen.text_style(kit.SANS, 10)
        for start, until in gone:
            if across(until) > LEFT + 40:
                pen.text(shade, max(LEFT, across(start)) + 3, 10)

    return canvas(draw, height=height * len(rows) + 16)


def trace(tick: Readable[float], value: Callable[[], float], height: float) -> Element:
    """What a value has been, over the time that a lane goes back."""
    shown = deque(maxlen=SPAN * 30)

    @use_frame(time_step=1 / 30)
    def follow(frame: Frame):
        shown.append((frame.time, value()))

    def draw(pen: Graphics):
        time = tick()
        if shown and time:
            points = np.array(shown)
            points = points[(points[:, 0] > time - SPAN) & (points[:, 0] <= time)]
            pen.fill(HAIR)
            pen.no_stroke()
            pen.rect(0, pen.height - 1, pen.width, 0.5)
            pen.no_fill()
            pen.stroke(INK)
            pen.stroke_width(1.25)
            pen.polygon(np.stack([pen.width * (1 - (time - points[:, 0]) / SPAN), (pen.height - 2) * (1 - points[:, 1]) + 1], 1), closed=False)

    return canvas(draw, height=height)
