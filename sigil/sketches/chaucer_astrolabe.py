"""An English astrolabe of 1326 in its case, set as Chaucer set it, beside the leaf that reads it.

The language is that of the object and its book: latten, beaten and
burnished, cut with a graver and lettered in Lombardic capitals, and a ruled
leaf of vellum written in brown ink with its headings in red. Every curve
on the plate is a circle, and each is the sphere seen from the south pole of
the sky upon the plane of the equator: the tropics, the horizon with the
circles of altitude above it, the azimuths, and the ring of the zodiac.

The rete rests first where Chaucer's stood on the 12th of March 1391, the
sun's degree on the circle of 25 degrees and a half, with the label laid
over it. Then a hand turns it through a day and rests again. The rule on the
back follows the sun, and the last column of the leaf says how high each
star stands, faint while it is under the earth.

EDIT THESE FIRST
  LATITUDE: the place the plate is cut for. Its circles, the hours and the heights all follow.
  REST, DAY: the seconds the instrument stands at Chaucer's moment, and those of the turn after it.
  SUN: the sun's degree of the zodiac, from the head of Aries.
  LATTEN: the brass, its three tones and how it takes the light.
"""

import json
from functools import partial
from math import acos, asin, atan2, cos, floor, hypot, pi, radians, sin, tan, tau
from pathlib import Path as File

import numpy as np

from sigil import Gradient, Graphics, Path, fills, motion, paths, shapes, sketch, use_time
from sigil.compositor import shader, stack
from sigil.elements import Shadow, box, canvas, grid, row, rule, span, text
from sigil.signals import computed

LATITUDE = radians(51 + 50 / 60)
OBLIQUITY = radians(23 + 50 / 60)
SUN = radians(1)
ALTITUDE = radians(25.5)
REST, DAY = 5, 26

DATA = File(__file__).with_suffix("")
SKY = json.loads((DATA / "sky.json").read_text(encoding="utf-8"))
WORDS = json.loads((DATA / "content.json").read_text(encoding="utf-8"))

CASE = 1132, 1416                       # the case, and where in it the pin stands
PIN = 566, 722
R = 470                                 # the Tropic of Capricorn, which is the edge of the plate
LIMB = 1.155 * R
BACK = 306                              # the radius of the back

INK, FADED, RED, BLUE = "#2b1d12", "#7a6549", "#a3271b", "#2b4a78"
CUT, GILT = "#201404", "#ffdc8b"
LOMBARDIC = "Luminari, Herculanum, serif"
BOOK = "Hoefler Text, Baskerville, Georgia, serif"


# The sphere upon the plate. A place is counted from the pin, across and down, and an angle clockwise from the right.

EQUATOR = tan((pi / 2 - OBLIQUITY) / 2) * R
ZODIAC = (R + EQUATOR**2 / R) / 2       # the radius of the ring of the zodiac, whose middle lies this far under the pin
ZODIAC_DOWN = R - ZODIAC
BAND, RIM, BAR = 0.085 * R, 0.044 * R, 0.036 * R


def polar(radius, angle):
    return radius * cos(angle), radius * sin(angle)


def seen(declination):
    """How far from the pin a declination lies."""
    return EQUATOR * tan((pi / 2 - declination) / 2)


def of_zodiac(longitude):
    """The right ascension and declination of a degree of the zodiac."""
    return atan2(cos(OBLIQUITY) * sin(longitude), cos(longitude)), asin(sin(OBLIQUITY) * sin(longitude))


def on_rete(ascension, declination):
    return polar(seen(declination), -ascension)


def altitude(declination, hour):
    """How high a declination stands, so far past the meridian."""
    return asin(sin(LATITUDE) * sin(declination) + cos(LATITUDE) * cos(declination) * cos(hour))


def almucantar(height):
    """The circle of one altitude, as x, y and a radius."""
    share = EQUATOR / (sin(LATITUDE) + sin(height))
    return 0, -share * cos(LATITUDE), share * cos(height)


def azimuth(turn):
    """The circle through the zenith that stands so far from east and west."""
    return EQUATOR * tan(turn) / cos(LATITUDE), EQUATOR * tan(LATITUDE), EQUATOR / (cos(LATITUDE) * cos(turn))


def unequal_hour(count):
    """The line of an hour of the night: a circle through the twelfths of the two tropics and of the equator."""
    def division(declination):
        setting = acos(-tan(LATITUDE) * tan(declination))
        return complex(*polar(seen(declination), setting + count * (tau - 2 * setting) / 12 - pi / 2))

    a, b, c = (division(declination) for declination in (OBLIQUITY, 0, -OBLIQUITY))
    way = (c - a) / (b - a)
    if abs(way.imag) < 1e-6:
        return Path.line(a.real, a.imag, c.real, c.imag)
    middle = a + (b - a) * (way - abs(way)**2) / (2j * way.imag)
    return Path.circle(middle.real, middle.imag, abs(a - middle))


