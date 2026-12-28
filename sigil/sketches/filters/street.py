"""A street at night, built once and photographed: its light, how near each part of it is, and pieces of it cut out.

The picture is kept as light, where 1 is what a screen shows as white and a lamp is many times that. What a filter is given is a
development of it, which stops at white.
"""

import gc
from collections.abc import Callable
from dataclasses import dataclass, replace
from math import atan2, cos, hypot, pi, radians, sin, tan

import numpy as np

from sigil import Gradient, Graphics, Image, Path, Session, kit, sketch
from sigil.compositor import shader, stack
from sigil.elements import box
from sigil.world import (
    camera, cuboid, cylinder, lathe, material, plane, point_light, rect_light, scene, sphere, spot_light, texture,
)

WIDTH, HEIGHT, DENSITY = 1360, 640, 2           # the picture in units, and how many pixels to a unit
EYE, TOWARD, LENS = (0.35, 1.55, 2.2), (-0.1, 1.9, -12.0), 34.0
UNIT = 998                                      # the exposure at which light is stated so that white is 1
NEAREST = 3.0                                   # how far off is as near as the map of nearness goes: white there, and grey as 1 / distance
SHORT = 6                                       # the shorter take, in stops under the first: at so few a globe is no longer white

WARM, SODIUM, NEON, CYAN = "#ffdba6", "#ffc583", "#ff4a30", "#7fe9ff"
IRON = dict(roughness=0.38, metallic=0.7)
# Where the globes hang along the street, and how many times as bright as white each thing is that gives light.
LAMPS = [(-3.1, -6), (-3.1, -16), (-3.1, -26), (-3.1, -36), (3.1, -11), (3.1, -21), (3.1, -31)]
GLOBE, TUBE, DIGITS, BOARD, PANES = 26.0, 7.0, 2.4, 3.0, 1.15
GLOBE_RADIUS = 0.19                             # of the ball itself, in metres


@dataclass(frozen=True)
class Place:
    """Something in the street that is spoken of: where it is, and how far from the eye."""

    name: str
    at: tuple[float, float, float]

    @property
    def distance(self) -> float:
        return EYE[2] - self.at[2]

    @property
    def seen(self) -> tuple[float, float]:
        return seen_at(*self.at)


GLOBE_RIGHT = Place("the globe", (2.4, 3.4, -11))
SIGN_AT = Place("the sign", (2.75, 3.95, -9.5))
CLOCK_AT = Place("the clock", (2.75, 2.17, -9.45))
BILL_AT = Place("the bill", (3.55, 1.52, -8.2))
OPEN_AT = Place("the café", (3.82, 2.75, -6.4))
BOLLARD = Place("the bollard", (-1.5, 0.75, -1.4))
WINDOW_AT = Place("the far window", (0.35, 5.0, -52))
GLOBE_LEFT = Place("the near globe", (-2.4, 3.4, -6))
GLOBE_FAR = Place("a far globe", (2.4, 3.4, -31))


def looking() -> np.ndarray:
    """The way to the right, the way up and the way ahead of the camera, as rows."""
    ahead = np.subtract(TOWARD, EYE)
    ahead /= np.linalg.norm(ahead)
    right = np.cross(ahead, (0, 1, 0))
    right /= np.linalg.norm(right)
    return np.stack([right, np.cross(right, ahead), ahead])


AXES, FOCAL = looking(), HEIGHT / 2 / tan(radians(LENS / 2))


def seen_at(x: float, y: float, z: float) -> tuple[float, float]:
    """Where in the picture a place of the street is, in units."""
    across, up, ahead = AXES @ np.subtract((x, y, z), EYE)
    return WIDTH / 2 + FOCAL * across / ahead, HEIGHT / 2 - FOCAL * up / ahead


def decoded(shown: np.ndarray) -> np.ndarray:
    return np.where(shown <= 0.04045, shown / 12.92, ((shown + 0.055) / 1.055) ** 2.4)


def encoded(light: np.ndarray) -> np.ndarray:
    return np.where(light <= 0.0031308, 12.92 * light, 1.055 * np.maximum(light, 1e-9) ** (1 / 2.4) - 0.055)


def picture(shown: np.ndarray) -> Image:
    """Rows of pixels, each three numbers from 0 to 1, as an image."""
    height, width, _ = shown.shape
    whole = np.full((height, width, 4), 255, np.uint8)
    whole[..., :3] = np.clip(shown * 255 + 0.5, 0, 255)
    return Image.from_rgba8(width, height, whole.tobytes())


def developed(light: np.ndarray, stops: float = 0) -> Image:
    """The picture that light leaves at an exposure: whatever is brighter than white is white."""
    return picture(encoded(np.clip(light * 2.0 ** stops, 0, 1)))


