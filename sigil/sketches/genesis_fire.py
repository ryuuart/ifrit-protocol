"""The wall of fire of the Genesis Demo, 1982: a thousand explosions that go off in turn as a ring runs over a planet.

A plate of figures, white on black as a slide of its year was. The picture is
a planet's limb. A blow lands on it just past the left edge, and from there a
front spreads over the ground. Each particle system it reaches throws up
sparks for fifty frames of film, and those along the limb stand up behind it
as a wall. A spark is a streak half a frame of motion long; its light is added
to what is there, so red turns orange and yellow where many lie over one
another. Nothing is painted yellow. The ground is lit by one lamp that rides
the front.

Everything goes by frames of film, 24 a second, and begins again after ten
seconds. The plan at the upper left is the same planet seen from above, and
the last row of the census counts what burns now. The words are in
`content.json`, beside this file.

EDIT THESE FIRST
  SEED, DECAY — the light of one spark, and how much of it is gone after a frame.
  SPREAD — how far the front runs in a frame.
  BIRTHS, SPEED, GRAVITY, LIFE — how one explosion burns.
  SPACING, DEPTH — how far the particle systems are from one another, and how deep the wall of them is.
"""

import json
import re
from math import log10, radians, sin, tau
from pathlib import Path as File

import numpy as np

import sigil.io
from sigil import Frame, Gradient, Graphics, Path, motion, physics, sketch, use_frame, use_time
from sigil.color import with_alpha
from sigil.compositor import layer, shader, stack
from sigil.elements import Element, box, canvas, column, grid, image, row, rule, span, text, var
from sigil.glyphs import Move, enter
from sigil.signals import Readable, computed, signal

WORDS = json.loads(File(__file__).with_suffix("").joinpath("content.json").read_text())
FILM, LOOP = 24, 240                                    # frames a second, and of the whole shot

# One explosion. Lengths are units of the picture, times are frames of film.
SEED, SEED_VARIANCE = np.array([0.220, 0.050, 0.009]), 0.35
DECAY = SEED / (34, 12, 8.5)                            # green and blue go quickly, and red more slowly
BIRTHS, BIRTHS_VARIANCE, WINDOW = 46, 15, 52.8          # sparks a frame at first, and none once the window is past
SPEED, GRAVITY, CONE = (10.2, 19.8), 1.02, radians(34)
LIFE, SIZE, MOUTH = (22, 46), (2.4, 5.4), 26            # how long a spark may last, how wide, and half its source
SPREAD, SPACING, DEPTH = 7.25, 44, 150
PLAN = 40                                               # of so many systems one is shown in the plan

# The picture, and the planet in it, far larger than it.
STAGE, TOP = (888, 666), 166
MIDDLE, RADIUS = np.array([444, 1620]), 1150
IMPACT = np.array([-0.4556, -0.8902, 0])                # from the middle to the blow: across, down, toward us
ALONG = np.array([0.8902, -0.4556, 0])                  # from there along the limb

OVERLAPS = [1, 2, 3, 4, 5, 8, 12, 16, 20, 28, 40, 60, 85, 111]
DIPPER = [                                              # name, where, magnitude, and how far off its name stands
    ("Alkaid", 451.5, 61, 1.85, 9, -5), ("Mizar", 533, 94.6, 2.23, 6, -16), ("Alioth", 610.6, 103, 1.77, 2, 7),
    ("Megrez", 679.4, 115.6, 3.31, 6, 5), ("Phecda", 696.6, 149.2, 2.44, -4, 8), ("Merak", 799.8, 132.4, 2.37, 9, -5),
    ("Dubhe", 799.8, 77.8, 1.79, 9, -5),
]
SUN = 602, 69

INK, CYAN = "#050508", "#5cc3e2"
FACE = "Helvetica Neue, Helvetica, Arial"

