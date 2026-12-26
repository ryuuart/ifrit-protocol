"""Two iron fire baskets burning in the dark, both played from one sheet of 64 pictures of a flame.

THE LANGUAGE. A fire in a game is seldom worked out while it is played. Whoever makes the effects burns it once, in a
box of air, and hands over what it looked like: a sheet of small pictures row by row, a flipbook, whose channels are not
colours but numbers. Here red is how hot a point is and green how much it covers. A second sheet says how far each point
is carried in one picture, for blending one into the next. A mask holds three unrelated greys, and a small map says
which way things flow. In the scene the flame is a flat card that turns to whoever looks. The frame is bare and black,
with a few words burnt into it as on a day's test, and what was handed over lies under it.

HOW IT IS MADE. The flame was solved: gas comes out between coals, burns where it meets the air, and the hot air rises
(`flipbook_fire/bake.py`). Nothing is painted orange. Every colour of fire here is what a black body gives off at so
many kelvin, and the brightest of it runs past what a picture can hold, as in a photograph. A basket is fourteen flat
bars, bowed and riveted inside three hoops, so that its shadow is a wheel on the paving. The coals glow where the mask's
green says, and that streams along the flow, two copies of it by turns. Forty sparks over each fire are cards too, and
each plays a cell of its own.

WHAT IS TO BE SEEN. The left fire blends: it lies between two cells, as a window one cell wide lies over the strip, and
each of the two is carried along its motion to that moment. The right one stands on a cell and jumps to the next. The
light on the stones is the sum of the pixels that are playing, and comes from the middle of them, so the right fire's
shadows jump as well. Every eight seconds the eye goes round to the side. The cards wait, and are seen to be flat; then
they turn to face it.

EDIT THESE FIRST
  FIRES: where each fire stands, whether it blends, the cell it starts on.
  FRAMES_PER_SECOND: at 8 the difference between the two is plain.
  CARRY: 0 lays one cell over the next where it stands, and a flame that moves is seen twice.
  COOLEST, HOTTEST: what black and white in the sheet's red stand for, in kelvin.
  EXPOSURE, LAMP: how bright the flame is, and how much of it falls on the stones.
"""

import json
from math import atan2, cos, pi, sin, tau
from pathlib import Path as File

import numpy as np

import sigil.io
from sigil import Frame, Graphics, shapes, sketch, use_frame, use_time
from sigil.compositor import shader
from sigil.elements import box, canvas, rule, text
from sigil.signals import computed
from sigil.world import (Mesh, camera, cuboid, group, instances, lathe, lumens, material, model, plane, point_light,
                         scene, sphere, texture)

# What was handed over: a sheet of 8 by 8 cells of 144 by 192 pixels, and the same again of where they are going.
FLAME, MOTION = sigil.io.image("flipbook_fire/flame.png"), sigil.io.image("flipbook_fire/moved.png")
CUT = json.loads(File(__file__).with_suffix("").joinpath("cut.json").read_text(encoding="utf-8"))
COLUMNS, ROWS, FRAMES_PER_SECOND = 8, 8, 32
CELLS = COLUMNS * ROWS
LOOP = CELLS / FRAMES_PER_SECOND
REACH = 0.1                                     # white in the motion is this much of a cell in one picture
COOLEST, HOTTEST = 700, 1950
CARRY = 1

# The scene, in units of 3.8 millimetres.
FIRES = [(-186, True, 0), (186, False, 23)]     # where it stands, whether it blends, and the cell it starts on
CARD, FOOT = (172.5, 230), 48                   # the size of a flame's card, and how high it starts
EXPOSURE, LAMP = 330, 9000
STONES, COALS, SPARKS = 18, 170, 40             # courses of paving, and what is in one basket and over it
DISTANCE, AROUND, ROUND = 640, 0.9, 8           # how far off the eye is, how far round it goes, and in how many seconds

