"""A night garden seen from above: six trunks that fork seven times round one heart, breathing, afloat on dark water.

Every limb ends in two shorter ones, and how far those part and lean
follows the clock and where in the tree they stand. A limb is a bundle of
threads that parts where the limb does, and the more tips it leads to the
stouter it is. The ink is one current that runs from blue to coral across
the frame, and a limb is a window onto it. Every tip carries a blossom with as
many petals as the garden has trunks, shut where the current is blue and
open where it is coral, lit in the same ink. They shed pollen, which leaves
in drifts, and the limbs send out ripples that carry their light and that
widen, round off and fade as they go. Where the trunks meet is a warm seed
head, its seeds pushed outward from the middle as new ones come.

EDIT THESE FIRST
  TRUNKS, FORKS — how many trunks there are, and how many times each forks.
  FIRST, SHORTER — how long a trunk is, and each limb as a share of the one it grows from.
  THREADS, GIRTH — the most threads a limb shows, a power of two, and how stout the limbs are.
  RUN, RATE — how the current lies over the frame, and how fast it runs.
  RIPPLE, BREATH — how far one ripple is from the next at a limb, and how fast the blossoms swell, which sends them.
  DRIFTS, GRAINS — how many drifts of pollen are on their way, and how many grains each has.
  NIGHT — the current's colours, and how the water takes the light.
"""

from math import pi, sin, sqrt, tau

import numpy as np

from sigil import Gradient, Graphics, Path, sketch
from sigil.compositor import shader, stack
from sigil.fills import distance, turbulence

TRUNKS = 6
FORKS = 7
FIRST, SHORTER = 108, 0.725
THREADS, GIRTH = 8, 0.76
TURN = 0.075

RUN, RATE = (13.0, -9.0), 1.4
RIPPLE, BREATH = 11, 2.1
DRIFTS, GRAINS, SEEDS, FILAMENTS = 60, 7, 180, 96

GROUND = (0.025, 0.032, 0.065)
FIBRE = turbulence("black", "white", type="fractalNoise", base_frequency=(0.0055, 0.0264), num_octaves=4)
TOOTH = turbulence("black", "white", type="fractalNoise", base_frequency=0.0576, num_octaves=3)

