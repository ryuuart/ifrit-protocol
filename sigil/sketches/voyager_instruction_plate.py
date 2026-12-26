"""The cover of the Voyager record, etched in a gold mirror on black cloth, and beside it a sheet that reads it.

Nothing on the cover is written in words. It gives one unit, the time a hydrogen atom takes to change its state, and
every other mark is a count of that unit in two digits, a stroke for 1 and a dash for 0. The program does that sum: it
divides each time by the unit, keeps as many digits as the cover has, and cuts them. So the code round the record is
the 33 digits of a turn of 3.6 seconds, that under its side view the 43 digits of one side, that under the signal the
24 digits of one line of a picture, and the map is fourteen pulsars, each in its own direction from the sun, as far
out as it was thought to be, with its period written along its spoke.

The cover is a sheet of metal scrubbed one way and plated with gold, and it is lit as one. It is a mirror, so it is
dark where the cloth and the camera are mirrored in it and bright where the lamp is, and because the scratches of the
scrubbing all run one way the lamp is drawn out across them. The floor of an etched line is rough and mirrors nothing:
it scatters what falls on it, so a line is light on the dark of the plate and quiet on the bright of it.

First the plate is made, as an etcher makes one: it is scrubbed, a ground is flowed over it and the setting-out is
scribed there, the lines are opened at one even speed in the order in which they are read, the acid bites what is
open, and the ground is washed off. From then on the sheet reads it, one instruction after another: the unit, the
groove, the picture, the place. The lamp goes to what is being read. The headings of the sheet are drawn as on an
engineer's diagram, and its workings are typed.

EDIT THESE FIRST
  HYDROGEN: how often a second the unit goes by. Every number on the cover follows it.
  TURN, SCAN, SIDE: the times the cover gives, in seconds, and how many digits of each it keeps before the noughts.
  PULSARS: name, direction in degrees from the middle of the galaxy, distance in parsecs, and period in seconds.
  RECORD, SIGNAL, FRAMES, MAP, ATOM: where each drawing stands, in hundredths of the plate's radius from its middle.
  LAY: which way the plate was scrubbed, in degrees. The lamp is drawn out across it.
  MAKING, STAGE: when each step of the making begins and ends, and how long one instruction is read.
"""

from math import cos, pi, radians, sin, sqrt, tau

import numpy as np

from sigil import Graphics, sketch, use_time
from sigil.compositor import shader
from sigil.elements import box, canvas
from sigil.signals import computed

WIDTH, HEIGHT = 2100, 1460
RADIUS, MIDDLE = 575, (660, 795)                # of the plate, on the cloth
SHEET = (1280, 132, 682, 1208)                  # the sheet beside it
CENTIMETRES = 15.25                             # the radius of a twelve-inch record's cover

HYDROGEN = 1_420_405_752
TURN, SCAN, SIDE = (3.6, 14), (0.00834, 12), (53.8 * 60, 9)
LINES = 512                                     # of one picture

PULSARS = [
    ("1642-03", 14.11, 320, 0.3876887792), ("1929+10", 47.38, 81, 0.2265170382), ("1933+16", 52.44, 3400, 0.3587354200),
    ("2016+28", 68.10, 280, 0.5579533903), ("2217+47", 98.38, 850, 0.5384673780), ("0329+54", 145.00, 570, 0.7145186427),
    ("0525+21", 183.86, 980, 3.7454907997), ("0531+21", 184.56, 1500, 0.0331296448), ("0823+26", 196.96, 160, 0.5306595992),
    ("0950+08", 228.91, 120, 0.2530650432), ("0833-45", 263.55, 1300, 0.0892187481), ("1240-64", 302.05, 4700, 0.3880000002),
    ("1451-68", 313.87, 160, 0.2633767643), ("1727-47", 342.57, 2300, 0.8296830003),
]
PARSECS = 100                                   # to a hundredth of the radius
# Digits set beside their spoke, and how far: two pulsars stand almost behind one another, and one is at the plate's edge.
BESIDE = {"0525+21": 0.8, "0531+21": -0.8, "1240-64": 0.9}

RECORD, SIGNAL, FRAMES, MAP, ATOM = (-48.8, -40.8), (-3.5, -57.0), (19.6, -13.7), (-39.8, 48.8), (27.5, 73.0)
LAY = 34
LINE, FINE, HEAVY = 0.36, 0.24, 0.62            # how wide the lines are, in hundredths of the radius

MAKING = {"SCRUB": (0.0, 1.8), "GROUND": (1.7, 3.0), "SET OUT": (2.7, 4.2), "OPEN": (3.0, 8.4), "BITE": (8.4, 10.6), "WASH": (10.4, 12.0)}
MADE, STAGE = MAKING["WASH"][1], 6.0
WHERE = [(36, 73), (-46, -28), (28, -22), (-28, 46)]     # what each instruction is about, on the plate

LAMP, GOLD, ROOM = "#fff4dc", "#ffcf62", "#2e211a"
STOCK, INK, QUIET, RED, BLUE = "#e9e6dc", "#1d1f20", "#6b6b66", "#c23a22", "#1f5673"
WHITE, GREY = "#e8e4d8", "#8c8b84"
LETTERED, TYPED = "Futura, Helvetica Neue", "Andale Mono, Menlo"

