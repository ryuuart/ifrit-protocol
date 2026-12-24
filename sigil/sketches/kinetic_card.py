"""Thirteen moves of type on one three-second clock, each caught mid-cascade over a meter for every letter.

A cascade gives each letter of a word a beat of its own, and a move says
where a letter stands part of the way through its beat. The bar under a
letter is as full as that beat, so the ladder of bars is the schedule and
the letters are what it drives. The first nine words differ in their move
alone, the tenth wears two moves at once, and the last three keep one move
and change which letter goes when.

EDIT THESE FIRST
  PERIOD: seconds from one start of every cascade to the next.
  CASCADE: how long a letter's beat lasts, and how far each is behind the one before.
  rise, slide, pop, spin, scatter: where a letter comes from, and the curve it comes home on.
  PALE, ACCENT: the colours a tint runs between. The meters are in ACCENT.
"""

from sigil import color, glyphs, kit, motion, sketch
from sigil.elements import box, paint, row, rule, span, text
from sigil.glyphs import Move, enter, jitter, wave

PERIOD = 3
CASCADE = dict(each="110ms", duration="620ms")
PALE, ACCENT = "rgb(46 23 15)", "rgb(250 92 64)"
GRADES = 400, 1000

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family=f"SF Pro Text, {kit.SANS}"),
    rule(".stage", padding=(44, 56, 30)),
    rule(".header.ruled", gap=8, padding=(1, 0, 12)),
    rule(".title", letter_spacing=-0.4),
    rule(".heading, .code", font_family="Menlo, monospace"),
    rule(".code", line_height="12px"),
    rule(".caption", line_height="13px"),
    rule(".hairline", display="none"),  # The one that follows a heading; the stage's own two stay.
    rule(".content, .section", gap=26),
    rule(".specimen", height=100, padding=(22, 4)),
    rule(".word", font_family="Helvetica Neue, Inter, Arial", font_weight=700, font_size=29, letter_spacing=1.5),
    rule(".graded", font_family=".SF NS, SF Pro", font_weight=500),
]


# The moves. Each is told how far a letter is through its beat, from 0 to 1.


def rise(beat, distance):
    return enter(0, beat, Move((0, distance)), duration=1)


def slide(beat, distance):
    return enter(0, beat, Move((distance, 0)), duration=1, easing="cubic-out", fade=0.59)


def pop(beat, scale):
    return enter(0, beat, Move(scale=scale), duration=1, easing="back-out", fade=0.45)


def spin(beat, angle, distance):
    return enter(0, beat, Move((0, distance), rotate=angle), duration=1, easing="cubic-out", fade=0.59)


def scatter(index, beat, reach):
    start = jitter(index, 0, Move((reach, reach), rotate="24deg"))
    return enter(0, beat, start, duration=1, easing="cubic-out", fade=0.59)


def appear(beat):
    return Move(opacity=float(beat >= 0.5))


def tint(beat):
    return color.mix(PALE, ACCENT, motion.smoothstep(0, 1, beat), "srgb")


# The words, and what stands round them.


def meter(beats):
    """A bar under every letter where it rests, as full as the letter's beat."""
    def draw(graphics, placed):
        x, y, *_ = placed.inner
        graphics.no_stroke()
        for piece, beat in zip(glyphs.split(placed.text), beats):
            left, top, width, height = piece.bounds
            for share, ink in (1, color.with_alpha(ACCENT, 0.14)), (beat, ACCENT):
                graphics.fill(ink)
                graphics.rect(x + left, y + top + height + 7, (width - 1.5) * share, 3)
    return draw


def cell(word, beats, *letters, code, caption, **declared):
    """A word's name and the call that moves it, over its letters, their meter and a remark."""
    lettering = text(*letters, paint=[paint.content, meter(beats)], **declared)
    return kit.figure(box(lettering, classes="specimen"), label=word, code=code, caption=caption)


def cascade(phase, word, **schedule):
    """How far each letter of a word is through its beat, where the whole word takes the clock's one turn."""
    count = len(word.replace(" ", ""))
    return [motion.beat(phase, index, count, **CASCADE | schedule) for index in range(count)]


def specimen(phase, word, move, caption, *, fill=lambda beat: None, code=None, **schedule):
    """A word whose letters each make a ``move``, by their index and their beat, in a ``fill`` by their beat."""
    beats = cascade(phase, word, **schedule)

    def posed(piece):
        beat = beats[piece.index]
        return dict(move=move(piece.index, beat), fill=fill(beat), transform_origin="baseline")

    return cell(word, beats, word, move=posed, classes="word", code=code or kit.source(move), caption=caption)


