"""What is alive on the panels: a lamp at each jack that gives, the button under the hand, the screen of the scope and the level at the end."""

from collections.abc import Callable
from typing import TYPE_CHECKING

import numpy as np

from sigil import Graphics, kit
from sigil.color import mix, with_alpha
from sigil.elements import Element, box, canvas
from sigil.signals import computed
from wires_function.modules import LAMP, MODULES, UNIT
from wires_function.patch import RATE, ROUND, Jack

if TYPE_CHECKING:
    from wires_function.case import Case

WARM = kit.DARK.warm


def now(case: "Case", jack: Jack) -> float:
    """How strong what a jack carries is at this moment, as a share of 5 volts: the most in a sixtieth of a second."""
    start = int(case.phase() * RATE)
    return min(1.0, float(np.abs(case.volts()[jack][max(0, start - RATE // 60):start + 1]).max(initial=0)) / 5)


def lamp(case: "Case", jack: Jack) -> Element:
    """Over its jack, where no cord that hangs from it can lie."""
    x, y, _ = MODULES[jack[0]].jacks[jack[1]]
    size = 1.35 * UNIT
    level = computed(lambda: round(now(case, jack), 2))
    return box(position="absolute", left=0, top=0, translate_x=x * UNIT - size, translate_y=(y - LAMP) * UNIT - size, width=2 * size,
               height=2 * size, border_radius=size, border="1px solid #0000008c",
               background=computed(lambda: mix("#4c1a1f", WARM, level())))


def screen(case: "Case") -> Callable[[Graphics], None]:
    """Two traces of the last two seconds, newest at the right, over a line that says what they are of."""
    def draw(pen: Graphics):
        wide, high = pen.width, pen.height - 22
        pen.no_stroke()
        pen.fill("#0a0f0c")
        pen.rect(0, 0, wide, pen.height, 5)
        pen.stroke(with_alpha("#d8e4d4", 0.13))
        pen.stroke_width(1)
        for line in range(1, 8):
            pen.line(wide * line / 8, 0, wide * line / 8, high)
        for line in range(1, 7):
            pen.line(0, high * line / 6, wide, high * line / 6)
        pen.no_fill()
        end = int(case.phase() * RATE)
        into = {strand.ends[1]: strand.ends[0] for strand in case.strands}
        for name, middle, scale, color in (("1", 0.42, 0.075, "#e8ede2"), ("2", 0.76, 0.036, WARM)):
            source = into.get(("Scope", name))
            if source is None:
                continue
            picked = np.arange(end - 2 * RATE, end)
            volts = np.where(picked >= 0, case.volts()[source][picked % int(ROUND * RATE)], 0)
            columns = volts.reshape(240, -1)
            low, tall = columns.min(1), columns.max(1)
            x = np.linspace(0, wide, 240)
            pen.stroke([(color, 1.6), (with_alpha(color, 0.16), 6)])
            pen.lines(np.column_stack((x, high * (middle - scale * low) + 0.6, x, high * (middle - scale * tall) - 0.6)))
            pen.no_stroke()
            pen.fill(color)
            pen.text_style(kit.MONO, 10)
            pen.text(f"{name}  {source[0]} {source[1]}", 9 if name == "1" else wide / 2, high + 15)
            pen.no_fill()

    return draw


def level(case: "Case") -> Callable[[Graphics], None]:
    def draw(pen: Graphics):
        pen.no_stroke()
        for column, side in enumerate(("left", "right")):
            source = next((strand.ends[0] for strand in case.strands if strand.ends[1] == ("Out", side)), None)
            share = now(case, source) if source else 0
            for step in range(9):
                pen.fill(WARM if step < 9 * share else "#4c1a1f")
                pen.circle(8 + 16 * column, pen.height - 7 - 12 * step, 4)

    return draw


def alive(name: str, case: "Case") -> list[Element]:
    lamps = [lamp(case, (name, jack)) for jack, given in MODULES[name].jacks.items() if given.carries]
    match name:
        case "Hand":
            size = 9.5 * UNIT
            lit = computed(lambda: case.phase() < 0.14)
            return [*lamps, box(position="absolute", left=0, top=0,
                                translate_x=15 * UNIT - size, translate_y=42 * UNIT - size, width=2 * size, height=2 * size,
                                border_radius=size, border="3px solid #2a2722", background=computed(lambda: WARM if lit() else "#8e2432"))]
        case "Scope":
            return [canvas(screen(case), position="absolute", left=16, top=50, width=292, height=206)]
        case "Out":
            return [canvas(level(case), position="absolute", left=52, top=152, width=32, height=112)]
    return lamps
