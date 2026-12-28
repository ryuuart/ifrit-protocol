"""A ruddy darter on the wing, built from rules: what is filmed.

A wing is an outline, six long veins that fan from its root, short ones across the two along its leading edge, and about six hundred cells that grow
smaller toward the trailing edge. It turns about its root, twists a quarter of a beat later, and bends behind its own motion. The hind pair is half a
beat behind the fore pair, as when a dragonfly hovers. The body gives way to them once in two beats, so that it is forty-eight frames, and not
twenty-four, before the whole insect is as it was.

Its place in space is known at every moment, so where a wing's tip is on a picture is worked out and not looked for.
"""

from functools import cache, partial
from math import asin, atan2, cos, hypot, pi, radians, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Image, kit
from sigil.elements import Element
from sigil.io import image as picture
from sigil.kit import LightPanel
from sigil.signals import Readable, computed
from sigil.world import Mesh, camera, cylinder, group, material, model, texture

EYE, TARGET, VIEW = (3.4, 6.6, 14.2), (-0.45, 0.04, 0.0), 29.5       # where the camera is, what it looks at, and its angle in degrees
STROKE = radians(37)                            # how far a wing goes to each side of its middle
TWIST = 0.80                                    # radians that its tip is turned through as it passes the middle, which is half as much at the root
LENGTH = {False: 4.2, True: 4.0}                # of a fore wing and of a hind one
HINGE = {False: (0.46, 0.36), True: (-0.16, 0.36)}                  # along the body and up it, where a pair is held
LEAN = 0.34                                     # how far forward a wing goes as it goes down, to each unit of that

# The wing is lit from behind, so that it is seen by what comes through it. The key is soft and low, for one shine on the body and a dark side to it.
PANELS = {
    "Key": LightPanel("-52deg", "34deg", 5.4, 2.6, 3.4, "#fff0dc", 3300, shadows=True),
    "Rim": LightPanel("152deg", "24deg", 6, 1.4, 5, "#bfe0ff", 6200),
    "Back": LightPanel("-150deg", "32deg", 6, 3.2, 3, "#ffdcae", 6600),
    "Under": LightPanel("30deg", "-38deg", 5, 5, 2, "#7fa8c8", 700),
}
DUSK_PANELS = {
    "Sun": LightPanel("-156deg", "9deg", 6, 1.6, 1.6, "#ff8d3a", 9500),
    "Sky": LightPanel("40deg", "60deg", 6, 6, 4, "#6f86c9", 1500, shadows=True),
    "Water": LightPanel("-20deg", "-40deg", 5, 6, 3, "#b0526a", 900),
}


# The wing, along its length from 0 to 1 and across it from the leading edge, 0, to the trailing one, 1.

def outline(hind: bool, along) -> tuple[np.ndarray, np.ndarray]:
    """How far before its axis a wing's leading edge is and how far behind its trailing one, as shares of its length."""
    along = np.asarray(along, float)
    tip = -0.07
    lead = 0.02 + 0.035 * np.sin(pi * along) ** 2
    stated = ((0, .05, .16, .34, .58, .8, 1), (-.10, -.24, -.305, -.30, -.255, -.215, -.17)) if hind else (
        (0, .08, .25, .5, .72, .86, 1), (-.05, -.085, -.145, -.205, -.215, -.19, -.15))
    knots, values = map(np.array, stated)
    trail = np.interp(along, knots, values)
    for off in (0.03, 0.06):
        trail = 0.5 * trail + 0.25 * (np.interp(along - off, knots, values) + np.interp(along + off, knots, values))

    def rounded(edge, start):
        past = np.clip((along - start) / (1 - start), 0, 1)
        return tip + (edge - tip) * np.sqrt(1 - past ** 2.4)

    return rounded(lead, 0.84), rounded(trail, 0.72)


