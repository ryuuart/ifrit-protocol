"""The map view of Kerbal Space Program: a rocket's orbit round Kerbin, two paths that cross it, and the flight panel.

Every path on the map is a conic about the planet, a width, an eccentricity
and the bearing of its nearest point, and whatever stands on one is placed by
its true anomaly, the angle it has gone round from there. The glowing ellipse
is the rocket's orbit, with its highest and lowest points and the two where it
meets the plane of the target. The dotted ellipse leads to the Mun and the
dotted hyperbola away for good. The green, blue and violet handles are a burn
being planned, along the way the rocket travels, away from the planet and out
of the plane.

Round the map stand the instruments: a ball that shows which way the rocket
points, the stages still to burn, the altimeter, the clock, a card about the
vessel and its pilot. The orbit is drawn on in the first second. From then on
only the dots move, along the way each path is flown.

Beside this file, `map.json` holds the conics and what stands on them,
`sky.json` the clouds of the galaxy and the stars, and `interface.json` the
words of the interface and what its instruments read. The outline of a cloud
or a continent is its "reach": how far it goes from the middle of its "box",
as shares of the way to the ellipse in that box, at equal angles clockwise
from the top, with one smooth curve through all of them.

EDIT THESE FIRST
  ksp_mapview/map.json: the "orbits", in units and degrees; all that stands on one follows it.
  "yaw", "pitch" and "roll" in ksp_mapview/interface.json: how the ball is turned, in radians.
  KERBIN, RADIUS: where the planet is, which every path goes round, and how large.
"""

import json
import math
from dataclasses import dataclass
from pathlib import Path as File

import numpy as np

from sigil import Gradient, Graphics, Path, shapes, sketch
from sigil.color import with_alpha
from sigil.compositor import shader
from sigil.elements import box, canvas, image, linear_gradient, radial_gradient, row, rule, text
from sigil.signals import computed, signal

SIZE = 1200, 800
KERBIN, RADIUS = (500, 330), 140
BALL, BEZEL, RIM = 84, 106, 112  # the radii of the navball, of the ring round it, and of the words on that
NAVBALL = 364, 668

AIR, ORBIT, ORANGE = "#6fb3d9", "#4dd0c8", "#dc6f2a"
PROGRADE, RADIAL, NORMAL = "#4cd964", "#5ac8e0", "#b87ce0"
LCD, TAB, GOLD, KEYLINE = "#35c93a", "#be5907", "#fcb100", "#22282d"
SANS, MONO = "Helvetica Neue, Arial", "Menlo, Courier New"

DOWN = shapes.inscribed(shapes.regular_polygon(3, start="90deg"), object_fit="fill")
HAZARD = "#e0b720"
# The faces that have the signs on the keys, and how much larger or smaller than the others some signs are set.
MARKS = "Zapf Dingbats, Hiragino Sans, AppleGothic, Menlo, Noto Sans Symbols 2"
RESIZED = {"◆": 0.78, "▤": 0.88, "▥": 0.88, "▲": 1.17, "▼": 1.15, "◈": 0.85}

FOLDER = File(__file__).with_suffix("")
MAP = json.loads((FOLDER / "map.json").read_text(encoding="utf-8"))
SKY = json.loads((FOLDER / "sky.json").read_text(encoding="utf-8"))
INTERFACE = json.loads((FOLDER / "interface.json").read_text(encoding="utf-8"))

STYLESHEET = [
    rule(":root", background=radial_gradient("#090a0c", "#06070a", at="42% 45%"), color="white", font_family=SANS,
         font_size=11),
    rule(".placed", position="absolute"),
    rule(".whole", position="absolute", inset=0),
    rule(".centred", justify_content="center", text_align="center"),
    rule(".window", justify_content="center", text_align="center", padding_right=1.5),  # a hair left of the middle
    rule(".middle", align_items="center"),
    rule(".bold", font_weight=700),
    rule(".lcd", font_family=MONO, font_size=13, color=LCD),
    rule(".mark", font_family=MARKS),
    rule(".strip", height=19, flex_shrink=0, margin=(0, -8), padding=(0, 8, 1), justify_content="center"),
    rule(".heading", background="#f4f4f5"),
    rule(".reading", justify_content="space-between"),
    rule(".value", font_weight=700, color=ORANGE),
]

