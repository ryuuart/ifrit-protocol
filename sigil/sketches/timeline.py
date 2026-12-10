"""A title sequence on one timeline: labels, positions, cues that swap the
credit, and a transport that holds a frame and plays the sequence again.

The title fades up and rises, a rule draws out under it while the title is
still settling, a subtitle follows, three credits swap in one after
another, and everything leaves on a stagger. A strip along the foot shows
the playhead crossing the labels.

The timeline keeps no clock: it places tweens and cues against each other
and answers what stands at a time. transport() is the clock, turning the
frame's time into the sequence's.

EDIT THESE FIRST
  OPEN, CREDITS, OUT — when the title starts, the credits begin and everything leaves.
  FREEZE, HOLD — the frame the transport holds, and for how long.
  CREDIT_LINES — the credits, a role and a name each.
"""

from sigil import kit, motion, sketch
from sigil.compose import Element, Page, column, div, text
from sigil.compositor import solid, stack

WIDTH, HEIGHT = 1280, 720
NIGHT = "#07080d"
INK = "#f4efe6"
EMBER = "#e9a15a"
QUIET = "#7d8496"
RULE = "#262a36"

OPEN = 0.4
CREDITS = 2.6
OUT = 6.8
FREEZE = 4.6
HOLD = 0.8  # the freeze lasts this long, and the finished sequence waits as long again
TRACK = 1060

CREDIT_LINES = [
    ("WRITTEN AND DIRECTED BY", "Ines Marlowe"),
    ("DIRECTOR OF PHOTOGRAPHY", "Tomas Achterberg"),
    ("MUSIC BY", "Noor Halvorsen"),
]


class Timeline:
    """Tweens and cues placed against each other on one clock, read at any time on it.

    An item starts ``at`` a time or a label plus an ``offset``, or
    ``with_previous`` seconds after the item before it starts, or
    ``after_previous`` seconds after that item ends.
    """

    def __init__(self) -> None:
        self.labels: dict[str, float] = {}
        self.tracks: dict[str, list[tuple]] = {}
        self.cues: list[tuple[float, object]] = []
        self.previous = (0.0, 0.0)  # when the item added last starts and ends
        self.length = 0.0

    def label(self, name: str, time: float) -> "Timeline":
        self.labels[name] = time
        return self

    def _start(self, at=0.0, offset=0.0, with_previous=None, after_previous=None) -> float:
        if with_previous is not None:
            return self.previous[0] + with_previous
        if after_previous is not None:
            return self.previous[1] + after_previous
        return self.labels.get(at, at) + offset

    def _placed(self, start: float, end: float) -> "Timeline":
        self.previous = (start, end)
        self.length = max(self.length, end)
        return self

    def tween(self, names, start, end, lasts: float, easing="quad-out", each: float = 0.0,
              **position) -> "Timeline":
        """Moves one value, or several ``each`` seconds apart, from ``start`` to ``end``.

        A ``start`` of ``None`` sets out from wherever the value rests.
        """
        names = (names,) if isinstance(names, str) else names
        begins = self._start(**position)
        for index, name in enumerate(names):
            self.tracks.setdefault(name, []).append((begins + index * each, lasts, start, end, easing))
        return self._placed(begins, begins + each * (len(names) - 1) + lasts)

    def cue(self, what, **position) -> "Timeline":
        """Marks a moment from which ``what`` is the answer of :meth:`cued`."""
        begins = self._start(**position)
        self.cues.append((begins, what))
        return self._placed(begins, begins)

    def value(self, name: str, time: float) -> float:
        moves = self.tracks[name]
        value = moves[0][2] or 0.0
        for begins, lasts, start, end, easing in moves:
            if time < begins:
                break
            value = motion.tween(time, value if start is None else start, end, lasts, begins, easing)
        return value

    def cued(self, time: float) -> tuple[float, object] | None:
        """The last cue at or before ``time``, as when it fell and what it marked."""
        passed = [cue for cue in self.cues if cue[0] <= time]
        return max(passed, key=lambda cue: cue[0]) if passed else None


