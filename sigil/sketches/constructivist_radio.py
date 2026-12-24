"""A radio broadside in two inks: slanted Cyrillic, a lattice tower, a screened metal horn and a street.

Every line of type, bar and roof leans along one rising axis. The sheet is
a stack of plates, printed from the bottom up: worn paper, the flat bars,
the tower, the horn on its mount, the street, then the type. What is solid
ink lets a little of the paper through where the press was light. The horn
is a tone drawn by a program and broken into dots of ink, which close into
holes where it is dark. The print holds still, and the light on the paper
drifts very slowly.

EDIT THESE FIRST
  PAPER, BLACK, RED — the stock and the two inks. Every grey is the black mixed into the paper.
  AXIS, STEEP — how far the title and the programme lean, and how far the call over the red does.
  RADII, LEAN — the tower's rings from the foot up, and how far round each beam goes between two of them.
  PITCH — how far one dot of the horn's screen is from the next.
"""

from math import pi, radians, tau

import numpy as np

from sigil import Graphics, Path, sketch
from sigil.color import mix, with_alpha
from sigil.compositor import shader, stack
from sigil.elements import Tree, rule, text

SIZE = WIDTH, HEIGHT = 900, 1260
PAPER, BLACK, RED = "#dfcc9e", "#222921", "#ac2d1d"
AXIS, STEEP = "-11.4deg", "-24deg"
RADII, LEAN, BEAMS = (135, 108, 86, 68, 50, 33, 18), 0.64, 24
PITCH = 3.2
HOUSES = 157, 99, 180, 137, 213, 157, 126, 93  # how tall each is, from the nearest

NOISE = """
fn hash(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let f = fract(p) * fract(p) * (3.0 - 2.0 * fract(p));
    return mix(mix(hash(i), hash(i + vec2<f32>(1.0, 0.0)), f.x),
               mix(hash(i + vec2<f32>(0.0, 1.0)), hash(i + 1.0), f.x), f.y);
}
"""

# Stained towards its edges, fibrous, folded down the middle, under a light that drifts.
STOCK = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let edge = min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y));
    let stain = (1.0 - smoothstep(0.0, 0.075, edge)) * (0.043 + 0.02 * noise(p / 64.0));
    let fibre = pow(noise(p * vec2<f32>(1.9, 0.067)), 7.0) * 0.018;
    let crease = exp(-abs(p.x - 455.0 - 1.5 * sin(p.y / 79.0)) / 1.2) * 0.034;
    let pressure = (noise(p / 103.0) - 0.5) * 0.024 + (noise(p / 22.0) - 0.5) * 0.009;
    let satin = 0.0025 * sin(frame.time * 0.4 + uv.x * 2.0);
    return vec4<f32>(params.paper.rgb + pressure + satin - stain - fibre - crease, 1.0);
}
"""

# A plate of solid ink, thinner where the press was light and along the fibres of the paper.
PRESS = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let press = noise(p / 43.0) * 0.48 + noise(p / 11.0) * 0.22 + 0.3;
    let fibre = pow(noise(p * vec2<f32>(1.4, 0.12)), 11.0);
    return sample(input0, uv) * clamp(0.91 + press * 0.09 - fibre * 0.025, 0.0, 1.0);
}
"""

