"""Ways to work a surface. Each takes a ``Piece`` and answers a material, and knows no outline and no body.

Of the piece it reads its ``sheet``, so that what it draws is as large on one body as on another, and its ``edge``, so that it is
worn, pooled or dark where a hand, molten glass or a cloth would have made it so. A surface is laid in layers, each a colour, how
much of a metal it is, how rough, and a mask of where it is.
"""

from typing import NamedTuple

from sigil.compositor import Node, shader, solid
from sigil.fills import turbulence
from sigil.surface import normal
from sigil.world import Material, material, texture

from .bodies import Piece

CLAY, LEAF, SOOT = "#8e3019", "#f6c768", "#1c130c"
SILVER = "#e9e6df"


def grey(amount: float) -> str:
    return f"rgb({255 * amount} {255 * amount} {255 * amount})"


def drawn(what) -> Node:
    return solid(grey(what)) if isinstance(what, (int, float)) else solid(what) if isinstance(what, str) else what


MIXED = "fn shade(uv: vec2<f32>) -> vec4<f32> { return mix(sample(input0, uv), sample(input1, uv), sample(input2, uv).r); }"


class Layer(NamedTuple):
    color: str | Node
    metallic: float
    roughness: float | Node
    where: Node | float = 1


def layered(piece: Piece, *layers: Layer, fine: float = 1, **said) -> Material:
    """Layers over one another, the first of them everywhere, as one material on a piece. ``fine`` is its texture's pixels a millimetre."""
    maps = {}
    for word in ("color", "metallic", "roughness"):
        made = drawn(getattr(layers[0], word))
        for layer in layers[1:]:
            made = shader(MIXED, made, drawn(getattr(layer, word)), drawn(layer.where))
        maps[f"{word}_texture"] = on(piece, made, fine)
    maps["normal_texture"] = maps["clearcoat_normal_texture"] = on(piece, shader(HAND, sheet=piece.sheet, slope=0.05))
    maps["clearcoat"] = 0                               # a map of how a coat faces brings a coat, unless it is said that there is none
    return material(**maps | said)


def on(piece: Piece, drawing: Node, fine: float = 1):
    """A drawing in millimetres, laid over the whole sheet of a piece."""
    return texture(drawing, *piece.sheet, density=fine)


# No hand makes a plane. A face that is one mirrors a single place of the room, and is all of one brightness; this one, which leans a
# little from true from place to place, mirrors what is round that too. A step of the map is a large part of so small a lean, so each
# pixel is a step more or less by chance.
HAND = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let place = uv * params.sheet;
    let round = vec2(params.sheet.x, 0.0);                                         // a sheet may be joined end to end
    let joined = smoothstep(0.0, 40.0, place.x);
    let lean = 2.0 * mix(vec2(noise((place + round) * 0.034), noise((place + round) * 0.034 + 71.0)),
                         vec2(noise(place * 0.034), noise(place * 0.034 + 71.0)), joined) - 1.0;
    let step = (vec2(chance(floor(place)), chance(floor(place) + 9.0)) - 0.5) / 127.0;
    return vec4(0.5 + 0.5 * params.slope * lean + 0.5 * step, 1.0, 1.0);
}
"""


# Masks. Each is white where something has happened to the piece, more or less by chance.

NEAR = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let edge = sample(input0, uv);
    let amount = select(edge.r, edge.g, params.hollow > 0.5) + params.chance * (sample(input1, uv).r - 0.5);
    return vec4(vec3(params.most * smoothstep(params.from, params.from + params.over, amount)), 1.0);
}
""".replace("params.from", "params.begins")


def clouds(frequency, octaves=4, seed=1, *stops):
    return turbulence(*(stops or ("black", "white")), type="fractalNoise", base_frequency=frequency, num_octaves=octaves, seed=seed)