# What the things of the street wear. Lengths in these drawings are centimetres.

LONG, HIGH = 2400, 1200

BRICK = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * vec2<f32>(2400.0, 1200.0);
    let course = floor(p.y / 7.5);
    let along = p.x / 22.5 + 0.5 * (course % 2.0);
    let brick = vec2<f32>(floor(along), course);
    let from_edge = min(min(fract(along), 1.0 - fract(along)) * 22.5, min(fract(p.y / 7.5), 1.0 - fract(p.y / 7.5)) * 7.5);
    let clay = smoothstep(0.3, 0.8, from_edge);
    let soot = 0.55 + 0.45 * noise(p / vec2<f32>(140.0, 420.0) + params.seed);
    let tone = (0.72 + 0.5 * chance(brick + params.seed)) * soot * (0.86 + 0.28 * noise(p / 3.0));
    if (params.relief > 0.5) { return vec4<f32>(vec3<f32>(clay * (0.7 + 0.3 * chance(brick + 3.0))), 1.0); }
    let color = mix(vec3<f32>(0.20, 0.185, 0.17), params.clay.rgb, clay) * tone;
    return vec4<f32>(color, 1.0);
}
"""

# The ground, in metres: setts in courses across the street, a smoother flag at each side, and water where it lies low.
GROUND = """
const SIZE = vec2<f32>(9.2, 60.0);
fn water(p: vec2<f32>) -> f32 {
    let low = 0.58 * noise(p * vec2<f32>(0.75, 0.42) + 3.0) + 0.30 * noise(p * 1.7 + 9.0) + 0.12 * noise(p * 6.0);
    let gutter = 0.16 * smoothstep(0.5, 0.0, abs(p.x - 3.0)) + 0.16 * smoothstep(0.5, 0.0, abs(p.x - 6.7));
    return smoothstep(0.50, 0.58, low + gutter);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * SIZE;
    let paved = step(p.x, 2.85) + step(6.85, p.x);
    let sett = select(vec2<f32>(5.5, 9.0), vec2<f32>(1.3, 1.6), paved > 0.5);
    let row = floor(p.y * sett.y);
    let at = vec2<f32>(p.x * sett.x + 0.5 * (row % 2.0), p.y * sett.y);
    let edge = min(min(fract(at.x), 1.0 - fract(at.x)) / sett.x, min(fract(at.y), 1.0 - fract(at.y)) / sett.y);
    let stone = smoothstep(0.004, 0.016, edge);
    let wet = water(p);
    if (params.part < 0.5) {
        let tone = mix(0.05, 0.17, stone) * (0.7 + 0.6 * chance(floor(at))) * mix(1.0, 0.35, wet);
        return vec4<f32>(vec3<f32>(tone, tone * 1.02, tone * 1.08), 1.0);
    }
    if (params.part < 1.5) { return vec4<f32>(vec3<f32>(mix(mix(0.62, 0.40, stone) + 0.12 * chance(floor(at) + 5.0), 0.12, wet)), 1.0); }
    if (params.part < 2.5) { return vec4<f32>(vec3<f32>(mix(stone, 0.55, wet)), 1.0); }
    return vec4<f32>(vec3<f32>(wet), 1.0);
}
"""

# One over the distance along a surface that runs away from the eye, from one of its ends to the other.
NEARNESS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let away = mix(params.from_, params.to_, select(uv.x, uv.y, params.down > 0.5));
    return vec4<f32>(vec3<f32>(clamp(params.nearest / max(away, 0.01), 0.0, 1.0)), 1.0);
}
"""


@dataclass(frozen=True)
class Opening:
    """A window or a door of a front: its middle and its foot from the left end and the ground, in centimetres."""

    at: float
    foot: float
    width: float
    height: float
    kind: str = "dark"                          # or "lit", "shop", "door"


def pane(glow: Graphics, x: float, y: float, width: float, height: float, chance: np.random.Generator, shop: bool) -> None:
    """A lit room behind glass: brightest under its lamp, with curtains, or with shelves where it is a shop."""
    with glow.layer(clip=Path.rect(x, y, width, height)):
        glow.fill(Gradient.linear(0, y, 0, y + height, [("#ffcf8c", 0), ("#c97f3a", 1)]))
        glow.rect(x, y, width, height)
        lamp = x + width * chance.uniform(0.35, 0.65)
        reach = width * (0.42 if shop else 0.9)
        glow.fill(Gradient.radial(lamp, y + height * 0.2, reach, [("#fff6e2", 0), ("#ffe3b0e0", 0.12), ("#ffd79a55", 0.5), ("#ffd79a00", 1)]))
        glow.circle(lamp, y + height * 0.2, reach)
        if shop:
            for shelf in (0.52, 0.76):
                glow.fill("#4a2611")
                glow.rect(x, y + height * shelf, width, 3)
                for left in np.arange(x + 6, x + width - 8, 11):
                    tall = chance.uniform(10, 26)
                    glow.fill(("#5a2e14", "#8a4b22", "#d8954e", "#3a2414")[chance.integers(4)])
                    glow.rect(left, y + height * shelf - tall, chance.uniform(4, 8), tall, 2)
        else:
            glow.fill("#9a5524cc")
            for side in (x, x + width * 0.78):
                glow.rect(side, y, width * 0.22, height)


