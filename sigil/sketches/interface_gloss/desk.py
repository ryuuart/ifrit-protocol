"""The desktop: where each window stands, which is in front, and the pointer that works them when nobody else does."""

from collections.abc import Callable
from math import cos, pi

from sigil import Frame, Graphics, Path, use_frame
from sigil.elements import Element, canvas
from sigil.signals import computed, signal

from interface_gloss.controls import Dress, Hand, hears, part

WIDTH, HEIGHT = 1440, 3698
FLOOR = 1846                                    # the windows stay above the workbench


class Window:
    """A window's place, in whole units, and whether it is awake: the front one is, and all are until one is chosen."""

    def __init__(self, desk: "Desk", name: str, x: float, y: float, width: float, height: float):
        self.desk, self.name, self.width, self.height = desk, name, width, height
        self.at = signal((x, y))
        self.x, self.y = computed(lambda: round(self.at()[0])), computed(lambda: round(self.at()[1]))
        self.z = computed(lambda: desk.order().index(name) + 1)

    def awake(self, placed=None) -> float:
        return float(self.desk.chosen() in (None, self.name))

    def corner(self) -> tuple[float, float]:
        return self.x(), self.y()

    def raised(self):
        order = self.desk.order.peek()
        if order[-1] != self.name:
            self.desk.order.set((*(name for name in order if name != self.name), self.name))
        self.desk.chosen.set(self.name)

    def carried(self, x, y, dx, dy):
        """Moves with the pointer, and stays on the desktop, since glass is told its place by the screen's own edges."""
        left, top = self.at.peek()
        self.at.set((min(max(left + dx, 24), WIDTH - self.width - 24), min(max(top + dy, 24), FLOOR - self.height)))

    def opened(self, dress: Dress, bar: Element | None, *children, **declared) -> Element:
        """The window itself. It is held by its bar, or anywhere where it has none, and hides what lies under it from the pointer."""
        dress.touched = self.raised
        self.desk.dresses[self.name] = dress
        hold = Hand(move=self.carried)
        shown = part(dress, "window", *([] if bar is None else [bar]), *children, position="absolute", left=self.x, top=self.y, width=self.width,
                     height=self.height, z_index=self.z, flex_direction="column", align_items="stretch", justify_content="flex-start", **declared)
        if bar is not None:
            hears(bar, hold, dress)
        self.held = bar or shown
        return hears(shown, Hand() if bar is not None else hold, dress)


class Desk:
    """What the windows share: which lies over which, the one that is in use, and what the sea has for its bed."""

    def __init__(self, order: tuple):
        self.order, self.chosen, self.bed = signal(order), signal(None), signal("Sand")
        self.dresses = {}

    def key(self, name: str, pressed: bool):
        """The keys go to the window in use, and to none until one is."""
        if self.chosen.peek():
            self.dresses[self.chosen.peek()].key(name, pressed)


def arrow(pen: Graphics):
    """The arrow of a pointer, black with a white edge."""
    pen.stroke("white")
    pen.stroke_width(2.4)
    pen.stroke_linejoin("miter")
    pen.fill("black")
    pen.path(Path.polygon([(2, 2), (2, 24), (7.4, 19), (11, 27.6), (15, 25.8), (11.4, 17.6), (18.6, 17.4)]))


def stand_in(desk: Desk, acts: list, hands: Callable) -> Element:
    """A pointer that goes through ``acts`` over and over while no other is on the page.

    An act is ``(seconds, thing, across, down)``, to go to a place of a thing, or
    ``(seconds, "hold", dx, dy)``, to press where it is and be moved by so much
    with the button held. It works the same hands as a pointer does.
    """
    whole = sum(act[0] for act in acts)
    at, shown = signal((760.0, 700.0)), signal(1.0)
    state = {"over": None, "held": None, "from": (760.0, 700.0), "act": None, "last": (760.0, 700.0)}
    cursor = canvas(arrow, position="absolute", left=computed(lambda: at()[0]), top=computed(lambda: at()[1]), width=30, height=34,
                    pointer_events="none", z_index=90, opacity=shown)

    def let_go():
        if state["held"]:
            state["held"].release()
            state["held"] = None

    @use_frame
    def wander(frame: Frame):
        if frame.pointer.inside:
            if state["over"]:
                let_go()
                state["over"].leave()
            state.update(over=None, act=None)
            shown.set(0.0)
            return
        shown.set(1.0)
        time, index = frame.time % whole, 0
        while time >= acts[index][0]:
            time, index = time - acts[index][0], index + 1
        seconds, what, across, down = acts[index]
        share = 0.5 - 0.5 * cos(pi * min(time / seconds, 1.0))
        if index != state["act"]:
            let_go()
            state.update(act=index, last=at.peek())
            state["from"] = at.peek()
            if what == "hold" and state["over"]:
                state["held"] = state["over"]
                state["held"].press(*at.peek())
            elif what != "hold":
                desk.chosen.set(None)
        x0, y0 = state["from"]
        if what == "hold":
            goal = x0 + across, y0 + down
        else:
            spot = what.bounds
            goal = spot.x + across * spot.width, spot.y + down * spot.height
        here = x0 + (goal[0] - x0) * share, y0 + (goal[1] - y0) * share
        at.set(here)
        (x, y), (before_x, before_y) = here, state["last"]
        if state["held"]:
            state["held"].move(x, y, x - before_x, y - before_y)
        elif what != "hold":
            # What it goes to is what it is over, once it is there; what it passes on the way it does not light.
            hand = hands(what) if what.contains_point(x, y) else None
            if hand is not state["over"]:
                if state["over"]:
                    state["over"].leave()
                if hand:
                    hand.enter()
                state["over"] = hand
            if hand:
                hand.hover(what.to_local(x, y)[0])
        state["last"] = here

    return cursor
