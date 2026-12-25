"""A night garden seen from above: six trunks that fork seven times round one heart, breathing, afloat on dark water.

Every limb ends in two shorter ones, and how far those part and lean
follows the clock and where in the tree they stand. A limb is a bundle of
threads that parts where the limb does, and the more tips it leads to the
stouter it is. The ink is one current that runs from blue to coral across
the frame, and a limb is a window onto it. Every tip carries a blossom with as
many petals as the garden has trunks, shut where the current is blue and
open where it is coral, lit in the same ink, and blossoms add up where they
overlap. They shed pollen, and the limbs send out ripples that carry their
light. Where the trunks meet is a seed head, its seeds pushed outward from
the middle as new ones come.

EDIT THESE FIRST
  TRUNKS, FORKS — how many trunks there are, and how many times each forks.
  FIRST, SHORTER — how long a trunk is, and each limb as a share of the one it grows from.
  THREADS, GIRTH — the most threads a limb shows, a power of two, and how stout the limbs are.
  RUN, RATE — how the current lies over the frame, and how fast it runs.
  RIPPLE, BREATH — how far one ripple is from the next, and how fast the blossoms swell, which sends them.
  INK, WATER — the current's colours, and how the water takes the light.
"""

from math import pi, sin, sqrt, tau

import numpy as np

from sigil import Gradient, Graphics, Path, sketch
from sigil.compositor import layer, shader, stack
from sigil.fills import distance, turbulence

TRUNKS = 6
FORKS = 7
FIRST, SHORTER = 108, 0.725
THREADS, GIRTH = 8, 0.76
TURN = 0.075

RUN, RATE = (13.0, -9.0), 1.4
RIPPLE, BREATH = 13, 2.1
POLLEN, SEEDS, FILAMENTS = 480, 180, 96

GROUND = (0.025, 0.032, 0.065)
FIBRE = turbulence("black", "white", type="fractalNoise", base_frequency=(0.0055, 0.0264), num_octaves=4)
TOOTH = turbulence("black", "white", type="fractalNoise", base_frequency=0.0576, num_octaves=3)

#: The garden is drawn as a plan, its threads in red and its lights, petals and pollen, in green over them.
#: Each petal lets ``THROUGH`` of what is beneath it show, so how much is still seen through all that cover a
#: place says how many they are, and the ink is laid once for each.
THREAD, PETAL, EYE = (1, 0, 0), (0, 1, 0, 0.25), (0, 1, 0, 0.6)
THROUGH = 1 - PETAL[3]
INK = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let current = 0.5 + 0.5 * sin(dot(params.run, uv) - params.time * params.rate);
    let cool = mix(vec3<f32>(0.06, 0.44, 0.72), vec3<f32>(0.60, 0.34, 0.60), smoothstep(0.10, 0.60, current));
    let color = mix(cool, vec3<f32>(1.20, 0.47, 0.28), smoothstep(0.38, 0.85, current));
    let drawn = sample(input1, uv);
    let seen = max(1.0 - drawn.g, 0.004);
    let threads = min(drawn.r / seen, 1.0);
    let lights = log(seen) / log(params.through);
    let grained = color * (0.62 + 0.62 * sample(input0, uv).r);
    let light = grained * (1.05 * threads + 0.85 * lights) + vec3<f32>(0.050, 0.040, 0.030) * lights * lights;
    let shown = light / pow(1.0 + light * light * light, vec3<f32>(1.0 / 3.0));
    return vec4<f32>(shown, max(shown.r, max(shown.g, shown.b)));
}
"""

#: The water is worked out on a sheet this many units across and shown over the whole frame.
SHEET = 180
#: Red and green rise and fall by turns from one ripple to the next, so the two together tell where between
#: two ripples a place lies, however coarsely they are read.
BETWEEN = [((0.0, 0.5, 0), 0), ((0.5, 0.0, 0), 1 / 4), ((1.0, 0.5, 0), 1 / 2), ((0.5, 1.0, 0), 3 / 4),
           ((0.0, 0.5, 0), 1)]
WATER = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let pair = sample(input0, uv * params.share).rg - 0.5;
    let between = fract(atan2(pair.y, pair.x) / 6.2831853 - params.sent);
    let crest = smoothstep(0.50, 0.86, between) * (1.0 - smoothstep(0.88, 1.0, between));
    let whole = smoothstep(0.20, 0.38, abs(pair.x) + abs(pair.y));
    let light = sample(input1, uv * params.share).rgb;
    let fibre = sample(input2, uv).r;
    let sky = vec3<f32>(0.10, 0.17, 0.25) * (1.0 - 0.75 * smoothstep(0.30, 0.72, length(uv - 0.5)));
    let caught = sky + 1.2 * light * exp(-2.2 * max(light.r, light.b));
    let ripple = crest * crest * crest * whole * (0.35 + 0.9 * smoothstep(0.25, 0.75, fibre));
    let water = params.ground * (0.75 + 0.6 * fibre) + ripple * caught + 0.20 * light;
    return vec4<f32>(water + sample(input3, uv).rgb, 1.0);
}
"""