# A ball seen from straight ahead: each point of the disc is carried back to the sphere's own frame, by roll, pitch
# and yaw, and coloured by the latitude and longitude it has there.
GLOBE = """
const degree = 0.017453292;

fn line(away: f32, width: f32, soft: f32) -> f32 { return 1.0 - smoothstep(width, soft, away); }

fn grid(at: vec3<f32>, step: vec2<f32>, width: f32, soft: f32) -> f32 {
    let nearest = round(vec2<f32>(atan2(at.x, at.z), asin(at.y)) / step) * step;
    let meridian = abs(at.x * cos(nearest.x) - at.z * sin(nearest.x));
    return max(line(meridian, width, soft), line(abs(at.y - sin(nearest.y)), width, soft));
}

fn turned(at: vec2<f32>, angle: f32) -> vec2<f32> {
    return vec2<f32>(at.x * cos(angle) - at.y * sin(angle), at.x * sin(angle) + at.y * cos(angle));
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let disc = (2.0 * uv - 1.0) * vec2<f32>(1.0, -1.0);
    let reach = length(disc);
    if (reach > 1.0) { return vec4<f32>(0.0); }
    let facing = vec3<f32>(disc, sqrt(1.0 - reach * reach));
    let unit = 2.0 * frame.pixel_ratio / frame.resolution.y;

    let rolled = vec3<f32>(turned(facing.xy, -params.roll), facing.z);
    let pitched = vec3<f32>(rolled.x, turned(rolled.yz, -params.pitch));
    let swung = turned(pitched.xz, -params.yaw);
    let at = clamp(vec3<f32>(swung.x, pitched.y, swung.y), vec3<f32>(-1.0), vec3<f32>(1.0));

    let height = asin(at.y) / (90.0 * degree);
    let above = mix(params.sky.rgb, params.zenith.rgb, max(height, 0.0));
    let below = mix(params.ground.rgb, params.nadir.rgb, max(-height, 0.0));
    var color = mix(below, above, smoothstep(-0.01, 0.01, at.y));
    let minor = grid(at, vec2<f32>(10.0, 10.0) * degree, 0.85 * unit, 2.04 * unit);
    let major = grid(at, vec2<f32>(90.0, 30.0) * degree, 1.275 * unit, 2.89 * unit);
    color = mix(color, vec3<f32>(1.0), min(0.22 * minor + 0.62 * major, 1.0));
    color = mix(color, vec3<f32>(1.0), 0.95 * line(abs(at.y), 1.445 * unit, 3.06 * unit));

    let shine = pow(max(0.0, dot(normalize(vec3<f32>(-0.42, 0.52, 0.74)), facing)), 14.0);
    color = min(color * (0.58 + 0.42 * facing.z) + 0.16 * shine, vec3<f32>(1.0));
    return vec4<f32>(color, 1.0) * (1.0 - smoothstep(1.0 - 2.2 * unit, 1.0, reach));
}
"""


@dataclass(frozen=True)
class Conic:
    """A path about Kerbin: how far off it is a quarter turn from its nearest point, and which way that lies."""

    width: float
    eccentricity: float
    periapsis: float

    def at(self, anomaly):
        """The point so many degrees round from the nearest one."""
        distance = self.width / (1 + self.eccentricity * math.cos(math.radians(anomaly)))
        return toward(KERBIN, self.outward(anomaly), distance)

    def outward(self, anomaly):
        """The bearing away from Kerbin there, in degrees."""
        return self.periapsis + anomaly

    def forward(self, anomaly):
        """The bearing of travel there, in degrees."""
        around = math.radians(anomaly)
        return self.outward(anomaly) + math.degrees(
            math.atan2(1 + self.eccentricity * math.cos(around), self.eccentricity * math.sin(around)))

    def path(self, start=0, stop=360):
        return shapes.parametric(self.at, start=start, end=stop, samples=361)


def toward(place, bearing, distance):
    """The point so far from a place along a bearing, in degrees clockwise from the right."""
    angle = math.radians(bearing)
    return place[0] + distance * math.cos(angle), place[1] + distance * math.sin(angle)


ORBITS = {name: Conic(**elements) for name, elements in MAP["orbits"].items()}


def standing(mark):
    """Where on its orbit something stands."""
    return ORBITS[mark["orbit"]].at(mark["anomaly"])


def drawn(path, color, width, **declared):
    """A line along a path that is in the units of the whole frame."""
    return box(classes="whole", border_shape=lambda *_: path, stroke=color, stroke_width=width,
               stroke_linecap="round", **declared)


def disc(x, y, radius, *children, **declared):
    return box(*children, classes="placed", left=x - radius, top=y - radius, width=2 * radius, height=2 * radius,
               border_radius=radius, **declared)


