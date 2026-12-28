// A sundial on a parapet above the sea: what there is to be asked. A body that has a `shade` is set after this.
//
// East, up and south are x, y and z, in metres. A colour is as a screen has it, and light() is what it is to be added as.

const PI = 3.14159265;
const PLATE = 0.30;        // the brass, half across
const FOOT = 0.13;         // how far south of its middle the style springs
const THICK = 0.014;       // how high its face lies over the stone
const BLADE = 0.0035;      // half of how thick the style is
const FAR = 12.0;
const STONE = 1.0;
const BRASS = 2.0;
var<private> clock: f32;   // what o'clock it is, which a body says first
var<private> spot: f32;    // how wide a patch of what is looked at one pixel takes in

fn light(ink: vec3<f32>) -> vec3<f32> { return pow(ink, vec3(2.2)); }

// The library's noise is of a sheet. Two sheets of it, far apart, and the way between them are a noise of a solid.
fn grain(p: vec3<f32>) -> f32 {
    let z = floor(p.z); let f = fract(p.z); let far = vec2(37.0, 17.0);
    return mix(noise(p.xy + z * far), noise(p.xy + (z + 1.0) * far), f * f * (3.0 - 2.0 * f));
}
fn octaves(p: vec3<f32>) -> f32 {
    return 0.52 * grain(p) + 0.27 * grain(p * 2.1 + 9.0) + 0.14 * grain(p * 4.3 + 3.0) + 0.07 * grain(p * 8.7);
}
fn swell(p: vec2<f32>) -> f32 {
    return 0.5 * noise(p) + 0.27 * noise(p * vec2(2.3, 1.9) + 9.0) + 0.15 * noise(p * 4.3 + 3.0) + 0.08 * noise(p * 8.9);
}
// How much of a pixel a line covers whose middle is so far off.
fn line(away: f32, half: f32) -> f32 {
    return clamp((half + 0.5 * spot - abs(away)) / spot, 0.0, 1.0) * min(1.0, 2.0 * half / spot);
}


// THE SUN

fn sun() -> vec3<f32> {
    let turned = (clock - 12.0) * PI / 12.0;
    let place = params.latitude; let season = params.declination;
    return vec3(-cos(season) * sin(turned),
                sin(place) * sin(season) + cos(place) * cos(season) * cos(turned),
                sin(place) * cos(season) * cos(turned) - cos(place) * sin(season));
}
fn sunlight() -> vec3<f32> {
    let up = sun().y;
    let ink = mix(params.sun_ink.rgb, vec3(1.0, 0.96, 0.90), smoothstep(0.3, 0.9, up));
    return light(ink) * 4.2 * smoothstep(-0.02, 0.12, up);
}

// The hour at which the edge of the shadow lies over a place, `q`, east and north of the style's foot.
// The style is as thick as a blade, so at noon there is a gap of that. Toward north it is the near side of the blade that throws
// the edge, and toward south, before six and after eighteen, the far one.
fn hour_at(q: vec2<f32>) -> f32 {
    let aside = select(q.x + BLADE * sign(q.x), q.x - clamp(q.x, -BLADE, BLADE), q.y > 0.0);
    return 12.0 + atan2(aside, sin(params.latitude) * q.y) * 12.0 / PI;
}
// And the way the shadow lies at an hour.
fn way_of(hour: f32) -> vec2<f32> {
    let turned = (hour - 12.0) * PI / 12.0;
    return normalize(vec2(sin(turned) * sin(params.latitude), cos(turned)));
}
// The place on a ring so far out where the shadow's edge lies at an hour.
fn on_ring(hour: f32, out: f32) -> vec2<f32> {
    let way = way_of(hour);
    let from_ = vec2(BLADE * sign(way.x) * sign(way.y), 0.0); let middle = from_ - vec2(0.0, FOOT);
    let along = sqrt(max(dot(way, middle) * dot(way, middle) - dot(middle, middle) + out * out, 0.0)) - dot(way, middle);
    return from_ + way * along;
}


// THE FORMS. Each answers how far off it is.