@cache
def veined(hind: bool, cells: int = 560) -> Image:
    """What a wing is made of, as a picture with coverage: a clear skin, its veins, a stain at the root, and the red mark near the tip."""
    across, down = 1536, 460
    chance = np.random.default_rng(11 if hind else 5)
    x, v = (np.arange(across) + 0.5) / across, ((np.arange(down) + 0.5) / down)[:, None]
    lead, trail = outline(hind, x)
    chord = np.maximum(lead - trail, 1e-3)
    depth = v * chord                           # from the leading edge, in lengths of the wing
    span = np.broadcast_to(x, depth.shape)
    # Points strewn thicker toward the trailing edge, each then moved to the middle of what is nearest to it.
    points = []
    while len(points) < cells:
        one, other = chance.random(2)
        room = np.interp(one, x, chord)
        if chance.random() < (0.22 + 0.78 * other) * room / 0.36:
            points.append((one, other * room))
    points = np.array(points, np.float32)
    thin_x, thin_y = span[::5, ::5].astype(np.float32), depth[::5, ::5].astype(np.float32)
    for _ in range(4):
        near = ((thin_x[..., None] - points[:, 0]) ** 2 + (thin_y[..., None] - points[:, 1]) ** 2).argmin(2).ravel()
        count = np.maximum(np.bincount(near, minlength=cells), 1)
        moved = np.stack([np.bincount(near, thin_x.ravel(), cells) / count, np.bincount(near, thin_y.ravel(), cells) / count], 1)
        points = np.where(np.bincount(near, minlength=cells)[:, None] > 0, moved, points).astype(np.float32)
    net = np.zeros((down, across), np.float32)
    for row in range(0, down, 20):
        away = np.sqrt((span[row:row + 20, :, None].astype(np.float32) - points[:, 0]) ** 2 + (depth[row:row + 20, :, None].astype(np.float32) - points[:, 1]) ** 2)
        away.partition(1, 2)
        net[row:row + 20] = np.clip(1.6 - (away[..., 1] - away[..., 0]) / 0.0026, 0, 1)

    def along(at, wide):
        return np.clip(1.5 - np.abs(depth - at) / wide, 0, 1)

    # Two veins run beside the leading edge to the tip, tied by short ones, and four fan out behind them to the trailing edge.
    second = 0.030 * np.minimum(1, (1 - x) / 0.06 + 0.2)
    first = np.where(x < 0.5, 0.015, 0)
    ties = np.clip(1.5 - np.abs((x * 34) % 1 - 0.5) / 34 / 0.0026, 0, 1) * (depth < second)
    veins = np.where(depth < second, 0, net)
    for vein in (along(0, 0.0050), along(second, 0.0034), ties, along(first, 0.0024) * (x < 0.5)):
        veins = np.maximum(veins, vein)
    for start, end, bend in ((0.18, 0.55, 1.5), (0.30, 0.86, 1.25), (0.42, 1.06, 1.1), (0.55, 1.5, 0.9)):
        veins = np.maximum(veins, along((start + (end - start) * x ** bend) * chord, 0.0030))
    veins = np.maximum(veins, np.clip(1.5 - (chord - depth) / 0.0032, 0, 1))

    stain = np.exp(-(x / (0.10 if hind else 0.05)) ** 2)[None, :, None] * (1.0 if hind else 0.7)
    skin = np.array([0.74, 0.84, 0.92, 0.17]) * (1 - stain) + np.array([1.0, 0.50, 0.08, 0.66]) * stain
    skin = np.broadcast_to(skin, (down, across, 4)).copy()
    vein = np.array([0.97, 0.72, 0.40, 0.96])
    skin = skin * (1 - veins[..., None]) + vein * veins[..., None]
    mark = (x > 0.82) & (x < 0.905) & (depth < 0.040)
    skin[mark] = (0.72, 0.05, 0.05, 0.98)
    return picture(skin)


ALONG = 1 - (1 - np.linspace(0, 1, 49)) ** 1.8  # closer together toward the tip, which is round
ACROSS = np.linspace(0, 1, 9)


def placed(hind: bool, side: int, beat: float, along, across, effort: float = 1) -> np.ndarray:
    """Where points of a wing are at a moment, in the units of the scene.

    ``beat`` is in beats, ``side`` is 1 for the near wing, and ``effort`` is what share of its whole stroke it makes: next to none in a glide.
    """
    turn = tau * (beat - (0.5 if hind else 0))
    along, across = np.broadcast_arrays(np.asarray(along, float), np.asarray(across, float))
    lead, trail = outline(hind, along)
    length, late = LENGTH[hind], cos(turn)
    # It stands at the top at the start of a beat. Twist is at its most as it passes the middle, and the tip is behind the root.
    flap = 0.13 + effort * (STROKE * cos(turn) + 0.16 * along ** 2 * sin(turn))
    twist = 0.16 - effort * TWIST * sin(turn) * (0.35 + 0.65 * along)
    chord = (lead + (trail - lead) * across) * length
    camber = 0.05 * np.sin(pi * across) * (1 - along) - 0.02 * late * along
    forward, over = chord * np.cos(twist), chord * np.sin(twist) + camber
    out = 0.20 + along * length
    up = out * np.sin(flap) + over * np.cos(flap)
    aside = out * np.cos(flap) - over * np.sin(flap)
    ahead = forward + (-0.09 if hind else 0.10) * along * length - LEAN * out * np.sin(flap)
    at, high = HINGE[hind]
    return np.stack([ahead + at, up + high, side * aside], -1)


