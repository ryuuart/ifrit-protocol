"""One outline read as a distance, then walked as a rail and closed as a band.

A place on a path is how far along it lies, and that one number answers
where it is, which way the path runs there and which way is aside. A star
stands large with its outline ruled in units, read at one distance, beside
its length and its ten corners. Under it is the way it heads, pulled
straight: a corner is where that jumps. The small stars are dealt places
evenly, asked for places past both ends, and cut at their corners into the
stretches near a turn and those between two.

The hexagons have their line moved sideways by a constant and by a wave,
the wave closed into a band as wide as it swings, and a band stood on
either side of the line or astride it, with what each measures. Nothing
moves.

EDIT THESE FIRST
  STATIONS — how many places the star is cut into.
  BOW — how far each side of the star is drawn in, as a share of the way to its centre.
  TURN — how far the outline has to turn at a point for that to be a corner.
  WINDOW — how far along the outline is near a corner.
  AT, ASIDE — the distance the large star is read at, and how far to the side.
  SWING, WAVES — how far the wave goes aside, and how often on its way round.
  RAIL — the constant distance aside, and the width of the last bands.
"""

from itertools import pairwise
from math import cos, degrees, remainder, sin, tau

from sigil import Path, arrange, kit, paths, shapes, sketch
from sigil.elements import box
from sigil.plot import dimension, dots, label, line, path, plot

STATIONS = 24
BOW = 0.13
TURN = "30deg"
WINDOW = 26
AT, ASIDE = 100, 24
SWING, WAVES = 11, 1000 / 54  # as many as there are of 54 units on a line of a thousand
RAIL = 15


# The star, read by distance.


def bowed_star():
    """A star whose sides bend in toward its centre, which draws the shallow corners in with them.

    `shapes.star` has a waist too, which draws a side in square to it rather than toward the centre.
    """
    points = shapes.star(5, inner_radius=0.46, radius=90).points()
    outline = Path()
    outline.move_to(*points[0])
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        outline.quadratic_curve_to((x0 + x1) / 2 * (1 - BOW), (y0 + y1) / 2 * (1 - BOW), x1, y1)
    outline.close()
    return outline


STAR = bowed_star()
LENGTH = STAR.length()

#: The place at one distance, and the one aside of it.
HERE = arrange.on_path(STAR, AT)
THERE = HERE.transform.apply(0, -ASIDE)

#: Its corners, the stretches near one, and what they leave out between two of them. A corner stands at the seam.
CORNERS = paths.corners(STAR, threshold_angle=TURN)
NEAR = paths.around_corners(STAR, WINDOW, threshold_angle=TURN)
BETWEEN = [(end, start) for (_, end), (start, _) in pairwise(NEAR)]


def headings():
    """Which way the star runs all along it, in degrees that go on past a full turn, and the jump at each corner."""
    heading, line, jumps = degrees(CORNERS[0].before), [], []
    for corner, following in zip(CORNERS, CORNERS[1:] + CORNERS[:1]):
        left = heading + degrees(corner.turn)
        jumps.append((corner.distance, heading, left))
        step = (following.distance - corner.distance) % LENGTH / 12
        inner = [STAR.point_at_length(corner.distance + step * each)[2] for each in range(1, 12)]
        for each, angle in enumerate([corner.after, *inner, following.before]):
            heading = left + remainder(degrees(angle) - left, 360)
            line.append((corner.distance + step * each, heading))
    return line, jumps


HEADINGS, JUMPS = headings()


# The hexagon, whose line is moved aside and closed into bands.

HEXAGON = shapes.regular_polygon(6, radius=80)


def wave(distance):
    return SWING * sin(tau * WAVES * distance / HEXAGON.length())


def band(across, side="both"):
    """The outer edge, the inner edge and the room between them, as wide as `across` says, on one side of the hexagon or astride."""
    out = {"outside": 1, "both": 0.5, "inside": 0}[side]
    width = across if callable(across) else lambda distance: across
    outer = paths.displace(HEXAGON, lambda distance: width(distance) * out)
    inner = paths.displace(HEXAGON, lambda distance: width(distance) * (out - 1))
    return outer, inner, paths.exclude(outer, inner)