SUN_ASCENSION, SUN_DECLINATION = of_zodiac(SUN)
CHAUCER = -acos((sin(ALTITUDE) - sin(LATITUDE) * sin(SUN_DECLINATION)) / (cos(LATITUDE) * cos(SUN_DECLINATION)))


# What the grounds share: a number by chance for a place, and those of a lattice blended between its points.
NOISE = """
fn hash(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let f = fract(p) * fract(p) * (3.0 - 2.0 * fract(p));
    return mix(mix(hash(i), hash(i + vec2<f32>(1.0, 0.0)), f.x),
               mix(hash(i + vec2<f32>(0.0, 1.0)), hash(i + 1.0), f.x), f.y);
}
"""


# Latten. One light stands at the upper left, whatever turns beneath it.

LATTEN = NOISE + """
// The beaten face: broad shallow dents.
fn beaten(q: vec2<f32>) -> f32 { return noise(q / 46.0) + 0.45 * noise(q / 19.0 + 7.0); }

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let sheet = sample(input0, uv).a;
    if (sheet < 0.004) { return vec4<f32>(0.0); }
    let p = uv / unit - params.pin;
    let c = cos(params.turn);
    let s = sin(params.turn);
    let q = vec2<f32>(c * p.x + s * p.y, c * p.y - s * p.x);
    let light = vec2<f32>(-0.6, -0.8);

    // How the edge falls away, how the face leans, and the lip a graver raises on the far side of its cut.
    let x = vec2<f32>(unit.x, 0.0);
    let y = vec2<f32>(0.0, unit.y);
    let rise = vec2<f32>(sample(input1, uv + x).a - sample(input1, uv - x).a,
                         sample(input1, uv + y).a - sample(input1, uv - y).a);
    let edge = -dot(rise, light) * params.rim;
    let dent = vec2<f32>(beaten(q + vec2<f32>(3.0, 0.0)) - beaten(q - vec2<f32>(3.0, 0.0)),
                         beaten(q + vec2<f32>(0.0, 3.0)) - beaten(q - vec2<f32>(0.0, 3.0)));
    let lean = dot(vec2<f32>(c * dent.x - s * dent.y, s * dent.x + c * dent.y), light);
    let cut = sample(input2, uv).a;
    let lip = max(sample(input2, uv + light * unit * 1.5).a - cut, 0.0);

    // The burnisher went round the pin, so light gathers in two fans across it, broken by its fine rings.
    let from_pin = length(q);
    let ring = noise(vec2<f32>(from_pin * 1.3, 3.0)) * 0.6 + noise(vec2<f32>(from_pin * 0.31, 9.0)) * 0.4;
    let across = dot(p / max(from_pin, 1.0), vec2<f32>(0.8, -0.6));
    let fans = pow(abs(across), 5.0) * smoothstep(20.0, 160.0, from_pin) * params.lathe * (0.7 + 0.6 * ring);
    let grain = noise(q * 0.9) * 0.55 + noise(q * vec2<f32>(1.9, 2.1)) * 0.45 - 0.5;
    let tarnish = smoothstep(0.45, 0.95, noise(q / 88.0 + 21.0) * 0.65 + noise(q / 23.0) * 0.35);

    let tone = clamp(params.level + dot(p, light) * 0.00022 + 0.24 * lean + 0.24 * fans
                     + 0.05 * (ring - 0.5) * params.lathe + 0.10 * grain - 0.10 * tarnish + 0.34 * edge, 0.0, 1.0);
    let dark = vec3<f32>(0.235, 0.145, 0.055);
    let body = vec3<f32>(0.625, 0.475, 0.205);
    let pale = vec3<f32>(1.0, 0.875, 0.575);
    var color = select(mix(body, pale, tone * 2.0 - 1.0), mix(dark, body, tone * 2.0), tone < 0.5);
    color += vec3<f32>(1.0, 0.93, 0.74) * (pow(max(edge, 0.0), 2.0) * 0.55 + lip * 0.30);
    color = mix(color, vec3<f32>(0.115, 0.068, 0.018), cut * 0.90);
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0) * sheet;
}
"""


def latten(sheet, cuts, *, level=0.5, rim=3.0, lathe=0.0, turn=0.0, pin=PIN):
    """A sheet of latten in the shape of one drawing, with another cut into it."""
    return shader(LATTEN, stack(sheet), stack(sheet).blurred(rim / 2), cuts,
                  level=level, rim=rim, lathe=lathe, turn=turn, pin=pin)


