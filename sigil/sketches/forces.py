"""One wind over a harbour: a sheet, a spray, a rope and a flock are points with a place and a speed, and differ in what pushes and what ties them.

At the top all of them stand in one air. A gust comes in from the sea and is at
the wall, then at the washing, then over the roofs, and each thing shows it in its
own way and at its own delay; the cut face of the quay keeps the last eight
seconds of it. Come over the picture and what is near the hand is drawn to it,
and pushed away while it is held down. While nobody is there a script does it.

Below, one question each: what every force does to every body, what a wind is,
what the three weights of a flock make, how far a cloth gives, what a fountain
is, what is carried and what is pushed, what the step does and what a ground
that is not cleared keeps. In the box of balls a pull throws one more.

The harbour, the box, the fountain, the carried balls, a flock and the grounds
go on as they are looked at. The rest is run once, as the sheet is made, which
takes it half a minute or more to open. How late each thing is behind the wind
is read off a longer run, kept in forces/delays.json.

EDIT THESE FIRST
  BREEZE, GUSTS, PACE    forces/air.py: how hard it blows, how many gusts to a metre, and how fast they go by (then run forces/delays.py again)
  SHEETS                 forces/washing.py: what hangs on the line, by how many pegs and how large
  EVERY, RATE, JETS      forces/sea.py: the seconds from wave to wave, the drops a second, and how many fingers it breaks into
  SCRIPT                 forces/harbour.py: when and where the hand of nobody pushes
  ADDED, BODIES          forces/crossing.py: the forces and the bodies that are crossed
  BESIDE, ALIGNMENTS     forces/flocks.py: the balances of a flock
  COLUMNS, ITERATIONS    forces/cloths.py: the weaves, and how often a step goes over them
"""

from sigil import kit, sketch
from sigil.elements import Element, rule

from forces.ball import bounce
from forces.cloths import cloths
from forces.crossing import crossing
from forces.flocks import flocks
from forces.fountain import fountains
from forces.grounds import drift, grounds
from forces.harbour import Stage, readings
from forces.steps import steps
from forces.winds import winds


@sketch(size=(1440, 8370), capture_at=7.8, fps=30)
def forces() -> Element:
    harbour = Stage()
    return kit.stage(
        harbour.element,
        readings(harbour),
        kit.section("One force more, any body", crossing(), bounce(), index=1,
                    note="A column has all the forces of the one before it and one more, in red. The call is the same in every row: body.step(delta, *forces)."),
        kit.section("What a wind is", *winds(), index=2,
                    note="The same nine things let go in four winds, for five seconds, with a dot at every second, and under each how fast they go. The red line is there where there is one speed that they come to."),
        kit.section("A flock is three weights", *flocks(), index=3,
                    note="A hundred and ten birds from the same places, eight seconds on. The page goes round, and the flock is told so by hand, since no force sees over its edge."),
        kit.section("A cloth is threads", *cloths(), index=4, note="A cell that covers less than it was woven at has turned away from the eye, and is as dark as it has turned. The light comes from the left."),
        kit.section("A fountain is ages", *fountains(), index=5, note="What stands there is not a thing but how long ago each drop was born. The pairs differ in one word."),
        kit.section("Carried, or pushed", drift(), index=6, note="Twenty-four balls that a noise places, and a ring for each that a force draws after it."),
        kit.section("What the step does", *steps(), index=7, note="A body is moved on by whole steps of one length, a 120th of a second until it is told, and what is left over waits."),
        kit.section("A ground that is kept", grounds(), index=8, note="Six birds, drawn once, over five grounds."),
        title="One wind",
        subtitle="A sheet, a spray, a rope and a flock are points with a place and a speed. What pushes them, what ties them, and what does each of them show of one wind?",
        footer="A model; lengths on the quay are read at 80 units to a metre, and over the roofs at 9. Not shown: a sheet that is blown harder face on than edge on, a wet one that is heavier than a dry one, and a rope that holds to rough stone, "
               "since a force is not told whose points it pushes, every point weighs the same, and a floor has no roughness.",
        stylesheet=[kit.STYLESHEET, rule(".title", font_size=72)],
    )
