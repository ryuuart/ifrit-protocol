"""The land in blocks with its trees and grass, the chunks of it that can be seen, and the smooth land beyond."""

from math import atan2, ceil, cos, floor, hypot, radians, sin, tau

import numpy as np

from sigil import io
from sigil.world import Mesh, cuboid, instances, material, model

from .amounts import chance, colour, light_of, shown_as, waves
from .blocks import HAZE, built
from .country import CHUNK, GROUND

LAND = (-128, 128), (-224, 96)  # the blocks there can be, west to east and north to south
FOOT, TOP = -6, 100
EYE, TOWARD, HERO, TROLL = (47.5, 8.7, 2.0), (31.0, 1.9, -33.0), (41.5, -13.0), (37.4, -17.8)
SUN = (-0.62, -0.50, -0.60)


class Land:
    """All blocks there can be round the hero, with the trees that stand on them."""

    def __init__(self, country):
        (self.west, east), (self.north, south) = LAND
        x, z = np.meshgrid(np.arange(self.west, east) + 0.5, np.arange(self.north, south) + 0.5, indexing="ij")
        height, away, level = country.ground(x, z)
        self.height, self.water = np.round(height).astype(int), np.round(level).astype(int)
        slope = np.hypot(*np.gradient(height))
        layer = np.arange(FOOT, TOP)[None, :, None]
        self.solid = layer < self.height[:, None]
        self.wet = ~self.solid & (layer < self.water[:, None])
        self.color = np.repeat(country.tint(x, z, height, away, slope)[:, None], TOP - FOOT, 1).astype(np.float32)
        # Foam where the water comes down a step, and here and there along the banks.
        falls = self.water != np.roll(self.water, 2, 1)
        self.color[self.wet] = GROUND["water"]
        self.color[self.wet & (falls & (chance(*np.indices(falls.shape), 4) < 0.8))[:, None]] = GROUND["foam"]
        self.color *= (0.9 + 0.2 * chance(*np.indices(self.solid.shape)))[..., None]
        luck = np.random.default_rng(4)
        for across, down in np.ndindex((east - self.west) // 5, (south - self.north) // 5):
            column, row = 5 * across + int(luck.integers(4)), 5 * down + int(luck.integers(4))
            place = x[column, row], z[column, row]
            wooded = luck.random() < 1.7 * waves(*place, 45, 31) - 0.62
            if wooded and away[column, row] > 17 and slope[column, row] < 1.6 and self.clear(*place):
                self.plant(column, row, waves(*place, 60, 21) > 0.5, luck)

    @staticmethod
    def clear(x, z):
        """Whether a tree there would leave the view of the fight free."""
        ahead = (x - EYE[0]) * sin(HEADING) - (z - EYE[2]) * cos(HEADING)
        aside = (x - EYE[0]) * cos(HEADING) + (z - EYE[2]) * sin(HEADING)
        return not (-8 < ahead < 30 and abs(aside) < 8 + 0.62 * max(ahead, 0) or 30 <= ahead < 46 and abs(aside) < 26)

    def disc(self, column, layer, row, radius, color, luck):
        """A round of blocks one block thick, its edge ragged."""
        reach = ceil(radius)
        across, down = np.mgrid[-reach:reach + 1, -reach:reach + 1]
        inside = np.hypot(across, down) + 0.6 * luck.random(across.shape) < radius
        columns, rows = across[inside] + column, down[inside] + row
        there = (columns >= 0) & (rows >= 0) & (columns < self.solid.shape[0]) & (rows < self.solid.shape[2])
        columns, rows = columns[there], rows[there]
        self.solid[columns, layer - FOOT, rows] = True
        self.color[columns, layer - FOOT, rows] = color * luck.uniform(0.9, 1.1, (len(rows), 1))

    def plant(self, column, row, fir, luck):
        """A fir is skirts of twigs that shorten to the top, any other tree clumps of leaves at the ends of its boughs."""
        foot, tall = self.height[column, row], int(luck.integers(9, 16) if fir else luck.integers(5, 9))
        for layer in range(tall - fir):
            self.disc(column, foot + layer, row, 1.5 if not fir and tall > 6 and layer < 2 else 1.0, GROUND["bark"], luck)
        if fir:
            twigs = GROUND["fir"] * luck.uniform(0.8, 1.2)
            for layer in range(2, tall):
                left = 1 - (layer - 2) / (tall - 2)
                self.disc(column, foot + layer, row, max(1, 0.27 * left * tall + (1.5 if layer % 2 else 0.5)), twigs, luck)
        else:
            leaves = GROUND["amber" if luck.random() < 0.14 else "leaf"] * luck.uniform(0.8, 1.2)
            for _ in range(luck.integers(3, 6)):
                turn, reach, size = luck.uniform(0, tau), luck.uniform(0.5, 3), luck.uniform(2.6, 4.2)
                layer = foot + tall - 1 + int(luck.integers(-1, 3))
                for up, share in enumerate((0.75, 1, 0.9, 0.55)):
                    self.disc(column + round(reach * cos(turn)), layer + up, row + round(reach * sin(turn)), share * size, leaves * (0.92 + 0.06 * up), luck)


HEADING = atan2(TOWARD[0] - EYE[0], EYE[2] - TOWARD[2])
SWAY, HALF = radians(3.5), radians(36)


def air(x, y, z):
    """How much of what is seen at a place is haze and no longer the place: more with the distance, less higher up.

    It is reckoned once, from ``EYE``, since the eye goes round the hero by a few steps only.
    """
    away = np.hypot(x - EYE[0], z - EYE[2])
    return 0.93 * (1 - np.exp(-np.maximum(away - 34, 0) / 430 * np.exp(-np.maximum(y, 0) / 260)))


def chunks(land):
    """The chunks that can be seen, nearest first, each as its bodies with their two textures and how far it is, and what they come to."""
    made, seen, faces, rectangles = [], [], 0, 0
    for x, z in np.ndindex(land.solid.shape[0] // CHUNK, land.solid.shape[2] // CHUNK):
        west, north = land.west + CHUNK * x, land.north + CHUNK * z
        east, south = west + CHUNK / 2 - EYE[0], EYE[2] - north - CHUNK / 2
        if abs(atan2(east + 24 * sin(HEADING), south + 24 * cos(HEADING)) - HEADING) < HALF:
            seen.append((hypot(east, south), x, z))
    filled = np.pad(land.solid, 1)
    either = np.pad(land.solid | land.wet, 1)
    for away, x, z in sorted(seen):
        inner = np.s_[CHUNK * x:CHUNK * (x + 1), :, CHUNK * z:CHUNK * (z + 1)]
        outer = np.s_[CHUNK * x:CHUNK * (x + 1) + 2, :, CHUNK * z:CHUNK * (z + 1) + 2]
        corner, texels = (land.west + CHUNK * x, FOOT, land.north + CHUNK * z), 8 if away < 45 else 4 if away < 100 else 2
        bodies = []
        for cells, hiding, shine in (land.solid, filled, 1), (land.wet, either, 0.25):
            if cells[inner].any():
                body, textures, bare, joined = built(cells[inner], hiding[outer], land.color[inner], texels, corner, air=air, shine=shine)
                bodies.append((body, textures))
                faces, rectangles = faces + bare, rectangles + joined
        made.append((bodies, away))
    return made, faces, rectangles


def far_land(country, land):
    """All the land there is to see as one smooth sheet, a point where a line of sight and a ring round the eye cross.

    It is lower than the blocks where there are any, and stands in for each chunk until that has come.
    """
    away, turn = np.geomspace(2600, 14, 300), np.linspace(-HALF, HALF, 420) + HEADING
    x, z = EYE[0] + np.outer(away, np.sin(turn)), EYE[2] - np.outer(away, np.cos(turn))
    height, river, level = country.ground(x, z)
    places = np.stack([x, np.maximum(height, level), z], -1)
    facing = np.cross(*np.gradient(places, axis=(0, 1))[::-1])
    facing /= np.linalg.norm(facing, axis=-1, keepdims=True)
    facing *= np.sign(facing[..., 1:2])
    color = light_of(country.tint(x, z, height, river, np.hypot(facing[..., 0], facing[..., 2]) / facing[..., 1]))
    color *= 0.8 + 0.4 * waves(x, z, 6, 9)[..., None]
    color[height < level] = light_of(colour("#86a5bd"))
    sun = np.clip(facing @ -np.array(SUN) / np.linalg.norm(SUN), 0, 1)[..., None]
    lit = color * (sun * SUNLIGHT + SKYLIGHT * (0.5 + 0.5 * facing[..., 1:2]))
    haze = air(*np.moveaxis(places, 2, 0))[..., None]
    (west, east), (north, south) = LAND
    places[(x > west) & (x < east) & (z > north) & (z < south), 1] -= 3.0
    return model(Mesh.grid(places[::3, ::3].tolist()), cast_shadow=False,
                 material=material(unlit=True, double_sided=True, color_texture=io.image(shown_as(lit * (1 - haze) + light_of(colour(HAZE)) * haze))))


SUNLIGHT, SKYLIGHT = np.array([1.75, 1.32, 0.86]), np.array([0.22, 0.34, 0.52])


def meadow(land):
    """Grass and flowers near the hero, each blade a stick of voxels an eleventh of a block wide."""
    luck = np.random.default_rng(12)
    places, sizes, colors = [], [], []
    for _ in range(900):
        x, z = EYE[0] + luck.uniform(-26, 20), EYE[2] - luck.uniform(6, 46)
        column, row = floor(x) - land.west, floor(z) - land.north
        height, color = land.height[column, row], land.color[column, land.height[column, row] - 1 - FOOT, row]
        if height <= land.water[column, row] + 1 or color[0] > color[1] or land.solid[column, height - FOOT, row] or waves(x, z, 7, 40) < 0.45:
            continue
        flower = colour(luck.choice(["#f2e9d0", "#e79ab8", "#f0c94a"])) if luck.random() < 0.3 else None
        for _ in range(5 if flower is None else 2):
            tall = luck.integers(3, 8) / 11
            at = np.array([x, height, z]) + (*np.round(luck.uniform(-4, 4, 2)) / 11, 0)
            at = at[0], height + tall / 2, at[2] + round(luck.uniform(-4, 4)) / 11
            places.append(at), sizes.append((1 / 11, tall, 1 / 11)), colors.append(color * luck.uniform(0.9, 1.5))
            if flower is not None:
                places.append((at[0], height + tall + 1 / 11, at[2])), sizes.append((2 / 11, 2 / 11, 2 / 11)), colors.append(flower)
    return instances(cuboid(1, 1, 1, material=material(roughness=1, specular=0)), np.array(places), scale=np.array(sizes),
                     color=np.clip(colors, 0, 1), cast_shadow=False)
