"""The weight wave of variable type, driven on grade: a crest of weight and light rolls along a word that stands still.

A heavier letter is a wider one on the axis `wght`, so a wave of it pushes
every letter along. `GRAD` draws a letter heavier on the skeleton it has: the
word here is set in every frame with each letter at the grade of its moment,
and none of them moves. Under each a bar reads the same swell, and behind
them a warm pool goes along with the crest. The two plates below measure both
axes: the word at either end of each, with a rule where the light run stops.

EDIT THESE FIRST
  EACH — seconds between one letter's swell and the next one's: the crest's speed along the word.
  SWELL, CREST — how long one letter's swell lasts, and when in it the letter is heaviest, both in seconds.
  LIGHT, HEAVY — the two ends of the grade, which the face takes from 400 to 1000.
  PERIOD — seconds a pass, the rest at the end of it included.
"""

from sigil import color, fills, motion, sketch, text as typeset
from sigil.elements import box, linear_gradient, radial_gradient, row, rule, span, text, var

WIDTH, HEIGHT, MARGIN = 1120, 620, 52
MEASURE = WIDTH - 2 * MARGIN

WORD = "HAMBURGEFONTSIV"    # the type designer's proofing string: most of the shapes a Latin face must get right
LIGHT, HEAVY = 400, 1000
EACH, SWELL, CREST, PERIOD = 0.085, 0.62, 0.236, 3.2
LAST_CREST = CREST + EACH * (len(WORD) - 1)

PAPER, INK, REFUSED, HONOURED = "#0c0c0e", "#f4f1ea", "#e2504b", "#63b8ff"
AT_REST, ON_CREST = (0.52, 0.56, 0.66), (1.0, 0.94, 0.82)    # the light on the ink: dim and cool, then full and warm
METER_DROP, METER_HEIGHT = 10, 34
POOL_WIDTH, POOL_HEIGHT = 460, 250

FACE = dict(font_family=".SF NS, SF Pro, system-ui", font_weight=700)
HERO = dict(letter_spacing=1, **FACE)
PROOF = dict(font_size=34, letter_spacing=0.6, **FACE)

SKYLIGHT, SKY_REACH = (0.36, 0.42, 0.58), 0.62 * WIDTH    # a soft light over the word, and how far out it is gone
GROUND = [
    radial_gradient(("#00000000", 0.4), "#0000008c"),
    radial_gradient((*SKYLIGHT, 0.13), ((*SKYLIGHT, 0.04), f"{SKY_REACH / 2}px"),
                    ((*SKYLIGHT, 0), f"{SKY_REACH}px"),
                    at="50% 36%", shape="circle"),
    fills.grain(PAPER, amount=0.0175),    # just enough that the dark does not band
]
WARM, POOL_REACH = "#ffc27a", POOL_WIDTH / 2
GLOW = radial_gradient(color.with_alpha(WARM, 0.16), (color.with_alpha(WARM, 0.05), f"{0.45 * POOL_REACH}px"),
                       (color.with_alpha(WARM, 0), f"{POOL_REACH}px"), shape="circle")
COLUMN = linear_gradient("#d6ecff", (HONOURED, 0.35), "#1c3f70")
HATCH = [fills.stripes((color.with_alpha(REFUSED, 0.55), 1), ("transparent", 4), angle="125deg"),
         color.with_alpha(REFUSED, 0.10)]

STYLESHEET = [
    rule(":root", background=GROUND, padding=(38, MARGIN), gap=20, color="#7e8492", font_size=11.5, letter_spacing=0.2,
         font_family=FACE["font_family"], font_weight=500),
    rule(".title", font_size=28, font_weight=600, letter_spacing=-0.3, color=INK),
    rule(".eyebrow", letter_spacing=2.4),
    rule(".caption", font_size=11, letter_spacing=0.6),
    rule(".label", font_size=11, letter_spacing=1.6, width=52),
    rule(".proof", color=INK, **PROOF),
    rule(".plate", padding=(16, 22), gap=12, flex_grow=1, flex_basis=0, border_radius=12,
         background=linear_gradient("#ffffff0e", ("#ffffff03", "190px"))),
    rule(".refused", variables=dict(verdict=REFUSED)),
    rule(".honoured", variables=dict(verdict=HONOURED)),
]

# A letter climbs to its crest quicker than it falls from it, so the wave leans the way it travels.
swell = motion.keyframes([(0, 0), (CREST, 1), (SWELL, 0)], "sine-in-out")


def at(axis: str, value: float) -> dict:
    return dict(font_variation_settings=f'"{axis}" {value:.1f}')


def measured(axis: str, light: float, heavy: float, **style) -> tuple[float, float]:
    """How wide the word is at the light end of an axis, and how much wider at the heavy one."""
    stop, end = (typeset.layout(WORD, **at(axis, value), **style).width for value in (light, heavy))
    return stop, end - stop


def in_words(distance: float) -> str:
    return "LESS THAN 1 PX" if abs(distance) < 0.5 else f"{distance:.0f} PX, TO THE WHOLE PIXEL"


