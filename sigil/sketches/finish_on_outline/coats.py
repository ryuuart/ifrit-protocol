"""Coats that go by the edge: each is a step of a paint list, and asks the element for its outline.

The library lays colours by how far a place is from an edge, but does not
say to a program how far that is, nor which way the edge lies, and without
the second nothing can be mirrored. ``EDGE`` works both out from the lines
of the outline, at every place it is asked. A section, a chisel, a round or a
hollow, turns how far into how steep; how steep and which way are which way
the surface faces; and that is all a mirror needs.

What was cut goes by the nearest edge, and has a crease where two are as near.
What was poured has none: it goes by its skin, which `swelling` works out.
"""

from collections.abc import Callable
from typing import NamedTuple

from sigil import paths
from sigil.color import rgba
from sigil.compositor import shader
from sigil.fills import distance

from finish_on_outline.edges import deepest, moved, rows
from finish_on_outline.room import SEEN, furnished
from finish_on_outline.swelling import swelling
from finish_on_outline.tubing import tubing

EDGE = """
struct Edge { away: f32, out: vec2<f32> }
fn edge(p: vec2<f32>) -> Edge {
    var best = 1e12;
    var gap = vec2(0.0, 1.0);
    var nearest = 0u;
    var turns = 0;
    for (var index = 0u; index < params.lines_count; index++) {
        let line = params.lines[index];
        let along = line.zw - line.xy;
        let from_start = p - line.xy;
        let share = dot(from_start, along) / dot(along, along);
        let off = from_start - along * clamp(share, 0.0, 1.0);
        if (dot(off, off) < best) { best = dot(off, off); gap = off; nearest = index; }
        let side = along.x * from_start.y - along.y * from_start.x;
        if (line.y <= p.y && line.w > p.y && side > 0.0) { turns += 1; }
        if (line.y > p.y && line.w <= p.y && side < 0.0) { turns -= 1; }
    }
    // On a curve the way out turns along the line, and a little on past its ends: it is read at the one place whose way out goes
    // through here. At a corner, where two lines have each their own, it is straight away from the corner.
    let line = params.lines[nearest];
    let along = line.zw - line.xy;
    let share = dot(p - line.xy, along) / dot(along, along);
    let first = params.outward[nearest].xy;
    let turned = params.outward[nearest].zw - first;
    let ends = params.corners[nearest];
    var way = gap;
    if ((share > 0.0 || ends.x < 0.5) && (share < 1.0 || ends.y < 0.5)) {
        let by = determinant(mat2x2(along, first)) - determinant(mat2x2(p - line.xy, turned));
        let at = determinant(mat2x2(p - line.xy, first)) / select(by, 1.0, abs(by) < 1e-6);
        way = first + turned * clamp(at, ends.x - 1.0, 2.0 - ends.y);
    }
    if (dot(way, gap) < 0.0) { way = -way; }
    let inside = select(-1.0, 1.0, turns != 0);
    return Edge(inside * sqrt(best), -inside * way / max(length(way), 1e-6));
}
"""

# How far down from the edge toward the middle a place is, 0 to 1, and how steep the surface is there.
SECTION = """
fn steep(share: f32) -> f32 {
    let left = 1.0 - share;
    if (params.section == 1.0) { return params.lean * left / sqrt(max(1.0 - left * left, 0.01)); }
    if (params.section == 2.0) { return -params.lean * left * left; }
    return select(0.0, params.lean, share < 1.0);
}
fn facing(p: vec2<f32>, e: Edge) -> vec3<f32> {
    let at = (p - params.over.xy) / max(params.over.zw, vec2(1.0)) * 2.0 - 1.0;
    let share = clamp(e.away / params.width, 0.0, 1.0);
    let flat_ = step(1.0, share);
    let folded = select(mix(0.35, 1.0, flat_), 1.0, params.lean == 0.0);     // a slope is stiffer than the face it goes round
    let fold = params.fold * vec2(0.6 * sin(3.1 * at.y + 5.3 * at.x), sin(7.6 * at.x + 0.9 * at.y)) * folded;
    let tilt = e.out * steep(share) + params.crown * at + fold;
    return normalize(vec3(tilt.x, -tilt.y, 1.0));
}
"""
SECTIONS = {"chisel": 0.0, "round": 1.0, "hollow": 2.0}

