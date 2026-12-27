"""How much light a surface sends each way, worked out from what its material was given.

These are the published formulas that a surface of this kind is shaded by:
facets tilted by GGX's distribution with Smith's shadowing, Schlick's edge,
Charlie's fibres for a sheen, Airy's sum for a film, and Turquin's measure of
what goes from one ridge of a rough metal to the next before it leaves. They
are written out here and are not read from the renderer, so where a picture and
its lobe agree, two workings of one surface agree.

A direction is three numbers in the surface's own frame: along the way its
texture runs, up the texture, and straight out of it. A lobe has a row for each
direction light may leave in, and in it an amount of red, green and blue.
"""

from functools import lru_cache
from math import cos, pi, sin, tau

import numpy as np

from sigil.color import rgba
from sigil.world import Material

LUMINANCE = np.array([0.2126, 0.7152, 0.0722])
SMOOTHEST = 0.089                              # a lamp of no size on a mirror would be a lobe of no width, so none is taken for smoother
WAVES = np.linspace(400, 700, 31)               # the colours of the spectrum, by their wave in nanometres


def unit(rows) -> np.ndarray:
    rows = np.asarray(rows, float)
    return rows / np.maximum(np.linalg.norm(rows, axis=-1, keepdims=True), 1e-12)


def in_plane(angles, turned: float = 0) -> np.ndarray:
    """The directions at these angles from the normal, in the upright plane that is ``turned`` from the way the texture runs."""
    angles = np.asarray(angles, float)
    return np.stack([np.sin(angles) * cos(turned), np.sin(angles) * sin(turned), np.cos(angles)], axis=-1)


ANGLES = np.radians(np.linspace(-90, 90, 721))
AWAY = in_plane(ANGLES)                         # every direction light may leave in, in the plane a dial shows


def linear(color) -> np.ndarray:
    """A colour as amounts of light."""
    shown = np.array(rgba(color)[:3])
    return np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4)


def slopes(made: Material) -> tuple[float, float]:
    """How rough the surface is along the way its shine is drawn out, and across that."""
    rough = max(made.roughness, SMOOTHEST) ** 2
    return rough + (1 - rough) * made.anisotropy ** 2, rough


def along_the_shine(made: Material, ways: np.ndarray) -> np.ndarray:
    """Directions counted along the way the shine is drawn out, across it and out of the surface."""
    turn, side = cos(made.anisotropy_rotation), sin(made.anisotropy_rotation)
    return np.stack([ways[..., 0] * turn + ways[..., 1] * side, ways[..., 1] * turn - ways[..., 0] * side, ways[..., 2]], axis=-1)


def facets(rough: tuple[float, float], lamp: np.ndarray, away: np.ndarray) -> np.ndarray:
    """The light that facets mirror each way, those in one another's shadow left out."""
    wide = np.array([*rough, 1.0])
    half = unit(lamp + away)
    tilted = np.sum((half / wide) ** 2, axis=-1)
    leaving, coming = np.maximum(away[..., 2], 1e-3), np.maximum(lamp[..., 2], 1e-3)
    seen = 0.5 / (coming * np.linalg.norm(away * wide, axis=-1) + leaving * np.linalg.norm(lamp * wide, axis=-1))
    return seen / (pi * rough[0] * rough[1] * tilted ** 2)


@lru_cache(maxsize=256)
def _kept(rough: tuple[float, float], ways: bytes, looks: int) -> np.ndarray:
    seen = np.frombuffer(ways).reshape(-1, 3)
    at = (np.arange(looks) + 0.5) / looks
    out, round_it = (each.ravel()[:, None] for each in np.meshgrid(np.sqrt(at), tau * at))
    wide = np.array([*rough, 1.0])
    # Facets are drawn as they are seen from each way: a disc of them, squeezed by the slant, and laid back on the surface.
    view = unit(seen * wide)
    level = unit(np.stack([-view[:, 1], view[:, 0], np.zeros(len(view))], axis=-1) + (1e-9, 0, 0))
    upright = np.cross(view, level)
    x, y = out * np.cos(round_it), out * np.sin(round_it)
    share = 0.5 * (1 + view[:, 2])
    y = (1 - share) * np.sqrt(1 - x ** 2) + share * y
    facet = x[..., None] * level + y[..., None] * upright + np.sqrt(np.maximum(1 - x ** 2 - y ** 2, 0))[..., None] * view
    facet = unit(np.stack([rough[0] * facet[..., 0], rough[1] * facet[..., 1], np.maximum(facet[..., 2], 0)], axis=-1))
    sent = 2 * np.sum(facet * seen, axis=-1, keepdims=True) * facet - seen
    up, slant = np.maximum(sent[..., 2], 0), np.linalg.norm(sent * wide, axis=-1)
    straight, seen_slant = np.maximum(seen[:, 2], 1e-3), np.linalg.norm(seen * wide, axis=-1)
    return np.mean(up * (straight + seen_slant) / np.maximum(straight * slant + up * seen_slant, 1e-9), axis=0)


