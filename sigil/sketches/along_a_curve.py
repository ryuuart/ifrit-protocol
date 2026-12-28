"""Along a curve: a model coaster, all of it set along one line, and what it takes to say which way is up on it.

A line in space says where a thing is and which way it goes. A rail, a tie, a car or a banner that is set along it has to stand some way up as
well, and that is not the line's to say: it can be carried along, held upright, or leaned to what pushes whoever rides. The one line of the model is
gone through by all three, then what is set along it is taken a part at a time: how far a bend is leaned, even distances against even steps, any
section along any curve, things dealt along one, the line as it is seen, and where each of these gives.

EDIT THESE FIRST: CLOCK, here, is how many seconds after the train has left the station the sketch begins. In the modules beside this file,
``layout.ELEMENTS`` is the ride, a row for each part of it with how its bank is settled, and ``layout.HILL`` how long the hill is. ``ride.CHAIN``,
``ride.RUBBING`` and ``ride.BRAKES`` are what the speed comes of, and ``ride.EASE`` over how many metres the track is rolled. ``hero.SAID`` is on the
banner, ``sections.CURVES`` and ``sections.SECTIONS`` are crossed, and ``gives.RADII`` and ``gives.STEEPEST`` are what is tried until it gives.
"""

from math import degrees

from sigil import kit, sketch, use_time
from sigil.elements import box, rule
from sigil.signals import computed

from along_a_curve import bank, dealt, even, gives, hero, sections, seen, up
from along_a_curve.ride import BRAKES, CHAIN, RUBBING, distance_at, most_to_a_side

CLOCK = 13.08                           # seconds from the station: the train is over the top of the lift and falls
SHOWN = 5.0                             # when the still is taken, with the train at the foot of the first turn

STYLESHEET = [kit.STYLESHEET, rule(".title", font_size=72)]


@sketch(size=(1440, 8790), pixel_ratio=1.8, capture_at=SHOWN, tags=("Worlds",))
def along_a_curve():
    time = use_time()
    distance = computed(lambda: distance_at(time() + CLOCK))

    laying = dealt.laying(time)
    return kit.stage(
        kit.figure(hero.picture(time, distance, SHOWN),
                   caption=f"The line is where the hearts of the riders go. Two rails, a spine, the ties, the chain, the brakes, five cars and the banner are all placed from it. On the board it is printed as seen from above, with a figure every 10 m where there is room. The model is at 1:{hero.MODEL}, beside a pencil of 175 mm."),
        kit.columns(
            kit.numeral(f"{up.in_the_round():.1f}", "g", caption=f"is what would push a rider to the side in the helix, were the track kept upright there. Leaned as it is, no more than {most_to_a_side():.1f} g does, in any car, anywhere."),
            kit.section("The train", hero.cars(distance), minor=True, code="car(position=at.position, rotation=at.rotation)"),
            kit.section("Its speed is what its height gives", kit.figure(hero.pace(distance), caption=f"Fallen is how far the five cars are, on the mean, below where the chain let them go, and run how far they have gone since, in metres. {BRAKES:g} m of brakes bring them home at {CHAIN:g} m/s."), minor=True,
                        code=f"v² = {CHAIN:g}² + 2g (fallen − {RUBBING:g} · run)"), spans=(4, 4, 4)),
        kit.section("Which way is up", up.pictures(), index=1, note="One line, one board, one camera. At each place the line says ahead, in black. Which way is up, in red, is a choice, and right, in grey, follows from the two."),
        kit.columns(
            kit.section("How far each is rolled past the carried one, all the way round", up.chart(), minor=True, note="The ticks stand as the track does, seen along the line. The red bands are where the line is on end: there Upright goes half round, twice."),
            kit.section("What it does to the middle car", up.measured(), kit.section("The push to a side, in g", up.pushed(), minor=True), minor=True), spans=(9, 3)),
        kit.section("How far a bend is leaned", bank.places(), index=2, note="Black is what holds a rider up, grey what turns him with the line, and red the two together. The track is set square to the red. For the middle car, seen along the line."),
        kit.section("One bend at four speeds", bank.speeds(), minor=True, note=f"A bend of {bank.RADIUS:g} m. The faster it is taken, the nearer it is to a wall."),
        kit.section("Rolled about what", bank.rolls(), minor=True, note="The same roll, on a straight."),
        kit.section("Even distances, even steps", even.ties_and_cloth(), index=3, note="One line through twelve points. A step is a share of the way from a point to the next."),
        kit.section("A train is coupled", even.trains(), minor=True),
        kit.section("Any section along any curve", sections.crossing(), index=4, note="Each cell is one call. The section is cut in red, square to the line that comes out of it, and to one who looks along the line the letter is never the wrong way round. A band has two faces, and is read in a mirror from behind."),
        kit.section("Dealt along it", dealt.deals(), index=5, note="In red is the first."),
        kit.columns(
            kit.section("Each rolled further than the last", kit.figure(dealt.gates(time), code="group(group(gate, rotation=(index * roll, 0, 0)), position=place.position, rotation=place.rotation)"), minor=True,
                        note=f"{dealt.GATES} gates, each turned {degrees(dealt.ROLL):.0f}° more in its own frame."),
            kit.section("A part of it, that grows", laying, minor=True, note="Spine, rails and ties, each to its own end.", code="curves.tube(line, radius, end=laid())"), spans=(6, 6)),
        kit.section("As it is seen", kit.columns(
            kit.figure(seen.riding(distance), label="From the front car", code="camera(eye, further, up=place.up)", caption="Live. The horizon is ruled in white, and the dial says how far it is turned over. The hoop on the nose of the car and the track before it hold still: it is the table that turns."),
            box(kit.figure(seen.overlaid(), label="The line drawn over its picture", code="curves.project(line, eye, width, height)",
                           caption="The eye stands inside the circuit. The line is drawn over whatever stands before it, too."),
                kit.figure(kit.well(seen.watched, height=248), label="Where the line is parted", caption=f"The board from above. A picture shows what lies before the eye, in red. The line goes behind it twice, round the first turn and in the loop, and is seen in {len(seen.PIECES)} pieces."),
                display="flex", flex_direction="column", gap=18), spans=(6, 6)), index=6),
        kit.section("From the same seat, at four places", seen.stops(), minor=True),
        kit.section("Where it gives", gives.bends(), index=7, note=f"A pipe {2 * gives.PIPE:g} m wide, which reaches {gives.PIPE:g} m to the inside. Where a bend is tighter than that, there is no room left there."),
        kit.section("Upright, on a line that stands on end", gives.on_end(), minor=True, note="Half a loop, tipped to the side. The nearer it comes to the vertical, the more at once it is wrung. In red are the middle four fifths of the turn."),
        kit.section("Round a closed line", gives.closing(), minor=True),
        kit.columns(kit.section("How tightly a circle bends that is given by a few points", gives.tightness()[0], minor=True, note="Its heading never jumps, but its bend has a corner at every point, and so has all that is worked out from it."),
                    kit.section("The more points, the rounder", gives.tightness()[1], minor=True), spans=(8, 4)),
        title="Along a curve",
        subtitle="Rails, ties, a train and a banner are set along one line. Where they are is the line's. Which way is up is settled anew on every stretch.",
        footer="Not shown: a section of any form but a round one along a line whose up is given place by place, a line that is hidden where a body stands before it, and other words on the back of a band.",
        stylesheet=STYLESHEET,
    )
