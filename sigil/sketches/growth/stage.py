"""The head of the sheet: four things that grow by the clock, each made by its rule and nothing else."""

from functools import cache
from math import cos, pi, radians, sin, sqrt, tau

import numpy as np

from sigil import Gradient, Graphics, Path, curves, kit, motion, scales, solids
from sigil.compositor import shader
from sigil.elements import Element, box, text
from sigil.signals import computed
from sigil.world import camera, cuboid, cylinder, group, instances, material, model, parametric, sphere, texture

from growth.angle import arms, head
from growth.drawing import GOLDEN, INK, grown
from growth.shell import CONE, cone_body, worn
from growth.spread import ACROSS, OLD, WAVE, YOUNG, hide

SEEDS = 900
DISC = 0.92                                     # the radius of a head with all its seeds
WHORLS = 5                                      # how many times the branch has branched by the end
HEIGHT = 720
PINS = ((54, -45), (54, 45), (154, -47), (154, 47), (5, 0), (247, 0))


def up_by(time: float) -> int:
    """How many seeds a head has: they come evenly, so that its edge goes out ever more slowly."""
    return max(3, int(SEEDS * grown(time)))


# The ground, one sheet that comes down behind and out to the front.

def curled(u: float, v: float) -> tuple[float, float, float]:
    wide, high, back, front, bend = 20, 8.0, -2.7, 5, 2.4
    upright, turn = high - bend, bend * pi / 2
    past = (upright + turn + front - back - bend) * v - upright
    around = min(pi / 2, max(0, past) / bend)
    return wide * (u - 0.5), bend * (1 - sin(around)) - min(0, past), back + bend * (1 - cos(around)) + max(0, past - turn)


def sheet():
    graded = Graphics(16, 512)
    graded.no_stroke()
    graded.fill(Gradient.linear(0, 0, 0, 512, [("#8d8878", 0.42), ("#cdc6b4", 0.68)]))
    graded.rect(0, 0, 16, 512)
    return parametric(curled, width_segments=2, height_segments=140, material=material(color_texture=graded, roughness=0.8))


# The seed head.

@cache
def petal(long: float, wide: float) -> Path:
    """One petal up from its foot. A page's y runs down and a body's up, so its tip is above it on the page."""
    return Path.from_svg(f"M 0 0 C {wide * 0.5} {-long * 0.12}, {wide * 1.1} {-long * 0.55}, {wide * 0.12} {-long} L 0 {-long * 1.02} L {-wide * 0.12} {-long} C {-wide * 1.1} {-long * 0.55}, {-wide * 0.5} {-long * 0.12}, 0 0 Z")


