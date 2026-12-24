"""Thirteen moves of type on one three-second clock, each caught mid-cascade over a meter for every letter.

A cascade gives each letter of a word a beat of its own, and a move says
where a letter stands part of the way through its beat. The bar under a
letter is as full as that beat, so the ladder of bars is the schedule and
the letters are what it drives. The first nine words differ in their move
alone, the tenth wears two moves at once, and the last three keep one move
and change which letter goes when.

EDIT THESE FIRST
  PERIOD: seconds from one start of every cascade to the next.
  STEP, DURATION: how far each letter is behind the one before, and how long its beat lasts.
  rise, slide, pop, spin_in, scatter: where a letter comes from, and the curve it comes home on.
  ACROSS, DOWN, LEAN: the seeds of a scatter. Another number is another scatter.
  PALE, ACCENT: the colours a tint runs between. The meters are in ACCENT.
"""

import math

from sigil import color, glyphs, kit, motion, sketch, text as typeset
from sigil.elements import box, paint, row, rule, text
from sigil.glyphs import Move, enter

PERIOD = 3
STEP, DURATION = "110ms", "620ms"
SIZE = 29
PALE, ACCENT = "rgb(46 23 15)", "rgb(250 92 64)"
ACROSS, DOWN, LEAN = 7097110, 4232154, 3260158

# The face of the word whose grade is swept. Its drawing for size 20 is a little wider than the one it has for this.
GRADED = dict(font_family=".SF NS, SF Pro", font_weight=500, font_size=SIZE, letter_spacing=1.5)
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
    rule(".word", font_family="Helvetica Neue, Inter, Arial", font_weight=700, font_size=SIZE, letter_spacing=1.5),
]


# The moves. Each is told a letter's index and how far the letter is through
# its beat, from 0 to 1, and answers what the letter is drawn with. A ``fade``
# is the share of its beat a letter takes to become opaque.


def rise(distance):
    return lambda index, beat: dict(move=enter(0, beat, Move((0, distance)), duration=1))


def slide(distance):
    return lambda index, beat: dict(
        move=enter(0, beat, Move((distance, 0)), duration=1, easing="cubic-out", fade=1 / 1.7))


def pop(scale):
    return lambda index, beat: dict(move=enter(0, beat, Move(scale=scale), duration=1, easing="back-out", fade=1 / 2.2))


def spin_in(degrees, distance):
    start = Move((0, distance), rotate=math.radians(degrees))
    return lambda index, beat: dict(move=enter(0, beat, start, duration=1, easing="cubic-out", fade=1 / 1.7))


def scatter(reach=40, lean=24):
    """From anywhere within ``reach`` units, leaning up to ``lean`` degrees either way."""
    def move(index, beat):
        across, down = (motion.random(index, -reach, reach, seed=seed) for seed in (ACROSS, DOWN))
        start = Move((across, down), rotate=math.radians(motion.random(index, -lean, lean, seed=LEAN)))
        return dict(move=enter(0, beat, start, duration=1, easing="cubic-out", fade=1 / 1.7))
    return move


def type_on():
    return lambda index, beat: dict(move=Move(opacity=float(beat >= 0.5)))


def tint(start=PALE, rest=ACCENT):
    """Up to ``rest``, the colour the word is set in, from a darker one: a tint multiplies, and so only darkens."""
    share = [dark / bright for dark, bright in zip(color.rgba(start)[:3], color.rgba(rest))]
    return lambda index, beat: dict(tint=motion.lerp(share, [1, 1, 1], motion.smoothstep(0, 1, beat)))


def wave_loop(reach, lag):
    """A swing of ``reach`` ems once a beat, each letter ``lag`` radians behind the one before."""
    return lambda index, beat: dict(move=glyphs.wave(index, beat, Move((0, reach * SIZE)), each=lag / math.tau))


def mix(first, second):
    return lambda index, beat: first(index, beat) | second(index, beat)


# The schedules, and the words with what stands round them.


def stagger(each, *, origin="first", easing="linear"):
    """When each of a number of letters sets out, their delays bent by an ``easing`` that keeps the last."""
    def delays(count):
        even = [motion.stagger(index, each, count=count, origin=origin) for index in range(count)]
        last = max(even) or 1.0
        return [last * motion.ease(easing)(delay / last) for delay in even]
    return delays


def cascade(phase, word, delays):
    """How far each letter of a word is through its beat, where the whole word takes the clock's one turn."""
    count = len(word.replace(" ", ""))
    each = delays(count)
    return [motion.beat(phase, index, count, each=each, duration=DURATION) for index in range(count)]


def meter(beats):
    """A bar under every letter where it rests, as full as the letter's beat.

    The kit's meter shows one share, and nothing stock draws a schedule
    against the letters it moves, so this stands in for that piece.
    """
    def draw(graphics, placed):
        x, y, *_ = placed.inner
        graphics.no_stroke()
        for piece, beat in zip(glyphs.split(placed.text), beats):
            left, top, width, height = piece.bounds
            for share, ink in (1, color.with_alpha(ACCENT, 0.14)), (beat, ACCENT):
                graphics.fill(ink)
                graphics.rect(x + left, y + top + height + 7, (width - 1.5) * share, 3)
    return draw


