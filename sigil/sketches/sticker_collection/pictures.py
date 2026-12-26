"""The six moving pictures, drawn: five as arrays of red, green, blue and alpha, and the dancer with a pen.

Each stands for a clip that somebody could have downloaded, and is worked out from how its subject is made. The star is
foil pressed with little gratings, the square three printing inks on clear film, the diamond a brilliant whose planes
light is sent through, and the heart a cushion of vinyl welded at its rim. All come round: the last frame leads to the first.
"""

from math import cos, hypot, pi, radians, sin, sqrt, tan, tau

import numpy as np
from PIL import Image as Bitmap
from PIL import ImageDraw

from sigil import Graphics, Image, Path, render_cpu
from sigil.shapes import curve


def ink(text: str) -> np.ndarray:
    """A colour as three numbers from 0 to 1."""
    return np.array([int(text[at:at + 2], 16) for at in (1, 3, 5)]) / 255


def grid(side: int) -> tuple[np.ndarray, np.ndarray]:
    """The middle of each pixel of a square picture, from -1 to 1 across and down."""
    down, across = (np.mgrid[:side, :side] + 0.5) * 2 / side - 1
    return across, down


def turned(x, y, angle: float):
    return x * cos(angle) - y * sin(angle), x * sin(angle) + y * cos(angle)


def picture(color: np.ndarray, alpha: np.ndarray) -> Bitmap.Image:
    return Bitmap.fromarray((np.dstack([color, alpha]).clip(0, 1) * 255 + 0.5).astype("uint8"), "RGBA")


def smooth(value, low: float, high: float):
    share = ((value - low) / (high - low)).clip(0, 1)
    return share * share * (3 - 2 * share)


# The star: prismatic foil.

GROOVES = 1650      # nanometres between two grooves of a grating
TILE = 0.105        # how wide a tile of one grating is, where the star is 2 across
WAY = np.random.default_rng(6).permutation(np.arange(16) * pi / 16).reshape(4, 4)   # which way the grooves of a tile run


def spectrum(length: np.ndarray) -> np.ndarray:
    """The colour of light of a wavelength in nanometres; black where the eye sees none."""
    return np.stack([np.exp(-((length - peak) / width) ** 2) for peak, width in ((612, 48), (546, 42), (462, 36))], axis=-1)


def star(share: float, side: int = 240) -> Bitmap.Image:
    """A star of ten bent planes, rocked on its middle. A tile sends back the one colour whose waves its grooves put in step."""
    across, down = grid(side)
    rock = sin(tau * share)
    x, y = turned(across, down, radians(9) + radians(7) * rock)
    around, away = np.arctan2(x, -y) % (tau / 5), np.hypot(x, y)
    aside = np.where(around > tau / 10, tau / 5 - around, around)
    # The line from a tip, at 0.97, to the notch beside it, a fifth of a half turn on.
    tip, notch = np.array([0.97, 0.0]), 0.47 * np.array([cos(pi / 5), sin(pi / 5)])
    way = notch - tip
    along, off = away * np.cos(aside) - tip[0], away * np.sin(aside)
    inside = (way[1] * along - way[0] * off) / hypot(*way) < 0

    # Which way the plane under a place faces: two planes meet on the line from the middle to each tip.
    fifth = np.floor((np.arctan2(x, -y) % tau) / (tau / 5))
    facing = fifth * tau / 5 + np.where(around > tau / 10, tau / 5 - 0.55, 0.55) + radians(7) * rock
    lean = 0.30 * np.stack([np.sin(facing), -np.cos(facing)])
    half = np.stack([0.42 * across - 0.45 + 0.35 * rock, 0.42 * down - 0.55]) + lean     # half way from the lamp to the eye

    first, second = turned(x, y, pi / 4)
    column, line = np.floor(first / TILE).astype(int), np.floor(second / TILE).astype(int)
    grooves = WAY[line % 4, column % 4]
    path = GROOVES * abs(half[0] * np.cos(grooves) + half[1] * np.sin(grooves))
    light = sum(spectrum(path / order) / order ** 0.7 for order in (1, 2, 3))
    seam = np.maximum(abs(first / TILE % 1 - 0.5), abs(second / TILE % 1 - 0.5)) > 0.46
    plain = 0.80 + 0.36 * (half * lean).sum(axis=0) / 0.3
    # Where a grating answers, its colour stands for most of the gold.
    foil = ink("#ffe07a") * (plain * (1 - 0.50 * light.max(axis=-1).clip(0, 1)))[..., None] + (0.78 + 0.25 * plain)[..., None] * light
    return picture(foil * np.where(seam, 0.86, 1)[..., None], inside.astype(float))