def ball(light, middle, shadow):
    """A sphere lit from the upper left."""
    return radial_gradient(light, middle, shadow, at="38% 30%", shape="circle", size="farthest-side")


def filament(path, light, core, scale, **declared):
    """A path as a glowing wire: two soft bands of light under a bright core with a white middle."""
    return [
        *(drawn(path, light + alpha, width * scale, blur=blur * scale, mix_blend_mode="plus-lighter", **declared)
          for alpha, width, blur in (("2e", 14, 8), ("73", 7, 3))),
        drawn(path, core + "e6", 2.5 * scale, **declared),
        drawn(path, "#ffffffb3", scale, **declared),
    ]


# The map.


def outline(reach):
    """The ``border_shape`` of a cloud or a continent, from how far it goes from its middle at equal angles."""
    step = 360 / len(reach)
    shore = shapes.curve([toward((0, 0), step * index - 90, share) for index, share in enumerate(reach)], closed=True)
    return shapes.inscribed(shore, object_fit="fill")


def patch(land, background, **declared):
    left, top, width, height = land["box"]
    return box(classes="placed", left=left, top=top, width=width, height=height, background=background,
               border_shape=outline(land["reach"]), **declared)


def space():
    """Clouds of a galaxy along a diagonal, and stars."""
    clouds = (patch(cloud, radial_gradient(*(with_alpha("#6e7288", cloud["light"] * share) for share in (1, 0.45, 0))),
                    rotate=f"{cloud['turn']}deg") for cloud in SKY["clouds"])
    left, top, width, height, light = np.array(SKY["stars"]).T
    stars = Graphics(*SIZE)
    stars.no_stroke()
    stars.instances(Path.circle(0, 0, 0.5), np.column_stack([left + width / 2, top + height / 2]),
                    scale=np.column_stack([width, height]), fill=np.column_stack([np.ones((len(light), 3)), light]))
    return [clouds, image(stars, classes="whole")]


def planet():
    """An ocean lit from the upper left, its continents, the night over the lower right, and a thin air."""
    air = radial_gradient((AIR + "00", 0.86), (AIR + "4d", 0.9), (AIR + "00", 1), size="closest-side")
    ocean = radial_gradient("#2b5c7e", ("#235274", 0.28), ("#1b4260", 0.62), ("#12283a", 0.94), at="30% 25%",
                            shape="circle", size="farthest-side")
    night = radial_gradient(("#0814200f", 0.38), ("#0610196b", 0.7), ("#03070beb", 1), at="34% 28%", shape="circle",
                            size="farthest-side")
    return [
        disc(*KERBIN, RADIUS + 16, background=air),
        disc(*KERBIN, RADIUS, (patch(land, land["color"]) for land in MAP["continents"]),
             box(classes="whole", background=night), background=ocean, overflow="hidden"),
        disc(*KERBIN, RADIUS, stroke=AIR + "b3", stroke_width=1.6),
    ]


def crossing(line, time):
    """A stretch of an orbit, solid or in dots that go along it so many units a second."""
    path, march = ORBITS[line["orbit"]].path(line["from"], line["to"]), line["march"]
    dots = dict(stroke_dasharray=(0, 6), stroke_dashoffset=computed(lambda: -march * time())) if march else {}
    return drawn(path, line["color"], line["width"], **dots)


def label(pen, words):
    """Words along an orbit, turned over where they would stand on their heads."""
    path = ORBITS[words["orbit"]].path(words["from"], words["to"])
    pen.fill(words["color"])
    pen.text_on_path(pen.text_layout(words["text"], font_size=words.get("size", 8.5),
                                     letter_spacing=words.get("spacing", 1.3)),
                     path, words["at"], text_anchor="middle", side="auto", baseline_shift=words["offset"])