METAL = """
fn bell(x: f32) -> f32 { return exp(-x * x); }
fn linear(color: vec4<f32>) -> vec3<f32> { return pow(color.rgb, vec3<f32>(2.2)); }

// What the plate mirrors at a place of the dark room: a lamp behind a creased cloth, drawn out across the scratches.
fn room(at: vec2<f32>, spread: f32) -> f32 {
    let from_lamp = at - params.lamp.xy;
    let along = dot(from_lamp, params.lay);
    let across = dot(from_lamp, vec2<f32>(-params.lay.y, params.lay.x));
    let cloth = 0.16 + 0.95 * smoothstep(0.25, 0.80, 0.62 * noise(at * 2.6 + 7.0) + 0.38 * noise(at * 6.1));
    let light = 0.52 * bell(along / 0.36) * bell(across / (0.55 + spread)) * cloth + 0.35 * bell(along / 0.09) * bell(across / (0.25 + 0.6 * spread));
    // The camera stands over the middle, and is dark.
    return light * (1.0 - 0.80 * bell(length(at) / 0.24)) + 0.004 + 0.012 * noise(at * 3.1 + 40.0);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let texel = 1.0 / frame.resolution;
    let q = uv * 2.0 - 1.0;
    let r = length(q);
    let edge = clamp((1.0 - r) / (2.0 * texel.x), 0.0, 1.0);
    if edge <= 0.0 { return vec4<f32>(0.0); }
    let out = q / max(r, 0.0001);
    let across = vec2<f32>(-params.lay.y, params.lay.x);

    // How far each step of the making has come here: it goes over the plate from one side to the other.
    let front = dot(q, across) * 0.5 + 0.5 + 0.10 * (noise(q * 3.0) - 0.5);
    let scrubbed = smoothstep(0.0, 0.10, params.scrub * 1.2 - (dot(q, params.lay) * 0.5 + 0.5));
    let ground = smoothstep(0.0, 0.02, params.ground * 1.3 - 0.1 - front) * (1.0 - smoothstep(0.0, 0.03, params.wash * 1.3 - 0.1 - front));
    let acid = smoothstep(0.0, 0.03, params.bite * 6.0 - front) * (1.0 - smoothstep(0.0, 0.03, params.bite * 6.0 - 4.8 - front));
    let bitten = smoothstep(0.10, 0.85, params.bite);

    let lamp = linear(params.lamp_color);
    let gold = linear(params.gold);
    let art = sample(input0, uv);
    let turn = art.g / max(art.r, 0.01);
    let opened = art.r * step(turn, params.open);
    let left = sample(input0, uv - vec2<f32>(texel.x, 0.0)).r - sample(input0, uv + vec2<f32>(texel.x, 0.0)).r;
    let up = sample(input0, uv - vec2<f32>(0.0, texel.y)).r - sample(input0, uv + vec2<f32>(0.0, texel.y)).r;
    let wall = vec2<f32>(left, up) * step(0.02, opened);

    // A sheet is never quite flat, is drawn in round its eyelet, and is rolled over at its rim.
    var leans = 0.34 * vec2<f32>(noise(q * 1.9 + 3.0) - 0.5, noise(q * 2.2 + 11.0) - 0.5);
    leans += 0.05 * vec2<f32>(noise(q * 9.0 + 5.0) - 0.5, noise(q * 9.0 + 19.0) - 0.5);
    leans -= out * 0.42 * exp(-max(r - 0.042, 0.0) / 0.055);
    let rim = smoothstep(0.988, 0.999, r);
    leans += out * rim * 1.1;

    // Each scratch is a groove with a lean of its own, across the way it runs.
    let scratch = sample(input1, uv);
    let tilt = (scratch.r - 0.5) * 2.0 * scrubbed * (1.0 - ground);
    let mirrored = q * 0.92 + leans + across * tilt * 0.9;
    let seen = room(mirrored + params.lay * scratch.g * 0.30 * scrubbed * (1.0 - ground), 0.75 * scrubbed);
    var light = seen * lamp * gold * (1.0 + 0.2 * seen) + linear(params.room) * gold;
    light += lamp * gold * scratch.b * scrubbed * (1.0 - ground) * (0.22 + 0.6 * seen);

    // The ground is a brown varnish: the metal is seen twice through it, and the lamp once upon it.
    let thick = 0.8 + 0.5 * noise(q * vec2<f32>(3.0, 14.0)) + 0.25 * noise(q * 40.0);
    let varnish = light * exp(-vec3<f32>(0.9, 2.1, 4.2) * thick * 0.55) + lamp * room(q * 0.92 + 0.5 * leans, 0.0) * 0.05;
    let scribed = art.b * smoothstep(0.0, 0.05, params.guides * 1.6 - r);
    light = mix(light, mix(varnish, vec3<f32>(0.62, 0.40, 0.16), scribed * 0.55), ground * (1.0 - opened));

    // What is opened is scraped bare, and brightest where the point has just been.
    let point = exp(-max(params.open - turn, 0.0) / 0.012) * step(params.open, 0.999);
    light = mix(light, light + gold * lamp * (0.16 + 1.2 * point), opened * ground * (1.0 - bitten));

    // The floor of a line scatters: it is as light as the lamps that reach it, and from every side the same.
    let near = bell(length(q - params.reads.xy) / 0.42) * params.reads.z;
    let falls = 0.62 + 0.55 * near + 0.18 * dot(q, vec2<f32>(0.6, -0.6));
    let rough = 0.86 + 0.28 * chance(floor(uv * frame.resolution / 1.5));
    let floor_light = vec3<f32>(2.0, 1.32, 0.50) * lamp * falls * rough;
    let depth = opened * bitten;
    light = mix(light, floor_light, smoothstep(0.15, 0.75, depth));
    let toward = dot(wall, normalize(params.lamp.xy + vec2<f32>(0.5, -0.6))) * bitten;
    light = light * (1.0 - 0.75 * clamp(toward, 0.0, 1.0)) + gold * 0.45 * clamp(-toward, 0.0, 1.0);

    // The acid is a thin brown pool that rocks in its tray.
    let rock = vec2<f32>(0.35 * sin(frame.time * 2.1), 0.5 * frame.time);
    let pool = vec2<f32>(noise(q * vec2<f32>(4.0, 9.0) + rock) - 0.5, noise(q * vec2<f32>(5.0, 11.0) - rock.yx + 31.0) - 0.5);
    let glance = room(q * 0.8 + pool * 1.6, 0.0) * (0.15 + 1.3 * smoothstep(0.10, 0.26, length(pool)));
    light = mix(light, light * vec3<f32>(0.80, 0.50, 0.20) + vec3<f32>(0.28, 0.17, 0.06) * glance + vec3<f32>(0.02, 0.008, 0.002), acid);

    // An eyelet is turned and pressed in at the middle.
    if r < 0.047 {
        let step_in = (r - 0.021) / 0.021;
        let turned = out * sin(clamp(step_in, 0.0, 1.0) * 9.4) * 0.7;
        var ring = gold * lamp * (0.06 + 1.1 * bell(length(turned - 0.55 * normalize(vec2<f32>(0.7, -0.6))) / 0.55)
                   + 0.7 * bell(length(turned + 0.60 * normalize(vec2<f32>(0.7, -0.6))) / 0.35));
        ring = mix(ring, vec3<f32>(0.0), smoothstep(0.041, 0.044, r) * 0.85);
        let inside = 1.0 - smoothstep(0.019, 0.022, r);
        let bore = gold * 0.5 * smoothstep(0.013, 0.019, r) * smoothstep(0.0, 0.9, dot(out, normalize(vec2<f32>(-0.7, 0.6))));
        ring = mix(ring, bore + 0.002, inside);
        light = mix(ring, light, smoothstep(0.044, 0.047, r));
    }
    // The rolled edge has the lamp in it on the side it stands, and lies in its own shade on the other.
    light += lamp * gold * rim * 1.9 * pow(max(dot(out, normalize(vec2<f32>(0.75, -0.55))), 0.0), 3.0);
    light *= 1.0 - 0.6 * rim * max(dot(out, normalize(vec2<f32>(-0.4, 0.9))), 0.0);
    let film = 1.0 - exp(-1.55 * light);
    return vec4<f32>(pow(film, vec3<f32>(1.0 / 2.2)), 1.0) * edge;
}
"""