STYLESHEET = [
    rule(":root", background=INK, color="#aab1c0", font_family=FACE, font_size=11, line_height=1.35,
         variables=dict(bone="#f1f2f5", dim="#7d8597", hair="#2b303b", cyan=CYAN, hot="#ff9a4a", earth="#8a7350")),
    rule(".place", position="absolute"),
    rule(".title", color=var("bone"), font_size=57, font_weight=800, letter_spacing=-2.2, line_height=1),
    rule(".head", color=var("bone"), font_size=12.5, font_weight=700, letter_spacing=-0.1),
    rule(".figures", font_variant_numeric="tabular-nums"),
    rule(".bone", color=var("bone")), rule(".dim", color=var("dim")), rule(".cyan", color=var("cyan")),
    rule(".hot", color=var("hot")), rule(".strong", font_weight=700), rule(".small", font_size=9),
    rule(".law", font_family="Times New Roman, Times", font_style="italic", font_size=17.5, line_height=1.42,
         color=var("bone")),
    rule(".section", border_top=(1, "solid", var("hair")), padding_top=8, gap=7, transition="500ms ease-out",
         starting_style=dict(opacity=0, translate_y=10)),
    rule(".late", transition="opacity 500ms 1200ms", starting_style=dict(opacity=0)),
    rule(".inset", background=with_alpha(INK, 0.88), border=(1, "solid", var("hair")), padding=12),
    rule(".cell", background="#000", border=(1, "solid", var("hair")), height=62, overflow="hidden"),
]

# The bare planet: a ball of rock under rolling noise and craters, lit faintly by the stars and warmly by a lamp.
PLANET = """
fn chance(at: vec3<f32>) -> vec3<f32> {
    let mixed = vec3<f32>(dot(at, vec3<f32>(127.1, 311.7, 74.7)), dot(at, vec3<f32>(269.5, 183.3, 246.1)),
                          dot(at, vec3<f32>(113.5, 271.9, 124.6)));
    return fract(sin(mixed) * 43758.5453);
}

fn noise(at: vec3<f32>) -> f32 {
    let cell = floor(at);
    let part = fract(at);
    let eased = part * part * (3.0 - 2.0 * part);
    var level = 0.0;
    for (var corner = 0; corner < 8; corner++) {
        let step = vec3<f32>(f32(corner & 1), f32((corner >> 1) & 1), f32((corner >> 2) & 1));
        let share = mix(1.0 - eased, eased, step);
        level += share.x * share.y * share.z * chance(cell + step).x;
    }
    return level;
}

// How high the ground stands for craters of one size: a bowl, a rim, and a slope that dies away outside it.
fn craters(at: vec3<f32>, often: f32) -> f32 {
    let cell = floor(at);
    var height = 0.0;
    for (var near = 0; near < 27; near++) {
        let there = cell + vec3<f32>(f32(near % 3), f32((near / 3) % 3), f32(near / 9)) - 1.0;
        let drawn = chance(there);
        if (fract(drawn.x * 17.0) > often) { continue; }
        let wide = 0.16 + 0.34 * drawn.y * drawn.y;
        let away = length(at - there - 0.25 - 0.5 * drawn) / wide;
        let bowl = min(away * away - 1.0, 0.0);
        let rim = exp(-18.0 * (away - 1.0) * (away - 1.0)) * 0.5;
        height += (bowl + rim) * wide;
    }
    return height;
}

fn ground(place: vec3<f32>) -> f32 {
    // Turned, so that the grid the noise is made on does not stand upright in the picture.
    let at = mat3x3<f32>(0.36, 0.48, -0.8, -0.8, 0.6, 0.0, 0.48, 0.64, 0.6) * place;
    return (noise(at * 9.0) - 0.5) * 0.050 + (noise(at * 31.0) - 0.5) * 0.016 + (noise(at * 120.0) - 0.5) * 0.0045
         + (noise(at * 330.0) - 0.5) * 0.0016
         + craters(at * 11.0, 0.6) * 0.036 + craters(at * 27.0 + 5.0, 0.55) * 0.016
         + craters(at * 70.0 + 9.0, 0.5) * 0.0062;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let from_middle = (uv * params.stage - params.middle) / params.radius;
    let reach = length(from_middle);
    let cover = clamp((1.0 - reach) * params.radius * frame.pixel_ratio + 0.5, 0.0, 1.0);
    if (cover <= 0.0) { return vec4<f32>(0.0); }
    let flat_part = from_middle / max(reach, 1.0);
    let up = vec3<f32>(flat_part, sqrt(max(1.0 - dot(flat_part, flat_part), 0.0)));

    let across = normalize(vec3<f32>(-up.y, up.x, 0.0));
    let along = cross(up, across);
    let step = 0.9 / params.radius;
    let here = ground(up);
    let slope = vec2<f32>(ground(up + across * step) - here, ground(up + along * step) - here) / step;
    let normal = normalize(up - smoothstep(0.03, 0.4, up.z) * (across * slope.x + along * slope.y));

    // The lamp hangs over the ground a little on our side of the front's foot, and its pool of light is round to us.
    let away = length(from_middle - params.foot) * params.radius;
    let lamp = normalize(vec3<f32>(params.foot * 1.10, 0.34) - up);
    let falling = pow(1.0 + pow(away / 118.0, 2.0), -1.6);
    let warm = max(dot(normal, lamp), 0.0) * falling * params.burning * 1.7;

    let rock = 0.72 + 0.5 * (noise(up * 21.0) - 0.5) + 0.35 * (noise(up * 190.0) - 0.5);
    let stars = pow(max(dot(normal, normalize(vec3<f32>(0.66, -0.36, 0.42))), 0.0), 1.3);
    let color = rock * (vec3<f32>(0.205, 0.200, 0.190) * stars + vec3<f32>(0.016, 0.017, 0.022)
                        + warm * mix(vec3<f32>(0.95, 0.27, 0.055), vec3<f32>(1.25, 0.62, 0.22), falling * falling));
    return vec4<f32>(min(color, vec3<f32>(1.0)), 1.0) * cover;
}
"""