def piece(size, pin, draw, turn=0.0):
    """A drawing made about the pin and turned round it."""
    pen = Graphics(*size)
    pen.translate(*pin)
    pen.rotate(turn)
    pen.no_stroke()
    pen.fill(CUT)
    if isinstance(draw, Graphics):
        pen.draw(draw)
    else:
        draw(pen)
    return pen


# What a graver does.


def engrave(pen, path, width=1.3, depth=0.8, dash=None):
    with pen.state():
        pen.no_fill()
        pen.stroke((0, 0, 0, depth))
        pen.stroke_width(width)
        pen.stroke_dasharray(dash)
        pen.path(path)


def letter(pen, words, radius, angle, size, y=0, x=0, spacing=0.0, depth=0.95, family=LOMBARDIC):
    """Words round the pin with their heads outward, the middle of them at an angle and a radius."""
    pen.fill((0, 0, 0, depth))
    arc = shapes.sector(start=angle - pi / 2, end=angle + pi / 2, inner_radius=1, radius=radius - 0.34 * size, x=x, y=y)
    pen.text_on_path(pen.text_layout(words, font_family=family, font_size=size, letter_spacing=spacing), arc, "50%",
                     text_anchor="middle")


def scale(pen, count, inner, outer, width=1.0, depth=0.85, start=-pi / 2):
    engrave(pen, shapes.ticks(count, inner_radius=inner / outer, radius=outer, start=start), width, depth)


# The fore side: the limb and its throne, and the plate for Oxford within it.


def limb_sheet(pen):
    pen.path(paths.subtract(shapes.circle(radius=LIMB), shapes.circle(radius=1.004 * R)))
    throne = Path.from_svg("M -118 -531 C -92 -548, -96 -574, -70 -578 C -50 -581, -52 -606, -30 -612 "
                           "C -24 -640, 24 -640, 30 -612 C 52 -606, 50 -581, 70 -578 C 96 -574, 92 -548, 118 -531 Z")
    lobes = [shapes.circle(radius=9.5, x=11 * cos(turn), y=-576 + 11 * sin(turn)) for turn in np.arange(4) * pi / 2]
    rivets = [shapes.circle(radius=6, x=x, y=-556) for x in (-70, 70)]
    pen.path(paths.subtract(throne, *lobes, *rivets))


def limb_cuts(pen):
    for radius, width in ((LIMB - 4, 1.6), (1.082 * R, 1.6), (1.012 * R, 1.6), (LIMB - 21, 0.9)):
        engrave(pen, Path.circle(0, 0, radius), width)
    scale(pen, 360, LIMB - 12, LIMB - 4, 0.9)
    scale(pen, 72, LIMB - 21, LIMB - 4, 1.1)
    scale(pen, 36, 1.082 * R, LIMB - 4, 1.4)
    scale(pen, 24, 1.012 * R, 1.082 * R, 1.4, start=-pi / 2 + tau / 48)
    for degrees in range(5, 365, 10):
        turn = radians(degrees) - pi / 2
        letter(pen, str(degrees + 5), 1.0965 * R, turn, 10.5, spacing=0.6, family=BOOK)
    for index, hour in enumerate(SKY["letters"]):
        letter(pen, hour, 1.047 * R, radians(15 * (index + 1)) - pi / 2, 27)


def plate_cuts(pen):
    horizon = Path.circle(*almucantar(0))
    edge = Path.circle(0, 0, R)
    with pen.layer(clip=edge):
        with pen.layer(clip=paths.subtract(edge, horizon)):
            for count in range(1, 12):
                engrave(pen, unequal_hour(count), 1.3, 0.75)
            engrave(pen, Path.circle(*almucantar(radians(-18))), 1.5, 0.7, dash=(3, 5))
        for degrees in range(2, 90, 2):
            tenth = degrees % 10 == 0
            engrave(pen, Path.circle(*almucantar(radians(degrees))), 1.5 if tenth else 1.0, 0.95 if tenth else 0.62)
        with pen.layer(clip=horizon):
            for degrees in range(-75, 90, 15):
                engrave(pen, Path.circle(*azimuth(radians(degrees))), 1.4 if degrees == 0 else 1.0, 0.6)
        engrave(pen, Path.line(0, -R, 0, R), 1.6)
        engrave(pen, horizon, 2.6, 1)
        for radius in (EQUATOR, EQUATOR**2 / R, R - 3):
            engrave(pen, Path.circle(0, 0, radius), 2)
    for degrees in range(10, 90, 10):
        x, y, radius = almucantar(radians(degrees))
        pen.text(str(degrees), 4, y + radius - 2, font_family=BOOK, font_size=max(7, 13 - degrees / 10))
    for count, numeral in enumerate("I II III IIII V VI VII VIII IX X XI XII".split()):
        setting = acos(tan(LATITUDE) * tan(OBLIQUITY))
        letter(pen, numeral, R - 36, setting + (count + 0.5) * (tau - 2 * setting) / 12 - pi / 2, 14, spacing=1)


