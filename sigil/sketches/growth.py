"""Five rules by which things grow, and what each makes when a number of it is turned and when a word of it is broken.

A seed head is an angle, a plant a word that is rewritten, a packing cells that stop where they touch, a hide two substances that
spread and react, a shell a lip that is turned and made larger. At the head all but the packing stand on one table and grow by the
clock, a season of twenty seconds. Under it each has a section: what the rule makes, what other numbers make of it, and last a
figure marked Broken. The sixth is of curves that a rule draws and that nothing grows. Every count and share on the sheet is
taken from what is drawn beside it.

EDIT THESE FIRST
  SEASON and GROWS, in growth/drawing.py — how long a season is, and how much of it is growth.
  ANGLES and FRACTIONS, in growth/angle.py — the turns that seeds are dealt by.
  GRAMMARS and ANGLES, in growth/word.py — the rules a word is rewritten by, and the angles each is read at.
  WALLS, in growth/packed.py — any path that circles may grow in.
  SITES, LIPS, HIDE and SPOTTED, in growth/spread.py — the feed and the kill of each pattern.
  WIDENS and CLIMBS, in growth/shell.py — the two numbers of the shells in the cabinet.
"""

from sigil import kit, sketch, use_time

from growth import angle, drawn, packed, shell, spread, stage, word
from growth.drawing import STYLESHEET
from growth.spread import Growing


@sketch(size=(1440, 9360), capture_at=17, pixel_ratio=1.75, fps=30)
def growth():
    time, growing = use_time(), Growing()
    return kit.stage(
        stage.plate(time, growing), *stage.counts(time),
        kit.section("One angle, a thousand times", *angle.section(), index=1, code="turn = 137.508° · n, away = √n",
                    note="A seed is dealt a fixed turn on from the last. A tenth of a degree more or less is seen."),
        kit.section("A word that is rewritten", *word.section(), index=2, code="word.translate(rules)",
                    note="Every letter that has a rule is replaced, all in one instant, and a turtle reads what comes of it."),
        kit.section("Cells that press", *packed.section(), index=3, code="grow until it touches",
                    note="A circle is born where there is room and grows until it meets another or the wall. The wall is any path."),
        kit.section("Two substances that spread", *spread.section(growing), shell.six_cones(), index=4, code="feed, kill",
                    note="One is fed in, the other eats it and dies away. All that is told from place to place is how much of both there is."),
        kit.section("A lip that is turned and made larger", *shell.section(), index=5, code="size = widens ** turns",
                    note="A shell grows at its edge alone, always by the same, and so it keeps its shape."),
        kit.section("Drawn, not grown", *drawn.section(), index=6, code="sigil.shapes",
                    note="Curves by rules as short as these, which no thing grows by. Nothing in them is remembered: where the pen is hangs on the time alone."),
        title="Growth",
        subtitle="Five rules, and what each makes when its number is turned and when a word of it is broken.",
        footer="After the rules of Vogel, Lindenmayer, Murray, Pearson, Meinhardt and Raup, on the subject of D'Arcy Thompson. They are models: they make the form and do not prove the cause. "
               "Not shown: what sets the angle, which is the push of each bud upon the next, and cells that divide.",
        stylesheet=STYLESHEET)
