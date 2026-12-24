"""The pause menu of Persona 3 Reload: nine commands strewn like stickers over a rippling blue sea.

Every command stands at its own place, angle and depth, so that they lap
over one another. The one chosen is black on a white wedge that beats like a
heart, over a pink wedge set askew and a red misprint of itself, and two
triangles point at it. Behind them lie the number of the command, turned on
its side, and the sea: five flat bands of colour under patches of light that
move six times a second and not more. The date is at the top left, the party
of four with what health and spirit they have left at the right.

As it opens, the commands drop into place from the bottom one up, the party
slides in from the right card by card, and the triangles arrive last on a
spring that overshoots three times.

EDIT THESE FIRST
  COMMANDS: a name, its left, top and angle, its depth among the others and its colour.
  SELECTED: the command on the wedge.
  PARTY: a name, a level, and the health and spirit left, each of how much.
  RIPPLES: how many times a second the light on the water moves.
"""

from sigil import fills, motion, shapes, sketch
from sigil.compositor import shader
from sigil.elements import Shadow, box, linear_gradient, row, rule, text
from sigil.signals import computed, signal

NAVY, SLATE, PINK, RED = "#031f64", "#5d6a88", "#fd77d9", "#ff0000"
CYAN, AQUA, SKY = "#7de6fd", "#77fefc", "#0bc8ff"
HEALTH, SPIRIT = ("#c4ffe0", "#8ce8a0"), ("#94ffff", "#6ab8ff")  # each bar from its top to its foot

COMMANDS = [
    ("SKILL", 92, 106, -24.6, 3, "#6ae6fb"),
    ("ITEM", 119, 145, -9.2, 1, SKY),
    ("EQUIP", 93, 182, -17.9, 4, "#6ae6fb"),
    ("PERSONA", 62, 221, -17.4, 9, AQUA),
    ("STATS", 112, 266, 1.8, 1, "#0ccbff"),
    ("QUEST", 78, 309, -12.6, 5, "#68e8fc"),
    ("SOCIAL LINK", 89, 341, -7.5, 2, "#68fdf9"),
    ("CALENDAR", 64, 387, -1.5, 6, "#68e8fc"),
    ("SYSTEM", 106, 440, 12.5, 3, "#0bcbfb"),
]
SELECTED = "PERSONA"
PARTY = [
    ("MAKOTO", 42, (312, 380), (88, 150)),
    ("YUKARI", 41, (268, 296), (121, 164)),
    ("JUNPEI", 41, (355, 355), (42, 96)),
    ("MITSURU", 43, (241, 302), (149, 188)),
]
RIPPLES = 6
HEARTBEAT = motion.keyframes([(0, 1), (0.1, 1.05, "quad-out"), (0.15, 1)])  # once every 0.6 seconds

# The sea from its surface down, each band as deep as the share of the height it ends at.
BANDS = [("#060a2b", 0.309), ("#0c124c", 0.48), ("#1b38f0", 0.768), ("#3351ff", 0.813), ("#fcfefe", 1)]

WEDGE = shapes.polygon([(0, 0), (1, 0.2), (0.96, 0.8), (0, 1)])
CARD = shapes.parallelogram("9deg")

# Light lies where two readings of one noise are far enough apart: large pale patches over small green ones.
RIPPLE = """
fn chance(cell: vec2<f32>) -> f32 {
    let place = bitcast<vec2<u32>>(vec2<i32>(cell));     // whole numbers, which every device multiplies alike
    let mixed = 1103515245u * ((place >> vec2<u32>(1u)) ^ place.yx);
    return f32((1103515245u * (mixed.x ^ (mixed.y >> 3u))) >> 8u) / 16777216.0;
}

fn noise(at: vec2<f32>) -> f32 {
    let cell = floor(at);
    let part = smoothstep(vec2<f32>(0.0), vec2<f32>(1.0), at - cell);
    let above = mix(chance(cell), chance(cell + vec2<f32>(1.0, 0.0)), part.x);
    let below = mix(chance(cell + vec2<f32>(0.0, 1.0)), chance(cell + vec2<f32>(1.0, 1.0)), part.x);
    return mix(above, below, part.y);
}

fn patches(at: vec2<f32>, drift: vec2<f32>, scale: f32, apart: f32) -> f32 {
    let moved = at - drift * params.time;
    return step(apart, abs(noise(moved * scale) - noise((moved + 0.5) * scale)));
}

fn light(at: vec2<f32>) -> vec4<f32> {
    let large = params.pale * patches(at, vec2<f32>(0.03, 0.01), 13.0, 0.48);
    let small = params.green * patches(at, vec2<f32>(0.02, 0.115), 21.0, 0.79);
    return (large + small * (1.0 - large.a)) * smoothstep(0.30, 0.55, at.y);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * frame.resolution / frame.resolution.y;
    let unit = frame.pixel_ratio / frame.resolution.y;
    var sum = vec4<f32>(0.0);
    for (var tap = 0; tap < 16; tap++) {                 // sixteen readings about the point soften the edge
        let away = vec2<f32>(f32(tap % 4), f32(tap / 4)) - 1.5;
        sum += light(at + away * unit);
    }
    return sum / 16.0;
}
"""

