"""Three components that listen to one feed, one of which leaves and comes back.

The body opens the feed and each listener hears every message of it, for as
long as it is there. The one that keeps the highest goes after two seconds and
is back after four, as another run of its component: it counts from none, and
knows nothing of what was sent while it was away.

What is sent is where a hand moves a dial. A frame function moves it, by the
clock, and hands it to the feed as a controller's own library would from its
thread. The frame after hears it.

EDIT THESE FIRST
  LISTENERS — what each makes of what it had and what it hears.
  AWAY — who leaves, and from when to when in every six seconds.
"""

from math import sin

from sigil import Frame, sketch, use_frame
from sigil.elements import Element, box, row, rule, text, var
from sigil.feed import Feed, Message
from sigil.signals import Readable, computed, each, signal

LISTENERS = {
    "Latest": ("#7ee0c5", lambda before, now: now),
    "Highest": ("#ff9d7a", max),
    "Lowest": ("#9cc9ff", min),
}
AWAY = ("Highest", 2, 4)

HEIGHT, WIDTH = 64, 300

STYLESHEET = [
    rule(":root", background="#0f151c", color="#e6edf3", padding=36, gap=20, font_size=18, variables=dict(faint="#7d8894")),
    rule(".title", font_size=26, font_weight=600),
    rule(".listener", position="absolute", left=0, right=0, height=HEIGHT - 8, padding_left=16, padding_right=16, gap=16,
         align_items="center", background="#1a232d", border_radius=8, transition="translate 350ms ease-out, opacity 600ms",
         starting_style=dict(opacity=0), ending_style=dict(opacity=0, translate_x=80)),
    rule(".name", width=80),
    rule(".level", height=12, border_radius=3),
    rule(".count", margin_left="auto", color=var("faint")),
]


@sketch(size=(640, 380), duration=6, capture_at=4.8)
def listeners_function() -> Element:
    names = signal([*LISTENERS])
    hands = []

    def dial(arrive):
        hands.append(arrive)
        return hands.clear

    feed = Feed(dial)

    @use_frame
    def turn(frame: Frame):
        for arrive in hands:
            arrive(0.5 + 0.3 * sin(2.1 * frame.time) + 0.18 * sin(5.3 * frame.time + 1))
        who, leaves, returns = AWAY
        names.set([name for name in LISTENERS if name != who or not leaves <= frame.time % 6 < returns])

    def listener(name: str, place: Readable[int]) -> Element:
        colour, kept = LISTENERS[name]
        level, count = signal(None), signal(0)

        def hear(message: Message):
            level.set(message.data if level() is None else kept(level(), message.data))
            count.set(count() + 1)

        feed.listen(hear)
        return row(
            text(name, classes="name"), box(classes="level", background=colour, width=computed(lambda: WIDTH * (level() or 0))),
            text(computed(lambda: f"{count()} heard"), classes="count"),
            classes="listener", translate_y=computed(lambda: HEIGHT * place()),
        )

    return box(
        text(computed(lambda: f"Listening: {len(names())}"), classes="title"),
        box(each(names, listener), position="relative", flex_grow=1),
        stylesheet=STYLESHEET,
    )
