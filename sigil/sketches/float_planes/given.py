"""A plane means what it is given to: in the picture it came with, and on a slab in a studio."""

from dataclasses import replace
from math import cos, pi, radians, sin

import numpy as np

from sigil import io, kit
from sigil.compositor import shader
from sigil.elements import Element, box, text
from sigil.io import image
from sigil.signals import computed
from sigil.world import camera, cuboid, group, material, plane, rect_light

from float_planes.drawing import picture
from float_planes.hero import EXPOSURE, HALVES, SHOWN, WINDOW, in_bytes
from float_planes.light import developed, enlarged, lit
from float_planes.planes import LAYER, Planes, halved
from float_planes.taken import EYE, HORIZON, LONG, WIDE, places

CUT = slice(152, 952)                   # the rows of the picture that these four show
NEAR = 7.75                             # metres to what the lens is focused on: the right stand of candles
OPENING = 235                           # how wide the lens is open, as the pixels of blur to a difference of one in metres turned over
EDGE = 3                                # how many pixels of the file about a near thing are taken to be as near
HIGH = 384


def _print(church: np.ndarray, window: np.ndarray) -> np.ndarray:
    return developed(church * 2**EXPOSURE + window * 2 ** (EXPOSURE + WINDOW))


def misted(planes: Planes, church: np.ndarray, window: np.ndarray) -> np.ndarray:
    """Depth as mist: the farther a thing is the less of its light comes through, and the more of the mist's own. It lies low."""
    where = places(planes.depth)[CUT]
    thick = np.exp(-np.maximum(where[..., 1], 0) / 2.6) * 0.20 + 0.012
    left = np.exp(-thick * np.maximum(planes.depth[CUT] - 3.0, 0))[..., None]
    return _print(church * left + np.array((0.045, 0.058, 0.085)) * (1 - left), window * (0.35 + 0.65 * left))


def nearest(depth: np.ndarray, reach: int) -> np.ndarray:
    """At every pixel the least depth of all that lie within so many of it."""
    for axis in (0, 1):
        depth = np.min([np.roll(depth, step, axis) for step in range(-reach, reach + 1)], axis=0)
    return depth