# The square: three inks on clear film.

INKS = np.array([[0.04, 0.66, 0.90], [0.93, 0.10, 0.52], [1.00, 0.90, 0.06]])   # what cyan, magenta and yellow let through


def gel(share: float, side: int = 240) -> Bitmap.Image:
    """Three discs of ink that go round. What lies in several takes from the light what each of them takes."""
    x, y = grid(side)
    through = np.full((side, side, 3), 0.93)
    for index, color in enumerate(INKS):
        angle = tau * (share + index / 3)
        disc = smooth(np.hypot(x - 0.31 * sin(angle), y + 0.31 * cos(angle)), 0.512, 0.496)
        through = through * (1 - disc[..., None] * (1 - color))
    # A pixel hides as much as its darkest colour takes, and the rest of its colour is laid over what is beneath.
    hidden = 1 - through.min(axis=-1)
    square = smooth(np.maximum(abs(x), abs(y)), 0.93, 0.918)
    return picture((through - (1 - hidden)[..., None]) / hidden[..., None], hidden * square)


# The sparkles, which the heart wears too.

def spark(canvas: list[np.ndarray], x, y, size: float, tilt: float = 0.0, narrow: float = 0.66):
    """Lays a star of four points on a picture, its eight planes in three yellows by how they face a lamp at the upper left."""
    if size <= 0.004:
        return
    x, y = turned(x, y, tilt)
    x, y = x / narrow, y
    pixel = 2 / len(x)
    reach = (np.sqrt(abs(x) / size) + np.sqrt(abs(y) / size)) ** 2 * size        # `size` on the outline
    slope = np.hypot(*np.gradient(reach, pixel))
    cover = (0.5 - (reach - size) / (slope * pixel).clip(1e-6)).clip(0, 1)
    upright = abs(y) > abs(x)
    lit = np.where(upright, np.where(x < 0, 1, 0), np.where(y < 0, 1, 0))
    tone = np.where((upright & (x > 0) & (y > 0) | ~upright & (x > 0) & (y > 0))[..., None], ink("#f3a900"),
                    np.where(lit[..., None] == 1, ink("#fff07c"), ink("#ffd52b")))
    color, alpha = canvas
    canvas[0], canvas[1] = color + (tone - color) * cover[..., None], np.maximum(alpha, cover)


def pulse(share: float, at: float, width: float) -> float:
    """1 at one moment of the loop, falling to 0 on both sides of it."""
    off = abs((share - at + 0.5) % 1 - 0.5)
    return 0.5 + 0.5 * cos(pi * min(1, off / width))


def sparkles(share: float, side: int = 512) -> Bitmap.Image:
    x, y = grid(side)
    canvas = [np.broadcast_to(ink("#ffd52b"), (side, side, 3)), np.zeros((side, side))]
    for left, top, size, at, least in ((-0.24, 0.06, 0.88, 0.0, 0.80), (0.58, -0.50, 0.44, 0.40, 0.25), (0.55, 0.60, 0.34, 0.70, 0.0)):
        spark(canvas, x - left, y - top, size * (least + (1 - least) * pulse(share, at, 0.42)), 0.10 * sin(tau * (share - at)))
    return picture(*canvas)


