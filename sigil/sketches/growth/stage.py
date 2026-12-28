"""The head of the sheet: four things that grow by the clock, each by its rule. Its petals, leaves, outlines and pots are chosen."""

from functools import cache
from math import cos, pi, radians, sin, sqrt, tau

import numpy as np

from sigil import Gradient, Graphics, curves, kit, motion, scales, solids
from sigil.compositor import shader
from sigil.elements import Element, box, text
from sigil.signals import computed
from sigil.world import camera, cuboid, cylinder, group, instances, material, model, parametric, sphere, texture

from growth.angle import arms, head
from growth.drawing import GOLDEN, INK, grown, studio
from growth.shell import CONE, cone_body, worn
from growth.spread import ACROSS, OLD, WAVE, YOUNG, hide

SEEDS = 900
DISC = 0.92                                     # the radius of a head with all its seeds
PETALS = 55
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


# What the two plants stand in, and what they are made of besides their rules.

def blade(long: float, wide: float, cup: float, bend: float, **worn_):
    """A petal or a leaf up from its foot, its edges ``cup`` nearer the viewer than its middle and its tip ``bend``."""
    def at(u: float, v: float) -> tuple[float, float, float]:
        across, up = 2 * u - 1, 1 - v
        half = wide * (0.16 * (1 - up) + sin(pi * min(1.0, 0.02 + 0.98 * up) ** 0.8) ** 0.85 * (1 - 0.25 * up))
        return across * half, up * long, cup * half * across * across + bend * up * up - 0.05 * half * cos(3 * pi * across)
    return parametric(at, width_segments=12, height_segments=16, material=material(double_sided=True, **worn_))


def stalk(line, radii, steps: int = 48, **placed):
    """A stem through some places that grows thinner, or thicker, along itself. It is cut level, so it is for one that mostly stands."""
    way = curves.curve(line)
    places = [curves.on_curve(way, f"{100 * share}%").position for share in np.linspace(0, 1, steps + 1)]
    thick = np.interp(np.linspace(0, 1, steps + 1), np.linspace(0, 1, len(radii)), radii)

    def at(u: float, v: float) -> tuple[float, float, float]:
        along = min(steps - 1e-6, max(0.0, (1 - v) * steps))
        here, past = int(along), along % 1
        x, y, z = ((1 - past) * a + past * b for a, b in zip(places[here], places[here + 1]))
        radius = (1 - past) * thick[here] + past * thick[here + 1]
        return x + radius * sin(tau * u), y, z + radius * cos(tau * u)
    return parametric(at, width_segments=20, height_segments=steps, **placed)


def pot(size: float, **placed):
    """A clay pot, 1 unit high at a size of 1, with earth to just under its rim."""
    clay = solids.lathe([(0, 0), (0.44, 0), (0.46, 0.02), (0.60, 0.76), (0.60, 0.77), (0.67, 0.78), (0.69, 0.98), (0.67, 1.0), (0.62, 1.0), (0.59, 0.86)])
    return group(model(clay, material=material("#a8593a", roughness=0.85, double_sided=True)),
                 cylinder(0.60, 0.04, position=(0, 0.88, 0), material=material("#2b211a", roughness=1.0)), scale=size, **placed)


# The seed head.

