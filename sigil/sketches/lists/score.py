"""The score of the tower: a strip of paper that runs under twelve pens, each held by a row.

Across is time, with now at the right edge. Down is where the first line of a
row was in each picture, so every line ends in its row. A line begins where a
row was made and stops where it was let go of, and is one line as long as it is
one row. A row that is open is a pale band as high as it was, so that where all
the lines below it go down together, what pushes them is seen.
"""

from collections.abc import Callable

from sigil import Graphics
from sigil.elements import Element, canvas
from sigil.signals import Readable, signal

from lists.board import Board
from lists.drawing import ASH, FAINT, INK, PAPER, RULE, WARM, bar, dot, filled, noted, noted_beside, ring, stroked, through, words
from lists.record import Line, Record

SECONDS = 40.0                                  # of the sheet, on the paper at once
FOOT = 26
PALE = "#e9e5db"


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
        inside = [(second, down) for second, down, *_ in line.places if start < second < stop]
        found.append((place % 2 == 1, [(start, down_at(line, start)), *inside, (stop, down_at(line, stop))]))
    return found


def seen_at(line: Line, second: float) -> tuple[float, float, float]:
    """How far down a row was at a second, its top and its height: as it was seen last until then."""
    found = line.places[0]
    for there in line.places:
        if there[0] > second + 1e-9:
            break
        found = there
    return found[1:]


def down_at(line: Line, second: float) -> float:
    return seen_at(line, second)[0]


def open_stretches(line: Line, begin: float, now: float, high: float) -> list[list[tuple[float, float, float]]]:
    """When a row was higher than ``high``: each time as its seconds, with where its top and its foot were."""
    found: list[list[tuple[float, float, float]]] = []
    ends = line.ended if line.ended is not None else now
    is_open = False
    for second, _, top, height in [*line.places, (ends, *seen_at(line, ends))] if line.places else []:
        if height > high:
            if not is_open:
                found.append([])
            found[-1].append((max(second, begin), top, top + height))
        is_open = height > high
    return [stretch for stretch in found if stretch[-1][0] > begin]


def score(board: Board, record: Record, time: Readable[float], pointed: signal, height: float, shut: float) -> Element:
    """The paper, ``height`` units high. A row higher than ``shut`` is open."""
    def draw(pen: Graphics) -> None:
        now, wide = time(), pen.width
        begin = now - SECONDS
        spoken, over = board.spoken(), pointed()

        def across(second: float) -> float:
            return wide - (now - second) * wide / SECONDS

        def color(line: Line) -> tuple[str, float]:
            if line.name == (over or spoken):
                return WARM, 2.2
            return (INK, 1.8) if line.rests or line.kept else (ASH, 1.0)

        opened = [stretch for line in record.lines for stretch in open_stretches(line, begin, now, shut)]
        for stretch in opened:
            filled(pen, PALE)
            pen.stroke(PAPER)
            pen.stroke_width(2)
            pen.polygon([(across(second), top) for second, top, _ in stretch] + [(across(second), foot) for second, _, foot in reversed(stretch)])

        def ground(x: float, y: float) -> str:
            return PALE if any(across(first) <= x <= across(last) and any(top < y < foot for second, top, foot in stretch if across(second) <= x + 12)
                               for stretch in opened for first, last in ((stretch[0][0], stretch[-1][0]),)) else PAPER

        for lap, second in board.laps_at:
            if second >= begin:
                x = across(second)
                stroked(pen, RULE, 1)
                pen.line(x, 0, x, height)
                if lap % 2 == 0 and x < wide - 18:
                    words(pen, f"lap {lap}", x, height + 14, 10.5, ASH, align="center")
        for place, second in enumerate(record.saves()[1:]):
            if second >= begin:
                stroked(pen, WARM, 1)
                pen.line(across(second), 0, across(second), height)
                words(pen, f"S{place + 1}", across(second) + 3, 9, 10.5, WARM, 700)

        draw_lines(pen, record, across, begin, now, color)
        for second in record.quiet:
            for line in record.lines:
                if line.places and line.made < second - 1.5 and second - 1.5 > begin and (line.ended is None or line.ended > second) and not is_out(line, second):
                    x, y = across(min([second, *(at - 0.25 for at, number in board.pits if number == line.name and second - 1 < at < second + 0.3)])), down_at(line, second)
                    noted(pen, line.name, x, y + 3.5, color(line)[0], "right", ground(x - 8, y), 10)
        for second, number in board.pits:
            line = next((line for line in record.lines if line.name == number and line.places and line.made <= second and (line.ended is None or line.ended >= second)), None)
            if line is not None and second >= begin:
                notch(pen, across(second), down_at(line, second), color(line)[0])
        for line in record.lines:
            if not line.places or (line.ended is not None and line.ended <= begin + 1):
                continue
            inked, starts = color(line)[0], max(line.made, begin)
            x, y = across(starts), down_at(line, starts)
            if line.kept and starts > begin:
                noted_beside(pen, f"{line.name}: a new row; its car has {line.kept} laps", x, y - 8, inked, y + 17)
            elif starts > begin:
                words(pen, line.name, x - 6, y + 3.5, 10.5, inked, 700, "right")
            else:
                noted(pen, line.name, x + 4, y + 3.5, inked)
            for since, until in line.rests:
                if since < begin:
                    continue
                y = down_at(line, since)
                if until is not None:
                    noted_beside(pen, f"{line.name}: back in time, so the same row", across(until), y + 17, inked, y - 8)
                elif line.ended is None:
                    noted(pen, f"{line.name}: {board.cars[line.name].word() or 'gone'}, its place is held", across(since) - 8, y - 8, inked, "right")
                else:
                    noted_beside(pen, f"{line.name}: its row ends, after {line.seconds:.0f} s", across(since), y - 8, inked)

    return canvas(draw, height=height + FOOT)


def is_out(line: Line, second: float) -> bool:
    return any(since <= second and (until is None or second <= until) for since, until in line.rests)


def notch(pen: Graphics, x: float, y: float, color: str = INK) -> None:
    """A stop for fuel and tyres: open, as its lap is among the bars of a row."""
    pen.fill(PAPER)
    pen.stroke(color)
    pen.stroke_width(1.2)
    pen.stroke_dasharray([])
    pen.rect(x - 2.5, y - 5, 5, 10)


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


def key() -> Element:
    """What the marks of a score are."""
    marks = ((dot, "a row is made"), (bar, "it leaves the list, seen a while longer"), (ring, "it is called back in time"), (notch, "fuel and tyres"))

    def draw(pen: Graphics) -> None:
        x = 4.0
        for mark, said in marks:
            mark(pen, x, 7, INK)
            words(pen, said, x + 9, 10.5, 11, ASH)
            x += 26 + pen.text_layout(said).width
        filled(pen, PALE)
        pen.rect(x - 4, 1, 14, 12)
        words(pen, "an open row pushes down those below", x + 15, 10.5, 11, ASH)

    return canvas(draw, height=14)
