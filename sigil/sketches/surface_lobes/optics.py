"""How much light a surface sends each way, worked out from what its material was given.

These are the published formulas that a surface of this kind is shaded by:
facets tilted by GGX's distribution with Smith's shadowing, Schlick's edge,
Charlie's fibres for a sheen, and Airy's sum for a film. They are written out
here and are not read from the renderer, so where a ball and its lobe agree, two
workings of the same surface agree.

A lobe lies in one plane, the one the lamp goes to and fro in. It has a row for
each direction of ``AWAY``, and in it an amount of red, green and blue.
"""

from math import cos, pi, sin, tau

import numpy as np

from sigil.color import rgba
from sigil.world import Material

AWAY = np.radians(np.linspace(-90, 90, 1441))    # every direction light may leave in, from the surface's normal
LUMINANCE = np.array([0.2126, 0.7152, 0.0722])
DIELECTRIC = 0.04                               # what varnish, plastic and water mirror of light that comes straight on


def linear(color) -> np.ndarray:
    """A colour as amounts of light."""
    shown = np.array(rgba(color)[:3])
    return np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4)


def slopes(made: Material) -> tuple[float, float]:
    """How rough the surface is along the way its shine is drawn out, and across that."""
    rough = made.roughness ** 2
    return rough + (1 - rough) * made.anisotropy ** 2, rough


def slope_in_plane(made: Material) -> float:
    """How rough it is along the plane the lamp goes in, from which its shine is turned by ``anisotropy_rotation``."""
    along, across = slopes(made)
    turned = made.anisotropy_rotation
    return 1 / np.hypot(cos(turned) / along, sin(turned) / across)


def mirrored_by_facets(along: float, across: float, turned: float, away: np.ndarray, lamp: float) -> np.ndarray:
    """The light that facets mirror each way, those in one another's shadow left out."""
    half = (away + lamp) / 2
    tilted = np.hypot(cos(turned) / along, sin(turned) / across) * np.sin(half)
    facets = 1 / (pi * along * across * (tilted ** 2 + np.cos(half) ** 2) ** 2)
    rough = np.hypot(cos(turned) * along, sin(turned) * across)
    leaving, coming = np.maximum(np.cos(away), 1e-3), cos(lamp)
    return facets * 0.5 / (coming * np.hypot(rough * np.sin(away), leaving) + leaving * np.hypot(rough * sin(lamp), coming))


def film_color(under: np.ndarray, ior: float, nanometres: float, cosine: np.ndarray) -> np.ndarray:
    """What a film mirrors: the waves its two faces send back, added for each colour of the spectrum and seen by an eye."""
    wave = np.linspace(400, 700, 31)
    inside = np.sqrt(1 - (1 - cosine[:, None] ** 2) / ior ** 2)
    late = np.cos(4 * pi * ior * nanometres * inside / wave)
    root = np.sqrt(under.mean())
    body = (1 + root) / (1 - root)
    top, floor = (1 - ior) / (1 + ior), (ior - body) / (ior + body)
    mirrored = (top ** 2 + floor ** 2 + 2 * top * floor * late) / (1 + (top * floor) ** 2 + 2 * top * floor * late)

    def bell(middle, below, above):
        return np.exp(-0.5 * ((wave - middle) / np.where(wave < middle, below, above)) ** 2)

    # How much each wave excites the three cones, as bells fitted to the standard observer, and from those to a screen's
    # red, green and blue.
    eye = np.stack([1.056 * bell(599.8, 37.9, 31) + 0.362 * bell(442, 16, 26.7) - 0.065 * bell(501.1, 20.4, 26.2),
                    0.821 * bell(568.8, 46.9, 40.5) + 0.286 * bell(530.9, 16.3, 31.1),
                    1.217 * bell(437, 11.8, 36) + 0.681 * bell(459, 26, 13.8)])
    screen = np.array([[3.2405, -1.5371, -0.4985], [-0.9693, 1.8760, 0.0416], [0.0556, -0.2040, 1.0572]]) @ eye
    return np.maximum(mirrored @ (screen / screen.sum(axis=1, keepdims=True)).T, 0.001)


def lobe(made: Material, lamp: float, away: np.ndarray = AWAY) -> np.ndarray:
    """How much red, green and blue leaves in each direction, of light that comes from ``lamp``."""
    color, metal = linear(made.color), made.metallic
    facing = np.cos((away - lamp) / 2)
    head_on = metal * color + (1 - metal) * DIELECTRIC * made.specular * linear(made.specular_color)
    if made.iridescence:
        head_on = film_color(head_on, made.iridescence_ior, made.iridescence_thickness, facing)
    grazing = ((1 - facing) ** 5)[:, None]
    facets = mirrored_by_facets(*slopes(made), made.anisotropy_rotation, away, lamp)[:, None]
    sent = (1 - metal) * color / pi + facets * (head_on + (1 - head_on) * grazing)
    fibres = linear(made.sheen_color)
    if fibres.any():
        # Fibres that stand up send light on where they are met side on.
        sharp = 1 / made.sheen_roughness ** 2
        met = (2 + sharp) * np.abs(np.sin((away + lamp) / 2)) ** sharp / tau
        coming, leaving = cos(lamp), np.cos(away)
        sent = sent + (met / (4 * (coming + leaving - coming * leaving)))[:, None] * fibres
    if made.clearcoat:
        smooth = made.clearcoat_roughness ** 2
        passed = made.clearcoat * (DIELECTRIC + (1 - DIELECTRIC) * grazing)
        sent = sent * (1 - passed) + passed * mirrored_by_facets(smooth, smooth, 0, away, lamp)[:, None]
    return sent * np.cos(away)[:, None]         # a surface is seen the narrower, the more from the side


def width_of(sent: np.ndarray) -> float:
    """Over how many degrees a lobe is at least half as strong as where it is strongest."""
    strength = sent @ LUMINANCE
    return 180 * float(np.mean(strength >= strength.max() / 2))


def shown(sent: np.ndarray, away: np.ndarray = AWAY) -> list[str]:
    """The colour the surface has from each side, beside a white sheet in the same light; what outshines the sheet is pure."""
    beside = pi * sent / np.maximum(np.cos(away), 1e-3)[:, None]
    light = np.clip(beside / np.maximum(beside.max(axis=1, keepdims=True), 1), 0, 1) ** (1 / 2.2)
    return ["rgb({:.0f} {:.0f} {:.0f})".format(*(255 * color)) for color in light]