# A lit cone with a rolled rim and a dark throat, its tone turned into dots of ink, or into holes where it is dark.
HORN = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let v = p - vec2<f32>(302.0, 698.0);
    let q = vec2<f32>(cos(0.29) * v.x - sin(0.29) * v.y, sin(0.29) * v.x + cos(0.29) * v.y);
    let n = q / vec2<f32>(225.0, 163.0);
    let r = length(n);
    let inside = 1.0 - smoothstep(1.009, 1.016, r);

    let lamp = normalize(vec3<f32>(-0.45, -0.63, 0.62));
    var tone = 0.14 + 0.76 * max(0.0, dot(normalize(vec3<f32>(n.x * 0.74, n.y * 0.97, 0.48)), lamp));
    if (r > 0.9) {
        let rim = abs(r - 0.955) / 0.058;
        let rolled = normalize(vec3<f32>(n * rim, sqrt(max(0.0, 1.0 - rim * rim)) * 0.85));
        tone = 0.21 + 0.75 * max(0.0, dot(rolled, lamp));
    }
    let throat = length((q - vec2<f32>(-37.0, 17.0)) / vec2<f32>(48.0, 36.0));
    tone *= smoothstep(0.63, 1.20, throat);
    tone += 0.027 * sin(r * 310.0 + atan2(n.y, n.x) * 0.12) * (1.0 - smoothstep(0.73, 0.85, r));
    tone -= 0.08 * noise(q / 39.0) + 0.02 * noise(q / 7.0);
    let glint = (r - 0.895) / 0.009;
    tone += 0.32 * exp(-glint * glint);
    if (r > 0.97) { tone = 0.045 + 0.40 * max(0.0, -n.x * 0.4 - n.y * 0.8); }
    if (throat < 0.74) { tone = 0.015; }

    let shadow = clamp(1.05 - clamp(tone, 0.0, 1.0) * 1.18, 0.025, 0.99);
    let screen = vec2<f32>(p.x + p.y, p.y - p.x) * 0.7071 / params.pitch;
    let pixels = params.pitch * frame.pixel_ratio;
    let soft = max(0.034, 0.5 / pixels);
    let ink = sqrt(shadow / 3.14159);
    let hole = sqrt((1.0 - shadow) / 3.14159);
    let dots = 1.0 - smoothstep(ink - soft, ink + soft, length(fract(screen) - 0.5));
    let holes = smoothstep(hole - soft, hole + soft, length(fract(screen + 0.5) - 0.5));
    // Where a dot is too small for the pixels there are, the ink it would have laid stands evenly.
    let coverage = mix(shadow, select(holes, dots, shadow <= 0.5), smoothstep(1.8, 3.6, pixels));
    let hatch = 0.018 * pow(0.5 + 0.5 * sin(q.x * 0.9 + q.y * 0.34), 15.0) * (1.0 - tone);
    return vec4<f32>(mix(params.paper.rgb, params.ink.rgb, clamp(coverage + hatch, 0.0, 1.0)), 1.0) * inside;
}
"""

STYLESHEET = [
    rule("text", position="absolute", width=1200, color=BLACK, font_weight=700, lang="ru", transform_origin="0 0",
         text_box_trim="trim-both", text_box_edge="cap alphabetic"),
    rule(".title", font_family="Arial Black, Arial, Helvetica Neue", font_weight=900),
    rule(".narrow", font_family="Arial Narrow, Avenir Next Condensed, Arial"),
    rule(".small", font_family="Arial, Helvetica Neue"),
    rule(".paper", color=PAPER),
    rule(".red", color=RED),
]


def tone(light):
    """A grey of the plate: the black ink at 0, the bare paper at 1."""
    return mix(BLACK, PAPER, light, space="srgb")


def plane(graphics, color, *corners):
    graphics.no_stroke()
    graphics.fill(color)
    graphics.polygon(corners)


def draw_bars(graphics):
    """The flat bars, and the waves that leave the red one."""
    graphics.translate(0.65, 0.35)  # The plate was laid a little off the others.
    plane(graphics, BLACK, (35, 294), (858, 129), (858, 149), (35, 314))
    plane(graphics, BLACK, (39, 324), (440, 243), (440, 274), (39, 355))
    plane(graphics, BLACK, (565, 208), (858, 149), (858, 470), (565, 529))
    plane(graphics, RED, (383, 566), (858, 351), (858, 718), (383, 759))
    plane(graphics, RED, (40, 1025), (858, 1025), (858, 1156), (40, 1156))
    graphics.no_fill()
    graphics.stroke(BLACK)
    graphics.stroke_width(1.1)
    for wave in range(6):
        graphics.ellipse(667, 539, 85 + 11 * wave, 49 + 8 * wave)
    plane(graphics, BLACK, (565, 493), (858, 437), (858, 470), (565, 528))
    for x in range(40, 132, 23):
        plane(graphics, BLACK, (x, 367), (x + 13, 364), (x + 71, 410), (x + 59, 413))


def on_ring(stage, angles):
    """The places at some angles round one of the tower's rings, a row each."""
    up = stage / (len(RADII) - 1)
    across, toward = RADII[stage] * np.cos(angles), 0.24 * RADII[stage] * np.sin(angles)
    return np.stack([158 + 503 * up + 0.821 * across + 0.571 * toward,
                     992 - 728 * up + 0.571 * across - 0.821 * toward], axis=-1)