# How a surface lies by its nearest edge, and how by its skin: a table of the way it leans, two numbers of twelve bits to a square.
CUT = "fn lies(p: vec2<f32>, e: Edge) -> Edge { return e; }"
POURED = """
fn told(at: vec2<i32>) -> vec2<f32> {
    let bytes = vec3<u32>(textureLoad(input0, at, 0).rgb * 255.0 + 0.5);
    return vec2(f32(bytes.x << 4u | bytes.y >> 4u), f32((bytes.y & 15u) << 8u | bytes.z)) / 4095.0 * 2.0 - 1.0;
}
fn lies(p: vec2<f32>, e: Edge) -> Edge {
    let at = clamp((p - params.grid.xy) / params.grid.z, vec2(0.0), vec2<f32>(textureDimensions(input0)) - 1.001);
    let first = vec2<i32>(at);
    let past = fract(at);
    let lean = mix(mix(told(first), told(first + vec2(1, 0)), past.x), mix(told(first + vec2(0, 1)), told(first + vec2(1, 1)), past.x), past.y);
    let steepness = length(lean);
    return Edge(params.width * (1.0 - min(steepness, 1.0)), lean / max(steepness, 1e-6));
}
"""

# A pixel is asked at four places, so that the line where two slopes meet is as smooth as the edge itself.
WHOLE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let pixel = params.size.x / frame.resolution.x;
    let middle = uv * params.size - params.margin;
    var sum = vec4(0.0);
    for (var index = 0; index < 4; index++) {
        let p = middle + pixel * (vec2(f32((index * 2 + index / 2) % 4), f32(index)) - 1.5) / 4.0;
        var e = edge(p);
        e.away -= params.within;
        sum += coat(p, lies(p, e)) * mix(1.0, clamp(2.0 * e.away / pixel + 0.5, 0.0, 1.0), params.cut);
    }
    return sum / 4.0;
}
"""


class Laid(NamedTuple):
    """The box a coat is stretched over, from the corner of the element."""
    x: float
    y: float
    width: float
    height: float


def its_own(placed) -> Laid:
    """The ink of the element's own outline."""
    return Laid(*placed.outline.bounds())


def coat(program: str, *, margin: float = 1, cut: bool = True, over: Callable = its_own, turn=0.0, poured: bool = False,
         by_outline: Callable | None = None, **told):
    """A step that asks a program for the colour of every place on the element's outline, and ``margin`` units round it.

    What it is told may be a function of how deep the outline is, and
    ``within`` is how far in from the outline its own edge stands. The
    program is made as large as the box and no larger, by ``image``, where
    ``paint.fill`` would make it as large as the sheet. ``turn`` is a number or
    a signal, and only that is asked again in every picture. ``poured`` has
    the surface lie by its skin. ``by_outline`` is asked for what goes by
    more of an outline than how deep it is.
    """
    source = EDGE + SEEN + SECTION + (POURED if poured else CUT) + program + WHOLE
    kept = {}

    def step(graphics, placed):
        box, outline = placed.place[2:4], placed.outline
        at = over(placed)
        key = (box, at, outline.to_svg())
        if key not in kept:
            deep = deepest(outline)
            lines, outward, corners = rows(outline)
            tables, grid = [], (0.0, 0.0, 1.0)
            if poured:
                table, grid = swelling(outline)
                tables.append(table)
            named = {"lines": lines, "outward": outward, "corners": corners, "grid": grid, "over": tuple(at), "margin": (margin, margin),
                     "cut": float(cut), "size": (box[0] + 2 * margin, box[1] + 2 * margin),
                     **{"section": 0.0, "width": 1.0, "within": 0.0, "lean": 0.0, "crown": (0.0, 0.0), "fold": 0.0},
                     **furnished(), **{name: value(deep) if callable(value) else value for name, value in told.items()}}
            kept[key] = tables, {**named, **(by_outline(outline) if by_outline else {})}
        tables, named = kept[key]
        made = shader(source, *tables, **named, turn=float(turn() if callable(turn) else turn))
        graphics.image(made, -margin, -margin, box[0] + 2 * margin, box[1] + 2 * margin)

    return step


