"""The pictures of the page, at the size they were saved: each planet a ball worked out in space, and the rest drawn.

A ball is a skin, a colour for every place on it, seen from the front with a lamp over the left shoulder. A ring lies
in a plane of its own round it, so it goes behind and comes before, throws its shadow on the ball and stands in the
ball's. What is lettered is in the one condensed black face of the page, ten pixels tall, with an edge of ink.
"""

from math import cos, pi, radians, sin

import numpy as np

from sigil import Gradient, Graphics, Path, Transform, io, motion, render_cpu, shapes

FINE = 4                                        # how many samples a pixel has across and down
LAMP = np.array([-0.52, -0.62, 0.59])           # x to the right, y down, z toward the eye
YELLOW, WHITE, RED, INK = "#ffff00", "#ffffff", "#ff0000", "#000000"
FACE = "Impact, Anton, Arial Black"


def rgb(color):
    return np.array([*bytes.fromhex(color[1:])]) / 255


# In space.

def view(size, x, y, radius):
    """The samples of a picture as places across and down from a middle, in radii."""
    down, across = (np.mgrid[:size[1] * FINE, :size[0] * FINE] + 0.5) / FINE
    return (across - x) / radius, (down - y) / radius


def turned(points, axis, angle):
    """Points turned round one of the three axes."""
    first, second = [index for index in range(3) if index != axis]
    out = points.copy()
    out[..., first] = points[..., first] * cos(angle) - points[..., second] * sin(angle)
    out[..., second] = points[..., first] * sin(angle) + points[..., second] * cos(angle)
    return out


def noise(points, seed, octaves=4):
    """A smooth value for each point of space, from 0 to 1, coarse and then finer."""
    whole, weight = 0.0, 0.0
    for octave in range(octaves):
        at = points * 2**octave + 17.3 * octave
        corner = np.floor(at)
        ease = (at - corner) ** 2 * (3 - 2 * (at - corner))
        value = 0.0
        for step in np.ndindex(2, 2, 2):
            share = np.prod(np.where(np.array(step) == 1, ease, 1 - ease), axis=-1)
            value += share * motion.random(tuple(np.moveaxis(corner + step, -1, 0).astype(int)), seed=f"{seed} {octave}")
        whole, weight = whole + value * 0.5**octave, weight + 0.5**octave
    return whole / weight


def between(value, *stops):
    """The colour at a value, between colours that stand at values."""
    at = [place for _, place in stops]
    colors = np.array([rgb(color) for color, _ in stops])
    return np.stack([np.interp(value, at, colors[:, channel]) for channel in range(3)], -1)


def globe(size, x, y, radius, skin, *, turn=(0, 0, 0), ring=None, gloss=0.5, ambient=0.16, glow=None):
    """A ball in a picture so large. ``turn`` is its nod, its spin and its lean; ``ring`` how it is tilted and leans, how
    far from the middle it begins and ends in radii of the ball, and the colours across it; ``glow`` how bright it is
    from its edge to its middle, where it gives its own light."""
    across, down = view(size, x, y, radius)
    away = across**2 + down**2
    depth = np.sqrt(np.clip(1 - away, 0, None))
    normal = np.stack([across, down, depth], -1)
    lamp = LAMP / np.linalg.norm(LAMP)
    lit, there = np.clip(normal @ lamp, 0, 1), away <= 1
    color = skin(turned(turned(turned(normal, 2, -turn[2]), 0, -turn[0]), 1, -turn[1]))

    if ring:
        tilt, lean, begin, end, stops = ring
        # Its plane by the upright of it; where the sight of a sample meets that, and how far out.
        up = np.array([sin(lean) * cos(tilt), -cos(lean) * cos(tilt), sin(tilt)])
        meets = -(across * up[0] + down * up[1]) / up[2]
        out = np.sqrt(away + meets**2)
        # A place on the ball is in the ring's shadow where the way from it to the lamp goes through the ring.
        along = -(normal @ up) / (lamp @ up)
        passes = np.linalg.norm(normal + along[..., None] * lamp, axis=-1)
        lit = np.where((along > 0) & (passes > begin) & (passes < end), 0.3 * lit, lit)

    if glow is None:
        shine = np.clip(2 * lit * depth - lamp[2], 0, 1) ** 24
        color = color * (ambient + (1.12 - ambient) * lit[..., None]) + gloss * shine[..., None]
    else:
        bright = glow(depth)[..., None]
        color = color * np.minimum(bright, 1) + np.clip(bright - 1, 0, 1)
    pixels = np.dstack([np.clip(color, 0, 1), there])

    if ring:
        spot = np.stack([across, down, meets], -1)
        to_lamp = spot @ lamp
        is_dark = (to_lamp < 0) & (np.sum(spot**2, -1) - to_lamp**2 < 1)
        tone = between((out - begin) / (end - begin), *stops) * np.where(is_dark, 0.22, 1)[..., None]
        seen = (out > begin) & (out < end) & (~there | (meets > depth))
        pixels[seen] = np.dstack([tone, np.ones(out.shape)])[seen]
    return resolved(pixels)