def front(openings: list[Opening], *, clay: str, seed: int, width: int = LONG, height: int = HIGH) -> dict:
    """The drawings a house front wears: its colour, what of it gives light, how rough it is, and how it is raised."""
    chance = np.random.default_rng(seed)
    wall, glow, rough, raised = (Graphics(width, height) for _ in range(4))
    for pen in (wall, glow, rough, raised):
        pen.no_stroke()
    glow.fill("#000000")
    glow.rect(0, 0, width, height)
    rough.fill("#dcdcdc")
    rough.rect(0, 0, width, height)
    ground = height

    def stone(x, y, across, down, color="#8d8577"):
        wall.fill(color)
        wall.rect(x, y, across, down)
        raised.fill("#ffffff")
        raised.rect(x, y, across, down)

    stone(0, ground - 45, width, 45, "#6d675d")
    for up, deep in ((372, 20), (740, 14), (1130, 26), (1165, 35)):
        stone(0, ground - up - deep, width, deep)
    for each in openings:
        x, y = each.at - each.width / 2, ground - each.foot - each.height
        stone(x - 12, y - 16, each.width + 24, each.height + 16 + (0 if each.kind == "door" else 10))
        wall.fill("#07080b")
        wall.rect(x, y, each.width, each.height)
        raised.fill("#000000")
        raised.rect(x, y, each.width, each.height)
        rough.fill("#1c1c1c")
        rough.rect(x, y, each.width, each.height)
        if each.kind in ("lit", "shop", "door"):
            pane(glow, x, y, each.width, each.height, chance, each.kind == "shop")
        # Glazing bars stand before the light as well as before the dark.
        across = max(2, round(each.width / 48))
        down = 3 if each.kind != "shop" else 2
        bars = [(x + each.width * part / across - 2, y, 4, each.height) for part in range(across + 1)]
        bars += [(x, y + each.height * part / down - 2, each.width, 4) for part in range(down + 1)]
        if each.kind == "door":
            bars.append((x, y + each.height * 0.62, each.width, each.height * 0.38))
        for bar in bars:
            wall.fill("#4a443b")
            wall.rect(*bar)
            glow.fill("#000000")
            glow.rect(*bar)
            rough.fill("#9a9a9a")
            rough.rect(*bar)
    bricks = dict(seed=seed, clay=clay)
    return dict(
        color_texture=texture(stack(shader(BRICK, relief=0.0, **bricks), wall), width, height, density=2),
        relief=texture(stack(shader(BRICK, relief=1.0, **bricks), raised), width, height), relief_depth=1.6, relief_shoulder=0.6,
        emissive="#ffffff", emissive_texture=texture(glow), emissive_strength=PANES / UNIT, roughness=1.0, roughness_texture=texture(rough),
    )


def storeys(chance: np.random.Generator, lit: set[int], width: int = LONG) -> list[Opening]:
    """The two upper rows of windows of a front."""
    middles = np.arange(110, width, 218)
    upper = [Opening(float(at), foot, 92, tall) for foot, tall in ((455, 190), (800, 170)) for at in middles]
    return [Opening(each.at, each.foot, each.width, each.height, "lit" if number in lit else "dark") for number, each in enumerate(upper)]


def left_front() -> dict:
    """The left side. Its drawing begins at the near end, two metres before the lens."""
    ground = [Opening(860, 60, 300, 235, "shop"), Opening(1095, 14, 95, 245, "door")]
    ground += [Opening(at, 100, 95, 190, kind) for at, kind in ((560, "dark"), (1330, "dark"), (1560, "dark"), (1790, "lit"), (2020, "dark"), (2250, "dark"))]
    return front(ground + storeys(np.random.default_rng(1), {5, 8, 14}), clay="#8a5138", seed=3)


def right_front() -> dict:
    """The right side, whose drawing ends at the near end."""
    ground = [Opening(LONG - 640, 60, 190, 235, "shop"), Opening(LONG - 865, 14, 100, 250, "door")]
    ground += [Opening(LONG - at, 100, 95, 190, kind) for at, kind in ((1330, "dark"), (1560, "lit"), (1790, "dark"), (2020, "dark"), (2250, "dark"))]
    return front(ground + storeys(np.random.default_rng(2), {2, 6, 15}), clay="#7d5542", seed=8)


