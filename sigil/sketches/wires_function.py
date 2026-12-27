"""A patched synthesiser: panels that are held out, turned, taken away and swapped while every cord stays in its hole.

What holds a cord is a jack, a named place on a panel that goes with whatever is done to that panel. `use_bounds` says how
much of the page a thing takes, which is another matter as soon as the thing is turned, so each jack is two small marks on
its panel, and where those are is what the cords ask. A cord has a length and hangs by it, and what lies on top was patched
last.

The patch is truly computed: a voltage that falls, turned over, makes a clock run faster as it falls, and as it is it makes
each strike softer, and that is a ball that comes to rest. One plug of it goes elsewhere by itself, round after round, and
the same patch is a tap, a card in a wheel, corn in a pan. Drag a panel, or a plug by its end, and the volts are worked out
again; point at a cord and the others stand back.

EDIT THESE FIRST
  PATCH: the cords, each from a jack to a jack, the first at the bottom of the pile.
  LENGTHS: the cords there are, in millimetres, as they are sold. Each is the shortest that reaches with an eighth to spare.
  LOOKS: the colour of a cord, by what it carries.
  HELD_OUT: which panel is out of its rails, how far across and down, how many degrees round and how much nearer.
  PULLED: the jack whose cord is moved about while nobody touches anything.
  ROUNDS: where its other plug is in each round, and what the patch is then. The sheet says these words wherever it speaks of it.
  CURVE: the knob of the fall, "logarithmic", "linear" or "exponential". One of them is a ball.
  The panels are the list MODULES in `wires_function/modules.py`, and what they do is OUTPUTS in `wires_function/patch.py`.
"""

import numpy as np

from sigil import kit, sketch
from sigil.elements import box
from sigil.signals import computed
from wires_function import anywhere, fastening, hanging, reading
from wires_function.case import WAY, Case, Round
from wires_function.cords import Look

PATCH = [
    (("Hand", "gate"), ("Fall", "trigger")),
    (("Hand", "gate 2"), ("Clock", "reset")),
    (("Fall", "out"), ("Copy", "in")),
    (("Copy", "3"), ("Turn over", "A")),
    (("Copy", "2"), ("Scope", "1")),
    (("Clock", "pulse 2"), ("Walk", "trigger")),
    (("Noise", "white"), ("Walk", "in")),
    (("Walk", "out"), ("Turn over", "B")),
    (("Turn over", "B out"), ("Filter", "1V/oct")),
    (("Copy", "1"), ("Level", "A level")),
    (("Noise", "white 2"), ("Level", "B")),
    (("Level", "A out 2"), ("Level", "B level")),
    (("Level", "B out"), ("Mix", "2")),
    (("Filter", "band 2"), ("Scope", "2")),
    (("Room", "right"), ("Out", "right")),
    (("Turn over", "A out"), ("Clock", "1V/oct")),
    (("Clock", "pulse"), ("Strike", "trigger")),
    (("Strike", "out"), ("Level", "A")),
    (("Level", "A out"), ("Filter", "in")),
    (("Filter", "band"), ("Mix", "1")),
    (("Mix", "out"), ("Room", "in")),
    (("Room", "left"), ("Out", "left")),
]
LENGTHS = [150, 300, 500, 800]
LOOKS = {
    "gate": Look("#c9a23c", "#6d5417", "#f3dfa2"),
    "slow": Look("#efece4", "#8f8a7d", "#ffffff"),
    "pitch": Look("#5b7f95", "#2d4654", "#a9c6d5"),
    "sound": Look("#211f1c", "#000000", "#77726a"),
}
SAYS = {"gate": "a gate, open or shut", "slow": "a voltage that moves", "pitch": "a pitch, an octave to a volt", "sound": "sound"}
HELD_OUT = {"Filter": (-9, 112, 9, 1.05)}
PULLED = "Clock", "1V/oct"
ROUNDS = [
    Round(("Turn over", "A out"), "A ball", "a ball that comes to rest", "it touches at each strike",
          "Turned over, the same fall makes them come faster.", "The clock runs faster as the voltage falls."),
    Round(None, "A tap that drips", "a tap that drips, and is shut", "a drop at each strike",
          "The clock has nothing in it, and keeps its pace.", "Pulled out, the clock keeps its pace, and the drops are softer until there are none."),
    Round(("Copy", "4"), "A card in the spokes", "a card in the spokes of a wheel", "a spoke at each strike",
          "As it is, it makes the clock go slower too.", "Not turned over, it slows as the wheel does."),
    Round(("Noise", "slow"), "Corn in a pan", "corn in a pan", "a grain at each strike",
          "The clock follows a voltage that wanders.", "A voltage that wanders, and so does the clock."),
]
CURVE = "logarithmic"


