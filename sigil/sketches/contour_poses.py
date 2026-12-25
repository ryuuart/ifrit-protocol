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
  TURN — how sharp a turn counts as a corner.
  WINDOW — how far a corner's window reaches along the outline.
  AT, ASIDE — the distance the large star is read at, and how far to the side.
  SWING, WAVES — how far the wave goes aside, and how often on its way round.
  RAIL — the constant distance aside, and the width of the last bands.
"""

from math import cos, degrees, radians, remainder, sin, tau

from sigil import Path, arrange, kit, paths, shapes, sketch
from sigil.elements import box, canvas, text
from sigil.plot import label

STATIONS = 24
BOW = 0.13
TURN = radians(30)
WINDOW = 26
AT, ASIDE = 100, 24
SWING, WAVES = 11, 1000 / 54  # as many as there are of 54 units on a line of a thousand
RAIL = 15

INK, RED, GREY, FAINT, TINT = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "ash", "sky", "rose"))
HEXAGON = shapes.regular_polygon(6, radius=80)

# A hair along a path. At a corner the path is headed two ways, and a hair to one side of it only one.
HAIR = 1e-4


def outlined(graphics, color, width):
    graphics.no_fill()
    graphics.stroke(color)
    graphics.stroke_width(width)


def filled(graphics, color):
    graphics.no_stroke()
    graphics.fill(color)


# The star, read by distance.


def bowed_star():
    """A star whose sides bend in toward its centre, which draws the shallow corners in with them.

    `shapes.star` has a waist too, which draws a side in square to it rather than toward the centre.
    """
    points = shapes.star(5, inner_radius=0.46, radius=90).points()
    path = Path()
    path.move_to(*points[0])
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        path.quadratic_curve_to((x0 + x1) / 2 * (1 - BOW), (y0 + y1) / 2 * (1 - BOW), x1, y1)
    path.close()
    return path


STAR = bowed_star()
LENGTH = STAR.length()


def corners(path):
    """Where a closed path turns by more than `TURN`: how far along, how much, and the place come to and left.

    A turn to the right is above nought. A stroke's `corners` keeps to the corners of an outline too, but it
    answers neither where they are nor what lies between them, and what it takes for a corner is not to be said.
    """
    walked, whole = Path(), path.length()
    draws = {"M": walked.move_to, "L": walked.line_to, "Q": walked.quadratic_curve_to,
             "C": walked.bezier_curve_to, "Z": walked.close}
    for command, numbers in path.segments():
        draws[command](*numbers)
        if (distance := walked.length()) > whole - HAIR:
            break  # at the start again
        before, after = arrange.on_path(path, distance - HAIR), arrange.on_path(path, distance + HAIR)
        turn = remainder(after.angle - before.angle, tau)
        if abs(turn) > TURN:
            yield max(0.0, distance), turn, before, after


CORNERS = list(corners(STAR))


def near(corners, reach):
    """The stretches that reach so far either side of each corner, one over the seam parted by a hair there."""
    for distance, *_ in corners:
        start, end = distance - reach, distance + reach
        if start < 0:
            yield start + LENGTH, LENGTH - HAIR
            start = HAIR
        yield start, end


def between(corners, reach):
    """What `near` leaves out, from each corner to the next and from the last round to the first."""
    distances = [distance for distance, *_ in corners]
    return [(start + reach, end - reach) for start, end in zip(distances, distances[1:] + [distances[0] + LENGTH])
            if end - start > 2 * reach]


NEAR, BETWEEN = list(near(CORNERS, WINDOW)), between(CORNERS, WINDOW)


# It stands large, ruled in units, and is read at one distance.


def large(wide, high, scale, x, y):
    """The star in a field, its outline ruled, its corners numbered, and what one distance on it answers."""
    here = arrange.on_path(STAR, AT)
    aside = here.transform.apply(0, -ASIDE)

    def draw(graphics):
        graphics.translate(x, y)

        def ruled(distance, reach):
            """A tick square to the outline, on its outside, so long on the page."""
            left, top, angle = STAR.point_at_length(distance)
            left, top = scale * left, scale * top
            graphics.line(left, top, left + reach * sin(angle), top - reach * cos(angle))

        with graphics.state():
            graphics.scale(scale)
            outlined(graphics, INK, 2.5 / scale)
            graphics.path(STAR)
        for tenth in range(1, int(LENGTH / 10) + 1):
            outlined(graphics, INK, 1.5 if tenth % 5 == 0 else 0.75)
            ruled(tenth * 10, 13 if tenth % 5 == 0 else 6)

        # The place, the way the outline runs there and the way aside.
        with graphics.state():
            graphics.translate(scale * here.x, scale * here.y)
            graphics.rotate(here.angle)
            outlined(graphics, RED, 3)
            graphics.line(0, 0, 0, -scale * ASIDE)
            graphics.line(0, 0, 52, 0)
            graphics.polygon([(44, -5), (52, 0), (44, 5)], closed=False)
            filled(graphics, RED)
            graphics.circle(0, 0, 6)
            graphics.circle(0, -scale * ASIDE, 4)

        # The seam, ringed.
        outlined(graphics, RED, 3)
        graphics.circle(*(scale * each for each in STAR.point_at_length(0)[:2]), 9)

        filled(graphics, INK)
        graphics.text_style(kit.SANS, 12)
        graphics.text_align("center", "middle")
        for distance in range(50, int(LENGTH), 50):
            left, top, angle = STAR.point_at_length(distance)
            if distance != AT:
                graphics.text(f"{distance}", scale * left + 27 * sin(angle), scale * top - 25 * cos(angle))
        graphics.fill(RED)
        graphics.text_style(kit.SANS, 12, font_weight=700)
        graphics.text(f"{AT}", scale * here.x - 16, scale * here.y - 22)
        graphics.text(f"{degrees(here.angle):.1f}°", scale * here.x + 32, scale * here.y - 14)
        graphics.text(f"0 and {LENGTH:.1f}", 0, scale * STAR.point_at_length(0)[1] - 22)

    def numbered(number, corner):
        _, turn, before, after = corner
        # Inside the outline, on the line that halves the corner: further in where it is sharp.
        half, reach = before.angle + turn / 2, 58 if turn > 0 else 24
        left, top = scale * after.x - reach * sin(half), scale * after.y + reach * cos(half)
        return centred(number, left + x, top + y)

    def said(words, value, code, unit=None):
        return kit.section(words, kit.numeral(value, unit, minor=True), code=code, minor=True)

    return kit.well(
        draw, (numbered(number, corner) for number, corner in enumerate(CORNERS, 1)),
        box("The outline sets off from the ringed seam and goes round clockwise. A number on ink is a corner. "
            "x and y are counted from the middle, to the right and down.",
            by_the_middle(here, aside, width=270, high=146, scale=2.3),
            said("How far along", f"{AT}", f"AT = {AT}", f"units, {AT / LENGTH:.1%} of the way"),
            said("Where it is", f"{here.x:.1f}, {here.y:.1f}", "place.x, place.y"),
            said("Which way it runs", f"{degrees(here.angle):.1f}°", "place.angle"),
            said(f"{ASIDE} units aside", f"{aside[0]:.1f}, {aside[1]:.1f}", f"transform.apply(0, -{ASIDE})"),
            position="absolute", right=16, top=14, bottom=16, width=270, font_size=12, justify_content="space-between"),
        height=high, position="relative")


def by_the_middle(here, aside, width, high, scale):
    """The place and the one aside of it, each as far from the middle of the star as it says, on the outline round them."""
    across, down = 34, high - 24

    def at(x, y):
        return across + scale * x, down + scale * y

    def draw(graphics):
        graphics.translate(across, down)
        # Of the outline only the side the place is on, from the corner before it.
        with graphics.layer(clip=Path.rect(scale * CORNERS[1][3].x, -down, width, high)), graphics.state():
            graphics.scale(scale)
            outlined(graphics, FAINT, 1.5 / scale)
            graphics.path(STAR)
        outlined(graphics, INK, 1.5)
        graphics.line(-5, 0, 5, 0)
        graphics.line(0, -5, 0, 5)
        outlined(graphics, RED, 2)
        graphics.line(scale * here.x, scale * here.y, scale * aside[0], scale * aside[1])
        filled(graphics, RED)
        graphics.circle(scale * here.x, scale * here.y, 4.5)
        graphics.circle(scale * aside[0], scale * aside[1], 3)

    level = 6 / scale  # the lines stand clear of the marks they measure from
    return box(
        canvas(draw, position="absolute", inset=0),
        kit.dimension(f"x {here.x:.1f}", start=at(0, level), end=at(here.x, level), flex_direction="column-reverse"),
        kit.dimension(f"y {here.y:.1f}", start=at(here.x, here.y + level), end=at(here.x, 0), flex_direction="row-reverse"),
        text(f"{ASIDE}", position="absolute", left=at(aside[0], 0)[0] + 8, top=at(0, (here.y + aside[1]) / 2)[1] - 8, font_size=11,
             font_weight=700, color=RED),
        text("middle", position="absolute", left=0, top=down - 24, font_size=11), position="relative", height=high)


def centred(number, x, y):
    """The number a corner is spoken of by, over a place of a picture."""
    return box(kit.tag(number), position="absolute", left=x - 20, top=y - 9, width=40, height=18, align_items="center")


def measured():
    """What the outline comes to: its length, and its corners in a table with what they turn it by in all."""
    turned, once = degrees(sum(turn for _, turn, *_ in CORNERS)), HEADINGS[-1][1] - HEADINGS[0][1]
    return kit.section("Its length", kit.numeral(
        f"{LENGTH:.1f}", font_size=164, caption=f"units once round, in {len(STAR.subpaths())} contour, "
                                                f"{'closed' if STAR.is_closed() else 'open'}. The seam is ringed."),
        kit.table([(kit.tag(number), f"{distance:.1f}", f"{round(place.x, 1) + 0.0}", f"{place.y:.1f}", f"{degrees(turn):+.1f}°")
                   for number, (distance, turn, _, place) in enumerate(CORNERS, 1)]
                  + [(name, None, None, None, f"{angle:+.1f}°") for name, angle in (
                      ("At the corners", turned), ("Along the sides", once - turned), ("Once round", once))],
                  heads=("Corner", "distance", "x", "y", "turn"), marked=len(CORNERS) + 2,
                  grid_template_columns="1.6fr 1fr 1fr 1fr 1fr"), code="star.length()", gap=16)


# The way it heads, pulled straight.


def headings():
    """Which way the star runs all along it, in degrees that go on past a full turn, and the jump at each corner."""
    distances = [distance for distance, *_ in CORNERS] + [LENGTH]
    before = degrees(CORNERS[0][2].angle)
    line, jumps = [(0, before)], []
    for start, end in zip(distances, distances[1:]):
        for step in range(13):
            distance = min(max(start + HAIR, start + (end - start) * step / 12), end - HAIR)
            angle = degrees(STAR.point_at_length(distance)[2])
            angle = before + remainder(angle - before, 360)
            if step == 0:
                jumps.append((start, before, angle))
            line.append((distance, angle))
            before = angle
    return line, jumps


HEADINGS, JUMPS = headings()


def heading(high):
    """Which way the star runs against the distance along it, over the stretches near a corner and between two."""
    def marked(graphics, field):
        for color, stretches in ((TINT, NEAR), (INK, BETWEEN)):
            filled(graphics, color)
            for start, end in stretches:
                graphics.rect(field.x(start) + 1, field.bottom - 6, field.x(end) - field.x(start) - 2, 6)
        for distance, low, top in JUMPS:
            outlined(graphics, RED, 4)
            graphics.line(field.x(distance), field.y(low), field.x(distance), field.y(top))

    return kit.chart(HEADINGS, marked, *(
        label(f"{number}", distance, end, offset=(0 if distance else 8, -14 if end > start else 14), color=kit.PALETTE.background,
              background=INK, padding=(1, 5), font_weight=700)
        for number, (distance, start, end) in enumerate(JUMPS, 1)), x=(0, LENGTH), y=(-120, 410), height=high, y_margin=62,
                     x_ticks={**{distance: f"{distance}" for distance in range(0, 600, 50)}, LENGTH: f"{LENGTH:.1f}"},
                     y_ticks={0: "0° right", 90: "90° down", 180: "180° left", 270: "270° up", 360: "360° right"})


# The small stars.

CELL, STAR_HIGH, HEXAGON_HIGH = 210, 274, 218
BESIDE = 11  # how far from the outline the dots of what is asked past its ends stand


def small_star(draw, lane, figure):
    """A star with something on it over a figure, and the same on its outline pulled straight."""
    def drawn(graphics):
        with graphics.state():
            graphics.translate(CELL / 2, 116)
            graphics.scale(1.05)
            outlined(graphics, INK, 1)
            graphics.path(STAR)
            draw(graphics)
        filled(graphics, INK)
        graphics.text_style(kit.SANS, 26, font_weight=500, letter_spacing=-0.5)
        graphics.text_align("center", "middle")
        graphics.text(figure, CELL / 2, 118)
        graphics.translate(14, STAR_HIGH - 22)
        lane(graphics, CELL - 28)
    return kit.well(drawn, height=STAR_HIGH)


def ruler(graphics, start, end):
    """The outline pulled straight, with its two ends."""
    filled(graphics, FAINT)
    graphics.rect(start, 0, end - start, 1)
    filled(graphics, GREY)
    graphics.text_style(kit.SANS, 10)
    for words, place, align in (("0", start, "left"), (f"{LENGTH:.1f}", end, "right")):
        graphics.text_align(align)
        graphics.text(words, place, 13)


def stations():
    """A tick across the outline at every station, longer on the inside."""
    places = arrange.along(STAR, STATIONS)

    def draw(graphics):
        for place in places:
            with graphics.state():
                graphics.apply(place.transform)
                outlined(graphics, RED, 1.8)
                graphics.line(0, -4, 0, 13)
                filled(graphics, INK)
                graphics.circle(0, 0, 2)

    def lane(graphics, width):
        ruler(graphics, 0, width)
        filled(graphics, RED)
        for step in range(STATIONS):
            graphics.rect(round(step / STATIONS * width), -9, 2, 9)

    return small_star(draw, lane, f"{STATIONS}")


def past_the_ends(answer, landed, side):
    """Twelve distances from before the start to past the end, and where each is, in red where it lay past an end.

    `answer` is the place at a distance, and `landed` the share of the way round that a share of it comes to.
    The dots stand inside the outline, `side` 1, or outside it, -1.
    """
    shares = [-0.2 + 1.4 * step / 11 for step in range(12)]
    outside = [not 0 <= share <= 1 for share in shares]
    chain = [answer(LENGTH * share - HAIR).transform.apply(0, side * BESIDE) for share in shares]

    def draw(graphics):
        outlined(graphics, GREY, 0.8)
        graphics.polygon(chain, closed=False)
        for past, place in sorted(zip(outside, chain)):
            filled(graphics, RED if past else INK)
            graphics.circle(*place, 3.8)

    def lane(graphics, width):
        def placed(share):
            return width * (share + 0.2) / 1.4

        ruler(graphics, placed(0), placed(1))
        for past, share in zip(outside, shares):
            asked, answered = placed(share), placed(landed(share))
            outlined(graphics, RED if past else INK, 1)
            graphics.line(asked, -20, answered, 0)
            filled(graphics, RED if past else INK)
            graphics.circle(asked, -20, 2)
            graphics.circle(answered, 0, 2)

    return small_star(draw, lane, f"{sum(outside)}")


def tangents():
    """At each corner the way the outline comes, in ink, and the way it leaves, in red."""
    def draw(graphics):
        for _, _, before, after in CORNERS:
            for place, color, ahead in ((before, INK, -20), (after, RED, 20)):
                outlined(graphics, color, 3)
                graphics.line(place.x, place.y, *place.transform.apply(ahead, 0))
            outlined(graphics, INK, 1.2)
            graphics.fill(kit.PALETTE.cell)
            graphics.circle(after.x, after.y, 3.4)

    def lane(graphics, width):
        ruler(graphics, 0, width)
        for distance, turn, *_ in CORNERS:
            filled(graphics, RED)
            graphics.rect(round(distance / LENGTH * width), -9, 2, 9)

    return small_star(draw, lane, f"{len(CORNERS)}")


def kept(stretches, color):
    """Some stretches of the star, each a dash as long as itself, over the whole of it drawn thin."""
    def draw(graphics):
        outlined(graphics, color, 4)
        for start, end in stretches:
            graphics.stroke_dasharray([end - start, LENGTH - (end - start)], -start)
            graphics.path(STAR)

    def lane(graphics, width):
        ruler(graphics, 0, width)
        filled(graphics, color)
        for start, end in stretches:
            graphics.rect(start / LENGTH * width, -7, (end - start) / LENGTH * width, 7)

    return small_star(draw, lane, f"{sum(end - start for start, end in stretches) / LENGTH:.0%}")


# The hexagon, moved aside.


def wave(distance):
    return SWING * sin(tau * WAVES * distance / HEXAGON.length())


def on_hexagon(draw, figure):
    def drawn(graphics):
        graphics.translate(CELL / 2, HEXAGON_HIGH / 2)
        draw(graphics)
        filled(graphics, INK)
        graphics.text_style(kit.SANS, 26, font_weight=500, letter_spacing=-0.5)
        graphics.text_align("center", "middle")
        graphics.text(figure, 0, 2)
    return kit.well(drawn, height=HEXAGON_HIGH)


def rail(across, figure):
    moved = paths.displace(HEXAGON, across)

    def draw(graphics):
        outlined(graphics, INK, 1)
        graphics.path(HEXAGON)
        outlined(graphics, RED, 2.6)
        graphics.path(moved)
    return on_hexagon(draw, figure)


class Band:
    """The room between two rails as far apart as `across` says, on one side of the hexagon or half on both."""

    def __init__(self, across, side="both"):
        out = {"outside": 1, "both": 0.5, "inside": 0}[side]
        width = across if callable(across) else lambda distance: across
        self.outer = paths.displace(HEXAGON, lambda distance: width(distance) * out)
        self.inner = paths.displace(HEXAGON, lambda distance: width(distance) * (out - 1))
        self.region = paths.exclude(self.outer, self.inner)

    def __call__(self, graphics):
        graphics.fill(TINT)
        graphics.stroke(RED)
        graphics.stroke_width(1.6)
        graphics.path(self.region)
        outlined(graphics, INK, 1.4)
        graphics.path(HEXAGON)


BOTH, OUTSIDE, INSIDE, WAVED = Band(RAIL, "both"), Band(RAIL, "outside"), Band(RAIL, "inside"), Band(wave)


# The sheet.


def cell(label, code, caption, shown):
    return kit.figure(shown, label=label, code=code, caption=caption)


@sketch(size=(1440, 2040), capture_at=0.05, tags=("Geometry/Paths",))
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
                             f"{degrees(TURN):.0f}°. At the foot, tinted is within {WINDOW} units of one, black is between two.",
                        code="abs(turn) > TURN"),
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
                    cell("Near one", f"near(corners, {WINDOW})", f"The outline within {WINDOW} units of a turn.",
                         kept(NEAR, RED)),
                    cell("Between two", f"between(corners, {WINDOW})", "What the windows leave of it.", kept(BETWEEN, INK)),
                ), note="What is near a corner and what is between two come to the whole length.")),
            kit.columns(
                kit.section("A line moved aside", kit.comparison(
                    cell("By a constant", f"displace(hexagon, {RAIL})", "Outside a corner it goes round in an arc.",
                         rail(RAIL, f"{RAIL}")),
                    cell("By a wave", "displace(hexagon, wave)", f"Up to {SWING} units out, and as far in.",
                         rail(wave, f"±{SWING}")),
                    cell("A wave as a width", "Band(wave)", "It pinches shut where the wave is 0.",
                         on_hexagon(WAVED, f"0–{SWING}")),
                ), note="Black is the hexagon, red the line one rule walks."),
                kit.section("A band on one side", kit.comparison(
                    cell("Astride", f'Band({RAIL}, "both")', "Half of the width on each side.",
                         on_hexagon(BOTH, f"{RAIL / 2:g} + {RAIL / 2:g}")),
                    cell("Outside", f'Band({RAIL}, "outside")', "The hexagon is the inner edge.", on_hexagon(OUTSIDE, f"{RAIL} out")),
                    cell("Inside", f'Band({RAIL}, "inside")', "The hexagon is the outer edge.", on_hexagon(INSIDE, f"{RAIL} in")),
                ), note=f"{RAIL} units wide in each.")),
            kit.columns(
                kit.section("How far aside, by the distance along the hexagon", kit.chart(
                    {"constant": lambda distance: RAIL, "wave": wave}, x=(0, HEXAGON.length()), y=(-SWING, RAIL), marked="wave",
                    x_ticks=range(0, 481, 80), y_ticks=(-SWING, 0, RAIL), height=108), minor=True),
                kit.section("What each band measures", kit.table(
                    [*((name, f"{band.outer.length():.1f}", f"{band.inner.length():.1f}", f"{band.region.area():,.1f}")
                       for name, band in (("Astride", BOTH), ("Outside", OUTSIDE), ("Inside", INSIDE))),
                     ("A wave as a width, whose edges cross", None, None, f"{WAVED.region.area():,.1f}")],
                    heads=("In units", "outer edge", "inner edge", "area"),
                    grid_template_columns="2fr 1fr 1fr 1fr"), minor=True)),
            title="Read a path by distance",
            subtitle="How far along an outline a place lies is one number. It says where the place is, which way the line "
                     "runs there and which way is aside.",
            footer="A rail is the same walk with a distance aside, and a band is the room between two rails.",
            stylesheet=kit.STYLESHEET,
        )