SEQUENCE = (
    Timeline()
    .label("open", OPEN)
    .tween("title", 0, 1, 1.4, "cubic-out", at="open")
    .tween("rule", 0, 1, 1.0, "cubic-in-out", with_previous=0.5)
    .tween("subtitle", 0, 1, 0.7, after_previous=0)
    .label("credits", CREDITS)
    .cue(0, at="credits")
    .cue(1, at="credits", offset=1.4)
    .cue(2, at="credits", offset=2.8)
    .tween(("title", "rule", "subtitle"), None, 0, 0.65, each=0.15, at=OUT)
)
LENGTH = SEQUENCE.length


def transport(t: float) -> float:
    """Where the sequence stands at a frame's time.

    It plays to FREEZE, holds that frame, plays on to the end, holds the
    finished sequence as long, and starts again from the top.
    """
    t %= LENGTH + 2 * HOLD
    if t < FREEZE:
        return t
    return FREEZE if t < FREEZE + HOLD else min(t - HOLD, LENGTH)


def label(content: str, size: float = 12, ink: str = QUIET) -> Element:
    return text(content, font_family=kit.MONO, font_size=size, letter_spacing=2, color=ink)


def credit(index: int, since: float) -> Element:
    """One credit, arriving on its own entrance from the moment its cue fell."""
    role, name = CREDIT_LINES[index]
    return column(
        label(role, 13, EMBER),
        text(name, font_size=30, color=INK),
        key=f"credit{index}", gap=8, align_items="center",
        opacity=motion.tween(since, 0.0, 1.0, 0.6, easing="quad-out"),
        translate=(0, motion.tween(since, 14.0, 0.0, 0.6, easing="cubic-out")),
    )


def strip(playhead: float) -> Element:
    """The sequence drawn as a track: its named moments, what has played and the playhead."""
    moments = [("open", OPEN), ("credits", CREDITS), ("hold", FREEZE), ("out", OUT)]
    marks = [
        column(label(name, 10), div(width=1, height=10, background=QUIET), gap=4,
               position="absolute", left=TRACK * moment / LENGTH, top=0)
        for name, moment in moments
    ]
    played = div(width=TRACK, height=2, background=EMBER, transform_origin="0% 50%", scale=(playhead, 1))
    track = div(played, width=TRACK, height=2, background=RULE, position="absolute", top=30)
    head = div(width=10, height=10, border_radius=5, background=INK, position="absolute", top=26, left=-5,
               translate=(playhead * TRACK, 0))
    return div(marks, track, head, position="relative", width=TRACK, height=40)


@sketch(size=(WIDTH, HEIGHT), capture_at=1.4)
class TitleSequence:
    def setup(self):
        self.page = Page(WIDTH, HEIGHT)

    def draw(self):
        at = transport(self.context.clock.time)
        risen = SEQUENCE.value("title", at)
        cued = SEQUENCE.cued(at)
        title = text("THE NORTHERN LINE", font_size=64, letter_spacing=10, color=INK,
                     opacity=risen, translate=(0, motion.lerp(28.0, 0.0, risen)))
        rule = div(width=520, height=2, background=EMBER, scale=(SEQUENCE.value("rule", at), 1))
        subtitle = div(label("A FILM IN FOUR STATIONS", 15), opacity=SEQUENCE.value("subtitle", at))
        # The credit is whichever cue fell last; before the first, the
        # place it stands in is kept empty.
        credits = column(credit(cued[1], at - cued[0]) if cued else None, height=120, justify_content="end")
        card = column(title, rule, subtitle, credits, gap=22, align_items="center", justify_content="center",
                      flex_grow=1)
        self.page.render(column(card, strip(at / LENGTH), width=WIDTH, height=HEIGHT, padding=(40, 110),
                                font_family=kit.SANS))
        return stack(solid(NIGHT), self.page)