def overlap(count):
    """The colour where so many new sparks lie over one another: each channel adds until it is full."""
    return tuple(np.minimum(count * SEED, 1))


class Cloud:
    """The sparks of any number of explosions, each at its place with its way up, moved on a frame of film at a time."""

    def __init__(self, places, ups, seed: int, scale=1.0):
        self.places, self.ups, self.scale = np.asarray(places), np.asarray(ups), scale
        self.sparks = physics.Points(time_step=1)
        self.chance = np.random.default_rng(seed)
        self.burst([], [])                              # none, but with every number that a spark carries

    def burst(self, systems, counts):
        """From each of these systems as many new sparks as its count, thrown its way up within the cone."""
        system = np.repeat(np.asarray(systems, int), np.asarray(counts, int))
        many, draw, up = len(system), self.chance.uniform, self.ups[system]
        tangent = up[:, ::-1] * (-1, 1)
        lean = draw(-CONE, CONE, many)[:, None]
        born = self.places[system] + tangent * draw(-MOUTH, MOUTH, many)[:, None] * self.scale
        thrown = draw(*SPEED, many)[:, None] * self.scale * (up * np.cos(lean) + tangent * np.sin(lean))
        # A mouth throws all through a frame and not only as it begins, so a spark has gone some of its first way.
        self.sparks.add(born + thrown * draw(-1, 0, many)[:, None], thrown, lifetime=draw(*LIFE, many),
                        system=system, born=born, size=draw(*SIZE, many),
                        light=SEED * draw(1 - SEED_VARIANCE, 1 + SEED_VARIANCE, (many, 3)))

    def clear(self):
        self.sparks.keep(np.zeros(len(self.sparks), bool))

    def step(self):
        """One frame: every spark falls toward the ground its own explosion stands on, and goes out there."""
        sparks = self.sparks
        sparks.step(1, lambda positions, velocities: -GRAVITY * self.up)
        above = np.sum((sparks.positions - sparks.values["born"]) * self.up, axis=1)
        sparks.keep((above > -2) & (self.light.sum(axis=1) > 0.02))

    @property
    def up(self):
        """The way up for each spark: that of the system which threw it."""
        return self.ups[self.sparks.values["system"].astype(int)]

    @property
    def light(self):
        return np.maximum(self.sparks.values["light"] - DECAY * self.sparks.ages[:, None], 0)

    @property
    def streaks(self):
        """The streak of each spark, the way it goes in half a frame: from, to, how wide, and its light.

        They come in an order drawn by chance. Light adds up to the same in
        any, and marks thrown from one mouth in a row would each be laid over
        the one before, which takes the device a pass for each.
        """
        ends, size = self.sparks.positions, self.sparks.values["size"]
        way = self.sparks.velocities / 2
        short = np.maximum(size / 2 / np.maximum(np.hypot(*way.T), 1e-6), 1)
        order = self.chance.permutation(len(ends))
        return tuple(each[order] for each in (ends - way * short[:, None], ends, size, self.light))


