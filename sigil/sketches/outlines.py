"""Things that are die-cut, and what of each stays as it is when it is made larger: a stamp, a ticket, a tag, a balloon, a gilt frame.

A label is drawn once and cut in every size. What a tool makes keeps its size: a pin, a tube, a rule bent to a corner. What gives is the
straight rule between them. Where a tool comes again and again the count jumps, and the room from one to the next takes up the few
hundredths that a whole count leaves over. So an outline is a function of a width and a height, in which a tool is a number and the room between is
what is left. Beside it stand the other ways to make a thing larger, and where each of them is right: a path that is stretched, one that is
held to its proportions, and a picture that is cut into nine.

All lengths are millimetres unless they are said to be units. Ink is what keeps, red what gives or goes wrong.

EDIT THESE FIRST, a number each
  GAUGE, EYELET, STUB: of the sheet at the head, how many teeth a stamp has in 20 mm, how wide the hole of a tag is, and how much of a
  ticket is torn off.
  LOOP: the seconds of a round, after which the sheet is as it was.
  In outlines/sizes.py, THINGS: each thing, and the four sizes it is asked for; WIDER, LOWER: the one box that all of them are put in.
  In outlines/stage.py, the numbers given to `swung`: how wide a column of the sheet is, how far that goes to and fro, and how late.
  In outlines/graded.py, `steps`: how many outlines there are between two.
"""

from outlines import beside, corners, die, graded, picture, sizes, small, stage, stock, tail, teeth
from outlines.look import STYLESHEET
from sigil import kit, sketch

GAUGE, EYELET, STUB = 14, 4.8, 16
LOOP = 16


@sketch(size=(1440, 11584), capture_at=4, pixel_ratio=1.40625)      # a still is one texture, and no side of one is over 16,384 pixels
def outlines():
    sheet = stage.Sheet(LOOP, GAUGE, EYELET, STUB)
    return kit.stage(
        sheet.element, stage.account(sheet),
        kit.section("The tools", kit.columns(die.scene(600, LOOP), die.tools(), spans=(8, 4)), index=1,
                    note="Steel keeps. To make the same things larger the straight rule, in red, is cut longer, and a stamp has more pins and a ticket more teeth."),
        kit.section("Four sizes", sizes.four_sizes(), index=2,
                    note="A hairline is the size it was drawn at. Under each, how much of its line is as it was there. "
                         f"Beside a stamp, the card between two pins, {sizes.NEARER / 3.4:.0f} times as large."),
        kit.section("Any thing, any way", sizes.crossed(), index=3,
                    note=f"All of them in a box {sizes.WIDER} times as wide and {sizes.LOWER} times as high. A pale ground is a way that serves the thing."),
        kit.section("Whole teeth", teeth.strips(GAUGE), teeth.pitch(GAUGE, LOOP), teeth.others(), index=4,
                    note="The pin keeps, the count jumps, and the pitch takes up the few hundredths that are over."),
        kit.section("A tail that points", kit.columns(tail.round_one(), tail.followed(LOOP), spans=(7, 5)), tail.hard(), index=5,
                    note="A balloon has a box, and its tip has a place of its own."),
        kit.section("A picture cut into nine", kit.columns(picture.source(), picture.edges(), spans=(4, 8)), *picture.pixels(), picture.light(), picture.ways(),
                    picture.lowered(LOOP), index=6, note="Three numbers: where it is cut, how large it is drawn, and how many of its pixels make a unit."),
        kit.section("Corners", corners.six(), corners.mixed(), corners.moved(LOOP), index=7, note="Six words, which are places on one number."),
        kit.section("A line beside a line", beside.ways(), index=8,
                    note=f"A plate of {beside.WIDE} × {beside.HIGH} units with corners of {beside.RADIUS}, and round it a line that is to be {beside.OUT} away."),
        kit.section("Between two sizes", graded.tags(), kit.comparison(graded.bordered(), graded.by_a_third(), graded.unanswered()),
                    kit.comparison(graded.sunset(), graded.underprint()), graded.strung(), index=9,
                    note="Shipping tags are sold in eight sizes. One that has a rule needs only its two ends."),
        kit.section("Too small", small.shrinking(), index=10, note=f"Boxes of 40 to 6 mm, at one scale. In red, what is off by more than one part in {small.OFF} from what was asked for."),
        kit.section("In stock", stock.shelf(), index=11, note=f"The outlines of sigil.shapes over their calls, at {stock.LARGE} units and at {stock.SMALL}. The last twelve are drawn as lines, and seven of those are open, so they have no inside."),
        title="What keeps its size",
        subtitle="A label is drawn once and cut in every size. Ink is what stays as it is, red is what gives.",
        footer="The gauge of a stamp, the sizes of the tags and the measures of rule and board are the trade's. The country, the hotel and the railway are nobody's. "
               "Done by hand here, since the library has no word for it: the nine parts of a picture, an outline between two others, a count that comes out whole along a line, "
               "a rule bent to a line. Not shown: words that are set to the inside of an outline.",
        stylesheet=STYLESHEET,
    )
