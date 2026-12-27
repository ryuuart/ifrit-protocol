"""A maple that loses its leaves over a moss garden, as parts, each of which is one mesh at a number of places.

A place comes of a cause: a twig, a fall in the wind, a walk, a surface to
lie on. Lengths are metres, y is up, and the camera stands at the near end of
the path and looks to the wall.
"""

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from functools import lru_cache
from math import atan2, cos, pi, radians, sin, tan, tau
from typing import NamedTuple

import numpy as np

from sigil import Path, curves, io, solids
from sigil.compositor import shader
from sigil.surface import normal
from sigil.world import Material, Mesh, camera, material, texture

UP = np.array((0.0, 1.0, 0.0))


# Turns, as rows of four numbers. The one on the right is made first.

def unit(rows):
    return rows / np.linalg.norm(rows, axis=-1, keepdims=True)


def turn(axis, angle) -> np.ndarray:
    axis, angle = np.broadcast_arrays(np.atleast_2d(np.asarray(axis, float)), np.reshape(angle, (-1, 1)))
    return np.column_stack([axis * np.sin(angle / 2), np.cos(angle[..., :1] / 2)])


def after(second, first) -> np.ndarray:
    """One turn, and then another."""
    a, b = np.broadcast_arrays(second, first)
    vector = a[:, 3:] * b[:, :3] + b[:, 3:] * a[:, :3] + np.cross(a[:, :3], b[:, :3])
    return np.column_stack([vector, a[:, 3] * b[:, 3] - (a[:, :3] * b[:, :3]).sum(1)])


def turned(turns, points) -> np.ndarray:
    """Points carried round by turns."""
    way = 2 * np.cross(turns[..., :3], points)
    return points + turns[..., 3:] * way + np.cross(turns[..., :3], way)


def settled(normal) -> np.ndarray:
    """The turn that lays what lies flat on a surface that faces so."""
    half = unit(normal + UP)
    return np.column_stack([np.cross(UP, half), half @ UP])


# What is turned on a lathe. A shape of the world is a body from the start, which only the body of a sketch may make, and these are shapes alone.

def rod(radius: float, long: float) -> Mesh:
    return solids.lathe([(0, long / 2), (radius, long / 2), (radius, -long / 2), (0, -long / 2)], segments=24)


CAP, STAKE = rod(0.052, 0.02), rod(0.032, 0.46)
COIL = solids.lathe(Path.circle(0.036, 0, 0.009), segments=32)


# A part.

ROWS = "rotation", "scale", "color", "size", "lies_on"      # what a place says beside where it is


@dataclass(frozen=True)
class Part:
    """One mesh at a number of places. What a rule may ask of it is a word for all of it or a row for each place."""

    kind: str
    mesh: Mesh
    surface: Callable[[], Material]
    position: np.ndarray
    rotation: np.ndarray = field(default_factory=lambda: np.array([(0.0, 0.0, 0.0, 1.0)]))
    scale: np.ndarray = field(default_factory=lambda: np.ones((1, 3)))
    color: np.ndarray | None = None
    size: np.ndarray = field(default_factory=lambda: np.zeros(1))              # the widest way across it
    lies_on: np.ndarray = field(default_factory=lambda: np.array([""]))        # the kind of what is under it

    def __post_init__(self):
        for name in ("position", *ROWS):
            rows = getattr(self, name)
            if rows is not None:
                rows = np.atleast_1d(rows)
                rows = rows[:, None] * np.ones(3) if name == "scale" and rows.ndim == 1 else rows
                object.__setattr__(self, name, np.broadcast_to(rows, (len(self.position), *rows.shape[1:])))

    def __len__(self):
        return len(self.position)

    def away(self, point) -> np.ndarray:
        """How far each of its places is from a point."""
        return np.linalg.norm(self.position - point, axis=1)

    def triangles(self) -> "Part":
        """The triangles of a body of one place, as if each of them were a place."""
        points, _, _, corners = self.mesh.measures
        stands = turned(self.rotation, np.array(points) * self.scale) + self.position
        return replace(self, position=stands[np.reshape(corners, (-1, 3))].mean(1), **{name: rows[:1] for name in ROWS if (rows := getattr(self, name)) is not None})

    def of_triangles(self, which) -> "Part":
        """The same body with some of its triangles."""
        points, normals, places, corners = self.mesh.measures
        kept = np.reshape(corners, (-1, 3))[which]
        used, corners = np.unique(kept, return_inverse=True)
        return replace(self, mesh=Mesh.triangles([points[at] for at in used], corners.ravel(), normals and [normals[at] for at in used], [places[at] for at in used]))

    def rows(self, which) -> "Part":
        return replace(self, **{name: rows[which] for name in ("position", *ROWS) if (rows := getattr(self, name)) is not None})


class Eye(NamedTuple):
    """Where a picture is taken from, and what of the garden comes into it."""

    position: tuple
    target: tuple
    fov: float                                  # from the top of the picture to its foot, in degrees

    def camera(self):
        return camera(self.position, self.target, fov=f"{self.fov}deg")

    def depth(self, points) -> np.ndarray:
        """How far in front of the lens points are, along the way it looks."""
        return (points - self.position) @ unit(np.subtract(self.target, self.position))

    def frames(self, points, shape: float, room=0.0) -> np.ndarray:
        """Which points come into a picture that is so many times as wide as it is high."""
        ahead = unit(np.subtract(self.target, self.position))
        right = unit(np.cross(ahead, UP))
        deep, high = self.depth(points), tan(radians(self.fov / 2))
        across, up = (points - self.position) @ right, (points - self.position) @ np.cross(right, ahead)
        return (deep > 0) & (np.abs(across) < deep * high * shape + room) & (np.abs(up) < deep * high + room)


EYE = Eye((2.3, 1.55, 7.6), (0.35, 1.12, -1.2), 26)       # where the large picture is taken from
SHAPE = 1360 / 640                              # and how many times as wide as high it is


def one(kind: str, mesh, surface, position=(0, 0, 0), rotation=(0, 0, 0, 1), scale=1.0, **facts) -> Part:
    """A part of one place."""
    return Part(kind, getattr(mesh, "mesh", mesh), surface, np.array([position], float), np.reshape(rotation, (1, 4)).astype(float), np.array([scale]),
                **facts)


