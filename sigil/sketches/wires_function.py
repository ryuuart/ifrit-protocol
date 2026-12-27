"""A patched synthesiser: panels that are held out, turned, taken away and swapped while every cord stays in its hole.

What holds a cord is a jack, a named place on a panel that goes with whatever is done to that panel. `use_bounds` says how
much of the page a thing takes, which is another matter as soon as the thing is turned, so each jack is two small marks on
its panel, and where those are is what the cords ask. A cord has a length and hangs by it, and what lies on top was patched
last.

The patch is truly computed: a voltage that falls, turned over, makes a clock run faster as it falls, and as it is it makes
each strike softer, and that is a ball that comes to rest. Drag a panel, or a plug by its end, and the volts are worked out
again; point at a cord and the others stand back.

EDIT THESE FIRST
  PATCH: the cords, each from a jack to a jack, the first at the bottom of the pile.
  LENGTHS: the cords there are, in millimetres. Each is the shortest that reaches with an eighth to spare.
  LOOKS: the colour of a cord, by what it carries.
  HELD_OUT: which panel is out of its rails, how far across and down, how many degrees round and how much nearer.
  ELSEWHERE: the jack whose cord is moved about while nobody touches anything, and where its other plug is in each round.
  CURVE: the knob of the fall, "logarithmic", "linear" or "exponential". One of them is a ball.
  The panels are the list MODULES in `wires_function/modules.py`, and what they do is OUTPUTS in `wires_function/patch.py`.
"""

import numpy as np

from sigil import kit, sketch
from sigil.elements import box
from sigil.signals import computed
from wires_function import anywhere, fastening, hanging, reading
from wires_function.case import WAY, Case
from wires_function.cords import Look

