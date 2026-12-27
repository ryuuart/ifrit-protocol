"""Twelve levers of a railway signal box, and everything that moves because of one of them and nothing that does not.

A lever's stroke is one number, a `signal`. What stands on it is worked out from it by functions that say what they read, each
a `computed`: which way the lever stands, whether another may move, how high an arm is, what is told of it. An element follows
one of these and an `effect` does something once it is another. So a pull goes as far as it is wired, and the sheet counts how far.

Pull a lever with the pointer, or hold one of the keys 1 to 0, - and = until it is over. One that the locking holds gives on its catch and comes back, and
its plate says what holds it. Drag the ruler of the fourth part, walk the bench of the seventh with a pointer, press "Try again".

EDIT THESE FIRST
  SCRIPT: the second and the lever, for as long as nobody is there. "down" and "up" are the box ahead on that line, which gives Line Clear.
  OVER_AT_FIRST: the levers that are over as the sheet opens.
  NEEDS, in `live_values/junction.py`: how the others stand while a lever is over. The locks, the table and the count follow from it.
  RISE, in `live_values/works.py`: how an arm comes up once its wire is taut.
  SHAPES, in `live_values/shapes.py`: what is made of one number, each a call. FOLLOWERS beside it is what follows.
  PLACES, in `live_values/bench.py`: the points that are asked about.
  PERIOD, in `live_values/panel.py`: the seconds between two tiles.
"""

from live_values import bench, diagram, failing, frame, graph, holds, model, once, panel, reported, shapes
from live_values.circuit import COMPUTED
from live_values.junction import ALLOWED, WAYS_TO_STAND
from live_values.works import Works
from sigil import kit, sketch
from sigil.elements import Element, box, image, text
from sigil.signals import computed

SCRIPT = [
    # The branch is made and bolted for a down train that waits, while 10 is held.
    (1.0, 2), (2.0, 5), (3.0, 7), (4.0, 5), (4.6, 10), (5.5, 3), (8.0, 3), (9.2, 5), (12.0, 5), (13.0, 7),
    # The up train goes at last, and beside it the main line is made for a down train that need not stop.
    (14.0, 10), (15.0, "up"), (15.5, 9), (16.5, 5), (17.5, 2), (18.5, 4), (19.3, "down"), (19.8, 4), (20.8, 1),
    # Everything goes back behind them, but for 2 and 5.
    (22.4, 10), (24.6, 1), (25.6, 9), (26.6, "up"), (29.0, 4), (30.0, "down"),
]
AGAIN = 34.0                    # the seconds after which it begins anew
OVER_AT_FIRST = 2, 5