def waves(x, z, length, seed, count=7) -> np.ndarray:
    """A field that rises and falls over about a length, from -1 to 1."""
    chance = np.random.default_rng(seed)
    way, offset, far = chance.uniform(0, tau, count), chance.uniform(0, tau, count), chance.uniform(0.6, 1.6, count) * tau / length
    return sum(np.sin(f * (np.cos(w) * x + np.sin(w) * z) + o) for w, o, f in zip(way, offset, far)) / count ** 0.5 / 1.6


# The ground, and what stands in it.

TREE = np.array((-1.35, 0.0, -1.1))
WALL = -3.7                                     # how far back its middle stands
FOOT = WALL + 0.24                              # and how near anything comes to it


def ground(x, z) -> np.ndarray:
    """How high the ground is: low mounds, a swell round the tree, and level along the wall."""
    swell = 0.16 * np.exp(-((x - TREE[0]) ** 2 + (z - TREE[2]) ** 2) / 0.9)
    return (0.07 * waves(x, z, 3.2, 3) + 0.02 * waves(x, z, 0.8, 8)) * np.clip((z - WALL) / 1.5, 0, 1) + swell


def facing(height: Callable, x, z, step=0.012) -> np.ndarray:
    """Which way a surface that is told as heights faces."""
    return unit(np.column_stack([height(x - step, z) - height(x + step, z), np.full(len(x), 2 * step),
                                 height(x, z - step) - height(x, z + step)]))


@dataclass(frozen=True)
class Stone:
    x: float
    z: float
    wide: float                                 # half across, and half along
    deep: float
    turned: float
    cut: int                                    # which of the four that the mason left
    high: float = 0.075

    def across(self, x, z):
        """How far out from its middle, where 1 is its edge, and which way."""
        dx, dz = x - self.x, z - self.z
        u = (dx * cos(self.turned) - dz * sin(self.turned)) / self.wide
        v = (dx * sin(self.turned) + dz * cos(self.turned)) / self.deep
        way = np.arctan2(v, u)
        return np.hypot(u, v) / rim(way, self.cut), way


def rim(way, cut) -> np.ndarray:
    """The outline of a cut: a square with its corners worn away, and knocked about."""
    chance = np.random.default_rng(40 + cut)
    square = (np.abs(np.cos(way)) ** 3.4 + np.abs(np.sin(way)) ** 3.4) ** (-1 / 3.4)
    return square * (1 + sum(chance.normal(0, 0.04) * np.sin(times * way + chance.uniform(0, tau)) for times in (2, 3, 4, 5, 7, 11)))


def crown_of(out, way, cut) -> np.ndarray:
    """How high the top of a cut is, as a share: worn nearly level, and then over the edge."""
    hollow = 0.13 * np.sin(2.3 * out * np.cos(way + cut) + cut) * np.cos(2.9 * out * np.sin(way) + 2 * cut)
    return np.clip(1 - np.clip(out, 0, 1) ** 11, 0, 1) ** 0.6 * (1 + hollow)


@lru_cache
def stone_mesh(cut: int, around=72, outward=22) -> Mesh:
    """A cut, one unit to its edge and one high, with a drawing laid on it from above and its sides in the drawing's margin."""
    way = np.linspace(0, tau, around, endpoint=False)
    points, places = [(0.0, float(crown_of(np.zeros(1), np.zeros(1), cut)[0]), 0.0)], [(0.5, 0.5)]
    for far in np.sin(np.linspace(0, pi / 2, outward))[1:]:
        reach = far * rim(way, cut)
        points += np.column_stack([reach * np.cos(way), crown_of(np.full(around, far), way, cut), reach * np.sin(way)]).tolist()
        places += np.column_stack([0.5 + 0.34 * reach * np.cos(way), 0.5 + 0.34 * reach * np.sin(way)]).tolist()
    points += [(0.96 * x, -1.2, 0.96 * z) for x, _, z in points[-around:]]
    places += [(0.5 + 1.25 * (u - 0.5), 0.5 + 1.25 * (v - 0.5)) for u, v in places[-around:]]
    corners = [each for at in range(around) for each in (0, 1 + (at + 1) % around, 1 + at)]
    for ring in range(outward - 1):
        for at in range(around):
            a, b = 1 + ring * around + at, 1 + ring * around + (at + 1) % around
            corners += [a, b, a + around, b, b + around, a + around]
    return Mesh.triangles(points, corners, uvs=places)


def path(points, tension=0.5):
    return curves.curve([(x, 0, z) for x, z in points], tension=tension)


WALK = (1.75, 6.3), (1.15, 4.6), (0.35, 3.0), (0.55, 1.4), (1.35, 0.1), (1.3, -1.3), (2.6, -2.5), (4.6, -2.75)


@lru_cache
def stones_along(walk, clear=0.09) -> tuple[Stone, ...]:
    """Stones set down one after another along a walk, two small to a large one, none of them touching."""
    chance = np.random.default_rng(21)
    way, at, laid = path(walk), 0.0, []
    while True:
        large = len(laid) % 3 == 1
        wide, deep = (chance.uniform(0.36, 0.43), chance.uniform(0.25, 0.30)) if large else (chance.uniform(0.22, 0.29), chance.uniform(0.17, 0.21))
        at += deep + (laid[-1].deep + clear + chance.uniform(0, 0.06) if laid else 0)
        if at > way.length() - 0.3:
            return tuple(laid)
        place = curves.on_curve(way, at)
        aside = (0.10 if len(laid) % 2 else -0.10) * (not large)
        x, z = place.position[0] + aside * place.right[0], place.position[2] + aside * place.right[2]
        laid.append(Stone(x, z, wide, deep, atan2(-place.forward[0], -place.forward[2]) + chance.normal(0, 0.14), int(chance.integers(4))))


