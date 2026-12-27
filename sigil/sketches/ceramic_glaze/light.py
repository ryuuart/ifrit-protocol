"""The photograph: one window, a thin strip, a bank behind, and a sheet of grey paper with no horizon."""

from collections.abc import Callable, Sequence
from functools import lru_cache
from math import cos, pi, radians, sin

import numpy as np

from sigil import kit
from sigil.compositor import shader
from sigil.kit import LightPanel
from sigil.world import camera, material, parametric, texture

from .forms import Form

PANELS = {
    "Window": LightPanel("-48deg", "38deg", 5, 1.7, 2.3, "#fff8ee", 3300, shadows=True),
    "Strip": LightPanel("70deg", "14deg", 5, 0.35, 3.6, "#eef3ff", 1100),
    "Over": LightPanel("180deg", "62deg", 5, 4.4, 1.2, "#f4f6ff", 1100, shadows=True),
}
PAPER = "#7d7a75"


SHEET = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let far = (1.0 - uv.y) * params.size.y;
    let at = vec2<f32>((uv.x - 0.5) * params.size.x, params.front - far);
    // As far as a sheet goes back the window reaches it less.
    var light = mix(params.near, params.wall, smoothstep(params.fades.x, params.fades.y, far));
    light *= 1.0 - 0.10 * smoothstep(1.5, 4.5, abs(at.x));
    // What stands on it keeps the room's light from the place where it stands.
    for (var index = 0u; index < params.feet_count; index++) {
        let foot = params.feet[index];
        let off = max(distance(at, foot.xy) - foot.z, 0.0) / foot.w;
        light = vec4<f32>(light.rgb * (1.0 - 0.62 * exp(-3.2 * off) * step(far, params.level)), 1.0);
    }
    return vec4<f32>(light.rgb + 0.02 * (noise(at * 90.0) - 0.5), 1.0);
}
"""


def sweep(feet=(), front: float = 5, level: float = 7, radius: float = 2.4, wide: float = 20, near: str = "#b0aca4", wall: str = "#59595c",
          fades: tuple[float, float] = (1.5, 9.5), fine: tuple[int, int] = (2048, 1024)):
    """Paper that lies on the table and goes up behind it in one curve, pale at the foot and near black at the top.

    ``feet`` are what stands on it: across, toward the front, how far out it reaches, and over how far its shade dies away.
    """
    high = level + radius * pi / 2 + 3

    def at(across, down):
        far, aside = (1 - down) * high, (across - 0.5) * wide
        if far < level:
            return aside, 0, front - far
        turn = (far - level) / radius
        if turn < pi / 2:
            return aside, radius * (1 - cos(turn)), front - level - radius * sin(turn)
        return aside, radius + far - level - radius * pi / 2, front - level - radius
    return parametric(at, width_segments=2, height_segments=120, material=_paper(
        tuple(tuple(map(float, foot)) for foot in feet), (wide, high), fades, fine, front, level, near, wall))


@lru_cache(maxsize=64)
def _paper(feet: tuple, size: tuple[float, float], fades: tuple[float, float], fine: tuple[int, int], front: float, level: float,
           near: str, wall: str):
    paper = shader(SHEET, size=size, front=front, level=level, near=near, wall=wall, fades=fades, feet=list(feet))
    return material(color_texture=texture(paper, *fine), roughness=1, specular=0)


def lit(*things, panels=PANELS, **said):
    """Things on the paper. Their panels are mirrored once, as the lamps they are: the room round them is dark and has no picture of them."""
    room = kit.studio_surroundings({}, ground="#4a4845", wall="#262628")
    return kit.studio(*things, panels=panels, **{"reach": 1, "target": (0, 0.5, 0), "environment": room, "background": "#161617"} | said)


def ring(form: Form) -> float:
    """How far out the foot of a form stands."""
    line = form.smooth[0]
    return float(line[line[:, 1] < 0.02, 0].max()) if not form.width else form.width / 2


def shelf(pieces: Sequence[tuple[Form, Callable[..., object]] | None], wide: float, high: float, *, each: float = 1.12, up: float = 0.0,
          size: Callable[[Form], float] = lambda form: 1.0, lean: float = 13, samples: int = 4,
          wall: str = "#39393b", **said):
    """Pieces side by side on the paper, seen with no perspective, so that all are of one size: each a form and what makes one there.

    ``each`` is the room each has, in units, and ``up`` how far over the level of the feet the middle of the picture is, unless it is 0,
    which stands them a tenth of the height over the foot of it. ``wall`` is the paper where it goes up behind them.
    """
    count, tall = len(pieces), each * len(pieces) * high / wide
    things, feet = [], []
    for place, piece in enumerate(pieces):
        if piece is not None:
            form, make = piece
            x, times = each * (place - (count - 1) / 2), size(form)
            things.append(make(position=(x, 0, 0), scale=times))
            behind = float(np.mean([place[0] for place in form.outline if place[1] < 0.03])) * times
            feet += [(x + form.width * times * part, behind, 0.03, 0.09) for part in (-0.4, -0.2, 0, 0.2, 0.4)] if form.width else [
                (x, 0, ring(form) * times, 0.13)]
    middle, turn = up or 0.36 * tall, radians(lean)
    eye = camera((0, middle + 9 * sin(turn), 9 * cos(turn)), (0, middle, 0), orthographic=tall)
    paper = sweep(feet, near="#b6b2aa", wall=wall, fades=(3.9, 9.0), wide=max(12, 1.4 * each * count), fine=(1024, 512))
    return lit(*things, paper, eye, width=wide, height=high, flex_shrink=0, samples=samples, **said)
