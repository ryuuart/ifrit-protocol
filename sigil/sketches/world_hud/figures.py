"""The hero and the troll, built as the land is of boxes of voxels, and what flies when one strikes the other."""

import json
from math import cos, sin, tau
from pathlib import Path

import numpy as np

from sigil.signals import computed, signal
from sigil.world import Mesh, cuboid, group, instances, material, model

from .amounts import chance, colour
from .blocks import built
from .pixels import Plate

FIGURES = json.loads(Path(__file__).with_name("figures.json").read_text(encoding="utf-8"))


def figure(name, **placed):
    """A figure as its parts by name, each turned about its own joint, and the group that holds them all."""
    told = FIGURES[name]
    size, parts = told["size"], {}
    for part, (joint, boxes) in told["parts"].items():
        low = np.min([one[:3] for one in boxes], 0)
        extent = np.max([one[3:6] for one in boxes], 0) - low
        cells, color = np.zeros(extent, bool), np.zeros((*extent, 3), np.float32)
        for *start, right, top, front, tone in boxes:
            inside = tuple(slice(a - c, b - c) for a, b, c in zip(start, (right, top, front), low))
            cells[inside], color[inside] = True, colour(told["colors"][tone])
        color *= (0.93 + 0.14 * chance(*np.indices(cells.shape)))[..., None]
        body, *_ = built(cells, np.pad(cells, 1), color, 4, (low - joint) * size, size)
        parts[part] = group(body, position=tuple(size * place for place in joint))
    return group(*parts.values(), **placed), parts


def chips(colors, seed, speed=5.0, fall=9.0):
    """Voxels that fly from a blow, and what places them so many seconds after it."""
    luck = np.random.default_rng(seed)
    turn, rise = luck.uniform(0, tau, 26), luck.uniform(0.3, 1.3, 26)
    away = np.stack([np.cos(turn), 1.1 * rise, np.sin(turn)], 1) * luck.uniform(0.4, 1, (26, 1)) * speed
    size = luck.integers(1, 4, 26) / 11
    flown = signal(0.0)
    body = instances(cuboid(1, 1, 1, material=material(roughness=1, specular=0)), computed(lambda: away * flown() - (0, fall * flown() ** 2, 0)),
                     scale=computed(lambda: size * (1 - flown() / 0.7)), visible=False,
                     color=np.array([colour(colors[index % len(colors)]) for index in range(26)]))

    def fly(place, since):
        body.visible = 0 <= since < 0.69
        if 0 <= since < 0.69:
            body.position = place
            flown.set(since)

    return body, fly


def trail():
    """The sheet that the blade leaves in the air: part of a ring round the hero, brightest where the blade is."""
    turns = np.linspace(1.0, -1.5, 24)  # from his right to his left
    points = [[(reach * sin(turn), 0.35 * turn + 0.1, -reach * cos(turn)) for turn in turns.tolist()] for reach in (1.1, 2.6)]
    fade = Plate(24, 4)
    fade.pixels[:] = np.concatenate([np.broadcast_to(colour("#fff2bc"), (4, 24, 3)),
                                     np.broadcast_to(np.linspace(0, 0.8, 24)[None, :, None], (4, 24, 1))], -1)
    return model(Mesh.grid(points), cast_shadow=False, visible=False,
                 material=material(unlit=True, double_sided=True, alpha_mode="blend", color_texture=fade.image()))