BANDS = {side: band(RAIL, side) for side in ("both", "outside", "inside")}
WAVED = band(wave)


# The sheet.

INK, RED, GREY, FAINT, TINT = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "ash", "sky", "rose"))
STRONG = dict(font_size=12, font_weight=700, color=RED)
CELL, STAR_HIGH, HEXAGON_HIGH = 210, 274, 218
BESIDE = 11  # how far from the outline the dots of what is asked past its ends stand


def stroke(start, end, color=INK, width=1.0):
    return path(Path.line(*start, *end), stroke=color, stroke_width=width)


def kept(stretches, scale, color, width):
    """Some stretches of the star at a scale: the dashes that leave out the rest of it."""
    ends = [0, *(end for stretch in stretches for end in stretch), LENGTH]
    return path(STAR, stroke=color, stroke_width=width, stroke_dasharray=[0, *(scale * (end - start) for start, end in pairwise(ends))])


def numbered(number, x, y, **placed):
    """The number a corner is spoken of by."""
    return label(f"{number}", x, y, color=kit.PALETTE.background, background=INK, padding=(1, 5), font_weight=700, font_size=10, **placed)


def large(wide, high, scale, x, y):
    """The star in a field, its outline ruled, its corners numbered, and what one distance on it answers."""
    def ruled(distance, reach):
        """A place square to the outline at a distance along it, so far outside it on the page."""
        left, top, angle = STAR.point_at_length(distance)
        return left + reach / scale * sin(angle), top - reach / scale * cos(angle)

    def halved(corner):
        """A place inside the outline, on the line that halves a corner: further in where it is sharp."""
        half, reach = corner.before + corner.turn / 2, (58 if corner.turn > 0 else 24) / scale
        return corner.point[0] - reach * sin(half), corner.point[1] + reach * cos(half)

    def said(words, value, code, unit=None):
        return kit.section(words, kit.numeral(value, unit, minor=True), code=code, minor=True)

    ahead = [HERE.transform.apply(*(each / scale for each in place)) for place in ((44, -5), (52, 0), (44, 5))]
    seam = CORNERS[0].point
    return kit.well(
        plot(path(STAR, stroke_width=2.5),
             (stroke(ruled(tenth, 0), ruled(tenth, 6 if tenth % 50 else 13), width=0.75 if tenth % 50 else 1.5)
              for tenth in range(10, int(LENGTH), 10)),
             (label(f"{distance}", *ruled(distance, 26), font_size=12) for distance in range(50, int(LENGTH), 50) if distance != AT),
             (numbered(number, *halved(corner)) for number, corner in enumerate(CORNERS, 1)),
             # The place, the way the outline runs there and the way aside.
             stroke((HERE.x, HERE.y), THERE, RED, 3), stroke((HERE.x, HERE.y), ahead[1], RED, 3), line(ahead, stroke=RED, stroke_width=3),
             dots([(HERE.x, HERE.y, 6), (*THERE, 4)], radius=lambda place: place[2], fill=RED),
             label(f"{AT}", HERE.x, HERE.y, offset=(-16, -22), **STRONG),
             label(f"{degrees(HERE.angle):.1f}°", HERE.x, HERE.y, offset=(32, -14), **STRONG),
             path(Path.circle(*seam, 9 / scale), stroke=RED, stroke_width=3),
             label(f"0 and {LENGTH:.1f}", *seam, offset=(0, -22), **STRONG),
             view_box=(-x / scale, -y / scale, wide / scale, high / scale), position="absolute", inset=0),
        box("The outline sets off from the ringed seam and goes round clockwise. A number on ink is a corner. "
            "x and y are counted from the middle, to the right and down.",
            by_the_middle(width=270, high=146, scale=2.3),
            said("How far along", f"{AT}", f"AT = {AT}", f"units, {AT / LENGTH:.1%} of the way"),
            said("Where it is", f"{HERE.x:.1f}, {HERE.y:.1f}", "place.x, place.y"),
            said("Which way it runs", f"{degrees(HERE.angle):.1f}°", "place.angle"),
            said(f"{ASIDE} units aside", f"{THERE[0]:.1f}, {THERE[1]:.1f}", f"transform.apply(0, -{ASIDE})"),
            position="absolute", right=16, top=14, bottom=16, width=270, font_size=12, justify_content="space-between"),
        height=high, position="relative")


