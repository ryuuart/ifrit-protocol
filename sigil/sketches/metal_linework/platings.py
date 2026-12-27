"""What a line is made of and what has happened to it: a colour, and one drawing of causes that every word of the material reads."""

from collections.abc import Sequence
from typing import NamedTuple

import numpy as np

from sigil import Path, paths
from sigil.compositor import shader
from sigil.surface import normal
from sigil.world import Material, group, material, model, texture

from metal_linework.lines import SECTIONS, STRANDS, SUNK, cut_ends, edged, shoulder, swept


class Plating(NamedTuple):
    color: str
    first: str                                  # what it turns to at first, where it is hollow
    dull: str                                   # and in the end
    turns: float                                # how readily it does: 0 never
    rough: float = 0.33


PLATINGS = {
    "Copper": Plating("#dc8055", "#bb6a44", "#6b3c2e", 1),
    "Silver": Plating("#dcd8d0", "#d6bd8a", "#6a5660", 1),
    "Gold": Plating("#f0c060", "#f0c060", "#f0c060", 0),
    "Tin": Plating("#c9ccce", "#b4b6b6", "#8a8a88", 0.35, 0.24),
    "Steel": Plating("#a4a9b0", "#917a6a", "#7a4a32", 0.7, 0.42),
    "Under mask": Plating("#2f9a66", "#2f9a66", "#125a3c", 0),
}

# Three causes, in red, green and blue: a scratch, how hollow a place is, and how hot it was. All of it is in millimetres. The walls of
# a line are of one tone, its shoulder is where every thumb goes, and what is ragged lies inside that, so an edge stays an edge.
CAUSES = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = vec2(params.long, params.girth);
    let at = uv * size + params.seed;
    let along = noise(at * vec2(0.11, 5.0)) * 0.5 + noise(at * vec2(0.5, 9.0)) * 0.5;
    let across = noise(at * vec2(5.0, 0.2)) * 0.5 + noise(at * vec2(9.0, 0.6)) * 0.5;
    let aslant = vec2(0.8 * at.x - 0.6 * at.y, 0.6 * at.x + 0.8 * at.y);
    let ragged = noise(aslant * 0.9) + 0.6 * noise(aslant * 2.9) + 0.3 * noise(aslant * 7.0) - 0.95;
    let inward = min(uv.y, 1.0 - uv.y) * size.y - params.wall;
    var hollow = 1.0 - smoothstep(0.1, 1.0, inward / params.reach + 0.3 * ragged * smoothstep(0.0, 0.5 * params.reach, inward));
    for (var index = 0u; index < params.bends_count; index++) {
        let bend = params.bends[index];
        let inside = (select(uv.y, 1.0 - uv.y, bend.z > 0.0) * size.y - params.wall) / params.reach;
        hollow = max(hollow, (1.0 - smoothstep(0.4, 1.9, inside + ragged)) * smoothstep(bend.y, 0.0, abs(at.x - params.seed - bend.x)));
    }
    if (params.wall > 0.0) { hollow = mix(0.42 * smoothstep(-0.02, -0.08, inward), hollow, smoothstep(0.06, 0.16, inward)); }
    var heat = 0.0;
    for (var index = 0u; index < params.joints_count; index++) {
        heat = max(heat, exp(-abs(at.x - params.seed - params.joints[index].x) / params.spread));
    }
    return vec4(mix(along, across, params.across), hollow, clamp(heat + 0.05 * ragged * smoothstep(0.0, 0.2, heat), 0.0, 1.0), 1.0);
}
"""
# The blows of a planishing hammer, or the spots of an engine-turning tool, set along a line by distance: how high in red, and in green and
# blue the way the cut runs there, which for a spot is round its middle.
SPOT, STEP = 2.3, 1.4
TOOLED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * vec2(params.long, params.girth);
    var high = 0.5;
    var way = vec2(1.0, 0.0);
    if (params.tool == 1.0) {
        var near = 0.0;                         // a shallow dish to every blow, and a soft ridge where two meet
        for (var index = 0; index < 25; index++) {
            let cell = floor(at / 2.5) + vec2(f32(index % 5), f32(index / 5)) - 2.0;
            let away = distance(at / 2.5, cell + 0.2 + 0.6 * vec2(chance(cell), chance(cell + 17.0)));
            near += exp(-5.0 * away * away);
        }
        high = clamp(-log(near) / 1.6 + 0.35, 0.0, 1.0);
    } else if (params.tool == 2.0) {
        let row = floor((at.y - 0.5 * params.girth) / STEP + 0.5);
        for (var index = 0; index < 9; index++) {           // each spot is ground over a part of the one before and of the row before
            let spot = vec2(floor(at.x / STEP) + f32(index % 3) - 1.0, row + f32(index / 3) - 1.0);
            let out = at - vec2((spot.x + 0.5 + 0.5 * abs(spot.y % 2.0)) * STEP, 0.5 * params.girth + spot.y * STEP);
            let away = length(out);
            if (away < 0.5 * SPOT) {
                high = 0.5 + 0.5 * cos(away / (0.5 * SPOT) * 4.5 * 6.2832);
                way = vec2(-out.y, out.x) / max(away, 0.001);
            }
        }
    }
    return vec4(high, 0.5 + 0.5 * way, 1.0);
}
""".replace("STEP", str(STEP)).replace("SPOT", str(SPOT))
# Oxide is a film, thicker the hotter it was, and its colour goes by how thick it is: orange, purple, blue, and pale beside the solder.
READ = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let cause = sample(input0, uv);
    let hollow = cause.g * params.age;
    let tin = params.tin * smoothstep(0.52, 0.56, cause.b);
    let hot = params.heated * clamp(1.0 + log(max(cause.b, 0.001) / 0.54) / 2.1, 0.0, 1.0);
    let film = smoothstep(0.0, 0.12, hot) * params.grows;
    %s
}
"""
WORDS = {
    "color": "let stained = mix(mix(params.metal.rgb, params.first.rgb, smoothstep(0.0, 0.45, hollow)), params.dull.rgb, "
             "smoothstep(0.3, 1.0, hollow)); return vec4(mix(mix(stained, vec3(0.86, 0.78, 0.70) * (1.0 - 0.5 * hollow), film), "
             "vec3(0.80, 0.81, 0.82), tin), 1.0);",
    "roughness": "return vec4(vec3(mix(params.rough * mix(1.0, 0.55 + 0.9 * cause.r, params.brush) + 0.3 * hollow, 0.4, tin)), 1.0);",
    "iridescence": "return vec4(vec3(film * (1.0 - tin)), 1.0);",
    "iridescence_thickness": "return vec4(vec3((22.0 + 130.0 * hot) / 320.0), 1.0);",
}
RISES = "return vec4(vec3(0.5 + (0.5 * params.brush * (cause.r - 0.5) + params.struck * (sample(input1, uv).r - 0.5)) * (1.0 - tin)), 1.0);"
SPUN = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let way = sample(input0, uv).gb * 2.0 - 1.0;
    return vec4(0.5 + 0.5 * way.y, 0.5 + 0.5 * way.x, 1.0, 1.0);    // across the cut, counted upward
}
"""