def resolved(pixels):
    """Samples gathered into pixels."""
    height, width = pixels.shape[0] // FINE, pixels.shape[1] // FINE
    pixels = np.dstack([pixels[..., :3] * pixels[..., 3:], pixels[..., 3]])
    pixels = pixels.reshape(height, FINE, width, FINE, 4).mean((1, 3))
    pixels[..., :3] /= np.maximum(pixels[..., 3:], 1e-6)
    return (255 * pixels).round().astype(np.uint8)


# Skins: a colour for every place on a ball. x is to the right, y down and z toward the eye before it is turned.

def leather(light, seam):
    """A basketball's: two seams that halve it, and two that bow round the ends of one of them."""
    def skin(place):
        x, y, z = np.moveaxis(place, -1, 0)
        bowed = abs(abs(x) - 0.42 - 0.42 * y * y)
        line = np.minimum.reduce([abs(x), abs(y), bowed])
        pebbled = 0.9 + 0.2 * noise(place * 9, 3, 1)[..., None]
        return np.where((line < 0.045)[..., None], rgb(seam), rgb(light) * pebbled)
    return skin


def continents(sea, land, seed, share):
    def skin(place):
        rise = noise(place * 1.7, seed)
        shore = np.clip((rise - share) * 40, 0, 1)[..., None]
        return between(rise, (sea[0], share - 0.22), (sea[1], share)) * (1 - shore) + between(rise, (land[0], share), (land[1], share + 0.18)) * shore
    return skin


def belts(seed, stir, *stops):
    """A gas giant's: colours by latitude, from one pole to the other, that eddies have pulled about."""
    def skin(place):
        flow = noise(place * (1.5, 2.6, 1.5), seed) - 0.5
        curl = noise(place * (2.2, 7, 2.2) + flow[..., None] * 3, seed + 1, 3) - 0.5
        return between(np.arcsin(np.clip(place[..., 1], -1, 1)) / pi + 0.5 + stir * flow + 0.4 * stir * curl, *stops)
    return skin


def mottled(light, dark, seed, scale=2.4):
    return lambda place: between(noise(place * scale, seed), (dark, 0.3), (light, 0.65))


# Drawn.

def drawn(size, draw):
    """What a pen draws, as pixels."""
    pen = Graphics(*size)
    pen.no_stroke()
    draw(pen)
    return io.to_array(render_cpu(pen.finish(), *size))


def over(*pictures):
    """Pictures of one size, each laid over the one before."""
    out = np.zeros(pictures[0].shape)
    for picture in pictures:
        above, share = picture / 255, picture[..., 3:] / 255
        whole = share + out[..., 3:] * (1 - share)
        out[..., :3] = (above[..., :3] * share + out[..., :3] * out[..., 3:] * (1 - share)) / np.maximum(whole, 1e-6)
        out[..., 3:] = whole
    return (255 * out).round().astype(np.uint8)


