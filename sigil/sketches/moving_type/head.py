"""The head of the sheet: a line as it is sung, with the ball that leads it, and under it the turn of every letter."""

from math import atan2, hypot
from typing import NamedTuple

from sigil import Gradient, Graphics, color, kit, motion
from sigil.elements import Element, box, canvas, row, text
from sigil.glyphs import Move, enter
from sigil.signals import Readable, computed

from moving_type.drawing import ASH, FAINT, INK, RED, RULE, bar, filled, lettering, said, stroked
from moving_type.song import BAR, BEAT, HALF_TONES, LEAD_IN, LETTERS, LINE, LINES, LOOP, NOTES, SIZE, SUNG, WORDS, note_at

WIDE, HIGH = 1360, 356
TOPS = 98, 226                                  # of the two lines
LEFT = 76
HOP = 30                                        # how high the ball goes in a hop of one beat
PULL = 8 * HOP / BEAT ** 2                      # the one gravity there is, in units a frame a frame
RADIUS, FLAT = 9, 0.62                          # the ball, and how high it is as it lands, of how high it is
UNSUNG, LIT, HOT, NIGHT = kit.DARK.sky, "#dedad0", kit.DARK.warm, kit.DARK.background
KICK = 6                                        # how far a letter is lifted as it is sung
COOLS = 9                                       # frames until a letter that was sung is as bright as those before it


# -- The ball ----------------------------------------------------------

class Landing(NamedTuple):
    frame: float
    x: float
    y: float
    line: int


class Ball(NamedTuple):
    x: float
    y: float
    across: float = 0.0
    down: float = 0.0
    lands: bool = False


def foot(line: int, note: int) -> tuple[float, float]:
    """The middle of a syllable and the top of its ink, where the ball comes down."""
    layout, own = lettering(WORDS[line], SIZE), [piece for piece in LINES[line][note].letters if piece.glyphs[0].advance > 24]
    left, right = own[0].bounds, own[-1].bounds
    middle = (left.x + right.x + right.width) / 2
    under = min(own, key=lambda piece: abs(piece.bounds.center.x - middle)).glyphs[0]
    return LEFT + middle, TOPS[line] + under.y + layout.outline(under).bounds()[1] - 3


