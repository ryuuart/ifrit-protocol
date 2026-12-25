"""A line opened by its address, a level that says so once it is crossed, and a rule measured to fit its title.

The address is another by the clock. As it changes the line there was is
closed and the next is opened, in that order, and the log has each as it
happens. The level goes up and down all the while, and the log hears of it
once as it rises over the mark and once as it falls, however many frames it
stays there. The rule under the title is as wide as that is, which is known
once the page is mounted.

EDIT THESE FIRST
  ADDRESSES — what is listened to, each for a second.
  MARK — the level that counts as loud, from 0 to 1.
"""

from collections.abc import Callable
from math import cos

from sigil import Frame, effect, on_mount, sketch, use_frame
from sigil.elements import Element, box, column, row, rule, text, var
from sigil.signals import computed, each, signal

#: What is listened to in each second, from the first on, and then over again.
ADDRESSES = ["studio", "studio", "hall", "roof", "hall"]

#: The level from which on it is loud.
MARK = 0.7

LINES, WIDTH = 9, 260

STYLESHEET = [
    rule(":root", background="#0f151c", color="#e6edf3", padding=36, gap=48, font_size=18,
         variables=dict(faint="#7d8894", open="#7ee0c5", loud="#ff9d7a")),
    rule(".left", width=WIDTH, gap=28, align_items="flex-start"),
    rule(".title", font_size=26, font_weight=600),
    rule(".rule", height=3, margin_top=-20, background=var("open")),
    rule(".label", color=var("faint")),
    rule(".track", width=WIDTH, height=12, margin_top=-16, background="#1a232d", border_radius=3, position="relative"),
    rule(".level", height=12, border_radius=3, background=var("open"), transition="background 200ms"),
    rule(".loud", background=var("loud")),
    rule(".mark", position="absolute", left=WIDTH * MARK, top=-5, width=2, height=22, background=var("faint")),
    rule(".log", flex_grow=1, gap=10),
    rule(".entry", gap=14, transition="opacity 300ms", starting_style=dict(opacity=0)),
    rule(".time", width=40, color=var("faint")),
    rule(".opened", color=var("open")),
    rule(".crossed", color=var("loud")),
]


@sketch(size=(640, 380), duration=5, capture_at=4.2)
def effects_function() -> Element:
    address, level = signal(ADDRESSES[0]), signal(0.0)
    log, now = signal([]), signal(0.0)

    def say(what: str, kind: str = ""):
        log.set([*log(), (len(log()), now(), what, kind)])

    @use_frame
    def go(frame: Frame):
        now.set(frame.time)
        address.set(ADDRESSES[int(frame.time) % len(ADDRESSES)])
        level.set(0.5 - 0.5 * cos(2.6 * frame.time))

    @effect(address)
    def listen(name: str) -> Callable[[], None]:
        say(f"{name} opened", "opened")
        return lambda: say(f"{name} closed")

    is_loud = computed(lambda: level() > MARK)

    @effect(is_loud, defer=True)
    def tell(loud: bool):
        say("loud" if loud else "quiet again", "crossed")

    title = text("On the line", classes="title")
    fitted = box(classes="rule")

    @on_mount
    def fit():
        fitted.width = title.bounds.width

    def entry(item: tuple[int, float, str, str]) -> Element:
        _, time, what, kind = item
        return row(text(f"{time:.1f}", classes="time"), text(what, classes=kind), classes="entry")

    return row(
        column(
            title, fitted, text(address, " is listened to"),
            text(computed(lambda: f"Level {100 * level():.0f}, loud from {100 * MARK:.0f}"), classes="label"),
            box(box(classes=computed(lambda: "level loud" if is_loud() else "level"),
                    width=computed(lambda: WIDTH * level())), box(classes="mark"), classes="track"),
            classes="left",
        ),
        column(text("What was done", classes="label"), each(computed(lambda: log()[-LINES:]), entry), classes="log"),
        stylesheet=STYLESHEET,
    )