def carried(beat: float) -> tuple[float, float, float]:
    """How far up the body is at a moment, how it is pitched, and how it rolls: each comes round in two beats."""
    half = pi * beat
    return 0.19 * cos(half) + 0.04 * cos(2 * half), 0.10 + 0.045 * sin(half), 0.05 * sin(half)


def in_the_scene(points: np.ndarray, beat: float) -> np.ndarray:
    """Points of the insect where the body carries them."""
    rise, pitch, roll = carried(beat)
    x, y, z = np.moveaxis(points, -1, 0)
    y, z = y * cos(roll) - z * sin(roll), y * sin(roll) + z * cos(roll)
    x, y = x * cos(pitch) - y * sin(pitch), x * sin(pitch) + y * cos(pitch)
    return np.stack([x, y + rise, z], -1)


def seen(points: np.ndarray, width: float, height: float, eye=EYE, target=TARGET, view=VIEW) -> np.ndarray:
    """Where points of the scene are on a picture of it."""
    eye, target = np.array(eye, float), np.array(target, float)
    ahead = (target - eye) / np.linalg.norm(target - eye)
    right = np.cross(ahead, (0, 1, 0))
    right /= np.linalg.norm(right)
    up = np.cross(right, ahead)
    from_eye = points - eye
    scale = height / 2 / np.tan(radians(view) / 2) / (from_eye @ ahead)
    return np.stack([width / 2 + from_eye @ right * scale, height / 2 - from_eye @ up * scale], -1)


def tips(beat: float) -> np.ndarray:
    """The four red marks at a moment, in the scene: the near fore wing, the near hind one, the far fore wing and the far hind one."""
    return np.concatenate([in_the_scene(placed(hind, side, beat, [0.93], [0.25]), beat) for side in (1, -1) for hind in (False, True)])


# The body.

class Skin(NamedTuple):
    """A sheet of the body: rows of points, and the shape they come to."""
    points: np.ndarray
    mesh: Mesh


def tube(centre, high, wide, around: int = 40) -> Skin:
    """A skin through rings about points that run forward, each ring so high and so wide. Its texture goes round from below, and along."""
    centre, high, wide = np.asarray(centre, float), np.asarray(high, float)[:, None], np.asarray(wide, float)[:, None]
    turn = np.linspace(0, tau, around + 1)
    points = np.stack([np.broadcast_to(centre[:, :1], (len(centre), around + 1)), centre[:, 1:] - high * np.cos(turn), wide * np.sin(turn)], -1)
    onward = np.gradient(points, axis=0)
    round_ = np.stack([np.zeros_like(points[..., 0]), high * np.sin(turn), wide * np.cos(turn)], -1)
    faces = np.cross(round_, onward)
    faces /= np.maximum(np.linalg.norm(faces, axis=-1, keepdims=True), 1e-9)
    outward = points - np.concatenate([centre, np.zeros((len(centre), 1))], 1)[:, None]
    faces *= np.where((faces * outward).sum(-1, keepdims=True) < 0, -1, 1)
    # Rows go against the way that is round, so that the skin is wound to be seen from outside.
    rows = slice(None, None, -1 if centre[-1, 0] < centre[0, 0] else 1)
    return Skin(points[rows], Mesh.grid(points[rows].tolist(), faces[rows].tolist()))


def smooth(low, high, value):
    share = np.clip((value - low) / (high - low), 0, 1)
    return share * share * (3 - 2 * share)


RINGS = 10


def abdomen_skin() -> Image:
    """Red, darker at each of ten joints, with a black line low on each side and two black marks near its end."""
    down, across = 640, 256
    along = ((np.arange(down) + 0.5) / down)[:, None]                                       # 0 at the thorax, 1 at the end
    low = np.abs(((np.arange(across) + 0.5) / across)[None] * 2 - 1)                         # 1 underneath, 0 on the back
    place = along * RINGS
    joint = np.minimum(place % 1, 1 - place % 1) * np.ones_like(low)
    red = np.array([0.74, 0.055, 0.045]) * (0.72 + 0.28 * smooth(0.0, 0.30, joint))[..., None]
    red = red + np.array([0.16, 0.05, 0.02]) * np.exp(-(low / 0.10) ** 2)[..., None]
    side = np.exp(-((low - 0.66) / 0.055) ** 2) * smooth(0.12, 0.3, joint) * (place > 1.6)
    marks = np.exp(-(low / 0.13) ** 2) * ((place > 7.25) & (place < 9)) * smooth(0.08, 0.2, joint)
    dark = np.clip(np.maximum(np.maximum(side, marks), 1 - smooth(0.018, 0.045, joint)), 0, 1)[..., None]
    under = smooth(0.80, 0.95, low)[..., None]
    skin = red * (1 - under) + np.array([0.24, 0.05, 0.03]) * under
    return picture(np.clip(skin * (1 - dark) + np.array([0.03, 0.012, 0.012]) * dark, 0, 1))