#: A seed's colour by how far it is from where the light falls on the head.
SEED_COLORS = np.array([(1.00, 0.98, 0.82), (1.00, 0.62, 0.30), (0.55, 0.30, 0.90), (0.26, 0.20, 0.58),
                        (0.13, 0.12, 0.36)])
SEED_PLACES = (0, 0.30, 0.72, 1.02, 1.5)

TIPS = TRUNKS << FORKS
#: How many tips a limb of each generation leads to, and where across the limb the thread to each of them lies.
FED = 1 << np.arange(FORKS, -1, -1)[:, None]
RADIUS = np.where(FED > 1, GIRTH * np.sqrt(FED), 0)
ACROSS = RADIUS * ((np.arange(TIPS) % FED + 0.5) / FED * 2 - 1)
#: Half of how wide a thread is in each generation.
HALF = np.maximum(0.68 * RADIUS / np.minimum(FED, THREADS), 0.42).ravel()
#: How many points a thread has on its way round a fork.
BEND = 6

CHANCE = np.random.default_rng(5).uniform(size=(4, POLLEN))


def grow(center, time):
    """Each generation of limbs, the trunks first: where they start and where they end, as complex numbers.

    A limb's two stand side by side in the next generation, so the tips are in the order they stand round it.
    """
    lineage = np.arange(TRUNKS) + 1
    start, length = np.full(TRUNKS, center), FIRST
    angle = np.arange(TRUNKS) * tau / TRUNKS - pi / 2 + time * TURN
    for forks in range(FORKS, -1, -1):
        end = start + length * np.exp(1j * angle)
        yield start, end
        spread = 0.40 + 0.055 * np.sin(time * 0.55 + lineage * 0.71)
        angle = angle + 0.035 * np.sin(time * 0.8 + forks * 0.9 + lineage)
        angle = np.stack([angle - spread, angle + spread], axis=1).ravel()
        lineage = np.stack([lineage * 2 + 1, lineage * 2 + 2], axis=1).ravel()
        start, length = np.repeat(end, 2), length * SHORTER