#: How far a place is from the nearest limb is worked out on a sheet this many units across, and read from there
#: for the whole frame: ``distance`` measures every pixel against every line, and the lines are new in every frame.
SHEET = 100
#: The distance is written so that eight bits a channel tell it finely: blue rises all the way to ``FURTHEST``, and
#: red and green go round once every ``ROUND`` units, a quarter of the way from one of these to the next.
ROUND, FURTHEST = 80, 320
QUARTERS = ((0.5, 1.0), (0.0, 0.5), (0.5, 0.0), (1.0, 0.5))
DISTANCES = [((*QUARTERS[quarter % 4], quarter / 4 * ROUND / FURTHEST), quarter / 4 * ROUND)
             for quarter in range(4 * FURTHEST // ROUND + 1)]

#: The garden is drawn as a plan, its threads in red, its petals in green over them and its lights in blue over both.
#: Each petal lets ``THROUGH`` of what is beneath it show, so how much is still seen through all that cover a
#: place says how many they are, and so with the lights.
THREAD, PETAL, LIGHT = (1, 0, 0), (0, 1, 0, 0.25), (0, 0, 1, 0.6)
THROUGH = 1 - PETAL[3]
NIGHT = """
fn far(uv: vec2<f32>) -> f32 {
    let read = sample(input1, clamp(uv, vec2<f32>(0.003), vec2<f32>(0.997)) * params.share).rgb;
    let turn = fract(atan2(0.5 - read.r, read.g - 0.5) / 6.2831853);
    return (round(read.b * params.furthest / params.round - turn) + turn) * params.round;
}
// The current's colour at a place.
fn ink(uv: vec2<f32>) -> vec3<f32> {
    let current = 0.5 + 0.5 * sin(dot(params.run, uv) - params.time * params.rate);
    let cool = mix(vec3<f32>(0.05, 0.46, 0.80), vec3<f32>(0.60, 0.34, 0.60), smoothstep(0.10, 0.60, current));
    return mix(cool, vec3<f32>(1.20, 0.47, 0.28), smoothstep(0.38, 0.85, current));
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let color = ink(uv) * (0.62 + 0.62 * sample(input3, uv).r);
    let fibre = sample(input2, uv).r;

    let drawn = sample(input0, uv);
    let unlit = max(1.0 - drawn.b, 0.004);
    let open = max(unlit - drawn.g, 0.004) / unlit;
    let threads = min(drawn.r / (unlit * open), 1.0);
    let petals = log(open) / log(params.through);
    let lights = log(unlit) / log(params.through);
    // Petals that lie over one another brighten less and less, and only the lights add up without end.
    var light = color * (1.05 * threads + 1.05 * petals / (1.0 + 0.30 * petals) + 0.95 * lights);
    light += vec3<f32>(0.100, 0.085, 0.060) * lights * lights;

    // The water rounds a ripple off as it goes: the further out, the wider round itself a place takes its distance.
    let here = far(uv);
    let wide = 0.32 * here / params.size + 0.004;
    var off = 0.0;
    var fall = vec2<f32>(0.0);
    for (var step = 0; step < 5; step++) {
        let way = vec2<f32>(cos(f32(step) * 1.2566371), sin(f32(step) * 1.2566371));
        let there = far(uv + way * wide);
        off += there / 5.0;
        fall += way * there / (2.5 * wide * params.size);
    }
    // A ripple is further from the next the longer it has run, and fainter; where two meet the water is still.
    let run = params.ripple * 8.0 * log(1.0 + off / (params.ripple * 8.0));
    let between = fract(run / params.ripple - params.time * params.breath / 6.2831853);
    let crest = pow(smoothstep(0.42, 0.84, between) * (1.0 - smoothstep(0.86, 1.0, between)), 2.0);
    let whole = smoothstep(0.30, 0.80, length(fall)) * smoothstep(3.0, 9.0, here);
    let broken = smoothstep(0.30, 0.62, fibre + 0.22 * exp(-here / 40.0));
    let sky = vec3<f32>(0.11, 0.19, 0.28);
    let glow = ink(uv) * exp(-here / 24.0);
    let water = params.ground * (0.75 + 0.6 * fibre) + 0.10 * glow
        + crest * whole * broken * exp(-here / 130.0) * (sky + 0.42 * glow);
    light += water * (1.0 - threads);
    return vec4<f32>(light / pow(1.0 + light * light * light, vec3<f32>(1.0 / 3.0)), 1.0);
}
"""

#: A seed's colour by how far it is from where the light falls on the head.
SEED_COLORS = np.array([(1.00, 0.98, 0.82), (1.00, 0.72, 0.36), (1.00, 0.46, 0.22), (0.62, 0.28, 0.62),
                        (0.34, 0.20, 0.62)])
SEED_PLACES = (0, 0.32, 0.80, 1.18, 1.5)
#: The light it throws on the trunks.
EMBER = [((1.0, 0.46, 0.20, 0.62), 0.2), ((0.72, 0.24, 0.40, 0.24), 0.5), ((0.30, 0.10, 0.50, 0), 1)]

TIPS = TRUNKS << FORKS
#: How many tips a limb of each generation leads to, and where across the limb the thread to each of them lies.
FED = 1 << np.arange(FORKS, -1, -1)[:, None]
RADIUS = np.where(FED > 1, GIRTH * np.sqrt(FED), 0)
ACROSS = RADIUS * ((np.arange(TIPS) % FED + 0.5) / FED * 2 - 1)
#: Half of how wide a thread is in each generation.
HALF = np.maximum(0.68 * RADIUS / np.minimum(FED, THREADS), 0.42).ravel()
#: How many points a thread has on its way round each fork, fewer as the limbs grow short, and where each begins.
BENDS = np.maximum(5 - np.arange(FORKS), 2)
KNOTS = 1 + np.cumsum([0, *BENDS])

CHANCE = np.random.default_rng(5)
BORN, FROM = CHANCE.uniform(size=(2, DRIFTS, 1))
LATE, ASIDE, FAR, BRIGHT = CHANCE.uniform(size=(4, DRIFTS, GRAINS))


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
    fork = np.repeat(np.arange(FORKS), BENDS)
    share = ((np.arange(len(fork)) - np.repeat(KNOTS[:-1] - 1, BENDS)) / BENDS[fork])[:, None]
    rest = 1 - share
    curves = rest ** 2 * middle[fork] + 2 * rest * share * corner[fork] + share ** 2 * middle[fork + 1]
    return np.concatenate([start[:1], curves, middle[-1:]])


def threads(line):
    """The threads as slim outlines, those that start together in one path.

    ``brush.ribbon`` tapers one line a call, and there are as many threads as tips, new in every frame.

    A limb shows ``THREADS`` of them, or as many as the tips it leads to. At a fork half of what each of the two
    limbs shows comes on from the limb before, and the rest begin there, between those, from nothing.
    """
    side = np.gradient(line, axis=0)
    side *= 1j / np.abs(side)
    place = np.arange(len(line))[:, None]
    side *= np.interp(place, KNOTS, HALF)

    def outlines(first, every, begin=0, opening=1.0):
        middle, half = line[begin:, first::every], side[begin:, first::every] * opening
        return Path.polygons(points(np.concatenate([middle + half, (middle - half)[::-1]]).T))

    every = max(TIPS // TRUNKS // THREADS, 1)
    yield outlines(0, every)
    for knot, after in zip(KNOTS, KNOTS[1:]):
        if every == 1:
            return
        yield outlines(every // 2, every, knot, np.minimum((place[knot:] - knot) / (after - knot), 1))
        every //= 2


def shores(line):
    """The middle lines of the first limbs, which the ripples run out from: fewer points the shorter the limbs."""
    path = Path()
    for fork, (begin, end) in enumerate(zip(KNOTS[:4], KNOTS[1:])):
        first = begin if fork else 0
        ways = line[np.linspace(first, end, 6 - fork).round().astype(int), ::TIPS // (TRUNKS << fork + 1)]
        path.extend(Path.polygons(points(ways.T), closed=False))
    return path


def points(places):
    """Complex numbers as pairs."""
    return np.stack([places.real, places.imag], axis=-1)


def petals(count):
    """A blossom of ``count`` petals that reach 1 from its middle."""
    share = np.linspace(0, 1, 5)
    half = 0.30j * np.sin(pi * share ** 1.5) ** 0.8
    petal = np.concatenate([share + half, (share - half)[-2:0:-1]])
    return Path.polygons(points(petal * np.exp(1j * tau * np.arange(count) / count)[:, None]))


BLOSSOM, DISC = petals(TRUNKS), Path.polygon(points(np.exp(1j * tau * np.arange(12) / 12)))


@sketch(size=(900, 900), capture_at=0.05, pixel_ratio=1.5, tags=("Drawing/Generative",))
class P5FractalGarden:
    def setup(self):
        width, height = self.context.size
        self.plan, self.head = Graphics(width, height), Graphics(width, height)
        self.distances = Graphics(SHEET, SHEET)
        # The water's fibre and the tooth of the ink stand still, so each is drawn once.
        self.fibre, self.tooth = Graphics(width, height), Graphics(width, height)
        for still, paint in (self.fibre, FIBRE), (self.tooth, TOOTH):
            still.image(paint, 0, 0, width, height)

    def draw(self):
        time, (width, height) = self.context.clock.time, self.context.size
        middle = complex(width / 2, height / 2)
        limbs = list(grow(middle, time))

        self.plan.clear()
        self.plan.no_stroke()
        self.plan.fill(THREAD)
        for path in threads(bend(limbs, ACROSS)):
            self.plan.path(path)
        self.blossom(self.plan, *limbs[-1], time)
        self.shed(self.plan, middle, limbs[-1][1], time)

        share = SHEET / width
        self.distances.clear()
        self.distances.image(distance(shores(bend(limbs, 0) * share),
                                      *((color, place * share) for color, place in DISTANCES)), 0, 0, SHEET, SHEET)
        self.head.clear()
        self.heart(self.head, middle, 21 + 2.5 * sin(time * 1.3), time)
        return stack(shader(NIGHT, self.plan, self.distances, self.fibre, self.tooth, time=time, run=RUN, rate=RATE,
                            through=THROUGH, share=share, size=width, round=ROUND, furthest=FURTHEST, ripple=RIPPLE,
                            breath=BREATH, ground=GROUND), self.head)

    def current(self, place, time):
        """How far the ink is from blue, 0, to coral, 1, at each place."""
        return 0.5 + 0.5 * np.sin(points(place) / self.context.size @ RUN - time * RATE)

    def blossom(self, plan, stem, tip, time):
        """A blossom at every tip, as open as the current is coral there; a shut one glows as a bud instead."""
        current, swell = self.current(tip, time), 1 + 0.12 * sin(time * BREATH)
        bud = 1 - np.clip(current / 0.55, 0, 1)
        plan.fill(PETAL)
        plan.instances(BLOSSOM, points(tip), rotate=np.angle(tip - stem), scale=4 * swell * (0.70 + 0.95 * current))
        shut = bud > 0.1
        plan.instances(DISC, points(tip[shut]), scale=4.6 * swell * bud[shut])
        plan.fill(LIGHT)
        plan.instances(DISC, points(tip), scale=1.15 + 0.5 * bud)

    def shed(self, plan, middle, tip, time):
        """Pollen in drifts: the grains of each leave one blossom together, trail behind it and spread as they go."""
        age = (time / 24 + BORN - 0.10 * LATE) % 1
        source = tip[(FROM * TIPS).astype(int)] - middle
        ages = np.stack([np.maximum(age - 0.022, 0), age])
        places = middle + source * (1 + ages * (0.25 + 0.40 * FAR)) * np.exp(1j * ages * (0.35 + 0.5 * (ASIDE - 0.5)))
        trail, grain = points(places).reshape(2, -1, 2)
        # They show as far as the current is coral where they are, as the blossoms open.
        lit = np.sin(pi * age) * (0.25 + 0.55 * BRIGHT) * (0.35 + 0.65 * self.current(places[1], time))
        shade = np.tile(np.float64(LIGHT), (lit.size, 1))
        shade[:, 3] = lit.ravel()
        plan.instances(DISC, grain, scale=0.5 + 0.8 * FAR.ravel() ** 3, fill=shade)
        plan.stroke_width(0.7)
        plan.lines(np.concatenate([trail, grain], axis=1), stroke=shade * (1, 1, 1, 0.30))
        plan.no_stroke()

    def heart(self, head, middle, radius, time):
        """The seed head and the filaments round it, over the place where the trunks meet."""
        x, y = middle.real, middle.imag
        head.no_stroke()
        head.fill(Gradient.radial(x, y, 1.9 * radius, [((*GROUND, 0.95), 0.5), ((*GROUND, 0), 1)]))
        head.circle(x, y, 1.9 * radius)
        with head.layer(blend_mode="plus-lighter"):
            head.fill(Gradient.radial(x, y, 4.2 * radius, EMBER))
            head.circle(x, y, 4.2 * radius)

        # No filament is as long as the one beside it, and each sways a little by itself.
        order = np.arange(FILAMENTS)
        spoke = np.exp(1j * (order * tau / FILAMENTS + time * TURN + 0.02 * np.sin(order * 2.4 + time * 0.9)))
        reach = 1.72 + 0.34 * np.sin(order * 2.4) * np.sin(order * 1.3 + 1) + 0.05 * np.sin(order * 0.7 - time * RATE)
        end = points(middle + radius * reach * spoke)
        head.stroke((0.66, 0.34, 0.92, 0.85))
        head.stroke_width(0.7)
        head.lines(np.concatenate([points(middle + radius * spoke), end], axis=1))
        head.no_stroke()
        head.fill((1.00, 0.80, 0.86))
        head.instances(DISC, end, scale=0.65 + 0.35 * np.sin(order * 5.1) ** 2)

        head.fill((0.13, 0.05, 0.12))
        head.circle(x, y, 1.06 * radius)
        grown = time * 1.5
        age = np.sqrt((np.arange(SEEDS) + grown % 1) / SEEDS)
        seed = age * np.exp(1j * pi * (3 - sqrt(5)) * (np.arange(SEEDS) - grown // 1))
        from_light = np.abs(seed + (0.28 + 0.40j)) / 0.92
        color = np.stack([np.interp(from_light, SEED_PLACES, channel) for channel in SEED_COLORS.T], axis=1)
        head.instances(DISC, points(middle + radius * seed), scale=(0.55 + 0.85 * age) * radius / 21, fill=color)
