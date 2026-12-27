"""In, long enough, and out: how long a line stands still between the way it comes and the way it goes, and what goes on into the next."""

from sigil import Graphics, kit, motion
from sigil.elements import box, canvas, text
from sigil.glyphs import Move, enter
from sigil.signals import Readable

from moving_type.drawing import ASH, CELL, INK, RATE, RED, RULE, bar, filled, lettering, letters, looped, said, stroked
from moving_type.song import WORDS

LINE = "Come, take a trip in my airship"
WHOLE = 96                                      # frames from the first letter setting out to the last one gone
IN = dict(each=0.03, duration=0.45)
QUICK = dict(each=0.008, duration=0.2, easing="cubic-out")
A_WORD = 0.33                                   # seconds a word is given to be read in: a rule of thumb, and this sheet's
UP = Move((0, -18))

# How a letter goes, told the seconds that are left. An exit is an entrance whose time runs out, and so its order is turned round too.
EXITS = {
    "As it came": (lambda piece, left: enter(piece.index, left, Move((0, 18)), **IN), IN, "first", "The last letter goes first."),
    "In reading order": (lambda piece, left: enter(piece.index, left, UP, count=piece.count, origin="last", **QUICK), QUICK, "last", "Told “last”, it leaves from the first."),
    "From the centre": (lambda piece, left: enter(piece.index, left, UP, count=piece.count, origin="edges", **QUICK), QUICK, "edges", "Told “edges”, it leaves from the middle."),
    "All at once": (lambda piece, left: enter(piece.index, left, UP, **QUICK | dict(each=0)), QUICK | dict(each=0), "first", "The line goes as one."),
}


def gone(piece, how: dict, origin: str) -> tuple[float, float]:
    """The frames in which a letter sets out to go and is gone."""
    before = motion.stagger(piece.index, how["each"], count=piece.count, origin=origin)
    return WHOLE - RATE * (before + how["duration"]), WHOLE - RATE * before


def came(piece) -> tuple[float, float]:
    opens = RATE * motion.stagger(piece.index, IN["each"])
    return opens, opens + RATE * IN["duration"]


def still(how: dict, origin: str) -> float:
    """The seconds in which no letter moves."""
    pieces = letters(LINE, 25)
    return (min(gone(piece, how, origin)[0] for piece in pieces) - max(came(piece)[1] for piece in pieces)) / RATE


WIDE, NAMES, THIN = 900, 132, 3
TALL = THIN * 26 + 22


def lives(frame: Readable[int]):
    pieces, line = letters(LINE, 25), lettering(LINE, 25)
    unit = (WIDE - NAMES) / WHOLE
    at = lambda place: NAMES + unit * place

    def draw(pen: Graphics):
        now = frame() + 1
        for row, (name, (leave, how, origin, says)) in enumerate(EXITS.items()):
            y = 8 + TALL * row
            stroked(pen, RULE, 1)
            pen.line(0, y - 8, WIDE, y - 8)
            said(pen, name, 0, y + 14, 12.5, INK, 500)
            for number, words in enumerate(broken(says)):
                said(pen, words, 0, y + 30 + 13 * number, 11, ASH)
            for piece in pieces:
                top = y + THIN * piece.index
                (opens, lands), (sets, ends) = came(piece), gone(piece, how, origin)
                filled(pen, CELL)
                pen.rect(at(lands), top, unit * (sets - lands), THIN + 0.3)
                for first, last in ((opens, lands), (sets, ends)):
                    bar(pen, at(first), top + 0.3, unit * (last - first), THIN - 0.6, motion.clamp((now - first) / (last - first)))
            # The line at rest, so that it is seen how far a letter has gone and which of them have.
            filled(pen, RULE)
            for piece in pieces:
                piece.draw(pen, at(26), y + THIN * 13 - line.height / 2)
            filled(pen, INK)
            for piece in pieces:
                piece.draw(pen, at(26), y + THIN * 13 - line.height / 2,
                           enter(piece.index, now / RATE, Move((0, 18)), **IN) + leave(piece, (WHOLE - now) / RATE))
        foot = 8 + TALL * len(EXITS) - 8
        stroked(pen, INK, 1)
        pen.line(NAMES, foot, WIDE, foot)
        for each in range(0, WHOLE + 1, 12):
            stroked(pen, INK, 1)
            pen.line(min(at(each), WIDE - 0.5), foot, min(at(each), WIDE - 0.5), foot + 5)
            said(pen, each if each % 24 else f"{each // 24} s", at(each), foot + 17, 9.5, ASH if each % 24 else INK, align="center" if each < WHOLE else "right")
        stroked(pen, RED, 1.2)
        pen.line(at(now), 0, at(now), foot)
    return canvas(draw, width=WIDE, height=8 + TALL * len(EXITS) + 20)


def broken(words: str) -> list[str]:
    """A remark in lines of about twenty letters."""
    lines = [""]
    for each in words.split():
        lines = [*lines[:-1], f"{lines[-1]} {each}".strip()] if len(lines[-1]) + len(each) < 22 else [*lines, each]
    return lines


