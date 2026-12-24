"""One lettered banner on one winding loop, twice: rolling with the curve, and hung upright.

The loop climbs and dives three times while it goes round twice, so it
crosses before and behind itself. On the left the banner starts out flat
and turns about the loop only as the loop bends, which leaves it leaning
any way at all; on the right it hangs as near to straight down as the loop
lets it everywhere. Ticks across the band show which way it stands, and the
strips under the pictures set sixteen of them side by side at one length,
each with a dot at its positive end. Nothing moves.

The loop is gone round in even steps of its winding, which are long where it
sweeps and short where it turns, and the banner is laid a step at a time: its
words stretch and crowd with them.

EDIT THESE FIRST
  WRAPS, TURNS — how often the loop climbs and goes round; with no common factor it never retraces itself.
  WIDTH — how wide the banner is, in the scene's units.
  PHRASES — what the banner says, over and over.
  STEPS, TICK_EVERY — steps round the loop, and how many of them from one tick to the next.
"""

from itertools import accumulate
from math import cos, dist, radians, sin, tau

from sigil import Graphics, curves, kit, sketch
from sigil.elements import Tree, box, canvas, image, rule, text
from sigil.world import Mesh, World, camera, material, model, scene

WRAPS, TURNS = 3, 2
SHELL = 320, 150, 250
WIDTH = 132
PHRASES = "FOLLOW", "THE LINE", "STAY", "UPRIGHT"
SECTORS = 16
STEPS, TICK_EVERY = 219, 6
STATIONS = 16

PANEL, PICTURE, STRIP = 550, 380, 88
BAND, LENGTH = 300, 3072
GROUND, INK, ACCENT, NUMERAL, TICK = "#0e0e16", "#ecf4fe", "#74e0be", "#96a8c4", "#ffb85c"

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(".header", gap=9),
    rule(".title", font_optical_sizing="none", letter_spacing=-0.5),
    rule(".heading", font_size=9.5, letter_spacing=1.6),
    rule(".hairline", display="none"),
    rule(".well", background=GROUND, position="relative"),
]

EYE = camera((40, 190, 900), fov=radians(44))


def wound(share):
    """The point a share of the way along the loop, on a shell as large as SHELL each way."""
    latitude, azimuth = sin(tau * WRAPS * share), -tau * TURNS * share
    wide, tall, deep = SHELL
    return wide * cos(latitude) * cos(azimuth), tall * sin(latitude), deep * cos(latitude) * sin(azimuth)


LOOP = [wound(step / STEPS) for step in range(STEPS)]
ROLLING, HUNG = curves.curve(LOOP, closed=True), curves.curve(LOOP, closed=True, upright=True)


def steps(curve):
    """The places on a curve that the steps of the winding are at, further apart where it sweeps."""
    travelled = [0, *accumulate(map(dist, LOOP, LOOP[1:] + LOOP[:1]))]
    return [curves.on_curve(curve, curve.length() * far / travelled[-1]) for far in travelled[:-1]]


def stations(curve):
    """Where the banner is read: as far from one to the next all the way where it rolls, at the steps where it hangs."""
    return steps(curve) if curve.upright else curves.along(curve, STEPS)


def across(curve, place):
    """The way from one edge of the banner to the other: to the side of the loop, or down where it hangs."""
    return [-part for part in place.up] if curve.upright else place.right


def edges(place, way, reach):
    """The two ends of a line through a place, ``reach`` to each side of it along ``way``."""
    return [[at + side * reach * part for at, part in zip(place.position, way)] for side in (-1, 1)]


def cloth(curve):
    """The band the banner is on. A ribbon would lay it evenly by distance; a grid lays each step as much of it."""
    rings = [edges(place, across(curve, place), WIDTH / 2) for place in steps(curve)]
    return Mesh.grid(list(zip(*rings, rings[0])))