# The diamond: a round brilliant, by its planes.

BLUES = np.array([ink(tone) for tone in ("#0a4f9c", "#0a7fd0", "#2f93ea", "#62b8f7", "#8fd7fb", "#bdeafd", "#e6f7ff", "#ffffff")])


def brilliant() -> tuple[np.ndarray, np.ndarray]:
    """The 73 planes of the cut, as the way each faces and how far it is from the middle, where the girdle is 1 round.

    The crown rises at 34.5 degrees and the pavilion falls at 40.8, the table is 0.57 across, as such stones are cut."""
    faces, away = [np.array([0, 0, 1.0])], [(1 - 0.57) * tan(radians(34.5)) + 0.03]

    def ring(count: int, start: float, steep: float, point: tuple[float, float], up: int):
        for index in range(count):
            angle = start + tau * index / count
            face = np.array([sin(steep) * cos(angle), sin(steep) * sin(angle), up * cos(steep)])
            faces.append(face)
            away.append(face @ np.array([point[0] * cos(angle), point[0] * sin(angle), point[1]]))

    eighth = tau / 8
    table = away[0]
    ring(8, 0, radians(34.5), (1, 0.03), 1)                                        # the kites
    ring(8, eighth / 2, radians(20), (0.57 * cos(eighth / 2), table), 1)           # the triangles round the table
    ring(16, eighth / 4, radians(41.5), (cos(eighth / 4), 0.03), 1)                # above the girdle
    ring(16, eighth / 4, pi / 2, (cos(eighth / 4) * 0.998, 0), 1)                  # the girdle
    ring(16, eighth / 4, radians(42.3), (cos(eighth / 4), -0.03), -1)              # below it
    ring(8, 0, radians(40.8), (1, -0.03), -1)                                      # down to the point
    return np.array(faces, "f4"), np.array(away, "f4")


FACES, AWAY = brilliant()


def daylight(way: np.ndarray) -> np.ndarray:
    """How bright the room is each way: white over the stone, a dark place where the one who looks at it stands."""
    window = smooth(way @ np.array([-0.45, 0.55, 0.70]), 0.55, 0.75)
    second = smooth(way @ np.array([0.80, 0.35, 0.49]), 0.80, 0.90)
    return (0.34 + 0.24 * way[:, 1] + 0.62 * window + 0.5 * second).clip(0, 1)