fn block(p: vec3<f32>, half: vec3<f32>, corner: f32) -> f32 {
    let q = abs(p) - half + corner;
    return length(max(q, vec3(0.0))) + min(max(q.x, max(q.y, q.z)), 0.0) - corner;
}
// The side of the style: its upper edge stands at the latitude, its back is an ogee, and it is pierced.
fn style_side(q: vec2<f32>) -> f32 {
    let edge = dot(q, vec2(-sin(params.latitude), cos(params.latitude)));
    let back = q.x - 0.245 + 0.028 * sin(q.y * 34.0 - 0.6) + 0.1 * q.y + 2.0 * max(q.y - 0.26, 0.0);
    let k = min(1.0, tan(params.latitude) / 1.2);        // a lower style has smaller holes, and lower
    let holes = min(length(q - vec2(0.160, 0.068 * k)) - 0.037 * k,
                min(length(q - vec2(0.093, 0.036 * k)) - 0.019 * k, length(q - vec2(0.196, 0.143 * k)) - 0.020 * k));
    return max(max(edge, max(back, -q.y - 0.004)), -holes);
}
fn style(p: vec3<f32>) -> f32 {
    let d = vec2(style_side(vec2(FOOT - p.z, p.y - THICK)), abs(p.x) - BLADE) + 0.0005;
    return (length(max(d, vec2(0.0))) + min(max(d.x, d.y), 0.0) - 0.0005) * 0.85;
}
fn eight_sides(p: vec2<f32>) -> f32 { let q = abs(p); return max(max(q.x, q.y), (q.x + q.y) * 0.7071) - PLATE; }
fn plate(p: vec3<f32>) -> f32 {
    let side = eight_sides(p.xz);
    let d = vec2(side, abs(p.y - 0.5 * THICK) - 0.5 * THICK) + 0.004;
    let slab = length(max(d, vec2(0.0))) + min(max(d.x, d.y), 0.0) - 0.004;
    return max(slab, (side + p.y - THICK + 0.005) * 0.7071);
}
fn along_wall(p: vec3<f32>) -> vec3<f32> {       // the wall runs its own way, and the dial does not
    let c = cos(params.wall); let s = sin(params.wall);
    return vec3(c * p.x + s * p.z, p.y, c * p.z - s * p.x);
}
fn joint(q: vec3<f32>) -> f32 { return abs(abs(q.x + 0.05) - 0.78) - 0.005 - 0.005 * noise(q.xz * 30.0); }
// A pit is a bubble that the stone was sawn through: one ball at the most in each small cube of it, and more of them in some parts.
fn pits(p: vec3<f32>) -> f32 {
    let q = p * 95.0 + 0.6 * grain(p * 40.0); let cube = floor(q); let which = cube.xy + cube.z * vec2(37.0, 17.0);
    let middle = 0.38 + 0.24 * vec3(chance(which), chance(which + 5.3), chance(which + 11.7));
    let size = 0.38 * chance(which + 23.1) * smoothstep(0.40, 0.70, grain(p * 9.0));
    return smoothstep(size, 0.55 * size, distance(fract(q), middle)) * step(0.06, size);
}
fn coping(p: vec3<f32>) -> f32 {
    let q = along_wall(p);
    var d = block(q - vec3(0.0, -0.3, -0.62), vec3(30.0, 0.3, 1.16), 0.035);
    if (d < 0.03) { d = max(d, -joint(q)) + 0.007 * (octaves(p * 11.0) - 0.5) + 0.0016 * pits(p); }
    return d;
}
// How far off the nearest thing is, and which it is.
fn map(p: vec3<f32>) -> vec2<f32> {
    let rock = coping(p); let metal = min(plate(p), style(p));
    if (metal < rock) { return vec2(metal, BRASS); }
    return vec2(rock, STONE);
}
fn march(eye: vec3<f32>, way: vec3<f32>) -> f32 {
    var t = 0.2;
    for (var i = 0; i < 190; i++) {
        let off = map(eye + way * t).x;
        if (off < 0.00015 * t || t > FAR) { break; }
        t += 0.9 * off;
    }
    return t;
}
// Which way a place faces. It is asked for by going a little way off, four times.
fn facing(p: vec3<f32>, e: f32) -> vec3<f32> {
    let a = vec2(e, -e);
    return normalize(a.xyy * map(p + a.xyy).x + a.yyx * map(p + a.yyx).x
                   + a.yxy * map(p + a.yxy).x + a.xxx * map(p + a.xxx).x);
}


// WHAT IS CUT INTO THE FACE, from 0 to 1

