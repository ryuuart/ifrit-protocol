"""A defence display in a war room of an animated film: six computers of one shape besieged round a hub, on a lit tube.

The language is that of a cel of the late nineties photographed off its light
box as if it were a screen: flat colour on black, a bold grotesque in capitals
squeezed to the width of its capsule, orange keylines that burn into the film,
and movement on twos, twelve drawings a second. There is one installation, a
bar and a stem with three cells. Each stands turned by eighths of a circle so
that its stem points at what it attacks, while its lettering stays upright.

The five round the edge fall one after another in the first two and a half
seconds, red running down each from the bar to the stem. From the third
second the red of the rail climbs the ribbons, and each line of defence it
reaches turns to alarm. The hub and the zone round it hold.

EDIT THESE FIRST
  SITES, PLACES, LINES: what stands where, counted from the axis of the plate.
  FIELD: the colours of the ribbons from the top of the plate to its foot.
  falling() and climbed(): when the sites fall, and how far the red has come.
  screen(): how the light spreads and what the glass does to it.
"""

from collections.abc import Sequence
from math import atan2, degrees

from sigil import Gradient, Graphics, Path, motion, sketch, use_time
from sigil.compositor import Node, shader, stack
from sigil.elements import Element, box, canvas, linear_gradient, rule, text
from sigil.signals import Readable, computed
from sigil.text import layout

WIDTH, HEIGHT = 1920, 1080
AXIS = 971                              # the plate is the same on both sides of this
HUB = 0, 936

GROUND, CELL = "#040803", "#050200"
HOSTILE, FRIENDLY = "#ee2c26", "#8bf0fe"
AMBER, NUMERAL, ALARM = "#ff9418", "#ffc21f", "#ff3b36"

# From green through yellow to red, with the share of the height each colour stands at.
FIELD = [("#2fa45c", 0), ("#2d9f30", 0.14), ("#4fae26", 0.30), ("#8fc02a", 0.47), ("#c3c234", 0.60),
         ("#c79a33", 0.71), ("#c97a2d", 0.79), ("#c9521f", 0.86), ("#c42a17", 0.93), ("#bd1a14", 1)]
RED_FROM = 0.92                         # where in that a line of defence is lost

# The ribbons of the right half, each a width and its corners.
RIBBONS = [
    (44, [(-1, -8), (617, -8)]),                                                              # the support line
    (24, [(1043, -100), (762, 310), (540, -100)]), (24, [(1051, 310), (762, 310)]),
    (45, [(263, -100), (263, 606), (459, 867), (459, 1011), (505, 1054), (1051, 1054)]),      # the outer wall
    (45, [(-1, 492), (285, 492)]),                                                            # the main barrier
    (45, [(250, 605), (132, 705), (-1, 705)]), (45, [(132, 705), (284, 906), (284, 1120)]),   # the inner wall
]

# The five that fall, in that order, each by its number and its middle.
SITES = {"06": (-576, 413), "03": (576, 413), "04": (-778, 815), "05": (778, 815), "02": (0, 297)}

# An installation, its stem downward, 343 by 280, and the corners of its cells.
MODULE = Path.polygon([(0, 0), (343, 0), (343, 176), (235.5, 176), (235.5, 280), (107.5, 280), (107.5, 176), (0, 176)])
CELLS = {"1": (20, 19), "2": (127.5, 110), "3": (235, 19)}

# Words, their middle, and the width, height and height of capitals of what they are fitted into.
PLACES = [
    ("SUPPORT LINE", -443, 44, 280, 45, 31), ("SUPPORT LINE", 443, 44, 280, 45, 31),
    ("SUPPORT LINE", -940, 356, 280, 45, 31), ("SUPPORT LINE", 940, 356, 280, 45, 31),
    ("MATSUSHIRO", 0, 120, 242, 47, 33), ("TOKYO-3", 0, 757, 274, 57, 45),
    ("BEIJING", -427, 204, 168, 44, 32), ("BERLIN", 409, 224, 154, 44, 32),
    ("MASSACHUSETTS", -761, 610, 331, 44, 32), ("HAMBURG", 878, 610, 190, 44, 32),
]
COUNTRIES = [("CHINA", -427, 153, 168), ("GERMANY", 409, 173, 154),
             ("U.S.A", -761, 560, 331), ("GERMANY", 878, 560, 190)]
