"""What a line is made of and what has happened to it: a colour, and one drawing of causes that every word of the material reads."""

from collections.abc import Sequence
from typing import NamedTuple

from sigil import Path, paths
from sigil.compositor import shader
from sigil.surface import normal
from sigil.world import Material, group, material, model, texture

from metal_linework.lines import SECTIONS, STRANDS, cut_ends, edged, swept


class Plating(NamedTuple):
    color: str
    dull: str                                   # what it tarnishes to
    rough: float = 0.33


PLATINGS = {
    "Copper": Plating("#ee9a72", "#5a2618"),
    "Silver": Plating("#dcd8d0", "#4a4038"),
    "Gold": Plating("#f0c060", "#8a5a20"),
    "Tin": Plating("#c9ccce", "#6e6c68", 0.24),
    "Steel": Plating("#a4a9b0", "#4e4540", 0.42),
    "Under mask": Plating("#2f9a66", "#125a3c"),
}

# Three causes, in red, green and blue: a scratch, how hollow a place is, and how hot it was. All of it is in millimetres.
CAUSES = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = vec2(params.long, params.girth);
    let at = uv * size + params.seed;
    let along = noise(at * vec2(0.11, 5.0)) * 0.5 + noise(at * vec2(0.5, 9.0)) * 0.5;
    let across = noise(at * vec2(5.0, 0.2)) * 0.5 + noise(at * vec2(9.0, 0.6)) * 0.5;
    let aslant = vec2(0.8 * at.x - 0.6 * at.y, 0.6 * at.x + 0.8 * at.y);
    let ragged = noise(aslant * 0.9) + 0.6 * noise(aslant * 2.9) + 0.3 * noise(aslant * 7.0) - 0.95;
    var hollow = 1.0 - smoothstep(0.1, 1.0, min(uv.y, 1.0 - uv.y) * size.y / params.reach + 0.55 * ragged);
    for (var index = 0u; index < params.bends_count; index++) {
        let bend = params.bends[index];
        let inside = select(uv.y, 1.0 - uv.y, bend.z > 0.0) * size.y / params.reach;
        hollow = max(hollow, (1.0 - smoothstep(0.4, 1.9, inside + ragged)) * smoothstep(bend.y, 0.0, abs(at.x - params.seed - bend.x)));
    }
    var heat = 0.0;
    for (var index = 0u; index < params.joints_count; index++) {
        heat = max(heat, exp(-abs(at.x - params.seed - params.joints[index].x) / params.spread));
    }
    return vec4(mix(along, across, params.across), hollow, clamp(heat + 0.05 * ragged * smoothstep(0.0, 0.2, heat), 0.0, 1.0), 1.0);
}
"""
# The blows of a planishing hammer, or the cuts of an engine-turning tool, set along a line by distance.
TOOLED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * vec2(params.long, params.girth);
    var high = 0.5;
    if (params.tool == 1.0) {
        var near = 0.0;                         // a dish to every blow, and a soft ridge where two meet
        for (var index = 0; index < 25; index++) {
            let cell = floor(at / 1.5) + vec2(f32(index % 5), f32(index / 5)) - 2.0;
            let away = distance(at / 1.5, cell + 0.15 + 0.7 * vec2(chance(cell), chance(cell + 17.0)));
            near += exp(-14.0 * away * away);
        }
        high = clamp(-log(near) / 7.0, 0.0, 1.0);
    } else if (params.tool == 2.0) {
        for (var index = 0; index < 12; index++) {
            let cut = vec2(floor(at.x / 1.3) + f32(index / 3) - 1.0, floor(at.y / 1.7) + f32(index % 3) - 1.0);
            let away = distance(at, (cut + vec2(0.5 * abs(cut.y % 2.0), 0.5)) * vec2(1.3, 1.7));
            if (away < 1.12) { high = 0.5 + 0.4 * sin(away * 22.0); }
        }
    }
    return vec4(vec3(high), 1.0);
}
"""
READ = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let cause = sample(input0, uv);
    let hollow = cause.g * params.age;
    let heat = cause.b;
    let tin = params.tin * smoothstep(0.52, 0.56, heat);
    %s
}
"""
WORDS = {
    "color": "return vec4(mix(mix(params.metal.rgb, params.dull.rgb, hollow), vec3(0.80, 0.81, 0.82), tin), 1.0);",
    "roughness": "return vec4(vec3(mix(params.rough * mix(1.0, 0.55 + 0.9 * cause.r, params.brush) + 0.3 * hollow, 0.4, tin)), 1.0);",
    "iridescence": "let grown = params.heated * smoothstep(0.03, 0.2, heat) * (1.0 - 0.8 * hollow); "
                   "return vec4(vec3(clamp(0.3 * hollow + 0.62 * grown, 0.0, 1.0) * (1.0 - tin)), 1.0);",
    "iridescence_thickness": "return vec4(vec3(max(0.16 + 0.2 * hollow, params.heated * (0.12 + 0.52 * heat))), 1.0);",
}
RISES = "return vec4(vec3(0.5 + (0.5 * params.brush * (cause.r - 0.5) + params.struck * (sample(input1, uv).r - 0.5)) * (1.0 - tin)), 1.0);"

FINISHES = {
    "Polished": {"brush": 0, "drawn_out": 0, "rough": 0.12},
    "Brushed along": {},
    "Brushed across": {"across": 1},
    "Planished": {"tool": 1, "brush": 0, "drawn_out": 0, "rough": 0.16},
    "Engine turned": {"tool": 2, "brush": 0, "drawn_out": 0, "rough": 0.22},
}
DRAWN = {"brush": 0.5, "drawn_out": 0, "rough": 0.17}      # wire from the plate it was drawn through, smooth and hardly scratched


def causes(long: float, girth: float, *, across=0, reach=0.7, spread=6.0, joints: Sequence[float] = (), bends=(), seed=0.0):
    return shader(CAUSES, long=long, girth=girth, across=across, reach=reach, spread=spread, seed=seed, bends=[*bends],
                  joints=[(each,) for each in joints])


def worked(plating: str, long: float, girth: float, *, age=0.7, heated=0.0, tin=0.0, brush=1.0, drawn_out=0.85, rough: float | None = None,
           tool=0, density=8, **cause) -> Material:
    """A plating on a line so long and so far round, with all that has happened to it: each word reads one drawing of the causes."""
    metal = PLATINGS[plating]
    if plating == "Under mask":
        return lacquered()
    happened = causes(long, girth, **cause)
    struck = shader(TOOLED, long=long, girth=girth, tool=tool)
    told = {"metal": metal.color, "dull": metal.dull, "rough": metal.rough if rough is None else rough, "age": age, "heated": heated,
            "tin": tin, "brush": brush, "struck": min(tool, 1)}
    drawn = {word: texture(shader(READ % read, happened, **told), long, girth, density=density) for word, read in WORDS.items()}
    rises = shader(READ % RISES, happened, struck, **told)
    return material(metallic=1, **{f"{word}_texture": drawing for word, drawing in drawn.items()},
                    normal_texture=texture(normal(rises, depth=(0.03, 0.35, 0.12)[tool]), long, girth, density=density),
                    iridescence_ior=1.8, iridescence_thickness=320, anisotropy=drawn_out,
                    # A scratch sends the light out across itself, which is how the shine is said: a turn from the way of the brush.
                    anisotropy_rotation="0deg" if cause.get("across") else "90deg")


def lacquered() -> Material:
    """Copper under green lacquer, which runs thin on the shoulders and lies thick beside them. A coat has no colour of its own,
    so that of the lacquer is mixed into the metal's by hand."""
    ran = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let side = abs(uv.y - 0.5) * 2.0;
    let thin = smoothstep(0.42, 0.62, side) * smoothstep(0.95, 0.72, side);
    let over = mix(vec3(0.13, 0.47, 0.30), vec3(0.72, 0.47, 0.22), 0.75 * thin);
    return vec4(mix(over, vec3(0.06, 0.29, 0.20), smoothstep(0.8, 1.0, side)), 1.0);
}
""")
    return material(color_texture=texture(ran, 4, 64), metallic=0.25, roughness=0.45, clearcoat=1, clearcoat_roughness=0.08)


def plain(plating: str, rough: float = 0.14) -> Material:
    """A plating that no brush has been over: wire from the plate it was drawn through, or metal that was poured."""
    return material(PLATINGS[plating].color, metallic=1, roughness=rough)


class Route(NamedTuple):
    path: Path
    width: float
    section: str
    plating: str
    told: dict = {}                             # what worked() and swept() are told besides


BODILY = "swell", "rise", "over", "tapered", "step"


def girth_of(section) -> float:
    return float(edged(section).far[-1])


def bends_of(line: Path) -> list[tuple[float, float, float]]:
    return [(turn.distance, max(1.5, 0.8 * turn.length), 1 if turn.turn > 0 else -1) for turn in paths.corners(line, threshold_angle="10deg")]


def wrought(each: Route, *, cut=False, **told):
    """A line, or several, as bodies: the call by which every row, column and board is made."""
    told = each.told | told
    bodily = {word: told.pop(word) for word in BODILY if word in told}
    bodies = []
    for line in each.path.subpaths():
        if each.section in STRANDS:
            made = lacquered() if each.plating == "Under mask" else plain(each.plating, told.get("rough", 0.14))
            bodies.append(STRANDS[each.section](line, each.width, made, **{word: bodily[word] for word in ("over",) if word in bodily}))
            continue
        section = SECTIONS["lacquered" if (each.plating, each.section) == ("Under mask", "etched") else each.section](each.width)
        made = worked(each.plating, line.length(), girth_of(section), bends=bends_of(line), **told)
        bodies.append(model(swept(line, section, **bodily), material=made))
        if cut and not line.is_closed():
            bodies += cut_ends(line, section, plain(each.plating, 0.3))
    return group(*bodies)