def kept(rough: tuple[float, float], away: np.ndarray, looks: int = 16) -> np.ndarray:
    """What share of the light facets send on at once. The rest goes to the next ridge first."""
    return _kept(rough, np.ascontiguousarray(away.reshape(-1, 3)).tobytes(), looks).reshape(away.shape[:-1])


def film_color(under: np.ndarray, ior: float, nanometres, cosine) -> np.ndarray:
    """What a film mirrors: the waves its two faces send back, added for each colour of the spectrum and seen by an eye."""
    cosine = np.asarray(cosine, float)[..., None]
    root = np.sqrt(np.mean(under))
    body = (1 + root) / (1 - root)
    inside, below = (np.sqrt(np.maximum(1 - (1 - cosine ** 2) / index ** 2, 0)) for index in (ior, body))
    late = np.cos(4 * pi * ior * np.asarray(nanometres, float)[..., None] * inside / WAVES)
    mirrored = 0
    # Light shakes level with the surface or upright to it, and a face mirrors the two by different amounts at a slant.
    for top, floor in (
        ((cosine - ior * inside) / (cosine + ior * inside), (ior * inside - body * below) / (ior * inside + body * below)),
        ((ior * cosine - inside) / (ior * cosine + inside), (body * inside - ior * below) / (body * inside + ior * below)),
    ):
        both = top * floor
        mirrored = mirrored + 0.5 * (top ** 2 + floor ** 2 + 2 * both * late) / np.maximum(1 + both ** 2 + 2 * both * late, 1e-9)
    return np.maximum(mirrored @ EYE.T, 0) * (under / np.mean(under) if np.any(under) else 1)      # with the hue of what is under it


def _bell(middle: float, below: float, above: float) -> np.ndarray:
    return np.exp(-0.5 * ((WAVES - middle) / np.where(WAVES < middle, below, above)) ** 2)


# How much each wave excites the three cones, as bells fitted to the standard observer, and from those to a screen's red, green
# and blue, so that an even mirror is white.
_CONES = np.stack([1.056 * _bell(599.8, 37.9, 31) + 0.362 * _bell(442, 16, 26.7) - 0.065 * _bell(501.1, 20.4, 26.2),
                   0.821 * _bell(568.8, 46.9, 40.5) + 0.286 * _bell(530.9, 16.3, 31.1),
                   1.217 * _bell(437, 11.8, 36) + 0.681 * _bell(459, 26, 13.8)])
EYE = np.array([[3.2405, -1.5371, -0.4985], [-0.9693, 1.8760, 0.0416], [0.0556, -0.2040, 1.0572]]) @ _CONES
EYE /= EYE.sum(axis=1, keepdims=True)


def fibres(rough: float, lamp: np.ndarray, away: np.ndarray) -> np.ndarray:
    """The light that fibres send on that stand up, which is most where they are met side on."""
    half = unit(lamp + away)
    sharp = 1 / rough ** 2
    met = (2 + sharp) * np.maximum(1 - half[..., 2] ** 2, 0) ** (sharp / 2) / tau
    coming, leaving = np.maximum(lamp[..., 2], 1e-3), np.maximum(away[..., 2], 1e-3)
    return met / (4 * (coming + leaving - coming * leaving))


@lru_cache(maxsize=64)
def taken(rough: float) -> np.ndarray:
    """What share of the light fibres take before it reaches the cloth, for 32 cosines of the slant it comes at."""
    up, round_it = np.meshgrid((np.arange(48) + 0.5) / 48, (np.arange(64) + 0.5) / 64 * tau)
    ways = np.stack([np.sqrt(1 - up ** 2) * np.cos(round_it), np.sqrt(1 - up ** 2) * np.sin(round_it), up], axis=-1)
    slants = np.arccos(np.linspace(0, 1, 32))
    return np.array([np.mean(fibres(rough, in_plane(slant), ways) * up) * tau for slant in slants])


