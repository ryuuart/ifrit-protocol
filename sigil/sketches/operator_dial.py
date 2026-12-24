"""One dial of numerals, each placed by the hour it states, and what is built on those same places.

An operator is a function here. One that arranges answers where each hour
stands, and one that adds takes those places and answers elements. The
first row stands nine numerals, written out of order with three hours
missing, by the order they were written in, by their hour, and by their
hour again, turned along the ring and nudged. The second row stands all
twelve and builds on where they are: a callout beside two of them, which
hangs inward where it would leave the dial, a band inside the dial's edge,
and a hull round the chosen ones, behind everything. Nothing moves here.

EDIT THESE FIRST
  WRITTEN — the hours of the first row, in the order they are written.
  CHOSEN — the hours the hull encloses, three or more.
  CALLOUTS — the hours that have a callout.
  NUDGE — how far a nudged numeral strays, in units.
  SEED — which way each one strays.
"""

from sigil import kit, motion, paths, shapes, sketch
from sigil.arrange import on_ring, ring
from sigil.color import with_alpha
from sigil.elements import Stroke, box, rule, text

WRITTEN = (12, 3, 9, 6, 1, 11, 2, 8, 5)
TWELVE = range(1, 13)
CHOSEN = (1, 2, 3, 4)
CALLOUTS = (3, 9)
NUDGE = 10
SEED = 3168126

DIAL = 252
RING = (DIAL / 2, DIAL / 2, 0.78 * DIAL / 2)  # the middle of the dial, and how far from it the numerals stand
MARGIN = 18  # from a chosen hour to the hull's edge
REACH = 14  # from an hour to its callout
CALLOUT = (84, 22)

PALETTE = kit.PALETTE
EDGE = Stroke(PALETTE.rule, 1)
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="SF Pro Text, system-ui"),
    rule(".stage", padding=(33, 40, 22)),
    rule(".header.ruled", gap=8, margin_bottom=11),
    rule(".title", letter_spacing=-0.4),
    rule(".content", gap=26),
    rule(".section", gap=11),
    rule(".comparison", gap=18),
    rule(".figure", gap=7),
    rule(".dial", width=DIAL, height=DIAL, border_radius=DIAL / 2, position="relative", font_size=11, stroke=EDGE),
    rule(".banded", border_radius=DIAL / 2, stroke=Stroke(PALETTE.rule, 6, align="inside")),
    rule(".numeral", position="absolute", translate_x="-50%", translate_y="-50%"),
    rule(".callout", position="absolute", width=CALLOUT[0], height=CALLOUT[1], justify_content="center",
         background=PALETTE.cell, stroke=EDGE, border_radius=4),
    rule(".hull", position="absolute", inset=0, background=with_alpha(PALETTE.figure, 0.18)),
]


# What arranges: hours in, and the place of each out.


def by_index(hours):
    return dict(zip(hours, ring(*RING, len(hours), offset_rotate=0)))


def by_lane(hours, offset_rotate=0):
    """Each hour in its own twelfth of the ring, twelve at the top, upright or turned along the ring by "auto"."""
    return {hour: on_ring(*RING, f"{hour * 30 - 90}deg", offset_rotate=offset_rotate) for hour in hours}


def nudged(places):
    def strayed(index, axis):
        return motion.random((index, axis), -NUDGE, NUDGE, seed=SEED)

    return {hour: place._replace(x=place.x + strayed(index, 0), y=place.y + strayed(index, 1))
            for index, (hour, place) in enumerate(places.items())}


# What adds: places in, and elements out.


def stamped(places):
    return [text(str(hour), classes="numeral", left=x, top=y, rotate=angle) for hour, (x, y, angle) in places.items()]


def pinned(places):
    """A label to the right of its hour, or to the left where the dial has no room for it on the right."""
    width, height = CALLOUT
    for hour in CALLOUTS:
        x, y, _ = places[hour]
        left = x + REACH if x + REACH + width <= DIAL else x - REACH - width
        # A translation keeps the fraction of a unit that layout rounds away.
        yield box(f"{hour} o'clock", classes="callout", left=0, translate_x=left, top=y - height / 2)


def hulled(places):
    """The chosen hours enclosed: points of a ring, joined in the order they go round it, are their own hull."""
    joined = shapes.polygon(places[hour][:2] for hour in sorted(CHOSEN))
    return box(classes="hull", border_shape=lambda width, height: paths.offset(joined, MARGIN, linejoin="round"))


def dial(places, *operators):
    return box(*(operator(places) for operator in operators), classes="dial")


def banded(shown):
    return box(shown, classes="banded")


def cell(label, code, shown, caption):
    return kit.figure(kit.well(shown, height=300, place="center"), label=label, code=code, caption=caption)


@sketch(size=(1100, 1070), capture_at=0.05)
class OperatorDial:
    def setup(self):
        twelve = by_lane(TWELVE)
        return kit.stage(
            kit.section("01  PLACED BY THE FACT", kit.comparison(
                cell("BY INDEX", "by_index(WRITTEN)",
                     dial(by_index(WRITTEN), stamped),
                     "Each numeral stands where it was written: twelve first, then three, then nine."),
                cell("BY THE LANE", "by_lane(WRITTEN)",
                     dial(by_lane(WRITTEN), stamped),
                     "Each numeral stands at its own hour, and the missing hours leave gaps."),
                cell("FACING, THEN NUDGED", 'nudged(by_lane(WRITTEN, "auto"))',
                     dial(nudged(by_lane(WRITTEN, "auto")), stamped),
                     "The ring turns each numeral along its radius; the jitter after it moves what the ring placed."),
            ), note="Nine numerals, written out of order, three hours missing"),
            kit.section("02  WHAT THE OPERATORS ADD", kit.comparison(
                cell("STAMPED AND PINNED", "dial(twelve, stamped, pinned)",
                     dial(twelve, stamped, pinned),
                     "A numeral on every point; the callouts hang to the right, and three o'clock, which would leave "
                     "the dial, takes its fallback."),
                cell("BANDED AND HULLED", "banded(dial(twelve, hulled, stamped))",
                     banded(dial(twelve, hulled, stamped)),
                     f"A band inside the dial's own edge, applied by the box around the dial; a hull, grown {MARGIN} "
                     "px, round the four chosen hours."),
                cell("ALL FOUR", "banded(dial(twelve, hulled, stamped, pinned))",
                     banded(dial(twelve, hulled, stamped, pinned)),
                     "Placed, stamped, pinned and hulled by the dial's list; banded by the box around it."),
            ), note="Twelve points · stamped and pinned · banded and hulled · all four"),
            title="Read off the children",
            subtitle="Every child states its hour. Only the operator list changes from cell to cell.",
            footer="An arranging operator places before layout; an adding one builds beside the children from the "
                   "places it is given.",
            ruled=True, stylesheet=STYLESHEET,
        )