def sunflower(time, **placed):
    """Florets on a shallow dome by the angle, the youngest in the middle, and two whorls of petals round them."""
    share = computed(lambda: sqrt(up_by(time()) / SEEDS))

    def places():
        count = up_by(time())
        flat = head(count) * DISC / sqrt(count)
        out = np.hypot(*flat.T) / DISC
        return np.column_stack([flat, 0.20 - 0.20 * out ** 2 - 0.10 * np.exp(-(out / 0.24) ** 2)])

    def aged():
        count = up_by(time())
        return (np.arange(count) + 0.5) / max(count, SEEDS * 0.12)

    def sizes():
        old = np.clip(aged(), 0, 1)
        # The whole head is made larger as it grows, so a floret is as much smaller in it, and keeps its size.
        return np.column_stack([0.80 + 0.24 * old, 0.80 + 0.24 * old, 1.2 + 0.8 * old]) * min(0.12, 0.0262 / share())

    def colors():
        old = np.clip(aged(), 0, 1)[:, None]
        green, gold, brown = np.array([0.34, 0.42, 0.10]), np.array([0.72, 0.40, 0.05]), np.array([0.10, 0.045, 0.022])
        made = np.where(old < 0.35, green + (gold - green) * (old / 0.35), gold + (brown - gold) * np.clip((old - 0.35) / 0.4, 0, 1))
        count = len(made)
        # One arm of each family of spirals that is seen, from the rim inward.
        for lag in arms(count)[:1] if count > 40 else ():
            made[np.arange(count - 3, count // 9, -lag)] = (0.78, 0.0, 0.03)
        return made

    whorls = []
    for count, long, wide, turned, back, gold in ((34, 0.60, 0.105, 0.0, -0.03, "#f2b30c"), (34, 0.66, 0.11, 0.5, -0.075, "#dd9306")):
        blade = model(solids.extrude(petal(long, wide), 0.012, bevel_size=0.004), material=material(gold, roughness=0.55, diffuse_transmission=0.2))
        angle = tau * (np.arange(count) + turned) / count
        lean = motion.random(np.arange(count) + 100 * turned, 0.12, 0.46)
        round_it, over = np.array([np.sin(angle / 2), np.cos(angle / 2)]), np.array([np.sin(lean / 2), np.cos(lean / 2)])
        # Each leans forward about its own foot and is then turned about the middle, the two turns as one quaternion.
        ways = np.stack([round_it[1] * over[0], round_it[0] * over[0], round_it[0] * over[1], round_it[1] * over[1]], axis=1)
        whorls.append(instances(blade, np.stack([-np.sin(angle) * DISC * 0.965, np.cos(angle) * DISC * 0.965, np.full(count, back)], axis=1), rotation=ways))
    back = sphere(1, scale=(DISC * 1.0, DISC * 1.0, 0.12), position=(0, 0, -0.10), material=material("#59702a", roughness=0.8))
    stem = curves.tube(curves.curve([(0, 0, -0.12), (0, -0.35, -0.34), (0, -1.1, -0.42), (0.03, -2.2, -0.42)]), 0.065)
    return group(
        group(instances(sphere(1, material=material(roughness=0.42)), computed(places), scale=computed(sizes), color=computed(colors)),
              group(*whorls), back, scale=computed(lambda: max(0.10, share()))),
        model(stem, material=material("#6b8038", roughness=0.7)), **placed)


# The branch.

@cache
def branch() -> dict[str, np.ndarray]:
    """Every limb of a plant whose bud makes a stem, two side buds a set angle apart and one that goes on, a set turn after the last.

    The rule is one of the kind that a word is rewritten by, read in depth: a limb is born with its bud, and all of them at once.
    """
    limbs = []

    def bud(at, ahead, side, birth, long, under, age) -> None:
        end = at + ahead * long
        limbs.append((*at, *end, birth, under, age))
        here = len(limbs) - 1
        if birth + 1 > WHORLS:
            return
        # The side buds stand out of the stem, each a golden turn round it from the last.
        for order, (turned, out, share) in enumerate(((0.0, 0.30, 0.86), (1.0, 0.92, 0.66), (2.0, 0.86, 0.60))):
            around = radians(GOLDEN) * (turned + 1.7 * birth + 0.61 * here)
            across = side * cos(around) + np.cross(ahead, side) * sin(around)
            way = ahead * cos(out * (0.55 if order == 0 else 1)) + across * sin(out * (0.55 if order == 0 else 1))
            way = way + np.array([0, 0.10, 0])
            way /= np.linalg.norm(way)
            next_side = np.cross(way, ahead)
            next_side /= np.linalg.norm(next_side) + 1e-9
            bud(end, way, next_side, birth + 1, long * share, here, age + long)
    bud(np.zeros(3), np.array([0.05, 1.0, 0.0]) / sqrt(1.0025), np.array([1.0, 0, 0]), 0, 0.50, -1, 0.0)
    table = np.array(limbs)
    return {"start": table[:, :3], "end": table[:, 3:6], "birth": table[:, 6], "under": table[:, 7].astype(int)}


def turned_to(ways: np.ndarray) -> np.ndarray:
    """The rotations, as quaternions, that carry the axis of a cylinder to each way."""
    unit = ways / (np.linalg.norm(ways, axis=1, keepdims=True) + 1e-12)
    made = np.column_stack([unit[:, 2], np.zeros(len(unit)), -unit[:, 0], 1 + unit[:, 1]])
    return made / (np.linalg.norm(made, axis=1, keepdims=True) + 1e-12)


def twig(time, **placed):
    """The limbs, each as thick as what it carries by now, and a leaf at every end."""
    limbs = branch()
    count = len(limbs["birth"])

    def state():
        stage = 0.4 + (WHORLS + 0.6) * grown(time())
        long = np.clip(stage - limbs["birth"], 0, 1)
        long = long * long * (3 - 2 * long)
        carried = np.where(long > 0, np.maximum(long, 0.05), 0.0)
        ends = np.zeros(count)
        for index in range(count - 1, -1, -1):
            ends[index] = max(ends[index], carried[index])
            if limbs["under"][index] >= 0:
                ends[limbs["under"][index]] += ends[index]
        start, end = np.empty((count, 3)), np.empty((count, 3))
        for index, under in enumerate(limbs["under"]):
            start[index] = end[under] if under >= 0 else 0
            end[index] = start[index] + (limbs["end"][index] - limbs["start"][index]) * long[index]
        return start, end, 0.0062 * np.sqrt(ends) * (long > 0), long
    now = computed(state)

    def lying():
        start, end, thick, _ = now()
        way = end - start
        return (start + end) / 2, turned_to(way), np.column_stack([thick, np.linalg.norm(way, axis=1), thick])
    lie = computed(lying)
    twigs_ = np.flatnonzero(limbs["birth"] >= WHORLS - 1)
    ways = limbs["end"][twigs_] - limbs["start"][twigs_]
    ways /= np.linalg.norm(ways, axis=1, keepdims=True)
    hang = ways + np.array([0, -0.25, 0.35])
    blade = model(solids.extrude(Path.from_svg("M 0 0 C 0.05 -0.03, 0.068 -0.10, 0 -0.21 C -0.068 -0.10, -0.05 -0.03, 0 0 Z"), 0.004, bevel_size=0.0015),
                           material=material("#5f8a2c", roughness=0.5, diffuse_transmission=0.35))
    bark = material("#6d5238", roughness=0.85)
    return group(
        instances(cylinder(1, 1, material=bark), computed(lambda: lie()[0]), rotation=computed(lambda: lie()[1]), scale=computed(lambda: lie()[2])),
        instances(sphere(1, material=bark), computed(lambda: now()[1]), scale=computed(lambda: now()[2])),
        instances(blade, computed(lambda: now()[1][twigs_]), rotation=turned_to(hang), scale=computed(lambda: np.maximum(now()[3][twigs_], 0.001))), **placed)


# The hide.

FURRED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let hair = noise(vec2(uv.x * 620.0, uv.y * 150.0)) - 0.5;
    let lay = noise(uv * vec2(26.0, 17.0)) - 0.5;
    let there = sample(input0, uv + vec2(0.0035 * hair, 0.006 * hair)).r;
    let ground = mix(params.back.rgb, params.belly.rgb, smoothstep(0.16, 0.50, abs(uv.y - 0.5) + 0.05 * lay));
    let dark = 1.0 - smoothstep(0.30, 0.70, there + 0.14 * hair);
    return vec4(mix(ground, params.spot.rgb, dark * 0.95) * (1.0 + 0.26 * hair + 0.12 * lay), 1.0);
}
"""


def pinned(hide_shown, size, **placed):
    """The skin on a board, as large as it has grown, its marking laid down by the two substances."""
    outline = hide()
    left, top, wide, high = outline.bounds()
    unit = 2.55 / wide / OLD
    skin = outline.transformed(lambda x, y: (unit * (x - left - wide / 2), unit * (y - top - high / 2)))
    drawn = computed(lambda: texture(shader(FURRED, hide_shown(), back="#b9772f", belly="#ecd6ae", spot="#24130a"), 1536, 1024))
    fur = material(color_texture=drawn, roughness=0.85, sheen_color="#d8a566", sheen_roughness=0.5)
    pelt = group(model(solids.extrude(skin, 0.03, bevel_size=0.01, parts="front"), material=fur),
                 model(solids.extrude(skin, 0.03, bevel_size=0.01, parts=("sides", "back")), material=material("#cfae7c", roughness=0.9)))
    board = cuboid(3.05, 1.62, 0.07, position=(0, 0, -0.05), material=material("#e2dccb", roughness=0.8))
    brass = material("#c9a24a", metallic=1.0, roughness=0.22)
    # A pin near each end of a limb, the nose and the tail, as (x, y) of the outline.
    pins = [sphere(0.017, position=(unit * (x - left - wide / 2), unit * (high / 2 - y + top), 0.03), material=brass) for x, y in PINS]
    return group(board, group(pelt, *pins, scale=size), **placed)


def scene(time, growing) -> Element:
    # A cone at one time is the same cone at any other, turned and made larger, and its marking slides out along it.
    turns = computed(lambda: 4.0 * (grown(time()) - 1))
    size = computed(lambda: 0.60 * CONE ** turns())
    cone = cone_body(computed(lambda: worn("Tents", turns())), rotation=computed(lambda: (0, 2.5 - tau * turns(), 0)), scale=size)
    return kit.studio(
        sheet(),
        sunflower(time, position=(-2.20, 1.60, 0.0), rotation=(-0.20, 0.30, 0), scale=0.78),
        pinned(growing.hide_shown, growing.size, position=(0.72, 2.02, -1.7), rotation=(-0.10, 0, 0)),
        twig(time, position=(-0.50, 0.0, 0.8), scale=0.86),
        group(cone, position=computed(lambda: (1.40, 1.03 * size(), 0.8)), rotation=(0.24, 0.25, 1.40)),
        camera((0, 2.2, 9.2), (0, 1.12, 0), fov="23deg"), reach=2.8, floor=-0.05, ground="#8f887d", height=HEIGHT)


NOTES = (                                       # a name and its rule, in the order they stand in
    ("A seed head", "Each new seed is a turn of 137.508° on from the last, and pushes the others out."),
    ("A branch", "Every bud makes a stem, two buds at its side and one that goes on."),
    ("A marked hide", "Two substances spread and react, and the skin keeps where one of them won."),
    ("A shell", "Each lip is the last one turned and made larger, and its pattern is laid down with it."),
)


def plate(time, growing) -> Element:
    notes = [box(text(name, font_size=14, font_weight=700), text(said, font_size=11.5, line_height=1.35), gap=3, border_top=(1, "solid", INK), padding=(8, 0, 0, 0)) for name, said in NOTES]
    return box(scene(time, growing), kit.comparison(*notes, gap=20, position="absolute", left=20, right=20, bottom=18), position="relative", height=HEIGHT, flex_shrink=0, overflow="hidden")


@cache
def families() -> tuple[np.ndarray, np.ndarray]:
    """How many spirals are seen of each of the two families that are nearest, at every size of a head."""
    counts = np.unique(np.geomspace(20, SEEDS, 150).astype(int))
    return counts, np.array([sorted(arms(int(count))[:2]) for count in counts])


def counts(time) -> list[Element]:
    """What there is of each thing now, how the spirals change as the head grows, and the five rules in a line each."""
    seeds = computed(lambda: up_by(time()))
    now = computed(lambda: sorted(arms(max(20, seeds()))[:2]))
    limbs = branch()
    stage = computed(lambda: 0.4 + (WHORLS + 0.6) * grown(time()))
    tally = kit.table([
        ("seeds", computed(lambda: f"{seeds():,}")),
        ("spirals the other way", computed(lambda: str(now()[0]))),
        ("limbs of the branch", computed(lambda: str(int((limbs["birth"] < stage()).sum())))),
        ("waves across the hide", computed(lambda: f"{ACROSS * (YOUNG + (OLD - YOUNG) * grown(time())) / WAVE:.1f}")),
        ("turns the lip has gone", computed(lambda: f"{4 * grown(time()):.1f}"))])
    at, seen = families()
    chart = kit.chart({"one way": [(int(count), int(many)) for count, many in zip(at, seen[:, 1])], "the other": [(int(count), int(many)) for count, many in zip(at, seen[:, 0])]},
                      curve="step-after", marked="one way", at=computed(lambda: max(20, seeds())), x=scales.log((20, SEEDS)), y=scales.log((4.4, 110)),
                      x_ticks={20: "20", 50: "50", 200: "200", 900: "900 seeds"}, y_ticks=(5, 8, 13, 21, 34, 55, 89), height=206)
    rules = kit.table([
        ("the seed head", "an angle", "arms, by Fibonacci's numbers"),
        ("the branch", "an angle", "a plant, or a line that fills a square"),
        ("cells that press", "a wall", "circles of every size, then six sides"),
        ("two that spread", "a feed and a kill", "spots, stripes, tents"),
        ("the shell", "a widening", "one shape at every age")], heads=("A rule", "its number", "makes"), left=(1, 2), grid_template_columns="112px 104px 1fr")
    return [kit.columns(
        box(kit.numeral(computed(lambda: str(now()[1])), aside=tally), text("spirals in the seed head now, counted from where its seeds are. One of them is red above.", classes="caption"), gap=8),
        kit.figure(chart, label="How many spirals, as it grows", caption="Each count is the sum of the two before it. Nothing in the rule says so: the angle alone does."),
        box(rules), spans=(4, 4, 4))]