def by_the_middle(width, high, scale):
    """The place and the one aside of it, each as far from the middle of the star as it says, on the outline round them."""
    foot, reach = (HERE.x, 0), 5 / scale
    return plot(
        kept([(CORNERS[1].distance, CORNERS[4].distance)], scale, FAINT, 1.5),
        stroke((-reach, 0), (reach, 0), width=1.5), stroke((0, -reach), (0, reach), width=1.5),
        label("middle", 0, 0, offset=(-34, -18), text_align="left"),
        dimension(f"x {HERE.x:.1f}", (0, 0), foot, anchor="bottom", offset=6),
        dimension(f"y {HERE.y:.1f}".replace("-", "−"), foot, (HERE.x, HERE.y), anchor="left"),
        stroke((HERE.x, HERE.y), THERE, RED, 2), dots([(HERE.x, HERE.y, 4.5), (*THERE, 3)], radius=lambda place: place[2], fill=RED),
        label(f"{ASIDE}", THERE[0], (HERE.y + THERE[1]) / 2, offset=(14, 0), color=RED, font_weight=700),
        view_box=(-34 / scale, (24 - high) / scale, width / scale, high / scale), clip=True, height=high, font_size=11)


def measured():
    """What the outline comes to: its length, and its corners in a table with what they turn it by in all."""
    turned, once = degrees(sum(corner.turn for corner in CORNERS)), HEADINGS[-1][1] - JUMPS[0][1]
    return kit.section("Its length", kit.numeral(
        f"{LENGTH:.1f}", font_size=164, caption=f"units once round, in {len(STAR.subpaths())} contour, "
                                                f"{'closed' if STAR.is_closed() else 'open'}. The seam is ringed."),
        kit.table([(kit.tag(number), f"{corner.distance:.1f}", *(f"{round(each, 1) + 0.0}" for each in corner.point),
                    f"{degrees(corner.turn):+.1f}°") for number, corner in enumerate(CORNERS, 1)]
                  + [(name, None, None, None, f"{angle:+.1f}°") for name, angle in (
                      ("At the corners", turned), ("Along the sides", once - turned), ("Once round", once))],
                  heads=("Corner", "distance", "x", "y", "turn"), marked=len(CORNERS) + 2,
                  grid_template_columns="1.6fr 1fr 1fr 1fr 1fr"), code="star.length()", gap=16)


def heading(high):
    """Which way the star runs against the distance along it, over the stretches near a corner and between two."""
    def stretches(graphics, field):
        graphics.no_stroke()
        for color, parts in ((TINT, NEAR), (INK, BETWEEN)):
            graphics.fill(color)
            for start, end in parts:
                graphics.rect(field.x(start) + 1, field.bottom - 6, field.x(end) - field.x(start) - 2, 6)

    return kit.chart(HEADINGS, stretches, (stroke((distance, start), (distance, end), RED, 4) for distance, start, end in JUMPS), (
        numbered(number, distance, end, offset=(0 if distance else 8, -14 if end > start else 14))
        for number, (distance, start, end) in enumerate(JUMPS, 1)), x=(0, LENGTH), y=(-120, 410), height=high, y_margin=62,
                     x_ticks={**{distance: f"{distance}" for distance in range(0, 600, 50)}, LENGTH: f"{LENGTH:.1f}"},
                     y_ticks={0: "0° right", 90: "90° down", 180: "180° left", 270: "270° up", 360: "360° right"})


def figured(figure, *layers, high, middle, scale=1.0):
    """A field of the lower rows, its layers round a figure that stands in the middle of them."""
    view_box = (-CELL / 2 / scale, -middle / scale, CELL / scale, high / scale)
    return kit.well(plot(*layers, label(figure, 0, 2, font_size=26, font_weight=500, letter_spacing=-0.5), view_box=view_box),
                    height=high, place="stretch")