def end_front() -> dict:
    ground = [Opening(at, 100, 95, 190) for at in (110, 330, 760, 980)] + [Opening(545, 14, 130, 255)]
    middle = [Opening(at, 455, 92, 190, "lit" if at == 635 else "dark") for at in (110, 285, 460, 635, 810, 985)]
    return front(ground + middle, clay="#6a5348", seed=5, width=1100, height=800)


# Drawings of what gives light, which are worn by the set and stand by themselves as well.

LETTERS = {                                     # each letter as tubes, in a square a hundred on a side
    "H": [[(12, 4), (12, 96)], [(88, 4), (88, 96)], [(20, 50), (80, 50)]],
    "O": [[(50 + 38 * cos(turn), 50 + 46 * sin(turn)) for turn in np.linspace(1.72, 1.72 + 2 * pi - 0.22, 40)]],
    "T": [[(6, 5), (94, 5)], [(50, 13), (50, 96)]],
    "E": [[(88, 5), (14, 5), (14, 95), (88, 95)], [(22, 50), (76, 50)]],
    "L": [[(14, 4), (14, 95), (88, 95)]],
}


def tubes(word: str, size: float, gap: float, *, color, width: float, room: float = 14, down: bool = True) -> Graphics:
    """A word in glass tubes, down a board or along a line, with so much clear room round it."""
    step = size + gap
    along = step * len(word) - gap
    pen = Graphics(size + 2 * room, along + 2 * room) if down else Graphics(along + 2 * room, size + 2 * room)
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_linecap("round")
    pen.stroke_linejoin("round")
    for number, letter in enumerate(word):
        x, y = (room, room + number * step) if down else (room + number * step, room)
        for tube in LETTERS[letter]:
            pen.path(bent([(x + across * size / 100, y + deep * size / 100) for across, deep in tube]))
    return pen


def bent(points: list[tuple[float, float]]):
    path = Path()
    path.move_to(*points[0])
    for point in points[1:]:
        path.line_to(*point)
    return path


def sign_drawing(*, letters_only: bool = False) -> Graphics:
    """The sign as it hangs in the street, a board of 62 by 290 with the word down it."""
    pen = Graphics(62, 290)
    pen.no_stroke()
    if not letters_only:
        pen.fill("#17100f")
        pen.rect(0, 0, 62, 290, 5)
        pen.no_fill()
        pen.stroke("#3b2620")
        pen.stroke_width(2)
        pen.rect(3, 3, 56, 284, 3)
    word = tubes("HOTEL", 38, 15, color=NEON if letters_only else "#4a130c", width=3.4 if letters_only else 7)
    pen.image(word, 31 - word.width / 2, 145 - word.height / 2, word.width, word.height)
    return pen


def clock_drawing(*, digits_only: bool = False, width: float = 84, height: float = 34) -> Graphics:
    pen = Graphics(width, height)
    if not digits_only:
        pen.no_stroke()
        pen.fill("#0a0d10")
        pen.rect(0, 0, width, height, 4)
    pen.no_stroke()
    pen.fill(CYAN)
    pen.text_align("center", "middle")
    pen.text_style(font_family=kit.SANS, font_size=height * 0.82, font_weight=300, letter_spacing=height * 0.02)
    pen.text("23:47", width / 2, height / 2 + height * 0.02)
    return pen


def open_drawing(*, light: bool = False, width: float = 96, height: float = 40) -> Graphics:
    """A lozenge lit all over, with dark letters on it."""
    pen = Graphics(width, height)
    pen.no_stroke()
    pen.fill("#ffab4a" if light else "#6b4a28")
    pen.rect(1, 1, width - 2, height - 2, height / 2)
    pen.fill("#1e0f04" if not light else "#000000")
    pen.text_align("center", "middle")
    pen.text_style(font_family=kit.SANS, font_size=height * 0.52, font_weight=700, letter_spacing=height * 0.07)
    pen.text("OPEN", width / 2 + height * 0.035, height / 2 + height * 0.02)
    return pen


TRAMS = [("Harbour", 12), ("Fish market", 17), ("St Olave's", 22), ("Gasworks", 9), ("Ropewalk", 26), ("Custom house", 14), ("Last car", 41)]