# Metal. Where it does not mirror a panel it mirrors the wall, and a panel brighter than white is white.
MIRRORED = """
fn coat(p: vec2<f32>, e: Edge) -> vec4<f32> {
    let n = facing(p, e);
    let seen = room(reflect(vec3(0.0, 0.0, -1.0), n), params.soft);
    let metal = params.tint.rgb * min(seen.wall * (1.0 - 0.18 * (1.0 - n.z)) + seen.light, vec3(1.0));
    let band = mix(1.0, clamp((params.width - e.away) * 2.0, 0.0, 1.0), params.rim);
    return vec4(metal, 1.0) * band;
}
"""


def mirrored(*, section="chisel", width=1.0, lean=0.8, crown=(0.0, 0.32), fold=0.0, tint="#ffffff", rim=False, soft=0.012, **told):
    """Polished metal: a slope along the edge, and past its width a face that is crowned and folded.

    ``rim`` is the slope alone, and ``soft`` how far the edge of what is mirrored is blurred: what is narrower than a pixel asks for more.
    """
    return coat(MIRRORED, section=SECTIONS[section], width=width, lean=lean, crown=crown, fold=fold, tint=tint, rim=float(rim), soft=soft, **told)


# The same slope with no room in it: a matt metal, a light from one side, and the two colours the library's bevel is lit with.
LIT = """
fn coat(p: vec2<f32>, e: Edge) -> vec4<f32> {
    let slope = e.out * steep(clamp(e.away / params.width, 0.0, 1.0));
    let light = normalize(vec3(-1.0, -1.0, 1.4142136));
    let lit = max(dot(normalize(vec3(slope, 1.0)), light), 0.0);
    let toward = params.highlight * max(lit - light.z, 0.0) / (1.0 - light.z);
    let away = params.shade_ * max(light.z - lit, 0.0) / light.z;
    let laid = select(away, toward, lit > light.z);
    return laid + params.tint * (1.0 - laid.a);
}
"""


def lit(tint, *, width, lean=1.0, highlight="#ffffffb3", shadow="#00000080"):
    """A matt slope along the edge, lit from the top left at half a right angle above the page."""
    return coat(LIT, tint=tint, width=width, lean=lean, highlight=highlight, shade_=shadow)


# What lies clear over something else shows the panels and little of the wall, more of both where one looks along it.
GLINTED = """
fn coat(p: vec2<f32>, e: Edge) -> vec4<f32> {
    let n = facing(p, e);
    let seen = room(reflect(vec3(0.0, 0.0, -1.0), n), params.soft);
    let share = params.clear + (1.0 - params.clear) * pow(1.0 - n.z, 5.0);
    let light = min((seen.light + 0.4 * seen.wall) * share, vec3(1.0));
    return vec4(light, max(light.r, max(light.g, light.b)));
}
"""


def glinted(*, section="round", width=lambda deep: deep, lean=0.9, crown=(0.3, 0.0), clear=0.12, soft=0.02, **told):
    """The room in a clear skin, over whatever is under it."""
    return coat(GLINTED, section=SECTIONS[section], width=width, lean=lean, crown=crown, clear=clear, soft=soft, poured=True, **told)


