"""Twelve levers of a railway signal box, and everything that moves because of one of them and nothing that does not.

A lever's stroke is one number, a `signal`. What stands on it is worked out from it by functions that say what they read, each
a `computed`: which way the lever stands, whether another may move, how high an arm is, what is told of it. An element follows
one of these and an `effect` does something once it is another. So a pull goes as far as it is wired, and the sheet counts how far.

Pull a lever with the pointer or with the keys 1 to 0, - and =. One that the locking holds gives on its catch and comes back, and
its plate says what holds it. Drag the ruler of the fourth part, walk the bench of the seventh with a pointer, press "Try again".

EDIT THESE FIRST
  SCRIPT: the second and the lever, for as long as nobody is there. 0 is the box ahead, which gives Line Clear.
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
    (1.0, 2), (2.0, 5), (3.0, 7), (4.0, 5), (4.6, 10), (5.5, 3), (8.0, 3), (9.2, 5), (11.6, 5), (12.6, 7), (13.7, 10), (17.0, 10),
    (18.5, 5), (19.6, 2), (20.8, 4), (22.0, 0), (22.6, 4), (23.8, 1), (27.0, 1), (28.0, 4), (29.0, 0),
]
AGAIN = 34.0                    # the seconds after which it begins anew
OVER_AT_FIRST = 2, 5


@sketch(size=(1240, 7160), capture_at=6.1)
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
        kit.figure(model.stage(works, board, 640), caption=" \N{MIDDLE DOT} ".join(f"{index + 1} {words}" for index, words in enumerate(model.STEPS)) + ". The posts of 1, 4, 9, 11 and 12 are farther along than the table."),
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
        kit.section("The frame", frame.frame(works), index=1, note="Pull one, or press its key. Red in the slot is how far it has come."),
        kit.section("The box as a graph", kit.columns(
            kit.figure(graph.picture(circuit, "pull", 470), kit.columns(graph.counts(circuit, "pull"), graph.chain(circuit, works.pulled), spans=(6, 6)), label=computed(lambda: circuit.spreads["pull"]().title),
                       caption="A square is written, a round is worked out, a point is done. Full red came out another; a red ring ran and came out the same, "
                               "and nothing beyond it ran for that. A value is worked out when it is asked for: the trains ask for the arm at every step of "
                               "their own, and nobody asks more than once a picture how the lever stands."),
            box(kit.figure(graph.picture(circuit, "report", 200, named=False), label=computed(lambda: circuit.spreads["report"]().title + ", twice a second")),
                graph.counts(circuit, "report"),
                kit.figure(graph.picture(circuit, "tile", 200, named=False), label=computed(lambda: circuit.spreads["tile"]().title or "A tile")),
                graph.counts(circuit, "tile"), gap=14),
            spans=(8, 4),
        ), kit.columns(
            kit.figure(image(board, width="100%", height=board.height * 768 / board.width), label="The diagram over the levers",
                       caption="The same picture hangs in the box above. It is one tree, shown twice and made once."),
            box(kit.figure(writes, label="Three writes in one picture, and their sum", caption=computed(
                    lambda: f"A bar is a write, a round the sum worked out, a point what is done with it. {wrote()}")),
                kit.figure(holding, label="Two of three still hold it", caption=holds_still), gap=18), spans=(8, 4),
        ),
            index=2, note="One graph, three times: what ran for a pull, for a report and for a tile."),
        kit.section("What holds what", kit.columns(
            holds.locking(works),
            box(kit.numeral(f"{len(ALLOWED)}", color=kit.PALETTE.foreground, font_size=72, caption=f"of {WAYS_TO_STAND} ways that eleven levers can stand"), holds.pairs(),
                text("Along a row, what is so while that lever is over. Red: never over too. Black: over too. Filled is written, open follows from it.",
                     classes="caption"), gap=14),
            spans=(8, 4),
        ), index=3, note=computed(lambda: f"The lock in red holds {works.refused()}." if works.refused() else "A lock goes in where a notch is, and nowhere else.")),
        kit.section("One number, every way", shapes.crossing(0.62), index=4, note="Eight ways to shape it, seven things that follow. Any goes with any."),
        kit.section("Once", kit.columns(
            kit.figure(line, label="One telephone, three boxes on it",
                       caption="effect(whom, listen), where what listen answers lets go. It is called before the next is taken, so never are two on the line."),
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
            kit.columns(three, worked_out, text("Three signals read one value that fails. It fails once, and all three are at danger. The one that is asked "
                                                "again reads it as it is by then; the others stay as they are, which is the safe side.", classes="caption"), spans=(3, 4, 5)),
            index=6, note="With no boundary, a computed, an effect and a handler fail to the wrong side."),
        kit.section("What lies under a point", bench_of_nine.element, bench_of_nine.table(), index=7, note=computed(bench_of_nine.says)),
        kit.section("A panel of tiles", tiles.element(), kit.columns(
            kit.figure(tiles.tiles(), caption="The six there are. The wash over a plate follows a signal of its own, and fades with nothing made again."), tiles.table(), spans=(8, 4)),
            index=8, note="Six tiles, one picture. Every 0.7 seconds one of them is exchanged."),
        kit.section("Reported twice a second", reported.readings(works), kit.figure(
            reported.day(), label=f"How far a wire of 700 yards is too long on a hot day, every half hour: {reported.needing()} of 48 need the adjuster"), index=9,
                    note="B is told each time too, and is what it was."),
        title="Pull 3",
        subtitle=computed(lambda: f"Of twelve levers at a junction, {works.pulled()} is {'pulled' if works.levers[works.pulled()].goal else 'put back'}. It moves what is wired to it, and nothing else is worked out."),
        footer="A model. The distances are pressed together, the trains keep no timetable, the posts are turned toward whoever looks, and a repeater changes at 5 and 35 degrees because "
               "the sheet says so. Not shown: what the page itself worked out to be drawn, which a sketch cannot ask of its own.",
        stylesheet=[kit.STYLESHEET, *frame.STYLESHEET, *shapes.STYLESHEET, *failing.STYLESHEET, *bench.STYLESHEET, *reported.STYLESHEET],
    )