def bill_drawing(width: float = 90, height: float = 126) -> Graphics:
    """A white bill of the night trams, in fine rules and small figures."""
    pen, unit = Graphics(width, height), width / 90
    pen.no_stroke()
    pen.fill("#f6f3ea")
    pen.rect(0, 0, width, height)
    pen.fill("#15130f")
    pen.text_style(font_family=kit.SANS, font_size=12.5 * unit, font_weight=700, letter_spacing=-0.3 * unit)
    pen.text("Night trams", 7 * unit, 17 * unit)
    pen.rect(7 * unit, 22 * unit, width - 14 * unit, 1.6 * unit)
    for number, (place, first) in enumerate(TRAMS):
        y = 34 * unit + number * 12.4 * unit
        pen.text_style(font_family=kit.SANS, font_size=5.4 * unit, font_weight=500, letter_spacing=0)
        pen.text_align("left")
        pen.text(place, 7 * unit, y)
        pen.text_align("right")
        pen.text(f"23.{first:02}  0.{(first + 20) % 60:02}", width - 7 * unit, y)
        pen.rect(7 * unit, y + 3.8 * unit, width - 14 * unit, 0.35 * unit)
    for number in range(9):
        pen.rect(7 * unit + number * 1.6 * unit, height - 6.4 * unit, 0.8 * unit, 3 * unit)
    return pen


# The set.

class Wearing:
    """What each thing of the set is seen in: its own colours, or the grey of how near it is."""

    def __init__(self, near: bool):
        self.near = near

    def __call__(self, z: float, color="#ffffff", **said):
        if self.near:
            grey = encoded_grey(NEAREST / (EYE[2] - z))
            return material(grey, unlit=True, double_sided=said.get("double_sided", False))
        return material(color, **said)

    def along(self, start: float, end: float, *, down: bool = False, **said):
        """What runs away from the eye, from one place to another along the street."""
        if self.near:
            ramp = shader(NEARNESS, nearest=NEAREST, from_=EYE[2] - start, to_=EYE[2] - end, down=float(down))
            return material("#ffffff", unlit=True, color_texture=texture(ramp, 2048 if not down else 8, 8 if not down else 2048))
        return material("#ffffff", **said)


def encoded_grey(share: float) -> str:
    level = round(255 * min(share, 1))
    return f"#{level:02x}{level:02x}{level:02x}"


def post(wear: Wearing, x: float, z: float) -> list:
    side = 1 if x < 0 else -1
    iron = wear(z, "#0d1012", **IRON)
    turned = [(0, 0), (0.19, 0), (0.19, 0.1), (0.15, 0.14), (0.15, 0.5), (0.10, 0.6), (0.075, 0.68), (0.1, 0.74), (0.065, 0.8), (0.05, 2.9), (0.075, 2.95),
              (0.045, 3.02), (0.04, 3.62), (0.07, 3.66), (0.03, 3.74), (0, 3.8)]
    hang = x + side * 0.7
    return [
        lathe(turned, segments=40, position=(x, 0, z), material=iron),
        cylinder(0.022, 0.72, position=(x + side * 0.35, 3.62, z), rotation=(0, 0, pi / 2), material=iron),
        rod((x, 3.3, z), (x + side * 0.42, 3.62, z), 0.014, iron),
        cylinder(0.05, 0.06, position=(hang, 3.6, z), material=iron),
        sphere(GLOBE_RADIUS, position=(hang, 3.4, z), material=wear(z, "#fff3dc", emissive=WARM, emissive_strength=GLOBE / UNIT, roughness=0.4)),
    ]


def rod(start, end, radius: float, wearing):
    """A thin cylinder from one place to another."""
    (x0, y0, z0), (x1, y1, z1) = start, end
    middle = tuple((a + b) / 2 for a, b in zip(start, end))
    across, up, deep = x1 - x0, y1 - y0, z1 - z0
    # A cylinder stands along y: the turn about x leans it toward the eye, and that about z to a side.
    return cylinder(radius, (across ** 2 + up ** 2 + deep ** 2) ** 0.5, position=middle, material=wearing,
                    rotation=(atan2(deep, hypot(across, up)), 0, -atan2(across, up)))


def bollards(wear: Wearing) -> list:
    turned = [(0, 0), (0.13, 0), (0.13, 0.1), (0.1, 0.14), (0.082, 0.2), (0.07, 0.86), (0.095, 0.9), (0.095, 0.94), (0.06, 0.975),
              *((0.1 * sin(turn), 1.12 - 0.14 * cos(turn)) for turn in np.linspace(0.65, pi, 18))]
    deep = [BOLLARD.at[2] - 2.1 * step for step in range(5)]
    made = [lathe(turned, segments=56, position=(BOLLARD.at[0], 0, z), material=wear(z, "#101316", **IRON)) for z in deep]
    for near, far in zip(deep, deep[1:]):
        share = np.linspace(0, 1, 15)
        links = np.stack([np.full(15, BOLLARD.at[0]), 0.92 - 0.27 * (1 - (2 * share - 1) ** 2), near + (far - near) * share], 1)
        made += [rod(tuple(a), tuple(b), 0.016, wear(float(a[2]), "#14181b", **IRON)) for a, b in zip(links, links[1:])]
    return made


