"""hello, as large as the page is wide. Its full stop falls onto the word and is thrown on from letter to letter until it lies in its place.

The page is the Swiss poster format, 895 by 1280 millimetres, and a unit is a millimetre, so the ball falls as a real one would.
Where it was at each flash is left standing in ink, and where it will be is pale. The body of hello() runs once and makes one
text, one canvas and a foot. The canvas reads the time, so it is drawn in every frame; the word is set once.

EDIT THESE FIRST
  WORD: the greeting. It says how large the type is and where the ball is thrown to: "Grüezi", "hi", "good morning".
  BOUNCE: the share of a fall that the ball climbs again. Its way is not turned aside by a letter it meets between two places,
    so it may graze the last one where this is under 0.6, and the sides of a narrow u.
  GRAVITY: in millimetres a second, each second. 1625 is the moon's.
  LOOK: kit.PALETTE is ink on paper, kit.DARK the same on a dark field.
"""

from math import sqrt

from sigil import Graphics, Path, Transform, kit, paths, sketch, use_time
from sigil.elements import box, canvas, text
from sigil.events import PointerEvent
from sigil.signals import computed, signal
from sigil.text import layout

WORD = "hello"
BOUNCE = 0.72
GRAVITY = 9807
LOOK = kit.PALETTE

WIDE, HIGH, EDGE, FOOT, FLASHES = 895, 1280, 40, 1150, 60      # FOOT is how far down the letters reach, FLASHES how many a second
FACE = {"font_family": kit.SANS, "font_weight": 700, "letter_spacing": "-0.045em"}


def measured(words: str) -> tuple:
    """How large words are set to fill the page, where they stand, the ball that is their full stop, and where it lies on them."""
    # A letter has white at its sides, so it is the ink that is measured, with room for the stop after it.
    small, dot = layout(words, font_size=100, **FACE), layout(".", font_size=100, **FACE).outline().bounds()[2]
    white, top, wide, high = small.outline().bounds()
    scale = (WIDE - 2 * EDGE) / (wide + 1.6 * dot)
    left, line, radius = EDGE - white * scale, FOOT - (top + high - small.baseline) * scale, 0.56 * dot * scale
    inks = [(glyph.x, *small.outline(glyph).bounds()) for glyph in small.glyphs]
    middles = [left + scale * (x + begins + across / 2) for x, begins, _, across, _ in inks if across]
    # The middle of the ball comes no nearer to the letters than their outline grown by its radius.
    letters = small.outline().transformed(Transform((scale, 0, 0, scale, left, line - small.baseline * scale)))
    grown = paths.offset(letters, radius, linejoin="round")

    def rest(x: float) -> float:
        """How far down the ball comes at a place across the page: onto the letters, or the line that they stand on."""
        over = paths.intersect(grown, Path.rect(x - 0.5, -HIGH, 1, 3 * HIGH)).bounds()
        return min(over[1] or line, line - radius)

    return scale * 100, left, line, radius, middles, rest


def thrown(x: float, y: float, places: list) -> list:
    """The hops of a ball let go at a point: when each begins, from where, how fast across and up, and how long it lasts."""
    hops, begins, fall = [], 0.0, 0.0
    for to_x, to_y in places + places[-1:] * 40:
        if hops and to_x == x and BOUNCE * fall < 6:
            break
        # It climbs a share of what it fell. To a letter higher than that it is given just enough.
        top = min(y - BOUNCE * fall, to_y - 6)
        up, fall = sqrt(2 * GRAVITY * (y - top)), to_y - top
        lasts = up / GRAVITY + sqrt(2 * fall / GRAVITY)
        hops.append((begins, x, y, (to_x - x) / lasts, up, lasts))
        begins, x, y = begins + lasts, to_x, to_y
    return hops


@sketch(size=(WIDE, HIGH), capture_at=3.27)
def hello():
    size, left, line, radius, middles, rest = measured(WORD)
    time, began, held = use_time(), signal(0.0), signal((middles[0], -100.0))

    @computed
    def flight():
        """The hops from where the ball is held, onto what is under it, each letter further on and its own place; and how many those are."""
        across = [held()[0], *(x for x in middles if x > held()[0] + radius), WIDE - EDGE - radius]
        return thrown(*held(), [(x, rest(x)) for x in across]), len(across)

    def place(seconds: float) -> tuple[float, float]:
        begins, x, y, across, up, lasts = [hop for hop in flight()[0] if hop[0] <= seconds][-1]
        seconds = min(seconds - begins, lasts)
        return x + across * seconds, y - up * seconds + GRAVITY * seconds ** 2 / 2

    def strobe(pen: Graphics):
        hops, count = flight()
        since = (time() - began()) % (hops[-1][0] + 1.5)
        pen.stroke_width(0.8)
        pen.text_align("center")
        pen.no_fill()
        for flash in range(int(sum(hop[5] for hop in hops[:count]) * FLASHES) + 1):
            pen.stroke(LOOK.foreground if flash <= since * FLASHES else LOOK.rule)
            pen.circle(*place(flash / FLASHES), radius)
        pen.stroke(LOOK.warm)
        for begins, x, y, across, up, _ in hops[1:count]:
            pen.no_fill()
            if begins <= since:
                pen.circle(x, y, radius)
            climbed = up ** 2 / 2 / GRAVITY
            pen.fill(LOOK.ash)
            pen.text(f"{climbed:.0f}", x + across * up / GRAVITY, y - climbed - radius - 7, font_size=11)
        pen.no_stroke()
        pen.fill(LOOK.warm)
        pen.circle(*place(since), radius)

    def take(event: PointerEvent):
        held.set((event.x, min(event.y, rest(event.x))))
        began.set(time())

    fell = computed(lambda: rest(held()[0]) - held()[1])
    return box(
        text(WORD, font_size=size, **FACE, position="absolute", left=left, bottom=HIGH - line, white_space="nowrap",
             text_box_trim="trim-both", text_box_edge="cap alphabetic"),
        canvas(strobe, position="absolute", inset=0),
        kit.columns(
            kit.figure(code=f'WORD = "{WORD}"', label=f"Type of {size:.0f} mm", caption="As large as the page is wide."),
            kit.figure(code=f"BOUNCE = {BOUNCE}", label=f"{BOUNCE:.0%} of each fall", caption="What it climbs, in mm over each top."),
            kit.figure(code=f"GRAVITY = {GRAVITY}", label=f"{GRAVITY / 1000:.1f} m/s², downward",
                       caption=f"{FLASHES} flashes a second. A unit is a mm."),
            kit.figure(code="on_pointer_move=take", caption="Move to hold it. Rest or press: it falls.",
                       label=computed(lambda: f"Fell {fell():.0f} mm, hit at {sqrt(2 * GRAVITY * fell()) / 1000:.1f} m/s")),
            position="absolute", left=EDGE, right=EDGE, bottom=28),
        on_pointer_move=take, on_pointer_down=take, stylesheet=kit.stylesheet(LOOK), width="100%", height="100%",
    )
