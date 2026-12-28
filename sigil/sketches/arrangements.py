"""A plan of one theatre, worked out by calls that answer places, and what each of those calls can be told.

At the top is the plan. Its rows are struck from one centre, its boxes stand on
an ellipse, its balcony follows a curve, and every chair is turned to one point
of the stage. Everybody goes along the row to the nearer gangway and on to the
nearest door, and each way is drawn as wide as those who come by it need. A
ticket is looked up by its name, and its own way is drawn over all of them.

Below, one question each: what a run of places can be told, whether a thing
stands by its order or by its number, what is built on places that are there,
the ways a line runs from one box to another, how wide a way must be with a
door shut, a drawing that reads what the cards in it state, checks that wait
for each other, a thing off its place, a thing moved after layout, and one plan
in two sets of colours.

The house is invented. What the sheet says of it is read from the model in
``arrangements/house.py``, which draws nothing.

EDIT THESE FIRST
    PITCH, AISLE, DESK      arrangements/house.py: how far apart the rows are, how wide the gangways, and how much the sound desk takes
    LEAST, FURTHEST         arrangements/house.py: what is asked of a way out
    TICKETS                 arrangements/plan.py: the tickets that are looked up, two seconds each
    CROSSING                arrangements/runs.py: the calls of the first part, each with the word that is marked
    SETTINGS                arrangements/ways.py: the settings of a way, four values each
    CREW                    arrangements/called.py: who calls whom, and with how many cues
    WEB                     arrangements/needs.py: the checks, when each is due and what it needs

Point at a chair of the plan for its ticket. A click on a check that may begin does it.
"""

from sigil import kit, sketch, use_time
from sigil.elements import Element, row

from arrangements import arriving, built, called, dark, house, loose, runs, shut, ways
# workaround: these are called by their own names. A save goes on with what such a component was given; one that is reached
# through its module is given everything anew by each edit of its file.
from arrangements.facts import frames, strips
from arrangements.needs import web
from arrangements.plan import head
from arrangements.sheet import STYLESHEET


@sketch(size=(1440, 10920), pixel_ratio=1.5, capture_at=5)
def arrangements() -> Element:
    time = use_time()
    return kit.stage(
        head(time),
        kit.section("One word each", runs.crossing(), runs.ovals(), runs.extents(), runs.one_place(time), index=1,
                    note="Four calls that deal a run of places, and what each can be told. A chair is a place and the way it faces; the first of a run is red."),
        kit.section("By its name, not its turn", *strips(time), frames(time), index=2,
                    note="A list says who there is, and in some order. Whether a thing stands by the one or by the other is decided by the call."),
        kit.section("What is built on places", *built.section(), index=3, note="Each of these takes places that are there already, and does not know what dealt them."),
        kit.section("From a box to a door", kit.columns(ways.together(), ways.lengths(), spans=(8, 4)), *ways.crossing(), index=4,
                    note="Two rectangles and every way to run a line between them, over one another and then each by its one setting. Beside a cell, its length, and that over the straight line between its two ends."),
        kit.section("As wide as it carries", shut.plans(), kit.columns(shut.table(), shut.seatway(), spans=(8, 4)), index=5,
                    note=f"Everybody goes along the row to the nearer gangway, and on to the nearest door that is open. A way, and the door at its end, needs 5 mm for each and {house.LEAST} m at the least."),
        kit.section("Who calls whom", *called.wells(time), index=6, note="A card states who it calls. The drawing under it asks each card, and layout where it stands."),
        kit.section("Before the house may open", web(time), index=7, note="A check begins when all it needs is done. The arrow leads to the one that waits."),
        kit.section("Off its place", *loose.section_figures(), index=8, note="Places that are dealt are values, so whatever is done to a value can be done to a place."),
        kit.section("Arriving", arriving.section(time), index=9, note="Row F comes in. The dashed squares are where its chairs stand once all have come."),
        kit.section("By day and in the dark", row(dark.plan("By day", "as it is sold", dark.DAY), dark.plan("In the dark", "only the ways and the doors are lit", dark.NIGHT), gap=20), index=10,
                    note="One function of its colours, and one drawing that reads them as variables. The prices are those of part 3."),
        title="Seats, aisles and ways out",
        subtitle="A plan of one house, worked out by calls that answer places. Red is the seat, or the setting, being spoken of.",
        footer=f"The house is invented, and no authority has looked at it. What is asked of it was chosen for it: 5 mm of a way out for each person and never less than {house.LEAST} m, {house.FURTHEST:.0f} m at most from a chair to a door, "
               "22 seats at most in a row between two gangways that leaves 0.4 m or more to walk in, and 12 cm for a line of sight over the head in front.",
        stylesheet=STYLESHEET,
    )
