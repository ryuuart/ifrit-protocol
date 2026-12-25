"""Four meters that move by themselves: one fails, says why where it stood and offers to try again, and the others go on.

Each meter is drawn by a function of its reading. The tape has no reading for a
while, so its drawing raises. The error boundary round it ends that
meter alone and shows its fallback, which names the error and has a button
that runs the meter once more. Pressed while the tape has nothing it
fails again; pressed later, the meter is back.

EDIT THESE FIRST
  NEEDLES — the colour of each meter, how fast it swings and how far.
  SILENCE — from which second to which the tape has no reading.
"""

from collections.abc import Callable
from math import pi, sin

from sigil import Frame, Graphics, sketch, use_time
from sigil.elements import Element, box, canvas, column, row, rule, text, var
from sigil.signals import computed, each, error_boundary

WIDTH, HEIGHT = 272, 118

#: The colour of each meter, how many swings a second it makes, and how far each goes, from 0 to 1.
NEEDLES = {
    "Voice": ("#9cc9ff", 0.4, 0.8), "Tape": ("#ff9d7a", 0.3, 0.6),
    "Drums": ("#7ee0c5", 1.1, 0.9), "Room": ("#c4a7ff", 0.2, 0.5),
}

#: From which second to which the tape has no reading.
SILENCE = (1.5, 4.5)

STYLESHEET = [
    rule(":root", background="#0f151c", color="#e6edf3", padding=36, gap=20, font_size=18, variables=dict(faint="#7d8894")),
    rule(".title", font_size=26, font_weight=600),
    rule(".meters", flex_wrap="wrap", gap=24),
    rule(".meter", width=WIDTH, height=HEIGHT, padding=16, gap=16, background="#1a232d", border_radius=8),
    rule(".reading", margin_left="auto", color=var("faint")),
    rule(".failed", background=None, border=(1, "dashed", "#4b5866")),
    rule(".why", color=var("faint"), font_size=16),
    rule(".button", align_self="flex-start", padding="5px 12px", border_radius=6, background="#26313d", font_size=16),
    rule(".button:hover", background="#36465a"),
]


@sketch(size=(640, 380), duration=6, capture_at=2.5)
def meters_function() -> Element:
    time = use_time()

    def reading(name: str) -> float:
        if name == "Tape" and SILENCE[0] <= time() < SILENCE[1]:
            raise LookupError("no reading from the tape")
        _, speed, reach = NEEDLES[name]
        return reach * (0.5 - 0.5 * sin(2 * pi * speed * time() + reach))

    def meter(name: str) -> Element:
        colour, *_ = NEEDLES[name]

        def scale(graphics: Graphics):
            graphics.no_stroke()
            for step in range(24):
                graphics.fill(colour if step < 24 * reading(name) else "#2b3743")
                graphics.rect(10 * step, 0, 6, 36)

        return column(
            row(text(name), text(computed(lambda: f"{100 * reading(name):.0f}"), classes="reading")),
            canvas(scale, width=WIDTH - 32, height=36),
            classes="meter",
        )

    def broken(name: str, error: Exception, try_again: Callable[[], None]) -> Element:
        return column(text(name), text(str(error), classes="why"), box("Try again", on_click=try_again, classes="button"),
                      classes="meter failed")

    return box(
        text("Meters", classes="title"),
        row(each([*NEEDLES], lambda name: error_boundary(
            lambda: meter(name), lambda error, try_again: broken(name, error, try_again))), classes="meters"),
        stylesheet=STYLESHEET,
    )