CLOTH = """
fn soft_disc(p: vec2<f32>, middle: vec2<f32>, radius: f32, blur: f32) -> f32 { return smoothstep(blur, -blur, length(p - middle) - radius); }
fn soft_sheet(p: vec2<f32>, corner: vec2<f32>, size: vec2<f32>, blur: f32) -> f32 {
    let away = abs(p - corner - size * 0.5) - size * 0.5;
    return smoothstep(blur, -blur, length(max(away, vec2<f32>(0.0))) + min(max(away.x, away.y), 0.0));
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    // A plain weave: each thread is round, and goes over one and under the next. No two are spun alike.
    let bent = p + vec2<f32>(3.0 * sin(p.y / 190.0), 4.0 * sin(p.x / 260.0));
    let cell = floor(bent / 5.0);
    let inside = fract(bent / 5.0) - 0.5;
    let over = fract((cell.x + cell.y) * 0.5) < 0.25;
    let across = select(inside.y, inside.x, over);
    let along = select(inside.x, inside.y, over);
    let spun = select(chance(vec2<f32>(cell.y, 3.0)), chance(vec2<f32>(cell.x, 9.0)), over);
    let round = sqrt(max(1.0 - 3.6 * across * across, 0.0)) * (1.0 - 1.1 * along * along);
    let lit = 0.55 + 0.45 * smoothstep(2300.0, 300.0, length(p - vec2<f32>(1500.0, -200.0)));
    let nap = 0.75 + 0.5 * chance(floor(p * 0.8));
    var color = vec3<f32>(0.066, 0.068, 0.072) * (0.35 + 0.75 * round) * (0.72 + 0.56 * spun) * nap * lit;
    let plate = max(soft_disc(p, params.plate.xy + vec2<f32>(-16.0, 26.0), params.plate.z - 6.0, 34.0),
                    0.8 * soft_disc(p, params.plate.xy + vec2<f32>(-4.0, 6.0), params.plate.z, 7.0));
    let sheet = max(0.8 * soft_sheet(p, params.sheet.xy + vec2<f32>(-9.0, 13.0), params.sheet.zw - 4.0, 17.0),
                    0.7 * soft_sheet(p, params.sheet.xy + vec2<f32>(-2.0, 3.0), params.sheet.zw, 4.0));
    color *= 1.0 - 0.88 * max(plate, sheet);
    return vec4<f32>(color, 1.0);
}
"""