// A word out of the drawn sheet of lettering, whose corner and size there are given in its own units.
fn letters(q: vec2<f32>, half: vec2<f32>, corner: vec2<f32>, size: vec2<f32>) -> f32 {
    if (abs(q.x) > half.x || abs(q.y) > half.y) { return 0.0; }
    let at = corner + (vec2(q.x, -q.y) / half * 0.5 + 0.5) * size;
    return sample(input0, at / vec2(2400.0, 320.0)).r;
}
// A row of `numerals` is one of them: which, from 0 for I, how large, how far round from north, and how far round half of it reaches.
fn numeral(p: vec2<f32>) -> f32 {
    let turned = atan2(p.x, -p.y);
    var nearest = vec4(0.0); var least = 9.0;
    for (var i = 0u; i < params.numerals_count; i++) {
        let away = abs(turned - params.numerals[i].z) - params.numerals[i].w;
        if (away < least) { least = away; nearest = params.numerals[i]; }
    }
    let up = vec2(-sin(nearest.z), cos(nearest.z)); let q = p + 0.2405 * up;
    return letters(vec2(dot(q, vec2(-up.y, up.x)), dot(q, up)) / nearest.y,
                   vec2(0.048, 0.0240), vec2(160.0 * nearest.x, 0.0), vec2(160.0, 80.0));
}
// They are cut for as long as the sun is ever up.
fn hour_lines(q: vec2<f32>, hour: f32, out: f32) -> f32 {
    if (hour < params.hours.x || hour > params.hours.y) { return 0.0; }
    if (abs(q.x) <= BLADE) { return line(BLADE - abs(q.x), 0.0011) * step(out, 0.206); }     // noon has two lines, with the gap between
    // How much of an hour goes by in a metre here, so that a line is as wide at its foot as at its end.
    let e = 0.0005;
    let next = vec2(hour_at(q + vec2(e, 0.0)), hour_at(q + vec2(0.0, e)));
    let pace = max(length(next - hour) / e, 1e-3);
    let whole = abs(hour - round(hour)) / pace;
    let halves = abs(hour * 2.0 - round(hour * 2.0)) / 2.0 / pace;
    let fives = abs(hour * 12.0 - round(hour * 12.0)) / 12.0 / pace;
    var cut = line(whole, 0.0011) * step(0.03, length(q)) * step(out, 0.206);
    cut = max(cut, line(halves, 0.0006) * step(0.125, out) * step(out, 0.190));
    return max(cut, line(fives, 0.0005) * step(0.190, out) * step(out, 0.206));
}
// Where the shadow lies when it is noon in a town, with its name along the line.
fn noons(q: vec2<f32>) -> f32 {
    var cut = 0.0;
    for (var i = 0u; i < params.towns_count; i++) {
        let way = way_of(params.towns[i].x);
        let along = dot(q, way) - params.towns[i].y; let aside = dot(q, vec2(way.y, -way.x));
        cut = max(cut, line(aside, 0.0008) * step(0.0, along) * step(along, 0.016));
        let corner = vec2(360.0 * f32(i % 5u), 160.0 + 80.0 * f32(i / 5u));
        cut = max(cut, letters(vec2(along - 0.0635, -aside) * -sign(way.x), vec2(0.045, 0.010), corner, vec2(360.0, 80.0)));
    }
    return cut;
}
fn screws(p: vec2<f32>) -> f32 {
    let c = abs(p) - vec2(0.274, 0.114);
    return max(line(length(c) - 0.0088, 0.0006), line(c.x * 0.8 + c.y * 0.6, 0.0012) * step(length(c), 0.0080));
}
fn engraved(p: vec2<f32>) -> f32 {
    let q = vec2(p.x, FOOT - p.y); let out = length(p); let hour = hour_at(q);
    var cut = max(line(out - 0.281, 0.0012), line(out - 0.275, 0.0005));
    cut = max(cut, max(line(out - 0.206, 0.0010), line(out - 0.190, 0.0006)));
    cut = max(cut, max(hour_lines(q, hour, out), numeral(p)));
    // The latitude it is made for, at the south.
    cut = max(cut, letters(vec2(-p.x, p.y - 0.226), vec2(0.066, 0.0135), vec2(0.0, 80.0), vec2(390.0, 80.0)));
    return max(cut, max(noons(q), screws(p)));
}