def cell(word, beats, *, letters=paint.content, code, caption, **declared):
    """A word's name and the call that moves it, over its letters, their meter and a remark."""
    lettering = text(word, paint=[letters, meter(beats)], **declared)
    return kit.figure(box(lettering, classes="specimen"), label=word, code=code, caption=caption)


def specimen(phase, word, move, caption, *, schedule=None, **declared):
    """A word whose letters each make a ``move``, under the call for it, or for its ``schedule`` where it has one."""
    beats = cascade(phase, word, schedule() if schedule else stagger(STEP))
    made = move()

    def posed(piece):
        return dict(made(piece.index, beats[piece.index]), transform_origin="baseline")

    return cell(word, beats, move=posed, classes="word", code=kit.source(schedule or move), caption=caption, **declared)


def graded(phase, word, caption):
    """A word with every letter in a grade of its own, which is weight that takes no more room.

    A piece of a text is drawn in the face the text was set in, so each
    letter is set again in its own grade and drawn where the word has it.
    """
    beats = cascade(phase, word, stagger(STEP))

    def letters(graphics, placed):
        x, y, *_ = placed.inner
        graphics.fill(placed.color)
        for piece, beat in zip(glyphs.split(placed.text), beats):
            glyph = piece.glyphs[0]
            axes = f'"opsz" 20, "GRAD" {motion.lerp(*GRADES, beat):.0f}'
            letter = typeset.layout(word[glyph.character], font_variation_settings=axes, **GRADED)
            graphics.text(letter, x + glyph.x, y + glyph.y)

    return cell(word, beats, letters=letters, code="GRAD axis · {} → {}".format(*GRADES), caption=caption,
                font_variation_settings='"opsz" 20', **GRADED)


@sketch(size=(1180, 1180), capture_at=PERIOD / 2, tags=("Typography/Effects", "Motion/Transitions"))
class KineticCard:
    def draw(self):
        phase = motion.loop(self.context.clock.time, PERIOD)
        return kit.stage(
            kit.section("01 / MOVE THE GLYPHS", kit.comparison(
                specimen(phase, "RISE", lambda: rise(26), "up from below, fading in over the first third of its beat"),
                specimen(phase, "SLIDE", lambda: slide(-32), "in from the side; negative is from the left"),
                specimen(phase, "POP", lambda: pop(0.35), "scale overshoot — back.out(1.7)"),
                specimen(phase, "SPIN IN", lambda: spin_in(70, 14),
                         "a tumble: rotation and a rise, eased out together"),
                specimen(phase, "SCATTER", lambda: scatter(40, 24), "each glyph from its own seeded offset and lean"),
                gap=17,
            )),
            kit.section("02 / KEEP THE PEN POSITIONS", kit.comparison(
                specimen(phase, "TYPE ON", lambda: type_on(),
                         "absent, then simply there — coverage only, no displacement"),
                graded(phase, "AXIS SWEEP", "a grade swept at draw time; advance-invariant, so nothing moves"),
                specimen(phase, "TINT", lambda: tint(PALE, ACCENT),
                         "the element is set in the destination and the effect multiplies down to the origin",
                         color=ACCENT),
                gap=24,
            )),
            kit.section("03 / KEEP MOVING", row(
                specimen(phase, "WAVE LOOP", lambda: wave_loop(0.10, 0.5),
                         "the one that never lands: a loop on the same wrapping phase, so its meter never fills")
                .replace(width=340),
                kit.section(
                    "READING THE CASCADE",
                    text("A full meter means that glyph has completed its beat. A partial meter marks a glyph in "
                         "motion; an empty one is still waiting.", classes="caption"),
                    text("The wave reads the shared clock as a loop. It changes neither the entrance schedule nor the "
                         "positions chosen by paragraph layout.", classes="caption"),
                    width=440, gap=16,
                ),
                gap=28,
            )),
            kit.section("04 / MIX, THEN CHANGE WHO STARTS", kit.comparison(
                specimen(phase, "MIX", lambda: mix(scatter(), tint()),
                         "both at the same local time: the offset adds, the colour multiplies", color=ACCENT),
                specimen(phase, "BACKWARD", scatter, "the final glyph starts first; the cascade runs backward",
                         schedule=lambda: stagger(STEP, origin="last")),
                specimen(phase, "EDGES", scatter, "both ends start together and meet in the middle",
                         schedule=lambda: stagger(STEP, origin="edges")),
                specimen(phase, "EASED", scatter,
                         "the delays crowd early and spread late; each motion is unchanged",
                         schedule=lambda: stagger(STEP, easing="quad-in")),
                gap=22,
            )),
            title="A vocabulary of moving type",
            subtitle="Nine presets, a mix and three schedules on one three-second clock · each meter reads the "
                     "glyph's actual share of the cascade",
            footer="Each entrance spans its own word, so half a cycle means half a cascade. The grade axis changes "
                   "outlines without changing advances.",
            ruled=True, stylesheet=STYLESHEET,
        )