def draw_marks(pen):
    """What stands on the orbits: the four points of the rocket's, the Mun, and the rocket, headed the way it goes."""
    pen.text_style(font_size=9, font_weight=700, letter_spacing=0.6)
    for mark in MAP["markers"]:
        x, y = standing(mark)
        with pen.state():
            pen.fill(mark["color"])
            pen.text_align("center", "middle")
            pen.text(mark["text"], x + 12, y + mark["lift"])
            if not mark["filled"]:
                pen.no_fill()
                pen.stroke(mark["color"])
                pen.stroke_width(1.2)
            pen.path(shapes.regular_polygon(4, radius=4.5, x=x, y=y))

    x, y = standing(MAP["mun"])
    with pen.state():
        pen.fill(Gradient.radial(x - 2.4, y - 4, 14, [("#b8c0c6", 0), ("#66707a", 0.5), ("#2c3238", 1)]))
        pen.stroke("#161a1e")
        pen.circle(x, y, 10)
    pen.fill("#d8ce7a")
    pen.text_align("left", "top")
    pen.text("Mun", x + 15, y + 2)
    pen.fill("#0f1316")
    pen.text_align("center", "middle")
    pen.text("◗", x, y, font_family=MARKS, font_weight=400)

    craft = MAP["craft"]
    x, y = standing(craft)
    pen.fill("#e8f2f4")
    pen.path(shapes.regular_polygon(3, start=math.radians(ORBITS[craft["orbit"]].forward(craft["anomaly"])),
                                    radius=6.5, x=x, y=y))


def draw_burn(pen):
    """The burn being planned: a hub on the orbit and six handles, a filled one each way and an open one back."""
    node = MAP["node"]
    orbit, hub = ORBITS[node["orbit"]], standing(node)
    forward, outward = orbit.forward(node["anomaly"]), orbit.outward(node["anomaly"])
    for bearing, length, color, filled in ((forward, 54, PROGRADE, True), (outward, 42, RADIAL, True),
                                           (forward + 180, 54, PROGRADE, False), (outward + 180, 42, RADIAL, False)):
        with pen.state():
            pen.fill(color if filled else color + "38")
            if not filled:
                pen.stroke(color)
                pen.stroke_width(1.8)
            pen.path(shapes.arrow(*toward(hub, bearing, 9), *toward(hub, bearing, 9 + length), width=4.5,
                                  head_width=15, head_length=14))

    # Out of the plane is no way on the map, so that pair stands midway between the two others, on their wide side.
    between = forward + (outward - forward) % 360 / 2
    for bearing, alpha, inner in ((between, "", 6.4 / 9), (between + 180, "9e", 6.8 / 9)):
        with pen.state():
            pen.stroke(NORMAL + "bf")
            pen.stroke_width(2)
            pen.line(*toward(hub, bearing, 11), *toward(hub, bearing, 31))
        x, y = toward(hub, bearing, 40)
        pen.fill(NORMAL + alpha)
        pen.path(shapes.sector(inner_radius=inner, radius=9, x=x, y=y))
        if not alpha:
            pen.circle(x, y, 3)

    pen.fill(Gradient.radial(*hub, 20, [(PROGRADE + "8c", 0.3), (PROGRADE + "00", 1)]))
    pen.circle(*hub, 20)
    pen.fill("#12181ccc")
    pen.stroke("#f0f4f5")
    pen.stroke_width(1.6)
    pen.circle(*hub, 9.5)


def on_the_map():
    pen = Graphics(*SIZE)
    pen.no_stroke()
    pen.text_style(SANS)
    for words in MAP["labels"]:
        label(pen, words)
    draw_marks(pen)
    draw_burn(pen)
    return image(pen, classes="whole")


# The instruments.


def plate(metal, *children, border_radius=4, **declared):
    """A sheet of metal, from the colour of its top to that of its foot."""
    return box(*children, background=linear_gradient(*metal), stroke=KEYLINE, stroke_align="inside",
               border_radius=border_radius, **declared)


def sign(glyph, size):
    return text(glyph, classes="mark", font_size=size * RESIZED.get(glyph, 1))


def slashes(feet, color, width):
    """Bars that lean to the right by 45 degrees, each from its foot to past the top of the box."""
    bars = Path()
    for x, y in feet:
        bars.move_to(x, y)
        bars.line_to(x + y + width, -width)
    return box(classes="whole", border_shape=lambda *_: bars, stroke=color, stroke_width=width)


def caret(left, width, height, color):
    return box(classes="placed", left=left, top=0, width=width, height=height, background=color, border_shape=DOWN)


def ruled(color, pitch, width):
    """Upright rules, one at the end of every so many units."""
    return linear_gradient("to right", ("transparent", 0), ("transparent", f"{pitch - width}px"),
                           (color, f"{pitch - width}px"), (color, f"{pitch}px"), spread_method="repeat")