def told(name: str):
    """How far the line can be read from its beginning on each frame of its coming in: to the first letter not half there, or over four units from its place."""
    pieces = letters(LINE, 25)
    order = {"first": lambda piece: dict(index=piece.index, count=len(pieces)), "center": lambda piece: dict(index=piece.index, count=len(pieces), origin="center"),
             "by word": lambda piece: dict(index=piece.word, count=7), "at once": lambda piece: dict(index=0, count=1)}[name]
    spread = 0 if name == "at once" else IN["each"] * (len(pieces) - 1)

    def count(frame: int) -> int:
        moves = [enter(time=frame / RATE, start=Move((0, 18)), total=spread, duration=IN["duration"], **order(piece)) for piece in pieces]
        return next((place for place, move in enumerate(moves) if move.opacity < 0.5 or abs(move.translate[1]) > 4), len(moves))
    return [(frame, count(frame)) for frame in range(31)]


# -- From one line to the next -----------------------------------------

FIRST, SECOND = WORDS
KEPT = 10                                       # letters both lines begin with, a comma among them
SMALL = 20
AT = 7, 11                                      # the frames that stand beside the one that is now


def cut(piece, second: bool, frame: float) -> Move:
    return Move(opacity=float((frame >= 9) == second))


def out_then_in(piece, second: bool, frame: float) -> Move:
    return (enter(piece.index, (frame - 8) / RATE, Move((0, 14)), each=0.01, duration=0.3) if second else
            enter(piece.index, (9 - frame) / RATE, Move((0, -14)), each=0.004, count=piece.count, origin="last", duration=0.2, easing="cubic-out"))


def handed(piece, second: bool, frame: float) -> Move:
    if piece.index < KEPT:
        return Move(opacity=float(not second))
    return out_then_in(piece, second, frame if not second else frame + 3)


HANDED = [("A cut", cut, "Nothing moves, and nothing says what is new."), ("Out, then in", out_then_in, "All goes, and all comes back."),
          ("What both have stays", handed, "The eye keeps its place, and what is new moves.")]


def handover(frame: Readable[int]):
    wide, names, down = 1360, 146, 72
    across = (wide - names) / (1 + len(AT))
    lines = letters(FIRST, SMALL), letters(SECOND, SMALL)

    def draw(pen: Graphics):
        now = min(frame(), 24)
        for column, moment in enumerate((now, *AT)):
            said(pen, f"now, frame {now}" if column == 0 else f"frame {moment}", names + across * column, 10, 11, RED if column == 0 else ASH, 700 if column == 0 else 400)
        for row, (name, change, says) in enumerate(HANDED):
            y = 20 + down * row
            stroked(pen, RULE, 1)
            pen.line(0, y, wide, y)
            said(pen, name, 0, y + 22, 12.5, INK, 500)
            for number, words in enumerate(broken(says)):
                said(pen, words, 0, y + 36 + 12.5 * number, 10.5, ASH)
            for column, moment in enumerate((now, *AT)):
                filled(pen, INK)
                for second, line in enumerate(lines):
                    for piece in line:
                        piece.draw(pen, names + across * column, y + 20, change(piece, bool(second), moment))
    return canvas(draw, width=wide, height=20 + down * len(HANDED) + 4)


def section(film: Readable[int]):
    frame, change = looped(film, 100, 93), looped(film, 60, 5)
    needs = A_WORD * len(LINE.split())
    comes = (max(came(piece)[1] for piece in letters(LINE, 25))) / RATE
    rows = [(name, f"{comes:.2f}", f"{still(how, origin):.2f}", f"{WHOLE / RATE - comes - still(how, origin):.2f}",
             "long enough" if still(how, origin) >= needs else f"{needs - still(how, origin):.2f} short") for name, (_, how, origin, _) in EXITS.items()]
    return kit.section(
        "In, long enough, and out",
        kit.columns(
            lives(frame),
            box(kit.table(rows, heads=("seconds", "in", "still", "out", f"of {needs:.2f}")),
                text(f"If a word is given a third of a second, which is a rule of thumb, seven words want {needs:.2f} s standing still. "
                     "A quick exit gives the line the time that going the way it came takes from it.", classes="caption"),
                kit.figure(kit.chart({name: told(name) for name in ("at once", "by word", "center", "first")}, x_ticks=(0, 6, 12, 18, 24, 30), y_ticks=(0, 5, 10, 15, 20, 25), curve="step-after", names_at={"at once": 6, "by word": 11, "first": 17, "center": 22}, height=196),
                           label="How many letters can be read from the first on, by frame", caption="Read: each letter from the first up to it is half there and within 4 units of its place. A line that comes from its centre has a middle early and a beginning last of all."),
                gap=16),
            spans=(8, 4)),
        kit.section("From this line to the next", handover(change), minor=True, note="Three ways from one line of the song to the other."),
        index=10, note="An entrance slows into its place. An exit gathers speed, and a quick one takes less than half as long: the line has been read.", code="enter(index, left, …)")