def diamond(share: float) -> Bitmap.Image:
    """An eighth of a turn of the stone, which brings a stone of eight parts back to how it was. Printed in eight blues."""
    side = 768                                      # half as fine again as the file, for the edges
    x, y = grid(side)
    lean, tip = radians(-9), radians(24)            # how the stone leans, and how far it is tipped toward the eye
    turn = share * tau / 8 + 0.2
    # Rays from the eye in the stone's own frame, whose z runs up through the table.
    x, y = turned(x, y, -lean)
    x, up = x.ravel() * 1.05, -y.ravel() * 1.05 - 0.22

    def own(right, high, near):
        """A way in the picture as one in the stone's frame."""
        a, c = near * cos(tip) - high * sin(tip), near * sin(tip) + high * cos(tip)
        a, b = -a, right
        return np.stack([a * cos(turn) - b * sin(turn), a * sin(turn) + b * cos(turn), c], axis=-1).astype("f4")

    def shown(way):
        """A way in the stone's frame as one in the picture, for what the room shows there."""
        a, b = way[:, 0] * cos(turn) + way[:, 1] * sin(turn), -way[:, 0] * sin(turn) + way[:, 1] * cos(turn)
        a = -a
        return np.stack([b, way[:, 2] * cos(tip) - a * sin(tip), a * cos(tip) + way[:, 2] * sin(tip)], axis=-1)

    zero = np.zeros_like(x)
    at, way = own(x, up, zero + 3), own(zero, zero, zero - 1)

    def meets(at, way, leaving: bool):
        facing = way @ FACES.T
        with np.errstate(divide="ignore", invalid="ignore"):
            far = (AWAY - at @ FACES.T) / facing
        if leaving:
            far = np.where(facing > 1e-6, far, np.inf)
            plane = far.argmin(axis=1)
        else:
            near, end = np.where(facing < -1e-6, far, -np.inf), np.where(facing > 1e-6, far, np.inf)
            plane = near.argmax(axis=1)
            struck = near.max(axis=1) < end.min(axis=1)
            return plane, np.take_along_axis(near, plane[:, None], 1), struck
        return plane, np.take_along_axis(far, plane[:, None], 1), None

    plane, far, struck = meets(at, way, False)
    at, way, plane, far = at[struck], way[struck], plane[struck], far[struck]
    at, face = at + way * far, FACES[plane]
    mirrored = way - 2 * (way * face).sum(1, keepdims=True) * face

    def bent(way, face, ratio):
        """Snell's law. ``face`` looks against the light. NaN where all of it is thrown back."""
        toward = -(way * face).sum(1, keepdims=True)
        rest = 1 - ratio ** 2 * (1 - toward ** 2)
        with np.errstate(invalid="ignore"):
            return ratio * way + (ratio * toward - np.sqrt(rest)) * face

    index = 2.42
    inner, place, light, left = bent(way, face, 1 / index), at, np.zeros(len(at)), np.ones(len(at))
    for _ in range(5):
        plane, far, _ = meets(place + inner * 1e-3, inner, True)
        place, face = place + inner * (far + 1e-3), FACES[plane]
        out = bent(inner, -face, index)
        free = ~np.isnan(out[:, 0])
        light += np.where(free, left * 0.83 * daylight(shown(np.where(free[:, None], out, 0))), 0)
        left = np.where(free, left * 0.17, left)
        inner = inner - 2 * (inner * face).sum(1, keepdims=True) * face
    outer = FACES[meets(at + way * -1, way, False)[0]]
    tone = 0.85 * light + 0.20 * daylight(shown(outer)) + 0.22 * daylight(shown(mirrored)) + 0.02
    color, alpha = np.zeros((side * side, 3)), struck.astype(float)
    color[struck] = BLUES[(tone * len(BLUES)).clip(0, len(BLUES) - 1).astype(int)]
    return picture(color.reshape(side, side, 3), alpha.reshape(side, side)).resize((512, 512), Bitmap.Resampling.BICUBIC)


# The heart: two skins of vinyl welded at the rim with air between.

