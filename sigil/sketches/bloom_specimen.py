"""One optical bloom with its coupled controls stated together.

The same subject stands under each starting configuration, over the whole
parameter set it is lit by: fine luminous type, broad emissive
surfaces, and one row where the near and the broad halo each stand alone
because the other's strength is zero. A setting that differs from the case
at its left is red. One specimen is seen large at the top, with how far its
two halos reach measured under it.

The bloom is a composition, bloom() below: the bright part of a surface is
extracted, swollen, spread by two Gaussians, and screened back over the
surface it came from. A tree lays the sheet out; every subject is drawn on
a graphics of its own, where the tree put its well, so its light is its own.

EDIT THESE FIRST
  FINE_TYPE — the starting configurations for fine luminous type.
  BROAD_SURFACE — the starting configurations for a broad emissive surface.
  HALO_BASE — the configuration whose two halos are shown apart.
"""

from math import exp

from sigil import Graphics, Path, kit, sketch
from sigil.compositor import Node, shader, stack
from sigil.elements import Tree, grid, rule, text

SIZE = (1280, 1962)
INK, RED, GREY = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.cool
LUMINOUS_INK = "#9fe6ff"
LAMP = "#ffb35c"
LAMP_LETTERING = "#2a1606"
FINE_WORDS = "0417 9328"
FINE_SIZE = 22
FINE_TRACKING = 2

# A setting stands under the left edge of the well it lights, and every one has a row.
STYLESHEET = [rule(".cell", padding=(2, 0), line_height=1.3), rule(".cell.measured", padding=(2, 0), text_align="start")]

# Each configuration is the whole parameter set, stated in bloom()'s own
# keywords, so a value read from a caption can be typed back here.
FINE_TYPE = {
    "Tight": dict(
        sigma=0.9, strength=0.4, spread=3.6, tail=0.2,
        threshold=0.2, knee=0.12, softness=0.2,
        whitening=0.1, dilation=0.1, deepening=0.7, maximum_opacity=0.65,
    ),
    "Even": dict(
        sigma=1.6, strength=0.6, spread=4.0, tail=0.35,
        threshold=0.25, knee=0.2, softness=0.0,
        whitening=0.25, dilation=0.4, deepening=0.4, maximum_opacity=0.65,
    ),
    "Wide": dict(
        sigma=2.4, strength=0.45, spread=6.0, tail=0.6,
        threshold=0.3, knee=0.3, softness=0.0,
        whitening=0.15, dilation=0.8, deepening=0.9, maximum_opacity=0.65,
    ),
}
BROAD_SURFACE = {
    "Soft": dict(
        sigma=5.0, strength=0.5, spread=4.0, tail=0.5,
        threshold=0.35, knee=0.3, softness=0.0,
        whitening=0.15, dilation=0.0, deepening=0.3, maximum_opacity=0.65,
    ),
    "Deep": dict(
        sigma=7.0, strength=0.7, spread=4.5, tail=0.9,
        threshold=0.3, knee=0.4, softness=0.0,
        whitening=0.3, dilation=3.0, deepening=0.7, maximum_opacity=0.5,
    ),
}
HALO_BASE = dict(
    sigma=1.8, strength=1.0, spread=7.0, tail=1.0,
    threshold=0.25, knee=0.25, softness=0.0,
    whitening=0.2, dilation=0.4, deepening=0.5, maximum_opacity=0.65,
)
# The same light on figures five times as large, so every distance is five times as long.
NEAR = HALO_BASE["sigma"]
LARGE = {**HALO_BASE, "sigma": 5 * NEAR, "dilation": 5 * HALO_BASE["dilation"]}
HALOS = {
    "Both halos": HALO_BASE,
    "Near halo alone": {**HALO_BASE, "tail": 0.0},
    "Broad halo alone": {**HALO_BASE, "strength": 0.0},
}

# What of input0 gives off light: its straight colour where the brightest
# channel passes the threshold, carrying that brightness as its coverage.
# The gate reads the straight colour, so a pixel half covered by white is
# white and the edge of a source is kept.
BRIGHT_PASS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let colour = sample(input0, uv);
    let straight = colour.rgb / max(colour.a, 0.0001);
    let peak = max(max(straight.r, straight.g), straight.b);
    let coverage = smoothstep(params.threshold, params.top, peak) * colour.a;
    return vec4<f32>(straight * coverage, coverage);
}
"""

# A blurred layer made a body again: four times its coverage, its colour kept.
SWELL = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let colour = sample(input0, uv);
    let grown = min(colour.a * 4.0, 1.0);
    return vec4<f32>(colour.rgb / max(colour.a, 0.0001) * grown, grown);
}
"""

