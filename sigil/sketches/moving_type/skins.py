"""One letter of each move, every frame of it at once, and what changes about it as a curve over the same frames."""

from collections.abc import Callable
from functools import cache
from math import hypot
from typing import NamedTuple

from sigil import Graphics, color, kit, motion
from sigil.elements import canvas, text
from sigil.glyphs import Move
from sigil.signals import Readable, computed

from moving_type.drawing import ASH, CELL, FAINT, INK, RATE, RED, RULE, filled, looped, said, stroked, through
from moving_type.vocabulary import CARRY, LASTS, MOVES, Turn, pieces, posed

FRAMES = round(LASTS * RATE)                    # from setting out to landing
ROUND, SHOWN = 50, 5
WIDE, HIGH, CURVES = 210, 214, 74               # a tile, and the room of its curves
SMALL = 1.75                                    # how many times its size in the crossing a letter is in a strip, and laid over itself
LARGE = {"Rise": 5, "Slide": 4.6, "Pop": 8, "Spin": 6, "Scatter": 5.6, "Squash": 7.6}


def answered(name: str, frame: float) -> dict:
    """What the move says of a letter that set out at frame 0."""
    turn = turned(name, frame)
    given = MOVES[name](turn)
    return {"move": given} if isinstance(given, Move) else {"move": Move()} | given


def turned(name: str, frame: float) -> Turn:
    return Turn(pieces("a", name)[0], frame / RATE, dict(index=0, total=0, count=1))


class Curve(NamedTuple):
    """What of a letter changes: a number of what the move answered, 0 for as it set out and 1 for at rest, and in what words it is farthest away."""

    says: str
    value: Callable[[dict, float], float]
    farthest: str
    second: Callable[[dict, float], float] | None = lambda given, share: given["move"].opacity


def wide(given: dict) -> float:
    scale = given["move"].scale
    return scale if isinstance(scale, (int, float)) else scale[0]


def high(given: dict) -> float:
    scale = given["move"].scale
    return scale if isinstance(scale, (int, float)) else scale[1]


START = answered("Scatter", 0)["move"]
OF = {
    "Rise": Curve("height", lambda given, share: 1 - given["move"].translate[1] / 20, "20 units low"),
    "Slide": Curve("across", lambda given, share: 1 + given["move"].translate[0] / 26, "26 units left"),
    "Pop": Curve("scale", lambda given, share: (wide(given) - 0.2) / 0.8, "0.2 of its size"),
    "Spin": Curve("turn", lambda given, share: 1 + given["move"].rotate / 1.5708, "a quarter turn"),
    "Scatter": Curve("nearness", lambda given, share: 1 - hypot(*given["move"].translate) / hypot(*START.translate),
                     f"{hypot(*START.translate):.0f} units away"),
    "Squash": Curve("width", lambda given, share: wide(given), "1.3 wide, 0.7 high", lambda given, share: high(given)),
    "Type on": Curve("there", lambda given, share: given["move"].opacity, "not there", None),
    "Tint": Curve("ink", lambda given, share: share, "pale", None),
    "Flash": Curve("ink", lambda given, share: 1 - motion.clamp((color.rgba(given["fill"])[0] - 0.08) / 0.5), "all pale"),
    "Decode": Curve("itself", lambda given, share: float(given["letter"] == "a"), "another letter", None),
    "Draw on": Curve("outline", lambda given, share: min(share / 0.8, 1), "no outline", lambda given, share: motion.clamp((share - 0.8) / 0.2)),
    "Thicken": Curve("grade", lambda given, share: share, "grade 400", None),
}


TOLD = ("Can be told: from here on at least half of it is there, it is under 6 units from its place, turned by under 23° and over 0.65 of its size, "
        "and it is the right letter. Its outline is seven eighths drawn, and its ink a quarter of the way from pale.")


def readable(name: str) -> int:
    """The first frame from which the letter can be told, as ``TOLD`` has it."""
    def told(frame: int) -> bool:
        given = answered(name, frame)
        move, share = given["move"], turned(name, frame).share
        return (move.opacity >= 0.5 and max(map(abs, move.translate)) < 6 and abs(move.rotate) < 0.4 and min(wide(given), high(given)) > 0.65
                and given.get("letter", "a") == "a" and ("outline" not in given or share >= 0.7) and (name != "Tint" or share >= 0.25))
    return next(frame for frame in range(FRAMES, -1, -1) if not told(frame - 1) or frame == 0)


