"""A plane means what it is given to: in the picture it came with, and on a slab in a studio."""

from math import cos, pi, radians, sin

import numpy as np

from sigil import io, kit
from sigil.compositor import shader
from sigil.elements import Element, box, text
from sigil.io import image
from sigil.signals import computed
from sigil.world import camera, cuboid, group, material, plane

from float_planes.drawing import picture
from float_planes.hero import EXPOSURE, HALVES, SHOWN, WINDOW, in_bytes
from float_planes.light import developed, enlarged, lit
from float_planes.planes import Planes
from float_planes.taken import EYE, HORIZON, LONG, WIDE, places

CUT = slice(152, 952)                   # the rows of the picture that these four show
NEAR = 7.75                             # metres to what the lens is focused on: the right stand of candles
OPENING = 235                           # how wide the lens is open, as the pixels of blur to a difference of one in metres turned over
HIGH = 395


def _print(church: np.ndarray, window: np.ndarray) -> np.ndarray:
    return developed(church * 2**EXPOSURE + window * 2 ** (EXPOSURE + WINDOW))


def misted(planes: Planes, church: np.ndarray, window: np.ndarray) -> np.ndarray:
    """Depth as mist: the farther a thing is the less of its light comes through, and the more of the mist's own. It lies low."""
    where = places(planes.depth, 1)[CUT]
    thick = np.exp(-np.maximum(where[..., 1], 0) / 2.6) * 0.20 + 0.012
    left = np.exp(-thick * np.maximum(planes.depth[CUT] - 3.0, 0))[..., None]
    return _print(church * left + np.array((0.045, 0.058, 0.085)) * (1 - left), window * (0.35 + 0.65 * left))


def focused(planes: Planes, church: np.ndarray, window: np.ndarray) -> np.ndarray:
    """Depth as focus: every place is spread over a disc, the wider the farther it is from what the lens is set to, in light and before the curve."""
    depth = planes.depth[CUT]
    whole = church + window
    small, deep = whole.reshape(400, 2, 680, 2, 3).mean((1, 3)), depth[::2, ::2]
    blur = np.maximum(OPENING / 2 * np.abs(1 / deep - 1 / NEAR), 0.6)
    layers = [church.reshape(400, 2, 680, 2, 3).mean((1, 3)), window.reshape(400, 2, 680, 2, 3).mean((1, 3))]
    sums, weight = [np.zeros_like(small) for _ in layers], np.zeros_like(blur)
    reach = int(np.ceil(blur.max()))
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            far = np.hypot(dx, dy)
            if far > reach:
                continue
            taken = [np.roll(each, (dy, dx), (0, 1)) for each in (blur, deep, *layers)]
            # What lies behind a sharper thing does not spread over it.
            wide = np.where(taken[1] > deep + 0.3, np.minimum(taken[0], blur), taken[0])
            share = np.clip(wide - far + 0.5, 0, 1) / (pi * wide * wide)
            weight += share
            for total, each in zip(sums, taken[2:]):
                total += each * share[..., None]
    soft = [enlarged(total / weight[..., None], 2) for total in sums]
    sharp = np.clip(1.6 - OPENING * np.abs(1 / depth - 1 / NEAR) * 0.9, 0, 1)[..., None]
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
    return sum(planes.layers[name] for name in ("Sky", "Sun", "Candles"))[CUT], planes.layers["Window"][CUT]


def in_the_picture(planes: Planes, sharp: np.ndarray, time) -> Element:
    """The four uses in the picture itself. `sharp` is the one that :func:`focused` made."""
    church, window = parted(planes)
    return kit.comparison(
        kit.figure(picture(misted(planes, church, window), HIGH), label="Depth, as mist", code="church * left + mist * (1 - left)", caption="It lies low and thickens with the metres. The near pier stands out of it; the far wall is half gone."),
        kit.figure(picture(sharp, HIGH), label="Depth, as focus", code="blur = opening * abs(1 / depth - 1 / near)", caption=f"The lens is set to the candles, {NEAR} m off. A pane 100 times white is a disc, and still bright when it is spread."),
        kit.figure(relit(planes, church, window, time), label="Depth and facing, as a lamp that was not there", code="max(dot(facing, way), 0) / far", caption="A red lamp is carried round. It casts no shadow: the planes know only what the camera saw."),
        kit.figure(picture(reglazed(planes, church, window), HIGH), label="The matte, as another glass", code="window * (1 - matte) + other * matte", caption="Green for blue and amber for red. The floor keeps the old colours: a matte knows its pane, not where the light of it went."),
        columns=2)


# ------------------------------------------------------------------ on a slab

SQUARE = slice(92, 532), slice(416, 856)        # the rose and the stone round it
SLOTS = {
    "color_texture": dict(roughness=0.6), "roughness_texture": dict(metallic=1), "metallic_texture": dict(roughness=0.22),
    "emissive_texture": dict(color="#1b1b18", emissive="#ffffff", emissive_strength=1.6, roughness=0.5), "relief": dict(relief_depth=34, relief_shoulder=3, roughness=0.42),
}


def _maps(planes: Planes) -> dict[str, tuple[np.ndarray, np.ndarray, str]]:
    """Each plane as the numbers a slot can take, from 0 to 1, as amounts and as levels along the curve of sRGB."""
    light = np.clip(planes.light[SQUARE] / np.percentile(planes.light, 99.5), 0, 1)
    deep = np.clip((planes.depth[SQUARE] - 15.2) / (15.72 - 15.2), 0, 1)
    up, cover = planes.facing[SQUARE][..., 1] / 2 + 0.5, 1 - planes.glass[SQUARE]
    return {"Light": (light, "as a share of its brightest"), "Depth": (1 - deep, "the last half metre, near is 1"), "Facing up": (up, "from −1 to 1, made 0 to 1"), "Coverage": (cover, "1 is stone, 0 is pane")}


def on_a_slab(planes: Planes) -> Element:
    maps = _maps(planes)
    cells = [box(), *(text(f"{slot}=", classes="code", align_self="end") for slot in SLOTS)]
    for name, (numbers, said) in maps.items():
        cells.append(box(text(name, classes="at_side"), text(said, classes="at_side small"), classes="tight", align_self="center"))
        for slot, rest in SLOTS.items():
            # A colour and a glow are read along the curve of sRGB and an amount as it is, so the same numbers go in as two pictures.
            given = image(lit(numbers) if slot in ("color_texture", "emissive_texture") else numbers)
            wears = material(rest.get("color", "#b7b2a6"), **{key: value for key, value in rest.items() if key != "color"}, **{slot: given})
            slab = group(cuboid(2.2, 2.2, 0.2, radius=0.05, material=material("#b7b2a6", roughness=0.5)), plane(2.08, 2.08, position=(0, 0, 0.1005), material=wears),
                         rotation=(radians(-24), radians(-22), 0), position=(0, 1.12, 0))
            cells.append(kit.studio(slab, camera((0.9, 3.7, 5.9), (0, 0.98, 0), fov="22deg"), reach=1.5, floor=0.0, target=(0, 1, 0), width="100%", height=150))
    return box(*cells, display="grid", grid_template_columns="150px repeat(5, 1fr)", gap=8)


def asked_back(planes: Planes) -> str:
    """Whether a map asked back of the material that wears it is what was given."""
    given = image(_maps(planes)["Coverage"][0])
    found = io.difference(given, material(roughness_texture=given).roughness_texture.source)
    return f"Asked back of its material, a map is the picture that was given: {found.differing} pixels differ."
