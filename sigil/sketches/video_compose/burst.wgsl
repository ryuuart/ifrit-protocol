// Three paints thrown up from one spot and shot at many times the speed of life against black. Every thread leaves with
// a speed of its own, is slowed by the air and pulled down, and its far end was thrown less hard, so it is drawn out as
// it goes. A thread of liquid is never at rest: its skin gathers it into beads, one to every nine of its radii.

const THREADS = 96;
const PIECES = 7;
const DRAG = 1.7;
const FALL = 0.55;
const NEAR = 2.6;  // how far off the camera stands

fn thrown(seed: vec2<f32>, back: f32, age: f32) -> vec3<f32> {
    let wander = 0.55 * (chance(seed + 29.0) - 0.5) * back + 0.05 * sin(back * 9.0 + 6.28 * chance(seed + 5.0)) * back;
    let turn = 6.2832 * chance(seed) + wander;
    let up = mix(-0.45, 1.0, pow(chance(seed + 3.0), 0.80));
    let around = sqrt(max(0.0, 1.0 - up * up));
    let speed = 0.55 + 2.2 * pow(chance(seed + 7.0), 1.5);
    let hard = speed * (1.0 - back * (0.12 + 0.62 * pow(chance(seed + 11.0), 2.0)));
    let far = (1.0 - exp(-DRAG * age)) / DRAG;
    return vec3<f32>(around * cos(turn), up + 0.12 * wander, around * sin(turn)) * hard * far
         - vec3<f32>(0.0, FALL * (age - far) / DRAG, 0.0);
}

fn seen(at: vec3<f32>) -> vec3<f32> {
    let near = NEAR / (NEAR - at.z);
    return vec3<f32>(at.xy * near, near);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let time = frame.time - params.begins;
    if time <= 0.0 { return vec4<f32>(0.0, 0.0, 0.0, 1.0); }
    let p = vec2<f32>((uv.x - 0.5) * params.aspect, 0.58 - uv.y) * 1.25;
    let pixel = 1.25 / frame.resolution.y;
    var color = vec3<f32>(0.0);
    var front = -1.0e3;
    for (var index = 0; index < THREADS; index++) {
        let seed = vec2<f32>(f32(index), 41.0);
        let thick = 0.008 + 0.030 * pow(chance(seed + 13.0), 4.0);
        let head = seen(thrown(seed, 0.0, time));
        let last = seen(thrown(seed, 1.0, time));
        // Nothing of this thread is near.
        let middle = (head.xy + last.xy) * 0.5;
        if length(p - middle) > length(head.xy - middle) * 1.25 + 4.0 * thick * max(head.z, last.z) { continue; }

        let drop = thick * head.z;
        var away = p - head.xy;
        var gap = length(away) - drop;
        var girth = drop;
        // As it is drawn out it thins, for there is no more paint in it than there was.
        let drawn = max(length(head.xy - last.xy), 1.0e-4);
        let thin = thick * min(0.55, 0.42 * sqrt(0.10 / drawn));
        let beaded = smoothstep(0.55, 1.7, time * (0.55 + 0.0020 / thin));
        var before = head;
        var ran = 0.0;
        for (var piece = 1; piece <= PIECES; piece++) {
            let next = seen(thrown(seed, f32(piece) / f32(PIECES), time));
            let run = next.xy - before.xy;
            let extent = max(length(run), 1.0e-5);
            let along = clamp(dot(p - before.xy, run) / (extent * extent), 0.0, 1.0);
            let place = ran + along * extent;
            let end = 1.0 - smoothstep(0.86, 1.0, (f32(piece) - 1.0 + along) / f32(PIECES));
            let width = thin * before.z;
            // No two beads are quite as far apart, or as large. One is a ball that holds what its length of thread did.
            let count = place / (9.0 * width) + 0.7 * noise(vec2<f32>(place / (14.0 * width), f32(index) * 3.1));
            let ball = 1.45 + 0.75 * chance(vec2<f32>(floor(count), f32(index)));
            let off = (fract(count) - 0.5) * 9.0;
            let radius = width * end * mix(1.0, sqrt(max(0.0, ball * ball - off * off)), beaded);
            let aside = p - before.xy - run * along;
            let clear = length(aside) - radius;
            // Where the thread runs into the drop the two have one skin.
            let round = 0.7 * drop * (1.0 - smoothstep(0.0, 3.0 * drop, place)) + 0.1 * width;
            let share = clamp(0.5 + 0.5 * (gap - clear) / round, 0.0, 1.0);
            gap = mix(gap, clear, share) - round * share * (1.0 - share);
            away = mix(away, aside, share);
            girth = mix(girth, max(radius, 0.3 * width), share);
            before = next;
            ran += extent;
        }
        let cover = smoothstep(pixel, -pixel, gap);
        let height = head.z + 0.2 * drop;
        if cover > 0.0 {
            let rounded = clamp(1.0 + gap / girth, 0.0, 1.0);
            let out = vec3<f32>(normalize(away + vec2<f32>(1.0e-6, 0.0)) * vec2<f32>(1.0, 1.0) * rounded,
                                sqrt(1.0 - rounded * rounded));
            let paint = chance(seed + 19.0);
            var ink = params.inks[0].rgb;
            if paint > 0.55 { ink = params.inks[1].rgb; }
            if paint > 0.80 { ink = params.inks[2].rgb; }
            let key = max(0.0, dot(out, normalize(vec3<f32>(-0.45, 0.75, 0.50))));
            let gloss = pow(max(0.0, dot(out, normalize(vec3<f32>(-0.28, 0.48, 0.83)))), 30.0);
            let rim = pow(rounded, 3.0) * max(0.0, 0.4 + 0.8 * out.x - 0.3 * out.y);
            let dim = clamp(0.30 + 0.75 * head.z, 0.35, 1.3);
            let lit = ink * (0.30 + 1.0 * key + 0.5 * rim) * dim + vec3<f32>(0.9, 0.96, 1.0) * gloss * 0.85;
            let over = select(cover * (1.0 - clamp(length(color) * 4.0, 0.0, 1.0)), cover, height > front);
            color = mix(color, lit, over);
            front = max(front, height * step(0.5, cover) + front * step(cover, 0.5));
        }
    }
    // The spray too fine to see drop by drop, and the lamp that is put out as the film ends.
    let mist = exp(-dot(p, p) / (0.006 + 0.10 * time)) * exp(-3.2 * time);
    let lamp = 1.0 - smoothstep(params.length - 1.1, params.length - 0.15, frame.time);
    return vec4<f32>((color + params.inks[0].rgb * mist * 0.8) * lamp, 1.0);
}
