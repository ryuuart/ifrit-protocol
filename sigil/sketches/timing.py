"""Timing is where a thing is on each frame, and so how fast it goes: a ball that is thrown and caught, and all the library has to say of when.

At the head every frame of one throw stands at once, as an animator lays drawings over one another on a light table. The gaps between
them are its speed. Under it, by turns: one move with many spacings, any of them on anything, what a clock can be made into, what
becomes of a move that is told to go elsewhere on the way, a spring by its period and its damping, what is left of a hit, a shake, a
way along a path, and every curve and wave there is. What is red is now. Click the head and the bell.

EDIT THESE FIRST, a word or a number each
  AWAY, RISE, FALL, KEPT, CUP: how the ball is thrown, how it leaves the ground, and what catches it, in timing.throw. JOURNEY: how a click sends it on.
  SPACINGS: the seven moves, by name, in timing.spacing. CURVES and SHOWN: what goes across the crossing, and what down.
  CLOCKS: a name and a function of the seconds for each strip of the walker, in timing.walk.
  FIRST, ON, BACK, TOLD, EASY: where a move is going, where it is sent, and when, and the spring among them, in timing.flights.
  RATIOS, PERIODS, SNAP: the grid of springs, and the panel, in timing.sprung.
  FADES, EVERY: how fast a hit is forgotten, and how often the bell is struck, in timing.hits.
  SEEDS, REACH, OFTEN: the shake, in timing.shake. CIRCUIT, LAP: the road and how long a lap is, in timing.circuit.
"""

from sigil import kit, sketch, use_time
from sigil.elements import box, canvas, rule, text

from timing import catalogue, circuit, flights, hits, shake, spacing, sprung, throw, walk

STYLESHEET = [
    kit.STYLESHEET,
    rule(".content", gap=30),
    rule(".code.under", font_size=10),
]


@sketch(size=(1440, 7050), capture_at=0.9, pixel_ratio=2)
def timing():
    time = use_time()
    sent, most = flights.flights(time)
    hung, curves, twice = hits.bell_and_curves()
    figures = lambda parts, **said: kit.comparison(*(kit.figure(shown, label=name, code=code, caption=says) for name, code, shown, says in parts), **said)
    easings, waves = catalogue.shelf(time)
    chased, behind = flights.chases(time)
    caption = lambda words: text(words, classes="caption")

    return kit.stage(
        *throw.stage(),
        kit.columns(
            kit.section("One move, many spacings", spacing.spacings(time), note="One ball, one way, one second."),
            kit.section("Spacing by duration", canvas(spacing.by_duration, height=480)), spans=(9, 3)),
        kit.section("Any curve on anything", spacing.crossing(time), note="A curve has no units. What it does past its ends is for whoever is told."),
        kit.section("What a clock can be made into", walk.strips(time), note="A walk of two steps, one second of it in 24 frames. A drawing that is held over is pale. Under each strip is what was read at 120 ticks a second."),
        kit.section("Told to go elsewhere on the way", figures([(name, code, shown, says) for name, code, says, shown in sent[:4]]), figures([(name, code, shown, says) for name, code, says, shown in sent[4:]]),
                    note=f"At 0.4 s, on the red line: four are sent on, and four are turned back. Grey is the move left alone. A grid of one track goes as a width does: {most:.3f} of the way apart at most.", code="speed in ways a second"),
        kit.columns(
            kit.section("A target that never stands still", chased, minor=True, note="It is another in every frame, as a pointer is. Black is 120 frames a second, dashed is 30."),
            kit.section("Half way through", kit.table([
                (name, *(f"{behind[rate, spring]:.2f}" for rate in (30, 120))) for name, spring in (("Spring, period 0.4 s", True), ("transition, 0.4 s ease-in-out", False))],
                heads=("where the target is at 0.50", "at 30", "at 120")),
                caption("A transition begins again at every new target, from rest. The oftener it is told, the less it moves. A spring goes on from its speed, and is much the same at any rate."), minor=True),
            spans=(8, 4)),
        kit.columns(
            kit.section("A spring by period and damping", box(canvas(sprung.springs_grid, position="absolute", inset=0), canvas(sprung.live_needles(time), position="absolute", inset=0), position="relative", height=494),
                        note="15 frames of a needle, and 3 s of its flight. From the stroke on it is within 1%.", code="spring(…, period=, damping_ratio=)"),
            kit.section("Sent to and fro", *sprung.panel(), kit.section("The same spring, heavier", canvas(sprung.by_mass, height=112), minor=True, code="mass=1, 4, 16"),
                        kit.section("The same spring, pushed", canvas(sprung.by_push, height=112), minor=True, code="velocity=…")),
            spans=(8, 4)),
        kit.columns(
            kit.section("After a hit", hung, caption("Click it. Every 1/12 of a second after a strike, as faint as what is left of it.")),
            kit.section("Four curves of an age", figures(curves), kit.section("Hit again at 0.18 s, 0.4 as hard", figures(twice), minor=True, note="Grey is the first alone."), note="Marked in time constants, τ = 0.5 s."),
            spans=(4, 8)),
        kit.columns(
            kit.section("A shake", shake.finder(time), caption("The head of this sheet, in a hand. Red is the frame ¼, ½ and ¾ s ago. Across, down and roll have a seed each, and each is asked at a moment of its own.")),
            kit.section("Seeds are not enough", figures(shake.walks(time)), note="A noise turns at the same moments whatever its seed. A dot is where it stands still."),
            spans=(4, 8)),
        kit.columns(
            kit.section("How often, and how rough", canvas(shake.rates, height=220), note="The figure is how far out it is on the whole. Octaves roughen a shake, and also calm it."),
            kit.section("A shake that dies", canvas(shake.blow, height=170), caption("The rails are what is left of a blow."), code="noise(t) * decay(t, 0.4)"),
            spans=(8, 4)),
        kit.section("Along a path", figures(circuit.laps(time)), note="One car at equal shares of its way. One number drives all five.", code="offset_path, offset_distance, offset_rotate"),
        kit.columns(
            kit.section("The corner", figures([("Square", '"… H262 V20"', circuit.corner(circuit.SHARP, time), "Two headings, and nothing between them."),
                                              ("Rounded", '"… A48 48 0 0 0 262 74 V20"', circuit.corner(circuit.ROUND, time), "Every heading between, one after another.")]), minor=True),
            kit.section("One place, two ways to it", figures([("Back", '"90%" to "10%"', circuit.two_ways("10%"), "A distance is a number: this one goes down."),
                                                              ("On", '"90%" to "110%"', circuit.two_ways("110%"), "The same place, over the line.")]), minor=True),
            spans=(6, 6)),
        kit.section("Every curve and wave", easings, kit.section("Of the seconds, two of them", waves, minor=True),
                    note="Of a share from 0 to 1, by name or by CSS. A family has three ends, and each curve a range of its own.", code="from sigil.motion import …"),
        title="Timing", subtitle="Where a thing is on every frame. The gaps are its speed.",
        footer="Who starts when, stagger and beat, is a sheet of its own: entrances. Not shown, for want of a word: a transition that keeps its speed, and one that is held on twos.",
        stylesheet=STYLESHEET)