PAPER = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    // It was folded in three to be sent, so each third leans another way and the ridge between two has lost its skin.
    let third = params.size.y / 3.0;
    let panel = floor(p.y / third);
    let within = fract(p.y / third);
    var light = 1.0 + select(0.016, -0.030, panel == 1.0) * (within - 0.5) * 2.0 - 0.012 * panel;
    let away = abs(p.y - round(p.y / third) * third);
    let fold = select(0.0, 1.0, p.y > third * 0.5 && p.y < third * 2.5);
    light -= fold * (0.055 * exp(-away / 5.0) - 0.05 * exp(-away * away / 0.6) * chance(floor(p * vec2<f32>(0.6, 1.0))));
    let tooth = 0.6 * noise(p * vec2<f32>(0.9, 0.55)) + 0.4 * chance(floor(p));
    let edge = min(min(p.x, params.size.x - p.x), min(p.y, params.size.y - p.y));
    light *= (0.982 + 0.036 * tooth) * (1.0 - 0.07 * exp(-edge / 1.6)) * (1.0 - 0.05 * (1.0 - uv.x) * uv.y);
    return vec4<f32>(params.stock.rgb * light, 1.0);
}
"""


# A drawing is a list of lines, each the ends of its pieces, a row to a piece, and how wide it is. The plate and the
# sheet are drawn from the same ones.


def along(*points, weight=LINE):
    points = np.asarray(points, float)
    return [(np.hstack([points[:-1], points[1:]]), weight)]


def arc(x, y, radius, start=0.0, end=tau, weight=LINE):
    turns = np.linspace(start, end, 2 + int(abs(end - start) * 14))
    return along(*np.column_stack([x + radius * np.cos(turns), y + radius * np.sin(turns)]), weight=weight)


def frame(x, y, across, down, weight=LINE):
    return along((x, y), (x + across, y), (x + across, y + down), (x, y + down), (x, y), weight=weight)


def dot(x, y, weight):
    return along((x, y), (x + 0.01, y), weight=weight)


def moved(drawing, x, y):
    return [(ends + (x, y, x, y), weight) for ends, weight in drawing]


# The numbers. A time is a count of the unit, rounded to so many digits, and noughts keep their place after those.


def count(seconds, digits):
    units = seconds * HYDROGEN
    places = max(int(units).bit_length() - digits, 0)
    return round(units / 2**places) << places


def number(digits, places, long, tall, weight=LINE):
    """Digits as the cover writes one, a stroke across the way it runs for 1 and a dash along it for 0."""
    drawing = []
    for digit, (x, y, heading) in zip(digits, places, strict=True):
        half, way = (tall / 2, heading + pi / 2) if digit == "1" else (long / 2, heading)
        reach = np.array([cos(way), sin(way)]) * half
        drawing += along((x, y) - reach, (x, y) + reach, weight=weight)
    return drawing


def written(value, x, y, step=1.9, tall=2.2, heading=0.0, weight=LINE):
    """A number in one line from a place on."""
    places = [(x + (i + 0.5) * step * cos(heading), y + (i + 0.5) * step * sin(heading), heading) for i in range(value.bit_length())]
    return number(f"{value:b}", places, step * 0.68, tall, weight)


def stacked(time, x, y, step, down, across, wide, centred=False):
    """A time too long for one line: the digits that count, and under them rows of noughts, so many to a row."""
    value, digits = count(*time), time[1]
    noughts = value.bit_length() - digits
    rows = [(digits, step)] + [(min(across, noughts - done), wide) for done in range(0, noughts, across)]
    drawing, done = [], 0
    for row, (many, pitch) in enumerate(rows):
        left = x - many * pitch / 2 if centred else x
        places = [(left + (column + 0.5) * pitch, y + row * down, 0) for column in range(many)]
        drawing += number(f"{value:b}"[done:done + many], places, pitch * 0.68, 2.2)
        done += many
    return drawing


# The drawings of the cover, each about its own middle or corner, in hundredths of the plate's radius.

GROOVES, LABEL = 23.2, 4.4                       # the radius of the record, and of what has no groove
FIRST_DIGIT, LAST_DIGIT = radians(-33), radians(-327)


def turning():
    """The record from above, its cartridge on the outer groove, and round it a turn as a number."""
    value = count(*TURN)
    turns = np.linspace(FIRST_DIGIT, LAST_DIGIT, value.bit_length() + 1)
    turns = (turns[:-1] + turns[1:]) / 2
    places = [((GROOVES + 1.6) * cos(turn), (GROOVES + 1.6) * sin(turn), turn - pi / 2) for turn in turns]
    step = (GROOVES + 1.6) * (FIRST_DIGIT - LAST_DIGIT) / len(turns)
    return (arc(0, 0, GROOVES, radians(8), radians(335)) + arc(0, 0, LABEL) + arc(0, 0, 1) + moved(cartridge(), GROOVES, -3.6)
            + number(f"{value:b}", places, step * 0.68, 2.4))


def cartridge():
    """What holds the stylus, seen from above: its body on two screws, the springs beside it, and the stylus at its foot."""
    drawing = frame(-1.5, -6.6, 3, 1.1, FINE) + frame(-1.4, -5.5, 2.8, 10.2, FINE)
    for side in (-1, 1):
        screw = pi / 2 - side * pi / 2
        drawing += arc(0, -3.6, 2.4, screw - 0.92, screw + 0.92, FINE) + along((side, -5.1), (side, 3), weight=FINE)
        drawing += along(*[(side * (1.5 + 0.85 * (i % 2)), 3 + i * 0.36) for i in range(8)], weight=FINE)
    drawing += frame(-0.42, -4.6, 0.84, 2.1, FINE) + frame(-0.42, 0.3, 0.84, 1.6, FINE)
    return drawing + arc(0, 4.9, 1.15, pi, tau, FINE) + frame(-0.5, 4.6, 1, 2.4, FINE)


def playing():
    """The record from its side, as wide as it is over it, and from its middle to its edge the time of one side."""
    drawing = frame(-GROOVES, 0, 2 * GROOVES, 0.8)
    head = frame(-1.5, -5.6, 3, 2.3, FINE) + arc(0, -2.4, 1.3, pi, tau, FINE) + frame(-0.5, -2.6, 1, 1.9, FINE)
    head += along((-1.3, -2.4), (-1.3, -1.2), (-0.5, -0.7), weight=FINE) + along((1.3, -2.4), (1.3, -1.2), (0.5, -0.7), weight=FINE)
    head += along((-0.3, -0.7), (0, 0), (0.3, -0.7), weight=FINE)
    for side in (0, pi):
        head += arc(0, -3.7, 2.05, side - 0.75, side + 0.75, FINE)
    drawing += moved(head, GROOVES - 0.4, 0)
    for x in (0, GROOVES + 1):
        drawing += along((x, 2.9), (x, 8.6), weight=HEAVY)
    return drawing + stacked(SIDE, 1.3, 4.6, min(2.13, 21.6 / SIDE[1]), 1.95, 10, 2.13)


PERIOD, SHOWN = 17.2, 0.79                        # one line of a picture, and how much of it is picture


def levels(line):
    """The light along one line of a picture: that of a line beside it is almost the same."""
    down = np.linspace(0, 1, 44)
    waves = ((1.3, 0.05, 0.0, 0.7), (3.4, -0.09, 0.3, 0.6), (7.7, 0.12, 0.1, 0.7), (13.1, -0.2, 0.6, 0.5), (19.3, 0.31, 0.2, 0.45))
    light = sum(strong * np.sin(tau * (often * down + drift * line + first)) for often, drift, first, strong in waves)
    return np.clip(light / 1.9, -1, 1.1) - 0.6 * np.clip(down - 0.82, 0, 1) / 0.18


def signal():
    """A tone to set the level by, then three lines of a picture with the pulses between them, and how long a line is."""
    tone = [(i * 0.82, 4.6 * (-1) ** i) for i in range(16)]
    points, start = [*tone, (12.6, 1.5), (19.6, 1.5)], 19.6
    for line in range(4):
        x = start + line * PERIOD
        points += [(x, 6.6), (x + 1.6, 6.6), (x + 1.6, 7.8), (x + 3.2, 7.8)]
        if line < 3:
            picture = PERIOD * SHOWN
            points += [(x + 3.4 + (picture - 0.4) * i / 43, 0.2 - 4.8 * light) for i, light in enumerate(levels(line))]
            points += [(x + PERIOD - 0.05, 3.9)]
    points += [(points[-1][0], 0)]
    drawing = along(*points)
    for line in range(3):
        drawing += written(line + 1, start + 10.4 + line * PERIOD - 0.95 * (line + 1).bit_length(), -7.6, tall=2.6)
    for x in (start, start + PERIOD):
        drawing += along((x, 9.6), (x, 13.4), weight=HEAVY)
    return drawing + stacked(SCAN, start + PERIOD / 2, 10.6, min(1.22, 14.8 / SCAN[1]), 1.95, 8, 1.7, centred=True)


def sweeping():
    """The beam: down for as long as a line lasts, back up during the pulse, with the two places it is caught at."""
    drawing, picture = [], PERIOD * SHOWN
    points = [point for line in range(3) for point in ((line * PERIOD, 0), (line * PERIOD + picture, 12.4))]
    drawing += along(*points, (3 * PERIOD, 0), (3 * PERIOD + 1.6, 1.5))
    for line in range(3):
        for share in (0.13, 0.35):
            drawing += arc(line * PERIOD + share * picture, share * 12.4, 1.15, weight=FINE)
        drawing += written(line + 1, line * PERIOD + 7.6 - 0.95 * (line + 1).bit_length(), -1.9, tall=2.6)
    return drawing


PICTURE = (27.2, 20.4)


def picture():
    """The frame that the lines fill: the first strokes of the beam and the last, under the numbers 16 and 512."""
    across, down = PICTURE
    top, bottom, step = 0.4, down - 0.3, 0.45
    strokes = [(0.4 + i * step, bottom if i % 2 else top) for i in range(17)]
    last = [(across - 1.3, bottom), (across - 0.75, top), (across - 0.2, bottom)]
    drawing = frame(0, 0, across, down) + along(*strokes, weight=FINE) + along(*last, weight=FINE)
    drawing += number(f"{16:b}", [(1.9, -2.2, 0), (3.2, -2.2, 0), (0.5, -1.1, 0), (1.9, -1.1, 0), (3.2, -1.1, 0)], 0.95, 1.3, FINE)
    up = [(across - 0.8 + 1.15 * (i // 6), -1.1 - 1.4 * (i % 6 + i // 6), -pi / 2) for i in range(LINES.bit_length())]
    return drawing + number(f"{LINES:b}", up, 1.0, 1.3, FINE)


def first_image():
    across, down = PICTURE
    return frame(0, 0, across, down) + arc(across / 2, down / 2, 6.4)


def spoke(name, longitude, parsecs, seconds, step=0.58):
    """A pulsar: a line to where it is, a tick there, and beyond the tick its period, written outward."""
    way, reach, value = -radians(longitude), parsecs / PARSECS, round(seconds * HYDROGEN)
    x, y = cos(way), sin(way)
    beside, digits = BESIDE.get(name, 0), value.bit_length()
    begins = reach - digits * step if name == "1240-64" else max(reach, 1.9) + 0.6
    tick = np.array([-y, x]) * 0.6
    drawing = along((0, 0), (reach * x, reach * y), weight=FINE) + along(np.array([x, y]) * reach - tick, np.array([x, y]) * reach + tick, weight=FINE)
    return drawing + written(value, begins * x - beside * y, begins * y + beside * x, step, 1.15, way, FINE)


def pulsars(centre=86.6):
    """The fourteen about the sun, and the long line to the middle of the galaxy, from which their directions are counted."""
    drawing = along((0, 0), (centre, 0), weight=FINE) + along((centre, -0.6), (centre, 0.6), weight=FINE)
    for pulsar in PULSARS:
        drawing += spoke(*pulsar)
    return drawing


APART = 16.8


def hydrogen():
    """The atom in its two lowest states, its spins against one another and with one another, and between them the unit."""
    drawing = along((4.9, 0), (APART - 4.9, 0)) + along((APART / 2, 0.4), (APART / 2, 1.2))
    for x, electron in (0, 1), (APART, -1):
        drawing += arc(x, 0, 4.4) + along((x, -5.5), (x, -3.3)) + dot(x, -4.4 + 1.1 * electron, 0.8)
        drawing += along((x, -1.1), (x, 1.1)) + dot(x, -1.1, 0.8)
    return drawing


def cover():
    """Everything on the plate, in the order in which it is read."""
    x, y = RECORD
    return (moved(hydrogen(), *ATOM) + moved(turning(), x, y) + moved(playing(), x, y + 42) + moved(signal(), *SIGNAL)
            + moved(sweeping(), SIGNAL[0] + 22.8, SIGNAL[1] + 22) + moved(picture(), *FRAMES)
            + moved(first_image(), FRAMES[0], FRAMES[1] + PICTURE[1] + 3) + moved(pulsars(), *MAP))


def measured(drawing):
    """How long all the lines of a drawing are together."""
    return sum(float(np.hypot(*(ends[:, 2:] - ends[:, :2]).T).sum()) for ends, _ in drawing)


# The plate as the light finds it: what is etched, and how it was scrubbed.


def artwork(drawing):
    """The lines in red, when each piece of them is opened in green, and in blue what they were set out by."""
    pen = Graphics(2 * RADIUS, 2 * RADIUS)
    pen.clear((0, 0, 0))
    pen.translate(RADIUS, RADIUS)
    pen.scale(RADIUS / 100)
    pen.stroke_linecap("round")
    whole, done = measured(drawing), 0.0
    for ends, weight in drawing:
        long = np.hypot(*(ends[:, 2:] - ends[:, :2]).T)
        cuts = [np.linspace(0, 1, int(length / 0.7) + 2) for length in long]
        starts = np.concatenate([[end[:2] + (end[2:] - end[:2]) * share for share in cut[:-1]] for end, cut in zip(ends, cuts)])
        stops = np.concatenate([[end[:2] + (end[2:] - end[:2]) * share for share in cut[1:]] for end, cut in zip(ends, cuts)])
        reached = done + np.cumsum(np.hypot(*(stops - starts).T))
        done = reached[-1]
        turn = 0.02 + 0.96 * reached / whole
        pen.stroke_width(weight)
        pen.lines(np.hstack([starts, stops]), stroke=np.column_stack([np.ones_like(turn), turn, np.zeros_like(turn)]))
    with pen.layer(blend_mode="plus-lighter"):
        pen.stroke((0, 0, 1))
        pen.no_fill()
        for ends, weight in setting_out():
            pen.stroke_width(weight)
            pen.lines(ends)
    return pen


def setting_out():
    """What the drawings are placed by: the plate's own cross, the lines they share, and the directions of the map."""
    x, y = RECORD
    left, right = FRAMES[0], FRAMES[0] + PICTURE[0]
    thin = 0.12
    drawing = along((-100, 0), (100, 0), weight=thin) + along((0, -100), (0, 100), weight=thin)
    for upright in (x - GROOVES, x, x + GROOVES, left, right):
        reach = sqrt(100**2 - upright**2)
        drawing += along((upright, -reach), (upright, reach), weight=thin)
    for level in (y, SIGNAL[1], MAP[1], ATOM[1]):
        reach = sqrt(100**2 - level**2)
        drawing += along((-reach, level), (reach, level), weight=thin)
    for reach in (10, 20, 30, 40, 50):
        drawing += arc(*MAP, reach, weight=thin)
    for _, longitude, _, _ in PULSARS:
        way = -radians(longitude)
        drawing += along(MAP, (MAP[0] + 52 * cos(way), MAP[1] + 52 * sin(way)), weight=thin)
    for corner in range(2):
        top = FRAMES[1] + corner * (PICTURE[1] + 3)
        drawing += along((left, top), (right, top + PICTURE[1]), weight=thin) + along((left, top + PICTURE[1]), (right, top), weight=thin)
    return drawing


