"""Two lines of type burning in from nothing, one letter by letter and one word by word, then burning off again.

Each letter of the upper line has a clock of its own, a beat behind the
letter before it, and so has each word of the lower. One program burns a
whole line: it reads the letters, and beside them a picture of the
schedule, in which the box of every letter or word is filled with how far
through its burn it is. A pixel shows once its unit has passed a threshold
of its own, made of noise, and glows while it is passing. The bars under
the letters are filled from the same schedule.

EDIT THESE FIRST
  EACH, LASTS — seconds between one unit and the next, and one unit's own burn. With an EACH of 0 a line burns at once.
  SWEEP, SPECKLE, BLOTCH — what a pixel waits for: its place across the unit, fine noise and coarse. They add up to 1.
  INK, EMBER — the letters once they have burned in, and the edge of the burn.
"""

from sigil import Gradient, Graphics, glyphs, kit, motion, sketch
from sigil.compositor import shader
from sigil.elements import box, image, rule, text
from sigil.text import layout

EACH, LASTS = 0.26, 1.0
SWEEP, SPECKLE, BLOTCH = 0.28, 0.30, 0.42
INK, EMBER, FAINT = (0.96, 0.91, 0.82), (1, 0.47, 0.13), (0.66, 0.60, 0.55)

LOOP = 9.6
LETTERS_AT, WORDS_AT = 0.35, 1.4  # when each line begins to burn in
OFF_AT, OFF_LASTS = 7.3, 1.6  # when both run backward, last unit first, and for how long

BURN = """
fn chance(cell: vec2<f32>, across: vec2<f32>, spread: f32) -> f32 {
    return fract(sin(dot(cell, across)) * spread);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    // The schedule: how far through its burn the unit here is, a number of its own, and how far across it this is.
    let unit = sample(input1, uv);
    let through = unit.r;
    let seed = 1.0 + 255.0 * unit.g;
    let at = uv * frame.resolution / frame.pixel_ratio;
    let speckle = chance(floor(at * 0.5) + seed, vec2(12.9898, 78.233), 43758.5453);
    let blotch = chance(floor(at * 0.09) + seed, vec2(39.3468, 11.135), 24634.6345);
    // Below 0 the pixel has not caught, at 0 it is burning, and above it has settled.
    let past = through - dot(params.weights, vec3(unit.b, speckle, blotch));
    let begun = smoothstep(0.0, 0.03, through);
    let settled = smoothstep(0.0, 0.055, past);
    let ember = 1.25 * exp(-9.0 * abs(past)) * begun * (1.0 - 0.35 * settled);
    let white_hot = exp(-30.0 * abs(past)) * begun;
    let light = params.ink * settled + params.ember * ember + vec3(1.0, 0.92, 0.72) * 0.55 * white_hot;
    let shown = sample(input0, uv).a * clamp(settled + ember + white_hot, 0.0, 1.0);
    return vec4(min(light, vec3(1.0)), 1.0) * shown;
}
"""

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="SF Pro Text, Helvetica Neue, Inter", font_size=11),
    rule(".title", letter_spacing=-0.4, line_height=1.2),
    rule(".header", gap=8),
    rule(".header.ruled", margin_bottom=12),
    rule(".footer.ruled", padding_top=12, line_height="13px"),
    rule(".content", gap=20),
    rule(".track", height=3, background=FAINT),
]


class Burning:
    """A line of type whose letters, or whose words, burn in one after another from a moment of the loop on."""

    def __init__(self, words, by, begins, **style):
        line = layout(words, font_family="Helvetica Neue, Arial, Inter", font_weight=700, line_height=1.192, **style)
        self.units = glyphs.split(line, by)
        self.begins, self.lasts = begins, motion.stagger(len(self.units) - 1, EACH) + LASTS
        self.letters, self.schedule = Graphics(line.width, line.height), Graphics(line.width, line.height)
        self.letters.text(line, 0, line.baseline)
        self.schedule.no_stroke()

    def beats(self, time):
        """Each unit, with how far through its burn it is, from 0 to 1."""
        progress = (motion.tween(time, 0, 1, self.lasts, self.begins, "linear")
                    * motion.tween(time, 1, 0, OFF_LASTS, OFF_AT, "linear"))
        return [(unit, motion.beat(progress, unit.index, unit.count, each=EACH, duration=LASTS))
                for unit in self.units]

    def show(self, time, *over):
        """The line as far as it has burned, under whatever stands over it."""
        self.schedule.clear()
        for unit, through in self.beats(time):
            x, y, width, height = unit.bounds
            seed = motion.random(unit.index)
            self.schedule.fill(Gradient.linear(x, 0, x + width, 0, [((through, seed, 0), 0), ((through, seed, 1), 1)]))
            self.schedule.rect(x, y, width, height)
        burned = shader(BURN, self.letters, self.schedule, ink=INK, ember=EMBER, weights=(SWEEP, SPECKLE, BLOTCH))
        size = dict(width=self.letters.width, height=self.letters.height)
        return box(image(burned, **size), *over, position="relative", **size)


def bar(unit, through):
    """How far through its burn a letter is, under the letter and as wide."""
    x, _, width, height = unit.bounds
    return kit.meter(through, bar=EMBER, position="absolute", left=x, top=height + 6, width=width)


@sketch(size=(1000, 500), capture_at=2.4, duration=LOOP)
class EmberDecode:
    def setup(self):
        self.name = Burning("EMBER DECODE", "characters", LETTERS_AT, font_size=78, letter_spacing=5)
        self.remark = Burning("ONE PASS PER WORD PHASE", "words", WORDS_AT, font_size=27, letter_spacing=3)

    def draw(self):
        time = self.context.clock.time % LOOP
        return kit.stage(
            self.name.show(time, *(bar(unit, through) for unit, through in self.name.beats(time))),
            text("Each letter has its own clock. The bars read back the same schedule that drives the burn."),
            box(height=6),
            self.remark.show(time),
            text("Each word is a unit here. The shader stays the same; its schedule changes."),
            title="Text as a sampler",
            subtitle="One material pass · a separate clock for each letter or word",
            footer="The bars read back the schedule that drives the burn.",
            ruled=True, stylesheet=STYLESHEET,
        )