@dataclass(frozen=True)
class Lie:
    """What is under a point of the garden: how high it is, which way it faces, and what it is."""

    stones: tuple[Stone, ...] = ()

    def on(self, x, z) -> np.ndarray:
        """Which stone is under each point, and -1 where none is."""
        found = np.full(len(x), -1)
        for number, stone in enumerate(self.stones):
            found[stone.across(x, z)[0] < 0.97] = number
        return found

    def height(self, x, z) -> np.ndarray:
        high = ground(x, z)
        for stone in self.stones:
            out, way = stone.across(x, z)
            base = ground(np.array([stone.x]), np.array([stone.z]))
            high = np.where(out < 1, np.maximum(high, base + stone.high * crown_of(out, way, stone.cut)), high)
        return high

    def areas(self) -> np.ndarray:
        """How much room there is on each stone, in square metres."""
        way = np.linspace(0, tau, 180, endpoint=False)
        return np.array([stone.wide * stone.deep * pi * (rim(way, stone.cut) ** 2).mean() for stone in self.stones])

    def beside(self, x, z) -> np.ndarray:
        """How far each point is from the nearest edge of a stone, as a share of the stone."""
        return np.min([np.full(len(x), np.inf), *(stone.across(x, z)[0] for stone in self.stones)], axis=0) - 1


# The tree.

TIERS = ((0.1, 2.75, -0.2, 0.75), (-0.95, 2.45, 0.1, 0.95), (1.05, 2.5, -0.35, 1.0), (0.15, 2.2, 0.85, 0.95), (-1.75, 1.95, 0.35, 0.8),
         (1.95, 2.1, 0.35, 0.95), (0.35, 2.3, -1.1, 0.85), (0.95, 1.75, 1.1, 0.7), (-0.7, 1.75, 1.0, 0.6))     # x, y, z and how wide


@lru_cache
def grown(step=0.065, near=0.115) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A maple: its joints, which joint each grew from, and how thick it is there.

    Light is held out in flat tiers. Each point of light draws the joint that is nearest to it, and is used up when a twig comes to it.
    A limb is as thick as all the twigs it carries.
    """
    chance = np.random.default_rng(11)
    light = []
    for x, y, z, wide in TIERS:
        count = int(330 * wide ** 2)
        far, way = wide * np.sqrt(chance.random(count)), chance.uniform(0, tau, count)
        light.append(np.column_stack([x + far * np.cos(way), y - 0.22 * (far / wide) ** 2 + chance.normal(0, 0.035, count), z + far * np.sin(way)]))
    light = np.concatenate(light)
    joints = [np.array((0.02 + 0.10 * sin(3.2 * t) + 0.14 * t, 1.02 * t, 0.05 * sin(4.4 * t))) for t in np.linspace(0, 1, 16)]
    joints[0] = joints[0] * (1, 0, 1)
    parent = [*range(-1, len(joints) - 1)]
    for lean in ((-0.75, 0.75, 0.15), (0.7, 0.8, -0.2), (0.12, 0.8, 0.55), (0.05, 1, -0.3)):       # the first limbs leave the trunk one by one
        from_ = 15 if lean[0] == 0.05 else 13 + int(chance.integers(2))
        way = unit(np.array(lean))
        for number in range(8):
            joints.append(joints[from_] + step * unit(way + (0, 0.35 - 0.07 * number, 0)))
            parent.append(from_)
            from_ = len(joints) - 1
    for _ in range(140):
        stand = np.array(joints)
        away = np.linalg.norm(light[:, None] - stand[None, 16:], axis=2)
        nearest = away.argmin(1) + 16
        kept = away.min(1) > near
        if not kept.any():
            break
        light, nearest = light[kept], nearest[kept]
        pulled = np.unique(nearest)
        for joint in pulled:
            way = unit(unit(light[nearest == joint] - stand[joint]).mean(0) + chance.normal(0, 0.12, 3))
            new = stand[joint] + step * way
            if np.linalg.norm(stand - new, axis=1).min() > 0.4 * step:
                joints.append(new)
                parent.append(joint)
    joints, parent = np.array(joints), np.array(parent)
    carried = np.zeros(len(joints))
    children = np.bincount(parent[1:], minlength=len(joints))
    for joint in range(len(joints) - 1, 0, -1):
        carried[joint] = carried[joint] if children[joint] else 1
        carried[parent[joint]] += carried[joint]
    thick = 0.0032 * np.maximum(carried, 1) ** (1 / 2.25)
    for _ in range(3):                          # a limb grows straighter than its twigs did
        middle = joints.copy()
        sums = np.zeros_like(joints)
        np.add.at(sums, parent[1:], joints[1:])
        inner = (children > 0) & (np.arange(len(joints)) > 0)
        middle[inner] = 0.5 * joints[inner] + 0.25 * joints[parent[inner]] + 0.25 * sums[inner] / children[inner, None]
        joints = middle
    foot = np.exp(-joints[:, 1] / 0.09) * (np.arange(len(joints)) < 16)
    return joints + TREE, parent, thick * (1 + 0.75 * foot)


@lru_cache
def limbs() -> Mesh:
    """The tree as one body: each limb a tube that begins within the one it leaves."""
    joints, parent, thick = grown()
    following, order = {}, np.argsort(-thick, kind="stable")
    for joint in order:
        if joint and parent[joint] not in following:
            following[parent[joint]] = joint    # the thickest that leaves a joint goes on, and the others start there
    heads = [0, *(joint for joint in range(1, len(joints)) if following.get(parent[joint]) != joint)]
    points, corners, places = [], [], []
    for head in heads:
        line = [head] if head == 0 else [parent[head], head]
        while line[-1] in following:
            line.append(following[line[-1]])
        if len(line) < 2:
            continue
        at, wide = joints[line], np.minimum(thick[line], thick[line[1]] * 1.15 if head else 9)
        wide[-1] *= 0.5
        along = unit(np.gradient(at, axis=0))
        aside = unit(np.cross(along, (0.31, 0.12, 1)))
        other = np.cross(along, aside)
        sides = 14 if wide[0] > 0.03 else 7 if wide[0] > 0.01 else 4
        way = np.arange(sides + 1) * tau / sides
        knots = 1 + 0.05 * np.sin(3 * way + 9 * at[:, 1:2]) * (wide[:, None] > 0.03)
        rings = at[:, None] + (wide[:, None] * knots)[..., None] * (np.cos(way)[None, :, None] * aside[:, None] + np.sin(way)[None, :, None] * other[:, None])
        first = len(points)
        points += rings.reshape(-1, 3).tolist()
        places += [(turn_ / sides, 1 - ring[1] / 3) for ring in at for turn_ in range(sides + 1)]
        for ring in range(len(line) - 1):
            for side in range(sides):
                a = first + ring * (sides + 1) + side
                corners += [a, a + 1, a + sides + 1, a + 1, a + sides + 2, a + sides + 1]
    return Mesh.triangles(points, corners, uvs=places)


def tree() -> Part:
    return one("limb", limbs(), lambda: material(color_texture=texture(BARK, 512, 1024), roughness=0.92, specular=0.3))


# Leaves.

@lru_cache
def maple_leaf() -> Mesh:
    """Seven pointed lobes and a stalk, lying in the level plane, each lobe folded along its rib and drooping to its point."""
    lobes = (-128, 0.40), (-84, 0.72), (-41, 0.94), (0, 1.0), (41, 0.94), (84, 0.72), (128, 0.40)
    points, corners = [(0.0, 0.0, 0.0)], []

    def point(way, far, fold=0.0):
        points.append((far * sin(way), fold - 0.20 * far * far, -far * cos(way)))
        return len(points) - 1

    notches = [point(radians(way), far) for way, far in ((-158, 0.13), (-106, 0.24), (-62, 0.31), (-20, 0.34), (20, 0.34), (62, 0.31), (106, 0.24), (158, 0.13))]
    for number, (way, far) in enumerate(lobes):
        left, right = notches[number], notches[number + 1]
        rib = point(radians(way), 0.5 * far, -0.045)
        tip = point(radians(way), far)
        out, back = (point(radians(way + side), 0.60 * far, 0.02) for side in (-11.5, 11.5))
        corners += [0, rib, left, 0, right, rib, left, rib, out, out, rib, tip, tip, rib, back, back, rib, right]
    stalk = [point(radians(180 + side), far, 0.02) for side, far in ((-6, 0.05), (6, 0.05), (3, 0.52))]
    corners += [stalk[0], stalk[2], stalk[1]]
    return Mesh.triangles(points, corners)


@lru_cache
def small_leaf() -> Mesh:
    """An azalea's: a pointed oval, folded."""
    return Mesh.triangles([(0, 0, 0), (-0.26, 0.09, -0.5), (0.26, 0.09, -0.5), (0, 0, -1), (0, 0, -0.5)],
                          [0, 4, 1, 0, 2, 4, 1, 4, 3, 4, 2, 3])