def rubbed(piece: Piece, begins=0.72, over=0.1, chance=0.9, seed=4, most=1) -> Node:
    """Where a hand or a cloth goes first: the edges that stand out."""
    return shader(NEAR, piece.edge, clouds(0.09, 5, seed), hollow=0, begins=begins, over=over, chance=chance, most=most)


def gathered(piece: Piece, begins=0.3, over=0.5, chance=0.5, seed=7, most=1) -> Node:
    """Where dirt stays: in the hollows."""
    return shader(NEAR, piece.edge, clouds(0.12, 4, seed), hollow=1, begins=begins, over=over, chance=chance, most=most)


SQUARES = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let place = (uv - 0.5) * params.sheet + vec2(11.0, 7.0);
    let square = floor(place / params.leaf);
    let within = fract(place / params.leaf) * params.leaf;
    let tear = 1.4 * noise(place * 0.35);
    let lap = 1.0 - smoothstep(1.2, 2.2, min(within.x, within.y) + tear - 0.7);     // where it lies over the one before
    let tone = 0.86 + 0.14 * chance(square) + 0.10 * lap;
    return vec4(mix(params.dull.rgb, params.leafed.rgb, tone), 1.0);
}
"""


def leaf(piece: Piece) -> Node:
    """Gold leaf as it is laid, in squares of 40 mm that lap."""
    return shader(SQUARES, sheet=piece.sheet, leaf=40, dull="#b98a35", leafed=LEAF)


ENGINE = """
fn saw(at: f32) -> f32 { return abs(fract(at) - 0.5) * 2.0; }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let place = (uv - 0.5) * params.sheet;
    var line = place.y / params.apart;
    var wave = 0.5 * cos(place.x * 6.2831853 / (3.4 * params.apart));
    if (params.sheet.x < 1.2 * params.sheet.y) {
        line = length(place) / params.apart;
        wave = 0.5 * cos(36.0 * atan2(place.y, place.x));
    }
    let cut = min(saw(line + wave), saw(line - wave));
    return vec4(vec3(sqrt(cut)), 1.0);
}
"""


APART = 3.6             # millimetres from one cut of the engine to the next


def barleycorn(piece: Piece, apart: float = APART) -> Node:
    """Barleycorn: a wave cut again and again, each over the last with its crests in the other's troughs. A square sheet
    is turned on the rose engine, round its middle, and a long one goes along the straight-line engine."""
    return shader(ENGINE, sheet=piece.sheet, apart=apart)


# The surfaces.

def silver(piece: Piece, **said) -> Material:
    """Satin silver, blackened with sulphur and wiped, so that the black stays where the cloth did not reach."""
    return layered(piece, Layer(SILVER, 1, 0.2), Layer("#2b2925", 0.6, 0.6, gathered(piece, 0.25, 0.7, 0.4, most=0.7)), **said)


GLASS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let edge = sample(input0, uv);
    let deep = params.deep * (1.0 - params.thins * smoothstep(0.1, 1.0, edge.r)) + params.pools * edge.g;
    let light = params.metal.rgb * pow(params.kept, vec3(2.0 * deep));              // it goes down, and comes back
    return vec4(pow(light, vec3(1.0 / 2.2)), 1.0);
}
"""
SKIN = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let edge = sample(input0, uv);
    return vec4(vec3(0.2 - 0.2 * edge.r + 0.4 * edge.g + 0.6 * noise(uv * params.sheet * 0.034)), 1.0);
}
"""
BLUE, RED = (0.05, 0.26, 0.74), (0.74, 0.03, 0.05)     # what is left of each colour after 1 mm


def engraved(piece: Piece, depth: float = 0.8, fine: float = 1, **said) -> Material:
    """Silver from the engine, bright in every cut."""
    return silver(piece, fine=fine, **dict(normal_texture=on(piece, normal(barleycorn(piece), depth=depth), fine)) | said)


def enamel(piece: Piece, kept=BLUE, deep: float = 0.7, pools: float = 1.1, fine: float = 1, **said) -> Material:
    """Glass melted over engine-turned silver. It runs off what stands out and pools in the hollows, so it is pale at an arris and
    deep at a wall, and its own skin is smooth over the cuts."""
    color = shader(GLASS, piece.edge, metal=(0.9, 0.89, 0.86), kept=kept, deep=deep, thins=0.72, pools=pools)
    return material(**dict(color_texture=on(piece, color, fine), metallic=1, roughness=0.22,
                           normal_texture=on(piece, normal(barleycorn(piece), depth=0.6), fine), clearcoat=1, clearcoat_roughness=0.03,
                           clearcoat_normal_texture=on(piece, normal(shader(SKIN, piece.edge, sheet=piece.sheet), depth=1.6), fine)) | said)


NOT = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(1.0 - sample(input0, uv).rgb, 1.0); }"


def gilders(piece: Piece) -> list[Layer]:
    """What a gilder lays, in order: gesso, clay, leaf. Then hands take the leaf from the edges, and dirt settles in the hollows."""
    return [Layer("#ece4d3", 0, 0.9), Layer(CLAY, 0, 0.6), Layer(leaf(piece), 1, 0.2), Layer(CLAY, 0, 0.6, rubbed(piece)),
            Layer(SOOT, 0, 0.9, gathered(piece, most=0.6))]


def gilding(piece: Piece, **said) -> Material:
    """Water gilding."""
    return layered(piece, *gilders(piece), **said)


def founders(piece: Piece) -> list[Layer]:
    """The gilder's drawing read the other way: brown all over, green where water stood, and bright again where it is touched."""
    return [Layer("#cf8f5a", 1, 0.42), Layer("#54301c", 0.75, 0.42),
            Layer(clouds(0.2, 4, 3, ("#3f6b5a", 0.3), ("#86a794", 0.7)), 0, 0.92, gathered(piece, 0.45, 0.3, 0.8)),
            Layer("#e0a066", 1, 0.2, rubbed(piece, 0.5, 0.45, 0.5))]