def scrubbing():
    """The scratches: in red how each leans, in green and blue how deep the few are that came of handling and of grit."""
    chance = np.random.default_rng(1977)
    pen = Graphics(2 * RADIUS, 2 * RADIUS)
    pen.clear((0.5, 0, 0))
    pen.stroke_linecap("butt")
    for width, many, long in (1.3, 5000, 70), (0.8, 26000, 40), (0.5, 40000, 22):
        way = radians(LAY) + chance.normal(0, 0.035, many)
        middle = chance.uniform(-20, 2 * RADIUS + 20, (many, 2))
        half = np.column_stack([np.cos(way), np.sin(way)]) * chance.exponential(long, many)[:, None] / 2
        lean = np.clip(0.5 + chance.standard_t(3, many) * 0.075, 0, 1)
        pen.stroke_width(width)
        pen.lines(np.hstack([middle - half, middle + half]), stroke=np.column_stack([lean, np.zeros(many), np.zeros(many), np.full(many, 0.75)]))
    for width, many, long, spread in (0.7, 170, 24, 0.10), (0.6, 11, 110, 1.0):
        way = radians(LAY) + chance.normal(0, spread, many)
        middle = chance.uniform(0, 2 * RADIUS, (many, 2))
        half = np.column_stack([np.cos(way), np.sin(way)]) * chance.exponential(long, many)[:, None] / 2
        pen.stroke_width(width)
        pen.lines(np.hstack([middle - half, middle + half]), stroke=[(0.5, 0.4, light) for light in chance.uniform(0.1, 0.6, many)])
    pen.no_stroke()
    for x, y, size, light in chance.uniform((0, 0, 0.3, 0.3), (2 * RADIUS, 2 * RADIUS, 0.8, 1), (2400, 4)):
        pen.fill((0.5, 0, light))
        pen.circle(x, y, size)
    return pen