def exposures(pen: Graphics, name: str, now: int):
    """The letter on every frame, one drawing over another, with the way that the point it is held by takes."""
    piece = pieces("a", name)[0]
    room, held = piece.bounds, {}
    # A letter that grows where it stands would be hidden by itself, so that one is drawn as outlines alone.
    grows = name == "Pop"
    foot = piece.layout.lines[0].baseline if name == "Squash" else room.center.y
    with pen.state():
        size = LARGE[name]
        pen.scale(size)
        # The way from where it sets out to its rest has the middle of the tile, and the letter stands lower in its room than that is.
        start = answered(name, 0)["move"].translate
        left, top = (WIDE / size - room.width - start[0]) / 2, (HIGH / size - room.height - start[1]) / 2 - 2
        order = [frame for frame in range(FRAMES + 1) if frame != now] + ([now] if now <= FRAMES else [])
        for frame in order:
            given = answered(name, frame)
            end = frame in (0, FRAMES)
            ink = RED if frame == now else INK if end else ASH
            pen.stroke_linejoin("round")
            move = given["move"]
            piece.draw(pen, left, top, Move(move.translate, move.rotate, move.scale), fill="transparent" if grows else CELL,
                       stroke=(ink, (1.7 if frame == now or end else 0.8) / size), transform_origin=given.get("transform_origin", "center"))
            held[frame] = left + room.center.x + move.translate[0], top + foot + move.translate[1]
        stroked(pen, INK, 0.8 / size)
        through(pen, [held[frame] for frame in range(FRAMES + 1)])
        for frame, (x, y) in held.items():
            filled(pen, RED if frame == now else INK)
            pen.circle(x, y, (2.6 if frame == now else 1.6) / size)


def strip(pen: Graphics, name: str, now: int):
    """The letter on each frame beside the last, where one over another would hide it."""
    across, down = WIDE / 5, (HIGH - 14) / 3
    for frame in range(FRAMES + 1):
        x, y = frame % 5 * across, 8 + frame // 5 * down
        turn = turned(name, frame)
        with pen.state():
            pen.translate(x + across / 2, y + 2)
            pen.scale(SMALL)
            posed(pen, turn, MOVES[name](turn), -turn.piece.bounds.width / 2, 0, line=0.6)
        said(pen, frame, x + across / 2, y + down - 5, 9, RED if frame == now else ASH, 700 if frame == now else 400, "center")


@cache
def drawn_out(name: str, second: bool) -> list[float] | None:
    """One curve of a move, ten places to a frame."""
    value = OF[name].second if second else OF[name].value
    return value and [value(answered(name, tenth / 10), turned(name, tenth / 10).share) for tenth in range(10 * FRAMES + 1)]


def curves(pen: Graphics, name: str, now: int):
    """The parts of the move from 0, as it set out, to 1, at rest, on every frame."""
    left, right = 2, WIDE - 26
    at = lambda frame: left + (right - left) * frame / FRAMES
    up = lambda value: 64 - 46 * value
    stroked(pen, RULE, 1)
    pen.lines([(left, up(level), right, up(level)) for level in (0, 1)])
    for level in (0, 1):
        said(pen, level, WIDE - 18, up(level) + 3.5, 9.5, ASH)
    for values, ink, width in ((drawn_out(name, True), FAINT, 1.1), (drawn_out(name, False), INK, 1.7)):
        if values is None:
            continue
        drawn = [(at(tenth / 10), up(value)) for tenth, value in enumerate(values)]
        stroked(pen, ink, width)
        through(pen, drawn)
        filled(pen, ink)
        for frame in range(FRAMES + 1):
            pen.circle(*drawn[10 * frame], 1.5)
    if now <= FRAMES:
        stroked(pen, RED, 1.2)
        pen.line(at(now), 4, at(now), 68)
        filled(pen, RED)
        pen.circle(at(now), up(drawn_out(name, False)[10 * now]), 3.4)


def tile(name: str, frame: Readable[int]):
    shown = exposures if name in CARRY else strip
    second = {"Squash": "height", "Draw on": "fill"}.get(name, "opacity")
    curve = OF[name]
    both = curve.says if curve.second is None else f"{curve.says}, and pale the {second}"
    return kit.figure(
        kit.figure(kit.well(canvas(lambda pen: shown(pen, name, frame()), width=WIDE, height=HIGH), height=HIGH, padding=0), label=name),
        canvas(lambda pen: curves(pen, name, frame()), width=WIDE, height=CURVES),
        kit.output({both: "", "farthest": curve.farthest, "can be told from": f"frame {readable(name)}"}),
        gap=6)


def section(film: Readable[int]):
    frame = looped(film, ROUND, SHOWN)
    now = computed(lambda: min(frame(), FRAMES + 1))
    names = list(MOVES)
    return kit.section(
        "One letter of each",
        kit.comparison(tile(name, now) for name in names[:6]), kit.comparison(tile(name, now) for name in names[6:]),
        text(TOLD, classes="caption"),
        index=3, note=f"Every frame of a turn, which is {FRAMES} of them. Six moves carry a letter, and its frames lie over one another; six leave it where it "
                      "stands, and its frames are side by side.",
        code="piece.draw(…, move)")