REDS = np.array([(0.86, 0.05, 0.06), (0.93, 0.02, 0.14), (0.66, 0.02, 0.05), (0.95, 0.24, 0.06)])


def reds(count, chance, spread=(0.72, 1.08)):
    return (REDS[chance.choice(4, count, p=(0.36, 0.28, 0.2, 0.16))] * chance.uniform(*spread, (count, 1))).clip(0, 1)


def leaf_surface():
    return material("white", roughness=0.55, specular=0.15, diffuse_transmission=0.75, double_sided=True)


def lying(at, normal, chance, spin=True, tip=0.2, lift=0.012) -> dict:
    """Leaves set down on a surface: spun about their own up, tipped a little, and then settled to it, the turns made in that order."""
    count = len(at)
    turns = turn(UP, chance.uniform(0, tau, count) if spin else np.zeros(count))
    way = chance.uniform(0, tau, count)
    turns = after(turn(np.column_stack([np.cos(way), 0 * way, np.sin(way)]), chance.normal(0, tip, count) if tip else np.zeros(count)), turns)
    return {"position": at + lift * normal, "rotation": after(settled(normal), turns)}


LEAF = 0.034, 0.056                             # how far a leaf reaches from its stalk
FALLING = 0.85                                  # metres a second


@lru_cache
def crown(each=6) -> Part:
    """Leaves on every twig that is thin enough to bear them, held level."""
    chance = np.random.default_rng(5)
    joints, _, thick = grown()
    twigs = np.repeat(joints[thick < 0.0072], each, 0)
    at = twigs + chance.normal(0, 1, twigs.shape) * (0.062, 0.024, 0.062) - (0, 0.012, 0)
    level = unit(np.column_stack([chance.normal(0, 0.28, len(at)), np.ones(len(at)), chance.normal(0.12, 0.28, len(at))]))
    return Part("leaf", maple_leaf(), leaf_surface, **lying(at, level, chance, tip=0.3), scale=(size := chance.uniform(*LEAF, len(at))),
                size=2 * size, color=reds(len(at), chance), lies_on=np.array(["twig"]))


def landed(twigs, wind, chance) -> tuple[np.ndarray, np.ndarray]:
    """Where leaves that let go of these twigs come down. The wind carries each for as long as it falls, and the wall stops it."""
    falls = twigs[:, 1] / FALLING * chance.uniform(0.75, 1.35, len(twigs))
    x = twigs[:, 0] + wind[0] * falls + chance.normal(0, 0.30, len(twigs)) * chance.gamma(2, 0.5, len(twigs))
    z = twigs[:, 2] + wind[1] * falls + chance.normal(0, 0.30, len(twigs)) * chance.gamma(2, 0.5, len(twigs))
    past = z < FOOT
    return x, np.where(past, FOOT + chance.exponential(0.07, len(twigs)), z)


def fallen(count, wind, lie: Lie, body=maple_leaf, seed=6) -> Part:
    """Leaves that are down, each from a twig of this tree."""
    chance = np.random.default_rng(seed)
    twigs = crown().position
    x, z = landed(twigs[chance.integers(len(twigs), size=count)], wind, chance)
    on = lie.on(x, z)
    heaped = 0.05 * np.exp(-(z - FOOT) / 0.10) * chance.random(count) if wind[1] < 0 else 0       # a drift is deep at the wall's foot
    at = np.column_stack([x, lie.height(x, z) + 0.010 * (on < 0) + heaped, z])
    return Part("leaf", body(), leaf_surface, **lying(at, facing(lie.height, x, z), chance, tip=0.20), scale=(size := chance.uniform(*LEAF, count)),
                size=2 * size, color=reds(count, chance, (0.6, 1.0)), lies_on=np.where(on < 0, "moss", "stone"))


