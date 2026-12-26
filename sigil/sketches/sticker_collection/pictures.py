"""Five of the six moving pictures, as arrays of red, green, blue and alpha.

Each stands for a file that somebody would have downloaded, and each has another sort of edge. The star has a pixel or
has none, the square is even film with half the light through all of it, the sparkles taper to nothing, the diamond is a
cut stone whose planes meet in straight lines, and the heart is a cushion of vinyl welded at its rim. All come round:
the last frame leads to the first.
"""

from math import cos, pi, radians, sin, tau

import numpy as np
from PIL import Image as Bitmap
from PIL import ImageDraw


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


def pulse(share: float, at: float, width: float) -> float:
    """1 at one moment of the loop, falling to 0 on both sides of it."""
    off = abs((share - at + 0.5) % 1 - 0.5)
    return 0.5 + 0.5 * cos(pi * min(1, off / width))


def star(share: float, side: int = 176) -> Bitmap.Image:
    """One flat yellow, rocked on its middle and brighter once in the loop. A pixel is in the star or it is not."""
    x, y = turned(*grid(side), radians(9) + radians(7) * sin(tau * share))
    # A fifth of it, folded in two: the line from a tip at 0.97 to the notch beside it, a tenth of a turn on.
    aside = tau / 10 - abs(np.arctan2(x, -y) % (tau / 5) - tau / 10)
    away = np.hypot(x, y)
    along, off = away * np.cos(aside) - 0.97, away * np.sin(aside)
    way = 0.47 * cos(pi / 5) - 0.97, 0.47 * sin(pi / 5)
    inside = way[1] * along < way[0] * off
    tone = ink("#ffeda8") + (ink("#fff6cf") - ink("#ffeda8")) * pulse(share, 0.0, 0.3)
    return picture(np.broadcast_to(tone, (side, side, 3)), inside.astype(float))


def film(share: float, side: int = 240) -> Bitmap.Image:
    """Grey film, even all over. Its density goes up and down about 0.3, at which half of the light comes through."""
    x, y = grid(side)
    density = 0.30 + 0.12 * cos(tau * share)
    square = (np.maximum(abs(x), abs(y)) < 1).astype(float)
    return picture(np.zeros((side, side, 3)), square * (1 - 10 ** -density))


# The sparkles, which the heart wears too.

def spark(canvas: list[np.ndarray], x, y, size: float, tilt: float = 0.0, narrow: float = 0.66):
    """Lays a star of four points on a picture, its planes in three yellows by how they face a lamp at the upper left."""
    if size <= 0.004:
        return
    x, y = turned(x, y, tilt)
    pixel = 2 / len(x)
    # Four arms, each as round at its tip as a pen is, that widen toward the middle, where their sides are bowed in.
    def arm(along, aside, long):
        rest = (1 - abs(along) / long).clip(0, 1)
        return np.hypot(aside, (abs(along) - long).clip(0)) - size * (0.036 + 0.16 * rest ** 1.5 + 0.22 * rest ** 6)

    cover = (0.5 - np.minimum(arm(y, x, 0.96 * size), arm(x, y, 0.96 * size * narrow)) / pixel).clip(0, 1)
    upright = abs(y) > abs(x) / narrow
    light, dark = np.where(upright, x < 0, y < 0), (x > 0) & (y > 0)
    tone = np.where(dark[..., None], ink("#f3a900"), np.where(light[..., None], ink("#ffe95c"), ink("#ffd52b")))
    color, alpha = canvas
    canvas[0], canvas[1] = color + (tone - color) * cover[..., None], np.maximum(alpha, cover)


# Each by its middle, how high it stands at its largest, when in the loop that is, and the share it never falls below.
SPARKLES = ((-0.36, -0.08, 0.66, 0.0, 0.86), (0.50, -0.24, 0.32, 0.40, 0.40), (0.10, 0.62, 0.22, 0.70, 0.0))


def sparkles(share: float, side: int = 512) -> Bitmap.Image:
    x, y = grid(side)
    canvas = [np.broadcast_to(ink("#ffd52b"), (side, side, 3)), np.zeros((side, side))]
    for left, top, size, at, least in SPARKLES:
        large = size * (least + (1 - least) * pulse(share, at, 0.42))
        spark(canvas, x - left, y - top, large, 0.10 * sin(tau * (share - at)))
    return picture(*canvas)