def landings() -> list[Landing]:
    """Three to count in, one on every note, and on a note that is held one more for every beat of it."""
    found = [Landing(-BEAT * count, *foot(0, 0), 0) for count in (3, 2, 1)]
    for line, notes in enumerate(LINES):
        for at, note in enumerate(notes):
            held = range(int(note.lasts // BEAT)) if note.lasts % BEAT == 0 else (0,)
            found += [Landing(note.opens + BEAT * beat, *foot(line, at), line) for beat in held]
    return found


LANDINGS = landings()
LEAVES = LINES[1][-1].opens + LINES[1][-1].lasts            # the last note is over, and the ball goes


def ball_at(frame: float) -> Ball:
    """The ball between two landings: how long it is until the next one says how high it goes."""
    first, last = LANDINGS[0], LANDINGS[-1]
    if frame < first.frame:                     # it falls from where it would have come from
        left = first.frame - frame
        return Ball(first.x, first.y - PULL / 2 * (BEAT ** 2 - (BEAT - left) ** 2), 0, PULL * (BEAT - left))
    if frame >= LEAVES:                         # and goes as high as it fell from
        gone = min(frame - LEAVES, 2 * BEAT)
        return Ball(last.x, last.y - 2 * PULL * BEAT * gone + PULL / 2 * gone * gone, 0, -PULL * (2 * BEAT - gone), gone == 0)
    at = max(index for index, landing in enumerate(LANDINGS) if landing.frame <= frame)
    start = LANDINGS[at]
    end = LANDINGS[at + 1] if start is not last else last._replace(frame=LEAVES)
    lasts, since = end.frame - start.frame, frame - start.frame
    share = since / lasts
    return Ball(motion.lerp(start.x, end.x, share), motion.lerp(start.y, end.y, share) - PULL / 2 * since * (lasts - since),
                (end.x - start.x) / lasts, (end.y - start.y) / lasts - PULL / 2 * (lasts - 2 * since), since == 0)


def ball(pen: Graphics, frame: int):
    now = ball_at(frame)
    with pen.state():
        pen.translate(now.x, now.y)
        if now.lands:
            pen.scale(1 / FLAT, FLAT)
        else:
            # Longer along its way the faster it goes, and as much thinner.
            long = 1 + 0.012 * min(hypot(now.across, now.down), 40)
            pen.translate(0, -RADIUS)
            pen.rotate(atan2(now.down, now.across))
            pen.scale(long, 1 / long)
            pen.translate(0, RADIUS)
        with pen.layer(blur=6, opacity=0.7):
            filled(pen, "#ffffff")
            pen.circle(0, -RADIUS, RADIUS + 2)
        filled(pen, "#ffffff")
        pen.circle(0, -RADIUS, RADIUS)


def way(pen: Graphics, frame: int, line: int):
    """Where the ball is on every frame of a line, brighter where it has been."""
    pen.no_stroke()
    # The hop down to the second line is shown once it is on its way.
    last = int(LEAVES) if line else LINE if frame > LINE - BEAT else LINE - BEAT
    for each in range(line * LINE - (0 if line else 3 * BEAT), last + 1):
        place = ball_at(each)
        pen.fill("#ffffff" if each <= frame else UNSUNG)
        pen.circle(place.x, place.y - RADIUS, 1.1)


# -- The words ---------------------------------------------------------

def sing(pen: Graphics, line: int, frame: float, near: float, resting=UNSUNG):
    """A line with its colour as far across as it is sung. ``near`` is how bright the line to come has got."""
    layout = lettering(WORDS[line], SIZE)
    words = 7
    pen.stroke_linejoin("round")
    with pen.state():
        # A gradient lies where the pen's origin is, so that is brought to the corner of the line.
        pen.translate(LEFT, TOPS[line])
        posed = []
        for letter in LETTERS[line]:
            since, after = frame - letter.opens, frame - letter.opens - letter.lasts
            lift = -KICK * motion.clamp((since + 1) / 3) * (1 - motion.clamp(after / COOLS)) if since >= 0 else 0.0
            waits = color.mix(resting, "#c4bfb2", motion.beat(near, letter.piece.word, words, each=0.07, duration=0.3))
            if since < 0:
                paint = waits
            elif after < 0:
                # The colour crosses inside the letter, so far as its share of the note is over.
                room = letter.piece.bounds
                edge = (room.x + room.width * (since + 1) / letter.lasts) / layout.width
                paint = Gradient.linear(0, 0, layout.width, 0, [(HOT, 0), (HOT, edge), (waits, edge), (waits, 1)])
            else:
                glare = 0.9 * (1 - motion.clamp(after / COOLS))
                paint = color.blend(LIT, (glare, glare, glare), "color-dodge")
            leaves = enter(letter.piece.index, SUNG + 12 - frame, Move((0, -14)), each=0, duration=8, easing="quad-out")
            posed.append((letter.piece, Move((0, lift)) + (leaves if frame > SUNG else Move()), paint))
        for piece, move, _ in posed:
            piece.draw(pen, move=move, fill="transparent", stroke=(NIGHT, 5))
        for piece, move, paint in posed:
            piece.draw(pen, move=move, fill=paint)


def counts(pen: Graphics, frame: int):
    """Four dots: a landing takes one, and the fourth landing is the first word."""
    for beat in range(4):
        burst = motion.clamp((frame - BEAT * (beat - 3)) / 4 + 0.01)
        filled(pen, color.with_alpha("#ffffff" if burst == 0 else HOT, 1 - burst))
        pen.circle(20 + 13 * beat, TOPS[0] + 46, 4 * motion.lerp(1, 2.4, burst))


def well(frame: Readable[int]) -> Element:
    def draw(pen: Graphics):
        now = frame()
        near = motion.clamp((now - (LINE - BAR)) / BAR)
        # Only what has been sung gives off light: a copy of it, from black, blurred and added.
        with pen.layer(blur=10, blend_mode="plus-lighter", opacity=0.75):
            for line in (0, 1):
                sing(pen, line, now, 0, NIGHT)
        way(pen, now, int(now >= LINE))
        sing(pen, 0, now, 0)
        sing(pen, 1, now, near)
        counts(pen, now)
        ball(pen, now)
    return kit.well(canvas(draw, width=WIDE, height=HIGH), dark=True, height=HIGH, padding=0)


# -- The turns ---------------------------------------------------------

ACROSS, NAMES = 8.35, 62                        # units a frame, and the room of the names at the left
NOTE_TOP, BALL_TOP, ROW_TOP, ROW = 26, 112, 200, 11.4


def turns(frame: Readable[int]) -> Element:
    """The line now sung on one axis of frames: its notes, the height of the ball, and a row for every letter."""
    shown = computed(lambda: int(frame() >= LINE))

    def at(place: float) -> float:
        return NAMES + ACROSS * (place - shown() * LINE)

    def ruled(pen: Graphics):
        line = shown()
        rows, foot_ = LETTERS[line], ROW_TOP + ROW * 28
        for beat in range(LINE // BEAT + 1):
            x = at(line * LINE + beat * BEAT)
            heavy = beat % 3 == 0
            stroked(pen, ASH if heavy else RULE, 1)
            pen.line(x, 14, x, foot_)
            if heavy and beat < LINE // BEAT:
                said(pen, f"bar {beat // 3 + 1 + 4 * line}", x + 4, 9, 10, INK, 700)
            said(pen, line * LINE + beat * BEAT, x, foot_ + 14, 9.5, INK if heavy else ASH, align="center")
        said(pen, "frame", 0, foot_ + 14, 9.5, ASH)
        for name, y in (("Note", NOTE_TOP + 10), ("Ball", BALL_TOP + 10), ("Letter", ROW_TOP - 6)):
            said(pen, name, 0, y, 10.5, ASH)
        for index, letter in enumerate(rows):
            y = ROW_TOP + ROW * index
            note = LINES[line][letter.note]
            if letter.piece is note.letters[0]:
                said(pen, note.syllable.strip(",") + ("-" if note.syllable == "air" else ""), 0, y + 8.6, 10, INK, 700)
                stroked(pen, RULE, 0.8)
                pen.line(0, y - 0.6, at((line + 1) * LINE), y - 0.6)

    def draw(pen: Graphics):
        line, now = shown(), frame()
        ruled(pen)
        for note in LINES[line]:
            y = NOTE_TOP + 66 - 4.4 * HALF_TONES[note.name]
            share = motion.clamp((now + 1 - note.opens) / note.lasts)
            bar(pen, at(note.opens) + 1, y, ACROSS * note.lasts - 2, 6, share)
            said(pen, note.name, at(note.opens) + 3, y - 3.5, 9.5, RED if 0 < share < 1 else INK)
        # Its height over the word it lands on next, frame by frame.
        ground = BALL_TOP + 74
        stroked(pen, INK, 1)
        pen.line(at(line * LINE), ground, at((line + 1) * LINE), ground)
        for each in range(line * LINE, (line + 1) * LINE):
            height = above(each)
            if height > 68:                     # away, over the top of its row
                break
            filled(pen, RED if each == now else INK if each < now else FAINT)
            pen.circle(at(each), ground - 0.95 * height - 2.5, 4 if each == now else 1.7)
        for index, letter in enumerate(LETTERS[line]):
            share = motion.clamp((now + 1 - letter.opens) / letter.lasts)
            said(pen, lettering(WORDS[line], SIZE).text[letter.piece.glyphs[0].character], NAMES - 14, ROW_TOP + ROW * index + 8.6, 10,
                 RED if 0 < share < 1 else INK, 700 if 0 < share < 1 else 400, "center")
            bar(pen, at(letter.opens), ROW_TOP + ROW * index + 1.4, max(ACROSS * letter.lasts, 3), ROW - 3.8, share)
        if line * LINE <= now < (line + 1) * LINE:
            stroked(pen, RED, 1.4)
            pen.line(at(now), 14, at(now), ROW_TOP + ROW * 28)
    return canvas(draw, width=NAMES + ACROSS * LINE + 12, height=ROW_TOP + ROW * 28 + 18, flex_shrink=0)


def above(frame: float) -> float:
    """How far the ball is over the line between where it left and where it lands."""
    at = max((landing for landing in LANDINGS if landing.frame <= frame), key=lambda landing: landing.frame)
    after = [landing.frame for landing in LANDINGS if landing.frame > frame]
    if frame >= LEAVES:
        gone = frame - LEAVES
        return 2 * PULL * BEAT * gone - PULL / 2 * gone * gone
    lasts, since = (min(after) if after else LEAVES) - at.frame, frame - at.frame
    return PULL / 2 * since * (lasts - since)


def readings(frame: Readable[int]) -> Element:
    def sung_now() -> tuple[str, str, str, str]:
        now, found = frame(), note_at(frame())
        beat = now // BEAT
        place = f"{beat // 3 + 1}, {beat % 3 + 1}" if 0 <= now < SUNG else "count" if now < 0 else "rest"
        moving = sum(letter.opens <= now < letter.opens + letter.lasts + COOLS for line in LETTERS for letter in line)
        if found is None:
            return place, "none", "none", str(moving)
        note = LINES[found[0]][found[1]]
        return place, note.syllable.strip(","), f"{note.name}, {NOTES[found[0]][found[1]][1]:g}", str(moving)
    readings = computed(sung_now)
    pick = lambda at: computed(lambda: readings()[at])
    return box(
        kit.numeral(computed(lambda: f"{min(frame(), SUNG)}".replace("-", "−")), caption=f"the frame, of {SUNG}", font_size=150),
        kit.output({"bar, beat": pick(0), "syllable": pick(1), "note, beats": pick(2), "letters moving": pick(3)}),
        kit.table([(name, f"{beats * BEAT:g}", f"{HOP * beats ** 2:g}") for name, beats in (("a half", 0.5), ("one", 1), ("one and a half", 1.5))],
                  heads=("beats of a hop", "frames", "high")),
        text("One gravity. A hop three times as long is nine times as high, and while a note is held the ball comes down on every beat of it.", classes="caption"),
        gap=22, flex="1 1 0", min_width=0, padding=(6, 0, 0))


def section(film: Readable[int]) -> Element:
    frame = computed(lambda: film() % LOOP - LEAD_IN)
    return kit.section(
        "A line is sung",
        well(frame), row(turns(frame), readings(frame), gap=28),
        index=1, note="Come, take a trip in my air-ship. Ren Shields and George Evans, 1904. The notes are read off the printed sheet. "
                      "It names no tempo: 144 a minute is ours, a beat in ten frames.",
        code="piece.draw(…, fill=Gradient.linear(…))")