# The rete: a pierced sheet, with a pointer for every star, whose tip is the star.


def rooted(star):
    """The nearest metal to a star: the outer ring, the zodiac or a bar."""
    x, y = star
    out, away = hypot(x, y), hypot(x, y - ZODIAC_DOWN)
    ring, zodiac = (R - RIM / 2) / out, (ZODIAC - BAND / 2) / away
    metal = [(x * ring, y * ring), (x * zodiac, ZODIAC_DOWN + (y - ZODIAC_DOWN) * zodiac), (x, 0), (0, y)]
    return min(metal, key=lambda place: hypot(place[0] - x, place[1] - y))


def flame(star, side):
    """A Gothic pointer: a leaf at its root, bowed to one side and drawn out to the star."""
    root, tip = np.array(rooted(star)), np.array(star)
    run = tip - root
    length = hypot(*run)
    across = np.array([-run[1], run[0]]) / length
    along = np.linspace(0, 1, 40)[:, None]
    spine = root + run * along + across * side * 0.16 * length * np.sin(pi * along)
    width = min(1, length / 60) * (8 * (1 - along)**0.8 + 5 * np.exp(-((along - 0.3) / 0.12)**2)) + 0.9
    return Path.polygon(np.concatenate([spine + across * width, (spine - across * width)[::-1]]))


HOUND = shapes.rounded(Path.polygon([
    (0, 0), (18, -9), (12, -11), (9, -18), (13, -23), (27, -27), (36, -36), (47, -39), (52, -58), (64, -37), (80, -29),
    (104, -28), (108, 14), (84, 14), (62, 5), (46, 3), (26, 5), (20, 0), (34, -7), (22, -5)]), 4)
COLLAR = paths.union(Path.rect(80, -26, 2.5, 38), Path.rect(88, -26, 2.5, 38))


def hound(pen, star, path):
    """Part of the hound's head that bears the dog-star at the tip of its tongue, its neck in the outer ring."""
    with pen.state():
        pen.translate(*star)
        pen.rotate(radians(202))
        pen.scale(0.85)
        pen.path(path)


def foil(pen, y, lobes, radius):
    """Pierced rings about a middle, a Gothic foil."""
    with pen.state():
        pen.no_fill()
        pen.stroke(CUT)
        pen.stroke_width(0.2 * radius)
        for turn in np.arange(lobes) * tau / lobes - pi / 2:
            pen.circle(0.56 * radius * cos(turn), y + 0.56 * radius * sin(turn), 0.46 * radius)


def rete_sheet(pen, stars):
    ring = shapes.sector(inner_radius=1 - RIM / R, radius=R)
    zodiac = shapes.sector(inner_radius=1 - BAND / ZODIAC, radius=ZODIAC, y=ZODIAC_DOWN)
    bars = [Path.rect(-R + 4, -BAR / 2, 2 * R - 8, BAR), Path.rect(-BAR / 2, -R + 4, BAR, 2 * R - 8)]
    for part in (ring, zodiac, *bars, shapes.star(12, inner_radius=0.55, waist=0.16, radius=0.115 * R)):
        pen.path(part)
    foil(pen, -0.72 * R, 4, 0.11 * R)
    foil(pen, 0.66 * R, 3, 0.10 * R)
    for index, (entry, star) in enumerate(zip(SKY["stars"], stars)):
        if entry["name"] == "ALHABOR":
            hound(pen, star, HOUND)
        else:
            pen.path(flame(star, 1 if index % 2 else -1))


def almury_sheet(pen):
    """The almury: the tooth at the head of Capricorn, riveted on the ring with its point at the limb."""
    pen.path(Path.polygon([(0, 1.012 * R), (-0.052 * R, 0.925 * R), (-0.017 * R, 0.937 * R), (0, 0.90 * R),
                           (0.017 * R, 0.937 * R), (0.052 * R, 0.925 * R)]))