def sunflower(time, **placed):
    """Florets on a shallow dome by the angle, the youngest in the middle, and round them petals that are set by the same angle."""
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
        # An arm of each family of spirals that is seen, from the rim inward: red of the one there are more of, which the numeral counts.
        if count > 40:
            fewer, more = sorted(arms(count)[:2])
            made[np.arange(count - 9, count // 12, -fewer)] = (0.95, 0.84, 0.58)
            made[np.arange(count - 3, count // 12, -more)] = (0.80, 0.0, 0.03)
        return made

    order = np.arange(PETALS)
    angle = radians(GOLDEN) * order
    # The first stand foremost and lean in most, and each is a little behind the last, so that no two are in one place.
    lean = 0.50 - 0.42 * order / PETALS + motion.random(order, -0.05, 0.05)
    round_it, over = np.array([np.sin(angle / 2), np.cos(angle / 2)]), np.array([np.sin(lean / 2), np.cos(lean / 2)])
    # Each leans forward about its own foot and is then turned about the middle, the two turns as one quaternion.
    ways = np.stack([round_it[1] * over[0], round_it[0] * over[0], round_it[0] * over[1], round_it[1] * over[1]], axis=1)
    golds = np.array([0.985, 0.77, 0.07]) - np.outer(motion.random(order + 400, 0, 1) * 0.6 + 0.4 * order / PETALS, (0.03, 0.15, 0.04))
    ring = instances(blade(0.62, 0.115, 0.55, 0.05, roughness=0.55, diffuse_transmission=0.25),
                     np.stack([-np.sin(angle) * DISC * 0.95, np.cos(angle) * DISC * 0.95, -0.03 - 0.0022 * order], axis=1),
                     rotation=ways, scale=motion.random(order + 100, 0.88, 1.10), color=golds)
    back = sphere(1, scale=(DISC, DISC, 0.12), position=(0, 0, -0.13), material=material("#59702a", roughness=0.8))
    return group(
        instances(sphere(1, material=material(roughness=0.42)), computed(places), scale=computed(sizes), color=computed(colors)),
        ring, back, scale=computed(lambda: placed["scale"] * max(0.10, share())), position=placed["position"], rotation=placed["rotation"])


def standing_sunflower(time):
    """The head on a stalk with two leaves, in a pot."""
    x, y, z = -2.24, 1.70, -0.10
    green = {"material": material("#6b8038", roughness=0.7)}
    leaves = blade(0.62, 0.26, 0.35, -0.16, color="#55792c", roughness=0.6, diffuse_transmission=0.25)
    return group(
        sunflower(time, position=(x, y, z), rotation=(-0.20, 0.30, 0), scale=0.74),
        stalk([(x - 0.10, 0.44, z - 0.36), (x - 0.11, 0.9, z - 0.37), (x - 0.08, 1.3, z - 0.34), (x - 0.04, y - 0.04, z - 0.12)], (0.062, 0.050, 0.046, 0.060), **green),
        instances(leaves, np.array([(x - 0.14, 0.78, z - 0.33), (x - 0.06, 0.92, z - 0.33)]),
                  rotation=np.array([(0.35, 0.25, 1.15), (0.30, -0.3, -1.05)]), scale=np.array([1.0, 0.86])),
        pot(0.52, position=(x - 0.10, 0, z - 0.36)))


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


TAPER = 3 ** -0.5                                # how thick a limb is where its three part, of what it was: each carries a third of it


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
    limb = solids.lathe([(1, -0.5), (TAPER, 0.5)], segments=20)
    foot = solids.lathe([(2.1, 0), (1.55, 0.035), (1.2, 0.09), (0.99, 0.17), (0.85, 0.27), (0.66, 0.37)], segments=28)

    def lying():
        start, end, thick, _ = now()
        way = end - start
        return (start + end) / 2, turned_to(way), np.column_stack([thick, np.linalg.norm(way, axis=1), thick])
    lie = computed(lying)
    ends = np.flatnonzero(limbs["birth"] >= WHORLS - 1)
    ways = limbs["end"][ends] - limbs["start"][ends]
    ways /= np.linalg.norm(ways, axis=1, keepdims=True)
    hang = ways + np.array([0, -0.25, 0.35])
    leaf = blade(0.21, 0.052, 0.5, -0.02, color="#5f8a2c", roughness=0.5, diffuse_transmission=0.35)
    bark = material("#6d5238", roughness=0.85)
    return group(
        # Every limb is one body: it begins as thick as it is and ends as thick as those that it parts into.
        instances(model(limb, material=bark), computed(lambda: lie()[0]), rotation=computed(lambda: lie()[1]), scale=computed(lambda: lie()[2])),
        instances(sphere(TAPER, material=bark), computed(lambda: now()[1]), scale=computed(lambda: now()[2])),
        model(foot, material=bark, rotation=turned_to(limbs["end"][:1])[0], scale=computed(lambda: (now()[2][0], 1, now()[2][0]))),
        instances(leaf, computed(lambda: now()[1][ends]), rotation=turned_to(hang), scale=computed(lambda: np.maximum(now()[3][ends], 0.001))), **placed)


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
    # It hangs by two cords, from above what is seen.
    cords = [cylinder(0.007, 3.0, position=(x, 0.76 + 1.5, -0.05), material=material("#3b372f", roughness=0.9)) for x in (-1.25, 1.25)]
    rings = [sphere(0.026, position=(x, 0.74, 0.0), material=brass) for x in (-1.25, 1.25)]
    return group(board, *cords, *rings, group(pelt, *pins, scale=size), **placed)


def scene(time, growing) -> Element:
    # A cone at one time is the same cone at any other, turned and made larger, and its marking slides out along it. It stands at last
    # with its lip to the viewer.
    turns = computed(lambda: 4.0 * (grown(time()) - 1))
    size = computed(lambda: 0.60 * CONE ** turns())
    cone = cone_body(computed(lambda: worn("Tents", turns())), rotation=computed(lambda: (0, 5.62 - tau * turns(), 0)), scale=size)
    return studio(
        sheet(), standing_sunflower(time),
        pinned(growing.hide_shown, growing.size, position=(1.02, 2.10, -1.7), rotation=(-0.10, 0, 0)),
        twig(time, position=(-0.55, 0.37, 0.8), scale=0.76), pot(0.42, position=(-0.55, 0, 0.8)),
        group(cone, position=computed(lambda: (1.24, 1.03 * size(), 0.8)), rotation=(0.24, 0.25, 1.40)),
        camera((0, 2.2, 9.2), (0, 1.12, 0), fov="23deg"), wide=25, reach=2.8, floor=-0.05, ground="#8f887d", height=HEIGHT)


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
        ("the seed head", "the angle", "arms, by Fibonacci's numbers"),
        ("the branch", "the angle", "a plant, or a line that fills a square"),
        ("cells that press", "the wall", "circles of every size, then six sides"),
        ("two that spread", "feed and kill", "spots, stripes, tents"),
        ("the shell", "how it widens", "one shape at every age")], heads=("The rule of", "what is turned", "makes"), left=(1, 2), grid_template_columns="112px 104px 1fr")
    return [kit.columns(
        box(kit.numeral(computed(lambda: str(now()[1])), aside=tally), text("spirals in the seed head now, counted from where its seeds are. One of them is red above, and one of those the other way is pale.", classes="caption"), gap=8),
        kit.figure(chart, label="How many spirals, as it grows", caption="Each count is the sum of the two before it. Nothing in the rule says so: the angle alone does."),
        box(rules), spans=(4, 4, 4))]