def street(near: bool = False, ground: bool = True) -> list:
    """Every body of the street, and with ``ground`` what it stands on."""
    wear = Wearing(near)
    bodies = [post(wear, x, z) for x, z in LAMPS] + [bollards(wear)]
    left, right, end = ({}, {}, {}) if near else (left_front(), right_front(), end_front())
    for step in range(3):
        start = 2 - 24 * step
        bodies.append(plane(24, 12, position=(-4.6, 6, start - 12), rotation=(0, pi / 2, 0), material=wear.along(start, start - 24, **left)))
        bodies.append(plane(24, 12, position=(4.6, 6, start - 12), rotation=(0, -pi / 2, 0), material=wear.along(start - 24, start, **right)))
    bodies.append(plane(11, 8, position=(-0.75, 4, -52), material=wear(-52, **end)))
    bodies.append(plane(260, 130, position=(0, 40, -110), material=wear(-110, "#000000", roughness=1, specular=0, emissive="#ffffff", emissive_strength=1 / UNIT,
                                                                      emissive_texture=texture(sky()))))
    # A spire past the roofs, dark before the glow of the town.
    slate = wear(-90, "#0a0c11", roughness=1, specular=0, emissive="#1c1d2a", emissive_strength=0.7 / UNIT)
    bodies += [cuboid(3.4, 26, 3.4, position=(-4.6, 9, -90), material=slate), lathe([(1.95, 0), (0.1, 11), (0, 11.4)], segments=4, position=(-4.6, 22, -90), rotation=(0, pi / 4, 0), material=slate)]
    wire = wear(-14, "#050608", roughness=0.6)
    bodies += [cylinder(0.012, 70, position=(x, 5.5, -34), rotation=(pi / 2, 0, 0), material=wire) for x in (-0.55, 0.75)]
    # What hangs over the pavement at the right, and the bill on its board.
    x, y, z = SIGN_AT.at
    bodies.append(plane(0.62, 2.9, position=(x, y, z), material=wear(z, color_texture=texture(sign_drawing(), density=6), emissive="#ffffff", roughness=0.5,
                                                                    emissive_texture=texture(stack(sign_drawing(letters_only=True)), 62, 290, density=6), emissive_strength=TUBE / UNIT)))
    bodies += [rod((x + 0.31, up, z - 0.03), (4.6, up, z - 0.03), 0.018, wear(z, "#0c0e10", **IRON)) for up in (2.75, 5.1)]
    x, y, z = CLOCK_AT.at
    bodies.append(plane(0.84, 0.34, position=(x, y, z), material=wear(z, color_texture=texture(clock_drawing(), density=6), emissive="#ffffff", roughness=0.4,
                                                                     emissive_texture=texture(stack(clock_drawing(digits_only=True)), 84, 34, density=6), emissive_strength=DIGITS / UNIT)))
    x, y, z = OPEN_AT.at
    bodies.append(plane(0.96, 0.4, position=(x, y, z), material=lozenge(wear, z) if near else wear(z, color_texture=texture(open_drawing(), density=6), alpha_mode="blend", emissive="#ffffff", roughness=0.4,
                                                                                                 emissive_texture=texture(stack(open_drawing(light=True)), 96, 40, density=6), emissive_strength=BOARD / UNIT)))
    bodies.append(rod((x + 0.3, y + 0.26, z - 0.02), (4.6, y + 0.26, z - 0.02), 0.014, wear(z, "#0c0e10", **IRON)))
    x, y, z = BILL_AT.at
    wood = wear(z, "#241a12", roughness=0.8)
    bodies.append(plane(0.9, 1.26, position=(x, y, z), material=wear(z, color_texture=texture(bill_drawing(), density=8), roughness=1, specular=0)))
    bodies.append(cuboid(1.02, 1.38, 0.05, position=(x, y, z - 0.04), material=wood))
    bodies += [cuboid(0.06, 2.25, 0.05, position=(x + side, 1.12, z - 0.07), material=wood) for side in (-0.42, 0.42)]
    bodies += [rod((x, 2.25, z - 0.05), (x, 2.5, z + 0.4), 0.012, wear(z, "#0c0e10", **IRON)), lathe([(0.02, 0.1), (0.13, 0)], position=(x, 2.44, z + 0.42), rotation=(0.5, 0, 0), material=wear(z, "#0c0e10", double_sided=True, **IRON))]
    # Drainpipes, and the kerbs along the setts.
    bodies += [cylinder(0.055, 12, position=(4.5, 6, at), material=wear(at, "#1a1c1c", **IRON)) for at in (-7.75, -13.9, -22.0)]
    if ground:
        if not near:
            bodies += [cuboid(0.16, 0.12, 60, position=(at, 0.02, -26), material=material("#4b4a48", roughness=0.5)) for at in (-1.86, 2.3)]
        bodies.append(plane(9.2, 60, position=(0, 0, -26), rotation=(-pi / 2, 0, 0), material=wear.along(-56, 4, down=True, **worn_ground())))
    return bodies