def graded(phase, word, caption):
    """A word with every letter in a grade of its own, which is weight that takes no more room."""
    beats = cascade(phase, word)
    turns = iter(beats)
    # The drawing for size 20 is a little wider and more open than the one the face has for this size.
    letters = [span(letter, font_variation_settings=f'"opsz" 20, "GRAD" {motion.lerp(*GRADES, next(turns)):.0f}')
               if letter != " " else letter for letter in word]
    return cell(word, beats, *letters, classes="word graded", code="GRAD axis · {} → {}".format(*GRADES),
                caption=caption)


@sketch(size=(1180, 1180), capture_at=PERIOD / 2, tags=("Typography/Effects", "Motion/Transitions"))
class KineticCard:
    def draw(self):
        phase = motion.loop(self.context.clock.time, PERIOD)
        return kit.stage(
            kit.section("01 / MOVE THE GLYPHS", kit.comparison(
                specimen(phase, "RISE", lambda index, beat: rise(beat, 26),
                         "up from below, fading in over the first third of its beat"),
                specimen(phase, "SLIDE", lambda index, beat: slide(beat, -32),
                         "in from the side; negative is from the left"),
                specimen(phase, "POP", lambda index, beat: pop(beat, 0.35), "scale overshoot — back-out"),
                specimen(phase, "SPIN IN", lambda index, beat: spin(beat, "70deg", 14),
                         "a tumble: rotation and a rise, eased out together"),
                specimen(phase, "SCATTER", lambda index, beat: scatter(index, beat, 40),
                         "each glyph from its own seeded offset and lean"),
                gap=17,
            )),
            kit.section("02 / KEEP THE PEN POSITIONS", kit.comparison(
                specimen(phase, "TYPE ON", lambda index, beat: appear(beat),
                         "absent, then simply there — coverage only, no displacement"),
                graded(phase, "AXIS SWEEP", "a grade swept letter by letter; advances hold, so nothing moves"),
                specimen(phase, "TINT", lambda index, beat: Move(), fill=tint, code="tint(beat)",
                         caption="nothing but colour: a letter comes up out of the pale one as its beat runs, and "
                                 "rests in the accent"),
                gap=24,
            )),
            kit.section("03 / KEEP MOVING", row(
                specimen(phase, "WAVE LOOP", lambda index, beat: wave(index, beat, Move((0, 2.9)), each=0.08),
                         "the one that never lands: a loop read through the same beats, so a full meter is no rest")
                .replace(width=340),
                kit.section(
                    "READING THE CASCADE",
                    text("A full meter means that glyph has completed its beat. A partial meter marks a glyph in "
                         "motion; an empty one is still waiting.", classes="caption"),
                    text("The wave reads its beat as a loop. It changes neither the entrance schedule nor the "
                         "positions chosen by paragraph layout.", classes="caption"),
                    width=440, gap=16,
                ),
                gap=28,
            )),
            kit.section("04 / MIX, THEN CHANGE WHO STARTS", kit.comparison(
                specimen(phase, "MIX", lambda index, beat: scatter(index, beat, 40),
                         "both at the same local time: the letter comes home as its colour comes up",
                         fill=tint, code="scatter and tint"),
                specimen(phase, "BACKWARD", lambda index, beat: scatter(index, beat, 40),
                         "the final glyph starts first; the cascade runs backward",
                         code='origin="last"', origin="last"),
                specimen(phase, "EDGES", lambda index, beat: scatter(index, beat, 40),
                         "both ends start together and meet in the middle",
                         code='origin="edges"', origin="edges"),
                specimen(phase, "EASED", lambda index, beat: scatter(index, beat, 40),
                         "the delays crowd early and spread late; each motion is unchanged",
                         code="each=[0.44 * share**2, …]", each=[0.44 * (index / 4)**2 for index in range(5)]),
                gap=22,
            )),
            title="A vocabulary of moving type",
            subtitle="Nine presets, a mix and three schedules on one three-second clock · each meter reads the "
                     "glyph's actual share of the cascade",
            footer="Each entrance spans its own word, so half a cycle means half a cascade. The grade axis changes "
                   "outlines without changing advances.",
            ruled=True, stylesheet=STYLESHEET,
        )
