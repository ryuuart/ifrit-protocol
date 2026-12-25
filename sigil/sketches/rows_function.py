"""A list whose rows come, go and change places by the clock, each a component that runs once and turns its own mark.

What is on duty is a signal that holds names, and another list every
second. A name that is new has its row made. One that is gone has its row
step aside and fade from the place it had, and while it does its mark stands
still. Altair is back before it has faded and goes on with the turns it had;
Vega comes back later, to a row that begins at none. A change of order
disturbs neither: a row is told its new place, and slides there.

EDIT THESE FIRST
  WATCHES — who is on duty in each second.
  STARS — the colour of each, and how quickly its mark turns.
"""

from sigil import Frame, sketch, use_frame
from sigil.elements import Element, box, row, rule, text, var
from sigil.signals import Readable, computed, each, signal

HEIGHT = 48

#: Who is on duty in each second, from the first on, and then over again.
WATCHES = [
    ["Vega", "Altair", "Deneb"],
    ["Vega", "Altair", "Deneb", "Mira"],
    ["Mira", "Vega", "Deneb"],
    ["Mira", "Rigel", "Deneb", "Vega", "Altair"],
    ["Altair", "Rigel", "Mira"],
    [],
]

#: The colour of each star, and how many turns a second it makes.
STARS = {
    "Vega": ("#9cc9ff", 0.25), "Altair": ("#e6edf3", 0.5), "Deneb": ("#7ee0c5", 0.75),
    "Mira": ("#ff9d7a", 1.0), "Rigel": ("#c4a7ff", 1.5),
}

STYLESHEET = [
    rule(":root", background="#0f151c", color="#e6edf3", padding=36, gap=20, font_size=18, variables=dict(faint="#7d8894")),
    rule(".title", font_size=26, font_weight=600),
    rule(".star", position="absolute", left=0, width=280, height=HEIGHT - 8, padding_left=16, padding_right=16, gap=16,
         align_items="center", background="#1a232d", border_radius=8, transition="translate 350ms ease-out, opacity 1400ms",
         starting_style=dict(opacity=0), ending_style=dict(opacity=0, translate_x=296)),
    rule(".mark", width=18, height=18, border_radius=3),
    rule(".turns", margin_left="auto", color=var("faint")),
    rule(".nobody", color=var("faint"), transition="opacity 400ms", starting_style=dict(opacity=0), ending_style=dict(opacity=0)),
]


@sketch(size=(640, 380), duration=6, capture_at=2.5)
def rows_function() -> Element:
    names = signal(WATCHES[0])

    @use_frame
    def relieve(frame: Frame):
        names.set(WATCHES[int(frame.time) % len(WATCHES)])

    def star(name: str, place: Readable[int]) -> Element:
        colour, speed = STARS[name]
        mark, turns = box(classes="mark", background=colour), signal(0.0)

        @use_frame
        def turn(frame: Frame):
            turns.set(turns() + speed * frame.delta)
            mark.rotate = 360 * turns()

        return row(
            mark, text(name), text(computed(lambda: f"{turns():.2f} turns"), classes="turns"),
            classes="star", translate_y=computed(lambda: HEIGHT * place()),
        )

    return box(
        text(computed(lambda: f"On watch: {len(names())}"), classes="title"),
        box(each(names, star, fallback=lambda: text("Nobody", classes="nobody")), position="relative", flex_grow=1),
        stylesheet=STYLESHEET,
    )
