"""Two lines of type burning in from nothing, one letter by letter and one word by word, then burning off again.

Each letter of the upper line has a clock of its own, a beat behind the
letter before it, and so has each word of the lower. One program burns a
whole line: it reads the letters, and beside them a picture of the
schedule, in which the box of every letter or word is filled with how far
through its burn it is. A pixel shows once its unit has passed a threshold
of its own, made of noise, and glows while it is passing. The bars under
the letters are filled from the same schedule.

Round the two lines stands what drives them: the schedule of each as a
chart of the whole loop, how many units are alight, the numbers the second
picture holds, one letter held at six moments of its burn, and what each
part of the threshold does alone.

EDIT THESE FIRST
  EACH, LASTS — seconds between one unit and the next, and one unit's own burn. With an EACH of 0 a line burns at once.
  SWEEP, SPECKLE, BLOTCH — what a pixel waits for: its place across the unit, fine noise and coarse. They add up to 1.
  FINE, COARSE — how large a cell of each noise is, in units.
  INK, EMBER — the letters once they have burned in, and the edge of the burn.
"""

from math import exp

from sigil import Gradient, Graphics, glyphs, kit, motion, sketch
from sigil.compositor import shader
from sigil.elements import box, canvas, image, rule, text
from sigil.text import layout

EACH, LASTS = 0.26, 1.0
SWEEP, SPECKLE, BLOTCH = 0.28, 0.30, 0.42
FINE, COARSE = 3, 16.7
INK, EMBER, WHITE_HOT = (0.96, 0.91, 0.82), (1, 0.47, 0.13), (1.0, 0.92, 0.72)
SETTLES = 0.055  # how far past its threshold a pixel has settled
GLOWS, WHITENS = (1.25, 9.0), (0.55, 30.0)  # how strong each light of the edge is, and how fast it falls off round the threshold
COOLS = 0.35  # how much of the ember is gone where the pixel has settled

LOOP = 9.6
LETTERS_AT, WORDS_AT = 0.35, 1.4  # when each line begins to burn in
OFF_AT, OFF_LASTS = 7.3, 1.6  # when both run backward, last unit first, and for how long

NAME, REMARK = "EMBER DECODE", "ONE PASS PER WORD PHASE"
LOOK = kit.PALETTE
WEIGHTS = (SWEEP, SPECKLE, BLOTCH)
LETTER = dict(font_size=117, letter_spacing=7.5)
HELD_AT = (0.1, 0.25, 0.4, 0.6, 0.8, 1.0)  # how far through its burn the one letter is held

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
    let speckle = chance(floor(at / params.cells.x) + seed, vec2(12.9898, 78.233), 43758.5453);
    let blotch = chance(floor(at / params.cells.y) + seed, vec2(39.3468, 11.135), 24634.6345);
    // Below 0 the pixel has not caught, at 0 it is burning, and above it has settled.
    let past = through - dot(params.weights, vec3(unit.b, speckle, blotch));
    let begun = smoothstep(0.0, 0.03, through);
    let settled = smoothstep(0.0, params.settles, past);
    let ember = params.glows.x * exp(-params.glows.y * abs(past)) * begun * (1.0 - params.cools * settled);
    let white_hot = exp(-params.whitens.y * abs(past)) * begun;
    let light = params.ink * settled + params.ember * ember + params.white_hot * params.whitens.x * white_hot;
    let shown = sample(input0, uv).a * clamp(settled + ember + white_hot, 0.0, 1.0);
    return vec4(min(light, vec3(1.0)), 1.0) * shown;
}
"""

# One of the numbers the schedule holds, as a grey.
CHANNEL = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = sample(input0, uv);
    return vec4(vec3(dot(unit.rgb, params.channel)), 1.0) * unit.a;
}
"""

STYLESHEET = [
    kit.STYLESHEET,
    rule(".burn", padding=(22, 20, 16), align_items="flex-start"),
    rule(".share", position="absolute", font_size=11, line_height=1, font_variant_numeric="tabular-nums"),
]


