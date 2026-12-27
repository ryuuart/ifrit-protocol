"""A coat, a recipe, a clay and an air, as what a body is told: one depth that reaches every word of the material."""

from functools import lru_cache

import numpy as np

from sigil import Image
from sigil.compositor import shader, solid
from sigil.surface import normal
from sigil.world import Mesh, material, model, texture

from .flow import Coat, blurred
from .forms import MILLIMETRE, clouds, noise
from .nets import cells
from .recipe import COATED, COLOR, DEEPEST, OXIDES, PORCELAIN, REDUCTION, Glaze

EARLY, LATE = "rgb(104 80 74)", "rgb(196 150 104)"              # what ink and tea leave of the light that comes back from a crack
EITHER = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let net = sample(input0, uv);
    return vec4<f32>(vec3<f32>(max(net.r, net.g)), 1.0);
}
"""


def picture(values: np.ndarray) -> Image:
    """An array of numbers from 0 to 1 as an image, whose fourth, where there is one, is kept beside and not as how solid it is."""
    if values.ndim == 2:
        values = np.repeat(values[..., None], 3, 2)
    high, wide, parts = values.shape
    pixels = np.full((high, wide, 4), 255, np.uint8)
    pixels[..., :parts] = np.clip(values * 255 + 0.5, 0, 255)
    return Image.from_rgba8(wide, high, pixels.tobytes())


@lru_cache(maxsize=512)
def field(coat: Coat) -> Image:
    """The depth, in two parts so that a drawing of 256 levels says it finely, and the streaks."""
    whole = np.clip(coat.depth / DEEPEST, 0, 0.999) * 255
    return picture(np.stack([np.floor(whole) / 255, whole % 1, coat.streaks], -1))


@lru_cache(maxsize=512)
def ground(coat: Coat, flashed: float = 0, stony: bool = False) -> Image:
    """The clay under it: its grain, where the fire turned it orange, and how much of the room it sees."""
    grid = coat.grid
    # Along the line where a glaze ends the bare clay took up oxygen as it cooled.
    glass = np.clip(coat.depth / 0.1, 0, 1)
    line = 1.6 * np.clip(blurred(glass, 12, 12, not coat.form.width), 0, 0.6) * (1 - glass)
    grain = 0.5 + 0.16 * (clouds(grid.places * 26, 41) - 0.5) + 0.22 * (noise(grid.places * 120, 42) - 0.5)
    if stony:
        grain = np.clip(grain + 0.7 * np.maximum(stones(coat), 0) * (1 - glass), 0, 1)
    orange = np.clip(line + (1 - glass) * flashed * (0.45 + 1.3 * (clouds(grid.places * 3.2 + 2, 43) - 0.35)), 0, 1)
    return picture(np.stack([grain, orange, np.broadcast_to(grid.sky[:, None], grain.shape)], -1))


@lru_cache(maxsize=64)
def stones(coat: Coat) -> np.ndarray:
    """The white grains in a clay that was not sieved, more than 0 where one stands out and less where one has fallen out."""
    near, _, luck = cells((coat.grid.places / 0.03).astype(np.float32), 44, 0.5)
    return np.clip(1 - near / (0.12 + 0.35 * luck), 0, 1) ** 0.5 * np.where(luck > 0.75, -1, 1)


@lru_cache(maxsize=64)
def coarse(coat: Coat) -> np.ndarray:
    """How rough the clay is: grains and pits that a bare wall shows and a glaze hides, for it lies level over them."""
    places = coat.grid.places
    rough = 0.5 + 0.5 * (clouds(places * 45, 45) - 0.5) + 0.35 * (noise(places * 160, 46) - 0.5) + 0.35 * stones(coat)
    return 0.5 + (rough - 0.5) * np.clip(1 - coat.depth / 0.5, 0.05, 1)


@lru_cache(maxsize=512)
def body(coat: Coat) -> Mesh:
    """The clay with the glaze on it as one skin, so that a roll or a drop stands out at the edge as well."""
    rows, columns = (200, 256) if coat.depth.shape[1] > 700 else (110, 120)
    grid = coat.form.grid(rows, columns + 1)
    down = np.linspace(0, coat.depth.shape[0] - 1, rows).round().astype(int)
    across = np.linspace(0, coat.depth.shape[1] - 1, columns + 1).round().astype(int)
    if not coat.form.width:
        across[-1] = across[0]
    raised = (coat.depth + coat.clay)[down][:, across] * MILLIMETRE
    if not coat.form.width:
        raised[:, -1] = raised[:, 0]
    return Mesh.grid((grid.places + grid.facing * raised[..., None]).tolist())


def colored(depth, place, glaze: Glaze, clay: str = PORCELAIN, air: str = REDUCTION, *, net=None, event=None, brushed: float = 0,
            early: str = EARLY, late: str = LATE, bloom: str = "transparent"):
    """The color of a glaze at every place, from drawings of its depth, of the clay under it, of its cracks and of what has come out of it."""
    nothing = solid("black")
    return shader(COLOR, depth, place, nothing if net is None else net, nothing if event is None else event, deepest=DEEPEST,
                  streaks=glaze.streaks, takes=tuple(glaze.takes(air)), sends=tuple(glaze.sends(air)), lost=glaze.lost, rust=glaze.rust,
                  clay=clay, early=early, late=late, bloom=bloom, brushed=tuple(brushed * np.array(OXIDES["copper", air])))


def coated(depth, place, shine: float = 1):
    """Where there is glass over the clay, and so a shine."""
    return shader(COATED, depth, place, deepest=DEEPEST, shine=shine)


def glazed(coat: Coat, glaze: Glaze, clay: str = PORCELAIN, air: str = REDUCTION, *, net=None, event=None, brushed: float = 0,
           shine: float = 1, flashed: float = 0, grained: float = 0, early: str = EARLY, late: str = LATE, bloom: str = "transparent",
           finish: dict | None = None, **placed):
    """A body in a glaze. The depth is one drawing, and colour, coat, roughness and outline are all read from it."""
    high, wide = coat.depth.shape
    depth, place = field(coat), ground(coat, flashed, grained > 0)
    color = colored(depth, place, glaze, clay, air, net=net, event=event, brushed=brushed, early=early, late=late, bloom=bloom)
    words = {"roughness": 0.9, "specular": 0.35, "color_texture": texture(color, *((2048, 1024) if net is not None else (wide, high))),
             "clearcoat_texture": texture(coated(depth, place, shine), wide, high),
             "clearcoat_roughness": glaze.gloss}
    if grained:
        words["normal_texture"] = texture(normal(picture(0.5 + 0.5 * (coarse(coat) - 0.5)), depth=grained), wide, high)
    if net is not None:
        words["clearcoat_normal_texture"] = texture(normal(shader(EITHER, net), depth=-0.4), 2048, 1024)
    return model(body(coat), material=material(**{**words, **(finish or {})}), **placed)