@sketch(size=(1240, 7604), capture_at=6.1)
def live_values() -> Element:
    works = Works(SCRIPT, AGAIN, OVER_AT_FIRST)
    circuit = works.circuit
    board = diagram.diagram(works)
    painted = diagram.counted(board)
    line, calls, _ = once.telephone()
    writes, wrote = graph.together()
    holding, holds_still = graph.still_held()
    three, worked_out = failing.one_for_three()
    pressed, heard = once.treadle()
    bench_of_nine, tiles = bench.Bench(works), panel.Panel(works)

    def pull(what: str) -> tuple[int, int]:
        return graph.tally(circuit, "pull")[what]

    def bell(rust: float, relay, marks: tuple[float, ...], label: str, says: str) -> Element:
        drawn, strokes, frames = once.bell(rust, relay, marks)
        return kit.figure(kit.well(drawn, height=150, padding=0, place="stretch"), label=label, caption=computed(
            lambda: f"{strokes()} {'stroke' if strokes() == 1 else 'strokes'} for one train, which was there for {frames()} pictures. {says}"))

    return kit.stage(
        kit.figure(model.stage(works, board, 640), caption=" \N{MIDDLE DOT} ".join(f"{index + 1} {words}" for index, words in enumerate(model.STEPS)) + ". The posts of 1, 4, 9, 11 and 12 are farther along than the table, and trains wait at those of 4 and 9 out of sight."),
        kit.columns(
            kit.numeral(computed(lambda: f"{pull(COMPUTED)[0]}"), caption=computed(
                lambda: f"of {pull(COMPUTED)[1]} values are worked out as {works.pulled()} is {'pulled' if works.levers[works.pulled()].goal else 'put back'}")),
            kit.table([
                ("signals written", computed(lambda: "{} of {}".format(*pull(graph.SIGNAL)))),
                ("effects done", computed(lambda: "{} of {}".format(*pull(graph.EFFECT)))),
                ("left alone", computed(lambda: f"{len(circuit.nodes) - len(circuit.spreads['pull']().ran)} of {len(circuit.nodes)}")),
                ("things of the diagram stated in the last picture", computed(lambda: f"{painted()[0]}")),
                ("painted", computed(lambda: f"{painted()[1]}")),
                ("kept as they were", computed(lambda: f"{painted()[2]}")),
            ]),
            kit.console(works.log, visible=8),
            spans=(3, 4, 5),
        ),
        kit.section("The frame", frame.frame(works), index=1, note="Pull one, or hold its key till it is over. Red in the slot is how far it has come."),
        kit.section("The box as a graph", kit.columns(
            kit.figure(graph.picture(works, "pull", 508), kit.columns(graph.counts(circuit, "pull"), graph.chain(circuit, works.pulled), spans=(6, 6)), label=computed(lambda: circuit.spreads["pull"]().title),
                       caption="A square is written, a round is worked out, a point is done. Full red came out another; a red ring ran and came out the same, "
                               "and nothing beyond it ran for that. A value is worked out when it is asked for: the trains ask for the arm at every step of "
                               "their own, and nobody asks more than once a picture how the lever stands. The band is the lever that is pointed at, here or on the bench of part 7."),
            box(graph.small(works, "done", ", the last to come as far as an effect"), graph.small(works, "report", ", twice a second"), graph.small(works, "tile", ""), gap=18),
            spans=(8, 4),
        ), kit.columns(
            kit.figure(image(board, width="100%", height=board.height * 768 / board.width), label="The diagram over the levers",
                       caption="Black is a way that is set. Red is a train, or a section whose relay has dropped, which is taken for one: A, B and C are those of part 9. "
                               "The same picture hangs in the box above. It is one tree, shown twice and made once."),
            box(kit.figure(writes, label="Three writes in one picture, and their sum", caption=computed(
                    lambda: f"A bar is a write, a round the sum worked out, a point what is done with it. {wrote()}")),
                kit.figure(holding, label="Two of three still hold it", caption=holds_still), gap=18), spans=(8, 4),
        ),
            index=2, note="One graph, four times: what ran for this pull, for one that let something else be done, for a report and for a tile."),
        kit.section("What holds what", kit.columns(
            kit.figure(holds.locking(works), caption="A lock is as long as from one blade to the other and the depth of a notch, so it is always in one of the two. The last is about moving and not "
                       "about standing: 7 has a notch for either way it may lie, and pushes the lock into 5 only between them. With 5 over it cannot."),
            box(kit.numeral(f"{len(ALLOWED)}", color=kit.PALETTE.foreground, font_size=72, caption=f"of {WAYS_TO_STAND} ways that eleven levers can stand"), holds.pairs(),
                text("Along a row, what is so while that lever is over. Red: never over too. Black: over too. Filled is written, open follows from it.",
                     classes="caption"), gap=14),
            spans=(8, 4),
        ), index=3, note=computed(lambda: f"The lock in red holds {works.refused()}." if works.refused() else "A lock goes in where a notch is, and nowhere else.")),
        kit.section("One number, every way", shapes.crossing(0.62), index=4, note="Eight ways to shape it, seven things that follow. Any goes with any."),
        kit.section("Once", kit.columns(
            kit.figure(line, label="One telephone, three boxes on it",
                       caption="effect(whom, listen), where what listen answers lets go. A strip is one instant, opened out: call 1, then call 2. In the first way nobody is on the "
                               "line between the two, in the other there are two at once."),
            calls, spans=(8, 4),
        ), kit.columns(
            bell(0, once.one_mark, (once.MARK,), "A clean rail", "The effect is done as it crosses, not while it is there."),
            bell(1, once.one_mark, (once.MARK,), "A rusty rail, one mark", "Every crossing is one."),
            bell(1, once.two_marks, (once.DROPS, once.PICKS), "A rusty rail, two marks", "It falls at the lower and picks up at the upper, and between them stays as it was."),
            spans=(4, 4, 4),
        ), kit.columns(
            kit.figure(pressed, label="A treadle, pressed for less than a picture", caption=computed(
                lambda: f"Pressed {heard['written']()} times. As a signal that is true and false again: heard {heard['pressed']()} times. As a count: heard {heard['times']()} times.")),
            kit.figure(once.deferred(), label="At the start, and only after it"), spans=(6, 6),
        ), index=5, note="What is done as a value changes, and not for as long as it has it."),
        kit.section("A circuit that fails", failing.cells(), kit.columns(
            kit.figure(failing.in_time(), label="One of them in time, pressed by a pointer of its own"), spans=(12,)),
            kit.columns(three, worked_out, text("Three signals read one value. When it fails, it fails once for the three, and all go to danger. One that is asked "
                                                "again reads it as it is by then. The others stay at danger until they are asked, which is the safe side.", classes="caption"), spans=(3, 4, 5)),
            index=6, note="With no boundary all five leave the signal clear, and two of them stop everything else too."),
        kit.section("What lies under a point", bench_of_nine.element, bench_of_nine.table(), index=7, note=computed(bench_of_nine.says)),
        kit.section("A panel of tiles", tiles.element(), kit.columns(
            kit.figure(tiles.tiles(), caption="The six there are, in one picture. Red over the panels is what was made again. It follows a signal of its own, and fades with nothing made again."), tiles.table(), spans=(7, 5)),
            index=8, note="A lamp or a signal goes on or comes off, every 0.7 seconds, and it is done in two ways."),
        kit.section("Reported twice a second", reported.readings(works), kit.figure(
            reported.day(), label=f"How much longer or shorter {reported.YARDS} yards of steel wire is than as it was cut, each half hour of a day: at {reported.needing()} of 48 the adjuster is wound"), index=9,
                    note="All three are told each time. One that is told what it was paints nothing."),
        title=computed(lambda: circuit.spreads["pull"]().title or "Twelve levers"),
        subtitle=computed(lambda: f"Of twelve levers at a junction, {works.pulled()} is {'pulled' if works.levers[works.pulled()].goal else 'put back'}. It moves what is wired to it, and nothing else is worked out for it."),
        footer="A model. The distances are pressed together, the trains keep no timetable, the posts are turned toward whoever looks, and a repeater changes at 5 and 35 degrees because "
               "the sheet says so. Wet ballast at C leaks as a curve has it, and the day of the wire is made up; its length is worked out from that. Not shown: what the page itself worked out to be drawn, which a sketch cannot ask of its own.",
        stylesheet=[kit.STYLESHEET, *frame.STYLESHEET, *shapes.STYLESHEET, *failing.STYLESHEET, *bench.STYLESHEET, *reported.STYLESHEET],
    )
