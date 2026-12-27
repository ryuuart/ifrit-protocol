"""What stands round a flame. The flame is at 0, and a shade knows nothing of it.

Each call answers bodies: what cuts the light, what is seen of the paper or the glass, and what those are held by.
"""

from contextlib import contextmanager
from math import cos, pi, sin, tau

import numpy as np

from lantern_room.pictures import UNIT
from sigil.compositor import shader
from sigil.world import cuboid, cylinder, group, lathe, texture, torus
from sigil.world import material as worn

_black = False                                  # whether what is made now is only to stand in the light


@contextmanager
def in_black():
    """All that is made in here gives no light back, and stops it as it does otherwise: what is left to be seen is the air."""
    global _black
    _black = True
    try:
        yield
    finally:
        _black = False


def material(color="white", **said):
    """What a body is made of, as :func:`sigil.world.material` has it, or that in black, with the holes it has."""
    if not _black:
        return worn(color, **said)
    kept = {word: said[word] for word in ("color_texture", "alpha_mode", "double_sided") if word in said}
    return worn("black", roughness=1, specular=0, **kept)


TIN = lambda: material("#3a3e42", metallic=0.6, roughness=0.45, double_sided=True)

STARS = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let line = (uv.y - 0.14) * params.lines / 0.72;
    let odd = 0.5 * abs(floor(line) % 2.0);
    let star = abs(vec2(fract(uv.x * params.round + odd), fract(line)) - 0.5);
    let hole = vec2(fract(uv.x * params.round + odd + 0.5), fract(line)) - 0.5;
    let points = min(max(star.x, star.y), (star.x + star.y) * 0.7071);
    let open = max(1.0 - smoothstep(0.235, 0.25, points), 1.0 - smoothstep(0.10, 0.115, length(hole)));
    return vec4(params.metal.rgb, 1.0 - open * step(0.0, line) * step(line, params.lines));
}
""", round=20, lines=9, metal="#c99046")        # two squares laid over one another, with a round hole between each two

RIBS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let up = (uv.y - 0.5) * 2.0;
    let rib = 0.6 + 0.4 * smoothstep(0.03, 0.2, abs(fract(uv.y * 17.0) - 0.5));
    let at = vec2(abs(fract(uv.x * params.cuts + 0.5) - 0.5) * 6.2832 / params.cuts, (uv.y - 0.5) * 1.6);
    let moon = step(length(at), 0.34) * step(0.27, length(at - vec2(0.0, 0.13)));
    return vec4(params.color.rgb * rib * mix(1.0, mix(0.32, 1.0, exp(-2.6 * up * up)), params.lit), 1.0 - moon * step(0.5, params.cuts));
}
"""                                             # hoops across paper, brightest where that is nearest to its flame


def _swelling() -> np.ndarray:
    """The side of the brass lantern: how far out it is at each height, from its foot up."""
    y = np.linspace(-0.6, 0.52, 40)
    return np.stack([0.345 * np.cos((y + 0.04) / 0.62 * pi / 2 * 0.98).clip(0.02) ** 0.62, y], 1)


def star(line: int, at: int) -> np.ndarray:
    """Where the middle of a star is in the brass: which line of them from the top, and which in that from the back round."""
    side = _swelling()
    along = np.append(0, np.hypot(*np.diff(side, axis=0).T).cumsum())
    out, up = (np.interp(1 - 0.14 - 0.72 * (line + 0.5) / 9, along / along[-1], part) for part in side.T)
    turn = tau * ((at + 0.5 + 0.5 * (line % 2)) / 20 - 0.5)
    return np.array([out * sin(turn), up, out * cos(turn)])


