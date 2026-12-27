"""The controls, once, before anybody dresses them: what a button, a tick, a slider or a scroll bar is, and what states it has.

A control is an element that carries numbers from 0 to 1: how far the
pointer is ``over`` it, how far it is held ``down``, how far the keyboard
has it (``focus``), how far it is the chosen one of its kind (``live``),
how far it is unavailable (``off``), and where a slider stands (``share``).
Its rule says how fast each of them moves, and a finish reads them. Nothing
here knows a colour or a material.

A pointer and the stand-in for one call the same functions, so what the
stand-in shows is what a hand would do.

The fields and the buttons of a window are its stops. One of them has the
keyboard: a field that has it takes what is typed, and a button that has it is
pressed by the space bar. Tab gives it to the next, and Return presses the
default, whichever has it.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

from sigil.elements import PAINT, Element, Kind, box, paint, row, text
from sigil.signals import computed, signal, untrack

from interface_gloss.lights import laid


class Control(Kind):
    name = "control"
    layout = {"position": "relative", "align_items": "center", "justify_content": "center", "flex_shrink": 0}
    declares = PAINT | {"over", "down", "focus", "live", "off", "share", "turn", "near"}


CONTROL = Control()

# The six states every chrome shows, held still: the word on each names it, and the numbers are what it is.
STATES = {
    "Rest": {}, "Over": {"over": 1}, "Held": {"over": 1, "down": 1}, "Default": {"live": 1}, "Keys": {"focus": 1}, "Off": {"off": 1},
}


@dataclass
class Hand:
    """What a control does when a pointer comes, goes, presses, moves while it presses, and lets go."""
    enter: Callable = lambda: None
    leave: Callable = lambda: None
    press: Callable = lambda x, y: None
    hover: Callable = lambda along: None                    # how far from its left side the pointer is
    move: Callable = lambda x, y, dx, dy: None
    release: Callable = lambda: None


@dataclass
class Stop:
    """A thing the keyboard can be given to: what a key does to it as it goes down and as it comes up, and whether Return is its."""
    down: Callable
    up: Callable = lambda name: None
    default: bool = False


@dataclass
class Dress:
    """A chrome: the paint of each part, and its lettering."""
    finishes: dict                                          # a part's name, and the steps it is painted by
    type: dict = field(default_factory=dict)                # the face of its words, for what is laid outside the window
    heavy: int = 700                                        # the weight of the words there that stand out
    height: float = 30
    gap: float = 8
    knob: tuple = (22, 27)                                  # the thumb of a slider
    box: float = 21                                         # a tick and a round choice
    track: tuple = (22, 18)                                 # how wide a scroll bar is, and how high a progress bar
    mark: Callable = None                                   # draws the tick and the dot
    touched: Callable = lambda: None                        # what else a press does: it brings the window to the front
    hands: dict = field(default_factory=dict)               # the element, and the hand that works it
    stops: list = field(default_factory=list)               # what the keyboard can be given to, in the order Tab goes
    at: object = field(default_factory=lambda: signal(None))    # the place in that list of the one that has it

    def stop(self, stop: Stop, has: bool = False) -> int:
        self.stops.append(stop)
        if has:
            self.at.set(len(self.stops) - 1)
        return len(self.stops) - 1

    def key(self, name: str, pressed: bool):
        """What a key does in this window, which is the one in front."""
        at = self.at.peek()
        if name == "Tab":
            if pressed:
                self.at.set(0 if at is None else (at + 1) % len(self.stops))
        elif name == "Enter":
            for stop in self.stops:
                if stop.default:
                    (stop.down if pressed else stop.up)(" ")
        elif at is not None:
            (self.stops[at].down if pressed else self.stops[at].up)(name)


def hears(element: Element, hand: Hand, dress: Dress) -> Element:
    """Has a pointer work an element by a hand, and ends each event there, so that nothing behind it is lit or pressed."""
    dress.hands[element] = hand

    def press(event):
        event.stop_propagation()
        event.set_pointer_capture()
        dress.touched()
        hand.press(event.x, event.y)

    def move(event):
        event.stop_propagation()
        hand.hover(element.to_local(event.x, event.y)[0])
        if event.has_pointer_capture():
            # A button that is held comes up as the pointer leaves it, and goes down again as it comes back.
            (hand.enter if element.contains_point(event.x, event.y) else hand.leave)()
            hand.move(event.x, event.y, event.movement_x, event.movement_y)

    def enter(event):
        event.stop_propagation()
        hand.enter()

    element.on_pointer_enter, element.on_pointer_leave = enter, lambda: hand.leave()
    element.on_pointer_down, element.on_pointer_move = press, move
    element.on_pointer_up = lambda event: (event.stop_propagation(), hand.release())
    return element


def part(dress: Dress, role: str, *children, classes=(), after=(), **declared) -> Element:
    """A piece of the interface in the finish its role has."""
    return Element(CONTROL, list(children), classes=[role, *classes], paint=[*dress.finishes.get(role, ()), paint.content, *after],
                   **declared)


SLIP = """
fn coat(p: vec2<f32>) -> vec4<f32> {
    let e = boxed(p, params.box, params.corners);
    let paper = mix(params.head.rgb, params.foot.rgb, p.y / params.box.y);
    let color = mix(params.line.rgb, paper, within(e.away - 1.0));
    let low = boxed(p - vec2(2.0, 4.0), params.box, params.corners).away;
    return over(ink(color, within(e.away)), ink(vec3(0.0, 0.02, 0.05), 0.42 * shaded(low, 7.0)));
}
"""


def slip(head: str, foot: str, line: str, corners: float):
    """The paper of a tooltip, which lies over everything: the one thing that each of these chromes drew flat."""
    return laid(SLIP, margin=14, corners=float(corners), head=head, foot=foot, line=line)


def lit():
    """The two signals of a thing that is come over and pressed, and the hand that writes them."""
    over, down = signal(0), signal(0)
    return over, down, Hand(enter=lambda: over.set(1), leave=lambda: over.set(0),
                            press=lambda x, y: down.set(1), release=lambda: down.set(0))


def specimen(dress: Dress, word: str, width: float, **declared) -> Element:
    """A button held in one of the states."""
    return part(dress, "button", text(word, classes="word"), classes=["off"] if word == "Off" else (), width=width, height=dress.height,
                pointer_events="none", **STATES[word], **declared)


def specimens(dress: Dress, width: float, words=tuple(STATES), **declared) -> Element:
    return row(*(specimen(dress, word, width) for word in words), **{"gap": dress.gap, **declared})


def button(dress: Dress, word: str, width: float, pressed=None, default=False, on_click=lambda: None, role: str = "button", **declared) -> Element:
    """A button that works. ``pressed`` is shared by those beside it: while one of them is held the default is not lit.

    ``default`` is whether it is the one that Return presses, or a function that says whether it is lit.
    """
    pressed = signal(None) if pressed is None else pressed
    over, down, hand = lit()
    near = signal(0.0)
    hand.hover = near.set

    def press(x, y):
        down.set(1)
        pressed.set(word)

    def release():
        if over.peek():
            on_click()
        down.set(0)
        pressed.set(None)

    hand.press, hand.release = press, release
    at = None
    if role == "button":
        def type_up(name):
            if name == " " and down.peek():
                over.set(1)
                release()
                over.set(0)

        at = dress.stop(Stop(down=lambda name: name == " " and press(0, 0), up=type_up, default=default is True))
    live = computed(lambda: float((default() if callable(default) else default) and pressed() is None))
    label = text(word, classes="word") if isinstance(word, str) else word
    return hears(part(dress, role, label, width=width, **{"height": dress.height, **declared}, over=over, down=down, live=live, near=near,
                      focus=computed(lambda: float(at is not None and dress.at() == at))), hand, dress)


def tick(dress: Dress, word: str, ticked=None, role: str = "tick", chosen=None, turned=None) -> Element:
    """A box that shows whether ``ticked`` or, with ``chosen``, one of a round of choices of which one is taken.

    ``turned`` is told what a press asks for, where that is something else than writing the signal.
    """
    over, down, hand = lit()
    live = computed(lambda: float(ticked() if chosen is None else chosen() == word))
    turned = turned or (ticked.set if chosen is None else chosen.set)
    hand.release = lambda: (down.set(0), over.peek() and turned(not untrack(ticked) if chosen is None else word))
    mark = part(dress, role, width=dress.box, height=dress.box, over=over, down=down, live=live, after=[dress.mark(role)])
    return hears(row(mark, text(word), gap=8, align_items="center"), hand, dress)


def slider(dress: Dress, width: float, value) -> Element:
    """A groove and the thumb that runs in it."""
    over, down, hand = lit()
    wide, high = dress.knob
    run = width - wide
    hand.move = lambda x, y, dx, dy: value.set(min(max(value.peek() + dx / run, 0.0), 1.0))
    thumb = part(dress, "thumb", position="absolute", left=0, top=0, width=wide, height=high, over=over, down=down,
                 translate_x=computed(lambda: round(2 * run * value()) / 2))
    return box(part(dress, "groove", position="absolute", left=wide / 2 - 4, top=high / 2 - 4, width=run + 8, height=8, share=value),
               hears(thumb, hand, dress), position="relative", width=width, height=high, flex_shrink=0)


def scroller(dress: Dress, height: float, shown: float, value) -> Element:
    """A scroll bar whose thumb is as long as the share that is shown."""
    over, down, hand = lit()
    wide = dress.track[0]
    run = height * (1 - shown)
    hand.move = lambda x, y, dx, dy: value.set(min(max(value.peek() + dy / run, 0.0), 1.0))
    thumb = part(dress, "scroll", position="absolute", left=0, top=0, width=wide, height=height * shown, over=over, down=down,
                 translate_y=computed(lambda: round(2 * run * value()) / 2))
    return box(part(dress, "rail", position="absolute", inset=0), hears(thumb, hand, dress),
               position="relative", width=wide, height=height, flex_shrink=0)


def progress(dress: Dress, width: float, share, turn) -> Element:
    return part(dress, "progress", width=width, height=dress.track[1], share=share, turn=turn)


def tabs(dress: Dress, words, width: float, chosen, height: float = 32, **declared) -> Element:
    """A row of tabs, of which one is in front. ``corners`` of a tab are for its finish to say: it is told whether it is an end."""
    def one(place, word):
        over, down, hand = lit()
        hand.release = lambda: (down.set(0), over.peek() and chosen.set(word))
        return hears(part(dress, "tab", text(word, classes="word"), classes=["first"] if place == 0 else ["last"] if place == len(words) - 1 else (),
                          width=width, height=height, over=over, down=down, live=computed(lambda: float(chosen() == word)),
                          share=place / max(len(words) - 1, 1)), hand, dress)

    return row(*(one(place, word) for place, word in enumerate(words)), **declared)


def entry(dress: Dress, words, width: float, time, has: bool = False, height: float = 32, **declared) -> Element:
    """A field that is typed in, with its caret at the end of the words while it has the keyboard."""
    def typed(name):
        if name == "Backspace":
            words.set(words.peek()[:-1])
        elif len(name) == 1 and len(words.peek()) < width / 9:
            words.set(words.peek() + name)

    at = dress.stop(Stop(down=typed), has)
    has_it = computed(lambda: float(dress.at() == at))
    caret = box(width=1.5, height=19, margin_left=1, background="currentcolor", opacity=computed(lambda: has_it() * float(time() % 1.06 < 0.62)))
    return hears(part(dress, "field", text(words, white_space="pre"), caret, width=width, height=height, focus=has_it, justify_content="flex-start",
                      flex_direction="row", padding=(0, 9), **declared), Hand(press=lambda x, y: dress.at.set(at)), dress)


def tooltip(dress: Dress, *words, **declared) -> Element:
    """A tooltip in the paper and the letters of its chrome."""
    return part(dress, "tip", box(*words, gap=1), pointer_events="none", font_family=dress.type["font_family"], **{"padding": (5, 9), "position": "absolute", "align_items": "flex-start", **declared})