def rete_cuts(pen, stars):
    inner = ZODIAC - 11
    engrave(pen, Path.circle(0, ZODIAC_DOWN, inner), 1.1)
    engrave(pen, Path.circle(0, ZODIAC_DOWN, ZODIAC - BAND + 3), 0.9, 0.6)
    engrave(pen, Path.circle(0, 0, R - 3), 0.9, 0.6)

    def turn_of(degrees):
        x, y = on_rete(*of_zodiac(radians(degrees)))
        return atan2(y - ZODIAC_DOWN, x)

    marks = Path()
    for degrees in range(360):
        reach = BAND - 3 if degrees % 30 == 0 else 11 if degrees % 5 == 0 else 6
        for start, radius in ((marks.move_to, ZODIAC), (marks.line_to, ZODIAC - reach)):
            x, y = polar(radius, turn_of(degrees))
            start(x, y + ZODIAC_DOWN)
    engrave(pen, marks, 0.9, 0.85)
    for index, name in enumerate(SKY["signs"]):
        start, end = turn_of(30 * index), turn_of(30 * index + 30)
        if name == "GEMINI":                    # Alkab and Alnath have their tips in the middle of this sign
            name = "GEM   INI"
        letter(pen, name, ZODIAC - 11 - (BAND - 14) / 2, start - (start - end) % tau / 2, 18, y=ZODIAC_DOWN,
               spacing=1.2)
    for entry, star in zip(SKY["stars"], stars):
        letter(pen, entry["name"], R - RIM / 2 - 1, -radians(entry.get("written", entry["ra"])), 12.5, spacing=0.8)
        if entry["name"] == "ALHABOR":
            hound(pen, star, paths.union(shapes.circle(radius=2.6, x=34, y=-24), COLLAR))


# The back: a scale of altitude, the calendar beside the zodiac, and the shadow square.


def back_cuts(pen):
    for share in (0.985, 0.945, 0.885, 0.80, 0.715):
        engrave(pen, Path.circle(0, 0, share * BACK), 1.2)
    scale(pen, 360, 0.965 * BACK, 0.985 * BACK, 0.8)
    scale(pen, 72, 0.945 * BACK, 0.985 * BACK, 1)
    scale(pen, 36, 0.885 * BACK, 0.945 * BACK, 0.9, 0.6)
    for quarter in range(4):
        for tens in range(1, 10):
            height = 10 * (10 - tens if quarter % 2 else tens)
            letter(pen, str(height), 0.914 * BACK, radians(90 * quarter + 10 * tens - 5), 11, family=BOOK)

    def day_turn(day):
        return tau * day / 365 - pi / 2

    day = 0
    for month in SKY["months"]:
        spoke = [polar(share * BACK, day_turn(day)) for share in (0.80, 0.885)]
        engrave(pen, Path.line(*spoke[0], *spoke[1]))
        letter(pen, month["name"], 0.843 * BACK, day_turn(day + month["days"] / 2), 15, spacing=1)
        day += month["days"]
    for index, name in enumerate(SKY["signs"]):
        start = 31 + 28 + 11.5 + index * 365 / 12          # the sun enters Aries on the 12th of March
        spoke = [polar(share * BACK, day_turn(start)) for share in (0.715, 0.80)]
        engrave(pen, Path.line(*spoke[0], *spoke[1]))
        letter(pen, name[:3], 0.758 * BACK, day_turn(start + 365 / 24), 14, spacing=1)

    side = 0.46 * BACK
    engrave(pen, Path.rect(-side, 0, 2 * side, side), 1.6)
    engrave(pen, Path.rect(-side + 26, 0, 2 * side - 52, side - 26), 1)
    engrave(pen, Path.line(0, -0.715 * BACK, 0, side), 1.2)
    engrave(pen, Path.line(-0.885 * BACK, 0, 0.885 * BACK, 0), 1.2)
    for part in range(1, 12):
        along, reach = side * part / 12, 26 if part % 3 == 0 else 12
        for x0, y0, x1, y1 in ((-side, along, reach - side, along), (side, along, side - reach, along),
                               (-along, side, -along, side - reach), (along, side, along, side - reach)):
            engrave(pen, Path.line(x0, y0, x1, y1), 1)
    pen.text_align("center")
    for x, words in ((13 - side / 2, WORDS["back"]["umbraRecta"]), (side / 2 - 13, WORDS["back"]["umbraVersa"])):
        pen.text(words, x, 64, font_family=LOMBARDIC, font_size=12.5)


def rule_sheet(pen):
    """The rule of the back, whose edges that read lie on one line through the pin, with a sight on each arm."""
    reach = 0.985 * BACK
    for _ in range(2):
        pen.path(Path.polygon([(0, 0), (reach, 0), (reach - 16, 11), (0, 11)]))
        pen.rect(0.66 * BACK, -7, 9, 25, 2)
        pen.rotate(pi)
    pen.circle(0, 0, 20)


def label_sheet(pen):
    """The label, whose edge that reads runs from the pin through the sun's degree into the limb."""
    pen.path(Path.polygon([(0, 0), (LIMB - 2, 0), (LIMB - 26, -13), (30, -17), (0, -17)]))
    pen.circle(0, 0, 25)


def pin_sheet(pen):
    """The pin, and through it the wedge that is called the horse."""
    pen.circle(0, 0, 13)
    pen.path(Path.polygon([(-26, -3), (22, -6), (27, 0), (22, 6), (-26, 3)]))


