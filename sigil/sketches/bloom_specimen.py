"""One optical bloom with its coupled controls stated together.

The same subject stands under each starting configuration, each cell
captioned with the whole parameter set: fine luminous type, broad emissive
surfaces, and one row where the near and the broad halo each stand alone
because the other's strength is zero.

The bloom is a composition, bloom() below: the bright part of a surface is
extracted, swollen, spread by two Gaussians, and screened back over the
surface it came from. A page lays the sheet out; every subject is drawn on
a surface of its own, where the page put its well, so its light is its own.

EDIT THESE FIRST
  FINE_TYPE — the starting configurations for fine luminous type.
  BROAD_SURFACE — the starting configurations for a broad emissive surface.
  HALO_BASE — the configuration whose two halos are shown apart.
"""

from sigil import Pen, kit, sketch
from sigil.compose import Element, Page, column, div, pre, text
from sigil.compositor import Node, shader, solid, source, stack

SIZE = (1280, 1110)
MEASURE = 1180
FIGURE = (264, 132)
CORNERS = 6
WELL_GROUND = "#05070a"
LUMINOUS_INK = "#9fe6ff"
LAMP = "#ffb35c"
LAMP_LETTERING = "#2a1606"
FINE_WORDS = "0417 9328 5562"
FINE_SIZE = 22
FINE_TRACKING = 2
STYLESHEET = kit.stylesheet(spacious=False) + f"""
.sheet > .content {{ margin-top: 18px; }}
.control {{ margin: 0; font-family: {kit.MONO}; font-size: 10.5px; line-height: 1.32; color: {kit.PALETTE.ash}; }}
"""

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
# input2 under the broad one. `window` is a rounded box in units, x, y,
# width and height, outside which nothing is lit.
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

