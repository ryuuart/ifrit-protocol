"""Two sides of a record that fold open and shut: lists with an empty state, equal tracks, live numbers and a row that fails.

What is on each side is a signal that holds names, and another list every
second. A row counts from the start of its track and has its number from the
place it has in the list, so another order runs nothing again: the numbers
change and the rows slide. "Interlude" is on side A twice, and each of the
two is a row with a time of its own. Side B has nothing at first, and says so.

"Untitled" has no length in LENGTHS, so the component of its row raises. Its
place stays empty and the others go on; watch the sketch, and the line is named
for as long as the track is listed. Side A folds shut and its list
changes meanwhile; as it opens, the rows that stayed have gone on.

EDIT THESE FIRST
  SIDES — what is on either side in each second, and which is open.
  LENGTHS — how long each track is, in seconds. Give "Untitled" one and save.
"""

from typing import NamedTuple

from sigil import Frame, sketch, use_frame
from sigil.elements import Element, box, column, row, rule, text, var
from sigil.signals import Readable, computed, each, signal, when

HEIGHT = 48


class Sides(NamedTuple):
    a: list[str]
    b: list[str]
    a_is_open: bool = True
    b_is_open: bool = True


#: What there is in each second, from the first on, and then over again.
SIDES = [
    Sides(["Drift", "Interlude", "Ember", "Interlude"], []),
    Sides(["Interlude", "Ember", "Drift", "Interlude"], ["Halo"]),
    Sides(["Interlude", "Ember", "Untitled", "Drift", "Interlude"], ["Halo", "Tide", "Halo"]),
    Sides(["Interlude", "Ember", "Untitled", "Drift", "Interlude"], ["Tide", "Halo"], a_is_open=False),
    Sides(["Drift", "Ember", "Interlude"], ["Tide", "Halo", "Signal"], a_is_open=False),
    Sides(["Drift", "Ember", "Interlude"], []),
]

#: How long each track is, in seconds.
LENGTHS = {"Drift": 6, "Interlude": 4, "Ember": 5, "Halo": 4, "Tide": 7, "Signal": 5}

SHUT = dict(height=0, opacity=0)
STYLESHEET = [
    rule(":root", background="#0f151c", color="#e6edf3", padding=36, gap=24, font_size=18,
         variables=dict(faint="#7d8894", line="#26313d", played="#7ee0c5")),
    rule(".side", width=272, gap=12),
    rule(".heading", gap=12, align_items="center", font_size=22, font_weight=600),
    rule(".arrow", width=10, height=10, border_right=(2, "solid", var("faint")), border_bottom=(2, "solid", var("faint")),
         rotate="-45deg", transition="rotate 300ms ease-out"),
    rule(".arrow.open", rotate="45deg"),
    rule(".count", margin_left="auto", font_size=18, font_weight=400, color=var("faint")),
    rule(".fold", position="relative", overflow="hidden", transition="height 350ms ease-out, opacity 350ms ease-out",
         starting_style=SHUT, ending_style=SHUT),
    rule(".slot", position="absolute", left=0, width=272, height=HEIGHT - 8, border=(1, "dashed", var("line")), border_radius=8),
    rule(".track", position="absolute", left=0, width=272, height=HEIGHT - 8, padding_left=16, padding_right=16, gap=14,
         align_items="center", background="#1a232d", border_radius=8, overflow="hidden",
         transition="translate 350ms ease-out, opacity 350ms", starting_style=dict(opacity=0),
         ending_style=dict(opacity=0, translate_x=48)),
    rule(".number", width=16, color=var("faint")),
    rule(".time", margin_left="auto", color=var("faint")),
    rule(".played", position="absolute", left=0, bottom=0, height=2, background=var("played")),
    rule(".nothing", position="absolute", left=16, top=9, color=var("faint"), transition="opacity 350ms",
         starting_style=dict(opacity=0), ending_style=dict(opacity=0)),
]


def fold(title: str, count: Readable[int], is_open: Readable[bool], *children: Element | Readable) -> Element:
    """A heading over what is there while it is open."""
    height = computed(lambda: HEIGHT * max(count(), 1))
    return column(
        row(box(classes=["arrow", {"open": is_open}]), title, text(count, classes="count"), classes="heading"),
        when(is_open, lambda: box(*children, classes="fold", height=height)),
        classes="side",
    )


def slot(place: int) -> Element:
    return box(classes="slot", top=HEIGHT * place)


def track(name: str, place: Readable[int]) -> Element:
    length, played = LENGTHS[name], signal(0.0)

    @use_frame
    def play(frame: Frame):
        played.set(min(played() + frame.delta, length))

    return row(
        text(computed(lambda: str(place() + 1)), classes="number"), name,
        text(computed(lambda: f"{played():.1f} of {length} s"), classes="time"),
        box(classes="played", width=computed(lambda: f"{100 * played() / length:.2f}%")),
        classes="track", translate_y=computed(lambda: HEIGHT * place()),
    )


@sketch(size=(640, 380), duration=6, capture_at=2.6)
def fold_function() -> Element:
    now = signal(SIDES[0])

    @use_frame
    def turn_over(frame: Frame):
        now.set(SIDES[int(frame.time) % len(SIDES)])

    def side(title: str, names: Readable[list[str]], is_open: Readable[bool]) -> Element:
        count = computed(lambda: len(names()))
        return fold(
            title, count, is_open,
            each(computed(lambda: range(count())), slot),
            each(names, track, fallback=lambda: text("Nothing on this side", classes="nothing")),
        )

    return row(
        side("Side A", computed(lambda: now().a), computed(lambda: now().a_is_open)),
        side("Side B", computed(lambda: now().b), computed(lambda: now().b_is_open)),
        stylesheet=STYLESHEET,
    )
