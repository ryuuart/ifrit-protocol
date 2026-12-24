"""One outline read as a distance, then walked as a rail and closed as a band.

A place on a path is how far along it lies, and that one number answers
where it is, which way the path runs there and which way is aside. The
first row reads a star so: whole, at equal stations, and past both of its
ends. The second finds where the star turns, and keeps the stretches near
the turns or the ones between them. The third moves a hexagon's line
sideways by a constant and by a wave, and closes two such lines into a
band. The last stands a band on either side of the line or astride it.
Nothing moves.

EDIT THESE FIRST
  STATIONS — how many places the star is cut into.
  TURN — how sharp a turn counts as a corner.
  WINDOW — how far a corner's window reaches along the outline.
  SWING, WAVES — how far the wave goes aside, and how often on its way round.
  RAIL — the constant distance aside, and the width of the last row's bands.
"""

from math import atan2, degrees, radians, remainder, sin, tau

from sigil import arrange, kit, paths, shapes, sketch
from sigil.elements import Stroke, box, rule

STATIONS = 24
TURN = radians(30)
WINDOW = 26
SWING, WAVES = 11, 1000 / 54
RAIL = 15

FAINT, FIGURE, WARM, COOL = "#474a57", "#dbcca8", "#f29e4d", "#70b3f2"

WELL = WIDTH, HEIGHT = 328, 236
STAR = shapes.star(5, inner=0.46, waist=0.038, radius=90, x=WIDTH / 2, y=HEIGHT / 2)
HEXAGON = shapes.regular_polygon(6, radius=80, x=WIDTH / 2, y=HEIGHT / 2)
LENGTH = STAR.length()

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="'SF Pro Text', system-ui"),
    rule(".header", gap=9),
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
    graphics.stroke_weight(width)
    graphics.stroke_cap("round")


# The star, read by distance.


def measured(graphics):
    """The outline, its first place ringed and the way it sets off drawn from there."""
    outlined(graphics, FIGURE, 2)
    graphics.path(STAR)
    outlined(graphics, WARM, 1.6)
    graphics.apply(arrange.on_path(STAR, 0).transform)
    graphics.circle(0, 0, 10)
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
            graphics.circle(0, 0, 3.6)


def past_the_ends(graphics):
    """Twelve distances from before the start to past the end, held at the ends and going round."""
    distances = [LENGTH * (-0.2 + 1.4 * step / 11) for step in range(12)]
    held = [arrange.Placement(*STAR.sample(distance)).transform.apply(0, 11) for distance in distances]
    round_again = [arrange.on_path(STAR, distance).transform.apply(0, -11) for distance in distances]

    outlined(graphics, FAINT, 1.2)
    graphics.path(STAR)
    for color, chain in ((WARM, held), (COOL, round_again)):
        graphics.no_stroke()
        graphics.fill(color)
        for x, y in chain:
            graphics.circle(x, y, 7.2)
        outlined(graphics, color, 1)
        graphics.polygon(chain, closed=False)


# Its corners.


def corners(path):
    """Where a closed path turns by more than ``TURN``: the turn, and the place as it is come to and as it is left."""
    points = path.points(tolerance=0.001)
    for (x0, y0), (x, y), (x1, y1) in zip(points[-1:] + points, points, points[1:] + points[:1]):
        before, after = atan2(y - y0, x - x0), atan2(y1 - y, x1 - x)
        turn = abs(remainder(after - before, tau))
        if turn > TURN:
            yield turn, arrange.Placement(x, y, before), arrange.Placement(x, y, after)


CORNERS = list(corners(STAR))
SHARPEST = max(turn for turn, _, _ in CORNERS)


def tangents(graphics):
    outlined(graphics, FAINT, 1.2)
    graphics.path(STAR)
    for _, before, after in CORNERS:
        for place, color, ahead in ((before, COOL, -18), (after, WARM, 18)):
            outlined(graphics, color, 1.6)
            graphics.line(place.x, place.y, *place.transform.apply(ahead, 0))
        outlined(graphics, FIGURE, 1.4)
        graphics.circle(after.x, after.y, 6.4)


def star(stroke):
    """The star with part of its outline stroked, over the whole of it drawn faintly."""
    return box(border_shape=shapes.contain(STAR, view_box=(0, 0, *WELL)), stroke=[stroke, Stroke(FAINT, 1.2)],
               stroke_linecap="round", flex_grow=1)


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


def band(outer, inner):
    """What lies between two rails, filled, its edge drawn, and the hexagon over it."""
    region = paths.exclude(paths.displace(HEXAGON, outer), paths.displace(HEXAGON, inner))

    def draw(graphics):
        graphics.fill(WARM + "57")
        graphics.stroke(WARM)
        graphics.stroke_weight(1.3)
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
        between = LENGTH / len(CORNERS) - 2 * WINDOW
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
                ("KEEP THEIR WINDOWS", f"Stroke(corners={WINDOW})",
                 f"Keep the outline within {WINDOW} px of a detected turn.", star(Stroke(WARM, 3, corners=WINDOW))),
                ("KEEP THE COMPLEMENT", "Stroke(dasharray=(between, window))",
                 "Keep the complementary stretches between the turns.",
                 star(Stroke(COOL, 3, dasharray=(between, 2 * WINDOW), dashoffset=-WINDOW))),
            ), note="Cool: incoming / retained span · warm: outgoing / corner window"),
            kit.section("03  WALK A RAIL", cells(
                ("CONSTANT", f"displace(hexagon, {RAIL})",
                 f"A constant {RAIL} px offset; the vertices are repaired with an arc outside each turn.", rail(RAIL)),
                ("VARYING", "displace(hexagon, wave)",
                 f"A wave law swings the offset by up to {SWING} px along sampled normals.", rail(wave)),
                ("A VARYING BAND", "band(wave / 2, -wave / 2)",
                 "The wave as a width: where the law crosses zero the band pinches shut.",
                 band(lambda distance: wave(distance) / 2, lambda distance: -wave(distance) / 2)),
            ), note="Blue: a clockwise hexagon · cream: the rail one law walks"),
            kit.section("04  CHOOSE A SIDE", cells(
                ("BOTH SIDES", f"band({RAIL / 2}, {-RAIL / 2})", "The full width is split equally across the spine.",
                 band(RAIL / 2, -RAIL / 2)),
                ("OUTSIDE ONLY", f"band({RAIL}, 0)", "The spine is the inner rail; the whole region stands outside.",
                 band(RAIL, 0)),
                ("INSIDE ONLY", f"band(0, {-RAIL})", "The spine is the outer rail; the whole region stands inside.",
                 band(0, -RAIL)),
            ), note=f"Width {RAIL} px · blue: the spine · amber: the band"),
            title="Read a path by distance",
            subtitle="A contour turns one outline into a continuous coordinate: position, direction and neighbourhood.",
            footer="The ring marks the seam. Every view queries the same measured walk; a rail and a band are that "
                   "walk carrying a width.",
            ruled=True, stylesheet=STYLESHEET,
        )