class Flight:
    """Leaves that let go one after another, more of them in a gust, each on a way of its own from its twig to where it comes down.

    It lies there to the end of the lap, and then there is a leaf on the twig again.
    """

    def __init__(self, count, wind, lie: Lie, body=maple_leaf, seed=16):
        chance = np.random.default_rng(seed)
        twigs = crown()
        self.of_crown = np.isin(np.arange(len(twigs)), chance.permutation(len(twigs))[:count])         # which leaves of the crown they are
        self.leaf = twigs.rows(self.of_crown)
        self.leaf = replace(self.leaf, mesh=body())
        x, z = landed(self.leaf.position, wind, chance)
        self.on = np.where(lie.on(x, z) < 0, "moss", "stone")
        self.ground = lying(np.column_stack([x, lie.height(x, z) + 0.012, z]), facing(lie.height, x, z), chance)
        gust = chance.choice(len(GUSTS), count, p=(0.42, 0.33, 0.25))
        self.leaves = np.clip(np.array(GUSTS)[gust] + chance.normal(0, 0.055, count), 0.01, 0.80) * LAP
        self.falls = (self.leaf.position[:, 1] - self.ground["position"][:, 1]) / FALLING * chance.uniform(0.85, 1.25, count)
        self.sway, self.pace, self.tilt = chance.uniform(0, tau, count), chance.uniform(3.2, 5.5, count), chance.uniform(0.6, 1.3, count)
        self.over = chance.uniform(0.86, 0.94, count) * LAP     # when it is gone from the ground

    def at(self, time: float) -> Part:
        """Where all of them are at a moment: on a twig, in the air or down."""
        since = time % LAP - self.leaves
        share = np.clip(since / self.falls, 0, 1)[:, None]
        loose = np.minimum(1, 6 * share) * np.minimum(1, 6 * (1 - share))                         # 0 at both ends of the way
        swing = np.sin(self.pace * since + self.sway)[:, None] * loose
        aside = np.column_stack([np.cos(self.sway), 0.35 * np.abs(np.cos(self.pace * since)), np.sin(self.sway)])
        start, end = self.leaf.position, self.ground["position"]
        position = start + (end - start) * np.column_stack([share ** 1.3, share, share ** 1.3]) + 0.13 * swing * aside
        turns = self.leaf.rotation * (1 - share) + self.ground["rotation"] * np.sign((self.leaf.rotation * self.ground["rotation"]).sum(1))[:, None] * share
        rocking = turn(np.column_stack([-np.sin(self.sway), 0 * self.sway, np.cos(self.sway)]), self.tilt * swing[:, 0])
        grown_again = np.clip((time % LAP - self.over) / (0.05 * LAP), 0, 1)[:, None]
        back = grown_again[:, 0] > 0
        position = np.where(back[:, None], start, position)
        return replace(self.leaf, position=position, rotation=np.where(back[:, None], self.leaf.rotation, after(rocking, unit(turns))),
                       scale=self.leaf.scale * np.where(back[:, None], grown_again, 1),
                       lies_on=np.where(back | (since <= 0), "twig", np.where(since < self.falls, "air", self.on)))


LAP, GUSTS = 20.0, (0.18, 0.42, 0.70)           # the seconds of a round, and when in it the wind gets up


# What grows on the ground.

@lru_cache
def moss(count, lie: Lie, seed=9) -> Part:
    """Tufts, closer together toward the camera, thinning out where feet and rain wear the edge of a stone, and none under one."""
    chance = np.random.default_rng(seed)
    x, z = chance.uniform(-7, 7, 2 * count), WALL + 0.2 + 10.4 * (1 - chance.random(2 * count) ** 1.35)
    keep = (chance.random(2 * count) < np.clip(6 * lie.beside(x, z), 0, 1)) & (np.hypot(x - TREE[0], z - TREE[2]) > 0.17)
    x, z = x[keep][:count], z[keep][:count]
    count = len(x)
    tuft = Mesh.triangles([(p[0] + a, p[1], p[2] + b) for a, b, w in ((0, 0, 0), (.5, .3, 2), (-.4, .4, 4), (.1, -.5, 1)) for p in
                           ((-0.34 * cos(w), 0, -0.34 * sin(w)), (0.34 * cos(w), 0, 0.34 * sin(w)), (0.3 * sin(w), 1, 0.3 * cos(w)))], range(12))
    small = chance.uniform(0.7, 1.3, count)
    return Part("moss", tuft, lambda: material("white", roughness=1, specular=0.1, double_sided=True, diffuse_transmission=0.4),
                np.column_stack([x, ground(x, z) - 0.003, z]), turn(UP, chance.uniform(0, tau, count)),
                np.column_stack([0.013 * small, 0.014 * small, 0.013 * small]),
                (greens(x, z) * chance.uniform(0.75, 1.35, (count, 1))).clip(0, 1), 0.026 * small, np.array(["ground"]))