# The lettering.


def lettered(pen, words, x, y, size=14, color=INK, weight=500, spacing=0.0, align="left", family=LETTERED):
    pen.no_stroke()
    pen.fill(color)
    pen.text_align(align, "alphabetic")
    return pen.text(words, x, y, font_size=size, font_weight=weight, letter_spacing=spacing, font_family=family)


def typed(pen, words, x, y, size=11.5, color=INK, align="left"):
    lettered(pen, words, x, y, size, color, 400, 0, align, TYPED)


def ink(pen, drawing, x, y, scale, color=INK, finest=0.0):
    """A drawing of the cover on the sheet, so many times as large."""
    with pen.state():
        pen.translate(x, y)
        pen.scale(scale)
        pen.stroke_linecap("round")
        pen.stroke(color)
        for ends, weight in drawing:
            pen.stroke_width(max(weight, finest / scale))
            pen.lines(ends)


def rule(pen, x0, y0, x1, y1, color=INK, width=0.7):
    pen.stroke(color)
    pen.stroke_width(width)
    pen.line(x0, y0, x1, y1)


def on_cloth(pen):
    """The words over and under the plate."""
    lettered(pen, "ARCHIVE   /   INTERSTELLAR CORRESPONDENCE", 90, 80, 13, GREY, 700, 2.2)
    lettered(pen, "A message without a shared language", 88, 132, 39, WHITE)
    rule(pen, 90, 164, 1185, 164, "#8c8b8466")
    lettered(pen, "01", 1185, 130, 21, WHITE, 700, 1, "right")
    lettered(pen, "VOYAGER", 90, 1382, 26, WHITE, 700, 5)
    lettered(pen, "ENGRAVED COVER  ·  1977", 1185, 1366, 12, WHITE, 700, 1.6, "right")
    lettered(pen, "SOUND  →  TIME  →  GEOMETRY", 1185, 1386, 12, GREY, 500, 1.6, "right")
    rule(pen, 90, 1410, 1962, 1410, "#8c8b8455")
    lettered(pen, "STUDY OF AN OBJECT, ITS SYMBOLS AND THE ACT OF READING", 90, 1434, 11, GREY, 500, 1.6)


# The sheet: where each of its four instructions begins, and what stands in it.

SECTIONS = ((186, "I", "ESTABLISH A UNIT"), (424, "II", "FOLLOW THE GROOVE"), (650, "III", "LET TIME BECOME AN IMAGE"), (840, "IV", "FIND THE POINT OF ORIGIN"))
PLAN, SCREEN, SUN = (122, 540), (464, 678, 168, 126), (125, 980)
ROWS, ROW = 895, 14.7                            # the first line of the table of pulsars, and from one to the next
SCALE = 2.75                                     # of the map on the sheet