def small_star(figure, *layers, under, past=0.0):
    """A star with something on it, and under it the same on its outline pulled straight.

    `under` is a function of two others that answers layers: where a share of the way round stands on the line,
    and how far over it a number of units is. `past` is how much further than its ends is shown.
    """
    def at(share, over=0.0):
        return -86.7 + 173.4 * (share + past) / (1 + 2 * past), 129.5 - over

    return figured(figure, path(STAR, stroke_width=1), *layers, stroke(at(0), at(1), FAINT), (
        label(words, *at(share), offset=(0, 9), text_align=align, font_size=10, color=GREY)
        for words, share, align in (("0", 0, "left"), (f"{LENGTH:.1f}", 1, "right"))), under(at),
        high=STAR_HIGH, middle=116, scale=1.05)


def stations():
    """A tick across the outline at every station, longer on the inside."""
    places = arrange.along(STAR, STATIONS)
    return small_star(f"{STATIONS}", (stroke(place.transform.apply(0, -4), place.transform.apply(0, 13), RED, 1.8) for place in places),
                      dots([(place.x, place.y) for place in places], radius=2, fill=INK),
                      under=lambda at: [stroke(at(step / STATIONS), at(step / STATIONS, 9), RED, 2) for step in range(STATIONS)])


def past_the_ends(answer, landed, side):
    """Twelve distances from before the start to past the end, and where each is, in red where it lay past an end.

    `answer` is the place at a distance, and `landed` the share of the way round that a share of it comes to.
    The dots stand inside the outline, `side` 1, or outside it, -1.
    """
    asked = [(share, RED if not 0 <= share <= 1 else INK) for share in (-0.2 + 1.4 * step / 11 for step in range(12))]
    chain = [(*answer(LENGTH * share).transform.apply(0, side * BESIDE), color) for share, color in asked]
    red_last = sorted(chain, key=lambda place: place[2] == RED)
    return small_star(f"{sum(color == RED for _, color in asked)}", line(chain, stroke=GREY, stroke_width=0.8),
                      dots(red_last, radius=3.8, fill=lambda place: place[2]), past=0.2, under=lambda at: [
                          layer for share, color in asked for layer in (
                              stroke(at(share, 19), at(landed(share)), color),
                              dots([at(share, 19), at(landed(share))], radius=2, fill=color))])


def tangents():
    """At each corner the way the outline comes, in ink, and the way it leaves, in red."""
    return small_star(f"{len(CORNERS)}", (
        stroke((x, y), (x + reach * cos(angle), y + reach * sin(angle)), color, 3)
        for (x, y), _, _, _, before, after in CORNERS for angle, reach, color in ((before, -20, INK), (after, 20, RED))),
        dots([corner.point for corner in CORNERS], radius=3.4, fill=kit.PALETTE.cell, stroke=INK, stroke_width=1.2),
        under=lambda at: [stroke(at(corner.distance / LENGTH), at(corner.distance / LENGTH, 9), RED, 2) for corner in CORNERS])


def cut(stretches, color):
    """Some stretches of the star, drawn heavy over the whole of it drawn thin."""
    return small_star(f"{sum(end - start for start, end in stretches) / LENGTH:.0%}", kept(stretches, 1.05, color, 4),
                      under=lambda at: [stroke(at(start / LENGTH, 3.5), at(end / LENGTH, 3.5), color, 7) for start, end in stretches])


def on_hexagon(figure, *layers):
    return figured(figure, *layers, high=HEXAGON_HIGH, middle=HEXAGON_HIGH / 2)


def rail(figure, across):
    return on_hexagon(figure, path(HEXAGON, stroke_width=1), path(paths.displace(HEXAGON, across), stroke=RED, stroke_width=2.6))


def filled(figure, band):
    return on_hexagon(figure, path(band[2], fill=TINT, stroke=RED, stroke_width=1.6), path(HEXAGON, stroke_width=1.4))


def cell(label, code, caption, shown):
    return kit.figure(shown, label=label, code=code, caption=caption)