// THE LIGHT. One table of colours is the sky, and what brass and water mirror.

fn air(way: vec3<f32>) -> vec3<f32> {
    let up = clamp(way.y, 0.0, 1.0); let near = max(dot(way, sun()), 0.0);
    var c = light(sample(input1, vec2((sqrt(up) * 15.0 + 0.5) / 16.0, 0.5)).rgb);
    // Darker away from the sun, and bluer when that is high.
    c *= 0.68 + 0.32 * dot(normalize(way.xz + 1e-4), normalize(sun().xz + 1e-4)) * (1.0 - up);
    c = mix(c, c * vec3(0.66, 0.93, 1.35), smoothstep(0.35, 0.80, sun().y));
    let far = 0.8 / (way.y + 0.10);
    let cloud = smoothstep(0.50, 0.80, swell((way.xz * far + vec2(3.0, 0.0)) * vec2(0.9, 1.7)));
    c = mix(c, sunlight() * 0.24 + c * 0.35, 0.60 * cloud * smoothstep(0.01, 0.10, way.y));
    return c + sunlight() * (0.05 * pow(near, 8.0) + 0.16 * pow(near, 60.0));
}
fn sky(way: vec3<f32>) -> vec3<f32> { return air(way) + sunlight() * 1.2 * pow(max(dot(way, sun()), 0.0), 900.0); }      // and the sun
// A brushed face mirrors no one place of it, but the mean of what lies from the horizon to well over that.
// The sun itself is left out, for its shine is worked out by itself.
fn open_sky(way: vec3<f32>, wide: f32) -> vec3<f32> {
    let at = vec3(way.x, abs(way.y) + 0.05, way.z);
    let down = mix(0.8, 0.05, smoothstep(0.0, 0.5, length(way.xz)));       // straight up has no horizon of its own
    let low = air(normalize(vec3(at.x, down, at.z))) + air(normalize(vec3(-at.z, 2.0 * down, at.x)));
    return 0.15 * low + 0.28 * (air(normalize(at)) + air(normalize(at + vec3(0.0, wide, 0.0))));
}
fn sea(eye: vec3<f32>, way: vec3<f32>) -> vec3<f32> {
    let t = -(eye.y + 34.0) / way.y; let p = eye.xz + way.xz * t;
    let e = 0.05 + t * 0.0012; let s = vec2(0.11, 0.17); let here = swell(p * s);
    let slope = vec2(here - swell((p + vec2(e, 0.0)) * s), here - swell((p + vec2(0.0, e)) * s)) / e;
    let n = normalize(vec3(slope.x * 1.5, 1.0, slope.y * 1.5));
    let r = reflect(way, n); let f = 0.02 + 0.98 * pow(1.0 - max(dot(-way, n), 0.0), 5.0);
    // A small wave glitters if it leans just so, and most lean little.
    let h = normalize(sun() - way); let lean = length(h.xz - n.xz * h.y) / h.y;
    let glitter = 1.6 * exp(-lean * lean / 0.010) + 0.10 * exp(-lean * lean / 0.05);
    let deep = light(vec3(0.05, 0.20, 0.25)) * (0.5 + 0.5 * here);
    let c = mix(deep, sky(normalize(vec3(r.x, abs(r.y) + 0.02, r.z))), f * 0.85) + sunlight() * glitter;
    return mix(sky(normalize(vec3(way.x, 0.012, way.z))), c, exp(-t / 5200.0));
}
fn around(eye: vec3<f32>, way: vec3<f32>) -> vec3<f32> {
    var c = vec3(0.0);
    if (way.y > 0.0) { c = sky(way); } else { c = sea(eye, way); }
    // A headland, and one behind it.
    for (var i = 1.0; i > -0.5; i -= 1.0) {
        let turn = atan2(-way.x, way.z) - 0.10 * i;      // west of south
        let rise = smoothstep(0.86 + 0.25 * i, 0.20, turn + 0.22 * noise(vec2(turn * 6.0, i)));
        let ridge = (0.036 + 0.014 * i) * rise * (0.75 + 0.35 * noise(vec2(turn * 11.0, i)));
        let haze = mix(sky(normalize(vec3(way.x, 0.03, way.z))), light(vec3(0.17, 0.23, 0.28)), 0.62 - 0.32 * i);
        let above = way.y - 0.0015 * i + 0.0045;       // the water
        c = mix(c, haze, smoothstep(0.0008, -0.0008, above - ridge) * smoothstep(-0.0008, 0.0008, above) * smoothstep(0.0, 0.0024, ridge));
    }
    return c;
}
// How much is seen of a round thing so wide that way: of the sun, or of what a brushed face mirrors.
fn seen(p: vec3<f32>, way: vec3<f32>, wide: f32, looks: i32) -> f32 {
    var part = 1.0; var t = 0.0015;
    for (var i = 0; i < looks; i++) {
        let off = map(p + way * t).x;
        part = min(part, 0.5 + 0.5 * off / (wide * t + 1e-5));
        if (part < 0.0 || t > 1.6) { break; }
        t += clamp(off, 0.0007, 0.05);
    }
    // A low sun lies along the brass, and the steps past that are so small that they run out before the style is come to.
    // So it is asked for by itself, where the way crosses each of its faces and its middle.
    for (var i = -1.0; i < 1.5; i += 1.0) {
        let over = (i * BLADE - p.x) / (way.x + 1e-6);
        if (over > 0.0) {
            let at = p + way * over;
            part = min(part, 0.5 + 0.5 * style_side(vec2(FOOT - at.z, at.y - THICK)) / (wide * over + 1e-5));
        }
    }
    part = clamp(part, 0.0, 1.0);
    return part * part * (3.0 - 2.0 * part);
}
fn shadow(p: vec3<f32>) -> f32 { return seen(p, sun(), tan(0.5 * params.sun_size), 90); }
fn open_to_sky(p: vec3<f32>, n: vec3<f32>) -> f32 {
    var shut = 0.0; var weight = 1.0;
    for (var i = 1; i < 6; i++) {
        let h = 0.010 * f32(i * i);
        shut += (h - map(p + n * h).x) * weight; weight *= 0.6;
    }
    return clamp(1.0 - 5.0 * shut, 0.0, 1.0);
}
fn film(c0: vec3<f32>) -> vec4<f32> {
    let c = c0 * params.exposure / (0.45 + 1.35 * max(sun().y, 0.0));
    let kept = c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14);
    return vec4(pow(clamp(kept, vec3(0.0), vec3(1.0)), vec3(1.0 / 2.2)), 1.0);
}


