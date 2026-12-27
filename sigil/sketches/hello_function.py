"""hello, as large as the page is wide. A ball falls onto the word and is thrown on from letter to letter until it lies as its full stop.

The page is the Swiss poster format, 895 by 1280 millimetres, and a unit is a millimetre, so the ball falls as a real one would.
Where it was at each flash is left standing in ink, and where it will be is pale. The body of hello() runs once and makes one
text, one canvas and a foot. The canvas reads the time, so it is drawn in every frame.

EDIT THESE FIRST
  WORD: the greeting. It says how large the type is and where the ball is thrown to: "Grüezi", "hi", "good morning".
  BOUNCE: the share of a fall that the ball climbs again, from 0 to 1.
    Under 0.7 it may graze the last letter on the way to its place.
  GRAVITY: in millimetres a second, each second. 1625 is the moon's.
  LOOK: kit.PALETTE is ink on paper, kit.DARK the same on a dark field.
"""

from collections.abc import Callable
from math import sqrt
from typing import NamedTuple

from sigil import Graphics, Path, kit, paths, sketch, use_time
from sigil.elements import Element, box, canvas, text
from sigil.events import PointerEvent
from sigil.signals import computed, signal
from sigil.text import layout

WORD = "hello"
BOUNCE = 0.8
GRAVITY = 9807
LOOK = kit.PALETTE

WIDE, HIGH, EDGE, FOOT, FLASHES = 895, 1280, 40, 1150, 60      # FOOT is how far down the letters reach, FLASHES how many a second
FACE = {"font_family": kit.SANS, "font_weight": 700, "letter_spacing": "-0.045em"}


@sketch(size=(WIDE, HIGH), capture_at=3.3)
def hello():
    size, left, line, radius = fitted(WORD)
    places = landings(WORD, size, left, line, radius)
    time, began, held = use_time(), signal(0.0), signal((places[0][0], EDGE + radius))
    ahead = computed(lambda: [(x, y) for x, y in places if x >= held()[0] - radius])
    hops = computed(lambda: thrown(*held(), ahead()))
    hit = computed(lambda: GRAVITY * hops()[0].lasts - hops()[0].up)      # how fast it is when it first lands

    def take(event: PointerEvent):
        # The hand holds it over the word, between the first letter and the place of the full stop.
        x, y = min(max(event.x, places[0][0]), places[-1][0]), min(event.y, *(y for _, y in places))
        held.set((x, max(y, EDGE + radius)))
        began.set(time())

    def strobe(pen: Graphics):
        # The way is drawn as far as the full stop's place. There the ball goes on bouncing, and starts again when it has lain still.
        since = (time() - began()) % (hops()[-1].begins + 1.5)
        count = len(ahead())
        way = hops()[:count]
        pen.no_fill()
        pen.stroke_width(0.8)
        for flash in range(int((way[-1].begins + way[-1].lasts) * FLASHES) + 1):
            pen.stroke(LOOK.foreground if flash <= since * FLASHES else LOOK.rule)
            pen.circle(*place(way, flash / FLASHES), radius)
        pen.stroke(LOOK.warm)
        for hop in hops()[1:count + 1]:
            if hop.begins <= since:
                pen.circle(hop.x, hop.y, radius)
        pen.no_stroke()
        pen.fill(LOOK.ash)
        for hop in way[1:]:
            x, top = hop.at(hop.up / GRAVITY)
            pen.text(f"{hop.y - top:.0f}", x - 6, top - radius - 6, font_size=11)
        pen.fill(LOOK.warm)
        pen.circle(*place(hops(), since), radius)

    return box(
        text(WORD, font_size=size, **FACE, position="absolute", left=left, bottom=HIGH - line, white_space="nowrap",
             text_box_trim="trim-both", text_box_edge="cap alphabetic"),
        canvas(strobe, position="absolute", inset=0),
        foot(size, hit),
        on_pointer_move=take, on_pointer_down=take, stylesheet=kit.stylesheet(LOOK), width="100%", height="100%",
    )