// How much of a pixel lies inside the window.
fn inside(uv: vec2<f32>) -> f32 {
    let half = params.window.zw * 0.5;
    let away = abs(uv * params.size - params.window.xy - half) - half + vec2<f32>(params.corners);
    let outside = length(max(away, vec2<f32>(0.0))) + min(max(away.x, away.y), 0.0) - params.corners;
    return clamp(0.5 - outside * frame.resolution.x / params.size.x, 0.0, 1.0);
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


def bloom(subject: Node, window: tuple[float, float, float, float], *, sigma: float, strength: float,
          spread: float, tail: float, threshold: float, knee: float, softness: float, whitening: float,
          dilation: float, deepening: float, maximum_opacity: float) -> Node:
    """A surface with the light of its bright part laid back over it, inside a rounded window.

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
    core = subject.blurred(softness) if softness > 0 else subject
    return shader(EMIT, core, light.blurred(sigma), light.blurred(sigma * max(1.0, spread)), **gate,
                  whitening=min(whitening, 1.0), deepening=deepening, strength=strength, tail=tail,
                  ceiling=maximum_opacity, size=SIZE, window=window, corners=CORNERS)


def fine_type(pen: Pen, x: float, y: float, width: float, height: float) -> None:
    """Fine luminous type: a line of small monospaced figures in a cool light ink."""
    pen.no_stroke()
    pen.fill(LUMINOUS_INK)
    pen.text_font(kit.MONO, FINE_SIZE)
    pen.text_style(letter_spacing=FINE_TRACKING)
    pen.text_align("center", "center")
    pen.text(FINE_WORDS, x + width / 2 + FINE_TRACKING / 2, y + height / 2)


def broad_surface(pen: Pen, x: float, y: float, width: float, height: float) -> None:
    """A broad emissive surface: a lit lozenge with dark lettering."""
    pen.no_stroke()
    pen.fill(LAMP)
    pen.rect(x + width / 2 - 66, y + height / 2 - 22, 132, 44, 22)
    pen.fill(LAMP_LETTERING)
    pen.text_font(kit.SANS, 20)
    pen.text_style(letter_spacing=6)
    pen.text_align("center", "center")
    pen.text("OPEN", x + width / 2 + 3, y + height / 2)


def cases(configurations: dict, notes: tuple[str, ...], reference: str | None = None) -> list[tuple]:
    """One case a configuration: its title, the configuration and what to see in it."""
    first = [("Reference", None, reference)] if reference else []
    return first + [(name, values, note) for (name, values), note in zip(configurations.items(), notes)]


# Each part: its key, its heading, what draws its subject, and its cases.
PARTS = (
    ("fine", "01 / FINE LUMINOUS TYPE", fine_type, cases(FINE_TYPE, (
        "A close halo that keeps every counter open.",
        "A lit core and a halo one stroke wide.",
        "A long tail that sinks toward the ink's strongest channel.",
    ), "The ink before any light is extracted from it.")),
    ("broad", "02 / BROAD EMISSIVE SURFACES", broad_surface, cases(BROAD_SURFACE, (
        "A soft spill; the cover cap keeps the lettering readable.",
        "A dilated body of light with a deep, long tail.",
    ), "The surface before any light is extracted from it.")),
    ("halo", "03 / THE TWO HALOS, EACH WITH THE OTHER'S STRENGTH AT ZERO", fine_type, cases(HALOS, (
        "Both weights as stated: the near halo inside the broad one.",
        "Tail zero: the near Gaussian alone, hugging each stroke.",
        "Strength zero: the broad Gaussian alone, sigma times spread.",
    ))),
)


def parameters(configuration: dict | None) -> str:
    """The whole parameter set, one coupled group to a line."""
    if configuration is None:
        return "no bloom\nthe subject as it is drawn"
    values = configuration
    return "\n".join((
        f"extract  threshold {values['threshold']:.2f}  knee {values['knee']:.2f}",
        f"source   softness {values['softness']:.2f}",
        f"near     sigma {values['sigma']:.1f}  strength {values['strength']:.2f}",
        f"broad    spread {values['spread']:.1f}  tail {values['tail']:.2f}",
        f"core     whitening {values['whitening']:.2f}  dilation {values['dilation']:.1f}",
        f"halo     deepening {values['deepening']:.2f}",
        f"cover    maximum opacity {values['maximum_opacity']:.2f}",
    ))


def well(key: str, name: str) -> str:
    """The id of the well a case's subject stands in."""
    return f"{key}-{name.lower().replace(' ', '-')}"


def comparison(key: str, listed: list[tuple]) -> Element:
    """Cases side by side in equal columns, their titles, settings, figures and notes on shared rows."""
    width, height = FIGURE
    return div(
        ((text(name.upper(), class_="label"),
          pre(parameters(configuration), class_="control"),
          div(id=well(key, name), width=width, height=height, border_radius=CORNERS, background=WELL_GROUND,
              justify_self="center"),
          text(note, class_="caption"))
         for name, configuration, note in listed),
        display="grid", grid_auto_flow="column", grid_template_rows="repeat(4, auto)",
        grid_template_columns=f"repeat({len(listed)}, 1fr)", column_gap=24, row_gap=8, width=MEASURE,
    )


def sheet() -> Element:
    return kit.page(
        column((column(text(heading, class_="label", color=kit.PALETTE.figure), comparison(key, listed), gap=12)
                for key, heading, _, listed in PARTS), gap=26),
        title="Bloom specimen",
        subtitle="One optical bloom / extraction, two halos and the core, stated together",
        footer_text="Edit a configuration's numbers; every cell is bloom() over the surface its subject is drawn on.",
    )


@sketch(size=SIZE, background=kit.PALETTE.ground, capture_at=0.0)
class BloomSpecimen:
    def setup(self, ctx) -> None:
        self.sheet = Page(*SIZE, fonts=ctx.fonts, stylesheet=STYLESHEET)

    def update(self, ctx) -> None:
        ctx.surfaces["sheet"] = self.sheet.picture(sheet(), ctx.time)
        # Every subject on a surface of its own, where the sheet put its well.
        self.cells = []
        for key, _, subject, listed in PARTS:
            for name, configuration, _ in listed:
                window = self.sheet.bounds("#" + well(key, name))
                pen = ctx.pen()
                subject(pen, *window)
                ctx.surfaces[well(key, name)] = pen.finish()
                self.cells.append((well(key, name), window, configuration))

    def compose(self, ctx) -> Node:
        return stack(
            solid(kit.PALETTE.ground),
            source("sheet"),
            (source(name) if configuration is None else bloom(source(name), window, **configuration)
             for name, window, configuration in self.cells),
        )
