"""A film about a record: documents printed over one another, then a crystal photographed under a microscope.

It runs for thirty-eight seconds. A white title holds over red type, a blue
section of an optical instrument and oversized words that slide. These give
way to one field of crystal in green light, where the plane in focus travels
through the depth and the view draws nearer. Then the same specimen is seen
three ways at once, in violet, in green and as grey relief, and a report ends
the film, which begins again. Every record, instrument and specimen here is
invented.

EDIT THESE FIRST
  DOCUMENTS to REPORT — when each scene comes, is there, goes and is gone, in seconds.
  STAGES — the line under the pictures, and when each is shown.
  SPECIMEN — the crystal, and the colours of the three lights it is seen in.
  BRIGHT, FILM — how bright an edge must be to glow, and how coarse the grain of the film is.
"""

from functools import partial

import numpy as np

from sigil import motion, sketch, use_time
from sigil.compositor import layer, shader, stack
from sigil.elements import box, canvas, image, rule, text
from sigil.signals import computed, when

WIDTH, HEIGHT, DURATION = 1880, 800, 38
WHITE, BLUE, RED, MAGENTA = "#dbdfda", "#175d86", "#9b122a", "#8d3f76"
PAPER, PRINTED, GREEN = "#790d22", "#210709", "#24492b"

# When each begins to come, is there, begins to go and is gone.
DOCUMENTS = (-1, 0, 6.5, 7.3)
TITLE = (1.6, 2.8, 5.3, 6.1)
FIELD = (6.7, 7.6, 17.5, 18.1)
COMPARISON = (17.6, 18.2, 30.5, 31.1)
REPORT = (30.7, 31.5, 36.6, 37.5)
STAGES = [("ACQUIRE / HOLD THE FIELD", 7, 10),
          ("FOCAL PLANE / TRAVERSE", 10, 18),
          ("CHANGE THE LIGHT / RETAIN THE OBJECT", 18, 26),
          ("EXPOSURE HELD / COMPARE THE EDGES", 26, 31)]
HELD = 26                   # the specimen stands still from here on, and the film it is printed on does not

# What SPECIMEN answers: the crystal in one of three lights, or how far from the focus each place of it lies.
TRANSMITTED, RELIEF, VIOLET, DEPTH = range(4)
DEEPEST_BLUR = 6            # what lies furthest from the focus is blurred by this deviation
ROOM = 3 * DEEPEST_BLUR     # and the blur spreads this far past the edge of a field

