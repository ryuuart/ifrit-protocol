"""What a finish sends back and which way: eight made things, each finished on part of it and bare beside that.

A surface answers one lamp with a lobe: so much light this way, so much that
way. Eight things stand under a lamp that swings, and beneath each is the lobe
of the spot ringed on it, worked out from the numbers its material is made of.
The rest of the page takes lobes apart: how one is read, the whole of one as a
solid, how near the renderer comes to the formulas, what becomes of one along a
surface and under a film, how the drawings of a record make one, how one turns
with a brush that follows an outline, what each form shows of one, and what water
does to a stone.

EDIT THESE FIRST: ``PANELS``, what there is to be mirrored, and ``LOOP``, here;
``UPPER`` and ``LOWER``, the things, with every material above them, in
``things.py``; ``SAID``, the house number, in ``numeral.py``; ``FINISHES`` and
``FORMS`` in ``crossing.py``; ``TIPPED`` in ``grazing.py``; ``TILTS`` in ``films.py``.
"""

from math import atan2, cos, degrees, hypot, radians, sin, tau

import numpy as np

from sigil import Graphics, io, kit, sketch, use_time
from sigil.color import rgba
from sigil.elements import box, canvas, text
from sigil.kit import LightPanel
from sigil.signals import Readable, computed
from sigil.world import camera, cuboid, directional_light, group, material, plane

from surface_lobes.crossing import FINISHES, crossing
from surface_lobes.dial import Reading, dial, explained
from surface_lobes.films import films
from surface_lobes.grazing import grazing
from surface_lobes.numeral import numerals
from surface_lobes.optics import unit
from surface_lobes.pressed import told
from surface_lobes.reading import readings, white_room
from surface_lobes.things import BUBBLE, BUBBLE_AT, FOOT, LAMP, LOWER, NECTARINE, PEACH, UPPER, Thing, added, bubble
from surface_lobes.wet import wet
from surface_lobes.whole import whole

LOOP = 8.0                                      # seconds for the lamp to go to both sides and come back
WIDE, HIGH, UNIT = 1360, 1034, 1360 / 12        # the room in units of the page, and how many of those are one of the scene
STATION, ROWS = WIDE / 4, (152, 668)            # the room of one thing, and how far down the middle of each row is
REACH = 90                                      # the outermost ring of a dial
EYE = (0, 0.8, 17.5)                            # the eye stands a little above the rails and looks at their middle
BEHIND, BEFORE = 0.95, 0.9                      # how far behind a thing the paper is, and how far before it the rail ends
ROOM = kit.DARK
PAPER = "#c2c1be"

# What there is to be mirrored. The floor is a bright sheet that ends some way off, so a mirror shows an edge where it does.
PANELS = {
    "Window": LightPanel("-98deg", "14deg", 6, 4.4, 7, "#fff3e2", 2300),
    "Strip": LightPanel("84deg", "10deg", 6, 1.1, 8, "#dfeaff", 900),
    "Rim": LightPanel("-146deg", "24deg", 6, 0.6, 5, "#ffffff", 400),
    "Over": LightPanel("180deg", "38deg", 6, 6, 1, "#f4f6ff", 700),
    "Hood": LightPanel("180deg", "76deg", 6, 7, 5, "#eef0f6", 220),
    "Floor": LightPanel("0deg", "-90deg", 6, 400, 44, PAPER, 1900),
}
ROUND = kit.studio_surroundings(PANELS, wall="#656567", ceiling="#3a3a3d", ground="#4a4947", diffuse=0.85)


# From the page to the scene and back.

def spot(across: float, down: float, near: float = 0) -> tuple[float, float]:
    """Where in the scene that point of the room's picture is, on an upright plane so ``near`` to the eye."""
    _, high, far = EYE
    whole = hypot(high, far)
    right, up = (across - WIDE / 2) / UNIT, (HIGH / 2 - down) / UNIT
    share = (far - near) / (far + up * high / whole)
    return share * right, high + share * (up * far / whole - high)


def seen(point) -> tuple[float, float]:
    """Where in the room's picture a point of the scene is seen."""
    _, high, far = EYE
    whole = hypot(high, far)
    x, y, z = point[0], point[1] - high, point[2] - far
    ahead = -(y * high + z * far) / whole
    return WIDE / 2 + UNIT * whole * x / ahead, HIGH / 2 - UNIT * whole * (y * far - z * high) / whole / ahead


def standing() -> list[tuple[Thing, float, tuple[float, float, float]]]:
    """Each thing, the middle of its station across the page, and where it stands."""
    return [(thing, STATION * (at + 0.5), (*spot(STATION * (at + 0.5), down), 0))
            for shelf, down in zip((UPPER, LOWER), ROWS) for at, thing in enumerate(shelf)]