# The diamond: a deep stone of 25 planes, and what light does in it.

# How many sides it has, how wide its flat top is and how high that lies, and how deep it ends.
SIDES, TABLE, CROWN, POINT = 8, 0.62, 0.42, -1.30
BLUES = np.array([ink(tone) for tone in ("#0b86d8", "#2a8fe8", "#5fb3f2", "#7fd1f7", "#a5e2f5", "#b8e8fb", "#dff3fd")])
REFRACTION = 2.42


def stone() -> tuple[np.ndarray, np.ndarray]:
    """The planes of the stone, as the way each faces and how far it is from the middle. Its waist is 1 round.

    Round the table goes a band of triangles that stand on their foot and on their tip by turns, and from the waist
    long triangles go down to the point."""
    def ring(radius: float, height: float, start: float) -> list[np.ndarray]:
        angles = [(start + index) * tau / SIDES for index in range(SIDES + 1)]
        return [np.array([radius * cos(angle), radius * sin(angle), height]) for angle in angles]

    waist, table, point = ring(1, 0, 0), ring(TABLE, CROWN, 0.5), np.array([0, 0, POINT])
    corners = [(table[0], table[1], table[2])]
    for index in range(SIDES):
        corners += [(waist[index], waist[index + 1], table[index]), (table[index], waist[index + 1], table[index + 1]),
                    (waist[index + 1], waist[index], point)]
    faces = np.array([np.cross(second - first, third - first) for first, second, third in corners])
    faces /= np.linalg.norm(faces, axis=1, keepdims=True)
    return faces, np.array([face @ first for face, (first, _, _) in zip(faces, corners)])


FACES, AWAY = stone()


