"""The upgrade bench of Dead Space 2: a hologram thrown up from a lens into a dark machine room, and a hand at it.

Nothing in the room is lit but by the throw. The sheet is light, so it is
added to what is behind it, and it is not a steady light: its three colours
land a little apart, it is swept in rows, a brighter band crosses it, it
flickers with the lens, and now and then a few rows slip aside. The wet floor
gives it back.

On the sheet are the weapon's circuit, with the nodes that were bought lit
in the colour of what they raise, the load of each of its statistics, and
along the foot the health and the stasis of the suit. Every twelve seconds the
cursor crosses to an empty socket, brackets close on it, a card unfolds, the
weapon draws itself in and the node it would add blinks in its load bar. Then
it all folds away.

Beside this file, `bench.json` holds every word and number of the sheet, the
board as a grid of sockets with the traces that join them, and the beats of
the hand, each as when it begins, is there, begins to go and is gone. `resting` is
where the cursor waits between them.

EDIT THESE FIRST
  bench.json: `grid` is the board, a node or an `o` to each cell; `selected` is the socket the hand goes to.
  KINDS: the two lights of each kind of node, its heart and its rim.
  FRINGE, ROW, SLIP: how far apart the colours land, how far apart the rows lie, how far a row slips, in units.
  LIGHT, WHITE: the colour of the throw, and what it is where it is brightest.
"""

import json
from pathlib import Path as File

import numpy as np

from sigil import Gradient, Graphics, Path, filters, motion, paths, shapes, sketch, use_time
from sigil.color import mix, with_alpha
from sigil.compositor import shader, stack
from sigil.elements import Shadow, Stroke, Tree, box, canvas, image, linear_gradient, radial_gradient, row, rule, text
from sigil.signals import computed

BENCH = json.loads((File(__file__).with_suffix("") / "bench.json").read_text(encoding="utf-8"))

WIDTH, HEIGHT = 1200, 800
PANEL = 120, 28, 960, 530                       # the sheet in the room; what is on it is counted from its corner
LENS = 600, 694
VANISHING = 600, 470                            # where the room runs to
WALL, CEILING, GROUND = 430, 420, 140           # the far wall about that: half its width, and how far up and down
HORIZON = VANISHING[1] + GROUND                 # where the floor meets the far wall
FOOT, SPREAD = PANEL[1] + PANEL[3], 465         # the foot of the sheet, and half the width of the throw there
LOOP = 12
FRINGE, ROW, SLIP = 1.2, 3, 14

VOID, LIGHT, WHITE = "#020508", "#86d9f2", "#e8fbff"
AMBER, HEALTH = "#ffb060", "#bdf5e4"
KINDS = {
    "DMG": ("#c2452c", "#ffb39a"),
    "CAP": ("#3576b8", "#c4e4ff"),
    "CHR": ("#5e9a2e", "#ddf7ae"),
    "REL": ("#b27a1e", "#ffde96"),
}


def light(alpha):
    return with_alpha(LIGHT, alpha)


def white(alpha):
    return with_alpha(WHITE, alpha)


CAPITALS = "DIN Condensed, Avenir Next Condensed, Helvetica Neue, sans-serif"
NARROW = "Avenir Next Condensed, DIN Condensed, Helvetica Neue, sans-serif"
STYLESHEET = [
    rule("*", white_space="nowrap"),
    rule(".layer", position="absolute", inset=0),
    rule(".capitals", font_family=CAPITALS, font_weight=700, color=light(0.95)),
    rule(".title", font_size=42, letter_spacing=11, color=WHITE),
    rule(".tag", font_size=15, letter_spacing=3),
    rule(".label", font_size=17, letter_spacing=2.6),
    rule(".kind", font_size=12, letter_spacing=1.8),
    rule(".value", font_size=19, letter_spacing=1.2, color=WHITE),
    rule(".numeral", font_size=36, letter_spacing=2, color=WHITE),
    rule(".caption, .hint", font_family=NARROW, font_weight=600),
    rule(".caption", font_size=11, letter_spacing=2.6, color=light(0.7)),
    rule(".hint", font_size=12, letter_spacing=2.2, color=light(0.85)),
    rule(".spread", align_items="center", justify_content="space-between"),
]