def foot(size: float, hit: Callable[[], float]) -> Element:
    """Each thing to edit and what it comes to, and how far the ball falls from where it is held."""
    tall = layout(WORD[:1], font_size=size, **FACE).outline().bounds()[3]
    return kit.columns(
        kit.figure(code=f'WORD = "{WORD}"', label=f"Type of {size:.0f} mm, the {WORD[:1]} {tall:.0f}",
                   caption="As large as the page is wide."),
        kit.figure(code=f"BOUNCE = {BOUNCE}", label=f"{BOUNCE:.0%} of a fall, or just enough",
                   caption="What it climbs to the next, in mm."),
        kit.figure(code=f"GRAVITY = {GRAVITY}", label=f"{GRAVITY / 1000:.1f} m/s², down", caption=f"{FLASHES} flashes a second."),
        kit.figure(code="on_pointer_move, on_pointer_down", caption="Move, and you hold it. Rest or press, and it falls.",
                   label=computed(lambda: f"Falls {hit() ** 2 / 2 / GRAVITY:.0f} mm, hits at {hit() / 1000:.1f} m/s")),
        spans=(3, 3, 2, 4), position="absolute", left=EDGE, right=EDGE, bottom=28)


class Hop(NamedTuple):
    """One flight of the ball: when it begins, from where, how fast across and up, and how long it lasts."""
    begins: float
    x: float
    y: float
    across: float
    up: float
    lasts: float

    def at(self, seconds: float) -> tuple[float, float]:
        return self.x + self.across * seconds, self.y - self.up * seconds + GRAVITY * seconds ** 2 / 2


def place(hops: list[Hop], seconds: float) -> tuple[float, float]:
    """Where the ball is, so long after it was let go."""
    hop = [hop for hop in hops if hop.begins <= seconds][-1]
    return hop.at(min(seconds - hop.begins, hop.lasts))


def thrown(x: float, y: float, places: list[tuple[float, float]]) -> list[Hop]:
    """The hops of a ball let go at a point, from place to place, and on the last of them until it lies still."""
    hops, begins, fall = [], 0.0, 0.0
    for to_x, to_y in places + places[-1:] * 40:
        if len(hops) >= len(places) and BOUNCE * fall < 6:
            break
        # It climbs a share of what it fell. To a letter that is too high or too far for that, it is given just enough.
        top = min(y - BOUNCE * fall, min(y, to_y) - abs(to_x - x) / 2)
        up, fall = sqrt(2 * GRAVITY * (y - top)), to_y - top
        lasts = up / GRAVITY + sqrt(2 * fall / GRAVITY)
        hops.append(Hop(begins, x, y, (to_x - x) / lasts, up, lasts))
        begins, x, y = begins + lasts, to_x, to_y
    return hops


def fitted(words: str) -> tuple[float, float, float, float]:
    """How large words are set to fill the page, where they begin, the line they stand on, and the radius of their full stop."""
    # A letter has white at its sides, so it is the ink that is measured, with room for the stop after it.
    # Where no letter is written, the stop alone is.
    small, dot = layout(words.strip() or ".", font_size=100, **FACE), layout(".", font_size=100, **FACE).outline().bounds()[2]
    white, top, wide, high = small.outline().bounds()
    scale = (WIDE - 2 * EDGE) / (wide + 1.6 * dot)
    return 100 * scale, EDGE - white * scale, FOOT - (top + high - small.baseline) * scale, 0.56 * dot * scale


def landings(words: str, size: float, left: float, line: float, radius: float) -> list[tuple[float, float]]:
    """Where the middle of the ball comes to be: on the top of each letter, and last on the line, as the full stop."""
    letters, places = layout(words, font_size=size, **FACE), []
    for glyph in letters.glyphs:
        ink = letters.outline(glyph)
        # An o has one piece of ink at its very top and a u has two. The ball lands on the last.
        top = ink.bounds()[1]
        tips = [tip.bounds() for tip in paths.intersect(ink, Path.rect(-WIDE, top, 3 * WIDE, 3)).subpaths()]
        for begins, _, wide, _ in sorted(tips)[-1:]:
            places.append((left + glyph.x + begins + wide / 2, line - letters.baseline + glyph.y + top - radius))
    return [*places, (WIDE - EDGE - radius, line - radius)]