# input0 is the subject, input1 its light under the near Gaussian and
# input2 under the broad one. `window` is a box in units, x, y, width
# and height, outside which nothing is lit.
EMIT = """
// Faint light loses its weaker channels first: the colour, normalised to
// its peak, is raised to 1 + deepening * (1 - coverage), so a dense halo
// keeps its colour and a thin one sinks toward its strongest channel.
fn deepened(colour: vec4<f32>) -> vec4<f32> {
    let peak = max(max(colour.r, colour.g), colour.b);
    if (colour.a <= 0.0 || peak <= 0.0) {
        return vec4<f32>(0.0, 0.0, 0.0, colour.a);
    }
    let exponent = 1.0 + params.deepening * (1.0 - clamp(colour.a, 0.0, 1.0));
    return vec4<f32>(pow(colour.rgb / peak, vec3<f32>(exponent)) * peak, colour.a);
}

// Whether a pixel lies inside the window.
fn inside(uv: vec2<f32>) -> f32 {
    let at = uv * params.size - params.window.xy;
    return f32(all(at >= vec2<f32>(0.0)) && all(at < params.window.zw));
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    // The core: the subject, moved toward white at its own peak where it is lit.
    let subject = sample(input0, uv);
    let straight = subject.rgb / max(subject.a, 0.0001);
    let peak = max(max(straight.r, straight.g), straight.b);
    let lit = smoothstep(params.threshold, params.top, peak);
    let core = vec4<f32>(mix(straight, vec3<f32>(peak), params.whitening * lit) * subject.a, subject.a);

    // The halo: the two lights added, then held to the most a halo may cover.
    var halo = min(deepened(sample(input1, uv)) * params.strength + deepened(sample(input2, uv)) * params.tail,
                   vec4<f32>(1.0));
    halo *= min(1.0, params.ceiling / max(halo.a, 0.0001));

    // The halo screened over the core.
    return (halo + core * (vec4<f32>(1.0) - halo)) * inside(uv);
}
"""


def bloom(subject: Graphics, window: tuple[float, float, float, float], *, sigma: float, strength: float,
          spread: float, tail: float, threshold: float, knee: float, softness: float, whitening: float,
          dilation: float, deepening: float, maximum_opacity: float) -> Node:
    """A surface with the light of its bright part laid back over it, inside a window.

    `threshold` and `knee` say what is bright. `dilation` grows that light
    by about so many units before it is spread. `sigma` is the near
    Gaussian and `spread` multiplies it for the broad one; `strength` and
    `tail` weight the two, and `deepening` sinks a thin halo toward its
    strongest channel. `maximum_opacity` is the most the halo covers.
    `softness` blurs the surface itself and `whitening` moves its lit part
    toward white.
    """
    gate = dict(threshold=threshold, top=max(min(threshold + knee, 1.0), threshold + 0.001))
    light = shader(BRIGHT_PASS, subject, **gate)
    if dilation > 0:
        light = shader(SWELL, light.blurred(dilation * 1.5))
    core = stack(subject).blurred(softness) if softness > 0 else subject
    return shader(EMIT, core, light.blurred(sigma), light.blurred(sigma * max(1.0, spread)), **gate,
                  whitening=min(whitening, 1.0), deepening=deepening, strength=strength, tail=tail,
                  ceiling=maximum_opacity, size=SIZE, window=window)


def fine_type(graphics: Graphics, x: float, y: float, width: float, height: float, *, size=FINE_SIZE) -> None:
    """Fine luminous type: a line of small monospaced figures in a cool light ink."""
    graphics.no_stroke()
    graphics.fill(LUMINOUS_INK)
    graphics.text_style(kit.MONO, size, letter_spacing=FINE_TRACKING)
    graphics.text_align("center", "middle")
    graphics.text(FINE_WORDS, x + width / 2 + FINE_TRACKING / 2, y + height / 2)


def large_type(graphics: Graphics, *window: float) -> None:
    fine_type(graphics, *window, size=5 * FINE_SIZE)