def bronze(piece: Piece, **said) -> Material:
    """Bronze with its patina, waxed."""
    return layered(piece, *founders(piece), **dict(clearcoat=0.5, clearcoat_roughness=0.2) | said)


def steel(piece: Piece, fine: float = 1, **said) -> Material:
    """Blued by heat, which gets into an edge from two sides and so has gone further there."""
    film = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(0.74 + 0.26 * sample(input0, uv).r), 1.0); }", piece.edge)
    return material(**dict(color="#9d9691", metallic=1, roughness=0.2, iridescence=0.9, iridescence_ior=1.9, iridescence_thickness=114,
                           iridescence_thickness_texture=on(piece, film, fine)) | said)


def lacquer(piece: Piece, **said) -> Material:
    """Black over red, polished, and rubbed through to the red where it is held."""
    return layered(piece, Layer("#9c1c14", 0, 0.5), Layer("#0b090a", 0, 0.5, shader(NOT, rubbed(piece, 0.78, 0.16, 0.6))),
                           clearcoat=1, clearcoat_roughness=0.1, **said)


CHEQUER = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let square = floor((uv - 0.5) * params.squares);
    let dark = abs(square.x + square.y) % 2.0;
    let first = step(abs(square.x), 0.5) * step(abs(square.y), 0.5);
    return vec4(mix(mix(vec3(0.86, 0.84, 0.78), vec3(0.11, 0.11, 0.10), dark), vec3(0.89, 0.0, 0.17), first), 1.0);
}
"""


def chequered(piece: Piece, side: float | None = 10) -> Material:
    """Squares ``side`` millimetres across, or without one ten of them each way, whatever the piece."""
    squares = tuple(length / side for length in piece.sheet) if side else (10, 10)
    return material(color_texture=on(piece, shader(CHEQUER, squares=squares), 2), roughness=0.5)


SURFACES = {"silver": silver, "engraved": engraved, "enamel": enamel, "gilding": gilding, "bronze": bronze, "steel": steel, "lacquer": lacquer}