def sheet(pen, line_metres, pieces):
    left, right = 50, SHEET[2] - 50
    turn, scan, side = (count(*time) for time in (TURN, SCAN, SIDE))
    lettered(pen, "FIELD NOTES", left, 50, 11, QUIET, 700, 2)
    lettered(pen, "AN UNKNOWN READER", left, 92, 33, INK, 700, 2.4)
    lettered(pen, "Four instructions, one common clock.", left, 120, 17, QUIET)
    typed(pen, f"{pieces:,} strokes, {line_metres:.1f} metres of line, one unit of time", left, 142, 11, QUIET)
    rule(pen, left, 160, right, 160, INK, 1.6)
    for y, numeral, heading in SECTIONS:
        lettered(pen, numeral, left, y, 15, RED, 700)
        lettered(pen, heading, left + 36, y, 14, INK, 700, 1.4)
        rule(pen, left, y + 11, right, y + 11, "#1d1f2088")

    ink(pen, hydrogen(), 92, 262, 6.2, finest=1.2)
    lettered(pen, f"t₀ = {1e9 / HYDROGEN:.3f} × 10⁻⁹ s", 262, 240, 25, INK)
    lettered(pen, "Hyperfine transition of hydrogen", 263, 264, 14.5, QUIET)
    typed(pen, f"1 / {HYDROGEN:,} a second", 263, 285)
    lettered(pen, "The connecting mark says: one event, one unit.", left, 330, 15.5)
    lettered(pen, "Every binary duration on the cover uses this interval.", left, 351, 15.5, QUIET)
    typed(pen, "a stroke is 1, a dash is 0", right, 351, 10.5, QUIET, "right")
    for value in range(1, 13):
        x = left + (value - 1) * 48.6
        ink(pen, written(value, 0, 0, 1.9, 2.4), x, 375, 4.4, finest=1.1)
        typed(pen, str(value), x + 1, 395, 9.5, QUIET)

    ink(pen, turning(), *PLAN, 2.85, finest=0.9)
    text = 244
    lettered(pen, f"{TURN[0]:g} seconds / revolution", text, 464, 21)
    ink(pen, written(turn, 0, 0, 1.9, 2.4), text, 482, 6.05, finest=1.1)
    typed(pen, f"= {turn:,} t₀, {turn.bit_length()} digits", text, 504)
    lettered(pen, "Read from the edge toward the centre.", text, 526, 14.5, QUIET)
    ink(pen, playing(), 303, 555, 2.5, finest=0.8)
    lettered(pen, "The side view gives the duration of a whole side.", text, 606, 14.5)
    typed(pen, f"{SIDE[0] / 60:.1f} min = {side:,} t₀, {SIDE[0] / TURN[0]:.0f} turns", text, 622, 10.5)

    x, y, across, down = SCREEN
    lettered(pen, "SIGNAL", left, 681, 10.5, QUIET, 700, 1.4)
    lettered(pen, f"{LINES} VERTICAL LINES", x + across, y - 5, 10.5, QUIET, 700, 1.2, "right")
    pen.no_fill()
    pen.stroke(INK)
    pen.stroke_width(1.3)
    pen.rect(x, y, across, down)
    pen.stroke_width(0.6)
    pen.line(left, 752, left + 270, 752)
    ink(pen, along((0, 0), (6, 0)) + along((4.4, -1), (6, 0), (4.4, 1)), 352, 730, 7, QUIET, 1.1)
    typed(pen, f"one line  {SCAN[0] * 1000:.2f} ms = {scan:,} t₀", left, 768, 10.5)
    typed(pen, f"a picture {LINES * SCAN[0]:.2f} s, {LINES * SCAN[0] / TURN[0]:.2f} turns", left, 783, 10.5)
    lettered(pen, "First image: a circle. Distortion reveals a wrong ratio.", left, 802, 14)

    ink(pen, pulsars(41), *SUN, SCALE, finest=0.75)
    lettered(pen, f"{len(PULSARS)} pulsars", left, 1117, 21)
    lettered(pen, "Independent periods give a place and an epoch.", 172, 1107, 13, QUIET)
    lettered(pen, "The long radius points toward the galactic centre.", 172, 1124, 13, QUIET)
    for words, x, align in ("PSR", 262, "left"), ("FROM CENTRE", 374, "right"), ("PARSECS", 436, "right"), ("SECONDS", 526, "right"), ("t₀", right, "right"):
        lettered(pen, words, x, 876, 8.5, QUIET, 700, 0.8, align)
    for row, pulsar in enumerate(PULSARS):
        table_row(pen, row, pulsar, INK)
    rule(pen, left, 1142, right, 1142, INK, 1.6)
    lettered(pen, "NASA / JPL  ·  A READING OF THE ENGRAVED COVER", left, 1161, 9.5, QUIET, 700, 1.3)
    lettered(pen, "Clock   /   Groove   /   Image   /   Location", left, 1181, 13.5)


def table_row(pen, row, pulsar, color):
    name, longitude, parsecs, seconds = pulsar
    y = ROWS + row * ROW
    for words, x, align in (name.replace("-", "−"), 262, "left"), (f"{longitude:.2f}°", 374, "right"), (f"{parsecs:,}", 436, "right"), \
            (f"{seconds:.7f}", 526, "right"), (f"{round(seconds * HYDROGEN):,}", SHEET[2] - 50, "right"):
        typed(pen, words, x, y, 11, color, align)


# The reading: what the red pencil and the lamp do.