NAP = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let metre = uv * vec2(18.0, 12.2);
    let nap = 0.5 * noise(metre * 42.0) + 0.5 * noise(metre * 95.0);
    return vec4(sample(input0, uv).rgb * (0.30 + 0.75 * nap), 1.0);
}
"""                                             # between the tufts is shade


def greens(x, z) -> np.ndarray:
    """What colour the moss is at a place: yellower on a rise, and deep in a hollow."""
    share = np.clip(0.5 + 0.35 * waves(x, z, 1.5, 4) + 0.25 * waves(x, z, 0.35, 5), 0, 1)[..., None]
    return np.array((0.15, 0.23, 0.08)) * (1 - share) + np.array((0.37, 0.43, 0.15)) * share


@lru_cache
def earth() -> Part:
    """The ground itself, in the colour of the moss that stands on it."""
    x, z = np.meshgrid(np.linspace(-9, 9, 140), np.linspace(WALL, 8.5, 100))
    high = ground(x.ravel(), z.ravel()).reshape(x.shape)
    drawn = texture(shader(NAP, picture(greens(*np.meshgrid(np.linspace(-9, 9, 512), np.linspace(WALL, 8.5, 384))))), 4096, 2776)
    level = facing(ground, x.ravel(), z.ravel()).reshape(*x.shape, 3)
    return one("moss", Mesh.grid(np.stack([x, high, z], -1).tolist(), level.tolist()), lambda: material(color_texture=drawn, roughness=1, specular=0))


def picture(rows):
    return io.image((255 * np.clip(rows, 0, 1)).astype(np.uint8))


MOUNDS = (3.35, -1.15, 0.72, 0.62), (4.75, -2.05, 0.95, 0.80), (-4.6, -2.6, 0.95, 0.75)       # x, z, how wide and how high


def over_mounds(count, seed=12) -> tuple[np.ndarray, np.ndarray]:
    """Places over clipped mounds, evenly, and which way the mound faces at each."""
    chance = np.random.default_rng(seed)
    at, faces = [], []
    for x, z, wide, high in MOUNDS:
        up = 1 - np.arange(count) / count
        way = np.arange(count) * pi * (3 - 5 ** 0.5)
        level = np.sqrt(1 - up ** 2.6)
        ball = np.column_stack([level * np.cos(way), up, level * np.sin(way)])
        lumps = 1 + 0.035 * waves(way * 2, up * 6, 2.5, int(10 * x) % 7) + chance.normal(0, 0.018, count)
        at.append(ball * (wide, high, wide) * lumps[:, None] + (x, ground(np.array([x]), np.array([z]))[0] - 0.03, z))
        faces.append(unit(ball / (wide, high, wide)))
    return np.concatenate(at), np.concatenate(faces)


@lru_cache
def azaleas(count=8600) -> list[Part]:
    """Clipped round, so that each leaf lies nearly along the mound."""
    at, faces = over_mounds(count)
    chance = np.random.default_rng(13)
    size = chance.uniform(0.026, 0.044, len(at))
    tint = np.array((0.15, 0.24, 0.08)) * chance.uniform(0.55, 1.5, (len(at), 1)) + chance.random((len(at), 1)) ** 6 * (0.16, 0.05, 0.0)
    within = [one("mound", solids.superellipsoid((wide, high, wide), 2.3), lambda: material("#1a260f", roughness=1, specular=0),
                  (x, ground(np.array([x]), np.array([z]))[0] - 0.06, z), scale=0.97) for x, z, wide, high in MOUNDS]
    return [Part("mound", small_leaf(), lambda: material("white", roughness=0.42, specular=0.5, double_sided=True, diffuse_transmission=0.3),
                 **lying(at, faces, chance, tip=0.45, lift=0.0), scale=size, size=size, color=tint.clip(0, 1), lies_on=np.array(["mound"])), *within]


# What was built.

WORN = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * 13.0;
    let mottle = 0.4 * noise(p) + 0.3 * noise(p * 2.7 + 7.0) + 0.3 * noise(p * 9.0);
    let out = length(uv - 0.5) / 0.34;
    let trodden = smoothstep(0.95, 0.35, out + 0.5 * (mottle - 0.5));
    let damp = smoothstep(0.90, 1.12, out + 0.3 * (mottle - 0.5));
    let grey = mix(vec3(0.40, 0.39, 0.37), vec3(0.66, 0.64, 0.60), trodden) * (0.62 + 0.7 * mottle) * (0.88 + 0.24 * noise(p * 26.0));
    let fleck = smoothstep(0.66, 0.74, noise(p * 0.9 + 31.0)) * 0.4;
    return vec4(mix(mix(grey, vec3(0.62, 0.64, 0.52), fleck), vec3(0.13, 0.16, 0.08), damp), 1.0);
}
""")                                            # a stone from above: paler where feet go, damp and green round its foot

HEWN = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * 13.0;
    let pit = smoothstep(0.62, 0.80, noise(p * 6.0 + 3.0));
    return vec4(vec3(0.45 * noise(p * 1.6) + 0.30 * noise(p * 5.0) + 0.25 * noise(p * 17.0) - 0.3 * pit), 1.0);
}
""")                                            # how high its grain stands

RAIN = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let metre = uv * vec2(15.6, 1.62);
    let grain = 0.5 * noise(metre * 26.0) + 0.5 * noise(metre * 70.0);
    let patch_ = 0.6 * noise(metre * vec2(1.1, 1.7)) + 0.4 * noise(metre * vec2(3.0, 4.0) + 9.0);
    let long = 0.25 + 1.1 * noise(vec2(metre.x * 5.0, 2.0)) * noise(vec2(metre.x * 1.3, 8.0));
    let run = smoothstep(0.42, 0.75, 0.6 * noise(vec2(metre.x * 16.0, metre.y * 0.5)) + 0.4 * noise(vec2(metre.x * 43.0, metre.y)));
    let streak = run * smoothstep(long, 0.0, uv.y);
    let splash = smoothstep(0.74, 1.0, uv.y + 0.14 * (noise(metre * vec2(5.0, 3.0)) - 0.5) + 0.05 * (noise(metre * 24.0) - 0.5));
    let eaves = smoothstep(0.16, 0.0, uv.y + 0.08 * noise(metre * vec2(4.0, 1.0)));
    let wet = clamp(0.50 * streak + 0.62 * splash + 0.40 * eaves + 0.16 * smoothstep(0.45, 0.8, patch_), 0.0, 1.0);
    return vec4(mix(params.dry.rgb * (0.96 + 0.06 * grain), params.wet.rgb, wet), 1.0);
}
"""                                             # down from the eaves in runs, and up from the ground where it splashed
BARK = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = vec2(uv.x * 6.0, uv.y * 40.0);
    let ridge = 0.6 * noise(p * vec2(3.0, 1.0)) + 0.4 * noise(p * vec2(7.0, 3.0));
    let lichen = smoothstep(0.58, 0.66, 0.7 * noise(p * vec2(0.8, 1.3) + 9.0) + 0.3 * noise(p * 4.0));
    let base = mix(vec3(0.115, 0.095, 0.085), vec3(0.30, 0.26, 0.23), ridge);
    return vec4(mix(base, vec3(0.50, 0.53, 0.44), 0.55 * lichen), 1.0);
}
""")


CHARRED = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = vec2(uv.x * 22.0, uv.y * 9.0);
    let grain = 0.6 * noise(p * vec2(1.0, 0.35)) + 0.4 * noise(p * vec2(2.7, 1.1) + 4.0);
    let crack = smoothstep(0.62, 0.70, noise(p * vec2(0.9, 1.4) + 20.0));
    let ash = smoothstep(0.55, 0.85, noise(p * vec2(0.5, 0.6) + 8.0));
    return vec4(mix(mix(vec3(0.075, 0.060, 0.052), vec3(0.24, 0.20, 0.17), grain * grain), vec3(0.34, 0.33, 0.31), 0.35 * ash) * (1.0 - 0.7 * crack), 1.0);
}
""")                                            # burnt so that it does not rot: black, split along its grain, with some ash left on it