def label(size, words, x, y, width, color=YELLOW, height=10):
    """Words so tall, drawn in until they are no wider than their room, over an edge of ink that is heavier below."""
    def draw(pen):
        pen.text_style(FACE, height / 0.79, letter_spacing=0.4)
        natural = pen.text_layout(words).width
        narrow = min(1, (width - 3) / natural)
        pen.translate(x + (width - narrow * natural) / 2, y + height + 1)
        pen.scale(narrow, 1)
        pen.fill(INK), pen.stroke(INK), pen.stroke_width(2.6)
        pen.text(words, 0, 0), pen.text(words, 1.2, 1)
        pen.no_stroke(), pen.fill(color)
        pen.text(words, 0, 0)
    return drawn(size, draw)


def shuttle(size):
    """A liner of the press: a hull lit from above, a tail fin, a wing toward the eye, five windows and a burner."""
    def draw(pen):
        pen.translate(size[0] / 2, size[1] / 2 - 2), pen.rotate(radians(-12.6)), pen.translate(-63, -30)
        for reach, color in ((20, "#ff6b00"), (14, "#ffd23c"), (8, "#ffffff")):
            pen.fill(color), pen.path(Path.from_svg(f"M14 26 Q{8 - reach * 0.4} 27 {13 - reach} 31 Q{8 - reach * 0.4} 35 14 36 Z"))
        pen.fill(Gradient.linear(0, 24, 0, 39, [("#a8f08c", 0), ("#319431", 0.45), ("#0c2408", 1)]))
        pen.path(Path.from_svg("M9 27 Q10 24 16 24 L38 24 L38 38 L16 38 Q10 38 9 35 Z"))
        pen.fill(Gradient.linear(40, 4, 70, 26, [("#ff5a7a", 0), ("#c00028", 1)]))
        pen.path(Path.from_svg("M36 26 L44 5 L54 4 L78 24 Z"))                       # the fin
        pen.fill("#7a0018"), pen.path(Path.from_svg("M36 26 L44 5 L47 5 L42 26 Z"))
        hull = Path.from_svg("M18 27 Q22 21 48 20.5 L84 21 Q108 23 128 32.5 Q104 40 78 40.5 L34 41 Q18 40 18 34 Z")
        pen.fill(Gradient.linear(0, 20, 0, 41, [("#ffb4c4", 0), ("#ff1648", 0.28), ("#ce0031", 0.62), ("#5c0014", 1)]))
        pen.path(hull)
        with pen.layer(clip=hull):
            pen.fill("#ffffffc0"), pen.path(Path.from_svg("M30 24.4 Q70 21.4 106 26.6 Q70 23.4 30 26 Z"))
            pen.fill("#7a0018"), pen.rect(26, 20, 1, 22), pen.rect(98, 20, 1, 22)
            pen.fill(Gradient.linear(100, 24, 112, 30, [("#bff2ff", 0), ("#1c5ac8", 1)]))
            pen.path(Path.from_svg("M102 25 Q110 26.4 116 29.4 L104 29.6 Z"))
        for index in range(5):
            pen.fill("#4a0010"), pen.rect(43 + 9 * index, 27, 6, 6, 1)
            pen.fill(YELLOW), pen.rect(44 + 9 * index, 28, 4, 4, 1)
        pen.fill(Gradient.linear(60, 34, 60, 52, [("#ff5a7a", 0), ("#a50029", 0.35), ("#5c0014", 1)]))
        pen.path(Path.from_svg("M50 35.5 L88 35.5 L58 51 L44 51 Z"))                    # the wing
    return drawn(size, draw)