# Two sheets of six-sided facets, one behind the other, on a tilted bed. The same place of the specimen is the same
# in every light and at every magnification, since all of them are worked out from it.
SPECIMEN = """
const CELL = vec2<f32>(0.72, 0.645);

// Chance is what is left of a sine's last digits, in which one device's own differs from another's. This polynomial
// is the same on all of them, and so is the crystal.
fn chance(at: vec2<f32>) -> f32 {
    let turns = fma(fma(at.x, 127.1, at.y * 311.7), -0.15915494, 0.25);
    let part = 0.25 - abs(turns - floor(turns + 0.5));
    let sine = part * fma(fma(part * part, 74.4388885, -41.1693687), part * part, 6.28230858);
    return fract(sine * 43758.5453);
}

// Noise that fades to its average where a pixel is too wide to show it.
fn detail(at: vec2<f32>, pixel: f32, frequency: f32) -> f32 {
    return mix(0.5, noise(at * frequency), 1.0 - smoothstep(0.22, 0.85, pixel * frequency));
}

fn turned(at: vec2<f32>, angle: f32) -> vec2<f32> {
    return vec2<f32>(cos(angle) * at.x - sin(angle) * at.y, sin(angle) * at.x + cos(angle) * at.y);
}

// Whole up to a line, and less the further past it.
fn fall(past: f32, sharpness: f32) -> f32 { return exp(-max(past, 0.0) * max(past, 0.0) * sharpness); }

// How bright a line is this far from its middle.
fn line(away: f32, width: f32) -> f32 { return exp(-abs(away) / width); }

struct Facet {
    outside: f32,           // how far outside the facet a place lies, below 0 within it
    normal: vec2<f32>,      // away from the middle, over the side nearest the place
    seed: f32,
    radius: f32,
}

fn facet(place: vec2<f32>, cell: vec2<f32>, sheet: f32, pose: f32) -> Facet {
    var found: Facet;
    found.seed = chance(cell + sheet * vec2<f32>(13.7, 61.9));
    found.radius = (0.292 + 0.225 * chance(cell + vec2<f32>(8.7, 51.3)))
        * (0.94 + 0.06 * sin(pose * 0.36 + cell.x * 0.69 + cell.y * 0.27));
    let angle = (found.seed - 0.5) * 0.34 + sin(pose * 0.37 + cell.y * 0.51) * 0.065;
    let within = turned(place, -angle) * vec2<f32>(0.88 + chance(cell + vec2<f32>(5.8, 44.1)) * 0.21,
                                                   0.93 + chance(cell + vec2<f32>(16.1, 7.4)) * 0.18);
    found.outside = -100.0;
    for (var side = 0.0; side < 6.0; side += 1.0) {
        let normal = turned(vec2<f32>(1.0, 0.0), side * 1.04719755 + 0.52359877);
        let reach = found.radius * (0.95 + 0.10 * chance(cell + vec2<f32>(side * 7.3, 11.7)));
        let outside = dot(within, normal) - reach;
        if (outside > found.outside) {
            found.outside = outside;
            found.normal = turned(normal, angle);
        }
    }
    return found;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * (params.size + 2.0 * params.room) - params.room;
    if (any(at < vec2<f32>(0.0)) || any(at > params.size)) { return vec4<f32>(0.0); }
    let view = i32(params.view);

    // From the picture to the specimen, which is turned, tilted away and a little uneven.
    let unit = 5.2 / (min(params.size.x, params.size.y) * params.magnification);
    var place = turned((at - params.size * 0.5) * unit, 0.37);
    let perspective = max(0.42, 1.0 + (place.x - place.y) * 0.095);
    place = place / perspective * vec2<f32>(1.0, 1.17);
    place += (vec2<f32>(noise(place * 0.85 + 3.1), noise(place * 0.91 + 17.0)) - 0.5) * 0.14;
    let pixel = unit / (frame.pixel_ratio * perspective);
    let pose = floor(params.seconds * 0.44);

    // The crystal is a ragged mass along a bent spine, in light and a blue haze that both end at a slanting line.
    let bed = noise(place * 1.1) * 0.57 + noise(place * 3.7) * 0.26 + detail(place, pixel, 46.0) * 0.17;
    let spine = 0.12 * sin(place.x * 1.15) - 0.20;
    let envelope = length(vec2<f32>((place.x + 0.24) / 3.65, (place.y - spine) / 1.19));
    let mass = 1.0 - smoothstep(0.72, 1.20, envelope + (noise(place * 1.35) - 0.5) * 0.36);
    let beam = fall(place.y + 0.31 - place.x * 0.12, 1.9) * (0.34 + 0.86 * smoothstep(-3.6, 2.7, place.x));
    let haze = fall(place.y + 0.70 - place.x * 0.10, 7.5);
    let pool = 0.20 + beam * 1.62;

    var grounds = array(vec3<f32>(0.024, 0.12, 0.054) * (0.40 + bed * 1.10) * pool,
                        vec3<f32>(0.036, 0.038, 0.038) * (0.5 + bed * 1.25),
                        vec3<f32>(0.30, 0.073, 0.235) * (0.26 + bed * 0.75) * pool
                            + vec3<f32>(0.11, 0.16, 0.31) * haze * 0.54);
    var glows = array(vec3<f32>(0.13, 0.34, 0.14), vec3<f32>(0.22), vec3<f32>(0.39, 0.17, 0.37));
    var exposed = grounds[min(view, 2)];
    var deepest = 0.91;
    var covered = 0.0;

    for (var sheet = 1.0; sheet >= 0.0; sheet -= 1.0) {
        let plane = place + vec2<f32>(0.21, -0.13) * sheet
            + (vec2<f32>(noise(place * 0.62 + sheet * 7.1), noise(place * 0.73 + sheet * 23.2)) - 0.5) * 0.15;
        for (var neighbor = 0; neighbor < 9; neighbor++) {
            let cell = floor(plane / CELL) + vec2<f32>(f32(neighbor % 3), f32(neighbor / 3)) - 1.0;
            let astray = vec2<f32>(chance(cell + sheet * vec2<f32>(91.4, 12.3)),
                                   chance(cell + sheet * vec2<f32>(91.4, 12.3) + vec2<f32>(41.7, 29.4))) - 0.5;
            let middle = (cell + 0.5) * CELL + vec2<f32>(fract(cell.y * 0.5) * 0.72, 0.0)
                + astray * vec2<f32>(0.085, 0.11);
            let local = plane - middle;
            if (dot(local, local) > 0.49) { continue; }
            if (chance(cell + vec2<f32>(22.9, 48.7) + sheet * 13.3) < 0.10 + sheet * 0.10) { continue; }
            let here = facet(local, cell, sheet, pose - sheet);
            if (here.outside > 0.075) { continue; }

            // What is out of focus has wide edges, and what is hollow or at the rim of the mass covers little.
            let lean = middle.y * 0.115 - middle.x * 0.075;
            let depth = clamp(0.47 + sheet * 0.25 + lean + here.seed * 0.035, 0.02, 0.98);
            let defocus = abs(depth - params.focus);
            let width = max(pixel * 0.9, 0.005) + defocus * 0.010;
            let hollow = smoothstep(0.61, 0.79, noise(middle * 0.86 + vec2<f32>(19.3, 4.7)));
            let body = mass * (1.0 - hollow) * (0.40 + 0.60 * noise(middle * 1.45));
            let coverage = (1.0 - smoothstep(-width, width, here.outside)) * body * select(0.90, 0.37, sheet > 0.5);
            if (coverage > covered) {
                deepest = depth;
                covered = coverage;
            }
            if (view == 3) { continue; }

            // Its edge, a second line inside it, and the edge of its far side seen through it.
            let contrast = 1.0 - smoothstep(0.15, 0.77, defocus) * 0.72;
            let edge = line(here.outside, max(0.009, width));
            let inset = line(here.outside + 0.044, max(0.006, width * 0.75));
            let behind = facet(local + vec2<f32>(-0.041, 0.073) * (0.75 + here.seed * 0.85), cell, sheet, pose - sheet);
            let back = line(behind.outside, max(0.008, width));
            let membrane = (edge + inset * 0.72 + back * 0.46) * contrast;
            let rim = 0.18 + beam * (0.66 + here.seed * 0.65);

            // Its substance: three finenesses of grain, pits, and the planes it cleaves along.
            let inner = clamp(-here.outside / here.radius, 0.0, 1.0);
            let coarse = detail(plane + here.seed * 7.0, pixel, 18.0);
            let grains = detail(plane + here.seed * 11.0, pixel, 73.0);
            let fine = detail(plane + here.seed * 31.0, pixel, 142.0);
            let grit = smoothstep(0.60, 0.83, grains) * (0.4 + 0.6 * coarse);
            let pits = smoothstep(0.66, 0.83, 1.0 - grains) * inner;
            let across = dot(local, turned(vec2<f32>(1.0, 0.0), here.seed * 3.14));
            let cleavage = exp(-abs(sin(across * 51.0 + noise(plane * 7.1) * 3.1)) * 37.0)
                * (1.0 - smoothstep(0.18, 0.70, pixel * 51.0));

            let normal = normalize(vec3<f32>(-here.normal * (0.38 + inner * 0.24), 0.64));
            let light = normalize(vec3<f32>(-0.48, -0.63, 0.84));
            let lit = 0.16 + max(dot(normal, light), 0.0) * 0.94;
            let glint = pow(max(dot(normal, normalize(light + vec3<f32>(0.0, 0.0, 1.0))), 0.0), 17.0);
            let density = (0.55 + coarse * 0.60 + grit * 0.33) * inner;

            var color: vec3<f32>;
            if (view == 0) {
                color = vec3<f32>(0.26, 0.66, 0.26) * exp(-vec3<f32>(0.45, 0.91, 0.62) * density)
                        * (0.30 + lit * 0.39) * pool
                    + vec3<f32>(0.48, 0.92, 0.41) * membrane * rim * 0.91
                    + (vec3<f32>(0.35, 0.56, 0.17) * grit * 0.21 - vec3<f32>(0.09, 0.16, 0.07) * pits
                        + vec3<f32>(0.20, 0.42, 0.22) * cleavage * 0.22) * contrast
                    + vec3<f32>(0.61, 0.80, 0.48) * glint * 0.13;
            } else if (view == 1) {
                color = vec3<f32>(0.93, 0.98, 1.0) * ((0.075 + lit * (0.20 + inner * 0.31)) * pool
                    + ((grains - 0.5) * 0.17 + (fine - 0.5) * 0.075) * contrast
                    + membrane * rim * 0.67 + glint * 0.20 - cleavage * 0.08);
            } else {
                color = vec3<f32>(0.48, 0.14, 0.39) * exp(-vec3<f32>(0.57, 0.91, 0.46) * density)
                        * (0.33 + lit * 0.62) * pool
                    + vec3<f32>(0.30, 0.34, 0.57) * haze * lit * 0.34
                    + (vec3<f32>(1.0, 0.69, 0.88) * edge * 1.48 + vec3<f32>(0.70, 0.69, 1.0) * inset * 0.78
                        + vec3<f32>(0.85, 0.34, 0.66) * back * 0.65) * contrast * rim
                    + (vec3<f32>(0.80, 0.39, 0.59) * grit * 0.18 - vec3<f32>(0.19, 0.04, 0.15) * pits
                        + vec3<f32>(0.79, 0.54, 0.74) * cleavage * 0.21) * contrast;
            }
            color *= (0.78 + coarse * 0.13 + fine * 0.14) * (0.94 + 0.06 * sin(pose * 0.37));
            exposed = mix(exposed, clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), coverage);
            let halo = line(here.outside, max(0.028, width * 3.0)) * 0.26 + line(here.outside, 0.074) * 0.15;
            exposed += glows[view] * halo * body * contrast * rim;
        }
    }
    if (view == 3) { return vec4<f32>(vec3<f32>(clamp(abs(deepest - params.focus) * 1.55, 0.0, 1.0)), 1.0); }

    let corner = length((at / params.size - 0.5) * vec2<f32>(params.size.x / params.size.y, 1.0));
    let vignette = 1.0 - 0.28 * smoothstep(0.35, 1.25, corner);
    let speckle = (chance(floor(at)) - 0.5) * 0.010;
    return vec4<f32>(clamp(exposed * vignette + speckle, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""

# input0 is the specimen, input1 and input2 the same under half the deepest blur and all of it, input3 its depth.
FOCUS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let level = 2.0 * sample(input3, uv).r;
    let near = mix(sample(input0, uv), sample(input1, uv), min(level, 1.0));
    return mix(near, sample(input2, uv), max(level - 1.0, 0.0));
}
"""

