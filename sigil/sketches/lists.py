"""Twelve cars, one list: what a row keeps while the list it is in changes, told by the timing tower of a race.

At the top is the tower. Its rows are what ``each`` makes of a list of
numbers that changes all the time: cars pass, stop, come back and are out.
Beside it every row writes a line of where it was seen, so what became of a
row can be read afterwards. A save of this file, or of one beside it that has
the body run again, puts a red line with an S on that paper, and the lines go on.

Below, one question each: what a row is known by, where it stands, what is
left of one that is called back, one name twice, a row that fails, a list that
is folded shut or empty, a row that is dragged, a save and a restart. The last
part sums it up in one table. All of it but the folds and one drag is run ahead of the
picture by the component that is spoken of, and drawn from what came of it.

EDIT THESE FIRST
    ENTRIES, FAULTS     lists/race.py: who runs and how fast, and what becomes of whom
    PACE                lists/board.py: the seconds of the sheet for a lap
    HOLD, TRAVEL        lists/tower.py: how long a place is held open, and how long a row is on its way
    KNOWN_BY            lists/keyed.py: what the rows of the first part are known by
    EDITS               lists/saved.py: the saves of the last but one part

A click opens and shuts a row and folds a list, and the rows under *Drag any
of them* can be dragged.
"""

from sigil import Frame, kit, on_mount, sketch, use_frame, use_time
from sigil.elements import Element, box, row, text
from sigil.signals import Readable, computed, signal

from lists import failing, folds as folding, hand, kept, keyed, leaving, saved, score as paper, standing, tower as slots
from lists.board import Board
# workaround: these are called by their own names. A save goes on with what such a component was given; one that is reached
# through its module is given everything anew by each edit of its file.
from lists.folds import folds
from lists.record import Line, Record
from lists.score import score
from lists.tower import tower

STYLESHEET = [kit.STYLESHEET, *slots.STYLESHEET, *folding.STYLESHEET, *hand.SHEET]


@sketch(size=(1240, 5280), capture_at=39.9)
def lists() -> Element:
    time = use_time()
    board, record = Board(), Record()
    pointed = signal("")
    cards: dict[Line, tuple[Element, Element]] = {}     # what is seen of each row of the tower, and the first line in it
    list_of_cars = tower(board, record, cards, pointed)

    @use_frame
    def go(frame: Frame) -> None:
        board.play(frame.time)
        record.note(frame.time, cards, list_of_cars.bounds.y, paper.SECONDS, board.lead.peek())

    def tally(what: str) -> Readable[str]:
        return computed(lambda: str(record.count()[what]))

    on_mount(lambda: record.saves.set([*record.saves.peek(), time.peek()]))

    return kit.stage(
        row(box(score(board, record, time, pointed, slots.HIGH, slots.LEADER + 1), paper.key(), flex_grow=1), box(list_of_cars, slots.heads()), gap=6),
        kit.columns(
            kit.numeral(computed(lambda: str(board.passes())), caption="passes since the start. A car that stops, leaves or comes back is not one."),
            kit.table([
                ("cars in the list", "", computed(lambda: str(len(board.order())))),
                ("rows made", "the body runs once for each", tally("made")),
                ("called back in time", "to the row they had", tally("back")),
                ("called back too late", "to a new row", tally("again")),
                ("laps kept for the cars", "outside the rows, by number", computed(lambda: str(board.laps_kept()))),
                ("laps counted in the rows", "a new row counts from 0", computed(lambda: str(record.laps_counted()))),
            ], left=[1]),
            kit.console(board.log, visible=8), spans=(3, 5, 4)),
        kit.section("What a row is known by", keyed.crossing(), index=1, note="Five cars before and after a change. A line is one row, a bar its end and a dot a new one. 31 had been opened. A red line is a row that now shows another car."),
        kit.section("Where a row stands", standing.crossing(), index=2, note="Five rows, time from left to right. Step: units moved in one picture, at most. Over: how long rows that do not pass lay over each other. Red: a fault."),
        kit.columns(
            kit.section("Gone, and called back", leaving.strips(), index=3, note="A row counts the pictures it runs in, and turns its hand by that count."),
            kit.section("What 77 had", leaving.kept(), leaving.rules(), text("A row that has left the list rests. It counts nothing, its hand stands still and no change reaches it. Only its look goes on, by the ending_style. "
                                                                            "Called back while it can still be seen it is the same row and counts on. After that it is a new one.", classes="caption")), spans=(8, 4)),
        kit.columns(kit.section("One name twice", keyed.brothers(), index=4), kit.section("A car with no entry", *failing.section(), index=5), spans=(6, 6)),
        kit.section("Folded shut, and empty", *folds(board, time), index=6, note="The race above, live. The lists fold by themselves, and by a click on the name. On the charts grey is the time a list was shut."),
        kit.section("By hand", *hand.three_ways(time), index=7, note="46 is dragged from the dashed box into the other list. The red line is the pointer, and the ring is where the row lost hold of it."),
        kit.section("A save, and a restart", *saved.section(), index=8, note="A small tower in a file of its own. It is saved five times while it runs, at the thin red lines, and restarted at the thick one."),
        kit.section("What is left of a row", kept.table(), index=9, note="Six things a row has. Each mark was read off a row before and after the event."),
        title="Twelve cars, one list",
        subtitle="A row belongs to one car. What the row counts ends with the row; what is kept for the car stays.",
        footer="The race is a model and the names are made up. The score, the counts, the drawings and the table are taken from what the rows did. A plain value goes on over a save if a function that runs later reads it; one that only the body reads is worked out again. A save of what only runs later leaves no mark on the score, since nothing tells a sketch of it.",
        stylesheet=STYLESHEET)