# The sheet has cut corners and a middle that stands above its shoulders; the line inside keeps the same steps.
SHEET = Path.from_svg("M0 44 L24 20 L120 20 L140 0 L820 0 L840 20 L936 20 L960 44 "
                      "L960 506 L936 530 L24 530 L0 506 Z")
CONTOUR = Path.from_svg("M10 50 L30 30 L126 30 L146 10 L814 10 L834 30 L930 30 L950 50 "
                        "L950 500 L930 520 L30 520 L10 500 Z")
PIP = Path.from_svg("M0 0 L26 0 L32 8 L26 16 L0 16 L6 8 Z")
SEGMENT = Path.from_svg("M4 0 L24 0 L20 12 L0 12 Z")
POINTER = Path.from_svg("M0 0 L16 6 L9 9 L6 16 Z")
SCHEMATIC = Path.from_svg(" ".join(BENCH["offer"]["schematic"]))

NOISE = """
fn chance(at: vec2<f32>) -> f32 { return fract(sin(dot(at, vec2<f32>(12.9898, 78.233))) * 43758.5453); }

fn noise(at: vec2<f32>) -> f32 {
    let cell = floor(at);
    let part = fract(at);
    let eased = part * part * (3.0 - 2.0 * part);
    return mix(mix(chance(cell), chance(cell + vec2<f32>(1.0, 0.0)), eased.x),
               mix(chance(cell + vec2<f32>(0.0, 1.0)), chance(cell + vec2<f32>(1.0, 1.0)), eased.x), eased.y);
}
"""

# The sheet as it is thrown, `input1` and `input2` being what spills from it near and far.
PROJECTION = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let at = uv * size;
    let tick = floor(frame.time * 14.0);
    let restless = step(0.72, noise(vec2<f32>(frame.time * 1.7, 3.0)));
    let slips = restless * step(0.985, chance(vec2<f32>(floor(at.y / 9.0), tick)));
    let aside = slips * (chance(vec2<f32>(tick, floor(at.y / 9.0))) - 0.5) * 2.0 * params.slip;
    let here = uv + vec2<f32>(aside / size.x, 0.0);
    let apart = vec2<f32>(params.fringe / size.x, 0.0);
    let left = sample(input0, here - apart);
    let middle = sample(input0, here);
    let right = sample(input0, here + apart);
    var color = vec3<f32>(left.r, middle.g, right.b);
    let row = 0.5 + 0.5 * cos(6.2831853 * at.y / params.row);
    color *= 0.76 + 0.24 * row + 0.09 * (chance(floor(at * 2.0) + tick) - 0.5);
    color += 0.16 * sample(input1, here).rgb + 0.30 * sample(input2, here).rgb;
    return vec4<f32>(min(color, vec3<f32>(1.0)), min(1.0, max(color.r, max(color.g, color.b))));
}
"""

# The light between the lens and the sheet: shafts that wander slowly, through haze that rises.
THROW = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * frame.resolution / frame.pixel_ratio;
    let away = at - params.lens;
    let up = -away.y / (params.lens.y - params.foot);
    let share = away.x / max(mix(7.0, params.spread, up), 1.0);
    let inside = (1.0 - smoothstep(0.86, 1.03, abs(share))) * smoothstep(-0.02, 0.02, up);
    let shafts = 0.35 + 0.95 * noise(vec2<f32>(share * 13.0, frame.time * 0.22))
                      * noise(vec2<f32>(share * 41.0 + 7.0, frame.time * 0.5));
    let rise = vec2<f32>(at.x, at.y + frame.time * 16.0);
    let haze = 0.55 + 0.6 * noise(rise / vec2<f32>(64.0, 38.0)) * noise(rise / vec2<f32>(23.0, 17.0) + 9.0) * 2.0;
    let falloff = 0.42 / (0.35 + 3.6 * max(up, 0.0)) * (1.0 - smoothstep(0.9, 3.0, up));
    let round = length(away * vec2<f32>(1.0, 1.6));
    let heart = 1.1 * exp(-round * round / 60.0) + 0.42 * exp(-round / 17.0) + 0.10 * exp(-round / 80.0);
    let streak = 0.5 * exp(-abs(away.y) / 1.3) * exp(-abs(away.x) / 92.0);
    let lit = inside * shafts * haze * falloff + heart + streak;
    let color = mix(params.light.rgb, vec3<f32>(0.93, 0.99, 1.0), clamp(lit * 0.9, 0.0, 1.0)) * lit;
    return vec4<f32>(min(color, vec3<f32>(1.0)), min(lit, 1.0));
}
"""