def draw_tower(graphics):
    """Rings that shrink along the axis, joined by straight beams that lean both ways."""
    def lines(ends, light, weight):
        graphics.stroke(tone(light))
        graphics.stroke_width(weight)
        graphics.lines(ends)

    def beams(stage, begin, end):
        return np.stack([on_ring(stage, begin), on_ring(stage + 1, end)], axis=1)

    stages = range(len(RADII) - 1)
    edges = np.array([pi, 0])
    around = np.arange(BEAMS) * tau / BEAMS
    with graphics.layer(clip=Path.rect(40, 95, 818, 907)):
        for stage in stages:
            lines(beams(stage, edges, edges) + (2, 1), 0.86, 8)
        # The far side in dark steel, then the near one in lighter: each beam, its lit edge and its rivets.
        for near, body, weight, lit, rivet, size in ((False, 0.40, 1.65, 0.71, 0.52, 1.8),
                                                     (True, 0.06, 2.1, 0.48, 0.13, 2.6)):
            for stage in stages:
                for lean in (LEAN, -LEAN):
                    begin = around + 0.11 * tau / BEAMS
                    begin = begin[(np.sin(begin) + np.sin(begin + lean) >= 0) == near]
                    ends = beams(stage, begin, begin + lean)
                    lines(ends, body, weight)
                    lines(ends - (0.47, 0.22), lit, 0.42)
                    along = np.arange(1, 6)[:, None, None] / 6
                    rivets = ends[:, 0] + (ends[:, 1] - ends[:, 0]) * along
                    graphics.no_stroke()
                    graphics.fill(tone(rivet))
                    graphics.instances(Path.circle(0, 0, size / 2), rivets.reshape(-1, 2))
        for stage in range(len(RADII)):
            graphics.no_fill()
            graphics.stroke([(tone(0.67), 0.7), (tone(0.18), 5 - 0.45 * stage)])
            graphics.polygon(on_ring(stage, np.linspace(0, tau, 96, endpoint=False)))
            graphics.no_stroke()
            bolts = on_ring(stage, around)
            for places, light, size in ((bolts, 0.08, 3.2 - 0.23 * stage), (bolts - 0.3, 0.70, 1.3)):
                graphics.fill(tone(light))
                graphics.instances(Path.circle(0, 0, size / 2), places)
        # The ladder up the middle.
        lines([(164, 993, 664, 265), (174, 998, 673, 270)], 0.10, 2.2)
        rungs = np.linspace(0, 1, 91)[:, None]
        lines((164, 993, 174, 998) + rungs * (500, -728, 499, -728), 0.63, 0.7)


