"""The husk of a winter cherry: ten ribs from a sunk top to a drawn-out tip, a net between them, a skin over the net, and a berry within.

By the end of a winter the skin has gone and the net is left. Its shape is a profile turned about an axis, and the net is worked out once,
on the skin laid flat: a row for each place down, a column for each place round. The drawing in the shot, the shadow that the net throws and
the body in the last section are all read from it.
"""

from dataclasses import dataclass
from functools import cache

import numpy as np

from .form import FINE, LAMP, MOON, Cast, cells, laid, normals, read, smooth

ROUND, DOWN = 2800, 1300                        # places round and down that the net is worked out at
RIBS = 10
BERRY = 1.42, 0.30                              # how far down the axis its middle is, and its radius
# From the stalk down: how far out from the axis, and how far down it. The half of its width is 1.
PROFILE = np.array([(0.020, 0.16), (0.14, 0.09), (0.32, 0.02), (0.54, 0.03), (0.76, 0.15), (0.92, 0.38), (1.00, 0.68), (0.97, 0.99), (0.86, 1.29), (0.68, 1.57),
                    (0.46, 1.83), (0.26, 2.05), (0.12, 2.24), (0.05, 2.41), (0.018, 2.56)])
SKIN = np.array([0.80, 0.215, 0.022])           # what the skin lets through of red, green and blue
STRAW = np.array([0.62, 0.40, 0.17])            # what a dry vein gives back


@cache
def turned() -> np.ndarray:
    """The profile as a smooth line of many places, evenly spaced along itself: out from the axis, and down."""
    points = np.vstack([2 * PROFILE[0] - PROFILE[1], PROFILE, 2 * PROFILE[-1] - PROFILE[-2]])
    at = np.linspace(0, len(PROFILE) - 1.0001, 2000)
    piece, share = at.astype(int), (at % 1)[:, None]
    before, start, end, after = (points[piece + place] for place in range(4))
    line = 0.5 * (2 * start + (end - before) * share + (2 * before - 5 * start + 4 * end - after) * share ** 2 + (3 * start - before - 3 * end + after) * share ** 3)
    long = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    even = np.linspace(0, long[-1], 1400)
    return np.stack([np.interp(even, long, line[:, 0]), np.interp(even, long, line[:, 1])], -1)


@dataclass(frozen=True)
class Net:
    rib: np.ndarray                             # 0 to 1, how much of a rib is there
    vein: np.ndarray                            # and how much of any vein, ribs among them
    broad: np.ndarray                           # how far a place is from the nearest of the stronger veins, of half the width of the husk
    own: np.ndarray                             # a number that each cell has for itself


@cache
def net(seed: int = 4) -> Net:
    line = turned()
    long = np.hypot(*np.diff(line, axis=0).T).sum()
    down, about = np.meshgrid(np.linspace(0, 1, DOWN), np.arange(ROUND) / ROUND, indexing="ij")
    out = np.maximum(np.interp(down, np.linspace(0, 1, len(line)), line[:, 0]), 0.012)
    around = 2 * np.pi * out

    # Ten ribs, every other one the stronger, not quite straight.
    way = about * RIBS + 0.05 * np.sin(down * 11 + np.round(about * RIBS) * 2.4) * smooth(0.02, 0.2, down) * (1 - smooth(0.7, 0.95, down))
    to_rib = np.abs(way - np.round(way)) / RIBS * around
    strong = np.mod(np.round(way), 2) == 0
    rib = (np.where(strong, 0.0135, 0.0085) * (1.15 - 0.75 * down) + 0.0015)

    # From each rib veins leave to both sides and rise, and halfway they meet those of the next.
    side = np.mod(way, 1)
    from_rib = np.minimum(side, 1 - side) * 2
    branch = down * 13.5 + 0.55 * from_rib ** 1.3 + 0.37 * np.mod(np.round(way) * 0.618, 1) + 0.06 * np.sin(way * 9)
    steep = 13.5 / long
    to_branch = np.abs(branch - np.round(branch)) / np.hypot(steep, 0.55 * 2 * RIBS / np.maximum(around, 0.05))

    # The net itself: large cells and in them small ones, that grow long toward the tip.
    large, own = cells(about * RIBS * 5, down * 24 * (1 - 0.25 * down), seed, around=RIBS * 5)
    small, _ = cells(about * RIBS * 12, down * 62 * (1 - 0.25 * down), seed + 0.4, around=RIBS * 12)
    large_unit, small_unit = np.minimum(around / (RIBS * 5), long / 24), np.minimum(around / (RIBS * 12), long / 62)
    to_large, to_small = large * large_unit, small * small_unit

    def there(distance, half, soft=0.0026):
        return 1 - smooth(half - soft * 0.4, half + soft, distance)

    thin = 0.35 + 0.65 * smooth(0.0, 0.5, out)
    ribs = there(to_rib, rib * (0.5 + 0.5 * thin))
    veins = np.maximum.reduce([ribs, there(to_branch, 0.0046 * thin) * 0.96, there(to_large, 0.0030 * thin) * 0.86, there(to_small, 0.0009 * thin) * 0.62 * smooth(0.2, 0.7, out)])
    return Net(ribs, veins, np.minimum.reduce([to_rib - rib, to_branch - 0.0046, to_large - 0.0030]), own)