def lozenge(wear: Wearing, z: float):
    """The board over the café in the grey of its nearness, cut to its outline."""
    grey, pen = wear(z), Graphics(96, 40)
    pen.no_stroke()
    pen.fill("#ffffff")
    pen.rect(1, 1, 94, 38, 19)
    return replace(grey, color_texture=texture(pen, density=6), alpha_mode="mask")


def ground_part(part: int):
    return texture(shader(GROUND, part=float(part)), 920, 6000)


def worn_ground() -> dict:
    return dict(color_texture=ground_part(0), roughness=1.0, roughness_texture=ground_part(1), relief=ground_part(2), relief_depth=0.9, relief_shoulder=1.0)


def sky() -> Graphics:
    pen = Graphics(256, 128)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 100, [("#0a0f1c", 0), ("#141c30", 0.55), ("#3a3440", 0.85), ("#4a3a36", 1)]))
    pen.rect(0, 0, 256, 128)
    return pen


def lights() -> list:
    lamps = []
    for x, z in LAMPS:
        hang = x + (0.7 if x < 0 else -0.7)
        lamps.append(point_light((hang, 3.4, z), intensity=150, color=SODIUM, radius=GLOBE_RADIUS, shadows=z > -17))
    x, y, z = SIGN_AT.at
    lamps.append(rect_light((x + 0.34, y, z - 0.1), (4.6, y - 0.5, z - 0.1), width=0.1, height=2.7, intensity=95, color="#ff3a22"))
    x, y, z = OPEN_AT.at
    lamps.append(rect_light((x, y, z + 0.05), (x + 0.4, y - 0.8, z + 1), width=0.9, height=0.36, intensity=26, color="#ffa648"))
    x, y, z = BILL_AT.at
    lamps.append(spot_light((x, 2.42, z + 0.44), (x, y - 0.1, z), inner_cone_angle="30deg", outer_cone_angle="62deg", intensity=58, color="#ffe9c8"))
    # The two shop fronts throw their light on the pavement.
    lamps += [rect_light((-4.5, 1.8, -6.6), (-2.4, 0, -6.6), width=3, height=2.2, intensity=60, color="#ffb765"),
              rect_light((4.5, 1.8, -4.4), (2.6, 0, -4.6), width=1.9, height=2.2, intensity=30, color="#ffb765")]
    return lamps


def view(under: bool = False):
    """The camera, or with ``under`` its image in still water: it stands as deep as the other stands high."""
    turn = -1 if under else 1
    return camera((EYE[0], turn * EYE[1], EYE[2]), (TOWARD[0], turn * TOWARD[1], TOWARD[2]), fov=f"{LENS}deg")


def beside_the_wall():
    """A camera as far back as the other, close to the left wall and lower, so that the nearest bollard stands before the bill.

    It looks straight down the street, so what is as far off by it is as far off by the other, and one map of nearness serves both.
    """
    x, y = -4.17, 1.12
    return camera((x, y, EYE[2]), (x, y, -12), fov=2 * atan2(HEIGHT, WIDTH))


def shot(made: Callable) -> np.ndarray:
    """A scene drawn once by a renderer of its own that is then let go: rows of pixels of red, green and blue, from 0 to 1."""
    @sketch(size=(WIDTH, HEIGHT))
    def one():
        return box(made())

    drawn = Session(one).frame(0).draw("device", pixel_ratio=DENSITY).image()
    pixels = np.frombuffer(drawn.rgba8(), np.uint8).reshape(drawn.height, drawn.width, 4)[..., :3] / np.float32(255)
    del drawn
    gc.collect()                                # a session is a ring of references, and keeps its renderer until those are collected
    return pixels.astype(np.float32)


def seen(bodies: Callable, *lamps, under: bool = False, through=None, exposure: float = 1, **said):
    return scene(*bodies(), *lamps, through() if through else view(under), exposure=UNIT * exposure, tonemap="none", background="#000000", samples=4,
                 **{"ambient_intensity": 0.02, "ambient_color": "#8fa8d8"} | said)


def metered(under: bool = False, through=None) -> np.ndarray:
    """The light of the street, by two exposures: what is burnt out in the longer is read from the other."""
    long, short = (decoded(shot(lambda: seen(lambda: street(ground=not under), *lights(), under=under, through=through, exposure=exposure))) for exposure in (1, 1 / 32))
    return np.where(long.max(-1, keepdims=True) < 0.9, long, short * 32).astype(np.float32)


