"""Two moves at once, and one after another: which parts of them add and which multiply."""

from collections.abc import Callable
from math import degrees

from sigil import Graphics, color, kit, motion
from sigil.elements import canvas
from sigil.glyphs import Move, Piece, enter, jitter, wave
from sigil.signals import Readable

from moving_type.drawing import ASH, CELL, FAINT, INK, PAINT, RATE, RED, RULE, filled, lettering, letters, looped, said, stroked, through

WORD, SIZE, SPOKEN = "airship", 46, 3           # the letter whose numbers are written is the fourth
WIDE, HIGH = 670, 132
ROUND = 60
SWELL = motion.keyframes([(0, (1, 1)), (0.3, (1.3, 0.7)), (0.6, (0.85, 1.2)), (1, (1, 1))], "ease-in-out")
LIT = "#b3ab98"
UNLIT = 0.12, 0.12, 0.12                        # what the pale is multiplied by to be ink


def fading(index: int, time: float, by: int) -> Move:
    """Dimmer and brighter from letter to letter, ``by`` letters a swing."""
    return Move(opacity=motion.sine(time - index / by, 0.35, 1))


def tinted(index: int, time: float) -> dict:
    lit = motion.clamp((time - 0.07 * index) / 0.5)
    return dict(fill=LIT, tint=motion.lerp(UNLIT, (1, 1, 1), lit))


# What is added to what, and the number of it that a letter is told by.
Drawn = Callable[[int, float], Move | dict]
SUMS: list[tuple[str, str, Drawn, Drawn, Callable[[Move], float], str, str]] = [
    ("Rise and wave", "enter(…) + wave(…)", lambda index, time: enter(index, time, Move((0, 30)), each=0.06, easing="quad-out", duration=0.6),
     lambda index, time: wave(index, time, Move((0, 9)), each=0.12), lambda move: move.translate[1], "+", "How low the s is. The two distances add."),
    ("Pop and squash", 'dict(move=Move(scale=a) + Move(scale=b), transform_origin="baseline")', lambda index, time: enter(index, time, Move(scale=0.2), each=0.06, easing="back-out", duration=0.6),
     lambda index, time: Move(scale=SWELL((time - 0.06 * index) / 0.8)), lambda move: move.scale[1] if isinstance(move.scale, tuple) else move.scale, "×",
     "How tall the s is. One point holds a letter for both moves: the squash needs the baseline, so the pop grows from there too."),
    ("Scatter and tint", "dict(move=…, tint=…)", lambda index, time: enter(index, time, jitter(index, 0, Move((26, 30), rotate=1)), each=0.06, easing="cubic-out", duration=0.7),
     tinted, lambda move: move.translate[1], "", "How low the s is, and what its pale is multiplied by. Neither knows of the other."),
    ("Two fades", "Move(opacity=a) + Move(opacity=b)", lambda index, time: fading(index, time, 7), lambda index, time: fading(index, time + 0.35, 3),
     lambda move: move.opacity, "×", "How opaque the s is. Two halves are a quarter."),
]


def equation(one: Drawn, two: Drawn, number: Callable[[Move], float], sign: str, frame: Readable[int]):
    line, pieces = lettering(WORD, SIZE), letters(WORD, SIZE)
    step = (WIDE - 24) / 3

    def draw(pen: Graphics):
        filled(pen, CELL)
        pen.rect(0, 0, WIDE, HIGH)
        time = (frame() + 1) / RATE
        for place in range(3):
            x, y = 26 + step * place, 26
            stroked(pen, RULE, 1)
            pen.line(x - 6, y + line.baseline, x + line.width + 6, y + line.baseline)
            for piece in pieces:
                first, second = one(piece.index, time), two(piece.index, time)
                plain = isinstance(second, dict)
                answer = {"move": first} if place == 0 else (second if plain else {"move": second}) if place == 1 else {"move": first, **second} if plain else {"move": first + second}
                filled(pen, INK)
                piece.draw(pen, x, y, **answer, transform_origin="baseline" if sign == "×" else "center")
            first, second = one(SPOKEN, time), two(SPOKEN, time)
            if isinstance(second, dict):
                reading = (f"{number(first):.1f}", f"pale × {second['tint'][0]:.2f}", "both, apart")[place]
            else:
                value = number((first, second, first + second)[place])
                reading = f"{value:.2f}" if sign == "×" else f"{value:.1f}"
            middle = x + pieces[SPOKEN].bounds.center.x
            filled(pen, INK)
            pen.rect(middle - 8, y + line.height + 11, 16, 2)
            said(pen, reading.replace("-", "−"), middle, y + line.height + 27, 12, INK, 700 if place == 2 else 400, "center")
            if place:
                said(pen, ((sign or "+") if place == 1 else "="), x - 25, y + line.height + 27, 14, ASH, 400, "center")
    return canvas(draw, width=WIDE, height=HIGH)


# -- One after another -------------------------------------------------

THEN, THEN_SIZE, LARGE = "first, then", 25, 78
AFTER = dict(comes=0.4, lands=0.4, whole=1.1)   # seconds the letter comes for, when it is squashed, and when all is over
SQUASHED = motion.keyframes([(0.4, (1, 1, 0)), (0.52, (1.3, 0.62, 1)), (0.7, (0.88, 1.16, 0)), (0.95, (1, 1, 0))], "quad-in-out")
MOMENTS = 0.08, 0.3, 0.52, 0.74, 1.0