PATCH = [
    (("Hand", "gate"), ("Fall", "trigger")),
    (("Hand", "gate 2"), ("Clock", "reset")),
    (("Fall", "out"), ("Copy", "in")),
    (("Copy", "1"), ("Turn over", "A")),
    (("Copy", "3"), ("Scope", "1")),
    (("Clock", "pulse 2"), ("Walk", "trigger")),
    (("Noise", "white"), ("Walk", "in")),
    (("Walk", "out"), ("Turn over", "B")),
    (("Turn over", "B out"), ("Filter", "1V/oct")),
    (("Copy", "2"), ("Level", "A level")),
    (("Noise", "white 2"), ("Level", "B")),
    (("Strike", "out 2"), ("Level", "B level")),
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
LENGTHS = [60, 100, 160, 200, 250, 300, 400, 500]
LOOKS = {
    "gate": Look("#c9a23c", "#6d5417", "#f3dfa2"),
    "slow": Look("#efece4", "#8f8a7d", "#ffffff"),
    "pitch": Look("#5b7f95", "#2d4654", "#a9c6d5"),
    "sound": Look("#211f1c", "#000000", "#77726a"),
}
SAYS = {"gate": "a gate, open or shut", "slow": "a voltage that moves", "pitch": "a pitch, an octave to a volt", "sound": "sound"}
HELD_OUT = {"Filter": (-30, 112, 9, 1.05)}
ELSEWHERE = ("Clock", "1V/oct"), [("Turn over", "A out"), ("Turn over", "A out"), None, ("Copy", "4"), ("Noise", "slow")]
CURVE = "logarithmic"


@sketch(size=(1240, 5640), capture_at=2.68)
def wires():
    case = Case(PATCH, LENGTHS, HELD_OUT, LOOKS, ELSEWHERE, CURVE)
    crossings = reading.counted(case)
    patch = tuple(PATCH)

    @computed
    def shares() -> np.ndarray:
        return np.array([share for _, share in reading.ratios(case.struck()[0])] or [0])

    diagram, straightened = reading.diagram(case, 250)
    first = [LOOKS[name] for name in ("gate", "pitch", "slow")]
    return kit.stage(
        case.element,
        kit.columns(
            kit.numeral(computed(lambda: f"{np.median(shares()):.2f}"), caption=computed(
                lambda: f"of the time of the bounce before. {'So it is all the way down' if np.ptp(shares()[:12]) < 0.02 else 'It is another each time'}, "
                        "counted from the clock's own pulses.")),
            kit.table([
                ("strikes that are heard", computed(lambda: f"{len(case.struck()[0])}")),
                ("the first two, apart", computed(lambda: f"{1000 * np.diff(case.struck()[0])[0]:.0f} ms")),
                ("the last two, apart", computed(lambda: f"{1000 * np.diff(case.struck()[0])[-1]:.0f} ms")),
                ("jacks in use", computed(lambda: f"{sum(end is not None for cord in case.patched() for end in cord)} of {len(case.ports)}")),
                ("times one cord lies on another", computed(lambda: f"{crossings()}")),
            ]),
            reading.key(case, SAYS),
            spans=(4, 3, 5),
        ),
        kit.section("Where a thing can be taken hold of", fastening.held(), index=1,
                    note="The number is how far the end of the wire is from the socket. Bounds say how much of the page a thing takes, and no more."),
        kit.section("Four kinds of wire, three ways to say its ends", fastening.kinds(), index=2,
                    note="A side is a side of the page. A port has a way of its own to face. The number is how long the wire is."),
        kit.section("A cord has a length", kit.columns(
            box(kit.well(hanging.family(LOOKS["pitch"]), height=300, padding=0, place="stretch"), hanging.two_lengths(), gap=12),
            kit.figure(hanging.one_curve(), label="How deep it hangs, as a share of its length",
                       caption="Two level ends, and how far they are apart. Long or short, every cord is on this line; the dots are the six at the left."),
            kit.figure(kit.well(hanging.settling(LOOKS["pitch"]), height=300, padding=0, place="stretch"), label="One end carried, and let hang",
                       caption="Every fifteenth of a second, until it is still."),
            spans=(6, 3, 3),
        ), index=3, note="A wire is as long as it needs to be. A cord of 300 mm is 300 mm: nearer it hangs, farther it is taut, and then a plug comes out."),
        kit.section("A tangle, and three ways to read it", kit.columns(
            kit.figure(kit.well(reading.tangle(case), height=308, padding=0, place="stretch"), label="As it lies",
                       caption=computed(lambda: f"{crossings()} crossings. The colour says what is carried.")),
            kit.figure(kit.well(reading.tangle(case, lambda cord: cord[1] in WAY), height=308, padding=0, place="stretch"), label="One strike, followed",
                       caption="Six cords, from the clock to where it is heard."),
            box(kit.figure(kit.well(reading.pile((0, 1, 2), first), height=138, padding=0, place="stretch"), label="Patched ochre, blue, white"),
                kit.figure(kit.well(reading.pile((2, 1, 0), first), height=138, padding=0, place="stretch"), label="Patched white, blue, ochre",
                           caption="The last lies on all the others, the whole way. It is a pile and no weave."), gap=12),
            spans=(4, 4, 4),
        ), kit.figure(diagram, label="By what feeds what", caption=computed(
            lambda: f"The same list, {straightened()} crossings. Two halves of a panel that know nothing of each other are two boxes, each with what it gives over one round.")),
            index=4, note="By colour, by following one, or drawn anew."),
        kit.section("What every jack carries", kit.columns(reading.traces(case), reading.by_curve(patch), spans=(8, 4)), index=5,
                    note="One voltage that falls does it all. Turned over, it makes the strikes come faster; as it is, it makes them softer."),
        kit.section("One plug, elsewhere", kit.comparison(
            reading.elsewhere(case, ("Turn over", "A out"), ELSEWHERE[0], patch, "A ball", "The clock runs faster as the voltage falls."),
            reading.elsewhere(case, None, ELSEWHERE[0], patch, "Steps, going away", "Pulled out, the clock keeps its pace, and only the loudness falls."),
            reading.elsewhere(case, ("Copy", "4"), ELSEWHERE[0], patch, "A card in the spokes", "Not turned over, it slows as a wheel does that is braked."),
            reading.elsewhere(case, ("Noise", "slow"), ELSEWHERE[0], patch, "Corn in a pan", "A voltage that wanders, and so does the clock."),
        ), index=6, note="The whole patch, computed again with one end of one cord in another jack. Below: the wave, and its pitches up to 1000 hertz."),
        kit.section("Wherever both are", kit.comparison(
            kit.figure(anywhere.changing_places(LOOKS), label="Two change places", caption="They go there, and the cords go with them."),
            kit.figure(anywhere.taken_out(LOOKS), label="One is taken out", caption="Its cord hangs by the end that is still in."),
            kit.figure(anywhere.under_a_lid(LOOKS), label="One goes under a lid", caption="The lid lies over cord and panel alike."),
            kit.figure(anywhere.from_itself(LOOKS), label="Both are on one", caption="What the filter gives is its own pitch."),
            kit.figure(anywhere.in_a_holder(LOOKS), label="One is in a holder", caption="That is turned, leaned and smaller, and it is turned back in it."),
            kit.figure(anywhere.on_a_body(LOOKS), label="One is on a body in a room", caption="From the flat page to a jack on a panel in space."),
            columns=3,
        ), index=7, note="A cord asks where its two jacks are, and never how they came there."),
        title="A patch, and what holds it",
        subtitle="A synthesiser patched to be a ball that comes to rest. Its filter is out of the case, and every cord is still in its hole.",
        footer="Drag a panel or a plug. A strike runs along its cords slowed for the eye; in copper it takes some nanoseconds. "
               "Not shown: a cord that goes in front of one panel and behind the next. It is drawn at one depth.",
        stylesheet=kit.STYLESHEET,
    )