def vortex(size, x, y, radius, tilt, lean):
    """A disc of fire that winds into a hole, seen from the side, with four darts that show where to look."""
    across, down = view(size, x, y, radius)
    along, up = across * cos(lean) + down * sin(lean), (down * cos(lean) - across * sin(lean)) / tilt
    out, angle = np.hypot(along, up), np.arctan2(up, along)
    wound = out + 0.055 * np.sin(3 * angle + 11 * np.log(np.maximum(out, 0.05))) * np.clip(3 * (1 - out), 0, 1)
    color = between(wound, (YELLOW, 0.3), ("#fff27a", 0.4), ("#ffad42", 0.54), ("#ff5a00", 0.7), ("#f70000", 0.86), ("#7a0010", 1))
    color *= (0.8 + 0.3 * np.clip(-up, -0.6, 0.7))[..., None]
    disc = resolved(np.dstack([np.clip(color, 0, 1), (out < 1) & (out > 0.3)]))

    def darts(pen):
        for turn, away in ((90, tilt * radius + 9), (270, tilt * radius + 9), (0, radius + 7), (180, radius + 7)):
            with pen.state():
                pen.translate(x, y), pen.rotate(lean + radians(turn)), pen.translate(away, 0)
                pen.fill(YELLOW), pen.stroke(INK), pen.stroke_width(1)
                pen.polygon([(-8, 0), (6, -6), (2.5, 0), (6, 6)])
    return over(disc, drawn(size, darts))


def wordmark(size):
    """The name of the page. A rainbow comes round it: behind the great letters over the top, and before their feet."""
    x, y, wide, tall, lean = 176, 63, 91, 51, radians(-18)
    down, across = (np.mgrid[:size[1] * FINE, :size[0] * FINE] + 0.5) / FINE
    along = ((across - x) * cos(lean) + (down - y) * sin(lean)) / wide
    up = ((down - y) * cos(lean) - (across - x) * sin(lean)) / tall
    out, angle = np.hypot(along, up), np.degrees(np.arctan2(up, along)) % 360
    run = (angle - 12) % 360                                    # it begins as a point at the lower right
    begun = np.clip(run / 205, 0, 1)
    inner = 1 - 0.52 * begun**2 * (3 - 2 * begun)
    share = (out - inner) / np.maximum(1 - inner, 1e-6)
    streak = noise(np.stack([share * 9, np.radians(run) * 0.8, 0 * share], -1), 8, 2)
    color = between(share + 0.12 * (streak - 0.5), ("#fff89a", 0), ("#ffef00", 0.1), ("#ffad42", 0.3), ("#ff5a00", 0.46),
                    ("#f70000", 0.6), ("#c00078", 0.76), ("#7310c6", 0.88), ("#3a0a78", 1))
    color *= (0.94 + 0.2 * np.cos(np.radians(angle - 215)))[..., None]
    band = np.dstack([np.clip(color, 0, 1), (share > 0) & (out < 1)])
    before = band.copy()
    before[..., 3] *= run < 178

    def letters(words, left, top, height, width):
        def draw(pen):
            pen.text_style(FACE, height / 0.79)
            natural = pen.text_layout(words).width
            pen.translate(left, top + height), pen.apply(Transform.skew(radians(-9), 0)), pen.scale(width / natural, 1)
            pen.stroke_linejoin("miter")
            depth = round(height / 11)
            pen.fill("#000018"), pen.stroke("#000018"), pen.stroke_width(5)
            pen.text(words, depth, depth), pen.text(words, 0, 0)
            pen.no_stroke()
            for step in range(depth, 0, -1):                    # the side of the letters, darker the deeper
                pen.fill(tuple(between(np.array(step / depth), ("#3c7ab4", 0), ("#0a1a4a", 1)).tolist())), pen.text(words, step, step)
            pen.fill("#e8ffff"), pen.text(words, -0.9, -0.9)    # the edge that the light is on
            pen.fill(Gradient.linear(0, -height, 0, 0, [("#0a3f8c", 0), ("#1b8ad6", 0.3), ("#7ae0e8", 0.5), ("#00786c", 0.53),
                                                        ("#2fb48c", 0.7), ("#cede73", 0.9), ("#ffffc6", 1)]))
            pen.text(words, 0, 0)
        return drawn(size, draw)

    return over(resolved(band), letters("JAM", 132, 25, 81, 124), resolved(before), letters("SPACE", 13, 46, 42, 112))