def eased(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def reading(time):
    """Which instruction is being read, and how far that has come; none of them while the plate is made."""
    if time < MADE:
        return None, 0.0
    since = (time - MADE) / STAGE
    return int(since) % 4, since % 1


def read_unit(pen, share):
    """One change of state after another, and the count of them."""
    beat = share * 6
    second = beat % 1 > 0.5
    x = 92 + (APART * 6.2 if second else 0)
    ink(pen, arc(0, 0, 4.4) + along((0, -5.5), (0, -3.3)) + dot(0, -5.5 if second else -3.3, 0.9), x, 262, 6.2, RED, 1.8)
    ink(pen, along((4.9, 0), (4.9 + (APART - 9.8) * min(beat % 1 * 2, 1), 0)) + along((APART / 2, 0.4), (APART / 2, 1.2)), 92, 262, 6.2, RED, 1.8)
    value = int(beat) % 12 + 1
    ink(pen, written(value, 0, 0, 1.9, 2.4), 50 + (value - 1) * 48.6, 375, 4.4, RED, 1.8)


def read_groove(pen, share):
    """The stylus goes inward as the record turns under it, once in the time of a turn, and passes the digits."""
    value = count(*TURN)
    turned = share * STAGE / TURN[0]
    radius = GROOVES - 0.5 - (GROOVES - LABEL - 1) * share
    turns = np.linspace(0, turned * tau, 2 + int(turned * 90))
    inward = np.linspace(GROOVES - 0.5, radius, len(turns))
    ink(pen, along(*np.column_stack([inward * np.cos(-turns), inward * np.sin(-turns)])), *PLAN, 2.85, RED, 0.9)
    way = turns[-1]
    ink(pen, dot(radius * cos(-way), radius * sin(-way), 3), *PLAN, 2.85, RED)
    passed = max(int(value.bit_length() * (turned % 1 * tau + FIRST_DIGIT) / (FIRST_DIGIT - LAST_DIGIT)), 0)
    ink(pen, written(value, 0, 0, 1.9, 2.4)[:min(passed, value.bit_length())], 244, 482, 6.05, RED, 1.7)
    lettered(pen, "OUTSIDE → INSIDE", SHEET[2] - 50, 526, 9.5, RED, 700, 0.8, "right")


def crossing(line):
    """How far over and under the middle of the frame lines meet the circle: its inner edge, and its outer one."""
    _, _, across, down = SCREEN
    from_middle, radius = np.abs(line * across / LINES - across / 2), down * 6.4 / PICTURE[1]
    return [np.sqrt(np.maximum(edge**2 - from_middle**2, 0)) for edge in (radius - 1.4, radius + 1.4)]


def image(pen, lines, color, veil):
    """The first lines of the picture in its frame: each is dark where it crosses the circle."""
    x, y, across, down = SCREEN
    at = np.arange(lines)
    inner, outer = crossing(at)
    met, middle = outer > 0, y + down / 2
    at = x + at * across / LINES
    pen.stroke_width(across / LINES)
    pen.stroke(veil)
    pen.lines(np.column_stack([at, np.full(lines, y + 1), at, np.full(lines, y + down - 1)]))
    pen.stroke_width(across / LINES * 1.6)
    pen.stroke(color)
    for side in (-1, 1):
        pen.lines(np.column_stack([at, middle + side * inner, at, middle + side * outer])[met])


def trace(pen, line, color):
    """One line as a signal: down in the pulse, level where the picture is empty, up where it crosses the circle."""
    left, width, down = 50, 270, SCREEN[3]
    time = np.linspace(0, 1, width + 1)
    level = np.where(time < 0.06, 750, np.where(time < 0.13, 745, 734)).astype(float)
    inner, outer = crossing(line)
    if outer > 0:
        for side in (-1, 1):
            centre = 0.17 + SHOWN * (0.5 + side * (inner + outer) / 2 / down)
            half = SHOWN * max((outer - inner) / 2 / down, 0.006)
            level -= 42 / (1 + (np.abs(time - centre) / half) ** 8)
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(1.5)
    pen.polygon(np.column_stack([left + time * width, level]), closed=False)


def read_picture(pen, share):
    """The lines fill the frame from the left, each with its signal beside it."""
    x, y, across, down = SCREEN
    lines = min(int(share * 1.12 * LINES) + 1, LINES)
    image(pen, lines, BLUE, "#1f567329")
    trace(pen, lines - 1, BLUE)
    now = x + (lines - 1) * across / LINES
    rule(pen, now, y, now, y + down + 5, RED, 1.5)
    typed(pen, f"line {lines:03d} / {LINES}", 320, 681, 11, RED, "right")


def read_place(pen, share):
    """Each pulsar in turn, its spoke and its row."""
    row = min(int(share * len(PULSARS)), len(PULSARS) - 1)
    ink(pen, spoke(*PULSARS[row]), *SUN, SCALE, RED, 1.7)
    ink(pen, dot(0, 0, 2.6), *SUN, SCALE, RED)
    table_row(pen, row, PULSARS[row], RED)
    pen.no_fill()
    pen.stroke(RED)
    pen.stroke_width(0.9)
    pen.rect(255, ROWS + row * ROW - 11.4, SHEET[2] - 50 - 255 + 7, 15)


READ = (read_unit, read_groove, read_picture, read_place)


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=1.5, capture_at=MADE + 2 * STAGE + 3.2, duration=MADE + 4 * STAGE, tags=("Studies/Science", "Materials/Metal"))
def voyager_instruction_plate():
    time = use_time()
    drawing = cover()
    etched, scrubbed = artwork(drawing), scrubbing()
    metres = measured(drawing) / 100 * CENTIMETRES / 100

    def step(name):
        begins, ends = MAKING[name]
        return min(max((time() - begins) / (ends - begins), 0.0), 1.0)

    def lamp():
        """Where the lamp is mirrored, and what it is held over to be read: it takes a second to go from one to the next."""
        stage, share = reading(time())
        x, y = 0.02 + 0.10 * sin(time() * 0.23), 0.02 + 0.07 * cos(time() * 0.17)
        if stage is None:
            return (x, y), (0, 0, 0)
        here, there = np.array(WHERE[stage]) / 100, np.array(WHERE[(stage + 1) % 4]) / 100
        held = here + (there - here) * eased((share - 0.85) / 0.15)
        return (x + 0.22 * held[0], y + 0.22 * held[1]), (*held, eased((time() - MADE) / 1.5))

    def plate():
        mirrored, reads = lamp()
        return shader(METAL, etched, scrubbed, lamp=mirrored, reads=reads, lay=(cos(radians(LAY)), sin(radians(LAY))),
                      scrub=step("SCRUB"), ground=step("GROUND"), guides=step("SET OUT"), open=step("OPEN"), bite=step("BITE"), wash=step("WASH"),
                      lamp_color=LAMP, gold=GOLD, room=ROOM)

    def steps(pen):
        """The steps of the making under the plate, the one that is being done in red."""
        x = 330
        for name in (*MAKING, "READ"):
            begins, ends = MAKING.get(name, (MADE, float("inf")))
            now = begins <= time() < ends
            x += 26 + lettered(pen, name, x, 1382, 11, "#e2583c" if now else WHITE if time() >= ends else "#5b5b57", 700, 1.6).width

    def pencil(pen):
        stage, share = reading(time())
        shown = eased(share * 10) * eased((1 - share) * 10)
        # Until it is read the picture stands there whole, with the signal of its middle line.
        with pen.layer(opacity=1 - shown if stage == 2 else 1):
            image(pen, LINES, QUIET, "#1d1f2012")
            trace(pen, LINES // 2, QUIET)
        if stage is None:
            return
        with pen.layer(opacity=shown):
            rule(pen, 30, SECTIONS[stage][0] - 14, 30, SECTIONS[stage][0] + 160, RED, 2.4)
            READ[stage](pen, share)
        pen.no_stroke()
        for index in range(4):
            pen.fill(RED if index == stage else "#a8a59a")
            pen.circle(585 + index * 14, 1177, 3.4 if index == stage else 2.2)

    def key(pen):
        """The plate in small, with what is being read marked."""
        stage, _ = reading(time())
        x, y, scale = 589, 92, 0.5
        ink(pen, arc(0, 0, 100), x, y, scale, INK, 1)
        ink(pen, drawing, x, y, scale, QUIET, 0.35)
        if stage is not None:
            ink(pen, arc(*WHERE[stage], (17, 36, 36, 45)[stage]), x, y, scale, RED, 1.5)

    x, y, across, down = SHEET
    return box(
        box(background=computed(plate), position="absolute", left=MIDDLE[0] - RADIUS, top=MIDDLE[1] - RADIUS, width=2 * RADIUS, height=2 * RADIUS),
        box(canvas(lambda pen: sheet(pen, metres, len(drawing)), position="absolute", inset=0),
            canvas(key, position="absolute", inset=0), canvas(pencil, position="absolute", inset=0),
            background=shader(PAPER, size=(across, down), stock=STOCK), position="absolute", left=x, top=y, width=across, height=down),
        canvas(on_cloth, position="absolute", inset=0), canvas(steps, position="absolute", inset=0),
        background=shader(CLOTH, size=(WIDTH, HEIGHT), plate=(*MIDDLE, RADIUS), sheet=SHEET), width=WIDTH, height=HEIGHT)