class Burning:
    """A line of type whose letters, or whose words, burn in one after another from a moment of the loop on."""

    def __init__(self, words, by, begins=0.0, **style):
        line = layout(words, font_family="Helvetica Neue, Arial, Inter", font_weight=700, line_height=1.192, **style)
        self.units = glyphs.split(line, by)
        self.names = [line.text[unit.glyphs[0].character:unit.glyphs[-1].character + 1] for unit in self.units]
        self.begins, self.lasts = begins, motion.stagger(len(self.units) - 1, EACH) + LASTS
        self.letters, self.schedule = Graphics(line.width, line.height), Graphics(line.width, line.height)
        self.letters.text(line, 0, line.baseline)
        self.schedule.no_stroke()
        self.size = dict(width=line.width, height=line.height)

    def beats(self, time):
        """How far through its burn each unit is, from 0 to 1."""
        progress = (motion.tween(time, 0, 1, self.lasts, self.begins, "linear")
                    * motion.tween(time, 1, 0, OFF_LASTS, OFF_AT, "linear"))
        return [motion.beat(progress, unit.index, unit.count, each=EACH, duration=LASTS) for unit in self.units]

    def corners(self, index):
        """When a unit begins to burn in and has burned in, and when it begins to burn off and is gone."""
        begins = motion.stagger(index, EACH)
        back = OFF_LASTS / self.lasts
        return (self.begins + begins, self.begins + begins + LASTS,
                OFF_AT + (self.lasts - begins - LASTS) * back, OFF_AT + (self.lasts - begins) * back)

    def going(self, time):
        """What the line is doing at a moment of the loop, in a sentence."""
        if time < self.begins + self.lasts:
            return f"One begins every {EACH:g} s and burns for {LASTS:g} s." if EACH else f"All burn at once, for {LASTS:g} s."
        if time < OFF_AT:
            return f"All have burned in, and stand until {OFF_AT:g} s."
        if time < OFF_AT + OFF_LASTS:
            return f"They burn off again, {'the last first, ' if EACH else ''}all in {OFF_LASTS:g} s."
        return f"All have burned off, until the loop of {LOOP:g} s begins again."

    def burned(self, beats, weights=WEIGHTS):
        """The line as far as it has burned."""
        self.schedule.clear()
        for unit, through in zip(self.units, beats):
            x, y, width, height = unit.bounds
            seed = motion.random(unit.index)
            self.schedule.fill(Gradient.linear(x, 0, x + width, 0, [((through, seed, 0), 0), ((through, seed, 1), 1)]))
            self.schedule.rect(x, y, width, height)
        return image(shader(BURN, self.letters, self.schedule, ink=INK, ember=EMBER, white_hot=WHITE_HOT, weights=weights,
                            cells=(FINE, COARSE), settles=SETTLES, glows=GLOWS, whitens=WHITENS, cools=COOLS), **self.size)


def percent(through):
    return round(100 * through)


def alight(through):
    return 0 < percent(through) < 100


def bar(unit, through):
    """How far through its burn a letter is, under the letter and as wide."""
    x, _, width, height = unit.bounds
    return (kit.meter(through, bar=EMBER, position="absolute", left=x, top=height + 2, width=width),
            text(f"{percent(through)}%", classes="share", left=x, top=height + 14,
                 color=kit.DARK.foreground if alight(through) else kit.DARK.ash))


def held(through, weights=WEIGHTS):
    """The first letter of the line, stopped so far through its burn."""
    return kit.well(Burning(NAME[0], "characters", **LETTER).burned([through], weights), dark=True, height=132)


