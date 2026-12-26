// Paint thrown up from one spot and shot at many times the speed of life against black. It leaves in drops, a few heavy
// ones that hardly get away and many thin ones that go far, each slowed by the air and pulled down. A drop's own tail
// was thrown less hard than its head and with a turn to it, so it is drawn out behind as a ribbon that curls.

const DROPS = 58;
const HEAVY = 7;
const PIECES = 12;
const DRAG = 2.4;
const FALL = 0.30;

fn thrown(seed: vec2<f32>, heavy: bool, back: f32, age: f32) -> vec2<f32> {
    let turn = 6.2832 * chance(seed);
    let speed = select(0.32 + 0.92 * chance(seed + 7.0), 0.10 + 0.50 * chance(seed + 7.0), heavy);
    let far = (1.0 - exp(-DRAG * age)) / DRAG;
    // Behind its head it lies less far out, and to the side by a curl that opens as it is drawn.
    let drawn = back * mix(select(0.05, 0.13, heavy), 0.20, pow(chance(seed + 11.0), 2.0)) * smoothstep(0.0, 0.5, age);
    let curl = (chance(seed + 29.0) - 0.5) * 1.7 * drawn * back
             + 0.010 * sin(back * mix(2.0, 6.0, chance(seed + 5.0)) + 6.28 * chance(seed + 3.0)) * smoothstep(0.0, 0.7, age);
    let way = vec2<f32>(cos(turn), sin(turn));
    return way * far * (speed - drawn) + vec2<f32>(-way.y, way.x) * curl - vec2<f32>(0.0, FALL * (age - far) / DRAG);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let age = frame.time - params.begins;
    if age <= 0.0 { return vec4<f32>(0.0, 0.0, 0.0, 1.0); }
    let p = vec2<f32>((uv.x - 0.5) * params.aspect, 0.50 - uv.y);
    let pixel = 1.0 / frame.resolution.y;
    var color = vec3<f32>(0.0);
    for (var index = 0; index < DROPS; index++) {
        let seed = vec2<f32>(f32(index), 47.0);
        let heavy = index >= DROPS - HEAVY;
        let head = thrown(seed, heavy, 0.0, age);
        if distance(p, head) > 0.34 { continue; }
        let thick = select(0.0022 + 0.0050 * pow(chance(seed + 13.0), 2.0), 0.014 + 0.014 * chance(seed + 13.0), heavy);
        var gap = 1.0e3;
        var girth = thick;
        var aside = vec2<f32>(0.0);
        var before = head;
        for (var piece = 0; piece < PIECES; piece++) {
            let next = thrown(seed, heavy, f32(piece + 1) / f32(PIECES), age);
            let run = next - before;
            let along = clamp(dot(p - before, run) / max(dot(run, run), 1.0e-8), 0.0, 1.0);
            let share = (f32(piece) + along) / f32(PIECES);
            // A heavy drop keeps nearly all it has in its head. A light one is even, and ends in a point.
            let width = thick * select(sqrt(max(0.0, 1.0 - share)), pow(1.0 - share, 2.2) + 0.05 * (1.0 - share), heavy);
            let off = p - before - run * along;
            let clear = length(off) - width;
            if clear < gap {
                gap = clear;
                girth = max(width, 0.5 * pixel);
                aside = off;
            }
            before = next;
        }
        let cover = smoothstep(pixel, -pixel, gap);
        if cover <= 0.0 { continue; }
        // Round and wet: the lamp is up on the left, and its other side is in the second paint's light.
        let lean = aside / girth;
        let lit = clamp(0.5 + 0.5 * dot(lean, normalize(vec2<f32>(-0.5, 0.86))), 0.0, 1.0);
        let which = chance(seed + 19.0);
        let ink = select(params.inks[0].rgb, params.inks[1].rgb, which > 0.66);
        let paint = mix(mix(ink, params.inks[1].rgb, 0.45) * 0.55, ink, smoothstep(0.10, 0.60, lit));
        color = mix(color, mix(paint, params.inks[2].rgb, 0.85 * smoothstep(0.80, 0.98, lit)), cover);
    }
    // The lamp is put out as the film ends.
    return vec4<f32>(color * (1.0 - smoothstep(params.length - 1.1, params.length - 0.15, frame.time)), 1.0);
}