FINISHES = {
    "Polished": {"brush": 0, "drawn_out": 0, "rough": 0.12},
    "Brushed along": {},
    "Brushed across": {"across": 1},
    "Planished": {"tool": 1, "brush": 0, "drawn_out": 0, "rough": 0.2},
    "Engine turned": {"tool": 2, "brush": 0, "rough": 0.26},
}
DRAWN = {"brush": 0.5, "drawn_out": 0, "rough": 0.17}      # wire from the plate it was drawn through, smooth and hardly scratched


def causes(long: float, girth: float, *, wall=0.0, across=0, reach=0.7, spread=6.0, joints: Sequence[float] = (), bends=(), seed=0.0):
    return shader(CAUSES, long=long, girth=girth, wall=wall, across=across, reach=reach, spread=spread, seed=seed, bends=[*bends],
                  joints=[(each,) for each in joints])


def worked(plating: str, long: float, girth: float, *, age=0.7, heated=0.0, tin=0.0, brush=1.0, drawn_out=0.7, rough: float | None = None,
           tool=0, density=8, reach: float | None = None, **cause) -> Material:
    """A plating on a line so long and so far round, with all that has happened to it: each word reads one drawing of the causes.

    One ``age`` is a true answer for every metal, since each turns as readily as it does: gold never.
    """
    metal = PLATINGS[plating]
    happened = causes(long, girth, reach=min(0.7, 0.16 * girth) if reach is None else reach, **cause)
    struck = shader(TOOLED, long=long, girth=girth, tool=tool)
    told = {"metal": metal.color, "first": metal.first, "dull": metal.dull, "rough": metal.rough if rough is None else rough,
            "age": age * metal.turns, "grows": min(1, 3 * metal.turns), "heated": heated, "tin": tin, "brush": brush, "struck": min(tool, 1)}
    drawn = {word: texture(shader(READ % read, happened, **told), long, girth, density=density) for word, read in WORDS.items()}
    rises = shader(READ % RISES, happened, struck, **told)
    spun = {"anisotropy_texture": texture(shader(SPUN, struck), long, girth, density=density)} if tool == 2 else {
        # A scratch sends the light out across itself, which is how the shine is said: a turn from the way of the brush.
        "anisotropy_rotation": "0deg" if cause.get("across") else "90deg"}
    return material(metallic=1, **{f"{word}_texture": drawing for word, drawing in drawn.items()},
                    normal_texture=texture(normal(rises, depth=(0.09, 0.24, 0.055)[tool]), long, girth, density=density),
                    iridescence_ior=2.4, iridescence_thickness=320, anisotropy=drawn_out, **spun)