def thorax_skin() -> Image:
    """Red-brown, paler low on the sides, with the dark seams between its plates."""
    down, across = 256, 512
    along, round_ = ((np.arange(down) + 0.5) / down)[:, None], (((np.arange(across) + 0.5) / across)[None]) * 2 - 1
    low = np.abs(round_)
    skin = np.array([0.55, 0.10, 0.05]) + (np.array([0.66, 0.30, 0.10]) - np.array([0.55, 0.10, 0.05])) * smooth(0.35, 0.72, low)[..., None]
    seams = np.zeros((down, across))
    for at, slope, wide in ((0.18, 0.42, 0.012), (0.42, 0.40, 0.016), (0.63, 0.34, 0.012)):
        seams = np.maximum(seams, np.clip(1.4 - np.abs(along - at - slope * (low - 0.4)) / wide, 0, 1) * smooth(0.24, 0.34, low))
    seams = np.maximum(seams, np.clip(1.4 - low / 0.012, 0, 1) * (along > 0.35))
    return picture(np.clip(skin * (1 - 0.86 * seams[..., None]), 0, 1))


def eye_skin(toward) -> Image:
    """Brown-red above and olive below, with the dark spot that is always turned to whoever looks, where the light goes down its facets."""
    down, across = 128, 256
    v, u = ((np.arange(down) + 0.5) / down)[:, None], ((np.arange(across) + 0.5) / across)[None]
    turn, level = tau * u, pi * (v - 0.5)
    way = np.stack(np.broadcast_arrays(np.sin(level), -np.cos(turn) * np.cos(level), np.sin(turn) * np.cos(level)), -1)
    above = smooth(-0.35, 0.35, way[..., 1])[..., None]
    skin = np.array([0.30, 0.26, 0.10]) * (1 - above) + np.array([0.36, 0.055, 0.035]) * above
    spot = smooth(0.90, 0.975, way @ (np.array(toward) / np.linalg.norm(toward)))[..., None]
    return picture(np.clip(skin * (1 - 0.8 * spot), 0, 1))


def ball(middle, along, high, wide, rings: int = 25) -> Skin:
    """A round body by the same skin as a tube."""
    turn = np.linspace(-pi / 2 + 1e-3, pi / 2 - 1e-3, rings)
    return tube(np.stack([middle[0] + along * np.sin(turn), np.full(rings, middle[1])], 1), high * np.cos(turn), wide * np.cos(turn))


@cache
def _body(eye) -> tuple:
    """The shapes of the body and what each is made of: the same in every frame, for only its place changes."""
    along = np.linspace(0, 1, 201)
    # Narrow behind the thorax, widest two thirds along, and drawn in a little at every joint.
    girth = np.interp(along, (0, .06, .16, .30, .45, .68, .84, .95, 1), (.20, .205, .165, .118, .135, .185, .165, .11, .04))
    joint = np.minimum(along * RINGS % 1, 1 - along * RINGS % 1)
    girth = girth * (1 - 0.07 * np.exp(-(joint / 0.05) ** 2))
    line = np.stack([-0.50 - 3.35 * along, 0.03 + 0.07 * np.sin(pi * along) - 0.10 * along ** 2], 1)
    abdomen = tube(line[::-1], (girth * 0.86)[::-1], girth[::-1])
    red = material(color_texture=texture(abdomen_skin(), 256, 640), roughness=0.34, clearcoat=0.5, clearcoat_roughness=0.22)
    chest = np.linspace(0, 1, 41)
    round_ = np.sqrt(np.clip(1 - (2 * chest - 1) ** 2, 0, 1)) ** 0.8
    thorax = tube(np.stack([-0.56 + 1.26 * chest, 0.07 + 0.08 * chest], 1), 0.42 * round_ * (0.86 + 0.20 * chest), 0.35 * round_, 64)
    pile = material(color_texture=texture(thorax_skin(), 512, 256), roughness=0.62, sheen_color="#ff9a5a", sheen_roughness=0.35)
    dark, black = material("#2a1210", roughness=0.6), material("#0d0a0a", roughness=0.42)
    amber = material("#a8461c", roughness=0.45)
    parts = [(abdomen, red), (thorax, pile), (ball((0.80, 0.13), 0.12, 0.15, 0.13), dark), (ball((1.12, 0.02), 0.13, 0.15, 0.19), amber),
             (ball((1.15, -0.13), 0.09, 0.09, 0.14), material("#c98f43", roughness=0.5)), (ball((-0.18, 0.40), 0.24, 0.11, 0.14), dark), (ball((0.36, 0.45), 0.22, 0.11, 0.15), dark)]
    toward = np.array(eye, float) / np.linalg.norm(eye)
    facets = material(color_texture=texture(eye_skin(toward), 256, 128), roughness=0.27, clearcoat=0.7, clearcoat_roughness=0.12)
    eyes = [(ball((0, 0), 0.21, 0.25, 0.19), facets, side) for side in (1, -1)]
    return parts, eyes, black