def draw_ladder(pen, attitude):
    """The horizon and rungs at ten degrees and more above and under it, each as high as a sphere has it."""
    pen.text_style(font_size=7, font_weight=700)
    pen.translate(0, attitude["pitch"] * BALL)
    pen.rotate(-attitude["roll"])
    pen.fill("white")
    pen.rect(-0.92 * BALL, -1.4, 1.84 * BALL, 2.8)
    pen.fill("#eaf4f8e6")
    for degrees in (10, 20, 30, 45, 60):
        half = BALL * (0.44 if degrees % 30 == 0 else 0.26)
        for y in (-BALL * math.sin(math.radians(degrees)), BALL * math.sin(math.radians(degrees))):
            pen.rect(-half, y - 0.9, 2 * half, 1.8)
            pen.text_align("left", "middle")
            pen.text(str(degrees), -half - 13, y - 0.8)
            pen.text(str(degrees), half + 3, y - 0.8)


def dial(readings):
    """All that lies over the globe, about its middle: the ladder, the two tapes with their needles, and the level."""
    pen = Graphics(2 * RIM, 2 * RIM)
    pen.no_stroke()
    pen.text_style(SANS)
    pen.translate(RIM, RIM)
    with pen.state(), pen.layer(clip=Path.circle(0, 0, BALL)):
        draw_ladder(pen, readings)

    for start, stop, color in readings["bands"]:
        with pen.state():
            pen.fill(color)
            pen.stroke("#2a3034")
            pen.stroke_width(0.9)
            pen.path(shapes.sector(start=f"{start}deg", end=f"{stop}deg", inner_radius=0.845, radius=BEZEL))
    pen.fill("#c6cfd3d9")
    for first in (150, -30):
        for step in range(11):
            draw_hand(pen, first + 6 * step, 0.84, 0.86 if step % 5 else 0.79)
    pen.fill("#f2f4f5")
    draw_hand(pen, 207 - 59 * readings["throttle"], 6, 0.8)
    draw_hand(pen, 28 - 61 * readings["g force"], 6, 0.8)

    for words, at, side, size, offset in readings["words"]:
        pen.fill("#e8edef" if size > 8 else "#b9c2c6")
        pen.text_on_path(pen.text_layout(words, font_size=size, letter_spacing=1.1),
                         shapes.circle(radius=0.94 * BEZEL), at, text_anchor="middle", side=side, baseline_shift=offset)
    pen.fill("#eaf4f8d9")
    heading = -readings["yaw"] / 4  # the letters turn a quarter as far as the ball
    for letter, bearing in zip("NESW", range(-90, 270, 90)):
        rim = shapes.sector(start=heading, end=heading + math.tau, inner_radius=1, radius=0.83 * BALL)
        words = pen.text_layout(letter, font_size=9, font_weight=700, letter_spacing=0.6)
        pen.text_on_path(words, rim, f"{bearing % 360 / 3.6}%", text_anchor="middle", side="auto", baseline_shift=2)

    pen.fill(GOLD)
    pen.polygon([(-18.4, -3.1), (0, 8.8), (18.4, -3.1), (16.7, -7.3), (0, 2.6), (-16.7, -7.3)])
    pen.rect(-46, -2.1, 18.4, 4.2)
    pen.rect(27.6, -2.1, 18.4, 4.2)
    return pen


def draw_hand(pen, bearing, width, inner, radius=BEZEL):
    """A thin wedge of a ring, so many degrees wide."""
    pen.path(shapes.sector(start=math.radians(bearing - width / 2), end=math.radians(bearing + width / 2),
                           inner_radius=inner, radius=radius))


