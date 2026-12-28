"""A leaf, from its midrib out: the veins that leave it, the tooth that each runs to, the net between them, and what the blade does with light.

The blade takes blue and red out of light and lets some green by. So with the lamp before it a leaf is a dull green, and with the lamp
behind it a bright yellow one, whose veins are dark because there is more to go through.
"""

from dataclasses import dataclass
from functools import cache

import numpy as np

from .form import FINE, LAMP, MOON, Cast, cells, laid, normals, read, smooth

ALONG, ACROSS = 1000, 760                       # samples of the blade that its veins are worked out at
THROUGH = np.array([0.36, 0.66, 0.035])         # the share of red, green and blue that a blade lets through
BACK = np.array([0.055, 0.135, 0.040])          # and the share it gives back
PAIRS = 8                                       # veins to either side
PAST = 1.12                                     # how far past its outline a blade is worked out, for the teeth to be cut from
BROAD = 0.33                                    # half of its width, of its length


def outline(along: np.ndarray) -> np.ndarray:
    """Half the width of the blade without its teeth: widest a third of the way, drawn out to the tip."""
    return BROAD * np.sin(np.pi * np.clip(along, 0, 1) ** 0.70) ** 0.92 * (1 - 0.30 * along ** 2)


@dataclass(frozen=True)
class Blade:
    """One leaf laid flat, as grids: a row for each place across, from a little past one margin to a little past the other, a column for each along."""
    inside: np.ndarray                          # 1 within the margin and 0 past it, which is where the teeth are cut
    vein: np.ndarray                            # 0 to 1, how much of a vein is there
    thick: np.ndarray                           # how many blades of leaf the light goes through
    raised: np.ndarray                          # how far the blade is pushed up between two veins, of its length


@cache
def blade(seed: int) -> Blade:
    chance = np.random.default_rng(seed)
    along, share = np.meshgrid(np.linspace(0, 1, ALONG), np.linspace(-1, 1, ACROSS))
    margin, order, between = np.zeros_like(along), np.zeros_like(along), np.zeros_like(along)
    # Where each vein leaves the midrib, closer together toward the tip, and by chance a little off.
    count = PAIRS + 3
    for side in (-1, 1):
        leaves = 1 - (1 - (np.arange(count) + 0.35 + 0.42 * (side > 0)) / (PAIRS + 1.4)).clip(0.001) ** 1.10
        leaves[1:PAIRS] += chance.uniform(-0.010, 0.010, PAIRS - 1)
        leaves = np.concatenate([[leaves[0] - 0.22, leaves[0] - 0.11], leaves, [1.12, 1.25]])
        fine = np.linspace(0, len(leaves) - 1, 1600)
        start = np.interp(fine, np.arange(len(leaves)), leaves)
        reach = 0.05 + 0.62 * outline(np.clip(start + 0.05, 0, 1))
        # The tooth: the margin goes out along its long side toward each vein's end, and back in at once.
        at_margin = start + reach
        phase = np.interp(np.linspace(0, 1, ALONG), at_margin, fine)
        tooth, small = np.mod(phase, 1), np.mod(phase * 2, 1)
        saw = 0.55 * tooth ** 1.4 * (1 - smooth(0.93, 1.0, tooth)) / 0.9 + 0.45 * small ** 1.4 * (1 - smooth(0.88, 1.0, small)) / 0.85
        edge = outline(np.linspace(0, 1, ALONG)) * (0.93 + 0.15 * saw * smooth(0.02, 0.2, np.linspace(0, 1, ALONG)))
        for row in np.nonzero(share[:, 0] * side > 0 if side > 0 else share[:, 0] <= 0)[0]:
            out = abs(share[row, 0]) * PAST
            # A vein bends to the tip as it goes out.
            order[row] = np.interp(along[row], start + reach * (0.62 * out + 0.38 * out ** 2.4), fine)
            margin[row] = edge
    away = np.abs(share) * outline(along) * PAST
    slope_along, slope_out = np.gradient(order, 1 / (ALONG - 1), axis=1), np.abs(np.gradient(order, 2 / (ACROSS - 1), axis=0)) / np.maximum(PAST * outline(along), 1e-3)
    steep = np.maximum(np.hypot(slope_along, slope_out), 1e-3)
    nearest = np.abs(order - np.round(order)) / steep
    between = np.sin(np.pi * np.mod(order, 1)) ** 0.8

    def line(distance, half, soft=0.0011):
        return 1 - smooth(half - soft * 0.5, half + soft, distance)

    midrib = line(away, 0.0075 * (1 - along) ** 0.75 + 0.0010)
    joined = 0.0032 * np.exp(-away / 0.010)
    second = line(nearest, 0.0031 * (1 - 0.72 * np.abs(share)) * (1 - 0.45 * along) + joined) * (np.round(order) >= 1) * (np.round(order) <= PAIRS + 3)
    # Between two of them, rungs and their crossings, and between those the finest net.
    wide, wall = 2.1, 0.0009
    third, _ = cells(order * wide + 0.12 * np.sin(away * 60), away / 0.040, seed)
    fourth, _ = cells(order * 6.3, away / 0.0125, seed + 0.5)
    toward_tip = 1 - 0.6 * smooth(0.6, 0.95, along)
    third, fourth = line(third / (wide * steep), 0.0009 * toward_tip, wall) * toward_tip, line(fourth / (6.3 * steep), 0.0004, wall) * toward_tip
    vein = np.maximum.reduce([midrib, 0.92 * second, 0.55 * third, 0.30 * fourth])
    # A fold down each vein, and the pillow of the blade between them, flatter where the net holds it.
    raised = 0.0040 * between * smooth(0, 0.05, away) * (1 - 0.6 * along) - 0.0005 * third - 0.002 * second
    thick = 1.0 + 3.4 * midrib + 1.9 * second * (1 - 0.4 * np.abs(share)) + 0.50 * third + 0.22 * fourth + 0.30 * (1 - between)
    # The rim is a thin, dry line.
    thick = thick + 0.5 * line(margin - away, 0.0014)
    return Blade(smooth(-0.0011, 0.0011, margin - away), vein, thick, raised)