def label_cuts(pen):
    engrave(pen, Path.line(34, -4, LIMB - 24, -4), 0.9, 0.6)
    for declination in range(-20, 61, 10):
        radius = seen(radians(declination))
        engrave(pen, Path.line(radius, 0, radius, -13), 1, 0.8)


def stud(pen, x, y, radius):
    """A gilt boss under the one light."""
    pen.no_stroke()
    pen.fill("#1c1204b0")
    pen.circle(x + 1.2, y + 1.8, radius + 1.2)
    pen.fill(Gradient.radial(x, y, radius, [("#fffbe6", 0), (GILT, 0.35), ("#a9792c", 0.85), ("#5e3d12", 1)],
                             focus=(x - 0.4 * radius, y - 0.45 * radius)))
    pen.circle(x, y, radius)


def sunshine(pen, x, y, turn):
    """The sun in its degree: white silver over the brass, the label too, whose edge runs through its middle."""
    with pen.state():
        pen.translate(PIN[0] + x, PIN[1] + y)
        pen.rotate(turn)
        with pen.layer(blur=9):
            pen.no_stroke()
            pen.fill("#fff3c4b0")
            pen.circle(0, 0, 22)
        with pen.layer(shadow=(3, 4, 5, CAST)):
            pen.stroke("#3a1206")
            pen.stroke_width(1.6)
            pen.fill(Gradient.radial(0, 0, 32, [("#ffffff", 0.25), ("#efe0b4", 1)]))
            pen.path(shapes.star(12, inner_radius=0.36, waist=0.16, radius=32))


NOTHING = Graphics(1, 1)
CAST = "#120a02c8"


def fore_side(hour):
    """The instrument in its case: what stands still in one drawing, and what a hand turns in another over it."""
    stars = [on_rete(radians(entry["ra"]), radians(entry["dec"])) for entry in SKY["stars"]]
    plate = latten(piece(CASE, PIN, lambda pen: pen.circle(0, 0, 1.02 * R)), piece(CASE, PIN, plate_cuts),
                   level=0.40, lathe=0.8)
    limb = latten(piece(CASE, PIN, limb_sheet), piece(CASE, PIN, limb_cuts), level=0.50, lathe=1, rim=5)
    sheet, cuts = (piece(CASE, (0, 0), partial(draw, stars=stars)) for draw in (rete_sheet, rete_cuts))
    tooth = piece(CASE, (0, 0), almury_sheet)
    label, marks = piece(CASE, (0, 0), label_sheet), piece(CASE, (0, 0), label_cuts)
    pin = latten(piece(CASE, PIN, pin_sheet, radians(-28)), NOTHING, level=0.72)

    def still(pen):
        with pen.layer(shadow=(16, 26, 60, "#000000e0")):
            shackle(pen)
            pen.image(plate, 0, 0, *CASE)
        with pen.layer(clip=Path.circle(*PIN, R)):
            pen.no_fill()
            pen.stroke("#a3271bc0")
            pen.stroke_width(1.8)
            x, y, radius = almucantar(ALTITUDE)
            pen.circle(PIN[0] + x, PIN[1] + y, radius)
        with pen.layer(shadow=(4, 6, 9, CAST)):
            pen.image(limb, 0, 0, *CASE)

    def turning(pen):
        turn = hour() + SUN_ASCENSION - pi / 2
        with pen.layer(clip=Path.circle(*PIN, 1.004 * R)), pen.layer(shadow=(8, 11, 13, CAST)):
            rete = latten(piece(CASE, PIN, sheet, turn), piece(CASE, PIN, cuts, turn), level=0.60, rim=4, turn=turn)
            pen.image(rete, 0, 0, *CASE)
        with pen.layer(shadow=(3, 4, 5, CAST)):
            almury = latten(piece(CASE, PIN, tooth, turn), NOTHING, level=0.78, rim=4, turn=turn)
            pen.image(almury, 0, 0, *CASE)
        for entry, star in zip(SKY["stars"], stars):
            x, y = turned(star, turn)
            stud(pen, PIN[0] + x, PIN[1] + y, entry.get("tip", 5.5))
        aim = hour() - pi / 2
        with pen.layer(shadow=(7, 10, 9, CAST)):
            laid = latten(piece(CASE, PIN, label, aim), piece(CASE, PIN, marks, aim), level=0.70, turn=aim)
            pen.image(laid, 0, 0, *CASE)
        with pen.layer(shadow=(3, 4, 5, CAST)):
            pen.image(pin, 0, 0, *CASE)
        sunshine(pen, *turned(on_rete(SUN_ASCENSION, SUN_DECLINATION), turn), turn)

    return canvas(still, classes="whole"), canvas(turning, classes="whole")


def turned(place, turn):
    x, y = place
    return x * cos(turn) - y * sin(turn), x * sin(turn) + y * cos(turn)


