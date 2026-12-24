"""Day and night: one signal lays a second stylesheet over the page and takes it away again.

The page is described once, and no element of it knows which it is. NIGHT is
a set of rules that stands after DAY's while the signal is true, so the whole
frame takes them, each element by the transition it states. The background
fades and the sun moves over; the words change at once, since a colour that
is inherited would have everything it reaches stated in every frame of its
change.

Press to turn the one into the other. Left alone it turns by itself.

EDIT THESE FIRST
  DAY, NIGHT — what the page looks like by each. NIGHT says only what is another.
  EVERY — how many seconds each lasts.
"""

from sigil import Context, sketch
from sigil.elements import box, row, rule, text
from sigil.signals import computed, signal

EVERY = 4
HOURS = [("06:40", "First ferry", "The deck is wet"), ("12:15", "Market boat", "Bring a basket"),
         ("21:50", "Last ferry", "The lamps are lit")]

DAY = [
    rule(":root", background="#f3e7d3", color="#2b2a33", font_family="system-ui", padding=56,
         justify_content="space-between", transition="background 900ms ease-in-out"),
    rule(".disc", position="absolute", left=700, top=56, width=132, height=132, border_radius=66, background="#ee8a4a",
         transition="900ms ease-in-out"),
    rule(".title", font_size=64, font_weight=700, letter_spacing=-1.5),
    rule(".card", flex_grow=1, flex_basis=0, padding=20, gap=6, border_radius=14, background="#fffaf0",
         transition="background 900ms ease-in-out"),
    rule(".hour", font_size=26, font_weight=600),
    rule(".note", font_size=14, color="#8a7f70"),
]
NIGHT = [
    rule(":root", background="#0d1424", color="#dfe6f5"),
    rule(".disc", translate_x=-96, translate_y=18, scale=0.62, background="#e8ecf7"),
    rule(".card", background="#18233b"),
    rule(".note", color="#7f8db0"),
]


@sketch(size=(900, 420), capture_at=6.0)
class DayAndNight:
    context: Context

    def setup(self):
        self.is_night, self.turned = signal(False), 0.0
        return box(
            box(classes="disc"),
            text("Harbour", classes="title"),
            row((box(text(hour, classes="hour"), text(boat), text(note, classes="note"), classes="card")
                 for hour, boat, note in HOURS), gap=16),
            height="100%",
            stylesheet=[DAY, computed(lambda: NIGHT if self.is_night() else None)],
        )

    def update(self):
        now = self.context.clock.time
        if self.context.pointer.just_pressed or now - self.turned >= EVERY:
            self.is_night.set(not self.is_night())
            self.turned = now