STYLESHEET = [
    rule(":root", background=NAVY, color="white", font_family="Helvetica", font_size=11),
    rule(".placed", position="absolute"),
    rule(".sea", position="absolute", inset=0),
    # Heavy letters, set tight, then narrowed and leaned like an italic about where their baseline begins.
    rule(".heavy", font_family="Avenir Next Condensed", font_weight=900, letter_spacing="-0.09em",
         scale_x=0.94, skew_x="-9deg", translate_x="-0.04em", transform_origin="0% 73%"),
    rule(".ringed", text_stroke=(2, SLATE), paint_order="stroke"),
    rule(".lifted", text_shadow=Shadow(0, 0, 6, color="#00000080")),
    rule(".command", transition="translate 400ms quint-out, opacity 400ms quad-out",
         starting_style=dict(translate_y=-30, opacity=0)),
    rule(".sticker", transform_origin="47% 50%"),  # the middle of what is drawn, once it is narrowed
    rule(".label", font_size=41, text_stroke=(1.8, SLATE)),
    rule(".wedge", position="absolute", width=250, height=68, border_shape=WEDGE, rotate="8deg"),
    rule(".arrow", position="absolute", inset=0),
    rule(".card", width=246, height=52, padding=(7, 17), gap=2, rotate="-4deg", border_shape=CARD,
         background=linear_gradient("to right", "#05296bc7", "#054d9e8c"), stroke="#ffffff8c", stroke_width=1.4,
         transition="translate 440ms quint-out, opacity 360ms quad-out",
         starting_style=dict(translate_x=46, opacity=0)),
    rule(".button", width=32, height=32, border_radius=16, align_items="center", justify_content="center",
         background="#031f64cc", stroke="white", stroke_width=3, font_size=14, color="white"),
]


def sea(time):
    """The bands, a cloudiness and a tint over them, the light on the water, and a darkness at the foot."""
    edges = [0, *(edge for _, edge in BANDS)]
    bands = linear_gradient(*((color, place) for (color, bottom), top in zip(BANDS, edges) for place in (top, bottom)))
    held = computed(lambda: motion.hold(time(), frequency=RIPPLES))
    return [
        box(classes="sea", background=[bands, linear_gradient(NAVY, "#015fcc")]),
        box(classes="sea", background=fills.turbulence(type="fractalNoise", base_frequency=0.006, num_octaves=4),
            mix_blend_mode="soft-light", opacity=0.2),
        box(classes="sea", background="#007fd21f"),
        box(classes="sea", background=computed(
            lambda: shader(RIPPLE, time=held(), pale="rgb(150 227 240 / 0.47)", green="rgb(84 237 234 / 0.255)"))),
        box(classes="sea", background=[linear_gradient(("#00fcf224", 0), ("#00fcf200", 0.42)),
                                       linear_gradient(("#00106d00", 0.6), ("#00106de0", 1))]),
    ]


def number(chosen):
    """The number of the command chosen, larger than all else and turned a quarter round."""
    index = [name for name, *_ in COMMANDS].index(chosen) + 1
    return text(f"{index:02}", classes="placed", left=450, top=306, z_index=1, translate_x="-50%", translate_y="-50%",
                rotate="90deg", scale_x=0.88, font_family="Avenir Next Condensed", font_size=220, font_weight=900,
                letter_spacing="-0.057em", color="#3c4a78", mix_blend_mode="screen", opacity=0.85,
                transition="opacity 500ms quad-out", starting_style=dict(opacity=0))


def command(name, left, top, angle, depth, color, *, delay, pulse):
    placed = dict(position="absolute", left=left, rotate=f"{angle}deg", z_index=depth, transition_delay=delay)
    if name != SELECTED:
        return box(text(name, classes="label heavy ringed lifted"), classes="command sticker", top=top, color=color,
                   **placed)
    return box(
        box(classes="wedge", left=10, top=3, background=PINK),
        box(box(text(name, classes="heavy"), classes="placed sticker", left=23, top=3, rotate="-8deg", color=RED),
            classes="wedge", top=-6, left=0, background="white", overflow="hidden", scale=pulse),
        text(name, classes="placed heavy", left=20, top=-2, color="black"),
        classes="command", top=top - 12, width=264, height=78, font_size=50, **placed,
    )


