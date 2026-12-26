"""Four surfaces, each a function of a place in units that answers a colour, with the numbers it is given."""

# What they share, set before each of them. `noise` and `chance` they have without writing them.
GRAIN = """
fn grain(p: vec2<f32>) -> f32 {
    return 0.55 * noise(p) + 0.3 * noise(p * 2.13) + 0.15 * noise(p * 4.41);
}
fn grained(color: vec3<f32>, grain: f32, depth: f32) -> vec3<f32> {
    return color * (1.0 + (grain - 0.5) * 2.0 * depth);
}
// How much of a fleck covers a place, one at most in each cell, and which of two kinds it is.
fn fleck(p: vec2<f32>, cell: f32, share: f32) -> vec2<f32> {
    let at = floor(p / cell);
    let radius = cell * (0.12 + 0.18 * chance(at + 7.0));
    let aside = vec2<f32>(chance(at + 17.0), chance(at + 31.0)) - 0.5;
    let away = distance(p, (at + 0.5) * cell + aside * (cell - 2.0 * radius));
    let cover = 1.0 - smoothstep(radius - 0.75, radius + 0.75, away);
    return vec2<f32>(cover * step(chance(at), share), step(0.5, chance(at + 3.0)));
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let color = surface(uv * frame.resolution / frame.pixel_ratio);
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""

# A sediment that settled in beds of every thickness, no two of one tone, and was sawn across them.
STONE = """
fn surface(at: vec2<f32>) -> vec3<f32> {
    let p = at + params.seed * 91.7;
    let way = vec2<f32>(-sin(params.bed_angle), cos(params.bed_angle));
    let q = vec2<f32>(dot(p, vec2<f32>(way.y, -way.x)), dot(p, way));
    // Along itself a bed is even, and across it one tone follows on another.
    let bed = (q.y + 14.0 * (noise(q / vec2<f32>(130.0, 60.0)) - 0.5)) / params.bed_length;
    let thick = noise(vec2<f32>(q.x / 900.0, bed));
    let thin = noise(vec2<f32>(q.x / 300.0 + 40.0, bed * 5.3));
    var color = mix(params.high.rgb, params.low.rgb, clamp(params.bed_depth * (1.5 * thick + 0.7 * thin - 0.55), 0.0, 1.0));
    // Where a bed ends lies a seam of clay, dark and jagged, that comes and goes.
    let jagged = bed + 0.045 * noise(q / 5.0) + 0.02 * noise(q / 1.7);
    let seam = 1.0 - smoothstep(0.0, 0.022, abs(fract(jagged * 0.8) - 0.5));
    color *= 1.0 - 0.45 * seam * smoothstep(0.25, 0.6, noise(q / vec2<f32>(48.0, 200.0)));
    let grains = grain(q * params.grain_scale * vec2<f32>(1.0 / params.stretch, params.stretch));
    color = grained(color, grains, params.grain_depth);
    // Bits of shell, pale or dark, that lie flat in the bed.
    let speck = fleck(q * vec2<f32>(0.5, 1.0), params.speck_cell, params.specks);
    let tone = mix(params.low.rgb * 0.55, min(params.high.rgb * 1.25, vec3<f32>(1.0)), speck.y);
    return mix(color, tone, speck.x * params.speck_alpha);
}
"""

TIMBER = """
fn surface(at: vec2<f32>) -> vec3<f32> {
    let board = floor(at.y / params.span);
    let across = fract(at.y / params.span);
    let seed = params.seed + 7.1 * board;
    // A plank is cut through the rings of a tree that is not quite straight, so they run along it and close in arches.
    let heart = across - 0.2 - 0.6 * chance(vec2<f32>(board, params.seed));
    let away = at.x / params.arch - 3.0 * chance(vec2<f32>(params.seed, board));
    let ring = params.rings * (sqrt(heart * heart + 0.02 * away * away) + 0.12 * noise(vec2<f32>(at.x / 90.0, across * 3.0) + seed));
    let late = smoothstep(0.35, 0.95, fract(ring)) * (1.0 - smoothstep(0.95, 1.0, fract(ring)));
    var color = mix(params.base.rgb, params.dark.rgb, late * params.figure);
    color = mix(color, params.light.rgb, 0.9 * (1.0 - smoothstep(0.0, params.arris, across)));
    color = mix(color, params.dark.rgb, 0.85 * smoothstep(1.0 - params.arris, 1.0, across));
    let tooth = grain((at + seed * 53.0) * params.tooth_scale * vec2<f32>(1.0 / params.stretch, params.stretch));
    return grained(color, tooth, params.tooth);
}
"""

LATTEN = """
fn surface(at: vec2<f32>) -> vec3<f32> {
    let run = params.to - params.start;
    let along = clamp(dot(at - params.start, run) / dot(run, run), 0.0, 1.0);
    let rung = clamp(params.level + (along - 0.5) * params.sheen, 0.0, 1.0) * 2.0;
    var color = mix(params.shadow.rgb, params.body.rgb, min(rung, 1.0));
    color = mix(color, params.light.rgb, max(rung - 1.0, 0.0));
    let p = at + params.seed * 37.0;
    color = grained(color, grain(p * params.tooth_scale), params.tooth);
    let spot = fleck(p, params.patina_cell, params.patina);
    return mix(color, params.patina_color.rgb / params.patina_color.a, spot.x * params.patina_color.a);
}
"""

BOARD = """
fn surface(at: vec2<f32>) -> vec3<f32> {
    let p = at + params.seed * 61.0;
    let tooth = grain(p * params.tooth_scale * vec2<f32>(1.0 / params.stretch, params.stretch));
    let color = grained(params.paint.rgb, tooth, params.tooth);
    return grained(color, grain(p * params.wear_scale + 11.0), params.wear);
}
"""

SURFACES = {
    "Stone": (STONE, "Limestone sawn across its beds, with seams of clay.", dict(
        high="#e2d8c2", low="#a8987f", bed_angle=0.12, bed_length=46, bed_depth=0.9, grain_scale=0.55, grain_depth=0.13,
        stretch=1.5, specks=0.3, speck_cell=7, speck_alpha=0.5, seed=3)),
    "Timber": (TIMBER, "Planed boards, each with a lit arris and a dark one.", dict(
        base="#d6bd8a", light="#f5e6c4", dark="#8f6b3b", span=60, arris=0.05, rings=9, arch=60, figure=0.5,
        tooth=0.2, tooth_scale=0.4, stretch=4, seed=1)),
    "Latten": (LATTEN, "Sheet brass in three tones. Its level moves.", dict(
        shadow="#5c452e", body="#a18742", light="#ffdb8c", start=(0, 0), to=(262, 180), level=0.5, sheen=0.7,
        tooth=0.08, tooth_scale=0.9, patina=0.3, patina_cell=26, patina_color="rgb(46 89 69 / 30%)", seed=2)),
    "Board": (BOARD, "One paint, with a fine tooth and a slow wear.", dict(
        paint="#d9d0bb", tooth=0.17, tooth_scale=0.42, stretch=2.5, wear=0.2, wear_scale=0.02, seed=5)),
}