# The same with a turn in degrees: the lines of defence, which the red reaches.
LINES = [
    ("1st. DEFENSE LINE", 0, 543, 318, 40, 28, 0), ("2nd. DEFENSE LINE", 0, 655, 316, 40, 28, 0),
    ("3rd. DEFENSE LINE", -305, 757, 222, 38, 27, -55), ("3rd. DEFENSE LINE", 305, 757, 222, 38, 27, 55),
    ("LEFT\nFLANK", -370, 962, 116, 82, 30, 0), ("RIGHT\nFLANK", 370, 962, 116, 82, 30, 0),
    ("LEFT SIDE BARRIER", -233, 976, 196, 33, 23, -90), ("RIGHT SIDE BARRIER", 233, 976, 196, 33, 23, -90),
]

GROTESQUE = dict(font_family="Helvetica, Arial", font_weight=700)
CAPITAL = 0.72                          # how tall its capitals are, of its size

SHEET = [
    rule(":root", background=GROUND, border_radius=40, overflow="hidden", color=AMBER, **GROTESQUE),
    rule(".plate", position="absolute", left=AXIS, top=0, width=0, height=HEIGHT, rotate="-0.45deg"),
    rule(".site", position="absolute", width=343, height=280, border_shape=MODULE, stroke_width=3),
    rule(".cell", position="absolute", width=88, height=150, border_radius=16, background=CELL, stroke_width=3.5),
    rule(".numeral", position="absolute", left=0, top=0, width=88, height=94, align_items="center",
         justify_content="center", color=NUMERAL, font_size=86),
    rule(".name", position="absolute", left=117, top=20, width=109, height=80, gap=8, align_items="center",
         justify_content="center"),
    rule("text", text_box_trim="trim-both", text_box_edge="cap alphabetic"),
    rule(".label", position="absolute", align_items="center", justify_content="center", text_align="center"),
    rule(".country", align_items="flex-start"),
    rule(".pill", background=CELL, border_radius=10, stroke=AMBER, stroke_width=3),
    rule(".cut-left", border_radius=(26, 10, 10, 10), corner_shape="bevel round round round"),
    rule(".cut-right", border_radius=(10, 26, 10, 10), corner_shape="round bevel round round"),
    rule(".alarm", color=ALARM, stroke=ALARM, stroke_width=4.5),
]


def falling(index: int, time: float) -> float:
    """How far a site has fallen, from 0 to 1: one after another from 0.3 seconds on."""
    return motion.tween(time, 0, 1, 0.33, 0.3 + 0.45 * index, easing="linear")


def climbed(time: float) -> float:
    """How far the red has come up the plate, from the third second to the seventeenth."""
    return motion.tween(time, 0, 0.42 * HEIGHT, 14, 3, easing="quad-in-out")


def installation(name: str, x: float, y: float, target: tuple[float, float], fallen: Readable[float]) -> Element:
    """One site, its stem turned to the eighth of a circle nearest its target. Its lettering stays upright."""
    turn = 45 * round((degrees(atan2(target[1] - y, target[0] - x)) - 90) / 45)
    lost = computed(lambda: fallen() > 0)
    rim = computed(lambda: AMBER if lost() else "#dcfff4")
    return box(
        [box(box(text(number), classes="numeral", rotate=f"{-turn}deg", transform_origin="44px 47px"),
             classes="cell", left=left, top=top, stroke=rim) for number, (left, top) in CELLS.items()],
        box(text("MAGI", font_size=35, horizontal_scale=0.88), text(name, font_size=50),
            classes="name", rotate=f"{-turn}deg", color=computed(lambda: "#1c0000" if lost() else "#00222a")),
        classes="site", left=x - 171.5, top=y - 140, rotate=f"{turn}deg", stroke=rim,
        background=computed(lambda: linear_gradient((HOSTILE, f"{fallen():.0%}"), (FRIENDLY, f"{fallen():.0%}"))),
    )


def label(words: str, x: float, y: float, width: float, height: float, capital: float, turn: float = 0,
          classes: Sequence = ("pill",), inset: float = 10, **declared: object) -> Element:
    """Words in capitals of a set height, drawn together until they fit the width."""
    size = capital / CAPITAL
    natural = max(layout(line, font_size=size, **GROTESQUE).width for line in words.split("\n"))
    return box(
        text(words, font_size=size, line_height=f"{1.16 * capital}px",
             horizontal_scale=min(1, (width - 2 * inset) / natural)),
        classes=["label", *classes], left=x - width / 2, top=y - height / 2, width=width, height=height,
        rotate=f"{turn}deg", **declared)


