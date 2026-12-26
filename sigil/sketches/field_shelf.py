"""Four fields, each shown as it comes and beside that with its numbers turned.

A field is a program that is asked about one point at a time and answers with a
colour, so nothing of it is drawn ahead and every number in it may move. The
halftone is asked how large the dot is here, and the ripple where in its picture
to look; noise and grain differ in whether their three channels agree. That is
measured: the fields are drawn once off the sheet, and the plots and figures
under them are of those pixels. Then each is put to the other's work, to push a
grid about and to light a coloured paper.

In every loop the second field of a pair starts as the first one is and has its
numbers turned, and turned back. One dot and one point of a grid are followed in
red all the while, with what the program works out for them.

EDIT THESE FIRST
  SPACING, RADII  the halftone's lattice, and its smallest and largest dot, in units.
  FREQUENCY       how many features of the noise and of the grain there are to a unit.
  SEED            the seed of every generated field.
  LOOP            how many seconds the numbers take to be turned and turned back.
"""

from colorsys import rgb_to_hsv
from math import cos, pi, sin, tau

import numpy as np

import sigil
from sigil import Graphics, fills, filters, io, kit, sketch, use_time
from sigil.compositor import layer, shader, solid, stack
from sigil.elements import box, canvas, column, image, row, rule
from sigil.motion import smoothstep
from sigil.signals import Readable, computed

SPACING, RADII = 9, (0.5, 4)
FREQUENCY, OCTAVES, SEED = 0.035, 4, 4
LOOP = 14.0
ZOOM = 8                                # how much larger one dot is shown
WIDE, SMALL = (360, 270), (265, 199)    # the size of a well where three stand in a row, and where four do
PUSH = 40                               # how far the noise pushes a grid from its darkest to its lightest, in units
MESH = 20                               # from line to line of the ruled grid
INK, ASH, RED = kit.PALETTE.figure, kit.PALETTE.ash, kit.PALETTE.warm
PAPER = kit.PALETTE.background
KRAFT, HUE = "#c99f6b", 33              # a brown paper, and where on the colour circle it is


# The two fields that are programs of this sketch.

HALFTONE = """
fn turned(p: vec2<f32>, way: f32) -> vec2<f32> {
    let c = cos(params.angle);
    let s = sin(params.angle) * way;
    return vec2<f32>(p.x * c - p.y * s, p.x * s + p.y * c);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let p = turned(uv * size - size / 2.0, 1.0) + size / 2.0;
    let line = floor(p.y / params.spacing);
    // Every other line stands half a step along.
    let shift = fract(line / 2.0);
    let column = floor(p.x / params.spacing + shift) - shift;
    let dot = (vec2<f32>(column, line) + 0.5) * params.spacing;
    let here = turned(dot - size / 2.0, -1.0) + size / 2.0;
    let swell = saturate((here.y / size.y - params.ramp.x)
        / (params.ramp.y - params.ramp.x));
    let radius = mix(params.radii.x, params.radii.y, swell);
    let edge = (radius - distance(p, dot)) * frame.pixel_ratio;
    return params.ink * saturate(edge + 0.5);
}
"""