@sketch(size=(1440, 2022), capture_at=0.05, tags=("Geometry/Paths",))
class ContourPoses:
    def setup(self):
        return kit.stage(
            kit.columns(
                kit.section("The star by the distance along it", large(900, 560, 2.9, 292, 296),
                            note=f"A small tick is 10 units. In red, the seam, and what is asked at {AT}.",
                            code=f"place = arrange.on_path(star, {AT})"),
                measured(), spans=(8, 4)),
            kit.section("The way it heads, pulled straight", heading(230),
                        note=f"Round the star once is a full turn. A corner is where the heading jumps by more than "
                             f"{TURN.replace('deg', '°')}. At the foot, tinted is within {WINDOW} units of one, black is between two.",
                        code=f'threshold_angle="{TURN}"'),
            kit.columns(
                kit.section("Dealt evenly, and past the ends", kit.comparison(
                    cell("Stations", f"arrange.along(star, {STATIONS})", f"{STATIONS} equal steps, ticks square to it.",
                         stations()),
                    cell("Held at the ends", "star.point_at_length(distance)", "Each red dot is two, held at an end.",
                         past_the_ends(lambda distance: arrange.Placement(*STAR.point_at_length(distance)),
                                       lambda share: min(1, max(0, share)), 1)),
                    cell("Going round again", "arrange.on_path(star, distance)", "The same, carried on over the seam.",
                         past_the_ends(lambda distance: arrange.on_path(STAR, distance), lambda share: share % 1, -1)),
                ), note=f"The last two from −0.2 to 1.2 times the length, dotted {BESIDE} units aside."),
                kit.section("Cut at its corners", kit.comparison(
                    cell("Found", "corners(star)", "Come to in black, and left in red.", tangents()),
                    cell("Near one", f"around_corners(star, {WINDOW})", f"The outline within {WINDOW} units of a turn.",
                         cut(NEAR, RED)),
                    cell("Between two", "pairwise(near)", "What the windows leave of it.", cut(BETWEEN, INK)),
                ), note="What is near a corner and what is between two come to the whole length.")),
            kit.columns(
                kit.section("A line moved aside", kit.comparison(
                    cell("By a constant", f"displace(hexagon, {RAIL})", "Outside a corner it goes round in an arc.",
                         rail(f"{RAIL}", RAIL)),
                    cell("By a wave", "displace(hexagon, wave)", f"Up to {SWING} units out, and as far in.",
                         rail(f"±{SWING}", wave)),
                    cell("A wave as a width", "band(wave)", "It pinches shut where the wave is 0.",
                         filled(f"0–{SWING}", WAVED)),
                ), note="Black is the hexagon, red the line one rule walks."),
                kit.section("A band on one side", kit.comparison(
                    cell("Astride", f'band({RAIL}, "both")', "Half of the width on each side.",
                         filled(f"{RAIL / 2:g} + {RAIL / 2:g}", BANDS["both"])),
                    cell("Outside", f'band({RAIL}, "outside")', "The hexagon is the inner edge.", filled(f"{RAIL} out", BANDS["outside"])),
                    cell("Inside", f'band({RAIL}, "inside")', "The hexagon is the outer edge.", filled(f"{RAIL} in", BANDS["inside"])),
                ), note=f"{RAIL} units wide in each.")),
            kit.columns(
                kit.section("How far aside, by the distance along the hexagon", kit.chart(
                    {"constant": lambda distance: RAIL, "wave": wave}, x=(0, HEXAGON.length()), y=(-SWING, RAIL), marked="wave",
                    x_ticks=range(0, 481, 80), y_ticks=(-SWING, 0, RAIL), height=108), minor=True),
                kit.section("What each band measures", kit.table(
                    [*((name, f"{outer.length():.1f}", f"{inner.length():.1f}", f"{room.area():,.1f}")
                       for name, (outer, inner, room) in zip(("Astride", "Outside", "Inside"), BANDS.values())),
                     ("A wave as a width, whose edges cross", None, None, f"{WAVED[2].area():,.1f}")],
                    heads=("In units", "outer edge", "inner edge", "area"),
                    grid_template_columns="2fr 1fr 1fr 1fr"), minor=True)),
            title="Read a path by distance",
            subtitle="How far along an outline a place lies is one number. It says where the place is, which way the line "
                     "runs there and which way is aside.",
            footer="A rail is the same walk with a distance aside, and a band is the room between two rails.",
            stylesheet=kit.STYLESHEET,
        )