# What each file of the page shows. The size is what the document says of it.

def star(depth):
    """How bright a sun is: dark at its edge, and past white in the middle."""
    return 0.3 + 0.75 * depth + 0.9 * np.clip(depth - 0.86, 0, 1) / 0.14


def picture(name, size, words="", color=YELLOW):
    """The drawing of a file, by its name."""
    if name in ("fast", "break"):
        return label(size, words, 20 if name == "fast" else -1, -0.5, 32, color, 9)
    if name == "jamlogo":
        return wordmark(size)
    if name == "pressbox":
        return over(shuttle(size), label(size, words, 50, 42, 80, color))
    if name == "sitemap":
        return over(vortex(size, 36, 33, 30, 0.5, radians(-33)), label(size, words, 60, 27, 42, color))
    planets = {
        "jamcentral": lambda: globe(size, 27.5, 40, 26, continents(("#5410c8", "#8b3af0"), ("#08c800", "#a8ff5a"), 5, 0.47), turn=(0.2, 0.9, 0.2)),
        "bball": lambda: globe(size, 31, 37, 24.5, leather("#ff9410", "#5a2000"), turn=(0.35, 0.5, 0.25)),
        "lunartunes": lambda: globe(size, 48, 46, 29, mottled("#1f7ae6", "#0a3fa8", 4), ring=(radians(17), radians(-20), 1.18, 1.6, (("#ad0810",
            0), ("#ff7a9a", 0.35), ("#f71018", 0.6), ("#7a0010", 1)))),
        "lineup": lambda: globe(size, 33, 32, 17.5, mottled("#ff3c4a", "#c80a18", 7), ring=(radians(26), radians(-22), 1.2, 1.72, (("#089494", 0),
            ("#21ffff", 0.3), ("#c6ffff", 0.6), ("#21c6d6", 1)))),
        "jump": lambda: globe(size, 28.5, 31, 20.5, mottled("#7cff70", "#20c820", 9, 3), glow=star),
        "souvenirs": lambda: globe(size, 41.5, 47, 35, mottled("#5af0ff", "#18c4d8", 12, 3), glow=star),
        "junior": lambda: globe(size, 24, 34, 22, belts(21, 0.16, ("#0a8c00", 0), ("#00c800", 0.12), ("#ffff00", 0.24), ("#9cf000", 0.34),
            ("#00c81e", 0.42), ("#ffff3c", 0.52), ("#7be000", 0.62), ("#00b400", 0.7), ("#e6ff00", 0.8), ("#0a8c00", 1)), turn=(0.2, 0, -0.12)),
        "studiostore": lambda: globe(size, 47, 42, 29, belts(33, 0.24, ("#ff9400", 0), ("#ffb43c", 0.14), ("#6b08ce", 0.24), ("#8c2ae0", 0.31),
            ("#ff9400", 0.36), ("#ffc65a", 0.47), ("#6b08ce", 0.53), ("#4a0696", 0.62), ("#ff8400", 0.67), ("#7310c6", 0.8), ("#ff9400", 0.9)),
            turn=(0.15, 0.4, -0.16)),
        "behind": lambda: globe(size, 33, 37, 25, belts(47, 0.2, ("#000873", 0), ("#0a1a9c", 0.24), ("#21ffff", 0.28), ("#0a1a9c", 0.32),
            ("#000873", 0.44), ("#21ffff", 0.5), ("#0a1a9c", 0.54), ("#000873", 0.64), ("#18e7ef", 0.69), ("#0a1a9c", 0.73), ("#000660", 1)),
            turn=(0.25, 1.1, -0.28), ambient=0.3),
    }
    room = {"lunartunes": (19, 57, 9), "lineup": (6, 52, 9)}.get(name, (0, size[0], 10))
    return over(planets[name](), label(size, words, room[0], -1, room[1], color, room[2]))