def broad_surface(graphics: Graphics, x: float, y: float, width: float, height: float) -> None:
    """A broad emissive surface: a lit lozenge with dark lettering."""
    graphics.no_stroke()
    graphics.fill(LAMP)
    graphics.rect(x + width / 2 - 66, y + height / 2 - 22, 132, 44, 22)
    graphics.fill(LAMP_LETTERING)
    graphics.text_style(kit.SANS, 20, letter_spacing=6)
    graphics.text_align("center", "middle")
    graphics.text("OPEN", x + width / 2 + 3, y + height / 2)


def chart(curves: list, across: float, ticks: tuple, label: str, words: str, *, dark: bool = False):
    """Curves over a distance from 0 to ``across``, each a function of it from 0 to 1 and its colour."""
    look = kit.DARK if dark else kit.PALETTE

    def draw(pen: Graphics) -> None:
        wide, high = pen.width, pen.height - 18
        pen.no_fill()
        for curve, color in curves:
            pen.stroke(color)
            pen.stroke_width(2)
            path = Path()
            path.move_to(0, high * (1 - curve(0)))
            for step in range(1, 81):
                path.line_to(wide * step / 80, high * (1 - curve(across * step / 80)))
            pen.path(path)
        pen.stroke(look.figure)
        pen.stroke_width(1)
        pen.line(0, high, wide, high)
        pen.text_style(kit.SANS, 10)
        for tick in ticks:
            pen.line(wide * tick / across, high, wide * tick / across, high + 4)
        pen.no_stroke()
        pen.fill(look.ash)
        for tick in ticks:
            pen.text_align("left" if tick == 0 else "right" if tick == across else "center", "top")
            pen.text(f"{tick:g}", wide * tick / across, high + 6)

    return kit.figure(kit.well(draw, dark=dark, height=302, padding=(16, 16, 10)), label=label, caption=words, grid_column=5, grid_row="1 / 3")


def falloff(sigma: float):
    return lambda away: exp(-away * away / (2 * sigma * sigma))


def gate(threshold: float, knee: float, **others: float):
    def passed(bright: float) -> float:
        share = min(max((bright - threshold) / knee, 0.0), 1.0)
        return share * share * (3 - 2 * share)
    return passed


# Each part: its heading, what it shows, what draws its subject, its cases, each a name, a
# configuration and what to see in it, and a chart where it has room for one.
PARTS = [
    ("Fine luminous type", "A stroke is two units wide, and the light of so little is weak. The closer its halo keeps, the "
     "more of each figure stays open.", fine_type, [
         ("Reference", None, "The ink before any light is taken from it."),
         ("Tight", FINE_TYPE["Tight"], "A close halo; every counter stays open."),
         ("Even", FINE_TYPE["Even"], "A lit core, a halo one stroke wide."),
         ("Wide", FINE_TYPE["Wide"], "A long tail toward the strongest channel."),
     ], None),
    ("Broad emissive surfaces", "A lozenge lit all over gives far more light than a line of figures. Its cover is capped, or "
     "the halo would close over the dark letters.", broad_surface, [
         ("Reference", None, "The surface before any light is taken."),
         ("Soft", BROAD_SURFACE["Soft"], "A soft spill; the letters stay readable."),
         ("Deep", BROAD_SURFACE["Deep"], "A dilated body of light, a deep, long tail."),
     ], lambda: chart([(gate(**BROAD_SURFACE["Soft"]), GREY), (gate(**BROAD_SURFACE["Deep"]), INK)], 1, (0, 0.3, 0.7, 1), "What is bright",
                      "What share of a brightness is taken for light: soft in grey, deep in black.")),
    ("The two halos apart", "Each is shown with the other's strength at zero: strength weights the near one, and tail the "
     "broad one, whose sigma is spread times as wide.", fine_type, [
         ("Both halos", HALOS["Both halos"], "The near halo inside the broad one."),
         ("Near halo alone", HALOS["Near halo alone"], "The near Gaussian, hugging each stroke."),
         ("Broad halo alone", HALOS["Broad halo alone"], "The broad Gaussian, sigma times spread."),
     ], lambda: chart([(falloff(NEAR), kit.DARK.figure), (falloff(NEAR * HALO_BASE["spread"]), kit.DARK.warm)], 40, (0, 10, 20, 30, 40),
                      "How far each reaches", "The weight of each by the units from the light, as large as the figures at the top: near in white, "
                      "broad in red.", dark=True)),
]