@sketch(size=(1440, 6220), capture_at=1.3, pixel_ratio=2)
def surface_lobes():
    time = use_time()
    swing = computed(lambda: 0.48 * sin(tau * time() / LOOP))      # which way the lamp's light goes, to the right
    reader = computed(lambda: radians(-78 * cos(2 * tau * time() / LOOP)))     # there and back twice in a round
    placed = standing()
    readings_of = {thing.name: Reading(thing) for thing, *_ in placed}
    paint = readings_of[UPPER[0].name]
    lamp = computed(lambda: paint.leaning(swing()))

    space = kit.studio(
        *(group(thing.build(), position=place) for thing, _, place in placed),
        *(part for down in ROWS for part in rail(down)),
        camera(EYE, fov=2 * atan2(HIGH / UNIT / 2, hypot(*EYE))),
        environment=ROUND, lamps=lights(swing), position="absolute", inset=0, width=WIDE, height=HIGH,
    )
    said = [f"    {words}," for words in added(PEACH, NECTARINE)]
    return kit.stage(
        box(space, canvas(lambda pen: ringed(pen, placed), position="absolute", inset=0),
            *(station(thing, readings_of[thing.name], across, down, swing) for (thing, across, _), down in
              zip(placed, [ROWS[0]] * 4 + [ROWS[1]] * 4)),
            background=ROOM.background, color=ROOM.foreground, position="relative", width=WIDE, height=HIGH, flex_shrink=0),
        kit.columns(
            kit.section("How a lobe is read", kit.well(lambda pen: explained(pen, paint, swing(), reader()), dark=True, height=246),
                        note="The car door's, large. An eye goes round it and reads the light."),
            kit.section("The lamp", kit.numeral(
                computed(lambda: f"{abs(degrees(lamp())):.0f}"), "°",
                caption="from the normal at the door's ring. That spot faces where the lamp passes over, so its lobe swings as far "
                        "to the other side.")),
            kit.section("One gene", kit.listing(
                "from dataclasses import replace", "",
                f"nectarine = material(roughness={NECTARINE.roughness})", "peach = replace(nectarine,", *said[:-1], said[-1].rstrip(",") + ")",
                marked=[words.split("=")[0] for words in added(PEACH, NECTARINE)][1:], accent=kit.PALETTE.foreground, font_size=12.5),
                text("What the gene makes is fuzz. The window that shines on the skin of the one is gone from the other, "
                     "and a pale rim has come, for hairs are lit where they are met side on.", classes="note")),
            spans=(6, 2, 4),
        ),
        kit.section("The whole lobe", whole(FINISHES),
                        note="A dial is one cut. Above, all of each, worked out, on a disc of the surface, a line where a dial would cut it. "
                             "Below, the renderer's, looked down on: the red point is the same lamp, 45° over, the rim is 83° from straight up, "
                             "and each black line is ten times the light of the next. It turns a film's hue by the angle of the eye alone."),
        kit.columns(
            kit.section("Read off the picture", readings(FINISHES),
                        note="A line for the formula, and dots read off a round bar in the renderer's picture, lamp and eye 40° apart. Under a lamp "
                             "a metal is an eighth too bright: what is lost between ridges is made up for by a rough fit."),
            kit.section("An even white room", white_room(),
                        text("White balls in a room as white all round. One that sends on all of its light cannot be told from the wall, "
                             "and only its outline is drawn here. The numbers are how light each is beside the wall. "
                             "Black under white fur is short by rights. The coated metal should be 1: the renderer drops the light "
                             "that the coat turns back down, which would come up again.", classes="note")),
            spans=(8, 4),
        ),
        kit.section("As the light goes down", grazing(),
                    note="Black board, varnished above and matt below, tipped away before a wall that is light on the right and dark on the left. "
                         "Framed: what the matt one ought to mirror. It keeps its edge. The renderer blurs a wall as widely at every slant, and loses "
                         "it. The matt lobe is dashed, and its stroke outside the dial shows it lean past the ring, which is the mirror's way."),
        kit.section("A film, by thickness and by angle", films(),
                    note="Worked out from the waves. The framed strips are the renderer's own, laid over: at a slant they pale, and are "
                         "black where a film mirrors least, for what mirrors nothing head on is taken for no mirror. The bubble's crown loses its rim so."),
        kit.section("The record, told", told(ROUND, lambda: lights(swing)),
                    note="Four drawings make it. Under each is the record as it is with that one and those before it, turned to the window."),
        kit.section("Brushed along its outline", numerals(ROUND, lambda: lights(swing)),
                    note="A house number in steel, flat all over. Only the way of the brush differs, and with it which part the lamp finds."),
        kit.section("Every finish on every form", crossing(ROUND, lights(swing)),
                    note="Three bare surfaces, and under each what a layer makes of it, by the words beside it."),
        kit.section("Wet", wet(ROUND, lights(swing)),
                    note="A coat says that water shines. A wet stone is darker too, for light is caught under the water, and that is said by hand."),
        title="Surface lobes",
        subtitle="What a finish sends back, and which way. Each stands on a thing beside the same surface without it.",
        stylesheet=kit.STYLESHEET,
    )


