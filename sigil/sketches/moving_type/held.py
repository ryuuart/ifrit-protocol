"""The point of a letter that a move holds still, and what becomes of an order when time comes in frames."""

from math import ceil

from sigil import Graphics, kit, motion
from sigil.elements import canvas
from sigil.glyphs import Move, Piece
from sigil.signals import Readable

from moving_type.drawing import ASH, FAINT, INK, PAPER, RATE, RED, RULE, filled, lettering, letters, looped, said, stroked

WORD, SIZE = "jumpy", 54
POINTS = "center", "baseline", "left bottom"
KINDS = {
    "Squash": ("Move(scale=(1.3, 0.6))", Move(scale=(1.3, 0.6)), "a landing"),
    "Turn": ('Move(rotate="24deg")', Move(rotate="24deg"), "a sway"),
    "Lean": ('Move(skew_x="-26deg")', Move(skew_x="-26deg"), "a gust"),
}
WIDE, NAMES, HEAD, DOWN = 670, 136, 26, 98
ROUND, SHOWN = 50, 12                           # a swing there and back, and far out in the still

LETTERS = "abcdefghijklmnopqrstuvwxyz"[:24]
STEPS = {"30 ms": 0.030, "46 ms": 0.046, "1/24 s": 1 / RATE}
SPAN, UNIT, TALL = 27, 21.4, 76


def points(frame: Readable[int]):
    """Three moves about three points: the rule is where the word stands, the grey is the word at rest, and a ring is on the point that each letter is held by."""
    across = (WIDE - NAMES) / 3
    line = lettering(WORD, SIZE)

    def draw(pen: Graphics):
        amount = motion.sine(frame() / RATE, period=ROUND / RATE)
        for column, point in enumerate(POINTS):
            said(pen, f'"{point}"', NAMES + across * column, 10, 10.5, ASH, face=kit.MONO)
        for row, (name, (code, move, _)) in enumerate(KINDS.items()):
            y = HEAD + DOWN * row
            stroked(pen, RULE, 1)
            pen.line(0, y, WIDE, y)
            said(pen, name, 0, y + 24, 12.5, INK, 500)
            for number, words in enumerate(code.replace("(", "(\n  ", 1).split("\n")):
                said(pen, words, 0, y + 39 + 12.5 * number, 10, ASH, face=kit.MONO)
            for column, point in enumerate(POINTS):
                x, top = NAMES + across * column, y + 18
                for piece in glyphs_of_word():
                    piece.draw(pen, x, top, fill="transparent", stroke=(FAINT, 0.8))
                stroked(pen, ASH, 1)
                pen.line(x - 4, top + line.baseline, x + across - 14, top + line.baseline)
                filled(pen, INK)
                for piece in glyphs_of_word():
                    # A squash goes one way and comes back; what sways goes both.
                    piece.draw(pen, x, top, move * (abs(amount) if name == "Squash" else amount), transform_origin=point)
                for piece in glyphs_of_word():
                    pen.fill(PAPER)
                    pen.stroke(INK)
                    pen.stroke_width(1.2)
                    pen.circle(x + held(piece, point)[0], top + held(piece, point)[1], 2.6)
    return canvas(draw, width=WIDE, height=HEAD + DOWN * len(KINDS))


def glyphs_of_word():
    return letters(WORD, SIZE)


def held(piece: Piece, point: str) -> tuple[float, float]:
    """Where in its line the point of a letter is that ``transform_origin`` names."""
    room = piece.bounds
    return {"center": (room.center.x, room.center.y), "baseline": (room.center.x, piece.layout.lines[0].baseline),
            "left bottom": (room.x, room.y + room.height)}[point]


def shows(index: int, step: float) -> int:
    """The first frame that has a letter: the one that begins when it sets out, or the next after that."""
    return ceil(round(index * step * RATE, 6))


def frames(frame: Readable[int]):
    """Letters stacked over the frame that first shows each of them."""
    left = WIDE - SPAN * UNIT

    def draw(pen: Graphics):
        now = frame()
        for row, (name, step) in enumerate(STEPS.items()):
            foot = 24 + TALL * (row + 1) + 14 * row
            held: dict[int, list[str]] = {}
            for index, letter in enumerate(LETTERS):
                held.setdefault(shows(index, step), []).append(letter)
            most, last = max(map(len, held.values())), max(held)
            empty = [each for each in range(last) if each not in held]
            said(pen, name, 0, foot - 38, 12.5, INK, 500)
            told = "one to a frame" if most == 1 and not empty else f"{sum(len(each) - 1 for each in held.values())} doubled up" if most > 1 else f"{len(empty)} frames empty"
            said(pen, told, 0, foot - 22, 11, ASH)
            stroked(pen, INK, 1)
            pen.line(left, foot, WIDE, foot)
            for each in range(SPAN):
                x = left + UNIT * (each + 0.5)
                stroked(pen, RULE, 1)
                pen.line(x - UNIT / 2, foot, x - UNIT / 2, foot + 4)
                if each in empty:
                    pen.rect(x - 8, foot - 24, 16, 19)
                for place, letter in enumerate(held.get(each, ())):
                    said(pen, letter, x, foot - 8 - 23 * place, 24, RED if each == now else INK if each < now else FAINT, 700, "center")
            if now < SPAN:
                filled(pen, RED)
                pen.rect(left + UNIT * now, foot, UNIT, 3)
        for each in range(SPAN):
            said(pen, each, left + UNIT * (each + 0.5), foot + 18, 9.5, RED if each == now else ASH, align="center")
    return canvas(draw, width=WIDE, height=24 + 3 * TALL + 28 + 24)


def section(film: Readable[int]):
    swing, count = looped(film, ROUND, SHOWN), looped(film, 50, 16)
    return kit.columns(
        kit.section("The point that is held still", points(swing), index=4,
                    note="Each letter has its own, the ring. Held by the baseline, a squashed one still stands on it.", code="transform_origin=…"),
        kit.section("Time comes in frames", frames(count), index=5,
                    note="24 letters set out one after another, each over the frame that first shows it. A frame is 41.7 ms.", code="each=…"),
        spans=(6, 6))