@dataclass(frozen=True)
class Leaf:
    """Where a leaf is and how it is held. Its stalk joins it at ``base``, and it goes the way of ``heading``, in degrees clockwise from the right."""
    base: tuple[float, float, float]            # x, y down, and z toward the viewer
    heading: float
    length: float
    pitch: float = 0                            # how far its tip leans to the viewer
    roll: float = 0                             # how far it is turned about its midrib
    droop: float = 25                           # how far the midrib bends down along the page, from base to tip
    curl: float = 20                            # and away from the viewer
    fold: float = 14                            # how far each half is lifted about the midrib
    wave: float = 0.02                          # how far the margin goes up and down, of its length
    seed: int = 1

    def places(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Its places in space, a grid fine enough for the frame, and the two shares by which its blade is read."""
        drawn = blade(self.seed)
        along = np.linspace(0.0005, 0.9995, max(60, int(self.length * FINE * 1.9)))
        across = np.linspace(-1, 1, max(40, int(self.length * FINE * 2 * BROAD * 2.1)))
        turned = np.radians(self.heading + self.droop * (along - 0.3))
        leaned = np.radians(self.pitch - self.curl * (along - 0.2))
        forward = np.stack([np.cos(turned) * np.cos(leaned), np.sin(turned) * np.cos(leaned), np.sin(leaned)], -1)
        middle = np.asarray(self.base, float) + np.cumsum(forward, axis=0) * self.length / len(along)
        flat = np.stack([-np.sin(turned), np.cos(turned), np.zeros_like(turned)], -1)
        up = np.cross(forward, flat)
        roll = np.radians(self.roll)
        side, up = flat * np.cos(roll) + up * np.sin(roll), up * np.cos(roll) - flat * np.sin(roll)
        share_along, share_across = np.meshgrid(along, (across + 1) / 2)
        out = across[:, None] * PAST * outline(share_along)
        fold = np.radians(self.fold)
        lifted = (np.abs(out) * np.sin(fold) + read(drawn.raised, share_across, share_along)
                  + self.wave * np.sin(share_along * 17 + self.seed * 2 + 1.7 * np.sign(across)[:, None]) * np.abs(across)[:, None] ** 2.5)
        places = middle[None] + self.length * (side[None] * (out * np.cos(fold))[..., None] + up[None] * lifted[..., None])
        return places, share_across, share_along

    def cast(self, size, lamp=None, strength: float = 1.0, shadows=None, before=None, sky=MOON, sky_from=(-0.35, -0.75, 0.55), sky_strength: float = 0.0) -> Cast:
        """The leaf in a frame, lit by the lamp at a place and by the sky. ``shadows`` answers what of the lamp's light is let through on its way
        to each place, and ``before`` how much of it another leaf in between leaves."""
        places, share_across, share_along = self.places()
        drawn = blade(self.seed)
        facing, area = normals(places)
        thick, vein = read(drawn.thick, share_across, share_along)[..., None], read(drawn.vein, share_across, share_along)[..., None]
        let_through = np.power(THROUGH, thick)
        given_back = BACK * (1 + 1.5 * vein) + np.array([0.02, 0.022, 0.012]) * vein
        seen = np.sign(facing[..., 2] + 1e-9)
        light, passed = np.zeros_like(places), np.ones_like(places)

        def lit(toward, color, amount, shine):
            """Light from one way: what is on the side that is seen comes back, and what is on the other comes through."""
            slant = np.sum(facing * toward, axis=-1) * seen
            back, front = np.clip(-slant, 0, 1)[..., None], np.clip(slant, 0, 1)[..., None]
            halfway = toward + np.array([0, 0, 1.0])
            halfway = halfway / np.maximum(np.linalg.norm(halfway, axis=-1, keepdims=True), 1e-6)
            gloss = np.clip(np.sum(facing * halfway, axis=-1) * seen, 0, 1)[..., None] ** 26 * (slant[..., None] > 0) * shine
            return color * amount[..., None] * (let_through * (0.30 + 0.70 * back) * smooth(-0.12, 0.12, -slant)[..., None] + given_back * front + gloss)

        if lamp is not None:
            toward = np.asarray(lamp, float) - places
            far = np.linalg.norm(toward, axis=-1)
            amount = strength * (100 / np.maximum(far, 30)) ** 2
            if before is not None:
                amount = amount[..., None] * before(places)
                light += lit(toward / far[..., None], LAMP, np.ones_like(far), 0.045) * amount
            else:
                light += lit(toward / far[..., None], LAMP, amount, 0.045)
            if shadows is not None:
                passed = shadows(places)
        if sky_strength:
            toward = np.broadcast_to(np.asarray(sky_from, float) / np.linalg.norm(sky_from), places.shape)
            light += lit(toward, sky, np.full(places.shape[:2], sky_strength), 0.0)
        return laid(places, area * read(drawn.inside, share_across, share_along), light, passed, size)