#: A spark a unit long and `ACROSS` wide, white, with its light falling off to either side.
ACROSS = 8
FALLOFF = np.array([0.2, 0.7, 1, 1, 1, 1, 0.7, 0.2])
STREAK = sigil.io.image(np.round(255 * np.column_stack([np.ones((ACROSS, 3)), FALLOFF])).astype(np.uint8)[:, None])
#: The same without the falling off, four corners and no picture.
QUAD = Path.rect(-0.5, -ACROSS / 2 + 1, 1, ACROSS - 2)


def draw_streaks(pen: Graphics, streaks, mark=STREAK, **how):
    begins, ends, size, light = streaks
    across, down = (ends - begins).T
    pen.fill("white")
    pen.no_stroke()
    pen.instances(mark, (begins + ends) / 2, rotate=np.arctan2(down, across), tint=light,
                  scale=np.column_stack([np.hypot(across, down), size / ACROSS]), **how)


def over_ground(distance, turn=0.0):
    """The way up at a place so far from the blow, along the limb or at a turn from it toward us."""
    angle, turn = np.asarray(distance)[..., None] / RADIUS, np.asarray(turn)[..., None]
    return IMPACT * np.cos(angle) + np.sin(angle) * (np.cos(turn) * ALONG + np.sin(turn) * (0, 0, 1))


def systems():
    """The way up at each particle system, and how far it is from the blow: as many to a ring as the ring is long."""
    chance = np.random.default_rng(1982)
    for ring in np.arange(SPACING / 2, 2.6 * RADIUS, SPACING):
        many = round(tau * RADIUS * sin(ring / RADIUS) / SPACING)
        distances = ring + chance.uniform(-SPACING / 2, SPACING / 2, many)
        turns = (np.arange(many) + chance.random(many)) * tau / many
        yield np.column_stack([over_ground(distances, turns), distances])


SYSTEMS = np.concatenate(list(systems()))
#: Those of the wall: the ones along the limb, as far as the picture goes.
WALL = SYSTEMS[(np.abs(SYSTEMS[:, 2] * RADIUS) < DEPTH) & (np.abs(SYSTEMS[:, 0] * RADIUS) < STAGE[0] / 2 + 80)
               & (SYSTEMS[:, 1] < 0)]


# The picture.


def soft_dot() -> Graphics:
    """A round light of radius 1, bright in the middle."""
    dot = Graphics(2, 2)
    dot.no_stroke()
    dot.fill(Gradient.radial(0, 0, 1, [("white", 0), ("#ffffffc0", 0.25), ("#ffffff20", 0.6), ("#ffffff00", 1)]))
    dot.circle(0, 0, 1)
    return dot


DOT = soft_dot()


def draw_sky(pen: Graphics):
    """Stars, four times as many with every magnitude, in the colours of a bright-star catalogue."""
    chance = np.random.default_rng(5)
    colors = np.array([(0.68, 0.78, 1), (0.84, 0.89, 1), (1, 1, 1), (1, 0.91, 0.72), (1, 0.77, 0.54), (1, 0.62, 0.43)])
    for magnitude, radius in enumerate((3.4, 2.5, 1.9, 1.4, 1.0)):
        many = round(1.232 * 4 ** magnitude)
        light = colors[chance.choice(6, many, p=(0.06, 0.12, 0.2, 0.26, 0.24, 0.12))]
        pen.instances(DOT, chance.uniform((0, 0), STAGE, (many, 2)), scale=radius * chance.uniform(0.7, 1.1, many),
                      tint=np.column_stack([light, chance.uniform(0.35, 1, many)]))
    for _, x, y, magnitude, *_ in [*DIPPER, ("", *SUN, 2.63, 0, 0)]:
        tint = "#fff1cf" if (x, y) == SUN else "#e6edff"
        pen.instances(DOT, [(x, y)], scale=9.5 - 1.7 * magnitude, tint=[tint])


def dipper() -> list[Element]:
    """The Plough as it is from ε Indi, and the sun in it."""
    corners = [(x, y) for _, x, y, *_ in DIPPER]
    lines = Path.polygon([*corners, corners[3]], closed=False)
    x, y = SUN
    return [
        box(classes="place", inset=0, border_shape=lambda width, height: lines, stroke=with_alpha(CYAN, 0.38),
            stroke_width=0.8, transition="stroke_end 900ms 900ms", starting_style=dict(stroke_end=0)),
        *(text(name, classes="place small", left=x + across, top=y + down)
          for name, x, y, _, across, down in DIPPER),
        text("Sol", classes="place small cyan strong", left=x + 8, top=y - 6),
        box(classes="place", left=x - 0.5, top=y - 38, width=1, height=30, background=with_alpha(CYAN, 0.56)),
        column((text(line) for line in WORDS["sun"]), classes="place small cyan", left=x + 6, top=y - 41),
    ]