def navball():
    """The ball in its bezel, windows for the speed and the heading, two switches, and what is left of the burn."""
    readings = INTERFACE["navball"]
    x, y = NAVBALL
    globe = shader(GLOBE, sky="#1180ac", zenith="#8ed4e8", ground="#8b5a2e", nadir="#5a3a1e",
                   yaw=readings["yaw"], pitch=readings["pitch"], roll=readings["roll"])
    window = dict(border_radius=4, background="#1c1e20", stroke="#9aa2a6", stroke_width=1.2)
    metal = linear_gradient("145deg", ("#c8cdd0", 0.1), ("#8b9296", 0.46), ("#5a6165", 0.9))
    left = shapes.sector(start="-72deg", end="0deg", inner_radius=1, radius=BEZEL + 16, x=x, y=y)
    return [
        disc(x, y, BEZEL, background=metal, stroke="#2a3034", stroke_width=1.2),
        disc(x, y, BALL + 5, background="#171b1e"),
        image(globe, classes="placed", left=x - BALL, top=y - BALL, width=2 * BALL, height=2 * BALL),
        image(dial(readings), classes="placed", left=x - RIM, top=y - RIM),
        box(text(readings["mode"], classes="lcd", font_size=11),
            text(readings["speed"], classes="lcd", color="#dceef2"),
            classes="placed window", left=x - 68, top=y - BEZEL - 6, width=136, height=38, padding_bottom=2, **window),
        row(text("HDG", font_size=10, color="#a9b4b8"), text(readings["heading"], classes="lcd", font_size=12),
            classes="placed window middle", left=x - 52, top=y + BEZEL - 8, width=104, height=24, gap=6, **window),
        box(classes="placed", left=x - 8, top=y - BEZEL - 9, width=16, height=10, background="#d7dde0",
            border_shape=DOWN),
        (box(text(name, font_size=10, font_weight=700), classes="placed centred", left=at, top=y - BEZEL + 4,
             width=40, height=20, border_radius=3, background=linear_gradient(top, bottom), stroke="#e8edef80",
             stroke_align="inside")
         for name, at, top, bottom in (("RCS", x - BEZEL - 6, "#97d067", "#73ac43"),
                                       ("SAS", x + BEZEL - 34, "#9bcdd4", "#77a9b0"))),
        filament(left, "#7fe33f", "#ebffda", 0.5),
        plate(("#a0a6aa", "#6e767b"),
              row(text(f"{INTERFACE['burn']['change']}m/s", color="#14181a"),
                  box(text("×", font_weight=700), classes="centred", width=13, height=13, border_radius=2,
                      background=TAB),
                  classes="window middle", height=20, gap=6),
              classes="placed", left=x + BEZEL + 18, top=y - BEZEL - 2, width=92, border_radius=3),
    ]


def part(glyph, count, fuel):
    """A part of a stage and how many there are of it, with the gauge of a tank beside it."""
    return row(
        plate(("#767f86", "#333a3f"), sign(glyph, 14),
              text(str(count), classes="placed bold", right=1, bottom=0, font_size=8, color="#f6d488"),
              classes="centred", position="relative", width=27, height=27, border_radius=2),
        fuel and box(
            box(classes="placed", left=1, top=1, width=94 * fuel, height=11,
                background=linear_gradient("#7a8214", "#666c0a")),
            text("LiquidFuel", font_size=9),
            classes="centred", position="relative", width=96, height=13, background="#14181b", stroke="#3b4147",
            stroke_align="inside"),
        classes="middle", gap=10,
    )


def stage(number, parts):
    return box(
        box(text(str(number), classes="bold", font_size=13),
            slashes([(5.7, 11.3), *((5.7 + 11.3 * index, 22.6) for index in range(5))], "#10101073", 3.4),
            classes="window", position="relative", width=58, height=25, padding_bottom=2,
            border_radius=2, background=TAB, overflow="hidden"),
        box((part(*each) for each in parts), gap=4, padding_left=4),
        gap=6,
    )


def tape(name, reading, top):
    """A ruled track and the caret that rides it."""
    return box(
        box(classes="placed", left=4, top=4, width=96, height=8, background=ruled("#6c767c", 6, 0.8)),
        text(name, classes="placed bold", left=4, top=1, font_size=8, color="#c7d0d5"),
        caret(6 + 84 * reading, 9, 8, TAB),
        classes="placed", left=168, top=top, width=106, height=16, border_radius=2, background="#1b1f22",
        stroke="#454c51", stroke_align="inside",
    )


def staging():
    """The stages still to burn down the left edge, over the key that lets one go and the two trims."""
    panel = INTERFACE["stage"]
    digits = (box(text(digit, classes="lcd", color="#16181a"), classes="window", width=13, height=17,
                  background=linear_gradient("#f2f2f2", "#bfbfbf")) for digit in panel["digits"])
    return box(
        box(classes="placed", left=0, top=512, width=528, height=288,
            background=linear_gradient("#0a0c104d", ("#0a0c109e", 0.35), "#0a0c10bd")),
        box((stage(**each) for each in INTERFACE["stages"]), classes="placed", left=14, top=528, gap=8),
        box(box(slashes([(11.3 * index, 5.7) for index in range(1, 13)], "#141414e6", 4), position="relative",
                height=9, background=HAZARD, overflow="hidden"),
            row(box(width=15, height=15, border_radius=7.5, background=ball("#e6fdd1", "#4caf50", "#2e6e33")),
                text("STAGE", classes="bold", font_size=9, flex_grow=1), row(digits, gap=2),
                classes="middle", flex_grow=1, gap=5, padding=(0, 6)),
            classes="placed", left=8, top=756, width=152, height=38, border_radius=3, overflow="hidden",
            background="#2a2e31", stroke="#4a5157", stroke_align="inside"),
        tape("ROLL", panel["roll"], 756),
        tape("YAW", panel["yaw"], 778),
        classes="whole", color="#f0f3f0",
    )