def cushion(side: int = 256) -> tuple[np.ndarray, np.ndarray]:
    """How high the skin of a heart stands, as a soap film over it would under a steady pressure, and the heart itself."""
    angles = np.linspace(0, tau, 400)
    across, up = 16 * np.sin(angles) ** 3, 13 * np.cos(angles) - 5 * np.cos(2 * angles) - 2 * np.cos(3 * angles) - np.cos(4 * angles)
    big = side * 4
    outline = list(zip(big / 2 + across * big / 38, big * 0.47 - up * big / 38))
    drawing = Bitmap.new("L", (big, big))
    ImageDraw.Draw(drawing).polygon(outline, fill=255)
    heart = np.asarray(drawing.resize((side, side), Bitmap.Resampling.BOX)) / 255
    ImageDraw.Draw(drawing).line(outline, fill=0, width=big // 26, joint="curve")          # the weld
    height = np.zeros((8, 8))
    # Settled coarsely first, and each finer film begins as the one before it.
    for cells in (32, 64, 128, 256):
        inside = np.asarray(drawing.resize((cells, cells), Bitmap.Resampling.BOX)) / 255
        height = np.asarray(Bitmap.fromarray(height.astype("f4")).resize((cells, cells), Bitmap.Resampling.BICUBIC)).astype(float)
        for _ in range(900):
            height[1:-1, 1:-1] = 0.25 * (height[:-2, 1:-1] + height[2:, 1:-1] + height[1:-1, :-2] + height[1:-1, 2:]) + 1 / cells ** 2
            height *= inside
    height = np.sqrt(height / height.max())
    for _ in range(6):
        height[1:-1, 1:-1] = 0.25 * (height[:-2, 1:-1] + height[2:, 1:-1] + height[1:-1, :-2] + height[1:-1, 2:])
    return height, heart


HEIGHT, HEART = (Bitmap.fromarray(each.astype("f4")) for each in cushion())
GLINTS = ((-0.18, 0.36, 0.40, 0.0), (-0.34, -0.36, 0.25, 0.35), (0.36, -0.40, 0.24, 0.65))


def heart(share: float, side: int = 512) -> Bitmap.Image:
    """Two beats, a strong one and a weak one, and glints that come and go on the skin."""
    beat = pulse(share, 0.12, 0.12) + 0.55 * pulse(share, 0.38, 0.12)
    size = 0.93 + 0.055 * beat
    room = side / size
    corner = (HEIGHT.width / side) * (side - room) / 2
    frame = (corner, corner, HEIGHT.width - corner, HEIGHT.width - corner)
    height, cover = (np.asarray(each.transform((side, side), Bitmap.Transform.EXTENT, frame, Bitmap.Resampling.BICUBIC))
                     for each in (HEIGHT, HEART))
    down, across = np.gradient(height * (0.40 + 0.06 * beat), 2 / side)
    long = np.sqrt(1 + across ** 2 + down ** 2)
    facing = np.stack([-across, -down, np.ones_like(across)], axis=-1) / long[..., None]
    lamp = np.array([-0.45, -0.62, 0.64])
    shade = (facing @ lamp).clip(-0.3, 1)
    # A window mirrored in the skin, where the mirrored way points at it.
    mirrored = 2 * facing[..., 2:] * facing - np.array([0, 0, 1.0])
    first, second = mirrored[..., 0] + 0.62, mirrored[..., 1] + 0.62
    window = smooth(np.maximum(abs(first), abs(second)), 0.26, 0.15)
    flat = ink("#f0488b")
    color = flat * (0.62 + 0.52 * shade)[..., None] + ink("#ff9ac0") * 0.22 * smooth(shade, 0.7, 1)[..., None]
    color = color + (ink("#fff2f7") - color) * 0.85 * (window * (height > 0.05))[..., None]
    bounce = smooth(facing @ np.array([0.62, 0.70, 0.35]), 0.80, 0.98)
    color = color + ink("#ff7fae") * 0.30 * bounce[..., None]

    x, y = grid(side)
    canvas = [color, smooth(cover, 0.35, 0.65)]
    for left, top, large, at in GLINTS:
        spark(canvas, x / size - left, y / size - top, large * (0.35 + 0.65 * pulse(share, at, 0.40)))
    return picture(*canvas)


# The dancer.

SKIN, SHADE, HAIR = "#c98a62", "#a96a47", "#231a17"
SHIRT, FOLD, JEANS, CREASE, SHOE = "#7a1f36", "#5a1226", "#33557f", "#24406a", "#f4f1ea"

# A pose is the middle of the hips, the lean of the back, the two feet, the two hands, and where the head looks.
POINTING = dict(hips=(-18, 0), lean=-0.10, feet=((-52, 0), (62, 0)), hands=((-64, -118), (112, -330)), look=0.35)
CROSSING = dict(hips=(14, 14), lean=0.09, feet=((-52, 0), (62, 0)), hands=((-70, -112), (-58, -92)), look=-0.45)


def other_way(pose: dict) -> dict:
    """A pose in a mirror."""
    def back(point):
        return -point[0], point[1]
    return dict(hips=back(pose["hips"]), lean=-pose["lean"], look=-pose["look"],
                feet=tuple(back(point) for point in reversed(pose["feet"])), hands=tuple(back(point) for point in reversed(pose["hands"])))


POSES = [POINTING, CROSSING, other_way(POINTING), other_way(CROSSING)]


def between(first, second, share: float):
    if isinstance(first, dict):
        return {name: between(first[name], second[name], share) for name in first}
    if isinstance(first, tuple):
        return tuple(between(one, two, share) for one, two in zip(first, second))
    return first + (second - first) * share


def bend(start, end, first: float, second: float, side: int):
    """Where the knee or the elbow is, of two bones of a length between two places."""
    across, down = end[0] - start[0], end[1] - start[1]
    far = min(hypot(across, down), (first + second) * 0.999)
    along = (first ** 2 - second ** 2 + far ** 2) / (2 * far)
    off = side * sqrt(max(0, first ** 2 - along ** 2))
    length = hypot(across, down)
    return (start[0] + (across * along - down * off) / length, start[1] + (down * along + across * off) / length)


def limb(pen: Graphics, *points):
    """A limb as one skin: a circle at every joint and what lies between two of them. A joint is ``(place, radius)``."""
    for (x, y), radius in points:
        pen.circle(x, y, radius)
    for ((x, y), one), ((u, v), two) in zip(points, points[1:]):
        length = hypot(u - x, v - y) or 1
        a, b = (v - y) / length, (x - u) / length
        pen.polygon([(x + a * one, y + b * one), (u + a * two, v + b * two), (u - a * two, v - b * two), (x - a * one, y - b * one)])


def dancer(share: float, side: int = 512) -> Image:
    """Four beats: an arm thrown up, brought down across the body, and the same with the other."""
    beats = share * len(POSES)
    index, part = int(beats) % 4, beats % 1
    part = min(1, part / 0.62)
    eased = part * part * (3 - 2 * part)
    pose = between(POSES[index], POSES[(index + 1) % 4], eased)
    dip = 9 * sin(pi * part) ** 2

    pen = Graphics(side, side)
    pen.no_stroke()
    pen.translate(side / 2, side * 0.955)
    hips = (pose["hips"][0], -218 + pose["hips"][1] + dip)
    lean = pose["lean"]
    chest = (hips[0] + 118 * sin(lean), hips[1] - 118 * cos(lean))
    neck = (chest[0] + 22 * sin(lean), chest[1] - 22)
    head = (neck[0] + 30 * sin(lean) + 5 * pose["look"], neck[1] - 36)

    for which, foot in enumerate(pose["feet"]):
        out = -1 if which == 0 else 1
        ankle = (foot[0], foot[1] - 20)
        hip = (hips[0] + out * 20, hips[1] + 6)
        knee = bend(hip, ankle, 102, 104, -out)
        pen.fill(SHOE)
        pen.path(curve([(ankle[0] - out * 13, -3), (ankle[0] - out * 13, -22), (ankle[0] + out * 6, -24), (ankle[0] + out * 28, -11),
                        (ankle[0] + out * 34, -3)], closed=True))
        pen.fill("#cfc9bd")
        pen.rect(ankle[0] - 15 + min(0, out * 20), -5, 50, 5, 2)
        pen.fill(JEANS if which == 0 else CREASE)
        limb(pen, (hip, 27), (knee, 19.5), (ankle, 16.5))
        pen.fill(CREASE if which == 0 else "#1b3357")
        limb(pen, ((hip[0] + 13, hip[1] + 14), 9), ((knee[0] + 11, knee[1]), 6), ((ankle[0] + 10, ankle[1] - 4), 5))

    shoulders = [(chest[0] - 40 * cos(lean), chest[1] + 8 - 40 * sin(lean)), (chest[0] + 40 * cos(lean), chest[1] + 8 + 40 * sin(lean))]
    hands = [(hand[0] + hips[0] * 0.5, hand[1] - 100 + dip) for hand in pose["hands"]]

    def arm(which: int):
        out = -1 if which == 0 else 1
        shoulder, hand = shoulders[which], hands[which]
        elbow = bend(shoulder, hand, 66, 64, out)
        far = hypot(hand[0] - elbow[0], hand[1] - elbow[1])
        wrist = (elbow[0] + (hand[0] - elbow[0]) * 64 / far, elbow[1] + (hand[1] - elbow[1]) * 64 / far)
        way = ((wrist[0] - elbow[0]) / 64, (wrist[1] - elbow[1]) / 64)
        pen.fill(SKIN if which == 0 else SHADE)
        limb(pen, (shoulder, 13), (elbow, 11.5), (wrist, 8))
        limb(pen, (wrist, 9), ((wrist[0] + way[0] * 12, wrist[1] + way[1] * 12), 9.5))
        limb(pen, ((wrist[0] + way[0] * 16, wrist[1] + way[1] * 16), 4.6), ((wrist[0] + way[0] * 32, wrist[1] + way[1] * 32), 3.4))
        sleeve = (shoulder[0] + (elbow[0] - shoulder[0]) * 0.62, shoulder[1] + (elbow[1] - shoulder[1]) * 0.62)
        pen.fill(SHIRT if which == 0 else FOLD)
        limb(pen, (shoulder, 19), (sleeve, 18))

    pen.fill(SHADE)
    limb(pen, (neck, 13), ((head[0], head[1] + 14), 12))
    crossing = [which for which in (0, 1) if (hands[which][0] - hips[0]) * (-1 if which == 0 else 1) < 0]
    for which in (0, 1):
        if which not in crossing:
            arm(which)
    body = curve([(shoulders[0][0] - 6, shoulders[0][1] - 12), (neck[0], neck[1] + 6), (shoulders[1][0] + 6, shoulders[1][1] - 12),
                  (chest[0] + 42, chest[1] + 58), (hips[0] + 45, hips[1] + 14), (hips[0], hips[1] + 20), (hips[0] - 45, hips[1] + 14),
                  (chest[0] - 42, chest[1] + 58)], closed=True)
    pen.fill(SHIRT)
    pen.path(body)
    with pen.layer(clip=body):
        pen.fill(FOLD)
        pen.path(curve([(chest[0] + 26, chest[1] - 20), (chest[0] + 22, chest[1] + 50), (hips[0] + 24, hips[1] + 24),
                        (hips[0] + 90, hips[1] + 30), (chest[0] + 90, chest[1] - 10)], closed=True))
        pen.no_fill()
        pen.stroke(FOLD)
        pen.stroke_width(4)
        pen.stroke_linecap("round")
        bow = hips[0] - chest[0]
        for step in (0.35, 0.62):
            pen.path(curve([(chest[0] - 34 + bow * step, chest[1] + 118 * step - 8), (chest[0] - 6 + bow * step, chest[1] + 118 * step + 4),
                            (chest[0] + 16 + bow * step, chest[1] + 118 * step)]))
        pen.no_stroke()
    for which in crossing:
        arm(which)

    look = pose["look"] * 12
    pen.fill(SKIN)
    pen.ellipse(head[0], head[1], 24, 29)
    pen.fill(HAIR)
    pen.path(curve([(head[0] - 27, head[1] + 2), (head[0] - 29, head[1] - 20), (head[0] - 12, head[1] - 38), (head[0] + 12, head[1] - 39),
                    (head[0] + 29, head[1] - 20), (head[0] + 27, head[1] + 2), (head[0] + 20, head[1] - 10), (head[0] + look, head[1] - 17),
                    (head[0] - 20, head[1] - 10)], closed=True))
    for eye in (-8, 9):
        pen.ellipse(head[0] + look + eye, head[1] - 1, 2.4, 3.2)
    pen.fill("#fff6ee")
    pen.path(Path.from_svg("M-9 0 Q0 11 9 0 Z").transformed((1, 0, 0, 1, head[0] + look, head[1] + 11)))
    return render_cpu(pen.finish(), side, side)
