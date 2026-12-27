"""A coat, a recipe, a clay and an air, as what a body is told: one depth that reaches every word of the material."""

from functools import lru_cache

import numpy as np

from sigil import Image
from sigil.compositor import shader, solid
from sigil.surface import normal
from sigil.world import Mesh, material, model, texture

from .coat import Coat, blurred, enlarged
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


SILVERED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let event = sample(input0, uv);
    return vec4<f32>(vec3<f32>(mix(params.least, params.most, event.r * (1.0 - 0.7 * event.b))), 1.0);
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
def ground(coat: Coat, flashed: float = 0, stony: bool = False, scars: int = 0) -> Image:
    """The clay under it: its grain, where the fire turned it orange, and how much of the room it sees. ``scars`` are the marks of as many
    lumps of clay that a pot stood on in the kiln, round its foot."""
    grid = coat.grid
    # Along the line where a glaze ends the bare clay took up oxygen as it cooled.
    glass = np.clip(coat.depth / 0.1, 0, 1)
    near = round(0.05 / grid.step)
    line = (1.7 + 0.8 * (scars > 0)) * np.clip(blurred(glass, near, near // 2, not coat.form.width), 0, 0.6) * (1 - glass)
    grain = 0.5 + 0.16 * (clouds(grid.places * 26, 41) - 0.5) + 0.22 * (noise(grid.places * 120, 42) - 0.5)
    if stony:
        grain = np.clip(grain + 0.7 * np.maximum(stones(coat), 0) * (1 - glass), 0, 1)
    if scars:
        # Under each the clay kept the air out and stayed pale, with a dark rim where it was broken off.
        row = np.flatnonzero(grid.outside & (grid.line[:, 1] < 0.02))
        foot = grid.line[row, 0].max() - 0.016
        for turn in range(scars):
            angle = 2 * np.pi * (turn + 0.2) / scars
            away = np.linalg.norm(grid.places - np.array((foot * np.sin(angle), 0, foot * np.cos(angle))), axis=-1)
            away = away * (1 + 0.5 * (noise(grid.places * 40, 45) - 0.5)) / 0.044
            grain = np.where(away < 1.25, np.where(away < 1, 0.98 + 0.5 * (noise(grid.places * 150, 47) - 0.5), 0.10), grain)
            line = line * np.clip(away - 1, 0, 1)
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
def dulled(coat: Coat, rough: float, pixel: float) -> Image:
    """How rough the coat is, and rougher where it turns so sharply that one point of the picture sees many ways it faces.

    A glossy edge that is thinner than a point has a shine in some points and none in the next, and is a row of dashes. The ways it faces
    within a point are added to the ways that a rough face has.
    """
    grid, face = coat.grid, (coat.depth + coat.clay) * MILLIMETRE
    beside = np.maximum(grid.round / face.shape[1], 1e-3)[:, None]
    along = grid.bend[:, None] - np.gradient(np.gradient(face, axis=0), axis=0) / grid.step ** 2
    across = np.gradient(np.gradient(face, axis=1), axis=1) / beside ** 2
    turned = np.minimum((along ** 2 + across ** 2) * pixel ** 2, 0.30)
    return picture(((rough ** 4 + turned) ** 0.25).astype(np.float32))


@lru_cache(maxsize=512)
def body(coat: Coat) -> Mesh:
    """The clay with the glaze on it as one skin, so that a roll or a drop stands out at the edge as well."""
    rows, columns = (400, 512) if coat.depth.shape[1] > 800 else (200, 256) if coat.depth.shape[1] > 600 else (150, 144)
    grid = coat.form.grid(rows, columns + 1)
    raised = enlarged(coat.depth + coat.clay, rows, columns + 1) * MILLIMETRE
    if not coat.form.width:
        raised[:, -1] = raised[:, 0]
    return Mesh.grid((grid.places + grid.facing * raised[..., None]).tolist())


def colored(depth, place, glaze: Glaze, clay: str = PORCELAIN, air: str = REDUCTION, *, net=None, event=None, brushed: float = 0,
            early: str = EARLY, late: str = LATE, bloom: str = "transparent", turned: str = "", spent: float = 0):
    """The color of a glaze at every place, from drawings of its depth, of the clay under it, of its cracks and of what has come out of it."""
    nothing = solid("black")
    return shader(COLOR, depth, place, nothing if net is None else net, nothing if event is None else event, deepest=DEEPEST,
                  streaks=glaze.streaks, takes=tuple(glaze.takes(air)), sends=tuple(glaze.sends(air)), lost=glaze.lost, rust=glaze.rusts,
                  crust=glaze.crust, clay=clay, early=early, late=late, bloom=bloom, turned=turned or bloom, spent=spent, brushed=tuple(brushed * np.array(OXIDES["copper", air])))


def coated(depth, place, shine: float = 1):
    """Where there is glass over the clay, and so a shine."""
    return shader(COATED, depth, place, deepest=DEEPEST, shine=shine)


def glazed(coat: Coat, glaze: Glaze, clay: str = PORCELAIN, air: str = REDUCTION, *, net=None, event=None, brushed: float = 0,
           shine: float = 1, flashed: float = 0, grained: float = 0, scars: int = 0, early: str = EARLY, late: str = LATE,
           bloom: str = "transparent", turned: str = "", spent: float = 0, metal: float = 0, pixel: float = 0.0025, finish: dict | None = None,
           **placed):
    """A body in a glaze. The depth is one drawing, and colour, coat, roughness and outline are all read from it.

    ``event`` is what has come out at its face, in the colour ``bloom``, or in ``turned`` as far as the event says so. ``spent`` is how pale
    the melt is round it, and ``metal`` how much of a metal's shine it has. ``pixel`` is how much of the pot one point of the picture
    shows, in units.
    """
    high, wide = coat.depth.shape
    depth, place = field(coat), ground(coat, flashed, grained > 0, scars)
    color = colored(depth, place, glaze, clay, air, net=net, event=event, brushed=brushed, early=early, late=late, bloom=bloom, turned=turned,
                    spent=spent)
    words = {"roughness": 0.9, "specular": 0.35, "color_texture": texture(color, *((2048, 1024) if net is not None else (wide, high))),
             "clearcoat_texture": texture(coated(depth, place, shine), wide, high),
             "clearcoat_roughness_texture": texture(dulled(coat, glaze.rough, pixel), wide, high)}
    if metal:
        words["metallic_texture"] = texture(shader(SILVERED, event, least=0.0, most=metal), wide, high)
        words["roughness_texture"] = texture(shader(SILVERED, event, least=0.9, most=0.34), wide, high)
    if grained:
        words["normal_texture"] = texture(normal(picture(0.5 + 0.5 * (coarse(coat) - 0.5)), depth=grained), wide, high)
    if net is not None:
        words["clearcoat_normal_texture"] = texture(normal(shader(EITHER, net), depth=-0.12), 2048, 1024)
    return model(body(coat), material=material(**{**words, **(finish or {})}), **placed)