# The parameter set, its coupled words side by side.
GROUPS = [("threshold", "knee"), ("sigma", "strength"), ("spread", "tail"), ("whitening", "dilation", "softness"),
          ("deepening", "maximum_opacity")]


def setting(name: str, configuration: dict | None, before: dict | None):
    """One number of a case, in the accent where it is not that of the case ``before`` it."""
    if configuration is None:
        return "—"
    changed = before is not None and configuration[name] != before[name]
    return text(f"{configuration[name]:.2f}", color=RED if changed else INK, font_weight=700 if changed else 400)


def part(heading: str, prose: str, subject, cases: list, drawn):
    """Cases side by side over one table of their settings, on five columns the table shares."""
    given = [configuration for _, configuration, _ in cases]
    return kit.section(heading, grid(
        kit.figure(kit.legend([(color, color) for color in ((LAMP, LAMP_LETTERING) if subject is broad_surface else (LUMINOUS_INK,))]),
                   label="What is lit"),
        (kit.figure(kit.well(key=f"{heading} {name}", dark=True, height=132), label=name, caption=said) for name, _, said in cases),
        drawn and drawn(),
        kit.table([(text(name, classes="code"), *(setting(name, now, before) for now, before in zip(given, [None, *given])))
                   for group in GROUPS for name in group], grid_column=f"1 / {len(cases) + 2}", column_gap=20,
                  grid_template_columns=f"200px repeat({len(cases)}, 1fr)"),
        grid_template_columns="200px repeat(4, 1fr)", gap=(8, 20)), note=prose)


def reach(pen: Graphics, foot: float):
    """How far one standard deviation of each halo goes, in the units of the well it is drawn on."""
    pen.stroke_width(1)
    pen.text_style(kit.SANS, 11)
    pen.text_align("left", "middle")
    near, broad = LARGE["sigma"], LARGE["sigma"] * LARGE["spread"]
    for units, words, color, y in ((near, "near", kit.DARK.ash, foot - 34), (broad, "broad", kit.DARK.warm, foot - 16)):
        pen.stroke(color)
        pen.line(16, y, 16 + units, y)
        for end in (16, 16 + units):
            pen.line(end, y - 4, end, y + 4)
        pen.no_stroke()
        pen.fill(color)
        pen.text(f"{units:g}, the {words} halo", 16 + broad + 10, y)


def sheet():
    broad = LARGE["sigma"] * LARGE["spread"]
    return kit.stage(
        kit.columns(
            kit.section("Light laid back over what gave it", kit.well(key="large", dark=True, height=292),
                        note="The bright part, spread twice and screened over.",
                        code="bloom(subject, window, **LARGE)"),
            kit.section("The broad halo", kit.numeral(f"{broad:.0f}", caption=f"units, its standard deviation: sigma "
                                                      f"{LARGE['sigma']:g} times spread {LARGE['spread']:g}"),
                        kit.listing(*(", ".join(f"{name}={LARGE[name]:g}" for name in group) + "," for group in GROUPS),
                                    marked=("sigma", "spread")), gap=20),
            spans=(8, 4)),
        [part(*each) for each in PARTS],
        title="Bloom specimen",
        subtitle="One optical bloom: extraction, two halos and the core, stated together. In red below, what differs from the case at its left.",
        footer="Every cell is bloom() over the surface its subject is drawn on",
    )


@sketch(size=SIZE, capture_at=0.0)
class BloomSpecimen:
    def setup(self) -> None:
        self.sheet = Tree(*SIZE, stylesheet=[kit.STYLESHEET, *STYLESHEET])
        self.sheet.render(sheet())
        # Every subject on a frame-sized graphics of its own, where the sheet put its well.
        self.cells = [self.lit("large", large_type, LARGE)] + [
            self.lit(f"{heading} {name}", subject, configuration)
            for heading, _, subject, cases, _ in PARTS for name, configuration, _ in cases]

        self.measure = Graphics(*SIZE)
        x, y, width, height = self.sheet.bounds("large")
        self.measure.translate(x, y + height - 50)
        reach(self.measure, 50)

    def lit(self, name: str, subject, configuration: dict | None):
        window = self.sheet.bounds(name)
        drawn = Graphics(*SIZE)
        subject(drawn, *window)
        return drawn if configuration is None else bloom(drawn, window, **configuration)

    def draw(self):
        return stack(self.sheet, self.cells, self.measure)
