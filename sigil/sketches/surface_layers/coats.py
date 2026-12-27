"""The drawings a coat wears, and the coats and the grounds that go in any order."""

from sigil.compositor import shader
from sigil.fills import turbulence
from sigil.surface import normal
from sigil.world import Material, material, texture

SHEET = 1024, 512


def worn(drawing, size=SHEET):
    return texture(drawing, *size)


def clouds(*stops, frequency, octaves=4, seed=1):
    return turbulence(*(stops or ("black", "white")), type="fractalNoise", base_frequency=frequency, num_octaves=octaves, seed=seed)


# Grain that runs along the first of the two ways over a form, and along the second.
WOOD = {way: clouds("#5d3519", ("#8d5a30", 0.45), "#c99560", frequency=frequency, octaves=5, seed=3)
        for way, frequency in (("along", (0.004, 0.07)), ("down", (0.05, 0.003)))}

# A flake is a cell with a tip of its own, so each is a small mirror that looks its own way.
FLAKES = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.cells;
    var nearest = 9.0;
    var tip = vec2(0.0);
    for (var index = 0; index < 9; index++) {
        let cell = floor(at) + vec2(f32(index % 3), f32(index / 3)) - 1.0;
        let away = distance(at, cell + vec2(chance(cell), chance(cell + 17.0)));
        if (away < nearest) {
            nearest = away;
            let turn = 6.2831853 * chance(cell + 5.0);
            tip = params.tilt * chance(cell + 31.0) * vec2(cos(turn), sin(turn));
        }
    }
    return vec4(0.5 + 0.5 * tip, 0.5 + 0.5 * sqrt(1.0 - dot(tip, tip)), 1.0);
}
"""


def flakes(across: int, tilt: float = 0.34):
    """Metal flake, so many across a form, each tipped by chance up to the sine ``tilt``."""
    return texture(shader(FLAKES, cells=(2 * across, across), tilt=tilt), 4096, 2048)


def silver(across: int = 190, tilt: float = 0.34) -> Material:
    return material("#dcdee2", metallic=1, roughness=0.36, normal_texture=flakes(across, tilt))


def dyed(color: str, passes: float = 1, **said) -> Material:
    """A clear coat with a dye in it: after one pass white light is ``color``, after two it is that twice over."""
    return material(transmission=1, roughness=0, ior=1.5, thickness=0.05 * passes, attenuation_color=color,
                    attenuation_distance=0.05, **said)


AMBER, CANDY = "#dd9a4c", "#d8131f"


def wood(way: str = "along") -> Material:
    return material(color_texture=worn(WOOD[way]), roughness=0.75, normal_texture=worn(normal(WOOD[way], depth=1.2)))


GRIT = clouds(frequency=0.35, octaves=2, seed=8)
NAP = clouds(("#a05a90", 0.3), ("#ffb4e4", 0.7), frequency=(0.003, 0.02), octaves=5, seed=11)       # the pile, where a hand has turned it


def velvet() -> Material:
    return material("#3d0a34", roughness=1, specular=0, sheen_color_texture=worn(NAP), sheen_roughness=0.42)


def part(start: float, end: float, along: str = "u", inside: str = "white", outside: str = "black"):
    """A drawing that is one thing from one place to another along a form, and another thing elsewhere."""
    return worn(shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let along = select(uv.y, uv.x, params.across > 0.5);
    return mix(params.outside, params.inside, step(params.start, along) * step(along, params.end));
}
""", start=start, end=end, across=float(along == "u"), inside=inside, outside=outside))


SPECKS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * vec2(420.0, 210.0);
    let lies = params.thick * (0.45 + 1.1 * noise(uv * vec2(14.0, 7.0)));
    var found = vec4(0.0);
    for (var index = 0; index < 9; index++) {
        let cell = floor(at) + vec2(f32(index % 3), f32(index / 3)) - 1.0;
        let away = distance(at, cell + vec2(chance(cell), chance(cell + 17.0)));
        if (chance(cell + 41.0) < lies && away < 0.14 + 0.40 * chance(cell + 3.0)) {
            found = vec4(params.color.rgb * mix(0.72, 1.0, chance(cell + 7.0)), 1.0);
        }
    }
    return found;
}
"""


def dust(thick: float = 0.55) -> Material:
    """Grains that lie apart from each other, each of which hides what is under it."""
    return material(color_texture=worn(shader(SPECKS, thick=thick, color="#cfc6b2"), (4096, 2048)), alpha_mode="mask", roughness=1, specular=0)


LEAVES = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * vec2(9.0, 4.5) + 0.10 * (vec2(noise(uv * 60.0), noise(uv * 60.0 + 9.0)) - 0.5);
    let cell = floor(at);
    let near = min(fract(at), 1.0 - fract(at));
    let there = step(0.035, min(near.x, near.y)) * step(0.10, chance(cell + 5.0)) * step(0.11, noise(uv * vec2(96.0, 48.0)));
    return vec4(params.color.rgb * mix(0.86, 1.0, chance(cell)) * there, there);
}
"""


def gold_leaf() -> Material:
    """Squares of beaten gold laid side by side, with a gap here and there."""
    return material(color_texture=worn(shader(LEAVES, color="#f3b95a"), (4096, 2048)), alpha_mode="mask", metallic=1, roughness=0.3)