# input0 is the drawing. The others are the same blurred, further and further.
SCREEN = """
fn chance(cell: vec2<f32>) -> f32 { return fract(sin(dot(cell, vec2<f32>(12.9898, 78.233))) * 43758.5453); }

// What thins out of a light keeps its strongest colour longest: amber burns to orange, orange to red.
fn burnt(light: vec3<f32>, depth: f32) -> vec3<f32> {
    let peak = max(max(max(light.r, light.g), light.b), 0.0001);
    return pow(light / peak, vec3<f32>(depth)) * peak;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let drawing = floor(frame.time * 12.0);

    // Where on the flat plate this point of the bent glass looks.
    let away = uv - 0.5;
    let at = 0.5 + away * (1.0 + params.bend * dot(away, away));

    // The beam, its red and blue thrown a little apart, drawn in lines that a bright colour fills.
    let apart = vec2<f32>(params.fringe / size.x, 0.0);
    let beam = vec3<f32>(sample(input0, at - apart).r, sample(input0, at).g, sample(input0, at + apart).b);
    let line = 0.5 + 0.5 * cos(6.2831853 * at.y * size.y / 3.0);
    let lit = params.gain * beam * (1.0 - params.lines * line * (1.0 - 0.5 * beam));

    // The light it throws on the film.
    let halo = burnt(sample(input1, at).rgb, 1.5) * params.near + burnt(sample(input2, at).rgb, 1.9) * params.far
             + burnt(sample(input3, at).rgb, 1.3) * params.wide;
    var light = 1.0 - (1.0 - lit) * (1.0 - clamp(halo, vec3<f32>(0.0), vec3<f32>(1.0)));

    light *= 1.0 - 0.45 * dot(away, away);
    light += (chance(floor(at * size) + drawing * vec2<f32>(3.0, 7.0)) - 0.5) * params.grain;
    light *= select(1.0, 0.95, drawing % 48.0 > 46.5);       // one drawing in four seconds is dimmer
    return vec4<f32>(clamp(light, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""


def screen(drawing: Node) -> Node:
    return shader(SCREEN, drawing, *(stack(drawing).blurred(spread) for spread in (2.5, 8, 36)),
                  bend=0.08, fringe=0.7, lines=0.3, gain=1.22, near=0.45, far=0.4, wide=0.2, grain=0.035)


@sketch(size=(WIDTH, HEIGHT), capture_at=2.5)
def eva_magi_defense():
    clock = use_time()
    time = computed(lambda: motion.hold(clock(), frequency=12))
    front = computed(lambda: climbed(time()))
    blink = computed(lambda: int(clock() > 1.2 and clock() % 0.6 < 0.35))

    def ribbons(pen: Graphics):
        pen.translate(AXIS, 0)
        pen.no_fill()
        pen.stroke(Gradient.linear(0, -front(), 0, HEIGHT - front(), FIELD))
        for side in (1, -1):
            for width, corners in RIBBONS:
                pen.stroke_width(width)
                pen.path(Path.polygon([(side * x, y) for x, y in corners], closed=False))

    def line(words, x, y, width, height, capital, turn):
        reached = computed(lambda: RED_FROM * HEIGHT - front() < y)
        return label(words, x, y, width, height, capital, turn, ["pill", {"alarm": reached}])

    middle = 0, sum(y for _, y in SITES.values()) / len(SITES)
    return box(
        box(canvas(ribbons, position="absolute", left=-AXIS, top=0, width=WIDTH, height=HEIGHT),
            [installation(name, x, y, HUB, computed(lambda index=index: falling(index, time())))
             for index, (name, (x, y)) in enumerate(SITES.items())],
            installation("01", *HUB, middle, computed(lambda: 0)),
            [label(*place) for place in PLACES],
            [label(words, x, y, width, 52, 33, classes=["country"], inset=0) for words, x, y, width in COUNTRIES],
            [line(*each) for each in LINES],
            label("MAIN BARRIER", 0, 599, 385, 64, 46, classes=[], inset=0),
            [label("FINAL\nDEFENSE\nZONE", x, 842, 126, 92, 24, classes=["pill", corner]) for x, corner in (
                (-135, "cut-left"), (135, "cut-right"))],
            [label("COLLAPSING", x, 617, 214, 66, 44, classes=["pill", "alarm"], opacity=blink) for x in (-444, 444)],
            classes="plate"),
        filter=screen, stylesheet=SHEET)