def rod(start, end, radius: float, of):
    """A thin round bar from one point to another."""
    start, end = np.array(start, float), np.array(end, float)
    x, y, z = end - start
    long = hypot(x, y, z)
    return cylinder(radius, long, position=tuple((start + end) / 2), rotation=(asin(z / long), 0, -atan2(x, y)), material=of)


@cache
def film_of_a_wing(hind: bool):
    return material(color_texture=texture(veined(hind), 1536, 460), double_sided=True, alpha_mode="blend", roughness=0.18, iridescence=0.9, iridescence_ior=1.38,
                    iridescence_thickness=360, specular=0.9, diffuse_transmission=0.75)


def wing_mesh(hind: bool, side: int, beat: float, effort: float = 1) -> Mesh:
    return Mesh.grid(placed(hind, side, beat, ALONG[None], ACROSS[:, None], effort).tolist())


EYE_AT, EYE_TILT = (0.98, 0.16), 0.25


def sheets(beat: float) -> list[np.ndarray]:
    """Rows of points of the body, the eyes and the four wings where they are at a moment, in the scene, for whoever asks how far each goes."""
    parts, eyes, _ = _body(EYE)
    found = [skin.points for skin, _ in parts]
    for skin, _, side in eyes:
        x, y, z = np.moveaxis(skin.points, -1, 0)
        tilt = EYE_TILT * side
        found.append(np.stack([x, y * cos(tilt) - z * sin(tilt), y * sin(tilt) + z * cos(tilt)], -1) + (*EYE_AT, 0.165 * side))
    found += [placed(hind, side, beat, ALONG[None], ACROSS[:, None]) for side in (1, -1) for hind in (False, True)]
    return [in_the_scene(points, beat) for points in found]


def darter(beat, eye=EYE, effort: float = 1):
    """The whole insect at a moment, counted in beats, for a scene. A moment that is a computed is followed."""
    follows = isinstance(beat, Readable)
    at = beat if follows else lambda: beat
    said = computed if follows else lambda answer: answer()
    parts, eyes, black = _body(tuple(eye))
    things = [model(skin.mesh, material=of) for skin, of in parts]
    things += [model(skin.mesh, position=(*EYE_AT, 0.165 * side), rotation=(EYE_TILT * side, 0, 0), material=of) for skin, of, side in eyes]
    for side in (1, -1):
        things.append(rod((1.10, 0.16, 0.05 * side), (1.34, 0.30, 0.12 * side), 0.007, black))
        # In flight the legs are folded: each knee is close under the chest, and what is below it lies back along the body.
        for x, reach in ((0.42, 0.44), (0.20, 0.50), (-0.04, 0.56)):
            knee, ankle = (x + 0.17, -0.31, 0.19 * side), (x + 0.17 - reach, -0.335, 0.13 * side)
            things += [rod((x, -0.26, 0.13 * side), knee, 0.020, black), rod(knee, ankle, 0.014, black), rod(ankle, (ankle[0] - 0.4 * reach, -0.30, 0.07 * side), 0.009, black)]
        for hind in (False, True):
            things.append(model(said(partial(lambda hind, side: wing_mesh(hind, side, at(), effort), hind, side)), material=film_of_a_wing(hind)))
    return group(*things, position=said(lambda: (0, carried(at())[0], 0)), rotation=said(lambda: (carried(at())[2], 0, carried(at())[1])))


def stage(beat, eye=EYE, target=TARGET, view=VIEW, panels=PANELS, effort: float = 1, **said) -> Element:
    """The insect in its light with nothing behind it, for whoever films it."""
    return kit.studio(darter(beat, eye, effort), camera(eye, target, fov=radians(view)), panels=panels, reach=3, **said)