@sketch(size=(1240, 6190), capture_at=2.68)
def wires():
    case = Case(PATCH, LENGTHS, HELD_OUT, LOOKS, PULLED, ROUNDS, CURVE)
    crossings, now = reading.counted(case), case.round
    patch = tuple(PATCH)
    told = computed(lambda: reading.told(case.struck()[0]))

    def held() -> str:
        """What is true of the plugs at this moment, whoever moves them."""
        case.time()
        out = case.plugs_out()
        return "every cord is still in its hole" if not out else f"{'one plug is' if out == 1 else f'{out} plugs are'} out"

    def being() -> str:
        return now().being if now() else "something of your own" if len(case.struck()[0]) else "silent"

    diagram, straightened = reading.diagram(case, 330)
    first = [LOOKS[name] for name in ("gate", "pitch", "slow")]
    return kit.stage(
        case.element,
        kit.columns(
            kit.numeral(computed(lambda: told()[0]), caption=computed(lambda: told()[1])),
            kit.figure(reading.strikes_seen(case, 128), label=computed(lambda: ": ".join(reading.heading(case)))),
            spans=(4, 8),
        ),
        kit.columns(
            kit.table([
                ("strikes that are heard", computed(lambda: f"{len(case.struck()[0])}")),
                ("the first two, apart", computed(lambda: reading.apart(case.struck()[0], 0))),
                ("the last two, apart", computed(lambda: reading.apart(case.struck()[0], -1))),
                ("jacks in use", computed(lambda: f"{sum(end is not None for cord in case.patched() for end in cord)} of {len(case.ports)}")),
                ("times one cord lies on another", computed(lambda: f"{crossings()}")),
            ]),
            reading.key(case, SAYS),
            spans=(5, 7),
        ),
        kit.section("Where a thing can be taken hold of", fastening.held(), index=1,
                    note="Red is from the end of the wire to the socket, and how far. The library has no word for a port yet: the last row is made by hand."),
        kit.section("Four kinds of wire, three ways to say its ends", fastening.kinds(), index=2,
                    note="The same two turned boxes throughout. A side is a side of the page, and misses. A port, by hand here too, faces its own way."),
        kit.section("A cord has a length", kit.columns(
            kit.well(hanging.family(LOOKS["pitch"]), height=430, padding=0, place="stretch"),
            box(kit.columns(
                    kit.figure(hanging.one_curve(), label="How deep it hangs, as a share of its length",
                               caption="Two level ends, and how far they are apart. Long or short, every cord is on this line; "
                                       "the dots are the six at the left that reach."),
                    kit.figure(kit.well(hanging.settling(LOOKS["pitch"]), height=250, padding=0, place="stretch"), label="One end carried, and let hang",
                               caption="Every fifteenth of a second, until it is still."),
                ), hanging.two_lengths(), gap=20),
            spans=(4, 8),
        ), index=3, note="A wire is as long as it needs to be. A cord of 300 mm is 300 mm: nearer it hangs, at 300 it is taut, and farther a plug comes out."),
        kit.section("A tangle, and three ways to read it", kit.columns(
            kit.figure(kit.well(reading.tangle(case), height=306, padding=0, place="stretch"), label="As it lies",
                       caption=computed(lambda: f"{crossings()} crossings. The colour says what is carried.")),
            kit.figure(kit.well(reading.tangle(case, lambda cord: cord[1] in WAY), height=306, padding=0, place="stretch"), label="One strike, followed",
                       caption="Six cords, from the clock to where it is heard."),
            box(kit.figure(kit.well(reading.pile((0, 1, 2), first), height=138, padding=0, place="stretch"), label="Patched ochre, blue, white"),
                kit.figure(kit.well(reading.pile((2, 1, 0), first), height=138, padding=0, place="stretch"), label="Patched white, blue, ochre",
                           caption="The last one patched lies over the others for its whole length. None goes over one and under the next."), gap=12),
            spans=(4, 4, 4),
        ), kit.figure(diagram, label="By what feeds what", caption=computed(
            lambda: f"The same cords from jack to jack, {straightened()} crossings. Two halves of a panel that know nothing of each other are two boxes, "
                    "each with what it gives over one round.")),
            index=4, note="By colour, by following one, or drawn anew."),
        kit.section("What ten of the jacks carry", kit.columns(reading.traces(case), reading.by_curve(patch), spans=(8, 4)), index=5,
                    note=computed(lambda: f"One voltage falls, and makes each strike softer. {now().clock if now() else ''}")),
        kit.section("One plug, elsewhere", kit.comparison(*(reading.elsewhere(case, each) for each in ROUNDS)), index=6,
                    note="The whole patch, computed again with one end of one cord in another jack. Below: the wave, and its pitches up to 1000 hertz."),
        kit.section("Wherever both are", kit.comparison(
            kit.figure(anywhere.changing_places(LOOKS), label="Two change places", caption="Each cord stays in its two jacks all the way across."),
            kit.figure(anywhere.taken_out(LOOKS), label="One is taken out", caption="Its cord hangs by the end that is still in."),
            kit.figure(anywhere.under_a_lid(LOOKS), label="One goes under a lid", caption="The lid lies over cord and panel alike."),
            kit.figure(anywhere.from_itself(LOOKS), label="Both are on one", caption="What the filter gives is its own pitch."),
            kit.figure(anywhere.in_a_holder(LOOKS), label="One is in a holder",
                       caption="The holder is turned, leaned and shrunk; the panel is turned back inside it."),
            kit.figure(anywhere.on_a_body(LOOKS), label="One is on a body in a room", caption="From the flat page to a jack on a case that stands in space."),
            columns=3,
        ), index=7, note="A cord asks where its two jacks are, and never how they came there."),
        title="A patch, and what holds it",
        subtitle=computed(lambda: f"A synthesiser patched to be {being()}. Its filter is out of the case, and {held()}."),
        footer="Drag a panel or a plug. A strike runs along its cords slowed for the eye; in copper it takes some nanoseconds. "
               "Not shown: a cord that goes in front of one panel and behind the next. It is drawn at one depth.",
        stylesheet=kit.STYLESHEET,
    )
