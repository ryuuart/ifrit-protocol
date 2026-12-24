"""A camera passage written as light through a slit: two walls of streaming colour, between two title cards.

The title fades as the walls come up, magenta and violet on the left and
orange on the right of a pale core. The camera runs between them for twenty-four seconds.
Part way it rolls a quarter turn, so the walls become a floor and a ceiling,
and at the end they part into a tall bright doorway. A short card closes the
film, which then begins again. The light glows a little past itself and is
printed with the grain of film, both of them only where there is light.

EDIT THESE FIRST
  FILM, OPENING, CLOSING — when the picture and each of the cards comes and goes, in seconds.
  TRAVEL — when the camera sets out and how long it runs.
  ROLL, ARRIVAL — in PASSAGE, when on that run the camera turns, and when the doorway shows and opens.
  LEFT, RIGHT — in PASSAGE, the two gels of each wall.
"""

from sigil import motion, sketch
from sigil.compositor import shader
from sigil.elements import box, image, rule, text

WIDTH, HEIGHT, DURATION = 1800, 900, 28

# When each begins to come, is there, begins to go and is gone.
FILM = (1.8, 4.0, 25.0, 26.0)
OPENING = (0.2, 1.2, 2.8, 4.2)
CLOSING = (26.0, 26.5, 27.3, 27.95)
TRAVEL = (2.5, 24.0)