def stone_parts(stones: tuple[Stone, ...]) -> list[Part]:
    """The stones, by the four cuts there are."""
    parts = []
    for cut in range(4):
        of = [stone for stone in stones if stone.cut == cut]
        if of:
            x, z, wide, deep, way = np.array([(each.x, each.z, each.wide, each.deep, each.turned) for each in of]).T
            parts.append(Part("stone", stone_mesh(cut), lambda: material(color_texture=texture(WORN, 512, 512), normal_texture=texture(normal(HEWN, depth=7), 512, 512),
                                                                        roughness=0.8, specular=0.4),
                              np.column_stack([x, ground(x, z), z]), turn(UP, way), np.column_stack([wide, np.full(len(x), of[0].high), deep]),
                              size=2 * np.maximum(wide, deep), lies_on=np.array(["ground"])))
    return parts


HIGH = 1.62                                     # the wall, up to its roof
PITCH = 0.172                                   # from one row of tiles to the next
SLOPE = radians(27)


def footing() -> Part:
    """Cut stones laid end to end under the plaster, no two of one length or quite one height."""
    chance = np.random.default_rng(17)
    long = chance.uniform(0.34, 0.78, 40)
    ends = np.cumsum(long)
    long, x = long[ends < 15.6], (ends - long / 2)[ends < 15.6] - 7.8
    tint = np.array((0.50, 0.49, 0.45)) * chance.uniform(0.72, 1.18, (len(x), 1))
    return Part("wall", solids.superellipsoid((0.5, 0.5, 0.5), 9), lambda: material(normal_texture=texture(normal(HEWN, depth=6), 512, 512), roughness=0.9),
                np.column_stack([x, 0.05 + chance.uniform(0, 0.012, len(x)), np.full(len(x), WALL)]), turn(UP, chance.normal(0, 0.006, len(x))),
                np.column_stack([long - 0.010, np.full(len(x), 0.19), np.full(len(x), 0.43)]), tint, long)


@lru_cache
def wall() -> list[Part]:
    """Plaster on a footing of cut stone, under a roof of two sorts of tile. The same rain is in the plaster's colour and in how rough it is."""
    size = 2048, 256
    plaster = dict(color_texture=texture(shader(RAIN, dry="#ece4d3", wet="#8f8674"), *size),
                   roughness_texture=texture(shader(RAIN, dry="white", wet="#6a6a6a"), *size))
    x = np.arange(-7.6, 7.6, PITCH)
    both = np.concatenate([x, x])
    side = np.repeat((1.0, -1.0), len(x))
    away = 0.27
    lean = after(turn(UP, np.where(side > 0, 0, pi)), turn((1, 0, 0), np.full(len(both), SLOPE)))
    middle = np.column_stack([both, np.full(len(both), HIGH + 0.27), WALL + side * away])
    down = turned(lean, np.array((0.0, 0.0, 1.0)))
    square = turned(lean, UP)
    slate = lambda: material("#565a61", roughness=0.42, specular=0.7)
    parts = [
        one("wall", block(15.6, HIGH, 0.34), lambda: material(**plaster), (0, HIGH / 2, WALL)),
        footing(),
        one("wall", block(15.6, 0.09, 0.44), lambda: material("#3a2d23", roughness=0.8), (0, HIGH + 0.03, WALL)),
        *(one("tile", block(15.6, 0.022, 0.62), slate, (0, HIGH + 0.245, WALL + way * away), turn((1, 0, 0), way * SLOPE)) for way in (-1, 1)),
        Part("tile", half_pipe(0.048, 0.60), slate, middle, lean, size=np.array([0.6]), lies_on=np.array(["wall"]),
             color=np.array((0.33, 0.35, 0.38)) * np.random.default_rng(3).uniform(0.75, 1.25, (len(both), 1))),
        Part("tile", CAP, slate, middle + 0.30 * down + 0.012 * square,
             after(lean, turn((1, 0, 0), np.full(len(both), pi / 2))), size=np.array([0.1]), lies_on=np.array(["wall"]),
             color=np.full((len(both), 3), (0.42, 0.44, 0.47))),
        *(one("tile", half_pipe(wide, 15.6), slate, (0, HIGH + 0.40 + up, WALL), turn(UP, pi / 2)) for wide, up in ((0.12, -0.02), (0.075, 0.075))),
    ]
    return parts


def block(width, height, depth) -> Mesh:
    """A box whose drawing stands upright on each of its walls."""
    corners = np.array([(-1, 1), (1, 1), (1, -1), (-1, -1)]) / 2
    points, places = [], []
    for quarter in range(4):
        turned_by = turn(UP, quarter * pi / 2)
        wide, deep = (width, depth) if quarter % 2 == 0 else (depth, width)
        points += [turned(turned_by, np.array((a * wide, b * height, deep / 2))) for a, b in corners]
        places += [(a + 0.5, 0.5 - b) for a, b in corners]
    for up in (1, -1):
        points += [np.array((a * width, up * height / 2, -up * b * depth)) for a, b in corners]
        places += [(a + 0.5, 0.5 - b) for a, b in corners]
    return Mesh.triangles([tuple(np.ravel(point)) for point in points], [at + each for at in range(0, 24, 4) for each in (0, 2, 1, 0, 3, 2)], uvs=places)


@lru_cache
def half_pipe(radius, long, around=10) -> Mesh:
    """A round tile: half a tube lying along z."""
    way = np.linspace(0, pi, around + 1)
    return Mesh.grid([[(radius * cos(a), radius * sin(a), z) for a in way[::-1]] for z in (long / 2, -long / 2)][::-1])


POST = 0.43                                     # how high a post stands
RAIL = 0.62                                     # how far to each side of the walk a post stands
POSTS = 8                                       # to a side, as many as there is room for