def plan(front: Readable[float]) -> Element:
    """The planet from above: a ring for a system that waits, and a light for one the front has passed, which cools."""
    size, tilt = 92, 1.02                               # the disc's radius, and how far round from the blow we stand
    toward, across, down = over_ground(RADIUS * tilt), over_ground(RADIUS * (tilt + tau / 4)), np.array([0, 0, 1])
    shown = np.random.default_rng(2).choice(SYSTEMS, len(SYSTEMS) // PLAN, replace=False)
    shown = shown[shown[:, :3] @ toward > 0.05]
    distances = shown[:, 3]

    def seen(ups):
        return size * np.column_stack([ups @ across, ups @ down])

    dots, turns = seen(shown[:, :3]), np.linspace(0, tau, 181)
    cooled, hot = np.array([0.55, 0.27, 0.08]), np.array(overlap(16))

    def draw(pen: Graphics):
        pen.translate(pen.width / 2, pen.height - size - 1)
        pen.no_fill()
        pen.stroke(with_alpha(CYAN, 0.6))
        pen.circle(0, 0, size)
        since = front() - distances
        lit = since >= 0
        pen.stroke("#414d5c")
        pen.instances(Path.circle(0, 0, 1.6), dots[~lit])
        heat = np.exp(-since[lit] / 260)[:, None]
        pen.instances(DOT, dots[lit], scale=3.6 + 1.8 * heat[:, 0], tint=cooled + heat * (hot - cooled))

        ring = over_ground(front(), turns)
        near, points = ring @ toward > 0, seen(ring)
        pen.stroke(CYAN)
        pen.lines(np.hstack([points[:-1], points[1:]])[near[:-1] & near[1:]])
        pen.no_stroke()
        pen.fill("white")
        pen.circle(size * IMPACT @ across, 0, 2)
        pen.fill(CYAN)
        pen.text_style(FACE, 9, letter_spacing=0.6)
        pen.text_on_path("Impact · Keti Bandar · ε Indi", Path.circle(0, 0, size + 6), start_offset="75%",
                         text_anchor="middle")

    return column(canvas(draw, height=205), text(WORDS["plan"][0], classes="bone strong", margin_top=10),
                  text(WORDS["plan"][1].format(PLAN), text_wrap="pretty"),
                  classes="place late small inset", left=20, top=20, width=212)


def bloom(drawing):
    """The light of a drawing spilling over, as it does on film."""
    return stack(drawing, layer(drawing, blur=2.2, opacity=0.5, blend_mode="plus-lighter"),
                 layer(drawing, blur=11, opacity=0.55, blend_mode="plus-lighter"))


def picture(streaks: Readable, film: Readable[int]) -> Element:
    front = computed(lambda: film() * SPREAD)
    burning = computed(lambda: motion.smoothstep(0, 10, film()) * (1 - motion.smoothstep(206, 236, film())))

    def draw_fire(pen: Graphics):
        draw_streaks(pen, streaks(), blend_mode="plus-lighter")

    def draw_blow(pen: Graphics):
        """The flash of the blow, and the ring of it that runs out."""
        since = film() / 26
        if not 0 < since < 1:
            return
        x, y = MIDDLE + RADIUS * IMPACT[:2]
        pen.no_stroke()
        left = (1 - since) ** 3
        pen.fill(Gradient.radial(x, y, 420, [((1, 0.95, 0.85, left), 0), ((1, 0.5, 0.15, 0.6 * left), 0.3),
                                             ((1, 0.4, 0.1, 0), 1)]))
        pen.circle(x, y, 420)
        pen.no_fill()
        pen.stroke((1, 0.7, 0.45, (1 - since) ** 2))
        pen.stroke_width(2)
        pen.circle(x, y, 1 + 420 * motion.ease("cubic-out")(since))

    whole = dict(classes="place", inset=0, width=STAGE[0], height=STAGE[1])
    return box(
        canvas(draw_sky, **whole),
        dipper(),
        canvas(draw_fire, mix_blend_mode="plus-lighter", filter=bloom, **whole),
        image(computed(lambda: shader(PLANET, stage=STAGE, middle=tuple(MIDDLE.tolist()), radius=RADIUS,
                                      foot=tuple(over_ground(front())[:2].tolist()), burning=burning())), **whole),
        canvas(draw_blow, mix_blend_mode="plus-lighter", **whole),
        plan(front),
        blur(film),
        box(classes="place", inset=0, border=(1, "solid", var("hair"))),
        classes="place", left=36, top=TOP, width=STAGE[0], height=STAGE[1], overflow="hidden", background="#030409",
    )


# The figures beside and beneath it.


def section(name, *children, classes="", **style) -> Element:
    words = WORDS[name]
    head = row(text(words["head"], classes="head"), text(words.get("source", ""), classes="small dim"),
               justify_content="space-between", align_items="baseline")
    note = [text(words["note"], classes="small dim", text_wrap="pretty")] if "note" in words else []
    return column(head, *children, *note, classes=f"section {classes}", **style)


def law(line) -> Element:
    """An equation, in which what follows an underscore is sunk."""
    parts = re.split(r"_(\w)", line)
    return text(*(span(part, vertical_align="sub", font_size=11) if at % 2 else part for at, part in enumerate(parts)),
                classes="law")


def census(count: Readable[int], burning: Readable[int]) -> Element:
    def share(particles):
        return f"{100 * motion.clamp((log10(max(particles, 1)) - 3) / 3)}%"

    def entry(words, particles, look, bar):
        track = box(box(classes="place", left=0, top=0, height=6, width=particles, background=var(bar)),
                    position="relative", height=6, background="#1a1e27")
        return [*(text(word, classes=look) for word in words), track]

    words = WORDS["census"]
    scale = row(*(text("10", span(power, vertical_align="super", font_size=6)) for power in "3456"),
                justify_content="space-between", classes="small dim")
    here = ["This", computed(lambda: f"{burning():,}"), computed(lambda: f"{count():,}"),
            computed(lambda: f"{count() / max(burning(), 1):,.0f}")]
    return section("census", grid(
        *(text(word, classes="small dim") for word in words["columns"]), scale,
        *(cell for *entries, particles in words["rows"] for cell in entry(entries, share(particles), "bone", "earth")),
        *entry(here, computed(lambda: share(count())), "cyan", "cyan"),
        grid_template_columns="52px 64px 78px 74px 1fr", align_items="center", row_gap=4, classes="figures",
    ))


def ramp() -> Element:
    swatches = [column(box(height=30, background=overlap(count)), text(str(count), classes="small figures"),
                       gap=4, align_items="stretch", color=var("bone") if count in (5, 20, 111) else var("dim"))
                for count in OVERLAPS]
    return section("ramp", grid(*swatches, grid_template_columns="repeat(14, 1fr)"))


def ways(streaks: Readable) -> Element:
    """The same small cloud three times: painted over itself, added to itself, and added to itself as quads."""
    def cell(name, **how):
        def draw(pen: Graphics):
            pen.translate(pen.width / 2, pen.height - 4)
            draw_streaks(pen, streaks(), **how)

        return column(box(canvas(draw, height=62), classes="cell"), text(name, classes="small bone"), gap=5)

    over, added, quads = WORDS["render"]["cells"]
    return section("render", grid(cell(over), cell(added, blend_mode="plus-lighter"),
                                  cell(quads, mark=QUAD, blend_mode="plus-lighter"),
                                  grid_template_columns="repeat(3, 1fr)", gap=8))


def production() -> Element:
    words = WORDS["production"]
    return section("production", column(*(text(line, classes="bone strong") for line in words["loud"]),
                                        *(text(line) for line in words["quiet"]), gap=2))


def blur(film: Readable[int]) -> Element:
    """The streak of one frame drawn large, beside the way of the spark it is of, which slows as it climbs."""
    velocity, fall, times = np.array([31, -38]), np.array([0, 9.5]), np.arange(9)[:, None]
    places = velocity * times + fall * times ** 2 / 2
    halves = places + (velocity + fall * times) / 2
    way = Path.polygon([velocity * at + fall * at ** 2 / 2 for at in np.linspace(0, 8, 60)], closed=False)

    def draw(pen: Graphics):
        now = film() // 6 % 8
        begin, end, level = 6, 6 + 5.6 * np.hypot(*(halves[now] - places[now])), 23
        streak = np.array([(begin, level)]), np.array([(end, level)]), np.array([11]), np.array([overlap(10)])
        draw_streaks(pen, streak)
        pen.fill("white")
        pen.circle(begin, level, 2.4)
        pen.circle(end, level, 2.4)
        pen.text_style(FACE, 9)
        pen.text("pos(f)", begin - 5, 9)
        pen.text("pos(f + ½)", end - 18, 9)
        pen.fill(CYAN)
        pen.text("0.5 · |v|", (begin + end) / 2 - 16, level + 27)
        pen.stroke(CYAN)
        pen.lines([(begin, level + 14, end, level + 14), *((x, level + 11, x, level + 17) for x in (begin, end))])

        pen.translate(176, 47)
        pen.scale(0.36)
        pen.no_fill()
        pen.stroke("#ffffff50")
        pen.stroke_width(2)
        pen.path(way)
        pen.stroke_linecap("round")
        pen.stroke_width(6)
        pen.lines(np.hstack([places, halves])[:8], stroke=[overlap(20 if at == now else 5) for at in range(8)])

    words = WORDS["blur"]
    return column(row(text(words["head"], classes="head"), text(words["source"], classes="small dim"),
                      justify_content="space-between", align_items="baseline"),
                  canvas(draw, height=56, margin=(6, 0, 4)),
                  *(text(line, font_size=10, classes="bone") for line in words["lines"]),
                  text(words["caution"], classes="small", margin_top=4, text_wrap="pretty"),
                  classes="place late inset", left=20, bottom=20, width=300)


def field(film: Readable[int], count: Readable[int]) -> Element:
    words = WORDS["field"]
    live = computed(lambda: f"Frame {film():03d} · {count():,} streaks in one call")
    lines = [text(live, classes="figures hot strong"), text(words["raster"]), text(words["light"], color=var("hot"))]
    return section("field", grid(*lines, grid_template_columns="repeat(3, 1fr)", gap=24),
                   classes="place", left=36, top=TOP + STAGE[1] + 14, width=STAGE[0])


def masthead() -> Element:
    words, time = WORDS["header"], use_time()

    def rise(letter):
        return enter(letter.index, time() - 0.12, Move((0, 22)), each=0.026)

    return box(
        text(words["eyebrow"], classes="place", left=36, top=26),
        text(words["title"], classes="place title", left=33, top=42, move=rise),
        column(*(text(line) for line in words["credit"]), classes="place", left=36, top=110),
    )


@sketch(size=(1440, 960), capture_at=4.6, duration=LOOP / FILM)
def genesis_fire() -> Element:
    fire = Cloud(MIDDLE + RADIUS * WALL[:, :2], WALL[:, :2], 1982)
    bench = Cloud([(0, 0)], [(0, -1)], 4, scale=0.5)
    film, count, burning = signal(0), signal(0), signal(0)
    wall, sample = signal(fire.streaks), signal(bench.streaks)

    @use_frame(time_step=1 / FILM)
    def expose(frame: Frame):
        now = round(frame.time * FILM) % LOOP
        if now == 0:
            fire.clear()
        since = now - WALL[:, 3] / SPREAD
        throwing = np.flatnonzero((since >= 0) & (since < WINDOW))
        births = BIRTHS * (1 - since[throwing] / WINDOW)
        births += fire.chance.uniform(-1, 1, len(births)) * BIRTHS_VARIANCE
        fire.burst(throwing, np.maximum(births, 0).round())
        bench.burst([0], [36])
        for cloud, streaks in ((fire, wall), (bench, sample)):
            cloud.step()
            streaks.set(cloud.streaks)
        film.set(now)
        count.set(len(fire.sparks))
        burning.set(len(np.unique(fire.sparks.values["system"])))

    figures = [section("generation", column(*map(law, WORDS["generation"]["equations"]))),
               census(count, burning), ramp(), ways(sample), production()]
    return box(
        masthead(),
        picture(wall, film),
        field(film, count),
        column(*figures, classes="place", left=956, top=TOP, width=448, height=924 - TOP,
               justify_content="space-between"),
        stylesheet=STYLESHEET,
    )
