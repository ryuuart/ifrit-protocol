"""The locking as it is made: a blade for each lever with notches in it, and locks between them that can only be in one notch or the other."""

from sigil import Graphics, kit
from sigil.elements import Element, canvas
from sigil.motion import clamp

from live_values.junction import BOLTED, LEVERS, NEEDS, NORMAL, PAIRS, WORKING
from live_values.works import Works

INK, RED, ASH, HAIR, SKY, CELL = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "ash", "rule", "sky", "cell"))

#: Each lock: the lever that drives it, the lever it goes into, and which way that has to stand for its notch to be there.
LOCKS = [(number, other, way) for number, needs in NEEDS.items() for other, way in needs.items()] + [(number, other, NORMAL) for number, other in BOLTED.items()]
TRAVEL, HALF, NOSE, ROW, TOP = 19, 11, 7, 28, 62


def locking(works: Works) -> Element:
    def draw(pen: Graphics):
        pitch = (pen.width - 60) / (len(LEVERS) - 1)
        at = {number: 30 + pitch * (number - 1) for number in LEVERS}
        moved = {number: TRAVEL * works.stroke[number]() for number in LEVERS}
        foot = TOP + ROW * len(LOCKS) + 16
        refused = works.refused()

        def is_met(number: int, other: int, way: bool) -> bool:
            return works.stands[other]() is way

        rows = []
        for index, (number, other, way) in enumerate(LOCKS):
            y, side = TOP + ROW * index, 1 if other > number else -1
            # A lever that needs another keeps its lock in while it is over. The bolted one has a notch at each end, and keeps it in between them.
            stroke = works.stroke[number]()
            pushed = clamp((min(stroke, 1 - stroke) if number in BOLTED else stroke) / 0.12) if is_met(number, other, way) else 0
            holds = refused == number and not is_met(number, other, way)
            color = RED if holds else INK if pushed else SKY
            rows.append((number, other, way, y, side, NOSE * pushed * side, color))

        # The bars lie behind the blades.
        pen.no_stroke()
        for number, other, _, y, side, shift, color in rows:
            pen.fill(color)
            left, right = sorted((at[number] + side * HALF + shift, at[other] - side * (HALF + NOSE) + shift))
            pen.rect(left, y - 3, right - left, 6)

        # A blade is pushed down as its lever comes over, and its notches with it.
        for number in WORKING:
            x, down = at[number], moved[number]
            pen.fill("#fbfaf5")
            pen.stroke(RED if works.pulled() == number else INK)
            pen.stroke_width(1.3)
            pen.rect(x - HALF, 34 + down, 2 * HALF, foot - 34)
            for driver, other, way, y, side, _, _ in rows:
                if number not in (driver, other):
                    continue
                # The notch of the one that drives is by the lock while it stands normal, and that of the other while it stands as is needed.
                edge = side if number == driver else -side
                notch = y + down - (0 if number == driver or way is NORMAL else TRAVEL)
                pen.fill(CELL)
                for at_ in (notch, notch - TRAVEL) if number == driver and number in BOLTED else (notch,):
                    pen.polygon([(x + edge * (HALF + 1), at_ - NOSE), (x + edge * (HALF - NOSE), at_), (x + edge * (HALF + 1), at_ + NOSE)])
        pen.no_stroke()
        for number, other, _, y, side, shift, color in rows:
            pen.fill(color)
            for x, way in ((at[number] + side * HALF + shift, -side), (at[other] - side * (HALF + NOSE) + shift, side)):
                root = x if way == side else x + side * 0
                pen.polygon([(root, y - NOSE), (root + way * NOSE, y), (root, y + NOSE)])

        pen.text_style(kit.SANS, 12, font_weight=700)
        pen.text_align("center")
        for number in LEVERS:
            pen.fill(RED if works.pulled() == number or refused == number else INK if number in WORKING else HAIR)
            pen.text(str(number), at[number], 20)

    return kit.well(canvas(draw, width="100%", height="100%"), height=TOP + ROW * len(LOCKS) + 62, padding=(16, 20), place="stretch")


def pairs() -> Element:
    """Each lever over, along a row, and what that says of each other. Filled is written in NEEDS, open follows from it."""
    def draw(pen: Graphics):
        side = min((pen.width - 26) / 12, 27)
        pen.translate(26, 24)
        pen.text_style(kit.SANS, 10.5, font_weight=700)
        for number in LEVERS:
            pen.fill(INK if number in WORKING else HAIR)
            pen.text_align("center")
            pen.text(str(number), side * (number - 0.5), -9)
            pen.text_align("right")
            pen.text(str(number), -8, side * (number - 0.5) + 4)
        pen.stroke(HAIR)
        pen.stroke_width(1)
        for each in range(13):
            pen.line(0, side * each, 12 * side, side * each)
            pen.line(side * each, 0, side * each, 12 * side)
        for (one, other), what in PAIRS.items():
            x, y = side * (other - 0.5), side * (one - 0.5)
            color, written = RED if what == "never" else INK, other in NEEDS.get(one, {})
            size = 0.3 * side
            if written:
                pen.no_stroke()
                pen.fill(color)
            else:
                pen.no_fill()
                pen.stroke(color)
                pen.stroke_width(1.6)
            if what == "never":
                pen.rect(x - size, y - size, 2 * size, 2 * size)
            else:
                pen.circle(x, y, size)

    return canvas(draw, height=24 + 12 * 27 + 2)