def focused(planes: Planes) -> np.ndarray:
    """Depth as focus: every place is spread over a disc, the wider the farther it is from what the lens is set to, in light and before the curve.

    A pixel at the edge of a flame has much of its light and the depth of the wall behind it, and so has the glow about it.
    Spread as far as the wall is, it would be a disc round a flame that is sharp. So each pixel is first given the nearest
    depth of those about it, at the file's own size; and what is sharp is kept as a sheet of its own, laid over the rest once that is spread.
    """
    church, window = parted(planes)
    depth = np.minimum(nearest(planes.read[LAYER + "Depth.Z"], EDGE)[::2, ::2], planes.depth.max())[CUT]
    wide = OPENING * np.abs(1 / depth - 1 / NEAR)
    rows, columns = (length // 2 for length in depth.shape)
    reach = int(np.ceil(wide.max() / 2))
    # At half the size, and with a rim about it, so that nothing comes in from the other side.
    deep, *small = (np.pad(each, [(reach, reach), (reach, reach), (0, 0)][:each.ndim], mode="edge")
                    for each in (depth.reshape(rows, 2, columns, 2).min((1, 3)), halved(church), halved(window)))
    blur = np.maximum(OPENING / 2 * np.abs(1 / deep - 1 / NEAR), 0.6)
    loose = np.clip(2 * blur - 2.2, 1e-6, 1)               # what is sharp is laid over the rest and has no part in it
    sums, weight = [np.zeros_like(each) for each in small], np.zeros_like(blur)
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            far = np.hypot(dx, dy)
            if far > reach:
                continue
            taken = [np.roll(each, (dy, dx), (0, 1)) for each in (blur, deep, loose, *small)]
            # What lies behind a sharper thing does not spread over it, but it does go on behind what is laid over it.
            disc = np.where((taken[1] > deep + 0.3) & (loose > 0.5), np.minimum(taken[0], blur), taken[0])
            share = np.clip(disc - far + 0.5, 0, 1) / (pi * disc * disc) * taken[2]
            weight += share
            for total, each in zip(sums, taken[3:]):
                total += each * share[..., None]
    soft = [enlarged((total / weight[..., None])[reach:-reach, reach:-reach], 2) for total in sums]
    sharp = np.clip(3.2 - wide, 0, 1)[..., None]          # a disc of some two pixels is a point still
    return _print(*(near * sharp + far * (1 - sharp) for near, far in zip((church, window), soft)))


def reglazed(planes: Planes, church: np.ndarray, window: np.ndarray) -> np.ndarray:
    """The matte as another glass: where there is pane, blue turns to green and red to amber. Nothing else is touched."""
    red, green, blue = np.moveaxis(window, 2, 0)
    other = np.dstack([red + 0.10 * blue, 0.45 * red + green + 0.75 * blue, 0.10 * blue])
    matte = planes.glass[CUT][..., None]
    return _print(church, window * (1 - matte) + other * matte)


# The lamp is added to a picture that was finished without it. Where a pixel lies is found from its depth, and how it takes the light from the way it faces.
RELIGHT = HALVES + SHOWN + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let depth = halves(input4, input5, uv).x;
    let pixel = floor(uv * vec2<f32>(textureDimensions(input0))) + 0.5;
    let along = vec2<f32>(pixel.x - params.lens.x, params.lens.y - pixel.y) / params.lens.z;
    let way = params.lamp.xyz - (params.eye.xyz + vec3<f32>(along * depth, -depth));
    let far = max(dot(way, way), 0.02);
    let given = max(dot(halves(input2, input3, uv), way / sqrt(far)), 0.0) / far;
    // The lamp itself, where nothing stands before it.
    let before = params.eye.z - params.lamp.z;
    let aside = along - (params.lamp.xy - params.eye.xy) / before;
    let bulb = select(0.0, 4.2 * exp(-dot(aside, aside) * 26000.0), depth > before);
    return shown(params.dim * halves(input0, input1, uv) + params.power * given * params.color.rgb + bulb * vec3<f32>(1.0, 0.8, 0.6));
}
"""


def relit(planes: Planes, church: np.ndarray, window: np.ndarray, time) -> Element:
    """Depth and facing as a new lamp, carried round the near piers."""
    whole = church + window * 2.0**WINDOW
    depth = planes.depth[CUT]
    inputs = [each for halves in (whole, planes.facing[CUT], np.dstack([depth, np.zeros_like(depth), np.zeros_like(depth)])) for each in in_bytes(halves.astype(np.float16))]

    def lamp() -> tuple[float, float, float]:
        turn = 2 * pi * (time() / 12 - 0.375)
        return 0.2 + 3.2 * cos(turn), 2.7 + 0.5 * sin(2 * turn), 8.3 + 2.0 * sin(turn)

    # The lens is in pixels of what is shown here, whose first row is not that of the picture.
    return box(background=computed(lambda: shader(RELIGHT, *inputs, eye=EYE, lens=(WIDE / 2, HORIZON - CUT.start, LONG), lamp=lamp(), power=7.0, dim=0.8, color="#ff3a22")), height=HIGH, flex_shrink=0)


def parted(planes: Planes) -> tuple[np.ndarray, np.ndarray]:
    """The light of the church and the light of its window, of the rows shown."""
    return planes.church[CUT], planes.window[CUT]


def in_the_picture(planes: Planes, sharp: np.ndarray, time) -> Element:
    """The four uses in the picture itself. `sharp` is the one that `focused` made."""
    church, window = parted(planes)
    return kit.comparison(
        kit.figure(picture(misted(planes, church, window), HIGH), label="Depth, as mist", code="church * left + mist * (1 - left)", caption="It lies low and thickens with the metres. The near pier stands out of it; the far wall is half gone."),
        kit.figure(picture(sharp, HIGH), label="Depth, as focus", code="blur = opening * abs(1 / depth - 1 / near)", caption=f"The lens is set to the near candles, {NEAR} m off, and they are sharp. Each flame of the far stand is a disc, since it was brighter than white before it was spread. The rose runs together."),
        kit.figure(relit(planes, church, window, time), label="Depth and facing, as a lamp that was not there", code="max(dot(facing, way), 0) / far", caption="A red lamp is carried round. It casts no shadow: the planes know only what the camera saw."),
        kit.figure(picture(reglazed(planes, church, window), HIGH), label="The matte, as another glass", code="window * (1 - matte) + other * matte", caption="Green for blue and amber for red. The floor keeps the old colours: a matte knows its pane, not where the light of it went."),
        columns=2)


# ------------------------------------------------------------------ on a slab

SQUARE = slice(92, 532), slice(416, 856)        # the rose and the stone round it
SLOTS = {
    "color_texture": dict(roughness=0.6), "roughness_texture": dict(metallic=1), "metallic_texture": dict(roughness=0.22),
    "emissive_texture": dict(color="#1b1b18", emissive="#ffffff", emissive_strength=1.1, roughness=0.5), "relief": dict(relief_depth=34, relief_shoulder=3, roughness=0.42),
}


def _maps(planes: Planes) -> dict[str, tuple[np.ndarray, np.ndarray, str]]:
    """Each plane as the numbers a slot can take, from 0 to 1, as amounts and as levels along the curve of sRGB."""
    light = np.clip(planes.light[SQUARE] / np.percentile(planes.light, 99.5), 0, 1)
    deep = np.clip((planes.depth[SQUARE] - 15.2) / (15.72 - 15.2), 0, 1)
    up, cover = planes.facing[SQUARE][..., 1] / 2 + 0.5, 1 - planes.glass[SQUARE]
    return {"Light": (light, "as a share of its brightest"), "Depth": (1 - deep, "the last half metre, near is 1"), "Facing up": (up, "from −1 to 1, made 0 to 1"), "Coverage": (cover, "1 is stone, 0 is pane")}


def _panels(share: float, **more: kit.LightPanel) -> dict[str, kit.LightPanel]:
    """The kit's own panels, so much dimmer, and the strip behind the slab as bright as it was, which draws its edge."""
    return {name: panel if name == "Rim" else replace(panel, illuminance=panel.illuminance * share) for name, panel in kit.LIGHT_PANELS.items()} | more


