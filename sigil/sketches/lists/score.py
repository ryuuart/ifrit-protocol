"""The score of the tower: a strip of paper that runs under twelve pens, each held by a row.

Across is time, with now at the right edge. Down is where the middle of a row
was in each picture, so every line ends in its row. A line begins where a row
was made and stops where it was let go of, and is one line as long as it is one row.
"""

from collections.abc import Callable

from sigil import Graphics
from sigil.elements import Element, canvas
from sigil.signals import Readable, signal

from lists.board import Board
from lists.drawing import ASH, FAINT, INK, RULE, WARM, bar, dot, noted, ring, stroked, through, words
from lists.record import Line, Record

SECONDS = 40.0                                  # of the sheet, on the paper at once
FOOT = 26


def pieces(line: Line, begin: float, now: float) -> list[tuple[bool, list[tuple[float, float]]]]:
    """A line in stretches: whether the row was on its way out in it, and where it was."""
    if not line.places:
        return []
    ends = line.ended if line.ended is not None else now
    turns = [line.made, *(turn for rest in line.rests for turn in rest if turn is not None), ends]
    found = []
    for place, (start, stop) in enumerate(zip(turns, turns[1:])):
        if stop < begin:
            continue
        start = max(start, begin)
        inside = [(second, down) for second, down in line.places if start < second < stop]
        found.append((place % 2 == 1, [(start, down_at(line, start)), *inside, (stop, down_at(line, stop))]))
    return found


def down_at(line: Line, second: float) -> float:
    """How far down a row was at a second: where it was seen last until then."""
    down = line.places[0][1]
    for at, there in line.places:
        if at > second + 1e-9:
            break
        down = there
    return down


def draw_lines(pen: Graphics, record: Record, across: Callable[[float], float], begin: float, now: float, color: Callable[[Line], tuple[str, float]]) -> None:
    for line in sorted(record.lines, key=lambda line: color(line)[1]):
        inked, width = color(line)
        for resting, places in pieces(line, begin, now):
            stroked(pen, inked if not resting or width > 1.5 else FAINT, width if not resting else 1, (2, 2) if resting else ())
            through(pen, [(across(second), down) for second, down in places])
    for line in record.lines:
        if not line.places:
            continue
        inked, width = color(line)
        if line.made >= begin:
            dot(pen, across(line.made), down_at(line, line.made), inked)
        for since, until in line.rests:
            if until is None and since >= begin:
                bar(pen, across(since), down_at(line, since), inked)
            elif until is not None and until >= begin:
                ring(pen, across(until), down_at(line, until), inked)


def score(board: Board, record: Record, time: Readable[float], pointed: signal, height: float) -> Element:
    def draw(pen: Graphics) -> None:
        now, wide = time(), pen.width
        begin = now - SECONDS
        spoken, over = board.spoken(), pointed()

        def across(second: float) -> float:
            return wide - (now - second) * wide / SECONDS

        for lap, second in board.laps_at:
            if second >= begin:
                x = across(second)
                stroked(pen, RULE, 1)
                pen.line(x, 0, x, height)
                if lap % 2 == 0:
                    words(pen, f"lap {lap}", x, height + 14, 10.5, ASH, align="center")
        for place, second in enumerate(record.saves()[1:]):
            if second >= begin:
                stroked(pen, WARM, 1)
                pen.line(across(second), 0, across(second), height)
                words(pen, f"S{place + 1}", across(second) + 3, 9, 10.5, WARM, 700)

        def color(line: Line) -> tuple[str, float]:
            if line.name == (over or spoken):
                return WARM, 2.2
            return (INK, 1.8) if line.rests or line.kept else (ASH, 1.0)

        draw_lines(pen, record, across, begin, now, color)
        for line in record.lines:
            if not line.places or (line.ended is not None and line.ended <= begin + 1):
                continue
            inked, starts = color(line)[0], max(line.made, begin)
            x, y = across(starts), down_at(line, starts)
            if line.kept and starts > begin:
                noted(pen, f"{line.name}: a new row, {line.kept} laps kept", x, y + (17 if y < height - 40 else -8), inked)
            elif starts > begin:
                words(pen, line.name, x - 6, y + 3.5, 10.5, inked, 700, "right")
            else:
                words(pen, line.name, x + 4, y - 3, 10.5, inked, 700)
            for since, until in line.rests:
                if since < begin:
                    continue
                y = down_at(line, since)
                if until is not None:
                    noted(pen, f"{line.name}: called back, the same row", across(until) + 6, y + 17, inked)
                elif line.ended is None:
                    noted(pen, f"{line.name}: {board.cars[line.name].word() or 'gone'}, its place is held", across(since) - 8, y - 8, inked, "right")
                else:
                    noted(pen, f"{line.name}: its row ends, after {line.seconds:.0f} s", across(since) + 6, y - 8, inked)

    return canvas(draw, height=height + FOOT)


def key() -> Element:
    """What the marks of a score are."""
    marks = ((dot, "a row was made: its body ran"), (bar, "it was let go of, and is seen for a while yet"), (ring, "it was called back in that while"))

    def draw(pen: Graphics) -> None:
        x = 4.0
        for mark, said in marks:
            mark(pen, x, 7, INK)
            words(pen, said, x + 10, 10.5, 11, ASH)
            x += 28 + pen.text_layout(said).width
        words(pen, "A line is one row, wherever that was seen.", x, 10.5, 11, ASH)

    return canvas(draw, height=14)
