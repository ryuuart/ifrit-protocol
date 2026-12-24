"""One dial of numerals, each placed by the hour it states, and what is built on those same places.

The first row stands nine numerals, written out of order with three hours
missing, by the order they were written in, by their hour, and by their
hour again, turned along the ring and nudged. The second row stands all
twelve and builds on where they are: a callout beside two of them, which
hangs inward where it would leave the dial, a band inside the dial's edge,
and a hull round the chosen ones, behind everything. Nothing moves here.

EDIT THESE FIRST
  WRITTEN — the hours of the first row, in the order they are written.
  CHOSEN — the hours the hull encloses.
  CALLOUTS — the hours that have a callout.
  NUDGE — how far a nudged numeral strays, in units.
"""

from sigil import kit, motion, paths, shapes, sketch
from sigil.arrange import on_ring, ring
from sigil.elements import Stroke, Tree, box, rule, text

WRITTEN = (12, 3, 9, 6, 1, 11, 2, 8, 5)
CHOSEN = (1, 2, 3, 4)
CALLOUTS = (3, 9)
NUDGE = 10

DIAL = 252
RING = (DIAL / 2, DIAL / 2, 0.78 * DIAL / 2)  # the middle of the dial, and how far from it the numerals stand
MARGIN = 18  # from a chosen hour to the hull's edge
REACH = 14  # from an hour to its callout
CALLOUT = (84, 22)

PALETTE = kit.PALETTE
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(".content", gap=26),
    rule(".comparison", gap=18),
    rule(".dial", width=DIAL, height=DIAL, border_radius=DIAL / 2, position="relative", font_size=11),
    rule(".numeral", position="absolute", translate_x="-50%", translate_y="-50%"),
    rule(".callout", position="absolute", width=CALLOUT[0], height=CALLOUT[1], padding=(2, 6),
         justify_content="center", background=PALETTE.cell, border=(1, "solid", PALETTE.rule), border_radius=4),
    rule(".hull", position="absolute", inset=0, background=PALETTE.figure + "2e"),
]


def at_hour(hour, offset_rotate=0):
    """The place of an hour on the ring, twelve at the top, upright or turned along the ring by "auto"."""
    return on_ring(*RING, f"{hour * 30 - 90}deg", offset_rotate=offset_rotate)


def numeral(hour, place):
    return text(str(hour), classes="numeral", left=place.x, top=place.y, rotate=place.angle)


def nudged(index, place):
    return place._replace(x=place.x + motion.random(index, -NUDGE, NUDGE, seed="across"),
                          y=place.y + motion.random(index, -NUDGE, NUDGE, seed="down"))


def callout(hour):
    """A label to the right of its hour, or to the left where the dial has no room for it on the right."""
    x, y, _ = at_hour(hour)
    width, height = CALLOUT
    left = x + REACH if x + REACH + width <= DIAL else x - REACH - width
    return box(f"{hour} o'clock", classes="callout", left=left, top=y - height / 2)


def around_chosen(width, height):
    """The chosen hours joined in the order of the clock, which on a ring is their hull, and grown by the margin."""
    joined = shapes.polygon(at_hour(hour)[:2] for hour in sorted(CHOSEN))
    return paths.offset(joined, MARGIN, join="round")


def dial(*content, banded=False):
    edge = Stroke(PALETTE.rule, 1)
    band = Stroke(PALETTE.rule, 6, alignment="inside")
    return box(*content, classes="dial", stroke=[band, edge] if banded else edge)


def cell(label, code, shown, caption):
    return kit.figure(kit.well(shown, height=300, place="center"), label=label, code=code, caption=caption)


def sheet():
    numerals = [numeral(hour, at_hour(hour)) for hour in range(1, 13)]
    callouts = [callout(hour) for hour in CALLOUTS]
    hull = box(classes="hull", border_shape=around_chosen)
    return kit.stage(
        kit.section("01  PLACED BY THE HOUR", kit.comparison(
            cell("BY INDEX", "ring(*RING, len(WRITTEN), offset_rotate=0)",
                 dial(map(numeral, WRITTEN, ring(*RING, len(WRITTEN), offset_rotate=0))),
                 "Each numeral stands where it was written: twelve first, then three, then nine."),
            cell("BY THE HOUR", "at_hour(hour)",
                 dial(numeral(hour, at_hour(hour)) for hour in WRITTEN),
                 "Each numeral stands at its own hour, and the missing hours leave gaps."),
            cell("FACING, THEN NUDGED", 'nudged(index, at_hour(hour, "auto"))',
                 dial(numeral(hour, nudged(index, at_hour(hour, "auto"))) for index, hour in enumerate(WRITTEN)),
                 "The ring turns each numeral along its radius; the nudge after it moves what the ring placed."),
        ), note="Nine numerals, written out of order, three hours missing"),
        kit.section("02  WHAT IS BUILT ON THE PLACES", kit.comparison(
            cell("NUMERALS AND CALLOUTS", "dial(numerals, callouts)", dial(numerals, callouts),
                 "A numeral at every hour; the callouts hang to the right, and three o'clock, which would leave the "
                 "dial, hangs inward."),
            cell("BANDED AND HULLED", "dial(hull, numerals, banded=True)", dial(hull, numerals, banded=True),
                 f"A band inside the dial's own edge; a hull, grown {MARGIN} px, round the four chosen hours."),
            cell("ALL FOUR", "dial(hull, numerals, callouts, banded=True)",
                 dial(hull, numerals, callouts, banded=True),
                 "The hull behind, the numerals over it, the callouts over both, and the band along the edge."),
        ), note="Twelve hours · numerals and callouts · banded and hulled · all four"),
        title="Read off the children",
        subtitle="Every child states its hour. Only what is done with the hour changes from cell to cell.",
        footer="A place is a value: what stands at an hour, beside it or round it is worked out from the same one.",
        ruled=True,
    )


@sketch(size=(1100, 1070), capture_at=0.05)
class OperatorDial:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.tree.render(sheet())

    def draw(self):
        return self.tree