# The picture is worked out for a moment of the run from nothing before it. Lengths are halves of the frame's height,
# from its middle, and `pixel` is how much of one a pixel covers: what is finer than that is drawn as its average.
PASSAGE = """
const ROLL = vec2<f32>(8.5, 11.3);              // begins to turn, has turned
const ARRIVAL = vec3<f32>(17.0, 20.2, 24.0);    // the doorway begins to show, has taken over, is wide open
const LEFT = array(vec3<f32>(0.23, 0.024, 0.53), vec3<f32>(1.0, 0.043, 0.22));
const RIGHT = array(vec3<f32>(1.0, 0.29, 0.034), vec3<f32>(0.73, 0.067, 0.033));
const CYAN = vec3<f32>(0.10, 0.73, 0.93);

fn chance(cell: vec2<f32>) -> f32 {
    var mixed = fract(cell * vec2<f32>(123.34, 456.21));
    mixed += dot(mixed, mixed + 45.32);
    return fract(mixed.x * mixed.y);
}

fn noise(place: vec2<f32>) -> f32 {
    let cell = floor(place);
    let part = fract(place);
    let eased = part * part * (3.0 - 2.0 * part);
    return mix(mix(chance(cell), chance(cell + vec2<f32>(1.0, 0.0)), eased.x),
               mix(chance(cell + vec2<f32>(0.0, 1.0)), chance(cell + vec2<f32>(1.0, 1.0)), eased.x), eased.y);
}

fn bell(away: f32) -> f32 { return exp(-away * away); }

fn line(away: f32, width: f32, pixel: f32) -> f32 {
    return 1.0 - smoothstep(width, width + max(pixel, 0.0005), abs(away));
}

// One line in every whole step of `along`.
fn lines(along: f32, width: f32, pixel: f32) -> f32 {
    let drawn = 1.0 - smoothstep(width, width + clamp(pixel, 0.001, 0.22), abs(fract(along) - 0.5));
    return mix(drawn, min(1.0, width * 2.0), smoothstep(0.20, 0.78, pixel));
}

// The artwork behind the slit: fibres of three finenesses that break off, a few branches and ribbons, and a veil.
fn artwork(at: vec2<f32>, pixel: vec2<f32>) -> f32 {
    let cloud = noise(at * vec2<f32>(0.83, 0.17));
    let warp = (cloud - 0.5) * 0.17 + (noise(at * vec2<f32>(3.7, 0.7)) - 0.5) * 0.033;
    let place = vec2<f32>(at.x + warp, at.y);

    var pitches = array(43.0, 119.0, 283.0);
    var strengths = array(0.90, 0.73, 0.52);
    var fibres = 0.0;
    for (var tier = 0; tier < 3; tier++) {
        let along = place.x * pitches[tier] + sin(place.y * 0.61 + f32(tier) * 3.1) * 0.19;
        let seed = chance(vec2<f32>(floor(along), f32(tier) * 11.7));
        let strand = lines(along + seed * 0.43, 0.005 + pow(seed, 7.0) * 0.19, pixel.x * pitches[tier]);
        let kept = noise(vec2<f32>(floor(along) * 0.107, place.y * (0.28 + seed * 0.41) + seed * 16.0));
        fibres += strand * smoothstep(0.20 + seed * 0.21, 0.67, kept) * strengths[tier];
    }

    let bend = sin(place.x * 77.0 + noise(place * vec2<f32>(4.1, 0.9)) * 4.7)
        + sin(place.y * 1.2 + place.x * 13.0) * 0.43;
    let branches = line(bend, 0.044, max(pixel.x * 77.0, pixel.y * 2.0))
        * smoothstep(0.34, 0.74, noise(place * vec2<f32>(2.0, 0.41) + 9.2))
        * (1.0 - smoothstep(0.26, 0.87, pixel.x * 77.0));

    let across = place.x * 16.0 + noise(place * vec2<f32>(0.3, 0.11)) * 3.0;
    let bright = noise(vec2<f32>(floor(across) * 0.27, place.y * 0.39));
    let ribbons = lines(across, 0.016, pixel.x * 16.0) * bright * bright;

    let veil = cloud * cloud * cloud * (0.26 + 0.74 * noise(place * vec2<f32>(9.0, 0.47)));
    let resolved = 1.0 - smoothstep(0.24, 0.93, max(pixel.x * 63.0, pixel.y * 13.0));
    let flakes = mix(0.5, noise(place * vec2<f32>(63.0, 13.0)), resolved);
    return (0.006 + fibres * 1.1 + branches * 0.09 + ribbons * 0.44 + veil * 0.077) * (0.33 + flakes * 1.11);
}

// Two walls that run away to a line down the middle, the artwork streaming along them.
fn walls(at: vec2<f32>, pixel: f32) -> vec3<f32> {
    let side = select(1.0, -1.0, at.x < 0.0);
    let away = abs(at.x);
    let depth = 1.0 / max(away, 0.028);
    let run = depth + params.travel * 0.62 + params.travel * params.travel * 0.006;
    let height = at.y * depth * 0.29 + side * 0.17 + run * 0.041 * side;

    let place = vec2<f32>(height, run * 0.63 + side * 1.97);
    let covered = vec2<f32>(pixel * depth * 0.42, pixel * depth * depth * 0.74);
    let aperture = vec2<f32>(0.0032, 0.0032 * 0.31);
    let seen = (artwork(place - aperture, covered) + artwork(place, covered)
        + artwork(place + aperture, covered)) / 3.0;

    let broad = noise(vec2<f32>(height * 1.37, run * 0.19 + side * 7.3));
    let band = noise(vec2<f32>(floor(height * 4.3) * 0.31, run * 0.067));
    let cluster = exp(-abs(height + 0.08) * 13.0) * smoothstep(0.31, 0.67, broad);
    var gel = mix(LEFT[0], LEFT[1], smoothstep(0.12, 0.72, band));
    if (side > 0.0) { gel = mix(RIGHT[0], RIGHT[1], smoothstep(0.28, 0.86, band)); }
    gel = mix(gel, CYAN, cluster * select(0.23, 0.88, side > 0.0));

    let gain = 0.32 + 0.81 * pow(1.0 / (away + 0.038), 0.49);
    let drift = 0.20 + 0.80 * smoothstep(0.31, 0.67, noise(vec2<f32>(height * 0.61 + side * 7.1, run * 0.071)));
    var light = gel * seen * (0.52 + 1.05 * broad) * gain * 4.7 * drift;

    // The pale column where the walls are furthest off, and the glow round it.
    let grain = 0.43 + 0.57 * noise(vec2<f32>(at.y * 3.1, run * 0.18 + side));
    let column = 0.051 + 0.013 * sin(at.y * 1.3 + side) + 0.009 * (grain - 0.6);
    light += vec3<f32>(0.91, 0.85, 1.0) * bell((away - column) / (0.012 + 0.023 * grain)) * grain * 2.8;
    light += gel * exp(-abs(away - 0.062) / 0.11) * grain * 0.36;

    // A thread of light along the middle of each wall, and a seam beside the column.
    let thread = select(vec3<f32>(0.25, 0.63, 0.92), vec3<f32>(1.0, 0.36, 0.14), side > 0.0);
    light += thread * line(at.y + 0.027 * sin(run * 0.11 + side), 0.004, pixel) * 0.70 * (0.3 + broad);
    light += vec3<f32>(0.39, 0.11, 0.42) * line(away - 0.035, 0.003, pixel) * 0.27;

    let fade = (1.0 - smoothstep(23.0, 42.0, depth)) * smoothstep(0.33, 0.65, depth);
    return light * fade * (1.0 - 0.67 * exp(-abs(at.y) * 52.0)) * smoothstep(0.015, 0.027, away);
}

// Two jambs of light that part as the camera arrives, under a lintel, with darkness between them.
fn doorway(at: vec2<f32>, pixel: f32) -> vec3<f32> {
    let arrival = smoothstep(ARRIVAL.x, ARRIVAL.z, params.travel);
    let opening = mix(0.21, 0.57, arrival);
    var light = vec3<f32>(0.0);
    for (var side = -1.0; side < 2.0; side += 2.0) {
        let away = at.x - side * opening;
        let scumble = noise(vec2<f32>(at.y * 3.1 + side * 4.7, params.travel * 0.061));
        let width = 0.010 + 0.015 * scumble;
        let skirt = exp(-abs(away) / select(0.15, 0.105, side > 0.0));
        let veil = bell((away - side * 0.082) / (0.20 + 0.11 * scumble));
        let art = artwork(vec2<f32>(at.y * 0.89 + away * 1.4, params.travel * 0.34 + side * 3.1),
                          vec2<f32>(pixel * 2.4, pixel * 0.8));
        let gel = select(vec3<f32>(0.77, 0.047, 0.35), vec3<f32>(0.10, 0.38, 0.71), side > 0.0);
        light += gel * (veil * (0.10 + art * 2.2) + skirt * (0.27 + scumble * 0.24));
        light += vec3<f32>(1.0, 0.88, 0.91) * exp(-abs(away) / width) * (2.4 + scumble * 3.2);
        light += vec3<f32>(0.68, 0.25, 0.53) * exp(-abs(away) / (width * 3.7)) * 0.60;
    }
    let lintel = bell((at.y + 0.88) / (0.069 + arrival * 0.027)) * exp(-pow(abs(at.x) / (opening + 0.06), 4.0));
    light += vec3<f32>(0.49, 0.13, 0.54) * lintel * (0.20 + 0.42 * noise(at * 8.3));
    return light * (1.0 - 0.97 * (1.0 - smoothstep(opening - 0.14, opening - 0.015, abs(at.x))));
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let travel = params.travel;
    let pixel = 2.0 / frame.resolution.y;
    let sway = vec2<f32>(0.017 * sin(travel * 0.19), 0.014 * sin(travel * 0.27));
    let at = (uv - 0.5) * frame.resolution * pixel - sway;

    let arrived = smoothstep(ARRIVAL.x, ARRIVAL.y, travel);
    let roll = smoothstep(ROLL.x, ROLL.y, travel) * (1.0 - arrived) * 1.57079633;
    let rolled = vec2<f32>(cos(roll) * at.x - sin(roll) * at.y, sin(roll) * at.x + cos(roll) * at.y);

    var light = walls(rolled, pixel);
    let hollow = exp(-pow(abs(at.x) / (0.31 + 0.21 * arrived), 4.0) - pow(abs(at.y) / 1.25, 4.0));
    light *= 1.0 - hollow * arrived * 0.98;
    light = mix(light, light * 0.18 + doorway(at, pixel), arrived);
    light *= 1.0 - 0.68 * exp(-abs(rolled.y) * 87.0) * (1.0 - arrived);

    // The more light has fallen on the film the less any more of it adds, and the corners are a little darker.
    let density = 1.0 - exp(-max(light, vec3<f32>(0.0)) * 1.13);
    return vec4<f32>(density * (1.0 - 0.16 * smoothstep(0.82, 2.05, length(at))), 1.0);
}
"""

