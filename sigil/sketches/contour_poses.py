"""One outline read as a distance, then walked as a rail and closed as a band.

A place on a path is how far along it lies, and that one number answers
where it is, which way the path runs there and which way is aside. The
first row reads a star so: whole, at equal stations, and past both of its
ends. The second finds where the star turns, and keeps the stretches near
the turns or the ones between them. The third moves a hexagon's line
sideways by a constant and by a wave, and closes the wave into a band as
wide as it swings. The last stands a band on either side of the line or
astride it. Nothing moves.

EDIT THESE FIRST
  STATIONS — how many places the star is cut into, which the caption spells out.
  BOW — how far each side of the star is drawn in, as a share of the way to its centre.
  TURN — how sharp a turn counts as a corner.
  WINDOW — how far a corner's window reaches along the outline.
  SWING, WAVES — how far the wave goes aside, and how often on its way round.
  RAIL — the constant distance aside, and the width of the last row's bands.
"""

from math import degrees, radians, remainder, sin, tau

from sigil import Path, arrange, kit, paths, shapes, sketch
from sigil.elements import rule

STATIONS = 24
BOW = 0.13
TURN = radians(30)
WINDOW = 26
SWING, WAVES = 11, 1000 / 54  # as many as there are of 54 units on a line of a thousand
RAIL = 15

FAINT, FIGURE, WARM, COOL = "#474a57", "#dbcca8", "#f29e4d", "#70b3f2"

WELL = WIDTH, HEIGHT = 328, 236
HEXAGON = shapes.regular_polygon(6, radius=80, x=WIDTH / 2, y=HEIGHT / 2)

# A hair along a path. At a corner the path is headed two ways, and a hair to one side of it only one.
HAIR = 1e-4

# The kit's plain look in the system's face, with the rows a little closer, so that four of them stand on one sheet.
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="'SF Pro Text', system-ui"),
    rule(".header", padding_top=1, gap=8),
    rule(".header.ruled", margin_bottom=12),
    rule(".footer.ruled", padding_top=11),
    rule(".content", gap=19),
    rule(".title", letter_spacing=-0.4, font_variation_settings="'opsz' 20"),
    rule(".section", gap=11),
    rule(".comparison", gap=18),
    rule(".label", margin_bottom=-2),
    rule(".well", height=HEIGHT),
]


def outlined(graphics, color, width):
    graphics.no_fill()
    graphics.stroke(color)
    graphics.stroke_width(width)
    graphics.stroke_linecap("round")


# The star, read by distance.


def bowed_star():
    """A star whose sides bend in toward its centre, which draws the shallow corners in with them.

    `shapes.star` has a waist too, which draws a side in square to it rather than toward the centre.
    """
    x, y = WIDTH / 2, HEIGHT / 2
    points = shapes.star(5, inner_radius=0.46, radius=90, x=x, y=y).points()
    path = Path()
    path.move_to(*points[0])
    for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
        path.quadratic_curve_to((x0 + x1) / 2 * (1 - BOW) + x * BOW, (y0 + y1) / 2 * (1 - BOW) + y * BOW, x1, y1)
    path.close()
    return path


STAR = bowed_star()
LENGTH = STAR.length()


def measured(graphics):
    """The outline, its first place ringed and the way it sets off drawn from there."""
    outlined(graphics, FIGURE, 2)
    graphics.path(STAR)
    outlined(graphics, WARM, 1.6)
    graphics.apply(arrange.on_path(STAR, 0).transform)
    graphics.circle(0, 0, 5)
    graphics.line(0, 0, 22, 0)


def stations(graphics):
    """A tick across the outline at every station, longer on the inside."""
    outlined(graphics, FAINT, 1.2)
    graphics.path(STAR)
    for place in arrange.along(STAR, STATIONS):
        with graphics.state():
            graphics.apply(place.transform)
            outlined(graphics, FIGURE, 1.8)
            graphics.line(0, -4, 0, 13)
            graphics.no_stroke()
            graphics.fill(WARM)
            graphics.circle(0, 0, 1.8)


def past_the_ends(graphics):
    """Twelve distances from before the start to past the end, held at the ends and going round."""
    distances = [LENGTH * (-0.2 + 1.4 * step / 11) - HAIR for step in range(12)]
    held = [arrange.Placement(*STAR.point_at_length(distance)).transform.apply(0, 11) for distance in distances]
    round_again = [arrange.on_path(STAR, distance).transform.apply(0, -11) for distance in distances]

    outlined(graphics, FAINT, 1.2)
    graphics.path(STAR)
    for color, chain in ((WARM, held), (COOL, round_again)):
        graphics.no_stroke()
        graphics.fill(color)
        for x, y in chain:
            graphics.circle(x, y, 3.6)
        outlined(graphics, color, 1)
        graphics.polygon(chain, closed=False)


# Its corners.


def corners(path):
    """Where a closed path turns by more than `TURN`: how far along, how much, and the place come to and left.

    A stroke's `corners` keeps to the corners of an outline too, but it answers neither where they are nor
    what lies between them, and what it takes for a corner is not to be said.
    """
    walked, whole = Path(), path.length()
    draws = {"M": walked.move_to, "L": walked.line_to, "Q": walked.quadratic_curve_to,
             "C": walked.bezier_curve_to, "Z": walked.close}
    for command, numbers in path.segments():
        draws[command](*numbers)
        if (distance := walked.length()) > whole - HAIR:
            break  # at the start again
        before, after = arrange.on_path(path, distance - HAIR), arrange.on_path(path, distance + HAIR)
        turn = abs(remainder(after.angle - before.angle, tau))
        if turn > TURN:
            yield distance, turn, before, after


