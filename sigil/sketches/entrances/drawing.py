"""The pen of the sheet: its inks, a line, a field, a word, a bar with its curve in it, the ladder of a company, and the doll that stands for one of it."""

from collections.abc import Iterable, Sequence

import numpy as np

from sigil import Graphics, Path, kit
from sigil.motion import ease

INK, ASH, RULE, WARM, PAPER, CELL, ROSE = (
    getattr(kit.PALETTE, name) for name in ("figure", "ash", "rule", "warm", "background", "cell", "rose"))
FAINT = "#b4ae9f"
PALE = "#dcd7ca"                                # of a bar: what it has still to go
RATE = 24                                       # frames a second, wherever frames are counted

CAUGHT = 0.42                                   # seconds: when every order and every move of the sheet is caught
LASTS = 0.4                                     # how long one of a company takes, and by what curve
CURVE = "cubic-out"
ROUND = 2.4                                     # of what is live: the seconds from one entrance to the next
HELD = 3.0                                      # and how long what is to be read is held where it is caught
STILL = 1.55                                    # when the still of the sheet is taken


def stroked(pen: Graphics, color=INK, width: float = 1.0, dash: Sequence[float] = ()):
    """What is drawn next is a line."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_dasharray(list(dash))


def filled(pen: Graphics, color=INK):
    """What is drawn next is a field."""
    pen.no_stroke()
    pen.fill(color)


def words(pen: Graphics, said: object, x: float, y: float, size: float = 10.5, color=INK, weight: int = 400, align: str = "left", face: str = kit.SANS):
    filled(pen, color)
    pen.text_align(align, "alphabetic")
    pen.text_style(font_family=face, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    pen.text(str(said), x, y)


def through(pen: Graphics, places: Iterable[tuple[float, float]]):
    """One line through some places."""
    pen.polygon(list(places), closed=False)


def bar(pen: Graphics, x: float, foot: float, long: float, high: float, easing, color=INK, under=PALE):
    """A move as a bar: as long as it lasts, and filled as high as it has come, so that a steep place is a fast one."""
    if long <= 0:
        return
    filled(pen, under)
    pen.rect(x, foot - high, long, high)
    filled(pen, color)
    curve, shares = ease(easing), np.linspace(0, 1, 25)
    pen.polygon([(x, foot), *((x + long * share, foot - high * min(max(curve(float(share)), 0), 1)) for share in shares), (x + long, foot)])


def ladder(pen: Graphics, delays: Sequence[float], x: float, y: float, step: float, second: float, lasts: float = LASTS, at: float | None = CAUGHT,
           high: float | None = None, easing=CURVE):
    """A bar for each of a company, one below another, from when it sets out, and the moment they are caught at."""
    high = step - 2 if high is None else high
    for place, delay in enumerate(delays):
        foot = y + step * (place + 1) - 1
        stroked(pen, RULE, 0.7)
        pen.line(x, foot, x + second * delay, foot)
        bar(pen, x + second * delay, foot, second * lasts, high, easing)
    if at is not None:
        stroked(pen, WARM, 1.4)
        pen.line(x + second * at, y - 3, x + second * at, y + step * len(delays) + 3)


#: A turned doll, from the middle of its foot up, 1 high: how far out it is at each height. It is turned in the round on the stage.
OUTLINE = ((0.0, 0.0), (0.225, 0.0), (0.235, 0.012), (0.235, 0.035), (0.222, 0.075), (0.203, 0.16), (0.182, 0.27), (0.160, 0.39), (0.135, 0.50), (0.105, 0.585),
           (0.080, 0.635), (0.073, 0.660), (0.085, 0.685), (0.125, 0.715), (0.155, 0.76), (0.168, 0.815), (0.165, 0.870), (0.142, 0.925), (0.103, 0.968), (0.052, 0.993),
           (0.0, 1.0))
DOLL = Path.polygon([(-out, -up) for out, up in OUTLINE] + [(out, -up) for out, up in reversed(OUTLINE)])


def doll(pen: Graphics, x: float, floor: float, high: float, color=INK):
    """The doll from the side, on a floor."""
    if high <= 0.2:
        return
    with pen.state():
        pen.translate(x, floor)
        pen.scale(high, high)
        filled(pen, color)
        pen.path(DOLL)


def caught_in(time: float) -> float:
    """Where a live copy is in its round. It is at CAUGHT in the still."""
    return (time - STILL + CAUGHT) % ROUND


def held_there(time: float) -> float:
    """The same for a copy that is to be read: it comes as far as CAUGHT, is held there a while, and goes on. The still is in the hold."""
    since = (time - STILL + CAUGHT + 0.3) % (HELD + ROUND)
    return since if since < CAUGHT else CAUGHT if since < CAUGHT + HELD else since - HELD