# The frame, and the sheet under it.
WIDTH, HEIGHT = 1280, 960
TOP, STAGE = 28, 534
MARGIN, PITCH, PICTURE, STRIPS = 40, 37.5, 50, (612, 708)
BAND, SMALL, SQUARE = 838, (72, 96), (96, 96)
GROUND, WORDS, BLENDS, STEPS = "#0b0a09", "#9a9187", "#f3ede4", "#7fb0ff"
STYLESHEET = [
    rule(":root", background=GROUND, color=WORDS, font_family="Monaco, Menlo", font_size=10.5, line_height=1),
    rule(".place", position="absolute"),
    rule("text", white_space="nowrap"),
    rule(".label", font_size=9.5),
    rule(".blends", color=BLENDS), rule(".steps", color=STEPS),
    rule(".burnt", background=GROUND, padding=(3, 5)),
]


# Heat, and the light it gives.


def blackbody(kelvin) -> np.ndarray:
    """The light a body gives off by its heat alone, as linear red, green and blue."""
    waves = np.arange(380, 781, 10.0)
    planck = waves ** -5.0 / (np.exp(1.4388e7 / (waves * np.asarray(kelvin, float)[..., None])) - 1)

    def lobe(peak, below, above):
        return np.exp(-0.5 * ((waves - peak) * np.where(waves < peak, below, above)) ** 2)

    eye = np.stack([0.362 * lobe(442, 0.0624, 0.0374) + 1.056 * lobe(599.8, 0.0264, 0.0323) - 0.065 * lobe(501.1, 0.049, 0.0382),
                    0.821 * lobe(568.8, 0.0213, 0.0247) + 0.286 * lobe(530.9, 0.0613, 0.0322),
                    1.217 * lobe(437, 0.0845, 0.0278) + 0.681 * lobe(459, 0.0385, 0.0725)])
    light = planck @ eye.T @ np.array([[3.2406, -0.9689, 0.0557], [-1.5372, 1.8758, -0.2040], [-0.4986, 0.0415, 1.0570]])
    return np.maximum(light, 0)


HEATS = np.linspace(COOLEST, HOTTEST, 48)
RAMP = blackbody(HEATS) / blackbody(HOTTEST).max()

LIGHT = """
fn glow(heat: f32) -> vec3<f32> {
    let at = clamp(heat, 0.0, 1.0) * f32(params.ramp_count - 1u);
    let first = min(u32(at), params.ramp_count - 2u);
    return mix(params.ramp[first].rgb, params.ramp[first + 1u].rgb, at - f32(first));
}
fn encoded(light: vec3<f32>) -> vec4<f32> {
    let held = clamp(light, vec3<f32>(0.0), vec3<f32>(1.0));
    return vec4<f32>(select(1.055 * pow(held, vec3<f32>(1.0 / 2.4)) - 0.055, 12.92 * held, held < vec3<f32>(0.0031308)), 1.0);
}
// How film takes light: it never holds more than all of it.
fn exposed(light: vec3<f32>) -> vec4<f32> { return encoded(1.0 - exp(-14.0 * light)); }
"""

# Where a place in a cell is on the sheet, and what burns there: its light, and how much it covers.
SHEET = LIGHT + """
fn within(index: f32, uv: vec2<f32>) -> vec2<f32> {
    let cell = index - floor(index / 64.0) * 64.0;
    let edge = 0.5 / vec2<f32>(144.0, 192.0);
    return (vec2<f32>(cell % 8.0, floor(cell / 8.0)) + clamp(uv, edge, 1.0 - edge)) / 8.0;
}
fn burning(index: f32, uv: vec2<f32>) -> vec4<f32> {
    let kept = sample(input0, within(index, uv)).rg;
    return vec4<f32>(glow(kept.r), 1.0) * kept.g;
}
"""

