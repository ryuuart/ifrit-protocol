"""The hero and the troll, built as the land is of boxes of voxels, and what flies when one strikes the other."""

import json
from math import cos, exp, sin, tau
from pathlib import Path

import numpy as np

from sigil.signals import computed, signal
from sigil.world import Mesh, cuboid, group, instances, material, model

from .amounts import chance, colour
from .blocks import built
from .fight import BLOWS, FIGHT, STRIKE, after, swung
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


def hero(foot, facing):
    """The hero on his ground, turned to the troll: his body, the part of it that holds the blade, and what has him stand as at a time."""
    body, limbs = figure("hero", position=foot, rotation=(0, -facing, 0))

    def act(time):
        breath = sin(2.6 * time)
        swing = swung(time % STRIKE, STRIKE - time % STRIKE, -0.35, 1.0)
        flinch = exp(-6 * after(time, BLOWS, FIGHT)[0]) if time > BLOWS[0] else 0
        limbs["body"].position.y, limbs["body"].rotation.y = (14 + 0.35 * breath) / 11, 0.45 * swing
        limbs["head"].position.y, limbs["head"].rotation.x = (15 + 0.5 * breath) / 11, 0.25 * flinch
        limbs["cape"].rotation.x = -0.12 - 0.10 * sin(2.1 * time + 1) - 0.25 * flinch
        # The blade is held up at his right, drawn back over the shoulder, and comes round and down to his left.
        limbs["right hand"].rotation = (0.10 - 1.35 * swing, 0, -0.40 + 1.55 * swing)
        limbs["right hand"].position = (0.64 - 0.45 * max(swing, 0), 0.95 + 0.15 * abs(swing), -0.10 - 0.55 * max(swing, 0))
        limbs["left hand"].rotation.x = 0.5 + 0.15 * breath - 0.6 * swing
        limbs["left foot"].rotation.x, limbs["right foot"].rotation.x = -0.32, 0.34
        lunge = 1.9 * max(0, swing)
        body.position = (foot[0] + lunge * sin(facing), foot[1], foot[2] - lunge * cos(facing))

    return body, limbs["right hand"], act


def troll(foot, facing):
    """The troll on its ground, turned to the hero, and what has it stand as at a time."""
    body, limbs = figure("troll", position=foot, rotation=(0, -facing, 0))

    def act(time):
        since, until = after(time, BLOWS, FIGHT)
        blow = swung(since if time > BLOWS[0] else 9, until, -1.0, 0.75, wind=0.55, blow=0.14, rest=0.6)
        heave, jolt = sin(1.7 * time), exp(-7 * (time % STRIKE)) if time > STRIKE else 0
        # The club goes up over its head, and down on the ground beside the hero.
        limbs["club arm"].rotation = (2.5 * blow - 2.2 * max(0, blow) + 0.05 * heave, -0.35 * max(0, blow), 0.10)
        limbs["free arm"].rotation = (0.10 * heave - 0.35 * blow, 0, -0.10)
        limbs["head"].rotation = (0.04 * heave - 0.25 * jolt, 0.16 * sin(0.7 * time), 0)
        limbs["body"].scale = (1 + 0.012 * heave, 1 + 0.02 * heave, 1 + 0.02 * heave)
        step = 0.9 * max(0, blow)
        body.position, body.rotation.x = (foot[0] - step * sin(facing), foot[1], foot[2] + step * cos(facing)), -0.10 * jolt

    return body, act


def trail(act, hand):
    """The sheet that the blade leaves in the air, what makes it, and what shows of it so many seconds after a blow lands.

    It is where the blade has been: the hero is stood at each moment of the blow in turn and his hand asked where the blade is.
    So it can be made once he is in the scene, and one sheet serves every blow.
    """
    moments = np.linspace(-SWEEP, 0, 33)
    since = signal(-1.0)

    def seen():
        plate = Plate(len(moments), 8)
        plate.pixels[..., :3] = colour("#fff2bc")
        age = since() - moments
        # It is as thick as the blade went fast, which is most at its point and as the blow lands, and fades with its age.
        fast = np.linspace(0.1, 1, 8)[:, None] ** 1.5 * np.linspace(0, 1, len(moments))
        plate.pixels[..., 3] = 0.9 * fast * np.where(age < 0, 0, np.clip(1 - age / LEFT, 0, 1))
        return plate.image()

    sheet = model(Mesh.grid([[(0, 0, 0), (1, 0, 0)], [(0, 1, 0), (1, 1, 0)]]), cast_shadow=False, visible=False,
                  material=material(unlit=True, double_sided=True, alpha_mode="blend", color_texture=computed(seen)))

    def sweep():
        rows = [], []
        for moment in moments.tolist():
            act(2 * STRIKE + moment)
            for row, height in zip(rows, BLADE):
                row.append(hand.to_global((0.5 * VOXEL, height * VOXEL, -0.5 * VOXEL)))
        sheet.mesh = Mesh.grid(rows)

    def show(time):
        """At a time of the fight: from the moment the blow begins until the last of the sheet is gone."""
        near = (time + SWEEP) % STRIKE - SWEEP
        sheet.visible = time > STRIKE - SWEEP and near < LEFT
        if sheet.visible:
            since.set(near)

    return sheet, sweep, show


VOXEL = FIGURES["hero"]["size"]
BLADE = 9, 25  # how many voxels from the hand the sheet begins and ends, which is at the point
SWEEP, LEFT = 0.13, 0.2  # the seconds a blow takes, and those that the air keeps what was in it