CORNERS = list(corners(STAR))
SHARPEST = max(turn for _, turn, _, _ in CORNERS)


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


def tangents(graphics):
    outlined(graphics, FAINT, 1.2)
    graphics.path(STAR)
    for _, _, before, after in CORNERS:
        for place, color, ahead in ((before, COOL, -18), (after, WARM, 18)):
            outlined(graphics, color, 1.6)
            graphics.line(place.x, place.y, *place.transform.apply(ahead, 0))
        outlined(graphics, FIGURE, 1.4)
        graphics.circle(after.x, after.y, 3.2)


def kept(stretches, color):
    """Some stretches of the star, each a dash as long as itself, over the whole of it drawn faintly."""
    def draw(graphics):
        outlined(graphics, FAINT, 1.2)
        graphics.path(STAR)
        outlined(graphics, color, 3)
        for start, end in stretches:
            graphics.stroke_dasharray([end - start, LENGTH - (end - start)], -start)
            graphics.path(STAR)
    return draw


# The hexagon, moved aside.


def wave(distance):
    return SWING * sin(tau * WAVES * distance / HEXAGON.length())


def rail(across):
    moved = paths.displace(HEXAGON, across)

    def draw(graphics):
        outlined(graphics, COOL, 1.2)
        graphics.path(HEXAGON)
        outlined(graphics, FIGURE, 2.4)
        graphics.path(moved)
    return draw


def band(across, side="both"):
    """The room between two rails as far apart as `across` says, on one side of the hexagon or half on both."""
    out = {"outside": 1, "both": 0.5, "inside": 0}[side]
    width = across if callable(across) else lambda distance: across
    region = paths.exclude(paths.displace(HEXAGON, lambda distance: width(distance) * out),
                           paths.displace(HEXAGON, lambda distance: width(distance) * (out - 1)))

    def draw(graphics):
        graphics.fill(WARM + "57")
        graphics.stroke(WARM)
        graphics.stroke_width(1.3)
        graphics.path(region)
        outlined(graphics, COOL, 1.4)
        graphics.path(HEXAGON)
    return draw


# The sheet.


def cells(*cases):
    return kit.comparison(kit.figure(kit.well(shown), label=label, code=code, caption=caption)
                          for label, code, caption, shown in cases)


@sketch(size=(1100, 1670), capture_at=0.05, tags=("Geometry/Paths",))
class ContourPoses:
    def setup(self):
        return kit.stage(
            kit.section("01  DISTANCE ALONG THE OUTLINE", cells(
                ("THE MEASURED CONTOUR", "star.length()",
                 f"{len(STAR.subpaths())} contour · closed {'yes' if STAR.is_closed() else 'no'} · "
                 f"length {LENGTH:.1f} px · seam ringed", measured),
                ("LOCAL COORDINATES", f"arrange.along(star, {STATIONS})",
                 "Twenty-four equal stations. Every tick follows the local normal.", stations),
                ("OUTSIDE THE RANGE", "sample / on_path · −0.2 to 1.2 turns",
                 "Warm clamps at the ends. Cool wraps across the seam.", past_the_ends),
            ), note="One measurement shared by every view"),
            kit.section("02  SELECT AROUND A TURN", cells(
                ("FIND THE CORNERS", f"corners(star) · over {degrees(TURN):.0f}°",
                 f"{len(CORNERS)} corners · sharpest turn {degrees(SHARPEST):.0f}° · each drawn as its in tangent "
                 "and its out tangent", tangents),
                ("KEEP THEIR WINDOWS", f"near(corners, {WINDOW})",
                 f"Keep the outline within {WINDOW} px of a detected turn.", kept(list(near(CORNERS, WINDOW)), WARM)),
                ("KEEP THE COMPLEMENT", f"between(corners, {WINDOW})",
                 "Keep the complementary stretches between the turns.", kept(between(CORNERS, WINDOW), COOL)),
            ), note="Cool: incoming / retained span · warm: outgoing / corner window"),
            kit.section("03  WALK A RAIL", cells(
                ("CONSTANT", f"displace(hexagon, {RAIL})",
                 f"A constant {RAIL} px offset; the vertices are repaired with an arc outside each turn.", rail(RAIL)),
                ("VARYING", "displace(hexagon, wave)",
                 f"A wave law swings the offset by up to {SWING} px along sampled normals.", rail(wave)),
                ("A VARYING BAND", "band(wave)",
                 "The wave as a width: where the law crosses zero the band pinches shut.", band(wave)),
            ), note="Blue: a clockwise hexagon · cream: the rail one law walks"),
            kit.section("04  CHOOSE A SIDE", cells(
                ("BOTH SIDES", f'band({RAIL}, "both")', "The full width is split equally across the spine.",
                 band(RAIL, "both")),
                ("OUTSIDE ONLY", f'band({RAIL}, "outside")',
                 "The spine is the inner rail; the whole region stands outside.", band(RAIL, "outside")),
                ("INSIDE ONLY", f'band({RAIL}, "inside")',
                 "The spine is the outer rail; the whole region stands inside.", band(RAIL, "inside")),
            ), note=f"Width {RAIL} px · blue: the spine · amber: the band"),
            title="Read a path by distance",
            subtitle="A contour turns one outline into a continuous coordinate: position, direction and neighbourhood.",
            footer="The ring marks the seam. Every view queries the same measured walk; a rail and a band are that "
                   "walk carrying a width.",
            ruled=True, stylesheet=STYLESHEET,
        )