RIPPLE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let p = uv * size;
    let way = vec2<f32>(sin(params.angle), cos(params.angle));
    let along = dot(p, vec2<f32>(way.y, -way.x));
    let q = p + way * params.amplitude
        * sin(6.2831853 * along / params.wavelength + params.phase);
    let again = q - params.every * floor(q / params.every);
    return sample(input0, (again + params.every) / size);
}
"""


def halftone(angle: float = 0, ramp: tuple[float, float] = (0, 1)):
    """Dots on a staggered lattice, whose radius swells down the page between two shares of its height."""
    return shader(HALFTONE, spacing=SPACING, radii=RADII, ink=INK, angle=angle * pi / 180, ramp=ramp)


def ripple(picture, amplitude: float, wavelength: float, angle: float = 0, phase: float = 0):
    """A picture that repeats, read from a place a sine away: down the page, or at 90 degrees across it."""
    return shader(RIPPLE, picture, amplitude=amplitude, wavelength=wavelength, angle=angle * pi / 180, phase=phase,
                  every=MESH)


# The two that the library has.

def noise(kind: str = "fractalNoise", octaves: int = OCTAVES):
    """Three channels that owe each other nothing. The fourth, how opaque it is, is set to whole."""
    field = fills.turbulence(type=kind, base_frequency=FREQUENCY, num_octaves=octaves, seed=SEED)
    return filters.color_matrix(field, [1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1])


def grain(frequency: float = FREQUENCY, contrast: float = 1, stretch: float = 1, octaves: int = OCTAVES):
    """One channel, from black to white, drawn out along the page by ``stretch``."""
    reach = 0.5 / contrast
    return fills.turbulence(("black", 0.5 - reach), ("white", 0.5 + reach), type="fractalNoise", num_octaves=octaves,
                            base_frequency=(frequency / stretch, frequency * stretch), seed=SEED)


def ruled(width: float, height: float) -> Graphics:
    """What is rippled and pushed: a grid, whose lines tell where each point of it went."""
    pen = Graphics(width, height)
    pen.stroke(INK)
    pen.stroke_width(1.4)
    pen.lines([(x, 0, x, height) for x in range(0, int(width) + 1, MESH)])
    pen.lines([(0, y, width, y) for y in range(0, int(height) + 1, MESH)])
    return pen


def pushed(field):
    return filters.displacement_map(ruled(*SMALL), field, scale=PUSH)


def lit(field):
    """A coloured paper seen by the light of a field."""
    bright = filters.color_matrix(field, [1, 0, 0, 0, 0.35, 0, 1, 0, 0, 0.35, 0, 0, 1, 0, 0.35, 0, 0, 0, 1, 0])
    return stack(solid(KRAFT), layer(bright, blend_mode="multiply"))


def measured(**fields) -> dict[str, np.ndarray]:
    """The red, green and blue of every pixel of each field, from 0 to 1, as it is drawn."""
    width, height = SMALL

    @sketch(size=(width, height * len(fields)), pixel_ratio=1)
    def off_the_sheet():
        return column(*(box(width=width, height=height, background=field) for field in fields.values()))

    pixels = io.to_array(sigil.render(off_the_sheet, 0, to="device"))[..., :3] / 255
    return dict(zip(fields, np.split(pixels, len(fields))))


# What moves.

def dial(time: float) -> float:
    """How far a number is turned from where it comes to where it is shown, from 0 to 1."""
    at = time % LOOP
    return float(smoothstep(1.5, 4, at) - smoothstep(LOOP - 2.5, LOOP, at))


def between(start: float, end: float, share: float) -> float:
    return start + (end - start) * share


def depth(time: float) -> float:
    """How far down the ramp the dot spoken of is, there and back in a loop."""
    return 0.5 + 0.46 * sin(tau * (time / LOOP - 0.53))


# The halftone, worked out.

def dot_at(share: float) -> tuple[float, float, float]:
    """The dot of the first lattice nearest that far down the middle of the well: its place, and its radius."""
    line = min(int(share * WIDE[1] / SPACING), WIDE[1] // SPACING - 1)
    y = (line + 0.5) * SPACING
    return WIDE[0] / 2 + (0 if line % 2 else SPACING / 2), y, between(*RADII, y / WIDE[1])


def ramp_beside(ramp, time: Readable[float]):
    """How large a dot is at each height, along the edge of its field."""
    def draw(pen: Graphics):
        start, end = ramp()
        left, across = 6, (pen.width - 12) / RADII[1]
        places = [(left, 0), (left + RADII[0] * across, 0), (left + RADII[0] * across, start * pen.height),
                  (left + RADII[1] * across, end * pen.height), (left + RADII[1] * across, pen.height), (left, pen.height)]
        pen.no_stroke()
        pen.fill(kit.PALETTE.cell)
        pen.polygon(places)
        pen.stroke(INK)
        pen.stroke_width(1.2)
        pen.lines([(*here, *there) for here, there in zip(places[1:4], places[2:5])])
        y = dot_at(depth(time()))[1]
        reached = between(*RADII, min(max((y / pen.height - start) / (end - start), 0), 1))
        pen.stroke(RED)
        pen.stroke_width(2)
        pen.line(left, y, left + reached * across, y)
    return canvas(draw, position="absolute", top=0, right=0, width=52, height=WIDE[1], background=PAPER)


def looked_at(time: Readable[float]):
    """On the field itself: the dot spoken of, and the window that is shown larger."""
    def draw(pen: Graphics):
        x, y, radius = dot_at(depth(time()))
        pen.no_stroke()
        pen.fill(RED)
        pen.circle(x, y, radius + 0.4)
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(1)
        wide, high = WIDE[0] / ZOOM, WIDE[1] / ZOOM
        pen.rect(WIDE[0] / 2 + 2 - wide / 2, window(time()) - high / 2, wide, high)
    return canvas(draw, position="absolute", inset=0)


def window(time: float) -> float:
    """How far down the middle of what is shown larger is."""
    half = WIDE[1] / ZOOM / 2
    return min(max(depth(time) * WIDE[1], half), WIDE[1] - half)


def one_dot(time: Readable[float]):
    """The lattice eight times as large, round the dot spoken of: each square, its middle, and the dot about that."""
    def draw(pen: Graphics):
        x, y, radius = dot_at(depth(time()))
        down = window(time())
        pen.translate(pen.width / 2, pen.height / 2)
        pen.scale(ZOOM)
        pen.translate(-WIDE[0] / 2 - 2, -down)
        first = int(down / SPACING) - 3
        for line in range(max(first, 0), min(first + 7, WIDE[1] // SPACING)):
            shift = 0 if line % 2 else SPACING / 2
            for step in range(-4, 4):
                middle = WIDE[0] / 2 + shift + step * SPACING, (line + 0.5) * SPACING
                spoken = middle == (x, y)
                pen.no_fill()
                pen.stroke(PAPER)
                pen.stroke_width(1.4 / ZOOM)
                pen.rect(middle[0] - SPACING / 2, middle[1] - SPACING / 2, SPACING, SPACING)
                pen.no_stroke()
                pen.fill(RED if spoken else INK)
                pen.circle(*middle, between(*RADII, middle[1] / WIDE[1]))
                pen.fill(PAPER)
                pen.circle(*middle, 0.14)
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(1.6 / ZOOM)
        pen.rect(x - SPACING / 2, y - SPACING / 2, SPACING, SPACING)
        pen.stroke(PAPER)
        pen.line(x, y, x + radius, y)
    return kit.well(draw, height=WIDE[1], padding=0)


# The ripple, worked out.

def followed(turn, upright: bool):
    """One line of the grid where the picture has it, dashed, and where the ripple shows it, in red."""
    def draw(pen: Graphics):
        amplitude, wavelength, angle, phase = turn()
        way = sin(angle * pi / 180), cos(angle * pi / 180)
        shown = []
        for step in range(0, WIDE[1 if upright else 0] + 13, 3):
            x, y = (180, step) if upright else (step, 140)
            offset = amplitude * sin(tau * (x * way[1] - y * way[0]) / wavelength + phase)
            shown.append((x - way[0] * offset, y - way[1] * offset))
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(2.4)
        pen.polygon(shown, closed=False)
        pen.stroke_width(1)
        pen.stroke_dasharray([3, 3])
        pen.line(*((180, 0, 180, WIDE[1]) if upright else (0, 140, WIDE[0], 140)))
    return canvas(draw, position="absolute", inset=0)


def one_look(phase: Readable[float]):
    """A line of the grid over three times as large: each point drawn, and the place that it is read from."""
    zoom, amplitude, wavelength = 3.4, 7, 96

    def draw(pen: Graphics):
        def offset(x):
            return amplitude * sin(tau * x / wavelength + phase())

        pen.translate(0, pen.height / 2)
        pen.scale(zoom)
        across, half = pen.width / zoom, pen.height / 2 / zoom
        pen.stroke(PAPER)
        pen.stroke_width(2 / zoom)
        pen.lines([(0, y, across, y) for y in (-MESH, 0, MESH)] + [(x, -half, x, half) for x in range(13, 110, MESH)])
        pen.no_fill()
        pen.stroke(ASH)
        pen.stroke_width(0.8 / zoom)
        pen.stroke_dasharray([1, 1])
        pen.lines([(0, y, across, y) for y in (-amplitude, amplitude)])
        pen.stroke_dasharray(None)
        pen.stroke(INK)
        pen.stroke_width(3.4 / zoom)
        for y in (-MESH, 0, MESH):
            pen.polygon([(x, y - offset(x)) for x in np.linspace(0, across, 80).tolist()], closed=False)
        for x in range(5, int(across), 8):
            spoken = x == 53
            drawn, push = -offset(x), offset(x)
            pen.stroke(RED if spoken else ASH)
            pen.stroke_width((2.4 if spoken else 1) / zoom)
            if abs(push) > 0.8:
                head = (1.3 if push > 0 else -1.3) * (1 if spoken else 0.7)
                pen.lines([(x, drawn, x, 0), (x, 0, x - abs(head) * 0.7, -head), (x, 0, x + abs(head) * 0.7, -head)])
            pen.no_stroke()
            pen.fill(RED if spoken else ASH)
            pen.circle(x, drawn, 1.2 if spoken else 0.7)
            pen.no_fill()
    return kit.well(draw, height=WIDE[1], padding=0)


# What is measured of the noise and the grain.

def alike(pixels: np.ndarray) -> float:
    """How far red and green rise and fall together: 0 not at all, 1 always."""
    return float(np.corrcoef(pixels[..., 0].ravel(), pixels[..., 1].ravel())[0, 1])


def channels(pixels: np.ndarray):
    """The three channels of a field, each by itself."""
    return row(*(image(io.image(np.rint(pixels[..., at] * 255).astype("uint8")), width=83, height=62)
                 for at in range(3)), gap=8)


def agreement(pixels: np.ndarray, accent: bool = False):
    """Red across against green up, a dot for every thirty-fifth pixel, and how far the two agree over all of them."""
    chosen = pixels[::5, ::7].reshape(-1, 3)[:, :2]

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(INK + "80")
        for red, green in chosen.tolist():
            pen.circle(red * pen.width, (1 - green) * pen.height, 0.8)
        pen.text_style(font_family=kit.SANS, font_size=9.5)
        pen.fill(ASH)
        pen.text("green", 5, 13)
        pen.text("red", pen.width - 20, pen.height - 5)

    number = kit.numeral(f"{alike(pixels):.2f}", minor=True, font_size=52, color=RED if accent else INK,
                         caption="correlation, red to green")
    return row(kit.well(draw, width=124, height=124, padding=0, flex_shrink=0), number, gap=17, align_items="flex-end")


def hues(pixels: np.ndarray) -> float:
    """Between how many degrees of the colour circle nine tenths of the pixels lie."""
    found = np.array([rgb_to_hsv(*pixel)[0] * 360 for pixel in pixels[::6, ::6].reshape(-1, 3)])
    away = (found - HUE + 180) % 360 - 180
    return float(np.subtract(*np.percentile(away, (95, 5))))


def colors_of(pixels: np.ndarray):
    """Forty-four of the colours that are there, from the darkest to the lightest."""
    chosen = pixels[9::27, 6::29].reshape(-1, 3)
    chosen = chosen[np.argsort(chosen.sum(axis=1))]
    chosen = chosen[np.linspace(0, len(chosen) - 1, 44).astype(int)]
    return kit.strip(["#" + "".join(f"{round(part * 255):02x}" for part in color) for color in chosen], height=22)


def reach_of(pixels: np.ndarray) -> tuple[float, float]:
    """How far a push by a field goes along the one diagonal, and how far across that, in units."""
    red, green = (pixels[..., at].ravel() - 0.5 for at in (0, 1))
    return tuple(float(np.std(part)) * PUSH / 2 ** 0.5 for part in (red + green, red - green))


def looks(pixels: np.ndarray):
    """From points of a pushed grid to the places they show, by the red and the green that push them."""
    height, width = pixels.shape[:2]
    down, across = np.mgrid[10:height:20, 12:width:20]
    push = (pixels[down, across, :2] - 0.5) * PUSH
    ends = np.stack([across, down, across + push[..., 0], down + push[..., 1]], axis=-1).reshape(-1, 4)

    def draw(pen: Graphics):
        pen.stroke(RED)
        pen.stroke_width(1.8)
        pen.lines(ends)
        pen.no_stroke()
        pen.fill(RED)
        for x, y in ends[:, :2].tolist():
            pen.circle(x, y, 1.9)
    return canvas(draw, position="absolute", inset=0)


def section_through(pixels: np.ndarray):
    """The field along its middle line, as a height."""
    level = pixels[pixels.shape[0] // 2, :, 0]

    def draw(pen: Graphics):
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(1.2)
        pen.polygon(np.stack([np.linspace(0, pen.width, len(level)), pen.height * (1 - level)], axis=1), closed=False)
    return canvas(draw, height=84)


# The sheet.

SHEET = [kit.STYLESHEET, rule(".field", padding=0, position="relative", overflow="hidden"), rule(".content", gap=26)]


def shown(field, size, *over):
    """A field over the whole of a well, and what is marked on it."""
    return kit.well(box(position="absolute", inset=0, background=field), *over, classes="field", height=size[1])


@sketch(size=(1200, 2230), pixel_ratio=2, capture_at=8.6)
def field_shelf():
    time = use_time()
    turned = computed(lambda: dial(time()))
    phase = computed(lambda: tau * time() / 7)

    # The halftone.
    angle = computed(lambda: 30 * turned())
    ramp = computed(lambda: (0.25 * turned(), 1 - 0.25 * turned()))
    radius = computed(lambda: dot_at(depth(time()))[2])
    swell = computed(lambda: dot_at(depth(time()))[1] / WIDE[1])
    halftones = kit.comparison(
        kit.figure(shown(halftone(), WIDE, looked_at(time), ramp_beside(lambda: (0, 1), time)), label="Radius ramp",
                   code=f"spacing={SPACING}, radii={RADII}", caption="The dot radius grows down the page."),
        kit.figure(shown(computed(lambda: halftone(angle(), ramp())), WIDE, ramp_beside(ramp, time)), label="Rotated lattice",
                   code=computed(lambda: f"angle={angle():.0f}, ramp=({ramp()[0]:.2f}, {ramp()[1]:.2f})"),
                   caption="Turn the lattice; keep the ramp vertical and narrow its range."),
        kit.figure(one_dot(time), label="One dot, eight times as large",
                   code=computed(lambda: f"{RADII[0]} + ({RADII[1]} - {RADII[0]}) * {swell():.3f} = {radius():.2f}"),
                   caption=computed(lambda: f"It inks {pi * radius() ** 2 / SPACING ** 2:.0%} of its square, "
                                            "the grey that is seen from afar.")))

    # The ripple.
    grid = ruled(*WIDE)
    first = computed(lambda: (7, 96, 0, phase()))
    second = computed(lambda: (between(7, 9, turned()), between(96, 70, turned()), 90 * turned(), phase()))
    offset = computed(lambda: 7 * sin(tau * 53 / 96 + phase()))
    ripples = kit.comparison(
        kit.figure(shown(computed(lambda: ripple(grid, *first())), WIDE, followed(first, upright=False)),
                   label="Vertical displacement", code="amplitude=7, wavelength=96",
                   caption="A sine in x displaces the grid vertically."),
        kit.figure(shown(computed(lambda: ripple(grid, *second())), WIDE, followed(second, upright=True)),
                   label="Horizontal displacement",
                   code=computed(lambda: "amplitude={:.0f}, wavelength={:.0f}, angle={:.0f}".format(*second()[:3])),
                   caption="At 90 degrees, a sine in y displaces it horizontally."),
        kit.figure(one_look(phase), label="Where a point looks",
                   code=computed(lambda: f"7 * sin(tau * x / 96 + phase) = {offset():+.1f}"),
                   caption="A point is not moved. It shows what the picture has at the tip of its arrow."))

    # Noise and grain. What pushes a grid is their first octave alone, which leaves its lines whole.
    fibre = dict(frequency=0.02, contrast=1.6, stretch=7)
    into_fibre = computed(lambda: {name: start * (end / start) ** turned() for name, start, end in
                                   (("frequency", FREQUENCY, 0.02), ("contrast", 1, 1.6), ("stretch", 1, 7))})
    found = measured(noise=noise(), folded=noise("turbulence"), grain=grain(), fibre=grain(**fibre),
                     noise_push=noise(octaves=1), grain_push=grain(octaves=1), noise_lit=lit(noise()), grain_lit=lit(grain()),
                     **{f"octaves_{count}": grain(octaves=count) for count in range(1, OCTAVES + 1)})

    def specimen(name, field, label, code, caption, accent=False):
        return column(kit.figure(shown(field, SMALL), label=label, code=code, caption=caption), channels(found[name]),
                      agreement(found[name], accent), gap=14)

    apart = kit.comparison(
        specimen("noise", noise(), "Noise", 'turbulence(type="fractalNoise")',
                 "Independent colour channels suit displacement.", accent=True),
        specimen("folded", noise("turbulence"), "Noise, folded", 'turbulence(type="turbulence")',
                 "Absolute values fold the field into veins."),
        specimen("grain", grain(), "Grain", 'turbulence("black", "white")',
                 "A single luminance channel suits surface grain."),
        specimen("fibre", computed(lambda: grain(**into_fibre())), "Fibre",
                 computed(lambda: "stretch={stretch:.1f}, contrast={contrast:.1f}".format(**into_fibre())),
                 "Stretch the field into long fibres."))

    def push(name, field, label, caption):
        return kit.figure(shown(pushed(field), SMALL, looks(found[name])), label=label,
                          code="displacement_map(grid, field)", caption=caption.format(*reach_of(found[name])))

    def light(name, field, label, caption):
        return column(kit.figure(shown(lit(field), SMALL), label=label, code='layer(field, blend_mode="multiply")',
                                 caption=caption.format(hues(found[name]))), colors_of(found[name]), gap=10)

    swapped = kit.comparison(
        push("noise_push", noise(octaves=1), "Pushed by noise",
             "Every point its own way: {:.1f} units along one diagonal and {:.1f} along the other."),
        push("grain_push", grain(octaves=1), "Pushed by grain",
             "As far across as down, so all along one line: {:.1f} units, and {:.1f} beside it."),
        light("noise_lit", noise(), "Lit by noise", "The paper changes its hue, over {:.0f}° of the circle."),
        light("grain_lit", grain(), "Lit by grain", "One hue, within {:.0f}°, lighter and darker."))

    octaves = kit.comparison(
        kit.figure(shown(grain(octaves=count), (170, 128)), code=f"num_octaves={count}",
                   caption=f"{'Features' if count == 1 else 'and'} of {1 / FREQUENCY / 2 ** (count - 1):.1f} units")
        for count in range(1, OCTAVES + 1))
    lines = kit.comparison(section_through(found[f"octaves_{count}"]) for count in range(1, OCTAVES + 1))
    return kit.stage(
        kit.section("Halftone", halftones, index=1, note="How large is the dot here?"),
        kit.section("Ripple", ripples, index=2, note="Which coordinate moves?"),
        kit.section("Noise is not grain", apart, index=3,
                    note="Do the channels agree? Under each, its red, its green and its blue.",
                    code=f"base_frequency={FREQUENCY}, num_octaves={OCTAVES}, seed={SEED}"),
        kit.section("Each at the other's work", swapped, index=4,
                    note="What is each good for? Noise pushes, and grain is light. "
                         "Red runs from a point to the place it shows."),
        kit.columns(
            kit.section("How a noise is summed", octaves, lines,
                        note="Each octave is twice as fine and half as strong. Under each, its middle line."),
            kit.section("The halftone, whole", kit.listing(
                *HALFTONE.strip().splitlines(), marked=("spacing", "angle", "ramp", "radii"), font_size=9.5,
                accent=INK)),
            spans=(8, 4)),
        title="Four fields, four questions",
        subtitle="Each is asked about one point at a time. It stands beside itself with its numbers turned.",
        footer="Halftone, noise and grain generate colour, and ripple samples a picture at displaced coordinates. "
               "All are evaluated per pixel; their parameters remain available as uniforms.",
        stylesheet=SHEET,
    )