@lru_cache
def post_places(walk) -> np.ndarray:
    """Where a post may stand, from the wall toward you, by turns to the left of the walk and to the right.

    They count something, so they stand along that stretch of the walk on which the lens has both of a pair from head to foot."""
    way = path(walk)

    def pairs(places) -> np.ndarray:
        at = np.array([np.array(place.position) + side * RAIL * np.array(place.right) for place in places for side in (-1, 1)])
        return at + ground(at[:, 0], at[:, 2])[:, None] * UP

    tried = curves.along(way, 200)
    whole = [EYE.frames(pairs(tried) + up * UP, SHAPE, room=-0.06).reshape(-1, 2).all(1) for up in (0, POST)]
    seen = np.flatnonzero(whole[0] & whole[1]) * way.length() / (len(tried) - 1)
    return pairs(curves.along(way, POSTS, start=seen[0], end=min(seen[-1], way.length() - 2.3)))[::-1]


def twine():
    return material("#a98a5c", roughness=0.9)


def tally(leaves: int, each: int, walk=WALK) -> list[Part]:
    """A charred post for every so many leaves that are down, and a rope that is wound twice round those that stand."""
    at = post_places(walk)[:leaves // each]
    parts = [Part("post", STAKE, lambda: material(color_texture=texture(CHARRED, 256, 256), roughness=0.8, specular=0.35),
                  at + 0.2 * UP, turn(UP, 2.4 * np.arange(len(at))), size=np.array([0.46])),
             Part("rope", COIL, twine, np.concatenate([at + (0.35 + up) * UP for up in (-0.013, 0.004)]),
                  turn((1, 0, 0), np.full(2 * len(at), 0.14)))] if len(at) else []
    for side in (at[::2], at[1::2]):
        if len(side) > 1:
            tied = side + 0.35 * UP
            line = np.concatenate([[a, a * 0.75 + b * 0.25 - 0.075 * UP, (a + b) / 2 - 0.10 * UP, a * 0.25 + b * 0.75 - 0.075 * UP] for a, b in zip(tied, tied[1:])] + [tied[-1:]])
            parts.append(one("rope", curves.tube(curves.curve([*map(tuple, line)]), 0.009), twine))
    return parts


# The light. The sun is said once: it is a lamp, and a bright place in the sky that everything is lit by and that whatever is smooth mirrors.

SUN = 0.62, -0.66, 0.60                         # the way its light goes
AIR = "#eae7e0"                                 # what is behind everything

SKY = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let up = cos(uv.y * 3.14159265);
    let around = uv.x * 6.2831853;
    let way = vec3(sin(around) * sin(uv.y * 3.14159265), up, -cos(around) * sin(uv.y * 3.14159265));
    let near = max(dot(way, normalize(-params.sun)), 0.0);
    var light = mix(vec3(0.82, 0.80, 0.75), vec3(0.60, 0.65, 0.71), smoothstep(0.0, 0.9, up));
    light = light + vec3(0.34, 0.27, 0.16) * pow(near, 6.0) + vec3(1.0, 0.92, 0.75) * pow(near, 220.0);
    let ragged = 0.6 * noise(vec2(around * 9.0, 3.0)) + 0.4 * noise(vec2(around * 31.0, up * 40.0));
    let round = mix(vec3(0.045, 0.055, 0.030), vec3(0.34, 0.32, 0.27), smoothstep(-0.25, -0.6, way.z));
    light = mix(light, round, smoothstep(0.03, -0.03, up - mix(0.20 + 0.26 * ragged, 0.17, smoothstep(-0.25, -0.6, way.z))));
    let under = mix(vec3(0.20, 0.20, 0.13), vec3(0.09, 0.10, 0.05), smoothstep(0.0, -0.5, up));
    return vec4(mix(under, light, smoothstep(-0.02, 0.02, up)), 1.0);
}
"""                                             # trees stand round the garden, and on one side its wall: what is smooth has something dark to mirror


def sky(sun=SUN):
    return texture(shader(SKY, sun=sun), 1024, 512)


# What is far off.

HILLS = (("#d6d8d6", -44, 8.6, 21.0, 35), ("#c9cec9", -31, 5.1, 13.0, 31), ("#b7bfb5", -20, 3.1, 8.0, 52))      # colour, how far back, how high, how long a hill is, and which
MIST = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4(mix(params.hill.rgb, params.air.rgb, smoothstep(0.05, 0.75, uv.y + 0.10 * (noise(uv * vec2(9.0, 3.0)) - 0.5))), 1.0);
}
"""                                             # each stands in the mist of the valley before it


@lru_cache
def hills() -> list[Part]:
    """What lies beyond the wall, as a brush would have it: three washes, the farther the paler, each let run out to its foot."""
    x = np.linspace(-60, 60, 900)
    parts = []
    for color, z, high, long, seed in HILLS:
        top = high * (1 + 0.30 * waves(x, 0 * x, long, seed) + 0.030 * waves(x, 0 * x, long / 6, seed + 1))
        parts.append(one("hill", Mesh.grid([[(a, b, z) for a, b in zip(x, top)], [(a, -1, z) for a in x]]),
                         lambda color=color: material(color_texture=texture(shader(MIST, hill=color, air=AIR), 1024, 256), unlit=True)))
    return parts


# All of it.

LEAVES, LOOSE, WIND, PER_POST, TUFTS = 5900, 1500, (0.62, 0.10), 500, 150_000


def garden(moment: float | None = 0.0, walk=WALK, leaves=LEAVES, loose=LOOSE, wind=WIND, body=maple_leaf, tufts=TUFTS) -> dict[str, list[Part]]:
    """The set as it is at a moment, by the names its parts go by. With no moment the loose leaves, which move, and the posts, which
    are counted from those that are down, are left for whoever shows them."""
    stones = stones_along(walk)
    lie = Lie(stones)
    flight = Flight(loose, wind, lie, body)
    parts = {"tree": [tree()],
             "crown": [replace(crown(), mesh=body()).rows(~flight.of_crown)], "fallen": [fallen(leaves, wind, lie, body)],
             "stones": stone_parts(stones), "moss": [moss(tufts, lie), earth()], "mounds": azaleas(), "wall": wall(), "hills": hills()}
    if moment is not None:
        parts["loose"] = [flight.at(moment)]
        parts["posts"] = tally(down(parts), PER_POST, walk)
    return parts


def down(parts: dict[str, list[Part]]) -> int:
    """How many leaves are on the ground."""
    return sum(int(np.isin(part.lies_on, ("moss", "stone")).sum()) for part in (*parts["fallen"], *parts.get("loose", ())))