def banner():
    """The banner on its side, as a band wears it: a column of sectors whose top is where the loop starts."""
    column = Tree(BAND, LENGTH, padding=(48, 14), align_items="center", justify_content="space-between",
                  background="rgb(8 12 22 / 0.62)", color=INK, font_family=kit.SANS, font_size=42)
    column.render([
        box(position="absolute", inset=(0, "auto", 0, 3), width=3, background=ACCENT, opacity=0.9),
        box(position="absolute", inset=(0, 3, 0, "auto"), width=2, background=ACCENT, opacity=0.5),
        text("MARQUEE", font_size=48, color=ACCENT),
        [box(text(f"- {sector + 1:02} -", font_size=34, color=NUMERAL), text(PHRASES[sector % len(PHRASES)]),
             align_items="center") for sector in range(SECTORS)],
        text("REPEAT", color=ACCENT),
    ])
    turned = Graphics(LENGTH, BAND)
    turned.translate(0, BAND)
    turned.rotate(-tau / 4)
    turned.image(column)
    return turned


def seen(place, way, reach):
    """A line through a place, ``reach`` to each side of it along ``way``, as the camera sees it."""
    return curves.project(curves.curve(edges(place, way, reach)), EYE, PANEL, PICTURE)


def ticks(curve):
    def draw(graphics):
        graphics.stroke(TICK)
        graphics.stroke_width(1.6)
        graphics.no_fill()
        for place in stations(curve)[::TICK_EVERY]:
            graphics.path(seen(place, across(curve, place), WIDTH / 2))
    return draw


def strip(curve):
    """Which way the banner stands at places evenly along the loop, as the camera sees it, all at one length."""
    def draw(graphics):
        middle = graphics.height / 2
        graphics.stroke("#384052")
        graphics.line(20, middle, graphics.width - 20, middle)
        graphics.stroke(TICK)
        graphics.fill(TICK)
        places = stations(curve)
        for index in range(STATIONS):
            place = places[round(index * STEPS / STATIONS)]
            x = 28 + index * (graphics.width - 56) / (STATIONS - 1)
            _, _, angle = seen(place, across(curve, place), 1).point_at_length(0)
            right, down = 18 * cos(angle), 18 * sin(angle)
            graphics.stroke_width(2)
            graphics.line(x - right, middle - down, x + right, middle + down)
            graphics.stroke_width(0)
            graphics.circle(x + right, middle + down, 2.5)
    return draw


@sketch(size=(1200, 820), capture_at=0.05)
class YarnMarquee:
    def setup(self):
        lettered = material(color_texture=banner(), unlit=True, double_sided=True, alpha_mode="blend")
        self.rolling, self.hung = World(PANEL, PICTURE), World(PANEL, PICTURE)
        self.rolling.render(scene(model(cloth(ROLLING), material=lettered), EYE))
        self.hung.render(scene(model(cloth(HUNG), material=lettered), EYE))

    def draw(self):
        return kit.stage(
            kit.comparison(
                kit.figure(kit.well(image(self.rolling), canvas(ticks(ROLLING), position="absolute", inset=0),
                                    height=PICTURE),
                           label="PARALLEL TRANSPORT",
                           caption="The smallest local turn lets the cloth roll around the loop."),
                kit.figure(kit.well(image(self.hung), canvas(ticks(HUNG), position="absolute", inset=0),
                                    height=PICTURE),
                           label="WORLD-VERTICAL HANG",
                           caption="The projected downward direction keeps the banner upright."),
            ),
            kit.section(
                f"READING THE RAIL · {STATIONS} equally spaced stations",
                kit.comparison(
                    kit.figure(kit.well(strip(ROLLING), height=STRIP), label="Transported orientation",
                               caption="curves.curve(LOOP, closed=True)"),
                    kit.figure(kit.well(strip(HUNG), height=STRIP), label="Hung orientation",
                               caption="curves.curve(LOOP, closed=True, upright=True)"),
                ),
            ),
            title="Keeping a moving banner upright",
            subtitle="One winding, one cloth, one camera · only the frame orientation changes",
            footer="Dots mark the positive across-vector. Both faces of the cloth are drawn.",
            ruled=True,
            stylesheet=STYLESHEET,
        )