def draw_mount(graphics):
    """The arm and the leg the horn stands on, each with a lit edge, and four bolts."""
    plane(graphics, BLACK, (49, 738), (195, 671), (241, 706), (80, 801))
    plane(graphics, tone(0.40), (51, 737), (67, 739), (195, 680), (195, 671))
    plane(graphics, BLACK, (57, 741), (82, 752), (65, 945), (31, 942))
    plane(graphics, tone(0.57), (57, 741), (64, 744), (48, 939), (39, 940))
    plane(graphics, tone(0.14), (27, 937), (67, 944), (106, 986), (20, 974))
    plane(graphics, tone(0.70), (28, 935), (65, 941), (72, 948), (31, 940))
    for bolt in range(4):
        for light, radius in ((0.73, 2), (0.04, 0.75)):
            graphics.fill(tone(light))
            graphics.circle(42 + 3 * bolt, 771 + 36 * bolt, radius)


def draw_house(graphics, index, height):
    """One house of the row: its wall, its roof and its end, courses of brick, windows and an aerial."""
    x, y = 43 * index, 121 - 7.8 * index
    top, right = y - height * (1 - 0.047 * index), x + 39
    plane(graphics, tone(0.13 + 0.032 * index), (x, y), (x, top), (right, top - 10), (right, y - 10))
    plane(graphics, tone(0.58 + 0.01 * index), (x, top), (x + 12, top - 7), (right + 12, top - 15), (right, top - 10))
    plane(graphics, tone(0.33), (right, top - 10), (right + 12, top - 15), (right + 12, y - 17), (right, y - 10))
    graphics.stroke(tone(0.62))
    graphics.stroke_width(0.6)
    for course in np.arange(top + 7, y - 5, 7.5):
        graphics.line(x + 1, course, right - 1, course - 9)
    for row in range(int((y - top) / 20) - 1):
        for column in range(3):
            left, head = x + 5 + 11 * column, top + 14 + 20 * row - 2.5 * column
            graphics.no_stroke()
            graphics.fill(tone(0.035))
            graphics.rect(left, head, 6.2, 10.5)
            graphics.fill(tone(0.66))
            graphics.rect(left + 0.8, head + 0.9, 2.2, 8.8)
            graphics.stroke(tone(0.57))
            graphics.stroke_width(0.5)
            graphics.line(left - 1, head + 11.5, left + 7, head + 10.1)
    graphics.stroke(tone(0.06))
    graphics.stroke_width(1.1)
    graphics.line(x + 8, top, x + 8, top - 19)
    graphics.line(x + 3, top - 15, x + 31, top - 23)


def draw_street(graphics):
    """A row of houses that recedes up the axis, the farthest drawn first, under four tram wires."""
    graphics.translate(448, 822)
    graphics.rotate(radians(-11))
    plane(graphics, tone(0.19), (0, 150), (379, 41), (379, 103), (0, 183))
    for index in reversed(range(len(HOUSES))):
        draw_house(graphics, index, HOUSES[index])
    graphics.no_fill()
    graphics.stroke(tone(0.1))
    graphics.stroke_width(0.65)
    for wire in range(4):
        graphics.bezier(-5, 13 + 15 * wire, 121, -13 + 14 * wire, 264, -60 + 13 * wire, 408, -84 + 12 * wire)


def draw_overprint(graphics):
    """The bar under the last line of the street, and the strip that checks both inks."""
    plane(graphics, BLACK, (439, 958), (858, 878), (858, 917), (439, 997))
    for patch in range(8):
        graphics.fill(RED if patch % 2 else BLACK)
        graphics.rect(692 + 20 * patch, 1192, 16, 8)


def draw_marks(graphics):
    """Register marks, two rules, and the wear along the fold and the right edge."""
    graphics.no_fill()
    graphics.stroke(tone(0.3))
    graphics.stroke_width(0.6)
    for x in (23, WIDTH - 23):
        for y in (23, HEIGHT - 23):
            graphics.circle(x, y, 5.5)
            graphics.line(x - 9, y, x + 9, y)
            graphics.line(x, y - 9, x, y + 9)
    graphics.line(40, 1004, 858, 1004)
    graphics.line(40, 1172, 858, 1172)
    graphics.stroke(with_alpha(tone(0.7), 0.18))
    for y in range(90, 1118, 79):
        graphics.bezier(451, y, 453, y + 12, 460, y + 26, 455, y + 45)
    graphics.stroke(with_alpha(tone(0.68), 0.38))
    graphics.stroke_width(0.45)
    for scratch in range(9):
        graphics.line(855 - 0.41 * scratch, 43, 855 - 0.43 * scratch, 984)
    graphics.no_stroke()
    graphics.fill(with_alpha(tone(0.40), 0.35))
    graphics.rect(41, 1197, 189, 1)