# Melted glass in a cell. Light goes down through it, off the cut metal under it, and up again, and loses by how deep it went.
GLAZED = """
fn coat(p: vec2<f32>, e: Edge) -> vec4<f32> {
    let share = clamp(e.away / params.width, 0.0, 1.0);
    let spoke = p - params.over.xy - params.center * params.over.zw;
    let turned = atan2(spoke.y, spoke.x) * params.rays / 6.2831853;
    let ridge = abs(fract(turned) - 0.5) * 2.0;
    let across = normalize(vec2(-spoke.y, spoke.x) + 1e-4) * sign(fract(turned) - 0.5);
    let cutting = smoothstep(4.0, 26.0, length(spoke) * 6.2831853 / max(params.rays, 1.0)) * params.engraved;
    // Either wall of a cut is polished metal: it leans across the cut, as the plate does along it, and mirrors the room blurred.
    let plate = (p - params.over.xy) / max(params.over.zw, vec2(1.0)) * 2.0 - 1.0;
    let wall = 0.8 * across + vec2(0.55, 0.95) * plate + 0.04 * sin(length(spoke) / 21.0) * normalize(spoke + 1e-4);
    let shown = room(reflect(vec3(0.0, 0.0, -1.0), normalize(vec3(wall.x, -wall.y, 1.0))), 0.42);
    let ground = mix(0.92, 0.36 + 0.85 * dot(min(shown.wall + 0.3 * shown.light, vec3(1.0)), vec3(0.33)), cutting);
    let depth = params.thin + (1.0 - params.thin) * share * (2.0 - share) + 0.30 * cutting * (1.0 - ridge);
    let through = ground * pow(params.glass.rgb, vec3(depth));
    let n = facing(p, e);
    let seen = room(reflect(vec3(0.0, 0.0, -1.0), n), 0.012);
    let mirror = 0.04 + 0.96 * pow(1.0 - n.z, 5.0);
    return vec4(min(through + mirror * (seen.wall + seen.light), vec3(1.0)), 1.0);
}
"""


def glazed(glass, *, width=1.0, lean=0.5, crown=(0.14, 0.26), thin=0.45, rays=0, center=(0.5, 0.5), **told):
    """Enamel: thin and pale where it creeps up the wall, deep in the middle, over a ground cut into ``rays``."""
    return coat(GLAZED, section=SECTIONS["hollow"], width=width, lean=lean, crown=crown, glass=glass, thin=thin,
                rays=float(rays), engraved=float(rays > 0), center=center, **told)


# Resin held up by its own skin. How far down its round a place is goes by which way the skin leans and how steeply, so a
# straight pill has its colours from top to foot, and a letter has them down every one of its strokes, with no crease between.
DOMED = """
fn coat(p: vec2<f32>, e: Edge) -> vec4<f32> {
    let left = 1.0 - clamp(e.away / params.width, 0.0, 1.0);
    let down = 0.5 + 0.5 * e.out.y * left;
    var color = params.colors[0];
    for (var index = 1u; index < params.colors_count; index++) {
        let from_ = params.places[index - 1u].x;
        color = mix(color, params.colors[index], clamp((down - from_) / max(params.places[index].x - from_, 1e-4), 0.0, 1.0));
    }
    return color;
}
"""


def domed(*stops, **told):
    """Colours laid from the top of a round to its foot, each ``(colour, place)`` with a place from 0 to 1."""
    colors = [(*(channel * alpha for channel in (red, green, blue)), alpha) for red, green, blue, alpha in (rgba(color) for color, _ in stops)]
    return coat(DOMED, colors=colors, places=[(place, 0) for _, place in stops], width=1.0, poured=True, **told)