# The wet plates of the floor, each as smooth as chance has it, with the sheet upside down in them.
FLOOR = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let at = uv * size;
    let down = at.y - params.horizon;
    let depth = (params.horizon - params.vanishing.y) / (at.y - params.vanishing.y);
    if down < 0.0 || abs(at.x - params.vanishing.x) * depth > params.wall { return vec4<f32>(0.0); }
    let ground = vec2<f32>((at.x - params.vanishing.x) * depth / 80.0, 9.0 * depth);
    let gloss = 0.45 + 0.75 * chance(floor(ground + 0.5));
    let ripple = 8.0 * (noise(ground * vec2<f32>(0.7, 5.0)) - 0.5);
    let source = vec2<f32>(params.vanishing.x + (at.x - params.vanishing.x) * (0.55 + 0.45 * depth) + ripple,
                           params.foot - 2.1 * down);
    let mirrored = sample(input0, source / size).rgb * gloss * 1.5 * exp(-down / 85.0);
    let across = (at.x - params.vanishing.x) / params.wall;
    let pool = 0.17 * exp(-across * across - down * down / 5200.0) * (0.7 + 0.3 * gloss);
    let color = mirrored + params.light.rgb * pool;
    return vec4<f32>(color, max(color.r, max(color.g, color.b)));
}
"""


def at(left, top, width, height, *shown, **declared):
    return box(*shown, position="absolute", left=left, top=top, width=width, height=height, **declared)


def bracketed(left, top, width, height, arm, weight, color, *shown, **declared):
    """An angle at each corner of a box and nothing between, which is how everything on the sheet is framed."""
    return at(left, top, width, height, *shown, stroke=color, stroke_width=weight, stroke_corners=arm, **declared)


# The room.


def bay(depth):
    """A section across the room, `depth` times the size of the far wall."""
    x, y = VANISHING
    left, right, top, bottom = x - WALL * depth, x + WALL * depth, y - CEILING * depth, y + GROUND * depth
    cut = 74 * depth
    return Path.polygon([(left, top + cut), (left + cut, top), (right - cut, top), (right, top + cut),
                         (right, bottom), (left, bottom)])


def room(pen: Graphics):
    """Ribs and pipes that run to a far wall, over plates, all of it out of focus and lit from the middle."""
    x, y = VANISHING
    pen.clear("#04080b")
    glare = Gradient.radial(x, 400, 760, [("#24414e", 0), ("#142730", 0.5), ("#0a1319", 0.8), ("#05090c", 1)])
    steel = Gradient.radial(x, 400, 760, [("#0e1c24", 0), ("#0a151b", 0.55), ("#04080b", 1)])
    with pen.layer(blur=1.8):
        for depth in (1.72, 1.45, 1.27, 1.12, 1.0):
            pen.no_stroke()
            pen.fill(glare)
            pen.path(bay(depth))
            pen.fill("#03070a")
            pen.path(bay(depth * 0.968))
            pen.fill(steel)
            pen.path(bay(depth * 0.96))
            pen.no_fill()
            pen.stroke_width(1.2 * depth)
            pen.stroke(light(0.34 / depth ** 3))
            pen.path(bay(depth * 0.968))
        for side in (-1, 1):                                    # pipes along the walls
            for height, weight in ((-300, 15), (-262, 8), (-60, 11), (20, 20), (62, 7)):
                near, far = 1.8, 1.0
                ends = x + side * (WALL - 4) * far, y + height * far, x + side * (WALL - 4) * near, y + height * near
                pen.stroke([(light(0.10), weight * 0.22), ("#101e26", weight * 0.7), ("#02060a", weight * 1.2)])
                pen.line(*ends)
        pen.no_stroke()
        for left, top, color in ((66, 306, AMBER), (1138, 262, AMBER), (1150, 262, "#ff5a3c")):
            pen.fill(Gradient.radial(left, top, 26, [(with_alpha(color, 0.5), 0), (with_alpha(color, 0.12), 0.3),
                                                     (with_alpha(color, 0), 1)]))
            pen.circle(left, top, 26)
            pen.fill(color)
            pen.circle(left, top, 2.2)


def floor(pen: Graphics):
    """The seams of the plates, and the edge where the floor meets the far wall."""
    x, y = VANISHING
    foot = Path.polygon([(x - WALL, HORIZON), (x + WALL, HORIZON), (x + 1100, HEIGHT + 28), (x - 1100, HEIGHT + 28)])
    pen.no_stroke()
    pen.fill(Gradient.linear(0, HORIZON, 0, HEIGHT, [("#0a151b", 0), ("#060d12", 0.4), ("#020406", 1)]))
    pen.path(foot)
    with pen.layer(clip=foot):
        pen.stroke([("#010305", 1.6), (light(0.09), 3)])
        for plate in np.arange(-6, 6) + 0.5:
            pen.line(x + 80 * plate, HORIZON, x + 80 * plate * 2.4, HEIGHT + 6)
        for step in np.arange(8.5, 3, -1):
            pen.line(0, y + 9 * GROUND / step, WIDTH, y + 9 * GROUND / step)
    pen.stroke(Gradient.linear(x - WALL, 0, x + WALL, 0, [(light(0), 0), (light(0.3), 0.5), (light(0), 1)]))
    pen.stroke_width(1.5)
    pen.line(x - WALL, HORIZON, x + WALL, HORIZON)


def bench(pen: Graphics):
    """The bench: a cut top with the lens in its iris, over a front of three plates with its lamps."""
    x, y = LENS
    top, front = y - 14, y + 16
    pen.stroke_linejoin("round")
    pen.no_stroke()
    pen.fill(Gradient.linear(0, front, 0, HEIGHT, [("#0f1d24", 0), ("#070e13", 0.4), ("#020507", 1)]))
    pen.polygon([(x - 190, front), (x + 190, front), (x + 190, front + 34), (x + 172, HEIGHT), (x - 172, HEIGHT),
                 (x - 190, front + 34)])
    pen.fill(Gradient.radial(x, y, 190, [("#5c8c9c", 0), ("#2b4550", 0.28), ("#13222a", 0.7), ("#0b151a", 1)]))
    pen.polygon([(x - 158, top), (x + 158, top), (x + 190, front), (x - 190, front)])
    pen.no_fill()
    pen.stroke(Gradient.linear(x - 190, 0, x + 190, 0, [(light(0.12), 0), (white(0.95), 0.5), (light(0.12), 1)]))
    pen.stroke_width(1.6)
    pen.line(x - 158, top, x + 158, top)
    pen.stroke_width(1)
    pen.line(x - 190, front, x + 190, front)

    pen.stroke(light(0.16))
    for left, width in ((x - 176, 96), (x - 70, 140), (x + 80, 96)):
        pen.path(shapes.xywh(left, front + 12, width, 60, corner_radius=7, corner_shape="bevel"))
    pen.stroke([("#02060a", 3), (light(0.2), 5)])
    for slot in range(5):
        pen.line(x - 52, front + 24 + 9 * slot, x + 52, front + 24 + 9 * slot)
    pen.no_stroke()
    for index, color in enumerate((AMBER, light(0.8), light(0.8), light(0.25))):
        pen.fill(color)
        pen.circle(x - 160 + 14 * index, front + 27, 2.4)
        pen.fill(light(0.16))
        pen.rect(x + 96, front + 24 + 9 * index, 64 - 12 * index, 3)

    for across, paint in ((46, "#0a151b"), (38, "#16272f"), (29, "#04090c"), (17, "#3d6676")):   # the iris
        pen.fill(paint)
        pen.stroke(light(0.45))
        pen.stroke_width(0.9)
        pen.ellipse(x, y, across, across * 0.24)
    pen.stroke(light(0.75))
    pen.stroke_width(1.1)
    for turn in np.arange(24) * np.pi / 12:
        cos, sin = np.cos(turn), np.sin(turn) * 0.24
        pen.line(x + 32 * cos, y + 32 * sin, x + 36 * cos, y + 36 * sin)


def draw_motes(pen: Graphics, time):
    """Dust that rises through the throw, seen only where the light is."""
    chance = np.random.default_rng(11).uniform(size=(170, 5))
    high = (chance[:, 1] + time * (0.02 + 0.05 * chance[:, 2])) % 1 * 210
    across = (chance[:, 0] - 0.5) * 1000 + 14 * np.sin(time * (0.3 + chance[:, 3]) + 40 * chance[:, 4])
    spread = 7 + (SPREAD - 7) * high / (LENS[1] - FOOT)
    lit = np.clip(1.15 - np.abs(across) / spread, 0, 0.35) / 0.35 * np.clip(1.6 - high / 130, 0, 1)
    lit = lit * (0.3 + 0.7 * chance[:, 4]) * (0.6 + 0.4 * np.sin(time * 2 + 50 * chance[:, 3]))
    pen.no_stroke()
    pen.instances(Path.circle(0, 0, 1), np.column_stack([LENS[0] + across, LENS[1] - high]),
                  scale=0.45 + 0.9 * chance[:, 2] ** 3,
                  fill=np.column_stack([np.tile((0.85, 0.97, 1.0), (len(chance), 1)), np.clip(lit, 0, 1)]))


# What stands still on the sheet.


def cell(column, row):
    """Where a cell of the board stands."""
    (left, top), (across, down) = BENCH["board"]["origin"], BENCH["board"]["pitch"]
    return left + column * across, top + row * down


CELLS = [(*cell(column, row), name) for row, line in enumerate(BENCH["board"]["grid"])
         for column, name in enumerate(line.split())]
TRACES = [Path.polygon([cell(*corner) for corner in corners], closed=False) for corners in BENCH["board"]["traces"]]
SELECTED = cell(*BENCH["board"]["selected"])


def sheet(pen: Graphics):
    """A faint body of light, a rim that burns, the line within it and the dotted echo of that."""
    pen.no_stroke()
    pen.fill(Gradient.radial(480, 220, 620, [(light(0.17), 0), (light(0.10), 0.6), (light(0.06), 1)]))
    pen.path(SHEET)
    pen.no_fill()
    pen.stroke(light(0.45))
    pen.path(CONTOUR)
    pen.stroke(light(0.42))
    pen.stroke_dasharray((2, 6))
    pen.path(paths.offset(CONTOUR, -6))
    pen.stroke_dasharray(None)
    pen.stroke(Gradient.linear(30, 0, 930, 0, [(light(0.1), 0), (light(0.6), 0.5), (light(0.1), 1)]))
    pen.line(30, 80, 930, 80)
    pen.stroke(light(0.32))
    pen.line(30, 484, 930, 484)
    pen.stroke(WHITE)
    pen.stroke_width(2.2)
    pen.path(SHEET)
    pen.stroke_width(4)
    for x, end in ((160, 250), (710, 800)):
        pen.line(x, 4, end, 4)


def circuit(pen: Graphics):
    """The traces as twin rails, a cross where a cell is empty, the sockets, and where the current comes in."""
    pen.no_fill()
    pen.stroke_linejoin("round")
    pen.stroke([(VOID, 2.6), (light(0.62), 5.4)])
    for trace in TRACES:
        pen.path(trace)
    pen.stroke(light(0.3))
    pen.stroke_width(1)
    for x, y, name in CELLS:
        if name == ".":
            pen.lines([(x - 3, y, x + 3, y), (x, y - 3, x, y + 3)])
    pen.fill("#15303b")
    pen.stroke(light(0.9))
    pen.stroke_width(1.5)
    for x, y, name in CELLS:
        if name == "o":
            pen.path(shapes.xywh(x - 9, y - 9, 18, 18, corner_radius=5, corner_shape="bevel"))
    x, y = cell(0, 1)
    pen.no_fill()
    pen.polygon([(x - 48, y - 20), (x - 62, y - 20), (x - 62, y + 20), (x - 48, y + 20)], closed=False)
    pen.no_stroke()
    pen.fill(light(0.9))
    pen.polygon([(x - 104, y - 11), (x - 86, y), (x - 104, y + 11)])
    pen.fill(light(0.55))
    for bar in range(4):
        pen.rect(x - 52 + 8 * bar, y - 2, 5, 4)


def node(x, y, name):
    """A node that was bought, in the light of its kind, framed and named."""
    heart, rim = KINDS[name]
    return [
        bracketed(x - 20, y - 20, 40, 40, 8, 1.3, light(0.75)),
        at(x - 12, y - 12, 24, 24, border_radius=6, corner_shape="bevel", border=(1.8, "solid", rim),
           background=radial_gradient(rim, (heart, 0.42), mix(heart, "black", 0.5), at="38% 30%"),
           box_shadow=Shadow(0, 0, 12, color=with_alpha(heart, 0.8))),
        text(name, classes="capitals kind", color=rim, position="absolute", left=x + 22, top=y - 31),
    ]


def power_node():
    """The brass node that is spent here, the one warm thing on the sheet."""
    return box(
        at(1, 12, 44, 20, border_radius=10, background=linear_gradient("to right", "#6a5114", "#d9ae3a", "#4d3a0e")),
        at(1, 2, 44, 20, border_shape=shapes.ellipse(), border="1px solid #ffe9a6",
           background=linear_gradient("135deg", "#f4d77a", "#9a7a22")),
        at(13, 7, 20, 9, border_shape=shapes.ellipse(), border="1.2px solid #6a5114"),
        position="relative", width=46, height=34)


def header():
    return [
        at(146, 16, 668, 58, text(BENCH["weapon"], classes="capitals title", padding_left=12),
           align_items="center", justify_content="center"),
        row(text(BENCH["bench"], classes="capitals tag"), text(BENCH["repair"], classes="caption"),
            position="absolute", left=40, top=40, height=30, gap=14, align_items="center"),
        row(text("POWER NODES", classes="caption"), power_node(),
            text(f"{BENCH['nodes']:02d}", classes="capitals numeral"),
            position="absolute", right=28, top=34, height=42, gap=12, align_items="center"),
    ]


def pip(index, statistic, preview):
    """One step of a load bar: filled, empty, or with the next node blinking in it."""
    rim = KINDS[statistic["kind"]][1]
    if index < statistic["filled"]:
        return box(width=32, height=16, border_shape=PIP,
                   background=linear_gradient("#cfeffa", mix("#4d9ab4", rim, 0.3)))
    offered = index == statistic["filled"] and statistic["kind"] == BENCH["offer"]["kind"]
    return box(offered and box(width=32, height=16, border_shape=PIP, background=WHITE, opacity=preview),
               width=32, height=16, border_shape=PIP, stroke=light(0.4), stroke_width=1.1)


def table(preview):
    """What the weapon does: each statistic with its marker, its load and its value, under one rule."""
    columns = dict(display="grid", grid_template_columns="118px 70px 1fr auto", align_items="center")
    return bracketed(
        30, 286, 520, 170, 18, 1.4, light(0.7),
        box(text("SPECIFICATION", text_align="right"), box(), text("NANOCIRCUIT LOAD"),
            text("VALUE", text_align="right"), classes="caption", height=31, margin_bottom=5,
            border_bottom=(1, "solid", light(0.3)), **columns),
        (box(text(statistic["label"], classes="capitals label", text_align="right"),
             box(width=8, height=8, border_radius=4, margin_left=14, background=KINDS[statistic["kind"]][1]),
             row((pip(index, statistic, preview) for index in range(statistic["total"])), gap=4),
             row(text(statistic["value"], classes="capitals value"), text("PTS", classes="caption"), gap=4,
                 align_items="baseline", justify_self="end"),
             height=31, **columns) for statistic in BENCH["statistics"]),
        padding="0 10px")


def rest(shown):
    """Where the card will unfold, marked out while it is shut."""

    def lattice(pen):
        pen.stroke(light(0.3))
        x, y = np.meshgrid(np.arange(26, 360, 24), np.arange(26, 180, 20))
        pen.lines(np.column_stack([x.ravel() - 1.5, y.ravel(), x.ravel() + 1.5, y.ravel()]))

    return bracketed(562, 286, 380, 192, 10, 1.2, light(0.4), canvas(lattice, classes="layer"), opacity=shown)


def suit(time):
    """The suit along the foot: its health, the last of it failing and catching, its stasis, and the keys."""
    healthy, (low, high) = BENCH["rig"]["healthy"], BENCH["rig"]["stasis"]

    def segment(index):
        shape = dict(width=24, height=12, margin_left=3, border_shape=SEGMENT)
        if index >= healthy:
            return box(stroke=light(0.45), **shape)
        if index < healthy - 1:
            return box(background=HEALTH, opacity=0.9, **shape)
        return box(background="#ffe6a0", **shape, opacity=computed(
            lambda: motion.clamp(motion.noise(time(), 0, 1.4, frequency=3, seed=29, num_octaves=2), 0.12)))

    recharged = computed(lambda: motion.tween(motion.loop(time(), 6), low, high, 1, easing="cubic-out"))
    return row(
        text("R.I.G.", classes="capitals tag", margin_right=8), map(segment, range(BENCH["rig"]["segments"])),
        text("STASIS", classes="capitals tag", margin="0 10px 0 28px"),
        box(box(height=6, background=linear_gradient("to right", light(0.6), WHITE), transform_origin="left",
                scale_x=recharged), width=170, padding=2, border=(1, "solid", light(0.55))),
        box(flex_grow=1), row((text(hint, classes="capitals hint") for hint in BENCH["hints"]), gap=26),
        position="absolute", left=40, right=30, top=488, height=24, align_items="center")


# What the hand does.


def beat(time, name, low=0.0, high=1.0, easing="cubic-in-out"):
    """A number that goes from `low` to `high` as a beat of the hand begins, and back as it ends."""
    begins, there, goes, gone = BENCH["choreography"][name]
    return computed(lambda: motion.lerp(low, high, motion.envelope(
        LOOP * motion.loop(time(), LOOP) - begins, goes - begins, attack=there - begins, release=gone - goes,
        easing=easing)))


def spark(trace, index, time):
    """Current that runs along a trace, over and over."""
    period = 1.1 + trace.length() / 260
    along = computed(lambda: motion.loop(time() + 0.61 * index, period))
    return at(0, 0, 14, 2.4, border_radius=1.2, background=WHITE, offset_path=trace,
              offset_distance=computed(lambda: f"{along():%}"), box_shadow=Shadow(0, 0, 8, 1, color=LIGHT),
              opacity=computed(lambda: motion.envelope(along(), 0.85, attack=0.15, release=0.15)))


def bracket(time):
    """What closes on the socket as the cursor lands."""
    x, y = SELECTED
    return bracketed(x - 21, y - 21, 42, 42, 11, 2.2, WHITE, opacity=beat(time, "brackets", easing="cubic-out"),
                     scale=beat(time, "brackets", 1.9, 1, easing="cubic-out"))


def cursor(time):
    """A pointer that crosses from where the hand rested to the socket and back, never quite still."""
    (left, top), (x, y) = BENCH["resting"], SELECTED

    def axis(start, end, seed):
        place = beat(time, "cursor", start, end)
        return computed(lambda: place() + motion.noise(time(), -1.5, 1.5, frequency=5, seed=seed))
    return at(0, 0, 18, 18, border_shape=POINTER, background=WHITE, filter=f"drop-shadow(0 0 3px {LIGHT})",
              translate_x=axis(left, x + 8, "x"), translate_y=axis(top, y + 8, "y"))


def scan(time):
    """A band of brighter light that crosses the sheet from top to foot, and shows on nothing beside it."""
    band = at(0, -110, 960, 110, translate_y=computed(lambda: 640 * motion.loop(time(), 4.5)),
              background=linear_gradient(light(0), (light(0.08), 0.6), (white(0.2), 0.88), (light(0), 1)))
    return box(band, classes="layer", border_shape=SHEET, overflow="hidden")


def card(time):
    """What the socket offers: it widens from a line, opens, and then the weapon draws itself in."""
    offer = BENCH["offer"]
    drawn = beat(time, "draw", easing="quad-in-out")
    return at(
        570, 294, 364, 176,
        bracketed(-8, -8, 380, 192, 20, 1.8, white(0.9)),
        row(text(offer["node"], classes="capitals tag"),
            text(offer["raise"], classes="capitals label", color=KINDS[offer["kind"]][1]),
            classes="spread", height=37, padding_top=4, border_bottom=(1, "solid", light(0.35))),
        at(2, 36, 360, 108, border_shape=shapes.contain(SCHEMATIC, view_box=(0, 0, 360, 108)), stroke_end=drawn,
           stroke=[Stroke(WHITE, 1.3), Stroke(light(0.28), 4.5)]),
        row((row(text(term, classes="caption"), text(words, classes="capitals label"), gap=10, align_items="baseline")
             for term, words in offer["terms"]),
            classes="spread", position="absolute", inset="auto 16px 4px", height=24),
        padding="0 16px", border_radius=10, corner_shape="bevel", border=(1.3, "solid", light(0.75)),
        background=linear_gradient(light(0.16), light(0.07)),
        opacity=beat(time, "widen"), scale_x=beat(time, "widen", 0.02), scale_y=beat(time, "open", 0.02))


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=2.5, duration=LOOP,
        tags=("Interfaces/Game", "Geometry/Diagrams"))
def ds2_bench():
    time = use_time()
    supply = computed(lambda: motion.noise(time(), 0.84, 1, frequency=9, seed=11, num_octaves=3))
    asking = beat(time, "preview")
    preview = computed(lambda: asking() * motion.square(time(), 0.2, 0.9, period=0.8))
    x, y = SELECTED

    thrown = Tree(WIDTH, HEIGHT, stylesheet=STYLESHEET)
    thrown.render(at(
        *PANEL,
        canvas(sheet, classes="layer"), canvas(circuit, classes="layer"), scan(time),
        (spark(trace, index, time) for index, trace in enumerate(TRACES)),
        bracketed(*np.subtract(cell(0, 1), (76, 38)), 64, 76, 12, 1.5, light(0.8)),
        (node(*place) for place in CELLS if place[-1] in KINDS),
        header(), table(preview), rest(beat(time, "widen", 1, 0)), suit(time),
        at(x - 6, y - 6, 12, 12, border_radius=3, corner_shape="bevel", background=WHITE,
           opacity=computed(lambda: motion.sine(time(), 0.15, 1, period=1.4))),
        bracket(time), card(time), cursor(time)))
    hologram = shader(PROJECTION, thrown, stack(thrown).blurred(3), stack(thrown).blurred(13),
                      fringe=FRINGE, row=ROW, slip=SLIP)
    mirrored = shader(FLOOR, filters.blur(thrown, (5, 16)), light=LIGHT, foot=FOOT,
                      vanishing=VANISHING, horizon=HORIZON, wall=WALL)

    lights = dict(classes="layer", mix_blend_mode="plus-lighter", opacity=supply)
    return box(
        canvas(room, classes="layer"), canvas(floor, classes="layer"),
        image(mirrored, **lights),
        canvas(bench, classes="layer"),
        image(shader(THROW, light=LIGHT, lens=LENS, foot=FOOT, spread=SPREAD), **lights),
        canvas(lambda pen: draw_motes(pen, time()), **lights),
        image(hologram, **lights),
        background=VOID, stylesheet=STYLESHEET)
