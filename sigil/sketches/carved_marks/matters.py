"""What is left to be lit. A matter is a call that is given what a work left and answers a surface: a number or a colour for each place.

Nothing in one is painted on for looks. What a matter shows at a place comes of how high it is there, how far from the edge, and how
much of the sky it has over it. Something laid in is given the surface and answers another.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace

import numpy as np

from sigil.color import rgba
from sigil.io import image
from sigil.world import Material, material

from .field import Field, levelled, noise, turned_map, ways
from .works import smooth

__all__ = ["Cut", "Laid", "Matter", "Surface", "bare", "brass", "bronze", "celadon", "clay", "dipped", "dust", "enamel", "encoded", "gilt", "gold", "hopton", "limestone", "linear", "linear_light",
           "marble", "minium", "oak", "pickled", "silver", "slate", "steel"]


@dataclass(frozen=True, eq=False)
class Cut:
    """What a work left: a field, how high the matter is there, and what share of the sky each place has over it."""

    at: Field
    heights: np.ndarray
    open: np.ndarray


@dataclass(frozen=True, eq=False)
class Surface:
    """What a matter shows, place by place: its colour as light, how rough and how much of a metal it is, and what lies over it."""

    color: np.ndarray
    rough: np.ndarray | float
    metal: np.ndarray | float = 0.0
    grain: np.ndarray | float = 0.0             # heights too fine for a body, which only turn the light
    coat: np.ndarray | float = 0.0
    level: np.ndarray | None = None             # the top of what is over it, where that is not the top of the matter
    floor: float = 0.0                          # how much of which way the matter faces is seen through what is over it
    specular: float = 0.5

    def material(self, cut: Cut) -> Material:
        density = cut.at.density

        def map_of(amount, word):
            if isinstance(amount, (int, float)):
                return {word: float(amount)}
            return {f"{word}_texture": image(np.rint(np.clip(amount, 0, 1) * 255).astype(np.uint8))}

        coat = map_of(self.coat, "clearcoat") if not isinstance(self.coat, (int, float)) or self.coat else {}
        top = cut.heights if self.level is None else self.level
        if coat:
            coat |= {"clearcoat_roughness": 0.04, "clearcoat_normal_texture": turned_map(ways(top, density)[0])}
        facing, kept = ways(top + self.floor * (cut.heights - top) + self.grain, density)
        color, rough = self.color * kept[..., None], np.sqrt(self.rough ** 2 + 0.5 * (1 - kept))       # two ways at once is a rough place
        return material(color_texture=image(np.rint(encoded(color) * 255).astype(np.uint8)), normal_texture=turned_map(facing), specular=self.specular,
                        **map_of(rough, "roughness"), **map_of(self.metal, "metallic"), **coat)


Matter = Callable[[Cut], Surface]
Laid = Callable[[Cut, Surface], Surface]


def linear(color) -> np.ndarray:
    """A colour as light, from 0 to 1."""
    return linear_light(np.array(rgba(color)[:3]))


def linear_light(shown: np.ndarray) -> np.ndarray:
    return np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4)


def encoded(light: np.ndarray) -> np.ndarray:
    light = np.clip(light, 0, 1)
    return np.where(light <= 0.0031308, 12.92 * light, 1.055 * np.maximum(light, 1e-9) ** (1 / 2.4) - 0.055)


def mixed(dark, light, share: np.ndarray) -> np.ndarray:
    """One colour or amount where a share is 0 and another where it is 1."""
    if any(np.ndim(each) in (1, 3) for each in (dark, light)):
        share = share[..., None]
    return dark * (1 - share) + light * share


def shaded(color: np.ndarray, open_: np.ndarray, much: float = 1.0) -> np.ndarray:
    """A colour in a hollow, by hand.

    workaround: light from all round reaches the bottom of a hollow whole, and a material has no word for how open a place is, so the
    share of the sky goes into the colour. A pale hollow gets some back from its own walls, which is why its share is not the bare one.
    """
    share = (open_ / np.clip(open_.max(), 0.2, 1))[..., None]
    return color * (1 - much + much * share / (1 - 0.9 * color * (1 - share)))


def limestone(cut: Cut) -> Surface:
    """It lies in beds, and what lived in it left holes."""
    at = cut.at
    beds = noise(at.edge.shape, 0.05 * at.density, 4, at.seed + 5, stretch=14)
    cloud, fine = at.noise(0.5, 4, 1), at.noise(0.012, 3, 2)
    pores = smooth(0.50, 0.68, at.noise(0.024, 2, 7)) * smooth(0.0, 0.6, at.noise(0.35, 2, 8))
    color = linear("#dfd5bd") * (1 + 0.10 * beds + 0.10 * cloud + 0.07 * fine)[..., None]
    color = mixed(color, linear("#8d7a5a"), 0.55 * pores)
    return Surface(shaded(color, cut.open), 0.94, grain=0.0003 * fine + 0.0005 * at.noise(0.05, 3, 3) - 0.004 * pores, specular=0.3)


def hopton(cut: Cut) -> Surface:
    """A limestone so close that it will keep a keen edge and take a polish: hardly a grain, and bits of shell in it."""
    at = cut.at
    shell = smooth(0.62, 0.70, at.noise(0.028, 1, 6)) * smooth(-0.2, 0.5, at.noise(0.3, 2, 8))
    color = linear("#d9d0ba") * (1 + 0.06 * at.noise(0.5, 4, 1) + 0.035 * at.noise(0.010, 2, 2))[..., None]
    return Surface(shaded(mixed(color, linear("#ece6d8"), 0.5 * shell), cut.open), 0.86, grain=0.00012 * at.noise(0.012, 2, 2) + 0.00020 * at.noise(0.06, 3, 3),
                   specular=0.35)


def marble(cut: Cut) -> Surface:
    """White, with grey drawn through it where the bed was folded."""
    at = cut.at
    fold = at.noise(0.9, 5, 1) + 1.6 * at.y + 0.5 * at.x
    vein = np.exp(-((fold * 1.7 % 1 - 0.5) / 0.07) ** 2) * smooth(-0.1, 0.7, at.noise(0.6, 3, 4)) + 0.35 * np.clip(at.noise(0.45, 5, 5), 0, 1)
    color = mixed(linear("#e4ddcf"), linear("#8f8f90"), np.clip(0.6 * vein, 0, 1)) * (1 + 0.03 * at.noise(0.008, 2, 2))[..., None]
    return Surface(shaded(color, cut.open), 0.7, grain=0.00015 * at.noise(0.012, 2, 2) + 0.0005 * at.noise(0.09, 3, 3), specular=0.4)


def slate(cut: Cut) -> Surface:
    """It splits in long shallow steps, and where it is cut it is paler, for the dust of itself."""
    at = cut.at
    level = at.noise(0.55, 4, 1, 1.7) * 2.6 + 0.35 * at.noise(0.08, 3, 6, 2.5)
    steps = np.floor(level) + smooth(0.86, 1, level % 1)
    fresh = smooth(0, -0.012, cut.heights)
    color = linear("#3b4148") * (1 + 0.16 * at.noise(0.3, 5, 2) + 0.05 * steps)[..., None]
    color = mixed(color, linear("#6d767d"), 0.6 * fresh)
    return Surface(shaded(color, cut.open), 0.52 + 0.2 * fresh, grain=(1 - fresh) * (0.0035 * steps + 0.0008 * at.noise(0.02, 3, 4)), specular=0.6)


def bronze(cut: Cut) -> Surface:
    """What a hand reaches is bright. What it cannot reach goes brown and then green, most of all in the foot of a wall."""
    at = cut.at
    low = smooth(-0.004, -0.030, cut.heights - max(float(np.percentile(cut.heights, 98)), 0))
    foot = smooth(0.82, 0.55, cut.open)
    brown = np.clip(0.8 * low + 0.6 * foot, 0, 1)
    green = np.clip(low * smooth(0.0, 0.7, at.noise(0.16, 5, 2) + 1.1 * foot - 0.1), 0, 1)
    color = mixed(mixed(linear("#d9925a"), linear("#4a2c1a"), brown), linear("#4f7f6a"), 0.8 * green)
    return Surface(shaded(color, cut.open, 0.7), np.clip(0.24 + 0.05 * at.noise(0.03, 3, 3) + 0.3 * brown + 0.4 * green, 0, 1), 1 - 0.85 * green,
                   grain=0.0005 * at.noise(0.10, 3, 4) + 0.002 * green * at.noise(0.012, 2, 9))


def metal(color: str, rough: float, dirt: str = "#1c1a18", much: float = 0.8) -> Matter:
    """Rubbed, with its dirt left where the cloth does not reach."""
    def matter(cut: Cut) -> Surface:
        at = cut.at
        kept = much * smooth(0.86, 0.5, cut.open)
        wiped = 0.05 * at.noise(0.25, 4, 2) + 0.03 * noise(at.edge.shape, 0.006 * at.density, 2, at.seed, stretch=60)
        return Surface(shaded(mixed(linear(color), linear(dirt), kept), cut.open, 0.6), np.clip(rough + wiped + 0.4 * kept, 0.05, 1), 1 - 0.5 * kept)
    return matter


silver, steel, brass = metal("#e6e3dc", 0.2), metal("#9aa0a6", 0.24), metal("#e3b566", 0.24, "#2b1c0c")
pickled = metal("#e6e3dc", 0.46)                 # silver as it is made ready for glass, white and dull
gold = metal("#ffc861", 0.2, "#5a3410", 0.4)


def oak(cut: Cut) -> Surface:
    """Its rings go through it. A tool that goes down comes to other rings, so in a cut the grain bends without being told to."""
    at = cut.at
    warp = 0.10 * at.noise(1.1, 3, 1, 2.2)
    out = np.hypot(at.y * 1.0 + warp + 0.35, (cut.heights + 0.42) * 2.4)
    ring = (out / 0.034 + 0.3 * at.noise(0.4, 2, 3, 3)) % 1
    early = smooth(0.55, 0.02, ring) * smooth(0, 0.04, ring)
    fibre = noise(at.edge.shape, 0.005 * at.density, 2, at.seed + 9, stretch=26)
    color = mixed(linear("#b98a55"), linear("#7c4f28"), np.clip(0.75 * early + 0.18 * fibre, 0, 1))
    return Surface(shaded(color, cut.open), 0.62, grain=0.0012 * fibre * (0.4 + early) - 0.0016 * early, specular=0.4)


def clay(cut: Cut) -> Surface:
    """Fired and left bare."""
    at = cut.at
    color = linear("#b9704b") * (1 + 0.10 * at.noise(0.3, 4, 1) + 0.08 * at.noise(0.012, 2, 2))[..., None]
    return Surface(shaded(color, cut.open), 0.86, grain=0.0014 * at.noise(0.03, 3, 3) + 0.0012 * at.noise(0.3, 2, 5), specular=0.35)


KEEPS = np.array([6.6, 3.9, 4.8])               # how fast red, green and blue are lost in a grey green glaze


def dipped(cut: Cut) -> Surface:
    """Clay under a thin glaze that stayed where it was put, as thick on an edge as in a hollow."""
    color = np.broadcast_to(linear("#e6e4d6") * np.exp(-2 * 0.065 * KEEPS), (*cut.heights.shape, 3))
    return Surface(shaded(color, cut.open), 0.6, coat=1.0)


def celadon(cut: Cut) -> Surface:
    """Clay under a glaze that levels itself as it melts. Its shine is of its top and its colour of how thick it is, which is what lies
    between that top and the clay."""
    at = cut.at
    top = levelled(np.maximum(levelled(cut.heights, 0.045 * at.density), cut.heights + 0.004), 0.006 * at.density) + 0.0006 * at.noise(0.3, 2, 2)
    thick = 0.050 + 1.6 * (top - cut.heights) + 0.0015 * at.noise(0.5, 3, 4)
    color = linear("#e6e4d6") * np.exp(-2 * np.clip(thick, 0, None)[..., None] * KEEPS)
    return Surface(color, 0.6, coat=1.0, level=top)


# What is laid in.

def bare(cut: Cut, surface: Surface) -> Surface:
    return surface


def hollow(cut: Cut, from_: float = -0.003, to: float = 0.0) -> np.ndarray:
    return smooth(from_, to, cut.at.edge)


def over(surface: Surface, share: np.ndarray, color, rough: float, metal: float = 0.0, coat: float = 0.0, grain: float = 1.0) -> Surface:
    """A surface with another laid over it where a share is 1. Every word goes by the one share."""
    def laid(under, word):
        return np.broadcast_to(under, share.shape) * (1 - share) + word * share
    return replace(surface, color=surface.color * (1 - share[..., None]) + color * share[..., None], rough=laid(surface.rough, rough),
                   metal=laid(surface.metal, metal), coat=laid(surface.coat, coat) if coat or np.ndim(surface.coat) else surface.coat,
                   grain=surface.grain * (1 - share * (1 - grain)))


def gilt(cut: Cut, surface: Surface) -> Surface:
    """Leaf over what is hollow, trimmed at the edge, burnished."""
    share = smooth(-0.0015, 0.0015, cut.at.edge)
    leaf = over(surface, share, shaded(np.broadcast_to(linear("#ffc65a"), (*share.shape, 3)), cut.open, 0.5), 0.2, 1.0, grain=0.0)
    return leaf if surface.level is None else replace(leaf, level=mixed(surface.level, cut.heights, share))


def minium(cut: Cut, surface: Surface) -> Surface:
    """Red lead in a cut, as Rome read its stones, gone from the edge where weather had it."""
    at = cut.at
    left = smooth(0.004, 0.010, at.edge - 0.006 * at.noise(0.05, 4, 12)) * (1 - 0.8 * smooth(0.5, 0.8, at.noise(0.06, 5, 13)))
    red = linear("#c1301c") * (1 + 0.15 * at.noise(0.05, 4, 14))[..., None]
    return over(surface, left, shaded(red, cut.open), 0.8, grain=0.7)


def enamel(kept=(26.0, 5.0, 13.0), floor: float = 0.0, metal: str = "#dcdcd8") -> Laid:
    """Glass melted into a hollow and stoned level. Light goes down through it to the metal and up again, so its colour is its depth.

    ``floor`` is how much is seen of which way the metal faces under it. Light bends down as it enters the glass, so that is never all.
    """
    def laid(cut: Cut, surface: Surface) -> Surface:
        share, deep = hollow(cut), np.maximum(-cut.heights, 0)
        color = linear(metal) * np.exp(-2 * deep[..., None] * np.array(kept))
        inlaid = over(surface, share, color, 0.5, 0.3, 1.0, 0.0)
        return replace(inlaid, level=np.where(cut.at.edge > -0.003, 0.0, cut.heights), floor=floor)
    return laid


def dust(cut: Cut, surface: Surface) -> Surface:
    """It lies where the wind does not."""
    return over(surface, np.clip(1.2 * smooth(0.8, 0.35, cut.open), 0, 0.85), linear("#6e5b40"), 1.0)