def pierced():
    """A brass lantern, cut through by a drawing, with a neck and a drop soldered on."""
    cut = material(color_texture=texture(STARS, 2048, 1024), metallic=1, roughness=0.35, alpha_mode="mask", double_sided=True)
    solid = material("#c99046", metallic=1, roughness=0.3, double_sided=True)
    return [lathe([*map(tuple, _swelling())], segments=96, material=cut),
            lathe([(0.13, 0.49), (0.09, 0.53), (0.02, 0.58), (0.035, 0.63), (0, 0.66)], segments=48, material=solid),
            lathe([(0, -0.72), (0.03, -0.69), (0.015, -0.65), (0.07, -0.61), (0.135, -0.57)], segments=48, material=solid)]


def papered(color="#ff6a86", cuts: int = 0, glow: float = 3.2, radius: float = 0.46):
    """A paper globe. The renderer lets no light through a body, so a whole one casts no shadow and its flame is as large
    as it is; the glow of its skin is a drawing. One that is cut casts, and is dark but for the cut."""
    y, card = np.linspace(-0.8, 0.8, 33) * radius, material("#0f0d0c", double_sided=True)
    ribbed, lit_through = (texture(shader(RIBS, color=color, cuts=cuts, lit=lit), 2048, 1024) for lit in (0, 1))
    skin = material(color_texture=ribbed, roughness=0.9, emissive_texture=lit_through, emissive_strength=glow / UNIT, alpha_mode="mask",
                    double_sided=True)
    return [lathe([*zip(np.sqrt(radius ** 2 - y ** 2), y)], segments=96, material=skin, cast_shadow=bool(cuts)),
            *(torus(0.28, 0.012, position=(0, side * 0.8 * radius, 0), material=card, cast_shadow=bool(cuts)) for side in (-1, 1)),
            lathe([(0, 0.83 * radius), (0.28, 0.81 * radius)], segments=48, material=card, cast_shadow=bool(cuts))]