def arrow(time):
    """Two triangles that fly in along a diagonal and ring about the place they point from."""
    _, left, top, *_ = next(each for each in COMMANDS if each[0] == SELECTED)
    away = computed(lambda: motion.spring(time() - 0.4, 40, 0, period="391ms", damping_ratio=0.215))
    return box(
        box(classes="arrow", background=RED, translate_x=1, translate_y=5,
            border_shape=shapes.inscribed(shapes.regular_polygon(3, start="2deg"))),
        box(classes="arrow", background="white", border_shape=shapes.inscribed(shapes.regular_polygon(3, start=0))),
        classes="placed", left=60 + left - 46, top=70 + top + 12, width=36, height=36, z_index=7, rotate="-16deg",
        translate_x=away, translate_y=computed(lambda: -away()),
        transition="opacity 60ms quad-out 400ms", starting_style=dict(opacity=0),
    )


def date():
    return box(
        row(text("07/22", classes="heavy ringed lifted", font_size=38),
            box(text("SUNDAY", color=AQUA), text("EVENING", color=CYAN), gap=3, margin=(0, 0, 5, 6),
                letter_spacing=2.6),
            align_items="flex-end"),
        box(width=168, height=2, margin=(7, 0, 5), background=linear_gradient("to right", "#ffffffd9", "#ffffff00")),
        text("IWATODAI DORM", letter_spacing=2.2),
        classes="placed", left=44, top=34, z_index=8,
        transition="translate 420ms quint-out, opacity 340ms quad-out", starting_style=dict(translate_x=-30, opacity=0),
    )


def title():
    return box(
        text(SELECTED, classes="heavy ringed lifted", font_size=30, margin_right=-6),
        row(text("COMMAND", font_size=12, letter_spacing=2, color=CYAN),
            box(width=120, height=2, background="#ffffffcc"), gap=8, align_items="center"),
        classes="placed", top=40, right=43, z_index=8, gap=6, align_items="flex-end",
        transition="translate 400ms quint-out, opacity 300ms quad-out", starting_style=dict(translate_x=36, opacity=0),
    )


def bar(label, left, most, colors):
    return row(
        text(label, width=16, letter_spacing=1.4, color=colors[1]),
        box(box(width=84 * left / most, height=6, background=linear_gradient(*colors)),
            width=84, background="#000d2e8c"),
        text(f"{left}/{most}", letter_spacing=0.6),
        gap=6, height=8, align_items="center", font_size=9,
    )


def member(index, name, level, health, spirit):
    return box(
        row(text(name, classes="heavy ringed", font_size=17, text_stroke=(1, SLATE)),
            text(f"LV {level}", font_size=10, letter_spacing=1.6, color=CYAN),
            height=18, justify_content="space-between", align_items="flex-end"),
        bar("HP", *health, HEALTH),
        bar("SP", *spirit, SPIRIT),
        classes="card", transition_delay=motion.stagger(index, "60ms"),
    )


def prompts():
    return row(
        box("O", classes="button"), text("CONFIRM", margin=(0, 22, 0, 8)),
        box("X", classes="button"), text("BACK", margin_left=8),
        classes="placed", right=41, bottom=28, z_index=8, align_items="center", color=CYAN, letter_spacing=1.5,
        transition="opacity 400ms quad-out 250ms", starting_style=dict(opacity=0),
    )


@sketch(size=(900, 640), capture_at=6, tags=("Interfaces/Game",))
class PersonaMenu:
    def setup(self):
        self.time = signal(0.0)
        pulse = computed(lambda: HEARTBEAT(self.time() % 0.6))
        # From the bottom command up, which is the order they arrive in.
        commands = [command(*each, delay=motion.stagger(index, "33ms"), pulse=pulse)
                    for index, each in enumerate(reversed(COMMANDS))]
        return box(
            sea(self.time),
            number(SELECTED),
            box(commands, classes="placed", left=60, top=70, width=450, height=530, z_index=2),
            arrow(self.time),
            date(),
            title(),
            box((member(index, *each) for index, each in enumerate(PARTY)),
                classes="placed", right=41, bottom=74, z_index=8, gap=7),
            prompts(),
            stylesheet=STYLESHEET,
        )

    def update(self):
        self.time.set(self.context.clock.time)