def proof(axis: str, light: int, heavy: int, nature: str):
    """An axis on its plate: the word at both ends of it, what the heavy run sets past the light one, and the verdict.

    An axis is fit to be driven where the word is as wide at both its ends.
    """
    stop, past = measured(axis, light, heavy, **PROOF)
    if past < 1:
        verdict, says = "honoured", ("MOVES THE RUN BY {} · THE HEAVY RUN STOPS ON THE LIGHT ONE'S RULE, "
                                     "SO THE DRIVE IS HONOURED")
    else:
        verdict, says = "refused", ("WIDENS THE RUN BY {} · EVERY LETTER AFTER THE FIRST MOVES, "
                                    "SO THE DRIVE IS REFUSED")

    def run(value, mark):
        return row(text(value, classes="label"),
                   box(text(WORD, classes="proof", **at(axis, value)), mark, position="relative"),
                   gap=14, align_items="baseline")

    edge = box(position="absolute", left=stop, top=0, width=1, height=96, background=var("verdict"))
    overhang = box(position="absolute", left=stop, right=0, top=0, bottom=0, background=HATCH)
    return box(
        text(f"{axis} {light} → {heavy} — {nature}", classes="eyebrow"),
        box(run(light, edge), run(heavy, past >= 1 and overhang), gap=6),
        text(says.format(in_words(past)), classes="caption", color=var("verdict")),
        classes=["plate", verdict])


@sketch(size=(WIDTH, HEIGHT), capture_at=CREST + 7 * EACH, duration=PERIOD)
class AxisRipple:
    def setup(self):
        # The room between letters does not grow with the type, so two sizes tell the one that fills the measure.
        small, large = (typeset.layout(WORD, font_size=size, **HERO).width for size in (32, 64))
        self.size = 32 + 32 * (MEASURE - small) / (large - small)
        # Nothing in an element can be fastened to one letter of a text, so the word is set once more on its own to say
        # where each letter stands. Its grade moves none of them, and one setting holds for every frame.
        self.letters = typeset.layout(WORD, font_size=self.size, **HERO).glyphs
        _, past = measured("GRAD", LIGHT, HEAVY, font_size=self.size, **HERO)

        self.heading = [
            box(text("The axis ripple", classes="title"),
                text("OpenType Font Variations · 2016", font_size=12, letter_spacing=0.3), gap=5),
            box(height=1, flex_shrink=0, background="#3a3f4b"),
        ]
        self.eyebrow = text("GRAD — DRIVEN IN EVERY FRAME, LETTER BY LETTER, LETTERS FIXED", classes="eyebrow")
        self.caption = text(f"GRAD {LIGHT}–{HEAVY} · A {SWELL:.2f} S SWELL, {EACH * 1000:.0f} MS A LETTER · "
                            f"{PERIOD:.1f} S A PASS · THE RUN MOVES {in_words(past)} ACROSS THE RAMP",
                            classes="caption")
        self.proofs = [
            row(proof("wght", 300, 900, "A SHAPING AXIS"), proof("GRAD", LIGHT, HEAVY, "A DRAWN AXIS"), gap=20),
            box(flex_grow=1),
            text("Grade changes the weight without changing the width. The blue row keeps the same pen positions "
                 "throughout the wave.", width=700),
        ]

    def draw(self):
        return box(self.heading, box(self.eyebrow, self.ripple(self.context.clock.time % PERIOD), self.caption, gap=10),
                   self.proofs, stylesheet=STYLESHEET)

    def ripple(self, time):
        """The word, every letter at its own grade and in its own light, before the pool and over the meter."""
        amounts = [swell(time - index * EACH) for index in range(len(WORD))]
        word = text(*map(self.letter, WORD, amounts), font_size=self.size, **HERO)
        return box(self.pool(time), word, map(self.level, self.letters, amounts),
                   position="relative", padding_bottom=METER_DROP + METER_HEIGHT)

    def letter(self, letter, amount):
        """A letter this far up its swell: at its grade, and in its light on the ink."""
        light = color.mix(AT_REST, ON_CREST, amount, "srgb-linear")
        return span(letter, color=color.blend(INK, light, "multiply"), **at("GRAD", motion.lerp(LIGHT, HEAVY, amount)))

    def pool(self, time):
        """The warm pool: it walks at the mean width of a letter, and comes and goes with the crest."""
        half = MEASURE / len(WORD) / 2
        middle = motion.lerp(half, MEASURE - half, motion.clamp((time - CREST) / (LAST_CREST - CREST)))
        shown = motion.envelope(time - CREST + 2 * EACH, LAST_CREST - CREST + EACH, attack=3 * EACH, release=4 * EACH)
        return box(position="absolute", left=0, top=0.62 * self.size - POOL_HEIGHT / 2, width=POOL_WIDTH,
                   height=POOL_HEIGHT, background=GLOW, opacity=shown, scale_y=0.62,
                   translate_x=middle - POOL_WIDTH / 2)

    def level(self, glyph, amount):
        """The grade a letter is drawn at, as a column of light standing in its bar."""
        return box(box(height=METER_HEIGHT, background=COLUMN, scale_y=motion.lerp(1 / METER_HEIGHT, 1, amount),
                       transform_origin="bottom"),
                   position="absolute", left=glyph.x, width=glyph.advance - 3, bottom=0, background="#ffffff09")