def draw_climb(pen, reading):
    """The dial of the vertical speed, about its middle."""
    pen.no_stroke()
    pen.text_style(SANS)
    pen.translate(38, 38)
    with pen.state():
        pen.fill(Gradient.radial(-7.4, -13.3, 52.3, [("#f2f4f5", 0), ("#d3d8db", 0.7), ("#9aa2a7", 1)]))
        pen.stroke("#33393e")
        pen.stroke_width(1.4)
        pen.circle(0, 0, 37)
    pen.fill("#3a4046")
    for index in range(13):
        draw_hand(pen, -125 + 20.8 * index, 2.2, 0.82 if index % 3 else 0.72, radius=34)
    pen.fill("#4a5157")
    pen.text_align("center", "middle")
    for words, x, y, size, weight in (("VERT", 15, -6, 6.5, 700), ("SPD", 15, 3, 6.5, 700), ("100", -5, -24, 6, 400),
                                      ("-100", -5, 24, 6, 400)):
        pen.text(words, x, y, font_size=size, font_weight=weight)
    pen.fill(GOLD)
    draw_hand(pen, -118 + 236 * reading, 4.4, 0, radius=31)
    pen.fill("#33393e")
    pen.circle(0, 0, 3.5)


def altimeter():
    """The height in whole kilometres, how deep in the air that is, and how fast it changes."""
    gauge = INTERFACE["altimeter"]
    figures = [(digit, "#101214", "#ffffff", "#bfbfbf") for digit in gauge["digits"]]
    figures.append((gauge["suffix"], "white", "#e05b4a", "#8e2a20"))
    climb = Graphics(76, 76)
    draw_climb(climb, gauge["vertical speed"])
    return plate(
        ("#a8afb4", "#4e565c"),
        box(classes="placed", left=0, top=0, width=11, height=82, background=HAZARD),
        (box(text(figure, classes="lcd", font_size=20, color=color), classes="placed window", left=18 + 28 * index,
             top=8, width=26, height=34, background=linear_gradient(top, bottom), stroke="#50585e",
             stroke_align="inside")
         for index, (figure, color, top, bottom) in enumerate(figures)),
        box(box(classes="placed", left=2, top=8, width=230, height=12, background=ruled("#e8f4fad9", 5, 0.9)),
            text(gauge["tape"], classes="placed bold", left=6, top=1, font_size=8, letter_spacing=1.4,
                 color="#eaf4fa"),
            caret(30 + 190 * gauge["depth"], 9, 8, "white"),
            classes="placed", left=18, top=48, width=238, height=22, stroke="#18333f", stroke_align="inside",
            background=linear_gradient("#2e6e9e", "#4e9cc8", "#1e4e72")),
        image(climb, classes="placed", left=262, top=4),
        classes="placed", left=430, top=6, width=356, height=82, overflow="hidden",
    )


def listing(rows, **declared):
    return box((row(text(name), text(value, classes="value"), classes="reading") for name, value in rows.items()),
               gap=5, **declared)


def heading(words):
    return box(text(words, font_weight=700, letter_spacing=0.2, color=ORANGE), classes="strip heading")


def vessel_card():
    """The card about the vessel: its name, what it is, how it flies, and what it can do."""
    card = INTERFACE["vessel"]
    return box(
        (box(text(words, classes="bold", font_size=size, color="#f4f4f5"), classes="strip", height=size + 12,
             background=ground)
         for words, size, ground in ((card["name"], 14, ORANGE), (card["tab"], 11, "#3a3a3e"))),
        heading(card["heading"]),
        row(box(width=34, height=40, border_shape=shapes.inscribed(shapes.regular_polygon(7, start="-78deg"),
                                                                  object_fit="fill"),
                background=linear_gradient("to bottom right", "#f7f7f8", "#b9bcc1"), stroke="#8a8e93"),
            listing(card["ship"], flex_grow=1), classes="middle", gap=8),
        (box(heading(words) if words else None, listing(rows)) for words, rows in card["sections"].items()),
        box(classes="strip", height=6, margin_top="auto", background="#9da1a6"),
        classes="placed", left=906, top=40, width=240, height=352, padding=(0, 8), gap=1, overflow="hidden",
        color="#2a2a2c", background="#e4e5e7",
    )