def shackle(pen):
    """The ring the instrument hangs by, through the head of its throne."""
    ring = piece(CASE, PIN, lambda draw: draw.path(shapes.sector(inner_radius=0.72, radius=40, y=-654)))
    pen.image(latten(ring, NOTHING, level=0.58, rim=7), 0, 0, *CASE)


def back_side(height):
    """The back, its rule laid to a height."""
    size, pin = (2 * BACK + 20, 2 * BACK + 20), (BACK + 10, BACK + 10)
    disc = latten(piece(size, pin, lambda pen: pen.circle(0, 0, BACK)), piece(size, pin, back_cuts),
                  level=0.46, lathe=1, rim=5, pin=pin)
    arm = piece(size, (0, 0), rule_sheet)

    def still(pen):
        with pen.layer(shadow=(5, 8, 16, "#3a240c90")):
            pen.image(disc, 0, 0, *size)

    def turning(pen):
        turn = -max(height(), 0)
        with pen.layer(shadow=(5, 7, 8, CAST)):
            pen.image(latten(piece(size, pin, arm, turn), NOTHING, level=0.66, turn=turn, pin=pin), 0, 0, *size)
        stud(pen, *pin, 8)

    return box(canvas(still, classes="whole"), canvas(turning, classes="whole"),
               position="relative", width=size[0], height=size[1], flex_shrink=0)


# The leaf.

VELLUM = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let cloud = noise(p / 310.0) * 0.5 + noise(p / 97.0) * 0.3 + noise(p / 31.0) * 0.2;
    let vein = pow(1.0 - abs(noise(p / vec2<f32>(150.0, 210.0) + noise(p / 60.0) * 0.6 + 4.0) * 2.0 - 1.0), 14.0);
    let cell = floor(p / 5.0);
    let pore = step(0.93, hash(cell)) * smoothstep(1.5, 0.3, length(fract(p / 5.0) * 5.0 - 2.5))
        * smoothstep(0.45, 0.75, noise(p / 120.0 + 9.0));
    let away = min(min(uv.x, 1.0 - uv.x) * 1.5, min(uv.y, 1.0 - uv.y));
    let color = mix(vec3<f32>(0.955, 0.922, 0.848), vec3<f32>(0.915, 0.868, 0.770), cloud)
        - vec3<f32>(0.05, 0.07, 0.10) * vein * 0.3 - vec3<f32>(0.10, 0.12, 0.14) * pore * 0.6
        - vec3<f32>(0.10, 0.13, 0.17) * exp(-away * 60.0) + (hash(p) - 0.5) * 0.014;
    return vec4<f32>(color, 1.0);
}
"""
VELVET = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = floor(uv * frame.resolution / frame.pixel_ratio);
    let pool = exp(-2.6 * pow(length((uv - vec2<f32>(0.44, 0.36)) * vec2<f32>(1.0, 1.2)), 1.6));
    let nap = hash(p) * 0.5 + hash(floor(p / vec2<f32>(1.0, 3.0))) * 0.5 - 0.5;
    let cloth = mix(vec3<f32>(0.018, 0.021, 0.036), vec3<f32>(0.115, 0.145, 0.225), pool);
    return vec4<f32>(cloth * (1.0 + 0.28 * nap), 1.0);
}
"""

STYLESHEET = [
    rule(":root", background=shader(VELLUM), color=INK, font_family=BOOK, font_size=20, line_height=1.28),
    rule("text", flex_shrink=0),
    rule(".whole", position="absolute", inset=0),
    rule(".placed", position="absolute"),
    rule(".case", left=56, top=140, width=CASE[0], height=CASE[1], background=shader(VELVET), border_radius=3,
         box_shadow=[Shadow(0, 2, 5, color="#2b1d1280"), Shadow(0, 0, 40, color="#000000c0", inset=True)]),
    rule(".masthead", font_family=LOMBARDIC, font_size=42, letter_spacing=3, line_height=1),
    rule(".heading", font_family=LOMBARDIC, font_size=24, letter_spacing=1.6, color=RED, line_height=1.1),
    rule(".under", font_style="italic", color=FADED),
    rule(".red", color=RED),
    rule(".caption", left=56, width=CASE[0], text_align="center", font_style="italic", color="#d8c79c"),
    rule(".small", font_size=17),
    rule(".end", text_align="right"),
    rule(".line", height=1, background="#8a5a3c70"),
    rule(".bound", top=0, bottom=0, width=1, background="#8a5a3c48"),
]


def headed(name, *content, under=None, **declared):
    """What stands under a heading of the leaf; ``under`` is the line beneath that, where it changes."""
    words = WORDS[name]
    return box(text(words["title"], classes="heading"),
               text(words["subtitle"] if under is None else under, classes="under small"),
               box(classes="line", margin=(4, 0, 8)), *content, gap=6, **declared)


