"""A list of tracks that grows as it plays, to be edited while it does: a save keeps every track there is.

A track is recorded every second, until there are six. Its name is counted
in a plain variable, and so is the time each has been on; the bar under its
name follows a signal of its own. Play it with
`python -m sigil watch sketches/tracks_function.py`, wait for a few tracks,
and save an edit: another colour of the rows, another way the bars move. The
tracks are still there, each with the time it had, and the next one has the
next number. A restart begins with two. The track under the pointer is
lighter, by a rule of the stylesheet that names `:hover`.

EDIT THESE FIRST
  INKS — the colour of each bar, in turn.
  STYLESHEET — the ground, the rows and how they come.
  tracks, in follow() — how the level of a track moves.
"""

from math import sin

from sigil import Frame, sketch, use_frame
from sigil.elements import Element, box, column, row, rule, text, var
from sigil.signals import Readable, computed, each, signal

INKS = ["#61d9cc", "#efb87e", "#c4a7ff"]

#: How many tracks there are at most, and the seconds from one to the next.
MOST, EVERY = 6, 1.0

STYLESHEET = [
    rule(":root", background="#101820", color="#e6edf3", padding=40, gap=10, font_size=17, variables=dict(faint="#8b98a5")),
    rule(".title", font_size=26, font_weight=600, margin_bottom=8),
    rule(".track", height=52, padding=(0, 16), gap=16, background="#1a2733", border_radius=8, align_items="center",
         transition="opacity 300ms ease-out, translate 300ms ease-out", starting_style=dict(opacity=0, translate_x=-24)),
    rule(".track:hover", background="#2b4052"),
    rule(".name", width=90),
    rule(".time", width=60, text_align="right", color=var("faint")),
    rule(".meter", flex_grow=1, height=6, border_radius=3, background="#0b1117"),
    rule(".bar", height=6, border_radius=3),
]


@sketch(size=(480, 500), capture_at=5)
def tracks_function() -> Element:
    names = signal(["Drums", "Bass"])
    made = 0
    since = 0.0

    @use_frame
    def record(frame: Frame):
        nonlocal made, since
        since += frame.delta
        if since >= EVERY and len(names()) < MOST:
            made, since = made + 1, 0.0
            names.set([*names(), f"Track {made}"])

    def track(name: str, place: Readable[int]) -> Element:
        time, level = signal(0.0), signal(0.0)

        @use_frame
        def follow(frame: Frame):
            time.set(time() + frame.delta)
            level.set(0.5 + 0.4 * sin(3 * time() + place()))

        bar = box(classes="bar", background=INKS[place.peek() % len(INKS)], width=computed(lambda: f"{100 * level():.1f}%"))
        return row(text(name, classes="name"), box(bar, classes="meter"),
                   text(computed(lambda: f"{time():.1f} s"), classes="time"), classes="track")

    return column(
        text(computed(lambda: f"{len(names())} tracks"), classes="title"),
        each(names, track),
        stylesheet=STYLESHEET,
    )
