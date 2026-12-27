"""Twelve cars, one list: what a row keeps while the list it is in changes, told by the timing tower of a race.

At the top is the tower. Its rows are what ``each`` makes of a list of
numbers that changes all the time: cars pass, stop, come back and are out.
Beside it every row writes a line of where it was seen, so what became of a
row can be read afterwards. A save of this file, or of one beside it that has
the body run again, puts a red line with an S on that paper, and the lines go on.

Below, one question each: what a row is known by, where it stands, what is
left of one that is called back, one name twice, a row that fails, a list that
is folded shut or empty, a row that is dragged, a save and a restart.
Everything there is run ahead of the picture by the component that is spoken
of, and drawn from what came of it.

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
from sigil.elements import Element, box, row, rule, text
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


@sketch(size=(1240, 4860), capture_at=39.9)
def lists() -> Element:
    time = use_time()
    board, record = Board(), Record()
    pointed = signal("")
    cards: dict[Line, Element] = {}             # what is seen of each row of the tower
    list_of_cars = tower(board, record, cards, pointed)

    @use_frame
    def go(frame: Frame) -> None:
        board.play(frame.time)
        record.note(frame.time, cards, list_of_cars.bounds.y, paper.SECONDS)

    def tally(what: str) -> Readable[str]:
        return computed(lambda: str(record.count()[what]))

    on_mount(lambda: record.saves.set([*record.saves.peek(), time.peek()]))

    return kit.stage(
        row(box(score(board, record, time, pointed, slots.HIGH), paper.key(), flex_grow=1), box(list_of_cars, slots.heads()), gap=6),
        kit.columns(
            kit.numeral(computed(lambda: str(board.changes())), caption="times the order was another since the start"),
            kit.table([
                ("cars in the list", "", computed(lambda: str(len(board.order())))),
                ("rows made", "a body runs once for each, and again at a save", tally("made")),
                ("called back in time", "the row was still there", tally("back")),
                ("made again", "the row had gone", tally("again")),
                ("laps, as the cars have them", "kept by the number", computed(lambda: str(board.laps_kept()))),
                ("laps, as the rows counted them", "each its own", computed(lambda: str(record.laps_counted()))),
            ], left=[1]),
            kit.console(board.log, visible=8), spans=(3, 5, 4)),
        kit.section("What a row is known by", keyed.crossing(), index=1, note="Five cars before and after. A line is one row. A dot is where a body ran, a bar where a row ended. 31 had been opened by a reader, and red is a row that now shows another car."),
        kit.section("Where a row stands", standing.crossing(), index=2, note="Five rows of unequal height in twenty-four pictures, from left to right. Ground between them is a place that is held open. The hairline is where the list was written."),
        kit.columns(
            kit.section("Gone, and called back", leaving.strips(), index=3, note="Every other picture, at ten a second. A row counts those it runs in, and turns its hand."),
            kit.section("What 77 had", leaving.kept(), leaving.rules(), text("A row that is on its way out rests: it counts nothing, its hand stands, and it is told nothing. Its look goes on, by what the rule states for the end, which has a time of its own. "
                                                                            "So it can wait and then close while everything else is quick. As it is called back it is the row it was, and goes on from there.", classes="caption")), spans=(8, 4)),
        kit.columns(kit.section("One name twice", keyed.brothers(), index=4), kit.section("A car with no entry", *failing.section(), index=5), spans=(6, 6)),
        kit.section("Folded shut, and empty", *folds(board, time), index=6, note="The race above goes on in these. They fold by themselves, and by a click on the name."),
        kit.section("By hand", *hand.three_ways(time), index=7, note="46 is taken from the dashed box, up its list and into the other. The red line is the pointer, and a ring is where the row lost it."),
        kit.section("A save, and a restart", *saved.section(), index=8, note="A small tower in a file of its own, saved five times while it runs. Each red line is one."),
        kit.section("What is left of a row", kept.table(), index=9, note="Five things that are easily taken for one."),
        title="Twelve cars, one list",
        subtitle="A row is the car it was made for. What it counts itself goes with it; what is kept for the car does not.",
        footer="The race is a model of its own and the names are made up. The score, the counts and the drawings of parts 1 to 8 are of what the rows themselves said and where they were seen. Not shown: a save of what only runs later leaves no mark on the score, since nothing tells a sketch of it.",
        stylesheet=STYLESHEET)