class View:
    """The stone as it stands at a share of its loop: leaning, tipped toward the eye, and turned by a part of one side."""

    LEAN, TIP = radians(-9), radians(30)

    def __init__(self, share: float):
        turn = (share + 0.2) * tau / SIDES
        # The rows are the picture's right, up and toward the eye, in the stone's own frame, whose third axis is its height.
        right, back = np.array([-sin(turn), cos(turn), 0]), np.array([cos(turn), sin(turn), 0])
        high = np.array([0, 0, 1.0])
        up, near = high * cos(self.TIP) - back * sin(self.TIP), high * sin(self.TIP) + back * cos(self.TIP)
        self.axes = np.array([right, up, near])

    def struck(self, side: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Where the ray of each pixel meets the stone, on which plane, and whether it does."""
        x, y = turned(*grid(side), -self.LEAN)
        starts = np.stack([x.ravel() * 1.10, -y.ravel() * 1.10 - 0.36, np.full(side * side, 3.0)], axis=1) @ self.axes
        facing = FACES @ -self.axes[2]
        with np.errstate(divide="ignore", invalid="ignore"):
            far = (AWAY - starts @ FACES.T) / facing
        enters, ends = np.where(facing < -1e-6, far, -np.inf), np.where(facing > 1e-6, far, np.inf)
        plane = enters.argmax(axis=1)
        return starts - enters.max(axis=1, keepdims=True) * self.axes[2], plane, enters.max(axis=1) < ends.min(axis=1)

    def daylight(self, way: np.ndarray) -> np.ndarray:
        """How bright the room is each way: a window up on the left, a lesser one on the right, and it is dark below."""
        across = way @ self.axes.T
        window = smooth(across @ np.array([-0.45, 0.55, 0.70]), 0.55, 0.85)
        second = smooth(across @ np.array([0.80, 0.35, 0.49]), 0.75, 0.92)
        return (0.34 + 0.26 * across[:, 1] + 0.62 * window + 0.5 * second).clip(0, 1)


def bent(way: np.ndarray, face: np.ndarray, ratio: float) -> np.ndarray:
    """Snell's law. ``face`` looks against the light. NaN where all of it is thrown back."""
    toward = -(way * face).sum(1, keepdims=True)
    with np.errstate(invalid="ignore"):
        return ratio * way + (ratio * toward - np.sqrt(1 - ratio ** 2 * (1 - toward ** 2))) * face


def mirrored(way: np.ndarray, face: np.ndarray) -> np.ndarray:
    return way - 2 * (way * face).sum(1, keepdims=True) * face


def light_of(view: View, place: np.ndarray, plane: np.ndarray) -> np.ndarray:
    """How much light comes to the eye from places of the stone: off its skin, and out of it after up to five mirrorings."""
    way, face = np.broadcast_to(-view.axes[2], place.shape), FACES[plane]
    light, left = 0.30 * view.daylight(mirrored(way, face)), np.full(len(place), 0.85)
    inner = bent(way, face, 1 / REFRACTION)
    for _ in range(5):
        facing = inner @ FACES.T
        with np.errstate(divide="ignore", invalid="ignore"):
            far = np.where(facing > 1e-6, (AWAY - place @ FACES.T) / facing, np.inf)
        face = FACES[far.argmin(axis=1)]
        place = place + inner * far.min(axis=1, keepdims=True)
        out = bent(inner, -face, REFRACTION)
        free = ~np.isnan(out[:, 0])
        light += np.where(free, left * 0.83 * view.daylight(np.nan_to_num(out)), 0)
        left = np.where(free, left * 0.17, left)
        inner = mirrored(inner, face)
    return light


def diamond(share: float) -> Bitmap.Image:
    """A turn by one of its sides, which brings the stone back to how it was. A plane is flat in the mean of its light."""
    view = View(share)
    place, plane, struck = view.struck(160)
    light = light_of(view, place[struck], plane[struck])
    many = np.bincount(plane[struck], minlength=len(FACES))
    mean = np.bincount(plane[struck], light, minlength=len(FACES)) / many.clip(1)
    # From the plane with the least light to the one with the most, they go once through the blues.
    seen = np.flatnonzero(many)
    place_in = np.interp(mean, np.sort(mean[seen]), np.linspace(0, len(BLUES) - 1, len(seen)))
    tone = np.stack([np.interp(place_in, np.arange(len(BLUES)), BLUES[:, channel]) for channel in range(3)], axis=1)

    side = 1024                                     # twice as fine as the file, for the edges
    _, plane, struck = view.struck(side)
    large = picture(tone[plane].reshape(side, side, 3), struck.reshape(side, side).astype(float))
    return large.resize((512, 512), Bitmap.Resampling.BOX)


# The heart: two skins of vinyl welded at the rim with air between.

def beside(height: np.ndarray) -> np.ndarray:
    """The mean of the four places round each one that is not at the edge."""
    return 0.25 * (height[:-2, 1:-1] + height[2:, 1:-1] + height[1:-1, :-2] + height[1:-1, 2:])


def cushion(side: int = 256) -> tuple[np.ndarray, np.ndarray]:
    """How high the skin of a heart stands, as a soap film over it would under a steady pressure, and the heart itself."""
    angles = np.linspace(0, tau, 400)
    across = 16 * np.sin(angles) ** 3
    up = 13 * np.cos(angles) - 5 * np.cos(2 * angles) - 2 * np.cos(3 * angles) - np.cos(4 * angles)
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
        finer = Bitmap.fromarray(height.astype("f4")).resize((cells, cells), Bitmap.Resampling.BICUBIC)
        height = np.asarray(finer).astype(float)
        for _ in range(900):
            height[1:-1, 1:-1] = beside(height) + 1 / cells ** 2
            height *= inside
    height = np.sqrt(height / height.max())
    for _ in range(6):
        height[1:-1, 1:-1] = beside(height)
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
    height, cover = (
        np.asarray(each.transform((side, side), Bitmap.Transform.EXTENT, frame, Bitmap.Resampling.BICUBIC))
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
    color = flat * (0.62 + 0.52 * shade)[..., None]
    color = color + ink("#ff9ac0") * 0.22 * smooth(shade, 0.7, 1)[..., None]
    color = color + (ink("#fff2f7") - color) * 0.85 * (window * (height > 0.05))[..., None]
    bounce = smooth(facing @ np.array([0.62, 0.70, 0.35]), 0.80, 0.98)
    color = color + ink("#ff7fae") * 0.30 * bounce[..., None]

    x, y = grid(side)
    canvas = [color, smooth(cover, 0.35, 0.65)]
    for left, top, large, at in GLINTS:
        spark(canvas, x / size - left, y / size - top, large * (0.35 + 0.65 * pulse(share, at, 0.40)))
    return picture(*canvas)