def chart(line, time, room=22, names=66, spans=()):
    """How far through its burn each unit is over the whole loop: a row for each, as high as it is through.

    ``spans`` are lengths of time to measure off under it, each its name, when it starts and how long it is.
    """
    beats = line.beats(time)

    def draw(pen):
        scale, foot = (pen.width - names - 1) / LOOP, 18 + room * len(line.units)

        def at(seconds):
            return names + seconds * scale

        def said(words, x, y, color=LOOK.ash, align="left", size=10.5, weight=400):
            pen.no_stroke()
            pen.fill(color)
            pen.text_style(kit.SANS, size, font_weight=weight)
            pen.text_align(align)
            pen.text(words, x, y)

        for second in range(int(LOOP) + 1):
            said(f"{second}" if second else "0 s", at(second), 9, align="center" if second else "left")
            pen.stroke(LOOK.rule)
            pen.line(at(second), 14, at(second), foot)
        for index, (name, through) in enumerate(zip(line.names, beats)):
            top, bottom = 22 + room * index, 18 + room * (index + 1)
            color = LOOK.warm if alight(through) else LOOK.figure
            corners = line.corners(index)
            outline = [(at(corner), y) for corner, y in zip(corners, (bottom, top, top, bottom))]
            now = (at(time), bottom - through * (bottom - top))
            said(name, 0, top + 13, color, size=12, weight=700)
            said(f"{corners[0]:.2f} s", *((names - 10, top + 13, LOOK.ash, "right") if room < 30 else (0, top + 27)))
            pen.fill(LOOK.cell)
            pen.polygon(outline)
            pen.fill(LOOK.figure)
            pen.polygon([*(corner for corner in outline if corner[0] < now[0]), now, (now[0], bottom)])
            if alight(through):
                # The slope it is on: the one it burns in on until it has burned in, and after that the one it burns off on.
                slope = outline[:1] if time < corners[1] else [(outline[2][0], bottom), outline[2]]
                pen.fill(color)
                pen.polygon([*slope, now, (now[0], bottom)])
            pen.stroke(LOOK.rule)
            pen.line(0, bottom, pen.width, bottom)
        pen.no_stroke()
        pen.fill(LOOK.warm)
        pen.rect(at(time) - 1, 14, 2, foot - 14)
        for name, start, lasts in (span for span in spans if span[2]):
            said(f"{name} {lasts:g} s", at(start) - 6, foot + 15, align="right")
            pen.stroke(LOOK.figure)
            pen.line(at(start), foot + 11, at(start + lasts), foot + 11)
            for end in (start, start + lasts):
                pen.line(at(end), foot + 7, at(end), foot + 15)

    return canvas(draw, height=19 + room * len(line.units) + (16 if spans else 0))


def light(pen):
    """What a pixel gives off, by how far its unit is past the pixel's threshold."""
    wide, high = pen.width, pen.height - 20

    def settled(past):
        return motion.smoothstep(0, SETTLES, past)

    def falling(past, strength, fall):
        return strength * exp(-fall * abs(past))

    curves = (("settled", INK, settled, 2, None, 0.32, 1.06),
              ("ember", EMBER, lambda past: falling(past, *GLOWS) * (1 - COOLS * settled(past)), 2, None, -0.22, 0.32),
              ("white hot", WHITE_HOT, lambda past: falling(past, *WHITENS), 1, (3, 2), 0.135, WHITENS[0] - 0.13))
    pen.text_style(kit.SANS, 10.5)
    for name, color, curve, thick, dashes, x, y in curves:
        pen.no_fill()
        pen.stroke(color)
        pen.stroke_width(thick)
        pen.stroke_dasharray(dashes)
        pen.polygon([(wide * step / 200, high * (1 - curve(step / 250 - 0.4) / 1.3)) for step in range(201)], closed=False)
        pen.no_stroke()
        pen.fill(color)
        pen.text_align("center")
        pen.text(name, wide * (x + 0.4) / 0.8, high * (1 - y / 1.3) - 4)
    pen.stroke_width(1)
    pen.stroke_dasharray(None)
    pen.stroke(kit.DARK.ash)
    # From the peak of the white to its name, over the curves between them.
    pen.line(wide * 0.51, high * (1 - WHITENS[0] / 1.3), wide * 0.585, high * (1 - WHITENS[0] / 1.3))
    pen.line(0, high, wide, high)
    for past, align in ((-0.4, "left"), (-0.2, "center"), (0, "center"), (0.2, "center"), (0.4, "right")):
        x = wide * (past + 0.4) / 0.8
        pen.stroke(kit.DARK.ash)
        pen.line(x, high, x, high + 4)
        pen.no_stroke()
        pen.fill(kit.DARK.ash)
        pen.text_align(align)
        pen.text(f"{past:+.1f}".replace("-", "\N{MINUS SIGN}") if past else "0", x, high + 16)