def followed(piece: Piece, time: float, size: float = 1) -> dict:
    """In, and then down: the squash has its first stop when the entrance is over. It pales by as much as it is squashed."""
    since = time - 0.02 * piece.index
    wide, high, accent = SQUASHED(since)
    return dict(move=enter(0, since, Move((0, 24 * size)), duration=AFTER["comes"]) + Move(scale=(wide, high)),
                fill=color.mix(INK, PAINT, accent), transform_origin="baseline")


def after(frame: Readable[int]):
    wide, left, top, foot = 900, 60, 116, 176
    along = (wide - left - 80) / AFTER["whole"]
    at = lambda time: left + along * time

    def draw(pen: Graphics):
        now = min((frame() + 1) / RATE, AFTER["whole"])
        filled(pen, CELL)
        pen.rect(0, 0, wide, top - 12)
        live = lettering(THEN, LARGE)
        x, y = (wide - live.width) / 2, (top - 12 - live.height) / 2
        stroked(pen, RULE, 1)
        pen.line(x - 24, y + live.baseline, x + live.width + 24, y + live.baseline)
        for piece in letters(THEN, LARGE):
            piece.draw(pen, x, y, **followed(piece, now, LARGE / THEN_SIZE))
        said(pen, f"now, {now:.2f} s", 14, 22, 11, RED, 700)
        pen.translate(0, top)
        line, pieces = lettering(THEN, THEN_SIZE), letters(THEN, THEN_SIZE)
        for time in MOMENTS:
            stroked(pen, RULE, 1)
            pen.line(at(time), 44, at(time), foot)
            for piece in pieces:
                piece.draw(pen, at(time) - line.width / 2, 4, **followed(piece, time))
        lanes = (("height", 62, lambda time: -enter(0, time, Move((0, 24)), duration=AFTER["comes"], fade=0).translate[1] / 24, 40),
                 ("tall", 126, lambda time: SQUASHED(time)[1] - 1, 50), ("wide", 126, lambda time: SQUASHED(time)[0] - 1, 50))
        for name, y, value, size in lanes:
            stroked(pen, RULE, 1)
            pen.line(left, y, wide - 80, y)
            stroked(pen, INK if name != "wide" else FAINT, 1.6)
            through(pen, [(at(step / 100), y - size * value(step / 100)) for step in range(int(100 * AFTER["whole"]) + 1)])
            filled(pen, RED)
            pen.circle(at(now), y - size * value(now), 3.2)
        for words, y in (("Entrance", 66), ("Squash", 130)):
            said(pen, words, 0, y, 11, INK, 500)
        for words, y, ink in (("height", 66, INK), ("height", 122, INK), ("width", 136, ASH)):
            said(pen, words, wide - 74, y, 10.5, ink)
        stroked(pen, INK, 1)
        pen.line(left, foot, wide - 80, foot)
        for tenth in range(0, 12):
            pen.line(at(tenth / 10), foot, at(tenth / 10), foot + (6 if tenth % 2 == 0 else 3))
            if tenth % 2 == 0:
                said(pen, f"{tenth / 10:g} s", at(tenth / 10), foot + 18, 9.5, ASH, align="center")
                stroked(pen, INK, 1)
        stroked(pen, RED, 1.2)
        pen.line(at(now), 48, at(now), foot)
    return canvas(draw, width=wide, height=top + foot + 24)


def rows() -> list[tuple]:
    """What the library makes of two moves, part by part."""
    both = Move((12, 0), rotate="10deg", skew_x="6deg", scale=0.5, opacity=0.5) + Move((-5, 0), rotate="20deg", skew_x="6deg", scale=1.3, opacity=0.5)
    halves = Move(scale=2) * 0.5 + Move(scale=2) * 0.5
    return [
        ("Distance", "add", "12 and -5", f"{both.translate[0]:g}"),
        ("Angle, lean", "add", "10° and 20°", f"{degrees(both.rotate):.0f}°"),
        ("Scale", "multiply", "0.5 and 1.3", f"{both.scale[0]:g}"),
        ("Opacity", "multiply", "0.5 and 0.5", f"{both.opacity:g}"),
        ("Tint", "multiplies the fill", "white and ½", "half as bright"),
        ("Fill", "the last one stands", "ink and grey", "grey"),
        ("Twice the size, by halves", "multiply", "½ and ½ of it", f"{halves.scale[0]:g}, not 2"),
    ]


def section(film: Readable[int]):
    frame, then = looped(film, ROUND, 9), looped(film, ROUND, 11)
    figures = [kit.figure(kit.well(equation(one, two, number, sign, frame), height=HIGH, padding=0), label=label, code=code, caption=says)
               for label, code, one, two, number, sign, says in SUMS]
    return kit.section(
        "Two at once",
        kit.comparison(figures, columns=2),
        kit.columns(
            kit.section("One after the other", after(then), minor=True, note="Not a sum: the squash begins where the entrance has ended. Under it, five moments of the same.", code="keyframes([(0.4, …), …])"),
            kit.section("What two moves come to", kit.table(rows(), heads=("", "", "of", "comes to"), left=(1,)), minor=True),
            spans=(8, 4)),
        index=8, note="The first and the second make the third. The numbers are of the s, the fourth letter.", code="Move + Move", gap=20)