def lobe(made: Material, lamp, away: np.ndarray = AWAY) -> np.ndarray:
    """How much red, green and blue leaves in each direction ``away``, of light that comes from ``lamp``."""
    lamp = np.asarray(lamp, float)
    color, metal, coming = linear(made.color), made.metallic, max(float(lamp[2]), 1e-3)
    facing = np.clip(np.sum(unit(lamp + away) * lamp, axis=-1), 0, 1)
    dielectric = ((made.ior - 1) / (made.ior + 1)) ** 2 * linear(made.specular_color)
    head_on = metal * color + (1 - metal) * np.minimum(dielectric, 1) * made.specular
    edge = metal + (1 - metal) * made.specular * float(made.ior > 1)
    grazing = ((1 - facing) ** 5)[..., None]
    mirrored = head_on + (edge - head_on) * grazing
    if made.iridescence:
        film = film_color(head_on, made.iridescence_ior, made.iridescence_thickness, facing)
        mirrored = mirrored + made.iridescence * (film - mirrored)
    rough = slopes(made)
    shine = facets(rough, along_the_shine(made, lamp), along_the_shine(made, away))[..., None] * mirrored
    if metal and made.roughness > 0.1:
        shine = shine * (1 + metal * head_on * (1 / kept(rough, along_the_shine(made, away)) - 1)[..., None])
    sent = (1 - metal) * (1 - made.transmission) * color / pi + shine
    sheen = linear(made.sheen_color)
    if sheen.any():
        lost = np.interp(np.minimum(away[..., 2], coming), np.linspace(0, 1, 32), taken(made.sheen_roughness))
        sent = sent * np.maximum(1 - sheen.max() * lost, 0)[..., None] + fibres(made.sheen_roughness, lamp, away)[..., None] * sheen
    if made.clearcoat:
        smooth = max(made.clearcoat_roughness, SMOOTHEST) ** 2
        passed = made.clearcoat * (0.04 + 0.96 * grazing)
        sent = sent * (1 - passed) + passed * facets((smooth, smooth), lamp, away)[..., None]
    # A surface is seen the narrower, the more from the side, and nothing leaves through its back.
    return sent * np.maximum(away[..., 2], 0)[..., None] * float(lamp[2] > 0)


_SKY = in_plane(np.radians(np.linspace(0, 88, 45))[:, None])
_TURNS = np.linspace(0, tau, 73)[:-1]
_ALL = np.stack([_SKY[..., 0] * np.cos(_TURNS), _SKY[..., 0] * np.sin(_TURNS), _SKY[..., 2] + 0 * _TURNS], axis=-1).reshape(-1, 3)


def widths_of(made: Material, lamp) -> tuple[float, float, np.ndarray]:
    """How wide a lobe is the way its shine is drawn out and how wide across that, in degrees, and the way it is strongest.

    It is wide as far as it is at least half as strong as where it is strongest, and is measured through there, over the whole
    sky of the spot, so it does not matter whether the lamp stands in the plane of a dial.
    """
    lamp = np.asarray(lamp, float)
    looked = np.concatenate([_ALL, (lamp * (-1, -1, 1))[None]])         # with the way that mirrors the lamp, where a needle is
    strongest = looked[int(np.argmax(lobe(made, lamp, looked) @ LUMINANCE))]
    turn = made.anisotropy_rotation
    drawn_out = np.array([cos(turn), sin(turn), 0])
    drawn_out = unit(drawn_out - (drawn_out @ strongest) * strongest)
    widths = []
    for way in (drawn_out, np.cross(strongest, drawn_out)):
        strength = lobe(made, lamp, np.cos(ANGLES)[:, None] * strongest + np.sin(ANGLES)[:, None] * way) @ LUMINANCE
        widths.append(180 * float(np.mean(strength >= strength.max() / 2)))
    return widths[0], widths[1], strongest


def shown(sent: np.ndarray, away: np.ndarray = AWAY) -> np.ndarray:
    """The colour a surface has from each side beside a white sheet in the same light, 0 to 255; what outshines the sheet is pure."""
    beside = pi * sent / np.maximum(away[..., 2], 1e-2)[..., None]
    return screen(beside / np.maximum(beside.max(axis=-1, keepdims=True), 1))


def screen(light: np.ndarray) -> np.ndarray:
    """Amounts of light as the levels of a screen."""
    light = np.clip(light, 0, 1)
    return np.round(255 * np.where(light <= 0.0031308, 12.92 * light, 1.055 * light ** (1 / 2.4) - 0.055))