# One moment of the flame: a cell, or two of them, each carried from where it was drawn to where it is by now.
PLAY = SHEET + """
fn carried(index: f32, uv: vec2<f32>) -> vec2<f32> {
    return (sample(input1, within(index, uv)).rg - 0.5) * 2.0 * params.reach * params.carry;
}
fn moment(uv: vec2<f32>) -> vec4<f32> {
    let first = floor(params.at);
    let part = params.at - first;
    return mix(burning(first, uv - carried(first, uv) * part),
               burning(first + 1.0, uv + carried(first + 1.0, uv) * (1.0 - part)), part);
}
"""
PLAYED = {
    "light": PLAY + "fn shade(uv: vec2<f32>) -> vec4<f32> { let now = moment(uv); return encoded(now.rgb / max(now.a, 0.002)); }",
    "cover": PLAY + "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(moment(uv).a); }",
    "film": PLAY + "fn shade(uv: vec2<f32>) -> vec4<f32> { return exposed(moment(uv).rgb); }",
}

# Half of the sheet in one row: a second of it.
STRIP = SHEET + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let along = uv.x * 32.0;
    let across = (fract(along) - 0.03) / 0.94;
    if (across < 0.0 || across > 1.0) { return vec4<f32>(0.0); }
    return exposed(burning(params.first + floor(along), vec2<f32>(across, uv.y)).rgb);
}
"""

# A spark is as hot as it still is, whatever its cell was, and has the shape of that cell.
SPARK = LIGHT + "fn shade(uv: vec2<f32>) -> vec4<f32> { return encoded(glow(params.heat) / params.most); }"
SHAPE = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(sample(input0, uv).g); }"
GREY = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(vec3<f32>(dot(sample(input0, uv).rgb, params.channel)), 1.0); }"
AS_IT_IS = "fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, uv); }"

# How hot the coals are, seen from above. Two copies of a grey stream along the flow, each unseen as it starts again.
BED = LIGHT + """
fn grain(at: vec2<f32>) -> f32 { return sample(input0, fract(at)).g; }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let along = (sample(input1, uv).rg - 0.5) * 2.0 * params.strength;
    let one = fract(params.at);
    let other = fract(params.at + 0.5);
    let heat = mix(grain(uv - along * one), grain(uv + 0.37 - along * other), abs(2.0 * one - 1.0));
    let deep = sample(input0, uv).r;
    return encoded(glow(0.27 + 0.30 * heat * (0.6 + 0.4 * deep)) * 90.0);
}
"""


def play(at, shown="light", carry=CARRY):
    return shader(PLAYED[shown], FLAME, MOTION, at=at, carry=carry, reach=REACH, ramp=RAMP)


def smooth(low, high, x):
    part = np.clip((x - low) / (high - low), 0, 1)
    return part * part * (3 - 2 * part)


def picture(*channels):
    return sigil.io.image((np.clip(np.stack(channels, -1), 0, 1) * 255).round().astype(np.uint8))


def packed_mask():
    """Three greys in one picture: a soft disc in red, a grain that repeats in green, a ring in blue."""
    v, u = (np.mgrid[:256, :256] + 0.5) / 256
    reach = np.hypot(u - 0.5, v - 0.5) * 2
    # Every wave of the grain goes round a whole number of times, so the picture has no seam.
    turns = np.hypot(*np.meshgrid(np.fft.fftfreq(256, 1 / 256), np.fft.fftfreq(256, 1 / 256)))
    waves = np.where((turns > 2) & (turns < 40), np.maximum(turns, 1) ** -1.7, 0)
    grain = np.fft.ifft2(waves * np.exp(tau * 1j * np.random.default_rng(11).random((256, 256)))).real
    return picture(smooth(1, 0.2, reach), smooth(-1.1, 1.5, grain / grain.std()), smooth(0.25, 0, np.abs(reach - 0.7)))


def swirl(u, v):
    """Which way the glow streams at a place counted from the middle: round it, and a little outward."""
    return u * 0.4 - v * 1.4, u * 1.4 + v * 0.4


def flow_map():
    v, u = (np.mgrid[:64, :64] + 0.5) / 64 - 0.5
    right, down = swirl(u, v)
    return picture(0.5 + 0.5 * right, 0.5 + 0.5 * down, 0 * u)


def light_of_cells():
    """What each cell gives off, one being the average, and how high the middle of that is, from its pixels."""
    pixels = sigil.io.to_array(FLAME)[..., :2] / 255
    height, width = pixels.shape[0] // ROWS, pixels.shape[1] // COLUMNS
    cells = pixels.reshape(ROWS, height, COLUMNS, width, 2).swapaxes(1, 2).reshape(CELLS, height, width, 2)
    bright = np.interp(cells[..., 0], np.linspace(0, 1, len(RAMP)), RAMP @ (0.2126, 0.7152, 0.0722)) * cells[..., 1]
    rows, up = bright.sum(2), 1 - (np.arange(height) + 0.5) / height
    return rows.sum(1) / rows.sum(1).mean(), FOOT + CARD[1] * (rows @ up) / rows.sum(1)


SHINE, MIDDLE = light_of_cells()


def between(kept, at):
    """A number that is kept for every cell, at a place between two."""
    first, part = int(at // 1), at % 1
    return kept[first % CELLS] * (1 - part) + kept[(first + 1) % CELLS] * part


# The baskets.


def bar(profile, width, thickness) -> Mesh:
    """A flat bar that follows a profile of radii and heights, its face to the axis."""
    line = np.array(profile, float)
    along = np.gradient(line, axis=0)
    out = np.column_stack([along[:, 1], -along[:, 0]]) / np.hypot(*along.T)[:, None] * thickness / 2
    inner, outer = line - out, line + out
    half = np.full(len(line), width / 2)
    edges = [np.column_stack([side[:, 0], side[:, 1], z * half]) for side, z in
             ((outer, 1), (outer, -1), (inner, -1), (inner, 1), (outer, 1))]
    points, faces = [], []
    for one, two in zip(edges, edges[1:]):
        base = len(points)
        points += [*one, *two]
        for step in range(len(line) - 1):
            a, b, c, d = base + step, base + step + 1, base + len(line) + step, base + len(line) + step + 1
            faces += [a, c, b, b, c, d]
    for end, turn in ((0, 1), (-1, -1)):
        base = len(points)
        points += [edge[end] for edge in edges[:4]]
        faces += [base, base + 2, base + 1, base, base + 3, base + 2][::turn]
    return Mesh.triangles(points, faces)


PROFILE = [(40, 19), (47, 30), (54, 44), (61, 60), (67, 76), (71.5, 90), (73, 98)]
BOWL = [height for _, height in PROFILE], [radius for radius, _ in PROFILE]


def basket(iron):
    """Fourteen flat bars, bowed and riveted inside three hoops, on three feet over a plate for the ash."""
    turns = [(index + 0.4) * tau / 14 for index in range(14)]
    strap = bar(PROFILE, 7.5, 2.2)
    foot = bar([(38, 26), (43, 22), (46, 14), (50, 6), (57, 1.6), (65, 1.2)], 7, 2.6)

    def hoop(radius, low, high):
        return lathe([(radius, low), (radius + 2.6, low), (radius + 2.6, high), (radius, high), (radius, low)],
                     segments=96, material=iron)

    def rivets(radius, height):
        return instances(sphere(1.7, material=iron), [(radius * cos(turn), height, -radius * sin(turn)) for turn in turns])

    return group(
        instances(model(strap, material=iron), [(0, 0, 0)] * 14, rotation=[(0, turn, 0) for turn in turns]),
        instances(model(foot, material=iron), [(0, 0, 0)] * 3, rotation=[(0, 0.5 + index * tau / 3, 0) for index in range(3)]),
        hoop(72.4, 88, 96), hoop(58.8, 53, 58), hoop(41.4, 17, 24),
        rivets(75.4, 92), rivets(61.8, 55.5), rivets(44.4, 20.5),
        [cuboid(80, 2.4, 4, position=(0, 19, z), material=iron) for z in (-26, -13, 0, 13, 26)],
        lathe([(0, 0), (61, 0), (65, 4), (63, 4), (60, 1), (0, 1)], segments=96, material=iron),
    )


def coal_bed(seed) -> Mesh:
    """Lumps of charcoal heaped in the basket, as one body that wears the glow as it is seen from above."""
    chance = np.random.default_rng(seed)
    points, normals, uvs, faces = [], [], [], []
    v, u = np.meshgrid(np.linspace(0, pi, 11), np.linspace(0, tau, 17), indexing="ij")
    ball = np.stack([np.sin(v) * np.cos(u), np.cos(v), np.sin(v) * np.sin(u)], -1)
    for index in range(COALS):
        size = chance.uniform(6, 10.5)
        high = 27 + 30 * (index / COALS) ** 0.8
        out = chance.random() if index > COALS // 2 else chance.uniform(0.6, 1)
        reach = (np.interp(high, *BOWL) - 1.65 * size) * np.sqrt(out)
        turn = index * 2.39996
        blocky = np.sign(ball) * np.abs(ball) ** 0.62
        for _ in range(3):
            way = chance.normal(size=3)
            blocky = blocky * (1 + 0.13 * np.sin(blocky @ way * 2.2 + chance.uniform(0, 6)))[..., None]
        shape = blocky * size * chance.uniform((0.8, 0.6, 0.6), (1.35, 0.9, 1.0))
        frame, _ = np.linalg.qr(chance.normal(size=(3, 3)))
        frame *= np.sign(np.linalg.det(frame))
        grid = shape @ frame.T + (reach * cos(turn), high - 5 * (reach / 47) ** 2, reach * sin(turn))
        across, down = np.gradient(grid, axis=1), np.gradient(grid, axis=0)
        across[:, [0, -1]] = grid[:, [1]] - grid[:, [-2]]
        normal = np.cross(across, down)
        normal /= np.linalg.norm(normal, axis=-1, keepdims=True) + 1e-9
        normal[0], normal[-1] = frame[:, 1], -frame[:, 1]
        base = len(points)
        points += grid.reshape(-1, 3).tolist()
        normals += normal.reshape(-1, 3).tolist()
        uvs += np.clip(0.5 + grid[..., [0, 2]] / 120, 0, 1).reshape(-1, 2).tolist()
        for row in range(10):
            for column in range(16):
                at = base + row * 17 + column
                faces += [at, at + 1, at + 17, at + 1, at + 18, at + 17]
    return Mesh.triangles(points, faces, normals, uvs)


def paving():
    """Flagstones in courses, none quite as high, as level or as dark as the next."""
    chance = np.random.default_rng(3)
    stones = []
    for course in range(STONES):
        right = -1000 - chance.uniform(0, 90)
        while right < 1000:
            long = chance.uniform(70, 130)
            stones.append((right + long / 2, chance.uniform(-7, -6), 390 - course * 62, long - 3))
            right += long
    stones = np.array(stones)
    tooth = texture(shader("""
        fn shade(uv: vec2<f32>) -> vec4<f32> {
            let at = uv * vec2<f32>(100.0, 60.0);
            return vec4<f32>(vec3<f32>(0.6 * noise(at * 0.16) + 0.25 * noise(at * 0.5) + 0.15 * noise(at * 1.7)), 1.0);
        }"""), 400, 240)
    stone = material(roughness=0.6, relief=tooth, relief_depth=2.5, relief_shoulder=0)
    return instances(cuboid(100, 12, 59, radius=2.2, material=stone), stones[:, :3],
                     scale=np.column_stack([stones[:, 3] / 100, np.ones((len(stones), 2))]),
                     rotation=chance.normal(0, 0.006, (len(stones), 3)) * (1, 0, 1),
                     color=np.array([0.44, 0.40, 0.36]) * chance.uniform(0.72, 1.12, (len(stones), 1)))


def turns(time):
    """How far round the eye has gone, and the cards after it: they wait, and then turn to face it."""
    back = smooth(7.8, 6.3, time % ROUND)
    return AROUND * smooth(2.4, 4.4, time % ROUND) * back, AROUND * smooth(4.9, 5.6, time % ROUND) * back


def eye(turn):
    away = DISTANCE + 150 * sin(turn)                   # further back where one fire stands nearer than the other
    return away * sin(turn), 190, away * cos(turn)


# The sparks.


def sparks(time, seed):
    """Where each spark of one fire is, which way it flies, how far through its rise it is, and the cell it is on."""
    own, bearing, spread, slow = np.random.default_rng(seed).random((4, SPARKS))

    def place(age):
        reach = (10 + 26 * spread) * (0.4 + age)
        sway = 12 * np.sin(age * tau * 1.5 + own * tau) * age
        return np.stack([np.cos(bearing * tau) * reach + sway, 62 + 250 * age, np.sin(bearing * tau) * reach], -1)

    age = (time / np.where(slow < 0.5, LOOP, LOOP / 2) + own) % 1
    return place(age), place(age + 0.02) - place(age), age, np.floor((own + time / LOOP) * CELLS) % CELLS


NOTHING = Mesh.triangles([(0, 0, 0)] * 3, [0, 1, 2])


def spark_cards(places, ways, ages, cells, turn) -> Mesh:
    """A card for each spark, laid along its flight and turned to the eye, that shows its cell of the sheet."""
    if not len(places):
        return NOTHING
    right, up = np.array([cos(turn), 0, -sin(turn)]), np.array([0, 1, 0])
    way = np.column_stack([ways @ right, ways @ up])
    way *= (5.5 * (1 - 0.6 * ages) / np.linalg.norm(way, axis=1))[:, None]
    along, aside = way[:, :1] * right + way[:, 1:] * up, (way[:, 1:] * right - way[:, :1] * up) / 3
    row, column = np.divmod(cells, COLUMNS)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    points = np.stack([places + aside * x + along * y for x, y in corners], 1)
    uvs = np.stack([np.column_stack([(column + 0.5 + 0.47 * x) / COLUMNS, (row + 0.5 - 0.47 * y) / ROWS]) for x, y in corners], 1)
    faces = np.arange(len(places))[:, None] * 4 + (0, 1, 2, 0, 2, 3)
    return Mesh.triangles(points.reshape(-1, 3).tolist(), faces.ravel().tolist(), uvs=uvs.reshape(-1, 2).tolist())


def spark_heats():
    """What a spark is made of through the four quarters of its rise, each cooler than the last."""
    shape = texture(shader(SHAPE, FLAME), FLAME.width, FLAME.height)

    def cooled(heat, strength):
        most = np.interp(heat, np.linspace(0, 1, len(RAMP)), RAMP.max(1))
        glow = texture(shader(SPARK, heat=heat, most=most, ramp=RAMP), 8, 8)
        return material("#000", alpha_mode="blend", specular=0, double_sided=True, color_texture=shape,
                        emissive="white", emissive_texture=glow, emissive_strength=strength)
    return [cooled(0.95, 420), cooled(0.8, 300), cooled(0.62, 170), cooled(0.45, 80)]


# One fire, and what lies under the picture.


def fire(clock, x, blends, start, iron, bed, heats):
    seed = start + 1

    def now():
        at = clock() * FRAMES_PER_SECOND + start
        return at if blends else at // 1

    light, cover = (computed(lambda shown=shown: texture(play(now(), shown), 144, 192)) for shown in ("light", "cover"))
    card = plane(*CARD, cast_shadow=False, receive_shadow=False,
                 material=material("#000", alpha_mode="blend", specular=0, color_texture=cover,
                                   emissive="white", emissive_texture=light, emissive_strength=EXPOSURE))
    ruled = material(BLENDS if blends else STEPS, unlit=True)
    edges = group([cuboid(CARD[0], 0.7, 0.1, position=(0, side * CARD[1] / 2, 0), material=ruled) for side in (-1, 1)],
                  [cuboid(0.7, CARD[1], 0.1, position=(side * CARD[0] / 2, 0, 0), material=ruled) for side in (-1, 1)],
                  cast_shadow=False, visible=computed(lambda: 2.4 < clock() % ROUND < 7.8))

    def facing():
        across, _, toward = eye(turns(clock())[1])
        return atan2(across - x, toward)

    flame = group(card, edges, position=(0, FOOT + CARD[1] / 2, 0))
    flame.rotation.y = computed(facing)

    lamp = point_light((0, 130, 0), color="#ff9a45", radius=8, shadows=True,
                       intensity=computed(lambda: lumens(LAMP, 220) * between(SHINE, now())))
    lamp.position.y = computed(lambda: between(MIDDLE, now()))

    bodies = [model(NOTHING, material=heat, cast_shadow=False, receive_shadow=False) for heat in heats]

    @use_frame
    def rise(frame: Frame):
        places, ways, ages, cells = sparks(frame.time, seed)
        for quarter, body in enumerate(bodies):
            some = (ages * 4).astype(int) == quarter
            body.mesh = spark_cards(places[some], ways[some], ages[some], cells[some], turns(frame.time)[1])

    return group(basket(iron), model(coal_bed(seed), material=bed), flame, lamp, *bodies, position=(x, 0, 0))


def draw_ledger(pen: Graphics):
    """The number of every cell, and as a bar the light it gives; over the first of them, how far they are mixed."""
    pen.text_style(font_family="Monaco, Menlo", font_size=8)
    pen.no_stroke()
    for cell in range(CELLS):
        row, column = divmod(cell, 32)
        x, foot = MARGIN + column * PITCH + 1, STRIPS[row] + PICTURE + 29
        high = 20 * SHINE[cell] / SHINE.max()
        pen.fill(WORDS)
        pen.text(f"{cell + 1}", x, STRIPS[row] - 4)
        pen.fill("#2c1a0f")
        pen.rect(x, foot - high, PITCH - 2, high)
        pen.fill("#e08a3a")
        pen.rect(x, foot - high, PITCH - 2, 1.5)
    left, right, over = MARGIN + 1, MARGIN + CUT["weld"] * PITCH - 1, STRIPS[0] - 14
    pen.fill(WORDS)
    pen.polygon([(left, over), (right, over - 3), (right, over)])


def draw_heads(pen: Graphics, time):
    """Where each fire is on the strip: a window over two cells, or one of them; and a dot at each spark's cell."""
    at = time * FRAMES_PER_SECOND
    for index, (_, blends, start) in enumerate(FIRES):
        ink = BLENDS if blends else STEPS
        pen.no_stroke()
        pen.fill(ink)
        for cell in sparks(time, start + 1)[3]:
            row, column = divmod(cell, 32)
            pen.circle(MARGIN + (column + 0.5) * PITCH - 4 + 8 * index, STRIPS[int(row)] + PICTURE + 4, 1.1)
        place = (at + start) % CELLS if blends else (at + start) // 1 % CELLS
        pen.no_fill()
        pen.stroke(ink)
        pen.stroke_width(1.5)
        for row, top in enumerate(STRIPS):
            with pen.layer(clip=shapes.xywh(MARGIN - 1, top - 4, 32 * PITCH + 2, PICTURE + 40)):
                for column in (place - row * 32, place - row * 32 - CELLS):     # the last cell runs on into the first
                    pen.rect(MARGIN + column * PITCH, top - 2, PITCH, PICTURE + 34)