# What of a picture is bright enough to spread.
BRIGHT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let colour = sample(input0, uv).rgb;
    return vec4<f32>(colour * smoothstep(0.65, 0.83, max(max(colour.r, colour.g), colour.b)), 1.0);
}
"""

# input0 is the picture, input1 its bright part spread a little and input2 the same spread far.
PRINT = """
fn chance(cell: vec2<f32>) -> f32 {
    var mixed = fract(cell.xyx * vec3<f32>(0.1031, 0.1030, 0.0973));
    mixed += dot(mixed, mixed.yxz + 33.33);
    return fract((mixed.x + mixed.y) * mixed.z);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let halo = sample(input1, uv).rgb * 0.19 + sample(input2, uv).rgb * 0.16;
    let light = halo + sample(input0, uv).rgb * (1.0 - halo);

    let luminance = dot(light, vec3<f32>(0.2126, 0.7152, 0.0722));
    let amount = 0.008 * smoothstep(0.006, 0.16, luminance) + 0.009 * sqrt(luminance);
    let cell = floor(uv * frame.resolution / frame.pixel_ratio);
    let grain = chance(cell + params.exposure * vec2<f32>(17.0, 43.0)) - 0.5;
    let flicker = 1.0 + 0.003 * sin(params.exposure * 1.753);
    return vec4<f32>(clamp(light * flicker + grain * amount, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""

STYLESHEET = [
    rule(":root", background="#000000", color="#e7e9de", font_family="Helvetica Neue", font_weight=300,
         text_align="center"),
    rule(".film, .card, .line", position="absolute"),
    rule(".film, .card", inset=0),
    rule(".line", left=0, width=WIDTH),
]


def film(time):
    """The picture on its print: softened a little by the lens, lit past its brightest parts, and grained."""
    start, length = TRAVEL
    picture = shader(PASSAGE, travel=motion.clamp(time - start, 0, length)).blurred(0.65)
    bright = shader(BRIGHT, picture)
    return shader(PRINT, picture, bright.blurred(2.2), bright.blurred(15.4),
                  exposure=motion.step_index(time, frequency=24))


def shown(time, cue):
    """How much of something shows, from 0 to 1, by the four moments of its cue."""
    comes, there, goes, gone = cue
    return motion.smoothstep(comes, there, time) * (1 - motion.smoothstep(goes, gone, time))


def line(words, top, size, tracking):
    return text(words, classes="line", top=top, font_size=size, letter_spacing=tracking)


@sketch(size=(WIDTH, HEIGHT), capture_at=8, duration=DURATION,
        tags=("Studies/Film", "Materials/Optics", "Motion/Sequence"))
class StargateSlitScan:
    def draw(self):
        time = self.context.clock.time % DURATION
        return box(
            image(film(time), classes="film", opacity=shown(time, FILM)),
            box(line("P A S S A G E", 368, 74, 8), line("A CAMERA MOVEMENT WRITTEN IN LIGHT", 477, 15, 3.8),
                classes="card", opacity=shown(time, OPENING)),
            box(line("P A S S A G E", 398, 33, 6), line("AN OPTICAL STUDY", 456, 12, 3.2),
                classes="card", opacity=shown(time, CLOSING)),
            stylesheet=STYLESHEET)