# The room: rails, paper and the light.

def rail(down: float):
    """A rail for four things, and the paper behind them, light at its foot and dark above. Its scale has a longer stroke at each."""
    marks = Graphics(WIDE + 120, 14)
    marks.clear("#8d897f")
    marks.no_stroke()
    marks.fill("#141410")
    marks.translate(60, 0)
    for at in range(round(WIDE / UNIT * 10)):
        marks.rect(at * UNIT / 10, 9, 0.8, 5)
    for thing in np.arange(STATION / 2, WIDE, STATION):
        marks.rect(float(thing) - 0.75, 0, 1.5, 14)
    top = spot(WIDE / 2, down)[1] + FOOT
    # The face of the rail is cut to where the eye sees it, so that a stroke is seen under its thing.
    wide = 2 * spot(WIDE + 60, down, near=BEFORE)[0]
    west, east = spot(-60, down, -BEHIND)[0], spot(WIDE + 60, down, -BEHIND)[0]
    tall = 2.95
    # A drawing holds 256 levels, of which so long a slope would show each as a stripe. The grain of the paper breaks them up.
    slope = np.linspace(rgba("#3a3a39"), rgba(PAPER), 256)[:, None]
    grained = slope + np.random.default_rng(7).normal(0, 0.008, (256, 2048, 1)) * (1, 1, 1, 0)
    return (cuboid(wide + 1, 0.12, BEHIND + BEFORE, position=(0, top - 0.06, (BEFORE - BEHIND) / 2), material=material(PAPER, roughness=0.8)),
            plane(wide, 0.12, position=(0, top - 0.06, BEFORE + 0.001), material=material(color_texture=marks, roughness=0.8)),
            plane(east - west, tall, position=((west + east) / 2, top + tall / 2, -BEHIND),
                  material=material(color_texture=io.image(grained), roughness=0.9)))


def lights(swing: Readable[float]):
    """The lamp that goes to and fro and casts, and one from behind that fibres send on along an edge.

    They have no size of their own but in the shadow: the shine of a lamp with one would not be drawn out by brushing.
    """
    up, near = LAMP
    return (directional_light(computed(lambda: (swing(), -up, -near)), color="#fff8ef", intensity=1900, angular_size="3deg", shadows=True),
            directional_light((0.1, -0.55, 0.85), color="#eef3ff", intensity=1350))


def ringed(pen: Graphics, placed):
    """A ring on each thing round the spot that its lobe is read at, and the rim of the bubble's crown, dashed.

    A film that sends nothing back at some slant is taken by the renderer for no mirror at all, and loses its edge there.
    """
    pen.no_fill()
    pen.stroke(ROOM.foreground)
    pen.stroke_width(0.9)
    pen.stroke_dasharray((3, 3))
    for thing, _, place in placed:
        if thing.build is bubble:
            middle = np.array(place) + BUBBLE_AT
            turns = np.linspace(-0.62, 0.62, 41)
            # Where the eye's line of sight just meets the ball: its rim lies a little nearer than its middle.
            toward = unit(EYE - middle)
            right, up = (1, 0, 0), np.cross(toward, (1, 0, 0))
            rim = middle + BUBBLE * (np.sin(turns)[:, None] * right + np.cos(turns)[:, None] * up)
            pen.polygon([seen(point) for point in rim], closed=False)
    pen.stroke_dasharray(None)
    pen.stroke([(ROOM.foreground, 1.2), ("#00000090", 3)])
    for thing, _, place in placed:
        pen.circle(*seen(thing.spot.at + place), 5)


def station(thing: Thing, reading: Reading, across: float, down: float, swing: Readable[float]):
    """Under each thing its name, what it is, what is added and its lobe."""
    return box(
        box(text(thing.name, font_size=13, font_weight=700),
            text(thing.said, font_size=10.5, line_height=1.3, color=ROOM.ash),
            text("\n".join(thing.words or added(thing.made, thing.bare)), font_family=kit.MONO, font_size=8.5, line_height=1.35),
            text(computed(lambda: reading.measured(swing())), font_size=11, font_weight=700, font_variant_numeric="tabular-nums"),
            width=140, gap=4),
        box(canvas(lambda pen: dial(pen, reading, swing(), REACH), width=2 * REACH + 8, height=REACH + 32),
            text(f"{thing.even / 5:.3g} a ring" if thing.even else "", position="absolute", left=2, top=0, font_size=9, color=ROOM.ash),
            position="relative"),
        position="absolute", left=across - STATION / 2 + 4, top=down + (180 if down == ROWS[0] else 196),
        width=STATION - 4, flex_direction="row", gap=3,
    )