@dataclass(frozen=True)
class Husk:
    """Where a husk hangs. ``top`` is where its stalk joins it, and it is ``half`` wide to either side."""
    top: tuple[float, float, float]
    half: float
    tilt: float = 0                             # degrees, clockwise as it is seen
    toward: float = 9                           # how far its tip comes to the viewer
    turn: float = 0                             # about its own axis

    def axes(self) -> np.ndarray:
        """Its own right, down and toward the viewer, as rows in the space of the frame."""
        tilt, lean = np.radians(self.tilt), np.radians(self.toward)
        lean_by = np.array([[1, 0, 0], [0, np.cos(lean), np.sin(lean)], [0, -np.sin(lean), np.cos(lean)]])
        turn_by = np.array([[np.cos(tilt), np.sin(tilt), 0], [-np.sin(tilt), np.cos(tilt), 0], [0, 0, 1]])
        return lean_by @ turn_by

    def berry(self) -> np.ndarray:
        return np.asarray(self.top, float) + self.half * (BERRY[0] * self.axes()[1])

    def places(self, down, about) -> np.ndarray:
        """Places on it, by the share of the way down its side and the share of a turn round it."""
        line = turned()
        at = np.linspace(0, 1, len(line))
        out, low = np.interp(down, at, line[:, 0]), np.interp(down, at, line[:, 1])
        angle = 2 * np.pi * about
        # It stands out along its ribs, and most along the five that are strong.
        out = out * (1 + 0.050 * np.abs(np.cos(angle * RIBS / 4)) ** 1.5 - 0.022 * np.sin(angle * RIBS / 2) ** 2)
        turned_by = angle + np.radians(self.turn)
        flat = np.stack([out * np.sin(turned_by), low, out * np.cos(turned_by)], -1)
        return np.asarray(self.top, float) + self.half * flat @ self.axes()

    def half_of_it(self, far: bool, size, lit, skin) -> tuple[Cast, np.ndarray]:
        """One half of it in a frame, the far one seen from within or the near one from without: the whole skin with its veins, and beside it
        how much of each pixel is a gap. ``lit`` answers the light of the skin and of the veins, and ``skin`` where skin is left."""
        down, about = np.meshgrid(np.linspace(0.001, 0.999, int(self.half * FINE * 2.5 * 2.4)), np.linspace(0, 1, int(self.half * FINE * 2 * np.pi * 2.1), endpoint=False), indexing="ij")
        drawn = net()
        vein, own = read(drawn.vein, down, about, around=True), drawn.own[(down * (DOWN - 1)).astype(int), (about * ROUND).astype(int) % ROUND]
        smoothly = self.places(down, about)
        facing, area = normals(smoothly)
        outward = smoothly - (np.asarray(self.top, float) + self.half * np.clip((smoothly - np.asarray(self.top, float)) @ self.axes()[1] / self.half, 0.3, 2.3)[..., None] * self.axes()[1])
        facing = facing * np.sign(np.sum(facing * outward, axis=-1))[..., None]
        keep = facing[..., 2] < 0 if far else facing[..., 2] >= 0
        # A vein stands out from the skin, and so has a side to the light.
        across, along = np.gradient(vein, axis=1), np.gradient(vein, axis=0)
        round_it, down_it = np.gradient(smoothly, axis=1), np.gradient(smoothly, axis=0)
        round_it, down_it = (way / np.maximum(np.linalg.norm(way, axis=-1, keepdims=True), 1e-9) for way in (round_it, down_it))
        bent = facing - 0.9 * across[..., None] * round_it - 0.9 * along[..., None] * down_it
        bent /= np.linalg.norm(bent, axis=-1, keepdims=True)
        of_skin, of_vein = lit(smoothly, bent, facing)
        light = of_skin * (1 - vein[..., None]) + of_vein * vein[..., None]
        there = np.maximum(vein, skin(down, about, own))
        whole = laid(smoothly, area, light, np.repeat(there[..., None], 3, -1), size, keep=keep, over=1.10)
        return whole, 1 - whole.passed[..., 0] / np.maximum(whole.cover, 1e-4)

    def let_through(self, places: np.ndarray, blur: float = 1.0, skin=None) -> np.ndarray:
        """How much of the berry's light comes past the husk to each place, of red, green and blue: a shadow, or a coat of orange.

        The ribs are looked up along the way from the berry to the place. The berry has a size, so the farther a place is the softer
        they are, and the fainter, for behind a vein a part of the berry is seen past it.
        """
        way = (places - self.berry()) @ self.axes().T
        far = np.linalg.norm(way, axis=-1)
        line = turned()
        angles = np.arctan2(line[:, 0], BERRY[0] - line[:, 1])
        down = np.interp(np.arctan2(np.hypot(way[..., 0], way[..., 2]), -way[..., 1]), angles, np.linspace(0, 1, len(angles)))
        about = np.mod((np.arctan2(way[..., 0], way[..., 2]) - np.radians(self.turn)) / (2 * np.pi), 1)
        drawn = net()
        wide = np.interp(down, np.linspace(0, 1, len(line)), np.hypot(line[:, 0], line[:, 1] - BERRY[0])) * self.half
        soft = blur * 0.030 * np.clip(1 - wide / np.maximum(far, 1), 0.08, 1)
        shade = 1 - smooth(-soft * 0.4, soft, read(drawn.broad, down, about, around=True))
        faint = np.exp(-(np.maximum(far - 1.6 * self.half, 0) / (1.7 * self.half)) ** 2)
        passed = np.repeat((1 - 0.90 * faint * shade)[..., None], 3, -1)
        if skin is not None:
            own = drawn.own[(np.clip(down, 0, 1) * (DOWN - 1)).astype(int), (about * ROUND).astype(int) % ROUND]
            held = skin(down, about, own)[..., None]
            passed = passed * (1 - held + held * SKIN ** 0.8)
        return passed