GLASSES = {"Ruby": "#ff2412", "Amber": "#ff9d12", "Cobalt": "#2348ff", "Emerald": "#12d25a"}
PANES = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let along = uv.x * params.round;
    let up = (uv.y - 0.08) * params.lines / 0.84;
    let at = vec2(along + up * 0.5, along - up * 0.5);
    let pane = floor(at);
    let level = pane.x - pane.y;
    let place = floor((pane.x + pane.y) * 0.5);
    let glass = 2.0 * (((level % 2.0) + 2.0) % 2.0) + (((place % 2.0) + 2.0) % 2.0);
    let edge = 0.5 - max(abs(fract(at.x) - 0.5), abs(fract(at.y) - 0.5));
    let is = step(params.lead, edge) * step(abs(glass - params.only), 0.5) * step(0.0, up) * step(up, params.lines);
    return vec4(params.color.rgb * mix(0.35, 1.0, smoothstep(0.0, 0.5, edge)), mix(1.0 - is, is, params.inside));
}
"""                                             # quarries of glass set in lead, of which one colour is open and the others are shut


def glazed(glass: str, glow: float = 1.6):
    """A lantern of coloured glass, by one of its colours: the panes of that are holes, with what is seen of them behind, and the
    rest is lead."""
    color, only = GLASSES[glass], [*GLASSES].index(glass)
    lead, panes = (texture(shader(PANES, round=18, lines=13, lead=0.06, only=only, inside=inside, color=color if inside else "#0b0b0c"),
                           2048, 1024) for inside in (0, 1))
    y = np.linspace(-0.44, 0.4, 40)
    out = 0.31 * np.cos((y - 0.02) / 0.46 * pi / 2 * 0.95).clip(0.02) ** 0.42
    solid = material("#17181a", metallic=0.6, roughness=0.5, double_sided=True)
    return [lathe([*zip(out, y)], segments=96, material=material(color_texture=lead, metallic=0.5, roughness=0.6, alpha_mode="mask",
                                                                 double_sided=True)),
            lathe([*zip(out - 0.006, y)], segments=96, cast_shadow=False, material=material(
                "black", color_texture=panes, emissive=color, emissive_strength=glow / UNIT, alpha_mode="mask", double_sided=True)),
            lathe([(0.2, 0.37), (0.1, 0.45), (0.03, 0.5), (0.04, 0.55), (0, 0.58)], segments=48, material=solid),
            lathe([(0, -0.56), (0.03, -0.54), (0.02, -0.5), (0.1, -0.46), (0.2, -0.41)], segments=48, material=solid)]


def caged():
    """A storm lantern: a tank, a hood, six wires and two rings."""
    tin = TIN()
    around = [tau * at / 6 + 0.2 for at in range(6)]
    return [*(cylinder(0.01, 0.48, position=(0.19 * sin(angle), 0, 0.19 * cos(angle)), material=tin) for angle in around),
            *(torus(0.195, 0.008, position=(0, y, 0), material=tin) for y in (-0.09, 0.09)),
            lathe([(0, -0.4), (0.21, -0.4), (0.24, -0.38), (0.21, -0.24), (0.1, -0.22), (0, -0.22)], segments=64, material=tin),
            lathe([(0, 0.24), (0.25, 0.23), (0.09, 0.37), (0.08, 0.46), (0.1, 0.47), (0.1, 0.5), (0, 0.5)], segments=64, material=tin),
            torus(0.2, 0.006, position=(0, 0.5, 0), rotation=(pi / 2, 0.5, 0), material=tin)]


def louvred(apart: float = 0.1, rings: int = 8):
    """Tin rings that lie level, the flame between the middle two, so that light leaves in flat sheets."""
    tin = TIN()
    levels = [apart * (at - (rings - 1) / 2) for at in range(rings)]
    return [*(lathe([(0.2, y), (0.3, y), (0.3, y + 0.004), (0.2, y + 0.004), (0.2, y)], segments=64, material=tin) for y in levels),
            *(cylinder(0.008, levels[-1] - levels[0], position=(0.3 * sin(angle), 0, 0.3 * cos(angle)), material=tin)
              for angle in (0.5, 0.5 + tau / 3, 0.5 + 2 * tau / 3)),
            lathe([(0.3, levels[-1]), (0.05, levels[-1] + 0.14), (0, levels[-1] + 0.14)], segments=64, material=tin)]


def hooded():
    """A railwayman's hand lamp, which looks along z through a lens at 0, and by a small glass at its back tells that it burns."""
    tin, brass = material("#97a19d", metallic=0.2, roughness=0.4, double_sided=True), material("#c99046", metallic=1, roughness=0.3)
    return [cuboid(0.3, 0.42, 0.3, radius=0.02, position=(0, 0, -0.24), material=tin),
            cylinder(0.1, 0.1, position=(0, 0.26, -0.24), material=tin), cylinder(0.13, 0.03, position=(0, 0.32, -0.24), material=tin),
            group(lathe([(0.115, 0), (0.115, 0.12), (0.13, 0.12), (0.13, 0), (0.115, 0)], segments=48, material=tin),
                  position=(0, 0, -0.1), rotation=(pi / 2, 0, 0)),
            torus(0.125, 0.012, position=(0, 0, 0.02), rotation=(pi / 2, 0, 0), material=brass),
            torus(0.062, 0.012, position=(0, 0.02, -0.395), rotation=(pi / 2, 0, 0), material=brass),
            torus(0.13, 0.01, position=(0, 0.33, -0.24), rotation=(pi / 2, 0, 0), material=brass),
            *(cylinder(0.018, 1, position=(0.15 * sin(angle), -0.7, 0.15 * cos(angle) - 0.24), material=tin) for angle in (0.5, 2.6, 4.7)),
            cylinder(0.2, 0.035, position=(0, -0.225, -0.24), material=tin)]


def canned():
    """The housing of the spot in the ceiling."""
    return [group(lathe([(0.1, 0), (0.1, 0.4), (0.05, 0.48), (0, 0.48)], segments=48, material=TIN()), rotation=(-pi / 2, 0, 0),
                  position=(0, 0, 0.12))]