def degrees(angle):
    """An angle in degrees and minutes."""
    whole, minutes = divmod(round(abs(angle) * 60 * 180 / pi), 60)
    return whole, minutes


def clock(hour):
    """The hours and minutes of the day at an hour angle."""
    return divmod(round((hour / tau + 0.5) % 1 * 1440) % 1440, 60)


def ensample():
    """Chaucer's own words, and what he read reckoned again."""
    words, (hours, minutes) = WORDS["chaucer"], clock(CHAUCER)
    found = {"declination": f"{SUN_DECLINATION * 180 / pi:+.2f}°", "hourAngle": f"{-CHAUCER * 180 / pi:.2f}° east",
             "time": f"{hours}:{minutes:02d}"}
    first, rest = words["quote"][0], words["quote"][1:]
    initial = span(first.upper(), initial_letter=3, color=BLUE, font_family=LOMBARDIC, font_style="normal")
    return headed("chaucer", text([initial, rest], font_style="italic"),
                  (text(line.format(**found)) for line in words["reading"]),
                  text(words["gloss"], classes="red", font_style="italic"))


def provenance():
    return headed("provenance", (row(text(line["key"], classes="red small", width=78),
                                     text(line["value"], flex_grow=1, flex_basis=0, text_wrap="pretty"), gap=12)
                                 for line in WORDS["provenance"]["rows"]))


def star_table(hour):
    """The twelve stars, and how high each stands now, faint while it is under the earth."""
    def line(entry):
        ascension, declination = radians(entry["ra"]), radians(entry["dec"])
        height = computed(lambda: altitude(declination, hour() + SUN_ASCENSION - ascension))
        now = computed(lambda: "{}° {:02d}′".format(*degrees(height())) if height() >= 0 else "under the erthe")
        figures = f"{entry['ra']:.2f}°", f"{entry['dec']:+.2f}°".replace("-", "−"), f"{seen(declination) / R:.3f}"
        return [text(entry["name"], font_family=LOMBARDIC, letter_spacing=1),
                text(entry["modern"], font_style="italic"),
                *(text(figure, classes="end") for figure in figures),
                text(now, classes="end", color=computed(lambda: RED if height() >= 0 else "#7a654990"))]

    heads = [text(words, classes=["red", "small", {"end": index > 1}]) for index, words in
             enumerate([*WORDS["stars"]["heads"], "heighte now"])]
    return grid(heads, (line(entry) for entry in SKY["stars"]), grid_template_columns="230px 200px 1fr 1fr 1fr 1.5fr",
                font_variant_numeric="tabular-nums lining-nums", row_gap=0, grid_auto_rows="40px", align_items="center",
                background=fills.stripes(("transparent", 39), ("#8a5a3c38", 1), angle="0deg"))


@sketch(size=(2400, 1600), capture_at=2, tags=("Data/Astronomy", "Studies/Science"))
def chaucer_astrolabe():
    time = use_time()
    beat = computed(lambda: time() % (REST + DAY))
    hour = computed(lambda: CHAUCER + tau * motion.tween(beat(), 0, 1, DAY, delay=REST, easing="sine-in-out"))
    height = computed(lambda: altitude(SUN_DECLINATION, hour()))

    def pointed():
        hours, minutes = clock(hour())
        letter = SKY["letters"][floor((hour() / tau * 24 + 0.5) % 24) - 1]
        half = "before" if hours < 12 else "after"
        return f"the label on {letter} · {hours % 12 or 12}:{minutes:02d} of the clokke, {half} noon"

    def taken():
        if height() < 0:
            return "the sonne is under the erthe, and the rule lieth level"
        return "the altitude taken with the rule: {} degrees and {} minutes".format(*degrees(height()))

    masthead, front = WORDS["masthead"], WORDS["front"]
    return box(
        box(text(masthead["title"], classes="masthead"), text(masthead["subtitle"], classes="under red", font_size=24),
            classes="placed", left=60, top=38, gap=8),
        box(fore_side(hour), classes="placed case"),
        box(classes="placed line", left=60, right=60, top=126),
        text(computed(lambda: front["set" if beat() <= REST else "turned"]), classes="placed caption", top=1476),
        text(computed(pointed), classes="placed caption", top=1506, color=GILT, font_size=22),
        (box(classes="placed bound", left=left) for left in (1216, 1221, 2354, 2359)),
        row(headed("back", back_side(height), under=computed(taken), width=632),
            box(ensample(), provenance(), gap=26, flex_grow=1, flex_basis=0),
            classes="placed", left=1236, top=140, width=1104, gap=28, align_items="flex-start"),
        headed("stars", star_table(hour), classes="placed", left=1236, top=946, width=1104),
        stylesheet=STYLESHEET,
    )