# What of a picture is bright enough to glow.
BRIGHT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let color = sample(input0, uv);
    return color * smoothstep(0.45, 0.60, max(max(color.r, color.g), color.b) / max(color.a, 0.0001));
}
"""

# The grain of the film, another in each of its frames and coarser where more light fell on it.
FILM = """
fn chance(cell: vec2<f32>) -> f32 {
    var mixed = fract(cell.xyx * vec3<f32>(0.1031, 0.1030, 0.0973));
    mixed += dot(mixed, mixed.yxz + 33.33);
    return fract((mixed.x + mixed.y) * mixed.z);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let color = sample(input0, uv);
    let cell = floor(uv * frame.resolution / frame.pixel_ratio);
    let grain = chance(cell + params.exposure * vec2<f32>(17.0, 43.0)) - 0.5;
    let amount = 0.011 + 0.012 * sqrt(max(dot(color.rgb, vec3<f32>(0.2126, 0.7152, 0.0722)), 0.0));
    let flicker = 1.0 + 0.003 * sin(params.exposure * 1.753);
    return vec4<f32>(clamp(color.rgb * flicker + grain * amount, vec3<f32>(0.0), vec3<f32>(1.0)), color.a);
}
"""

STYLESHEET = [
    rule(":root", background="#030406", color=WHITE, font_family="Courier", font_size=17),
    rule("text, .scene, .field, .rule", position="absolute"),
    rule(".scene", inset=0),
    rule(".field", overflow="hidden"),
    rule(".bold", font_weight=700),
    rule(".stamp", font_family="Helvetica Neue", font_weight=900, font_stretch=0.75),
    rule(".centred", width=WIDTH, text_align="center"),
]


def line(words, left, top, size=17, **style):
    return text(words, left=left, top=top, font_size=size, **style)


def shown(time, cue):
    """How much of something shows, from 0 to 1, by the four moments of its cue."""
    comes, there, goes, gone = cue
    return motion.smoothstep(comes, there, time) * (1 - motion.smoothstep(goes, gone, time))


def instrument(graphics):
    """An optical train in section: five lenses in their mounts along one axis, and the rays through them."""
    axis = 326
    graphics.no_fill()
    graphics.stroke(BLUE)
    graphics.stroke_width(1.25)
    graphics.lines([(70, axis, 1740, axis), (85, 270, 230, 270), (85, 382, 230, 382)])
    graphics.rect(95, 285, 73, 82)
    graphics.lines([(x, 286, x, 367) for x in range(100, 164, 4)])
    for middle, radius, length in ((291, 70, 54), (469, 96, 99), (707, 64, 38), (1122, 103, 88), (1490, 126, 125)):
        left, right = middle - length / 2, middle + length / 2
        top, bottom = axis - radius, axis + radius
        graphics.rect(left, top - 25, length, 2 * radius + 50)
        graphics.rect(left - 6, top - 34, length + 12, 10)
        graphics.rect(left - 6, bottom + 24, length + 12, 10)
        for bulge in (middle - radius * 0.36, middle + radius * 0.36):
            graphics.bezier(middle, top, bulge, axis - radius / 2, bulge, axis + radius / 2, middle, bottom)
        graphics.lines([(middle, 530, middle, 568), (left, 552, right, 552),
                        (left - 4, 556, left + 4, 548), (right - 4, 556, right + 4, 548)])
        for x in (left + 8, right - 8):
            graphics.circle(x, top - 17, 2.5)
            graphics.circle(x, bottom + 17, 2.5)
    ray = np.array([(169, 29), (291, 50), (469, 70), (707, 0), (1122, 82), (1490, 104), (1710, 69)])
    graphics.polygon(ray * (1, -1) + (0, axis), closed=False)
    graphics.polygon(ray + (0, axis), closed=False)

    graphics.stroke_width(0.65)
    graphics.lines([(1690, y, 1732, y + 16) for y in range(255, 396, 20)])
    graphics.lines([(x, 610, x, 630) for x in range(90, 1741, 24)])
    graphics.lines([(90, 610, 1740, 610), (882, 150, 882, 470), (859, 150, 905, 150), (859, 470, 905, 470)])
    graphics.rect(862, 273, 40, 106)
    graphics.triangle(823, 270, 945, 349, 823, 349)
    graphics.lines([(827, 279 + step * 4.3, 830 + step * 6.4, 344) for step in range(15)])


def response(graphics):
    """Three invented curves over a grid."""
    graphics.no_fill()
    graphics.stroke("#40536b")
    graphics.stroke_width(0.8)
    graphics.lines([(x, 0, x, 174) for x in range(0, 611, 61)] + [(0, y, 610, y) for y in range(0, 175, 29)])
    graphics.stroke_width(1.5)
    along = np.arange(306)
    for curve, ink in enumerate(("#c4c8c3", "#ae5992", "#aa3137")):
        peak = np.maximum(0, 1 - abs(along - 120 - curve * 16) / (40 + curve * 12)) ** 2
        level = 0.17 * np.sin(along * 0.043 + curve * 0.6) + 0.04 * np.sin(along * 0.103) + 0.65 * peak
        graphics.stroke(ink)
        graphics.polygon(np.stack([along * 2, 130 - 105 * level - curve * 18], axis=1), closed=False)


def rulers(magnification, edges, graphics):
    """Marks at the middle of each side, a bar 0.4 units of the specimen long and, with ``edges``, ticks along two."""
    width, height = graphics.width, graphics.height
    graphics.stroke("#d1d8cbaa")
    graphics.stroke_width(0.7)
    for side in (-1, 1):
        graphics.lines([(width / 2 + side * 6, y, width / 2 + side * 22, y) for y in (25, height - 25)])
        graphics.lines([(x, height / 2 + side * 5, x, height / 2 + side * 18) for x in (20, width - 20)])
    end = 25 + min(width, height) * magnification * 0.4 / 5.2
    graphics.stroke("#edf1de")
    graphics.stroke_width(1.2)
    graphics.lines([(25, height - 28, end, height - 28), (25, height - 33, 25, height - 23),
                    (end, height - 33, end, height - 23)])
    if edges:
        graphics.stroke_width(0.65)
        graphics.lines([(x, 0, x, 10 if tick % 5 else 18) for tick, x in enumerate(np.linspace(25, width - 25, 41))])
        graphics.lines([(0, y, 8 if tick % 4 else 15, y) for tick, y in enumerate(np.linspace(24, height - 24, 25))])


def exposure(size, view, **optics):
    """The specimen through a lens: soft where it lies out of focus, and lit a little past its bright edges."""
    seen, depth = (shader(SPECIMEN, size=size, room=ROOM, view=each, **optics) for each in (view, DEPTH))
    focused = shader(FOCUS, seen, seen.blurred(DEEPEST_BLUR / 2), seen.blurred(DEEPEST_BLUR), depth)
    bright = shader(BRIGHT, focused)
    return stack(focused, layer(bright, blur=1.15, opacity=0.13, blend_mode="screen"),
                 layer(bright, blur=3.68, opacity=0.12, blend_mode="screen"))


def field(left, top, width, height, view, optics, edges=False):
    """A photograph of the specimen under its rulers."""
    return box(
        image(computed(lambda: exposure((width, height), view, **optics())), position="absolute", inset=-ROOM),
        canvas(lambda graphics: rulers(optics()["magnification"], edges, graphics), position="absolute", inset=0),
        line("0.4", 25, height - 54, 12, color="#d2dccf"),
        classes="field", left=left, top=top, width=width, height=height)


def printed(drawing, exposure):
    """A drawing on one frame of the film."""
    return shader(FILM, drawing, exposure=exposure)


def documents(time):
    slide = computed(lambda: -44 + 88 * motion.smoothstep(0, 7, time()))
    stamped = computed(lambda: motion.smoothstep(4.8, 5.4, time()))
    indexed = computed(lambda: motion.smoothstep(5.4, 6.0, time()))
    return [
        canvas(instrument, position="absolute", top=42, width=WIDTH, height=631),
        line("OBSERVATION / 023", 1260, 24, 18, color=BLUE),
        line("SECTION THROUGH THE IMAGE PLANE", 105, 701, 16, color=BLUE),
        line("FIG. 04     LONGITUDINAL OPTICAL SECTION     1 : 1", 100, 746, 14, color=BLUE),
        (line("THE OPTICAL RECORD", 431, top, 44, color=RED, classes="bold") for top in range(-67, 675, 57)),
        box(classes="rule", left=1107, top=165, width=643, height=486, background=PAPER),
        line("OBSERVATION", 1140, 185, 42, color=PRINTED, classes="bold"),
        line("IMAGING DIVISION\nRECORD 023 / COPY 04\n\nSUBJECT: OPTICAL STRUCTURE\n\n"
             "ALL FIELDS REFER TO ONE OBJECT.\nA CHANGE OF VIEW MUST NOT\nBE MISTAKEN FOR A CHANGE\nOF SPECIMEN.\n\n"
             "ATTACH CONTACT EXPOSURES\nTO THE OBSERVATION RECORD.", 1140, 266, 19, color=PRINTED),
        line("UNRESOLVED", -177, 334, 226, color=GREEN, classes="stamp", translate_x=slide, opacity=stamped),
        line("UNRESOLVED", -82, 282, 231, color="#89132e", classes="stamp", translate_x=slide, opacity=stamped),
        line("RECORD OF EFFECTIVENESS", 700, 585, 45, color=MAGENTA, classes="bold", opacity=indexed),
        box(classes="rule", left=702, top=634, width=1150, height=3, background=MAGENTA, opacity=indexed),
    ]


def title():
    return [line("THE OPTICAL RECORD", 0, 328, 80, color="#efece2", classes="centred bold"),
            line("an observation in four parts", 0, 433, 23, color="#d6d3c8", classes="centred")]


def stages(time):
    return (line(words, 38, 718, 14,
                 opacity=computed(lambda start=start, end=end: shown(time(), (start, start + 0.3, end - 0.3, end))))
            for words, start, end in STAGES)


def transmitted_field(time, far, near):
    return [
        field(38, 106, 1804, 604, TRANSMITTED, far),
        line("EXPOSURE 01 / TRANSMITTED FIELD", 39, 32, 24),
        line("OPTICAL RECORD 023", 1527, 38, 18),
        line("FIELD POSITION  0.000 / 0.000", 39, 742, 16),
        line("ONE OBJECT / CONTINUOUS OBSERVATION", 1414, 742, 16),
        stages(time),
    ]


def comparison(time, far, near):
    return [
        field(38, 106, 1174, 604, VIOLET, near, edges=True),
        field(1230, 106, 612, 286, TRANSMITTED, computed(lambda: {**far(), "focus": 0.45})),
        field(1230, 424, 612, 286, RELIEF, near),
        line("EXPOSURE 02 / MULTIPLE ILLUMINATION", 39, 32, 24),
        line("OPTICAL RECORD 023", 1527, 38, 18),
        line("TRANSMISSION / CONTEXT", 1230, 82, 14, color="#a4b7a4"),
        line("RELIEF / COMMON IMAGE PLANE", 1230, 400, 14, color="#b1adab"),
        line("FIG. 02   INTERFERENCE AT THE BOUNDARY", 39, 742),
        line("SIMULTANEOUS FIELDS", 1230, 742),
        line("023 / B", 1723, 742),
        stages(time),
    ]


def report(near):
    return [
        line("OBSERVATION 023", 66, 46, 24, classes="bold"),
        line("INDEX OF AGREEMENT", 65, 92, 57, color=MAGENTA, classes="bold"),
        box(classes="rule", left=66, top=165, width=1727, height=2, background=MAGENTA),
        line("01    The field is continuous.\n\n02    Magnification preserves position.\n\n"
             "03    The boundary survives a change of light.\n\n04    Apparent depth follows the focal plane.",
             68, 207, 25),
        line("DETERMINATION", 68, 487, 18, color="#939ead"),
        line("STRUCTURE CHANGES.\nOR THE RECORD DOES.", 65, 525, 46, classes="bold"),
        field(1154, 202, 642, 286, VIOLET, near),
        line("EXPOSURE RESPONSE / RELATIVE UNITS", 1170, 509, 14, color="#a7acb3"),
        canvas(response, position="absolute", left=1170, top=536, width=610, height=174),
        line("RELIEF", 1789, 649, 14, color="#dadeda"),
        line("VIOLET", 1789, 625, 14, color="#d994c0"),
        line("FIELD", 1789, 606, 14, color="#d7898d"),
        line("IMMOBILITY IS NOT AGREEMENT.", 68, 723, color=MAGENTA),
        line("END OF RECORD     /     023", 1490, 747, 15),
    ]


@sketch(size=(WIDTH, HEIGHT), capture_at=24, duration=DURATION,
        tags=("Studies/Film", "Typography/Titles", "Materials/Optics", "Motion/Sequence"))
def andromeda_optical_lab():
    clock = use_time()
    time = computed(lambda: clock() % DURATION)

    def ease(low, high):
        return motion.smoothstep(low, high, time())

    optics = computed(lambda: dict(seconds=min(time(), HELD), focus=0.24 + 0.55 * ease(9, 15) - 0.36 * ease(19, 26)))
    far = computed(lambda: dict(optics(), magnification=1 + 0.4 * ease(14, 16)))
    near = computed(lambda: dict(optics(), magnification=1.65 + 0.35 * ease(20, 23)))
    dark = computed(lambda: max(0, 1 - time() / 0.45) + ease(37.5, 37.95))
    exposed = computed(lambda: motion.step_index(time(), frequency=24))

    def scene(cue, content, *given, **style):
        """A scene over the whole frame, made only while some of it shows."""
        much = computed(lambda: shown(time(), cue))
        return when(computed(lambda: much() > 0),
                    lambda: box(content(*given), classes="scene", key=content.__name__, opacity=much, **style))

    return box(
        scene(DOCUMENTS, documents, time),
        scene(TITLE, title),
        scene(FIELD, transmitted_field, time, far, near),
        scene(COMPARISON, comparison, time, far, near),
        scene(REPORT, report, near, background="#040609"),
        box(classes="scene", background="black", opacity=dark),
        stylesheet=STYLESHEET,
        filter=computed(lambda: partial(printed, exposure=exposed())))