LACQUER = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let inward = min(uv.y, 1.0 - uv.y) * params.girth;
    let thin = params.glows * smoothstep(0.17, 0.05, abs(inward - params.shoulder));
    let run = 0.5 + 0.5 * noise(vec2(uv.x * params.long * 0.25, 3.0));
    let over = mix(params.foot.rgb, params.top.rgb, smoothstep(0.0, params.shoulder + 0.25, inward));
    return vec4(mix(over, params.copper.rgb, 0.75 * thin * run), 1.0);
}
"""


def lacquered(long: float, girth: float, at_shoulder: float = 0.0) -> Material:
    """Copper under green lacquer, which runs thin on a shoulder: there the copper glows, in a line a sixth of a millimetre wide. A line
    with no shoulder has none. A coat has no colour of its own, so that of the lacquer is mixed into the metal's by hand."""
    ran = shader(LACQUER, long=long, girth=girth, shoulder=at_shoulder or 0.3, glows=float(at_shoulder > 0), top="#227a4e", foot="#104a30",
                 copper="#c98a4a")
    return material(color_texture=texture(ran, long, girth, density=14), metallic=0.25, roughness=0.45, clearcoat=0.5, clearcoat_roughness=0.32)


def plain(plating: str, rough: float = 0.14) -> Material:
    """A plating that no brush has been over: wire from the plate it was drawn through, metal that was poured, or the face a saw left."""
    return material(PLATINGS[plating].color, metallic=1, roughness=rough)


class Route(NamedTuple):
    path: Path
    width: float
    section: str
    plating: str
    told: dict = {}                             # what worked() and swept() are told besides, and how ``thick`` it was etched


BODILY = "swell", "rise", "over", "tapered", "step"


def girth_of(section) -> float:
    return float(edged(section).far[-1])


def bends_of(line: Path) -> list[tuple[float, float, float]]:
    return [(turn.distance, max(1.5, 0.8 * turn.length), 1 if turn.turn > 0 else -1) for turn in paths.corners(line, threshold_angle="10deg")]


def section_of(each: Route) -> list:
    """The section a line has: lacquer over an etched one lies round what it covers."""
    name = "lacquered" if (each.plating, each.section) == ("Under mask", "etched") else each.section
    thick = (each.told["thick"],) if "thick" in each.told and name in ("etched", "lacquered") else ()
    return SECTIONS[name](each.width, *thick)


def coated(each: Route, line: Path, section) -> Material:
    """The lacquer on a line. Its shoulder is where the copper under it has one."""
    across = np.asarray(section)[:, 0]
    covered = each.section == "etched" and edged(section).far[np.argmax(edged(section).at[:, 0] < max(across) - 0.17 - 0.3 * max(
        up for _, up in section))]
    return lacquered(line.length(), girth_of(section), float(covered))


def wrought(each: Route, *, cut=False, **told):
    """A line, or several, as bodies: the call by which every row, column and board is made."""
    told = each.told | told
    each = each._replace(told=told)
    bodily = {word: told[word] for word in BODILY if word in told}
    told = {word: value for word, value in told.items() if word not in (*BODILY, "thick")}
    bodies = []
    for line in each.path.subpaths():
        if each.section in STRANDS:
            made = lacquered(1, 1) if each.plating == "Under mask" else plain(each.plating, told.get("rough", 0.14))
            bodies.append(STRANDS[each.section](line, each.width, made, sawn=plain(each.plating, 0.5) if cut else None,
                                                **{word: bodily[word] for word in ("over",) if word in bodily}))
            continue
        section = section_of(each)
        made = coated(each, line, section) if each.plating == "Under mask" else worked(
            each.plating, line.length(), girth_of(section), wall=shoulder(section), bends=bends_of(line), **told)
        bodies.append(model(swept(line, section, sunk=each.section in SUNK, **bodily), material=made))
        if cut and not line.is_closed() and each.section not in SUNK:
            bodies += cut_ends(line, section, plain(each.plating, 0.3), bodily.get("rise"))
    return group(*bodies)