def run_down(light: np.ndarray, reach: int) -> np.ndarray:
    """Light drawn out upward and downward, as a rough wet surface draws out what it mirrors."""
    for _ in range(2):
        summed = np.cumsum(np.pad(light, ((reach + 1, reach), (0, 0), (0, 0)), mode="edge"), axis=0, dtype=np.float64)
        light = ((summed[2 * reach + 1:] - summed[:-2 * reach - 1]) / (2 * reach + 1)).astype(np.float32)
    return light


def photographed() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The light of the street, how near each part of it is, and where water lies.

    The renderer mirrors no body in another. What stands in the water is therefore the street seen from as far under the ground as
    the eye is over it, turned over and laid on the ground as strongly as water at that slant gives it back.
    """
    direct, mirrored = metered(False), metered(True)[::-1]
    mask = lambda: [plane(9.2, 60, position=(0, 0, -26), rotation=(-pi / 2, 0, 0), material=material("#ffffff", unlit=True, color_texture=ground_part(3)))]
    dry = lambda: [plane(9.2, 60, position=(0, 0, -26), rotation=(-pi / 2, 0, 0), material=material("#ffffff", unlit=True))]
    black = lambda laid: lambda: seen(lambda: [blackened(street(near=True, ground=False)), *laid()], ambient_intensity=0)
    water, ground = shot(black(mask))[..., :1], shot(black(dry))[..., :1]
    # How steeply each row looks down, and by that how much of the light water gives back.
    rows = (np.arange(HEIGHT * DENSITY) + 0.5) / DENSITY
    slope = np.clip((rows - HEIGHT / 2) / FOCAL - AXES[2][1], 1e-4, 1)
    given_back = (0.02 + 0.98 * (1 - slope / np.sqrt(1 + slope ** 2)) ** 5).astype(np.float32)[:, None, None]
    light = direct + mirrored * water * given_back * 1.15 + run_down(mirrored, 46) * (ground - water).clip(0) * given_back * 0.42
    near, near_mirrored = shot(lambda: seen(lambda: street(near=True), ambient_intensity=0)), shot(lambda: seen(lambda: street(near=True, ground=False), under=True, ambient_intensity=0))[::-1]
    return light, np.where(water > 0.5, near_mirrored, near), water


def blackened(thing):
    """The bodies of the street as shapes with no light on them, to stand before what is to be measured."""
    if isinstance(thing, list):
        return [blackened(inner) for inner in thing]
    thing.material = material("#000000", unlit=True)
    return thing


LIGHT, NEARNESS_OF, WATER_AT = photographed()
#: What a screen can show of it, and the same at a sixty-fourth of the exposure, where a lamp is not yet white.
LONG_TAKE, SHORT_TAKE = developed(LIGHT), developed(LIGHT, -SHORT)
NEAR_MAP, WATER_MAP = picture(NEARNESS_OF), picture(np.repeat(WATER_AT, 3, axis=2))


@dataclass(frozen=True)
class Part:
    """A piece of the picture, in units, and how much more of it a filter is given on every side than is shown."""

    x: float
    y: float
    width: float
    height: float
    room: float = 60

    def of(self, rows: np.ndarray) -> np.ndarray:
        """Those pixels of a picture and of the room round them. Past its edge the picture goes on as it is at the edge."""
        across = np.arange(round((self.x - self.room) * DENSITY), round((self.x + self.width + self.room) * DENSITY))
        down = np.arange(round((self.y - self.room) * DENSITY), round((self.y + self.height + self.room) * DENSITY))
        return rows[np.clip(down, 0, rows.shape[0] - 1)[:, None], np.clip(across, 0, rows.shape[1] - 1)[None]]

    def taken(self, stops: float = 0) -> Image:
        return developed(self.of(LIGHT), stops)

    def of_a_place(self, place: Place) -> tuple[int, int]:
        """The pixel of what this part takes, at one to a unit, that a place of the street is seen at."""
        x, y = place.seen
        return round(x - self.x + self.room), round(y - self.y + self.room)


def past_the_bollard():
    """The near bollard before the lit bill, from beside the wall: the picture, its shorter take, how near each part is, and its size."""
    x, y, across, down = 1047, 118, 236, 262
    cut = lambda rows: rows[y * DENSITY:(y + down) * DENSITY, x * DENSITY:(x + across) * DENSITY]
    light = cut(metered(through=beside_the_wall))
    near = cut(shot(lambda: seen(lambda: street(near=True), through=beside_the_wall, ambient_intensity=0)))
    return developed(light), developed(light, -SHORT), picture(near), (across, down)