# A polished slab and a metal one show what they mirror, so a panel stands where this one looks, with its edge across it.
MIRRORED = kit.LightPanel("-62deg", "12deg", 6, 3.4, 5, "#fff6ea", 420)
# How much of the kit's light each slot is seen in: a metal burns out under all of it, and a glow is seen in little.
SEEN = {"color_texture": _panels(1.1), "roughness_texture": _panels(0.5, Mirrored=MIRRORED), "metallic_texture": _panels(0.5, Mirrored=MIRRORED), "emissive_texture": _panels(0.05), "relief": _panels(1.0)}
LEAN = radians(-20), radians(-24), 0.0
GROUND = "#75716a"


def _glow(numbers: np.ndarray) -> object:
    """What a slab that glows throws on the floor. A material that gives light off lights nothing but itself, so a lamp of its size and mean colour stands before it."""
    mean = np.broadcast_to(numbers.reshape(len(numbers), len(numbers[0]), -1), (*numbers.shape[:2], 3)).mean((0, 1))
    tilt, turn, _ = LEAN
    way = np.array((sin(turn) * cos(tilt), -sin(tilt), cos(turn) * cos(tilt)))
    middle = np.array((0.0, 1.12, 0.0)) + 0.13 * way
    return rect_light(tuple(middle.tolist()), tuple((middle + way).tolist()), width=2.0, height=2.0, color=tuple(float(each) for each in lit(mean / mean.max())), intensity=float(mean.max()) * 420000)


def on_a_slab(planes: Planes) -> Element:
    maps = _maps(planes)
    cells = [box(), *(text(f"{slot}=", classes="code", align_self="end") for slot in SLOTS)]
    for name, (numbers, said) in maps.items():
        cells.append(box(text(name, classes="at_side"), text(said, classes="at_side small"), classes="tight", align_self="center"))
        for slot, rest in SLOTS.items():
            # A colour and a glow are read along the curve of sRGB and an amount as it is, so the same numbers go in as two pictures.
            given = image(lit(numbers) if slot in ("color_texture", "emissive_texture") else numbers)
            wears = material(rest.get("color", "#b7b2a6"), **{key: value for key, value in rest.items() if key != "color"}, **{slot: given})
            slab = group(cuboid(2.2, 2.2, 0.2, radius=0.05, material=material("#b7b2a6", roughness=0.5)), plane(2.08, 2.08, position=(0, 0, 0.1005), material=wears), rotation=LEAN, position=(0, 1.12, 0))
            lamp = [_glow(numbers)] if slot == "emissive_texture" else []
            cells.append(kit.studio(slab, *lamp, camera((1.0, 4.4, 6.7), (0.05, 0.98, 0), fov="24deg"), panels=SEEN[slot], reach=1.5, floor=0.0, ground=GROUND, target=(0, 1, 0), width="100%", height=160))
    return box(*cells, display="grid", grid_template_columns="150px repeat(5, 1fr)", gap=8)


def asked_back(planes: Planes) -> str:
    """Whether a map asked back of the material that wears it is what was given."""
    given = image(_maps(planes)["Coverage"][0])
    found = io.difference(given, material(roughness_texture=given).roughness_texture.source)
    return f"Asked back of its material, a map is the picture that was given: {found.differing} pixels differ."