BOUNCE, FRAMES, FRAME = 13, 6, 40       # how high the ball goes, and how many pictures so large a bounce is


def bouncing(index):
    """One picture of the ball that turns as it bounces, flat where it meets the floor."""
    lift = sin(pi * index / FRAMES)
    ball = globe((FRAME, FRAME), 20, 25.5 - BOUNCE * lift, 13, leather("#ff6b1c", "#4a1200"), turn=(0.3 + pi * index / FRAMES, 0.35, 0.3))
    if index:
        return ball
    rows, columns = np.arange(FRAME), np.arange(FRAME)          # the floor at row 39, the middle at column 20
    return ball[(38.5 - (38.5 - rows) / 0.84).round().astype(int).clip(0, 39)][:, (19.5 + (columns - 19.5) / 1.12).round().astype(int)]


# The sky, one tile of it: its stars by where they stand and how bright each is, of 255.
TILE = 111
STARS = np.array("""
96 64 253  69 9 244  59 101 238  44 43 235  9 104 233  3 66 222  89 79 219  40 105 209  14 48 205  16 12 194  50 65 188
52 30 161  15 85 153  28 52 150  102 102 145  73 87 143  38 24 140  94 22 138  107 64 133  43 13 130  11 32 129  85 45 128
32 84 127  61 36 125  13 5 120  107 1 112  98 46 112  22 70 110  86 21 109  68 68 97  48 80 97  40 0 72  107 110 68
""".split(), int).reshape(-1, 3)


def sky():
    """The tile that the page is papered with. What leaves it at one edge comes in at the other, or the seam would show."""
    down, across = np.mgrid[:TILE, :TILE]
    light = np.zeros((TILE, TILE))
    for rank, (x, y, peak) in enumerate(STARS):
        right, below = ((axis - place + TILE // 2) % TILE - TILE // 2 for axis, place in ((across, x), (down, y)))
        away, bright = np.hypot(right, below), peak / 255
        light += bright * (np.exp(-away**2 / 0.9) + 0.36 * np.exp(-away / (0.5 + 1.2 * bright**2)))
        if rank < 14:                                           # what a lens makes of a bright one: a cross, and on the brightest another between
            reach = 3 + 5.5 * bright**2
            light += bright * 0.6 * np.where((right == 0) | (below == 0), np.clip(1 - away / reach, 0, 1), 0)
            if rank < 6:
                light += bright * 0.45 * np.where(abs(right) == abs(below), np.clip(1 - away / (0.8 * reach), 0, 1), 0)
    grey = (255 * np.clip(light, 0, 1)).round().astype(np.uint8)
    return np.dstack([grey, grey, grey, np.full_like(grey, 255)])


def odometer(figures):
    """The counter's picture: white figures on wheels of a black that is lit across the middle, a frame round each."""
    rows = np.linspace(-1, 1, 17)
    wheel = np.repeat((20 + 46 * np.clip(1 - rows**2, 0, 1) ** 2)[:, None], 11, 1)
    wheel[[0, -1]], wheel[:, [0, -1]] = 156, 156

    def draw(pen):
        pen.text_style("Courier New, Courier", 15, font_weight=700), pen.fill(WHITE)
        for index, figure in enumerate(figures):
            pen.text(figure, 11 * index + 1, 13)
    size = 11 * len(figures), 17
    ground = np.dstack([np.tile(wheel, len(figures))] * 3 + [np.full((17, size[0]), 255)]).astype(np.uint8)
    return over(ground, drawn(size, draw))