def left_over(down, about, own) -> np.ndarray:
    """Where skin is still there at the end of a winter: about the shoulders and in a few cells below, torn along the veins."""
    patch = 0.5 + 0.28 * np.sin(about * 2 * np.pi * 2 + 1.1) + 0.22 * np.sin(about * 2 * np.pi * 5 + down * 9)
    return (own < np.clip(1.15 - down * 3.1 + 0.55 * (patch - 0.5), 0.045, 1)).astype(float)


def whole(down, about, own) -> np.ndarray:
    return np.ones_like(down)


def by_its_own_light(husk: Husk, strength: float, sky_strength: float = 0.0):
    """Lit by the berry within. A place on the far half shows the side that the light falls on. One on the near half shows its back."""
    berry = husk.berry()

    def lit(places, facing, whole):
        toward = berry - places
        far = np.linalg.norm(toward, axis=-1)
        slant = -np.sum(facing * toward, axis=-1) / far
        amount = strength * (husk.half / far)[..., None] ** 2 * LAMP
        within = (whole[..., 2] < 0)[..., None]
        straight = (0.20 + 0.80 * np.clip(slant, 0, 1))[..., None]
        skin = amount * straight * SKIN * np.where(within, 0.62, 0.80)
        # A vein near the edge is lit from the side, and only one that lies between the berry and the eye is dark.
        aside = np.clip(1 - np.abs(whole[..., 2]), 0, 1)[..., None]
        vein = amount * STRAW * np.where(within, 1.15 * straight, 0.022 + 0.44 * aside ** 1.8)
        return skin, vein + sky_strength * MOON * STRAW * np.clip(facing @ np.array([-0.3, -0.8, 0.5]), 0.1, 1)[..., None]
    return lit


def by_a_light(lamp, strength: float, sky_strength: float = 0.0, sky=MOON, sun=None, sun_strength: float = 0.0):
    """Lit from without by the lamp at a place, by the sky, or by a sun that shines one way."""
    orange = np.array([0.78, 0.17, 0.018])

    def lit(places, facing, whole):
        light = np.zeros_like(places)
        if lamp is not None:
            toward = np.asarray(lamp, float) - places
            far = np.linalg.norm(toward, axis=-1)
            slant = np.sum(facing * toward, axis=-1) / far
            light += strength * ((100 / far) ** 2 * (np.clip(slant, 0, 1) + 0.13 * np.clip(0.45 - slant, 0, 1)))[..., None] * LAMP
        if sun is not None:
            slant = facing @ (np.asarray(sun, float) / np.linalg.norm(sun))
            light += sun_strength * (np.clip(slant, 0, 1) + 0.16)[..., None] * np.array([1.0, 0.95, 0.86])
        light += sky_strength * np.clip(0.5 - 0.5 * facing[..., 1], 0.15, 1)[..., None] * sky
        return light * orange, light * (0.35 * orange + 0.75 * STRAW)
    return lit