// WHAT IT IS MADE OF

// Lichen grows round: how much of it is here, and how far out toward its rim.
fn lichen(p: vec2<f32>, size: f32, share: f32) -> vec2<f32> {
    var best = vec2(0.0);
    let ragged = 0.30 * size * (swell(p * 60.0) - 0.5) + 0.25 * size * (noise(p * 17.0) - 0.5);
    for (var i = -1; i < 2; i++) { for (var j = -1; j < 2; j++) {
        let cell = floor(p / size) + vec2(f32(i), f32(j));
        let middle = (cell + 0.2 + 0.6 * vec2(chance(cell), chance(cell + 31.0))) * size;
        let r = size * (0.12 + 0.36 * chance(cell + 7.0)) * step(chance(cell + 17.0), share);
        let away = length(p - middle) + ragged;
        let cover = smoothstep(r, r - 0.006, away) * step(0.001, r);
        if (cover > best.x) { best = vec2(cover, clamp(away / max(r, 0.01), 0.0, 1.0)); }
    } }
    return best;
}
fn stone(p: vec3<f32>, smooth_: vec3<f32>) -> vec3<f32> {
    let e = 0.0016; let k = 34.0; let here = octaves(p * k);
    let slope = vec3(octaves((p + vec3(e, 0.0, 0.0)) * k), octaves((p + vec3(0.0, e, 0.0)) * k),
                     octaves((p + vec3(0.0, 0.0, e)) * k)) - here;
    let n = normalize(smooth_ - 2.6 * (slope - smooth_ * dot(slope, smooth_)));
    let bed = octaves(p * vec3(2.6, 9.0, 3.4)); let tooth = octaves(p * 90.0);
    var ink = light(params.stone.rgb) * mix(0.70, 1.16, bed) * mix(0.72, 1.18, tooth);
    ink *= 1.0 - 0.5 * pits(p);
    ink *= 0.35 + 0.65 * smoothstep(0.0, 0.004, joint(along_wall(p)));
    let ochre = lichen(p.xz + 3.1, 0.19, 0.42 * params.grown * smoothstep(0.36, 0.55, length(p.xz)));
    let grey = lichen(p.xz * vec2(1.0, -1.0) + 7.7, 0.13, 0.35);
    ink = mix(ink, light(vec3(0.74, 0.74, 0.66)) * mix(0.55, 1.10, grey.y) * mix(0.7, 1.2, tooth), grey.x * 0.70);
    ink = mix(ink, light(vec3(0.76, 0.50, 0.17)) * mix(0.50, 1.15, ochre.y) * mix(0.6, 1.3, tooth), ochre.x * 0.85);
    // Green that the rain washed out of the brass.
    let washed = smoothstep(0.09, 0.0, eight_sides(p.xz)) * smoothstep(0.3, 0.7, octaves(p * 16.0));
    ink = mix(ink, ink * vec3(0.42, 0.74, 0.62), washed);
    let above = mix(sky(vec3(0.0, 0.8, 0.0)), sky(normalize(vec3(n.x, 0.15, n.z))), 0.35);
    return ink * (sunlight() * max(dot(n, sun()), 0.0) * shadow(p + n * 0.0015) + above * open_to_sky(p, n));
}
fn brass(p: vec3<f32>, smooth_: vec3<f32>, way: vec3<f32>) -> vec3<f32> {
    var n = smooth_; var cut = 0.0; let s = sun();
    if (n.y > 0.95 && p.y < THICK + 0.001) {
        let e = 0.0005;
        cut = engraved(p.xz);
        let lip = vec2(engraved(p.xz + vec2(e, 0.0)), engraved(p.xz + vec2(0.0, e))) - cut;
        n = normalize(n + 0.55 * vec3(lip.x, 0.0, lip.y));
    }
    // Brushed one way, and dulled where hands and rain have been.
    let brushed = noise(vec2(p.x * 1400.0, (p.z + p.y) * 24.0)) - 0.5;
    n = normalize(n + vec3(brushed * 0.05, 0.0, 0.03 * (octaves(p * 30.0) - 0.5)));
    let rim = 0.14 * smoothstep(0.2, 0.3, length(p.xz));
    let age = params.patina * smoothstep(0.42, 0.68, octaves(p * 9.0 + 2.0) + rim);
    let metal = mix(light(params.brass.rgb), light(params.brass.rgb * vec3(0.55, 0.50, 0.48)), age);
    let rough = mix(0.24, 0.46, age); let a = rough * rough;
    // The sun's own shine, spread as wide as the brushing spreads it.
    let nl = max(dot(n, s), 0.0); let nv = max(dot(n, -way), 0.0); let nh = max(dot(n, normalize(s - way)), 0.0);
    let den = nh * nh * (a * a - 1.0) + 1.0;
    let shine = min(a * a / (PI * den * den) * 0.25 / max(0.25, nv + nl), 6.0);
    let lit = sunlight() * nl * shadow(p + smooth_ * 0.0012);
    // What stands round it: sky, or stone and brass where they are in the way.
    let soft = normalize(mix(reflect(way, n), n, rough * 0.7));
    var close = light(params.stone.rgb) * (0.22 * sunlight() * max(s.y, 0.0) + 0.13 * sky(vec3(0.0, 1.0, 0.0)));
    // What stands over the plate is the style: the side of it that is turned this way, in the sun or out of it.
    if (soft.y > 0.0) { close = metal * (0.45 * open_sky(soft, 0.5) + 0.20 * sunlight() * smoothstep(-0.1, 0.4, s.x * sign(p.x))); }
    let open = open_sky(soft, rough);
    let mirrored = mix(close, open, seen(p + smooth_ * 0.002, soft, rough * 0.5, 40));
    let f = metal + (1.0 - metal) * pow(1.0 - nv, 5.0);
    let c = f * (mirrored * mix(0.55, 1.0, open_to_sky(p, smooth_)) + lit * (shine * 3.0 + 0.16));
    // Black wax stands in the cuts, and verdigris where it has gone.
    let green = params.patina * smoothstep(0.56, 0.70, octaves(p * 15.0));
    let wax = mix(vec3(0.006, 0.005, 0.004), light(vec3(0.24, 0.46, 0.38)), green);
    return mix(c, wax * (lit * 0.35 + mirrored * 0.5), cut * 0.94);
}