def bend(limbs, across):
    """The way from the heart to every tip, a column each, ``across`` to the side of the limbs it runs through.

    It is straight to the middle of the trunk, and from the middle of each limb to the middle of the next it is
    one curve, which the two limbs' own lines touch at its ends.
    """
    start, end = (np.stack([np.repeat(side, TIPS // len(side)) for side in sides]) for sides in zip(*limbs))
    along = (end - start) / np.abs(end - start)
    start, end = start + 1j * along * across, end + 1j * along * across
    middle = (start + end) / 2
    middle[-1] = end[-1]
    reach = (along[1:].conj() * (start[1:] - start[:-1])).imag / (along[1:].conj() * along[:-1]).imag
    corner = start[:-1] + along[:-1] * reach
    share = np.linspace(0, 1, BEND, endpoint=False)[:, None]
    rest = 1 - share
    curves = rest ** 2 * middle[:-1, None] + 2 * rest * share * corner[:, None] + share ** 2 * middle[1:, None]
    return np.concatenate([start[:1], curves.reshape(-1, TIPS), middle[-1:]])


def threads(line):
    """The threads as slim outlines, those that start together in one path.

    A limb shows ``THREADS`` of them, or as many as the tips it leads to. At a fork half of what each of the two
    limbs shows comes on from the limb before, and the rest begin there, between those, from nothing.
    """
    side = np.gradient(line, axis=0)
    side *= 1j / np.abs(side)
    place = np.arange(len(line))[:, None]
    knots = 1 + BEND * np.arange(FORKS + 1)
    side *= np.interp(place, knots, HALF)

    def outlines(first, every, begin=0, opening=1.0):
        middle, half = line[begin:, first::every], side[begin:, first::every] * opening
        return Path.polygons(points(np.concatenate([middle + half, (middle - half)[::-1]]).T))

    every = max(TIPS // TRUNKS // THREADS, 1)
    yield outlines(0, every)
    for knot in knots:
        if every == 1:
            return
        yield outlines(every // 2, every, knot, np.minimum((place[knot:] - knot) / BEND, 1))
        every //= 2


def shores(line):
    """The middle lines of the first limbs, which the ripples run out from: fewer points the shorter the limbs."""
    path = Path()
    for fork, step in zip(range(FORKS), (1, 2, 3, 3)):
        first = 1 + BEND * fork if fork else 0
        ways = line[first:2 + BEND * (fork + 1):step, ::TIPS // (TRUNKS << fork + 1)]
        path.extend(Path.polygons(points(ways.T), closed=False))
    return path


def points(places):
    """Complex numbers as pairs."""
    return np.stack([places.real, places.imag], axis=-1)


def petals(count):
    """A blossom of ``count`` petals that reach 1 from its middle."""
    share = np.linspace(0, 1, 7)
    half = 0.30j * np.sin(pi * share ** 1.5) ** 0.8
    petal = np.concatenate([share + half, (share - half)[-2:0:-1]])
    return Path.polygons(points(petal * np.exp(1j * tau * np.arange(count) / count)[:, None]))


BLOSSOM, DISC = petals(TRUNKS), Path.circle(0, 0, 1)


@sketch(size=(900, 900), capture_at=0.05, pixel_ratio=2, tags=("Drawing/Generative",))
class P5FractalGarden:
    def setup(self):
        self.plan = Graphics(*self.context.size)
        self.ripples, self.glow = Graphics(SHEET, SHEET), Graphics(SHEET, SHEET)

    def draw(self):
        canvas, time = self.context.canvas, self.context.clock.time
        width, height = canvas.width, canvas.height
        middle = complex(width / 2, height / 2)
        limbs = list(grow(middle, time))

        self.plan.clear()
        self.plan.no_stroke()
        self.plan.fill(THREAD)
        for path in threads(bend(limbs, ACROSS)):
            self.plan.path(path)
        self.blossom(self.plan, *limbs[-1], time)
        self.shed(self.plan, middle, limbs[-1][1], time)
        garden = shader(INK, TOOTH, self.plan, time=time, run=RUN, rate=RATE, through=THROUGH)

        share = SHEET / width
        shore = shores(bend(limbs, 0) * share)
        self.ripples.clear()
        self.ripples.image(distance(shore, *((color, place * RIPPLE * share) for color, place in BETWEEN), repeat=True),
                           0, 0, SHEET, SHEET)
        self.glow.clear()
        with self.glow.state():
            self.glow.scale(share)
            self.glow.image(garden, 0, 0, width, height)
        canvas.image(shader(WATER, self.ripples, stack(layer(self.glow, blur=5)), FIBRE, garden, share=share,
                            ground=GROUND, sent=time * BREATH / tau), 0, 0, width, height)
        self.heart(canvas, middle, 21 + 2.5 * sin(time * 1.3), time)

    def blossom(self, plan, stem, tip, time):
        """A blossom at every tip, as open as the current is coral there, and the bright eye in it."""
        current = 0.5 + 0.5 * np.sin(points(tip) / self.context.size @ RUN - time * RATE)
        size = (4 + 0.5 * sin(time * BREATH)) * (0.70 + 0.95 * current)
        plan.fill(PETAL)
        plan.instances(BLOSSOM, points(tip), rotate=np.angle(tip - stem), scale=size)
        plan.fill(EYE)
        plan.instances(DISC, points(tip), scale=1.45 - 0.35 * current)

    def shed(self, plan, middle, tip, time):
        """Pollen on its way out from the blossoms, each grain over and over, brightest halfway."""
        born, blossom, far, bright = CHANCE
        age = (time / 24 + born) % 1
        source = tip[(blossom * TIPS).astype(int)] - middle
        place = middle + source * (1 + age * (0.1 + 0.8 * far)) * np.exp(0.5j * (bright - 0.5) * age)
        shade = np.tile(np.float64(EYE), (POLLEN, 1))
        shade[:, 3] = np.sin(pi * age) * (0.25 + 0.5 * bright)
        plan.instances(DISC, points(place), scale=0.5 + 0.8 * far ** 3, fill=shade)

    def heart(self, canvas, middle, radius, time):
        """The seed head and the filaments round it, over the place where the trunks meet."""
        x, y = middle.real, middle.imag
        canvas.no_stroke()
        canvas.fill(Gradient.radial(x, y, 2.3 * radius, [((*GROUND, 1), 0.45), ((*GROUND, 0), 1)]))
        canvas.circle(x, y, 2.3 * radius)

        spoke = np.exp(1j * (np.arange(FILAMENTS) * tau / FILAMENTS + time * TURN))
        reach = 1.9 + 0.16 * np.sin(np.arange(FILAMENTS) * tau * TRUNKS / FILAMENTS - time * RATE)
        end = points(middle + radius * reach * spoke)
        canvas.stroke((0.50, 0.30, 0.92, 0.85))
        canvas.stroke_width(0.8)
        canvas.lines(np.concatenate([points(middle + radius * spoke), end], axis=1))
        canvas.no_stroke()
        canvas.fill((0.86, 0.72, 1.00))
        canvas.instances(DISC, end)

        canvas.fill((0.03, 0.03, 0.10))
        canvas.circle(x, y, 1.06 * radius)
        grown = time * 1.5
        age = np.sqrt((np.arange(SEEDS) + grown % 1) / SEEDS)
        seed = age * np.exp(1j * pi * (3 - sqrt(5)) * (np.arange(SEEDS) - grown // 1))
        from_light = np.abs(seed + (0.28 + 0.40j)) / 0.92
        color = np.stack([np.interp(from_light, SEED_PLACES, channel) for channel in SEED_COLORS.T], axis=1)
        canvas.instances(DISC, points(middle + radius * seed), scale=(0.5 + 0.75 * age) * radius / 21, fill=color)