def draw_flow(pen: Graphics):
    pen.stroke(WORDS)
    pen.stroke_width(0.9)
    for x in range(8, 96, 10):
        for y in range(8, 96, 10):
            right, down = swirl(x / 96 - 0.5, y / 96 - 0.5)
            pen.line(x - 5.5 * right, y - 5.5 * down, x + 5.5 * right, y + 5.5 * down)
            pen.circle(x + 5.5 * right, y + 5.5 * down, 1)


def findings():
    """What was measured on the fire before it was cut into cells."""
    return [f"{CUT['puffs']:.1f} puffs a second; a bed", f"{100 * CUT['width']:.0f} cm wide gives {1.5 / CUT['width'] ** 0.5:.1f}, 1.5/\u221aD",
            "a cell guessed from the two", f"beside it is {100 * CUT['saved']:.0f} % nearer", f"when they are carried, at {CUT['share']:.1f}",
            "of the speed of the gas"]


@sketch(size=(WIDTH, HEIGHT), pixel_ratio=2, capture_at=0.62, duration=ROUND,
        tags=("Studies/Effects", "Materials/Lighting", "World/Scenes"))
def flipbook_fire():
    clock = use_time()
    at = computed(lambda: clock() * FRAMES_PER_SECOND)
    mask, flow = packed_mask(), flow_map()
    glowing = computed(lambda: shader(BED, mask, flow, at=clock() / LOOP, strength=0.18, ramp=RAMP))

    iron = material("#4a443f", metallic=0.9, roughness=0.55)
    bed = material("#1a1512", roughness=0.95, emissive="white", emissive_strength=110,
                   emissive_texture=computed(lambda: texture(glowing(), 256, 256)))
    heats = spark_heats()
    space = scene([fire(clock, *each, iron, bed, heats) for each in FIRES], paving(),
                  camera(computed(lambda: eye(turns(clock())[0])), (0, 142, 0), fov="30deg"),
                  ambient_intensity=25, ambient_color="#8fa4d8", tonemap="aces", bloom=0.06, samples=4,
                  classes="place", top=TOP, left=0, width=WIDTH, height=STAGE, background="#050507")

    def cell(start):
        return int(at() + start) % CELLS + 1

    def line(words, top, left=None, right=None, classes=""):
        return text(words, classes=f"place {classes}", left=left, right=right, top=top)

    def says(blends, start):
        if not blends:
            return f"steps, {cell(start)}"
        part = round(100 * (at() % 1))
        return f"blends {cell(start)} and {cell(start + 1)}, {100 - part} to {part}"

    names = [line(computed(lambda each=each: says(*each[1:])), 0, 0, classes=f"burnt {'blends' if each[1] else 'steps'}")
             for each in FIRES]

    @use_frame
    def follow(frame: Frame):
        for name, (x, *_) in zip(names, FIRES):
            across, down, _ = space.project((x, 0, 0))
            name.translate_x, name.translate_y = across - name.bounds.width / 2, min(down + 40, TOP + STAGE - 22)

    def figure(left, label, drawing, size=SMALL):
        width, height = size
        return (line(label, BAND - 14, left, classes="label"),
                box(classes="place", left=left, top=BAND, width=width, height=height, background=drawing))

    def film(start, blends=False, carry=CARRY):
        return computed(lambda: play(at() + start if blends else (at() + start) // 1, "film", carry))

    return box(
        space, *names,
        line("Two fires from one sheet", 9, MARGIN, classes="blends"),
        line(computed(lambda: f"{clock() % ROUND:.2f} s"), 9, right=MARGIN),
        line(f"The sheet, a second to a row; 1 to {CUT['weld']} are mixed with what came after {CELLS}", 576, MARGIN),
        line("The left fire is a window one cell wide that slides,", 576, right=404, classes="blends"),
        line("the right one stands on a cell and jumps to the next", 576, right=MARGIN, classes="steps"),
        [box(classes="place", left=MARGIN, top=top, width=32 * PITCH, height=PICTURE,
             background=shader(STRIP, FLAME, first=32 * row, ramp=RAMP)) for row, top in enumerate(STRIPS)],
        canvas(draw_ledger, classes="place", inset=0),
        canvas(lambda pen: draw_heads(pen, clock()), classes="place", inset=0),
        figure(40, "heat", shader(GREY, FLAME, channel=(1, 0, 0))),
        figure(120, "cover", shader(GREY, FLAME, channel=(0, 1, 0))),
        figure(200, "motion", shader(AS_IT_IS, MOTION)),
        figure(312, computed(lambda: f"cell {cell(0)}"), film(0)),
        figure(392, computed(lambda: f"cell {cell(1)}"), film(1)),
        figure(472, "laid over", film(0, blends=True, carry=0)),
        figure(552, "carried", film(0, blends=True)),
        figure(632, computed(lambda: f"cell {cell(23)}"), film(23)),
        figure(744, "mask", shader(AS_IT_IS, mask), SQUARE),
        line("flow", BAND - 14, 850, classes="label"),
        canvas(draw_flow, classes="place", left=850, top=BAND, width=SQUARE[0], height=SQUARE[1]),
        figure(956, "coals", glowing, SQUARE),
        [line(words, BAND + 1 + 16 * index, 1076, classes="label") for index, words in enumerate(findings())],
        stylesheet=STYLESHEET)