def clock():
    """How long the flight has lasted, and the keys of the clock."""
    return [
        box(text(INTERFACE["clock"], classes="lcd"), classes="placed window", left=18, top=14, width=200, height=28,
            border_radius=4, background="#26282cf0", stroke="#4a5157"),
        box(text("MET", classes="bold"), classes="placed centred", left=222, top=14, width=40, height=28,
            border_radius=4, background=linear_gradient("#707e89", "#3e4750")),
        row((box(sign(glyph, 10), classes="centred", width=24, height=24, border_radius=3,
                 background="#474f57") for glyph in INTERFACE["clock icons"]),
            classes="placed", left=272, top=16, gap=4, color="#8ce07a"),
    ]


def toolbar():
    keys = (plate(("#6e7b85", "#3e4750"), sign(glyph, 13), classes="centred", width=38,
                  height=38, border_radius=5) for glyph in INTERFACE["toolbar"])
    return box(keys, classes="placed", left=1156, top=34, gap=8)


def burn_card():
    """What the planned burn takes: the change in speed, how long it lasts, and when it begins."""
    burn = INTERFACE["burn"]
    return box(
        row(text("Δv", color="#9aa4aa"), text(burn["change"], classes="lcd", font_size=16),
            text("m/s", font_size=10, color=LCD + "cc"), align_items="baseline", gap=6),
        map(text, burn["lines"]),
        box(height=1, margin_top=2, background="#2c3238"),
        classes="placed", left=646, top=566, width=190, height=88, padding=(8, 9), gap=3, font_size=10.5,
        color="#e3d24a", background="#12181cdb", stroke="#3a4148",
    )


def draw_face(pen):
    """Two wide eyes and an open mouth under the glare of a visor."""
    pen.no_stroke()
    for x in (81, 103):
        pen.fill("#f4f4f0")
        pen.circle(x, 70.5, 7.5)
        pen.fill("#141414")
        pen.circle(x, 71.5, 3.2)
    pen.fill("#2e3a18")
    pen.path(shapes.sector(start="20deg", end="160deg", radius=12, x=92, y=91))
    pen.fill(Gradient.linear(54, 42, 130, 118, [("#bfe0d857", 0), ("#6e9a941a", 0.55), ("#2e4a4642", 1)]))
    pen.stroke("#e8ecea")
    pen.stroke_width(1.4)
    pen.path(shapes.sector(start="150deg", end="390deg", radius=38, x=92, y=80))


def pilot():
    """The pilot's portrait: a helmet over a green face, the shoulders of the suit, and a name."""
    return plate(
        ("#7f878c", "#454d53"),
        box(classes="placed", left=5, top=5, width=168, height=152,
            background=radial_gradient("#3e4a52", "#1a2126", at="50% 35%")),
        box(classes="placed", left=40, top=124, width=104, height=40, border_radius=26,
            background=linear_gradient("#e7e8e4", "#9aa0a2")),
        disc(92, 80, 46, background=ball("#ffffff", "#d3d8db", "#7c858b")),
        disc(92, 80, 32, background=ball("#9fc45c", "#7fa446", "#5f8330")),
        canvas(draw_face, classes="whole"),
        box(text(INTERFACE["crew"], color="#14181a"), classes="placed window", left=5, top=160, width=168, height=21,
            border_radius=2, background=linear_gradient("#9aa2a7", "#666e74")),
        classes="placed", left=986, top=594, width=178, height=186, border_radius=3, overflow="hidden",
    )


@sketch(size=SIZE, pixel_ratio=2, capture_at=6, tags=("Interfaces/Game", "Motion/Trajectories"))
class KspMapview:
    def setup(self):
        self.time = signal(0.0)
        return box(
            space(),
            planet(),
            (crossing(line, self.time) for line in MAP["crossings"]),
            filament(ORBITS["vessel"].path(), ORBIT, "#dcf7f5", 0.26, stroke_end=1,
                     transition="stroke_end 900ms quad-out", starting_style=dict(stroke_end=0)),
            on_the_map(),
            staging(),
            navball(),
            altimeter(),
            vessel_card(),
            box(clock(), toolbar(), classes="whole", color="#d3dbe0"),
            burn_card(),
            pilot(),
            box(classes="whole", background=radial_gradient(("#00000000", 0.5), "#0000004d")),  # a lens's falloff
            stylesheet=STYLESHEET,
        )

    def update(self):
        self.time.set(self.context.clock.time)