@sketch(size=(1200, 1512), capture_at=2.4, duration=LOOP)
class EmberDecode:
    def setup(self):
        self.name = Burning(NAME, "characters", LETTERS_AT, **LETTER)
        self.remark = Burning(REMARK, "words", WORDS_AT, font_size=40.5, letter_spacing=4.5)
        self.moments = [kit.figure(held(through), label=f"{through * LASTS:.2f} s") for through in HELD_AT]
        self.alone = [kit.figure(held(0.5, weights), label=name, code=code, caption=said) for name, weights, code, said in (
            ("Sweep", (1, 0, 0), "(1, 0, 0)", "Its place across the letter."),
            ("Speckle", (0, 1, 0), "(0, 1, 0)", f"Fine noise, in cells of {FINE:g} units."),
            ("Blotch", (0, 0, 1), "(0, 0, 1)", f"Coarse noise, in cells of {COARSE:.0f}."),
            ("All three", WEIGHTS, f"{WEIGHTS}", "A share of each, as above."))]

    def draw(self):
        time = self.context.clock.time % LOOP
        letters, words = self.name.beats(time), self.remark.beats(time)
        burned = self.remark.burned(words)
        width = self.remark.size["width"]
        counts = [(sum(map(alight, beats)), sum(percent(through) == 100 for through in beats), len(beats)) for beats in (letters, words)]
        return kit.stage(
            kit.section("Letter by letter", kit.well(
                box(self.name.burned(letters), *(bar(unit, through) for unit, through in zip(self.name.units, letters)),
                    position="relative", margin_bottom=26, **self.name.size), dark=True, classes="burn", padding=(0, 35, 26)),
                note="Each letter has its own clock. The bars read back the schedule that drives the burn.",
                code="shader(BURN, letters, schedule, …)"),
            kit.columns(
                kit.section("When each letter burns", chart(self.name, time, spans=(
                    ("EACH", LETTERS_AT + EACH, EACH), ("LASTS", LETTERS_AT + self.name.lasts - LASTS, LASTS), ("OFF_LASTS", OFF_AT, OFF_LASTS))),
                            note=f"In {'one after another' if EACH else 'all at once'}, and from {OFF_AT:g} s off again{', the last first' if EACH else ''}.",
                            code="motion.beat(progress, …)"),
                kit.section("Letters alight", kit.numeral(f"{counts[0][0]}", f"of {len(letters)}",
                                                          caption=self.name.going(time)),
                            kit.table([("Burned in", *(whole for _, whole, _ in counts)), ("Alight", *(some for some, _, _ in counts)),
                                       ("Dark", *(count - some - whole for some, whole, count in counts))],
                                      heads=("Now", "letters", "words"), marked=1), code=f"{time:.2f} s"),
                spans=(8, 4)),
            kit.columns(
                kit.section("Word by word", kit.well(burned, *(
                    kit.figure(image(shader(CHANNEL, self.remark.schedule, channel=channel), width=width, height=18, outline=f"1px solid {kit.DARK.rule}"),
                               caption=said)
                    for channel, said in (((1, 0, 0), "unit.r, how far through its burn a word is"),
                                          ((0, 1, 0), "unit.g, a number of its own, so that no two burn alike"),
                                          ((0, 0, 1), "unit.b, how far across the word a pixel is"))),
                    dark=True, classes="burn"), note="The program stays the same; its schedule changes. Under the words, the numbers it holds."),
                kit.section("When each word burns", chart(self.remark, time, room=44)),
                spans=(8, 4)),
            kit.section("One letter through its burn", kit.comparison(self.moments),
                        note="The first letter, held at six moments of its burn."),
            kit.columns(
                kit.section("What a pixel waits for", kit.comparison(self.alone), code="weights=(SWEEP, SPECKLE, BLOTCH)",
                            note="Half way through, by one threshold alone and by all."),
                kit.section("What it gives off", kit.figure(kit.well(light, dark=True, height=132, padding=(12, 14)),
                            label="By how far it is past its threshold",
                            caption="How far through its burn the letter is, less the pixel's threshold."),
                            code="past = through - dot(…)"),
                spans=(8, 4)),
            title="Text as a sampler",
            subtitle="One program reads two pictures: the letters, and a schedule that says how far through its burn each of them is.",
            stylesheet=STYLESHEET,
        )