# A tube has one width, so it follows a line and not an edge.
TUBED = """
fn coat(p: vec2<f32>, e: Edge) -> vec4<f32> {
    let off = abs(e.away);
    let painted = 1.0 - smoothstep(params.ends.z - 0.5, params.ends.z + 0.5, distance(p, params.ends.xy));
    let unlit = smoothstep(0.0, 3.4 * params.ends.z, distance(p, params.ends.xy));
    let away = max(off - params.radius, 0.0);
    let glow = 0.62 * exp(-away / params.reach) * mix(0.12, 1.0, unlit)
        + 0.05 * exp(-away / params.reach / 4.0) * smoothstep(params.margin.x, 0.5 * params.margin.x, off);
    let halo = params.gas.rgb * glow;
    let across = clamp(off / params.radius, 0.0, 1.0);
    let body = clamp(params.radius - off + 0.5, 0.0, 1.0);
    let lit = mix(vec3(1.0, 0.97, 0.94), mix(params.gas.rgb, vec3(1.0), 0.12), smoothstep(0.25, 0.95, across));
    let black = mix(vec3(0.02), vec3(0.34), smoothstep(0.55, 0.3, abs(across - 0.45) * 3.0));
    return vec4(halo, max(halo.r, max(halo.g, halo.b))) * (1.0 - body) + vec4(mix(lit, black, painted), 1.0) * body;
}
"""


def tube(gas, *, radius=2.6, reach=7.0, margin=48, **told):
    """A glass tube of a lit gas and its light on the wall, painted black for a hand's breadth where it turns back through it."""
    def run(outline):
        lines = tubing(outline, radius)
        lowest = max(lines, key=lambda line: line[1])
        return {"lines": lines, "outward": [(0, 0)], "corners": [(1, 1)] * len(lines), "ends": (*lowest[:2], 2.4 * radius)}

    return coat(TUBED, gas=gas, radius=float(radius), reach=float(reach), margin=margin, cut=False, by_outline=run, **told)


# A forme pushed into paper: the sheet is drawn down round it, and the ink lies flat at the bottom.
PRESSED = """
fn coat(p: vec2<f32>, e: Edge) -> vec4<f32> {
    let wall = clamp(1.0 + e.away / params.width, 0.0, 1.0);
    let toward = normalize(vec2(params.toward_window.x, -params.toward_window.y));
    let slope = sin(3.1415927 * wall);
    let shade = dot(e.out, toward) * slope * params.depth;
    let ink = clamp(e.away * 3.0 + 0.5, 0.0, 1.0);
    let tooth = mix(1.0, 0.93 + 0.14 * noise(p * 1.7), ink);
    let lip = vec4(select(vec3(1.0), vec3(0.0), shade > 0.0), 1.0) * abs(shade) * (1.0 - ink);
    let shaded = 1.0 - 0.45 * smoothstep(params.width * 1.6, 0.0, e.away) * max(dot(e.out, toward), 0.0);
    return lip + vec4(params.ink.rgb * tooth * shaded + 0.05 * (1.0 - shaded), 1.0) * ink;
}
"""


def pressed(ink, *, width=3.0, depth=0.4, **told):
    """Type driven into paper: the wall nearer the light is dark, the one across from it is lit, and nothing stands up to cast."""
    return coat(PRESSED, ink=ink, width=float(width), depth=depth, cut=False, margin=width + 2, **told)


def by_distance(*stops, room: float = 0, x: float = 0, y: float = 0, cut: bool = False, **told):
    """The library's own colours by distance, of whatever outline the element has, with ``room`` outside it for what reaches there.

    A border, a glow, a shadow that is spread and one within are each a run
    of stops. ``x`` and ``y`` move what the distance is taken from.
    """
    def step(graphics, placed):
        width, height = placed.place[2:4]
        places = [(color, place(deepest(placed.outline)) if callable(place) else place) for color, place in stops]
        shape = moved(paths.union(placed.outline), room + x, room + y)
        with graphics.layer(clip=placed.outline if cut else None):
            graphics.image(distance(shape, *places, **told), -room, -room, width + 2 * room, height + 2 * room)

    return step
