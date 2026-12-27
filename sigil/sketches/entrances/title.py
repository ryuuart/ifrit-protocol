"""What the sequence is of: the titles of a film, drawn from nothing but the time the sequence stands at."""

from functools import lru_cache

from sigil import Graphics, Path, glyphs, kit, motion, text
from sigil.glyphs import Move

from entrances.sequence import CREDIT_LINES, LETTER_LASTS, LETTERS_SPREAD, STATIONS, rolled, titles

WIDE, HIGH = 1360, 440                          # of the screen
LIGHT, GREY, RED = kit.DARK.foreground, kit.DARK.ash, "#ff2f3e"
LEVEL, LOWER, BEND = 232, 314, 930              # how far down the line runs, and to where it goes down from the bend on
THICK = 13
BRANCH = 44                                     # how far over the line the other branch runs
WINDOW = 470, 340, 440, 74                      # where the blind of the credits is seen: from the left, from the top, how wide and how high

LINE = Path.from_svg(f"M0 {LEVEL} H{BEND} L{BEND + LOWER - LEVEL} {LOWER} H{WIDE}")
LONG = LINE.length()


def at_share(share: float) -> tuple[float, float]:
    x, y, *_ = LINE.point_at_length(share * LONG)
    return x, y


# Between two of its stations the line has another branch.
FORK, JOIN = (STATIONS[name] * LONG for name in ("Kennington", "Camden Town"))
OTHER = Path.from_svg(f"M{at_share(STATIONS['Kennington'])[0]} {LEVEL} l{BRANCH} -{BRANCH} H{at_share(STATIONS['Camden Town'])[0] - BRANCH} l{BRANCH} {BRANCH}")
OTHER_LONG = OTHER.length()


@lru_cache(maxsize=None)
def pieces(said: str, size: float, weight: int, spacing: str = "0"):
    line = text.layout(said, font_family=kit.SANS, font_size=size, font_weight=weight, letter_spacing=spacing)
    return line, glyphs.split(line)


def part(pen: Graphics, path: Path, first: float, last: float, long: float):
    """The part of a path between two distances along it."""
    first, last = max(first, 0.0), min(last, long)
    if last > first:
        pen.stroke_dasharray([0, first, last - first, 2 * long])
        pen.path(path)


def title_letters():
    return pieces("The Northern Line", 158, 700, "-0.038em")


def letter_there(shown: float, index: int, count: int) -> float:
    """How far one letter of the title has come, of the way that all of them have."""
    return motion.beat(shown, index, count, total=LETTERS_SPREAD, duration=LETTER_LASTS)


def paint(pen: Graphics, at: float):
    """The screen as it stands at a time of the sequence."""
    sequence = titles()
    shown = sequence.value("title", at)
    if shown > 0:
        line, letters = title_letters()
        top = 8
        # Each comes up from under the line it stands on, and what is under that is not seen.
        with pen.layer(clip=Path.rect(0, 0, WIDE, top + line.lines[0].baseline + 40)):
            pen.no_stroke()
            pen.fill(LIGHT)
            for piece in letters:
                there = letter_there(shown, piece.index, piece.count)
                piece.draw(pen, 34, top, Move((0, 190 * (1 - motion.ease("cubic-out")(there)))))

    head = sequence.value("line", at)
    first, last = max(head - 1, 0) * LONG, min(head, 1) * LONG
    pen.no_fill()
    pen.stroke(RED)
    pen.stroke_width(THICK)
    pen.stroke_linejoin("round")
    part(pen, LINE, first, last, LONG)
    part(pen, OTHER, (first - FORK) / (JOIN - FORK) * OTHER_LONG, (last - FORK) / (JOIN - FORK) * OTHER_LONG, OTHER_LONG)
    pen.stroke_dasharray([])
    for name, share in STATIONS.items():
        opened = sequence.value(name, at)
        if opened > 0:
            x, y = at_share(share)
            pen.fill(kit.DARK.background)
            pen.stroke(LIGHT)
            pen.stroke_width(5.5 * min(opened, 1))
            pen.circle(x, y, 14.5 * opened)
            pen.no_stroke()
            pen.fill(LIGHT)
            pen.text_align("center" if x > 200 else "left", "alphabetic")
            pen.text_style(font_family=kit.SANS, font_size=17, font_weight=500)
            with pen.layer(opacity=motion.clamp(opened)):
                pen.text(name, x if x > 200 else x - 14, y + 44)

    under = sequence.value("subtitle", at)
    if under > 0:
        with pen.layer(opacity=under):
            pen.fill(LIGHT)
            pen.text_align("left", "alphabetic")
            pen.text_style(font_family=kit.SANS, font_size=24, font_weight=500)
            pen.text("A film in four stations", 42, 398 + 12 * (1 - under))
    # The credits are printed one under another on a blind that rolls up behind a window, so that one is never gone before the next is seen.
    left, over, wide, high = WINDOW
    opened = min(max(rolled(sequence, name, at) for name in CREDIT_LINES), 1) - max(rolled(sequence, list(CREDIT_LINES)[-1], at) - 1, 0)
    pen.no_stroke()
    pen.fill(GREY)
    for edge in (over, over + high):
        pen.rect(left, edge - 0.5, wide * opened, 1)
    with pen.layer(clip=Path.rect(left, over, wide, high)):
        for name, (role, who) in CREDIT_LINES.items():
            at_roll = rolled(sequence, name, at)
            if not 0 < at_roll < 2:
                continue
            down = over + high * (1 - at_roll)
            pen.text_align("left", "alphabetic")
            pen.fill(GREY)
            pen.text_style(font_family=kit.SANS, font_size=15, font_weight=400)
            pen.text(role, left, down + 24)
            pen.fill(LIGHT)
            pen.text_style(font_family=kit.SANS, font_size=34, font_weight=700, letter_spacing="-0.02em")
            pen.text(who, left, down + 58)