def line(words, left, top, size, classes, spacing=0, rotate=0, stretch=1):
    """One line of type, turned and narrowed about the top left corner of its capitals.

    ``stretch`` narrows the letters and not the ``spacing`` between them.
    """
    return text(words, left=left, top=top, font_size=size, classes=classes, letter_spacing=spacing / stretch,
                rotate=rotate, scale_x=stretch)


LINES = [
    line("ВОЗДУХ СТАНОВИТСЯ ГОЛОСОМ", 49, 47, 16, "narrow", 2),
    line("THE AIR BECOMES A VOICE", 49, 75, 12, "small red", 2.6),
    line("02", 722, 63, 71, "title red", -1),
    line("РАДИО", 37, 142, 182, "title", -8, AXIS, 0.95),
    line("VOICE / WAVE / CITY", 55, 359, 16, "narrow", 1.4, AXIS),
    line("ЭФИР", 599, 278, 52, "title paper", 1, AXIS, 0.88),
    line("ЛИТЕРАТУРА", 603, 342, 19, "narrow paper", 1.4, AXIS),
    line("МУЗЫКА", 610, 376, 19, "narrow paper", 1.4, AXIS),
    line("КИНО", 615, 411, 19, "narrow paper", 1.4, AXIS),
    line("СЛУШАЙ", 446, 567, 73, "title paper", 0, STEEP, 0.89),
    line("ГОРОД", 475, 642, 109, "title paper", -3, STEEP, 0.88),
    line("ГОВОРИТ", 535, 719, 35, "title", 1, AXIS, 0.9),
    line("АНТЕННА", 35, 895, 18, "narrow", 3, "-55.4deg"),
    line("ЗВУК ДЛЯ ВСЕХ", 451, 962, 24, "title paper", 1.1, "-10.8deg", 0.88),
    line("НАСТРОЙСЯ", 60, 1043, 62, "title paper", -1, stretch=0.94),
    line("НА ВОЛНУ", 530, 1101, 34, "title paper", 1.2, stretch=0.88),
    line("06:00 — 24:00", 61, 1120, 26, "narrow paper", 1.5),
    line("A TRANSMISSION IN TWO INKS", 41, 1183, 12, "narrow", 1.6),
    line("СЛОВА / ЗВУК / ПРОСТРАНСТВО / ДВИЖЕНИЕ", 41, 1216, 11, "small", 1.6),
]


def plate(draw):
    """A sheet-sized graphics that one function has drawn on."""
    graphics = Graphics(*SIZE)
    graphics.stroke_linecap("round")
    draw(graphics)
    return graphics


def pressed(drawing):
    return shader(PRESS, drawing)


@sketch(size=SIZE, capture_at=4, tags=("Studies/Cultural", "Typography/Lettering", "Drawing/Engraving"))
class ConstructivistRadio:
    def setup(self):
        type_plate = Tree(*SIZE, stylesheet=STYLESHEET)
        type_plate.render(LINES)
        self.print = stack(
            shader(STOCK, paper=PAPER),
            pressed(plate(draw_bars)),
            plate(draw_tower),
            pressed(plate(draw_mount)),
            shader(HORN, paper=PAPER, ink=BLACK, pitch=PITCH),
            plate(draw_street),
            pressed(stack(plate(draw_overprint), type_plate)),
            plate(draw_marks),
        )

    def draw(self):
        return self.print
