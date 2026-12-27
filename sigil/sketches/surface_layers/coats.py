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


def dyed(color: str, coats: float = 1, **said) -> Material:
    """So many clear coats with a dye in them, as one body. White light that has gone into one coat and out again is ``color``.

    A body is dyed once however light comes to it, so the way in and the way out are both in the thickness it is told.
    """
    coat = 0.025
    return material(transmission=1, roughness=0, ior=1.5, thickness=2 * coat * coats, attenuation_color=color,
                    attenuation_distance=2 * coat, **said)


def satin(dull: float = 0.36) -> Material:
    """A varnish with a dull shine over a ground that stays sharp. How rough a clear body is blurs what is seen through it as well,
    so the body is smooth and has no shine, and the shine is a coat's."""
    return material(transmission=1, roughness=0, specular=0, clearcoat=1, clearcoat_roughness=dull)


AMBER, CANDY = "#dd9a4c", "#d8131f"


def wood(way: str = "along") -> Material:
    return material(color_texture=worn(WOOD[way]), roughness=0.75, normal_texture=worn(normal(WOOD[way], depth=1.2)))


GRIT = clouds(frequency=0.35, octaves=2, seed=8)
PILE = clouds(frequency=0.45, octaves=2, seed=5)
NAP = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.across;
    let bent = at + 0.7 * vec2(noise(at * 0.9), noise(at * 0.9 + 31.0));
    let turned = smoothstep(0.35, 0.65, noise(bent * vec2(1.6, 0.8) + 4.0));      // where a hand has laid the pile the other way
    return vec4(mix(params.away, params.toward, turned).rgb * (0.78 + 0.44 * noise(at * 130.0)), 1.0);
}
"""


def velvet(across: tuple[float, float] = (3, 2)) -> Material:
    """A short dense pile that is dark to look into and light along its edge, with so many marks of a hand ``across`` and down it."""
    fine = 2048, 1024
    return material("#260720", roughness=1, specular=0, sheen_roughness=0.45,
                    sheen_color_texture=worn(shader(NAP, across=across, away="#7f4170", toward="#ffa2de"), fine),
                    normal_texture=worn(normal(PILE, depth=2), fine))


def part(start: float, end: float, slant: float = 0.0, inside: str = "white", outside: str = "black"):
    """A drawing that is one thing from one place to another along a form, and another thing elsewhere. Its two ends lean as a coat's
    do on a form with that ``slant``."""
    return worn(shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let lean = params.slant * (uv.y - 0.5);
    let near = uv.x - lean * sqrt(max(sin(3.14159265 * uv.x), 0.0));
    let along = uv.x - lean * sqrt(max(sin(3.14159265 * near), 0.0));
    return mix(params.outside, params.inside, step(params.start, along) * step(along, params.end));
}
""", start=start, end=end, slant=slant, inside=inside, outside=outside), (2048, 1024))


SPECKS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * vec2(280.0, 140.0);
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


def dust(thick: float = 1.2) -> Material:
    """Grains that lie apart from each other, each of which hides what is under it."""
    return material(color_texture=worn(shader(SPECKS, thick=thick, color="#7a705c"), (4096, 2048)), alpha_mode="mask", roughness=1, specular=0)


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
