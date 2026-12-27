"""One that stays: four elements that are told once where to be next, each at five moments of the way and then live."""

from sigil import Frame, kit, use_frame
from sigil.elements import Element, Tree, box, canvas, text
from sigil.signals import computed, signal

from entrances.drawing import ASH, FAINT, INK, PALE, STILL, WARM

MOMENTS = (0.0, 0.1, 0.2, 0.3, 0.6)
WIDE, HIGH = 268, 34                            # of the room that each has
EVERY = 1.5                                     # what is live is told to go, or to come back, as often as this
SEEN = 0.2                                      # seconds after it is told, when the still is taken

MARKS = 5                                       # places the pointer can be told to stand at


def told(there, after, before):
    """What a declaration is given: one value or the other, and no way between them."""
    return computed(lambda: after if there() else before)


def level(there, color: str) -> Element:
    """What is stretched, and what is beside it."""
    grows = box(width=told(there, 200, 60), height=20, background=told(there, color, FAINT), border_radius=told(there, 10, 0),
               transition="width 600ms, background 600ms, border_radius 600ms", transition_timing_function="cubic-out")
    return box(grows, box(width=40, height=20, background=PALE), flex_direction="row", gap=8)


def lamp(there, color: str) -> Element:
    return box(width=WIDE, height=20, background=told(there, color, PALE), transition="background 600ms steps(4)")


def turned(there, color: str) -> Element:
    """What turns, between two that would be pushed if it took more room."""
    beside = dict(width=70, height=20, background=PALE)
    return box(box(**beside), box(width=32, height=12, background=color, rotate=told(there, "90deg", "0deg"), transition="rotate 600ms cubic-out"), box(**beside),
               flex_direction="row", gap=8, height=HIGH, align_items="center")


def pointer(there, color: str) -> Element:
    """A line that points at one of some names, and is told of no other thing than how far along it is to be."""
    names = [text(name, width=WIDE / MARKS, font_size=10, color=ASH) for name in ("one", "two", "three", "four", "five")]
    return box(box(*names, flex_direction="row"), box(width=WIDE / MARKS - 8, height=3, background=color, translate_x=told(there, 3 * WIDE / MARKS, 0), transition="translate_x 600ms back-out"), gap=3)


STAY = {
    "A width, a colour, its corners": (level, 'width=200 if there else 60\ntransition="width 600ms, background …, …"', "Three words on one clock. It takes room as it goes, and what is beside it is pushed."),
    "A colour, by steps": (lamp, 'background=red if there else grey\ntransition="background 600ms steps(4)"', "Three colours on the way and no more, as on a board of lamps."),
    "A turn": (turned, 'rotate="90deg" if there else 0\ntransition="rotate 600ms cubic-out"', "The room it has is that of before. What is beside it is not pushed."),
    "Where it is to stand": (pointer, 'translate_x=place * 53.6\ntransition="translate_x 600ms back-out"', "It goes past and comes back. Nobody told it where it was."),
}


def on_the_way(thing) -> list:
    """The thing at the five moments, told at 9 s of a clock of its own."""
    tree = Tree(WIDE, HIGH, stylesheet=kit.STYLESHEET, overflow="hidden")
    there = signal(False)
    tree.render(thing(there, INK))
    for time in (0.0, 9.0):
        tree.update(time)
    there.set(True)
    pictures = []
    for moment in MOMENTS:
        tree.update(9 + moment)
        pictures.append(tree.paint())
    return pictures


def stays():
    there = signal(False)

    @use_frame
    def turn(frame: Frame):
        there.set(int((frame.time - STILL + SEEN) // EVERY) % 2 == 0)

    def one(name: str):
        thing, code, says = STAY[name]
        lines = []
        for moment, picture in zip(MOMENTS, on_the_way(thing)):
            lines += [text(f"{moment:g} s", classes="caption"), canvas(lambda pen, picture=picture: pen.draw(picture), width=WIDE, height=HIGH)]
        lines += [text("Live", font_size=11, font_weight=700, color=WARM), box(thing(there, WARM), width=WIDE, height=HIGH, overflow="hidden")]
        return kit.figure(box(*lines, display="grid", grid_template_columns=f"minmax(0px, 1fr) {WIDE}px", align_items="flex-start", row_gap=2), label=name, code=code, caption=says)
    return kit.comparison(*map(one, STAY))
