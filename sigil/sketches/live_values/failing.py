"""A circuit that fails: the same three signals with one lamp that has no volts, by where that is raised and what is round it."""

from collections.abc import Callable
from math import radians, sin

from sigil import Graphics, Image, effect, kit, use_frame, use_time
from sigil.elements import Element, box, canvas, grid, image, row, rule, text
from sigil.signals import Readable, computed, error_boundary, signal
from sigil.testing import Mounted, mount

INK, RED, ASH, HAIR, CELL = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "ash", "rule", "cell"))
GREEN = "#2f7d55"
WIDE, HIGH, EACH = 226, 100, 62
LIVE, LEAST = 1.4, 0.9                  # the volts at a lamp, and the least it burns with
FAILS, MENDED, ASKED, ROUND = 2.0, 5.0, 9.0, 14.0       # seconds into a round of the cells that are live

#: Where what a lamp shows is worked out, and what that is written with.
PLACES = {"a drawing": "canvas(lamp)", "a computed": "background=computed(look)", "an effect": "effect(volts, show)",
          "a handler": "on_click=show", "a function of the frame": "use_frame(show)"}
#: What of the panel is in the boundary.
ROUND_WHAT = {"the lamp": "Too little: the lamp is red, and the arm still says clear.", "the signal": "Lamp and arm go to danger. The others work on.",
              "the box": "All three go to danger for one.", None: "The signal is left clear."}

STYLESHEET = [
    rule(".circuit", width=WIDE, height=HIGH, background="#faf8f2", position="relative", overflow="hidden", font_family=kit.SANS, color=INK),
    rule(".post", position="absolute", width=2, background=INK),
    rule(".arm", position="absolute", width=32, height=7, background=INK, transform_origin="100% 50%"),
    rule(".burner", position="absolute", width=11, height=11, border_radius=5.5),
    rule(".says", font_size=8.5, line_height="10px", color=RED, font_weight=600),
    rule(".again", font_size=8.5, line_height="11px", padding=(1, 5), border=(1, "solid", RED), border_radius=3, color=RED, background="#faf8f2"),
    rule(".again:hover", background=RED, color="white"),
    rule(".swing", position="absolute", left=23, top=10, width=2, height=50, background=HAIR, transform_origin="50% 0%"),
    rule(".bob", position="absolute", left=-4, bottom=-5, width=10, height=10, border_radius=5, background=INK),
]


class NoVolts(LookupError):
    pass


def look(volts: float) -> str:
    """The colour of a lamp. With no volts there is none to say."""
    if volts < LEAST:
        raise NoVolts("no volts")
    return GREEN


Asked = Readable[int]               # goes up by one each time somebody presses "Try again" everywhere


def again(try_again: Callable[[], None], asked: Asked, words: str = "Try again") -> Element:
    effect(asked, try_again, defer=True)
    return text(words, classes="again", on_click=try_again)


def lamp(where: str, volts: Readable[float]) -> Element:
    """A lamp whose colour is worked out in one of five places. In each it is ``look`` that is called, and that raises."""
    burner = "burner"
    if where == "a drawing":
        def paint(pen: Graphics):
            pen.no_stroke()
            pen.fill(look(volts()))
            pen.circle(5.5, 5.5, 5.5)

        return canvas(paint, classes=burner, left=38, top=34)
    if where == "a computed":
        return box(classes=burner, left=38, top=34, background=computed(lambda: look(volts())))
    color = signal(GREEN)
    if where == "an effect":
        effect(volts, lambda now: color.set(look(now)))
    if where == "a function of the frame":
        use_frame(lambda _: color.set(look(volts.peek())))
    pressed = {"on_click": lambda: color.set(look(volts.peek()))} if where == "a handler" else {}
    return box(classes=burner, left=38, top=34, background=color, key="lamp", **pressed)


def post(*what: object, angle: float = 40.0, color: str = INK) -> Element:
    """A signal: its post and an arm at that many degrees, and whatever else is on it."""
    return box(box(classes="post", left=36, top=26, height=62), box(classes="arm", left=5, top=30, rotate=radians(angle), background=color), *what,
               position="relative", width=EACH, height=HIGH)


def circuit(where: str, around: str | None, volts: Readable[float], time: Readable[float], asked: Asked) -> Element:
    """Three signals and a pendulum. The middle one fails, and ``around`` says how much of the box is in the boundary with it."""
    def lamp_or_red() -> object:
        if around != "the lamp":
            return lamp(where, volts)

        def red(error: Exception, try_again: Callable[[], None]) -> Element:
            effect(asked, try_again, defer=True)
            return box(box(classes="burner", left=38, top=34, background=RED), box(text(str(error), classes="says"), text("Try again", classes="again", on_click=try_again),
                       position="absolute", left=8, top=58, gap=2, align_items="flex-start", background="#faf8f2"), position="absolute", inset=0)

        return error_boundary(lambda: lamp(where, volts), red)

    def middle() -> object:
        def danger(error: Exception, try_again: Callable[[], None]) -> Element:
            return post(box(classes="burner", left=38, top=34, background=RED), box(text(str(error), classes="says"), again(try_again, asked), position="absolute", left=8, top=58,
                        gap=2, align_items="flex-start", background="#faf8f2"), angle=0, color=RED)

        return error_boundary(lambda: post(lamp_or_red()), danger) if around == "the signal" else post(lamp_or_red())

    def other() -> Element:
        return post(box(classes="burner", left=38, top=34, background=GREEN))

    def whole() -> Element:
        return row(other(), middle(), other(), position="absolute", left=38, top=0, gap=0)

    def all_down(error: Exception, try_again: Callable[[], None]) -> Element:
        lit = [post(box(classes="burner", left=38, top=34, background=RED), angle=0, color=RED) for _ in range(3)]
        return box(row(*lit, gap=0), row(text(f"no box: {error}", classes="says"), again(try_again, asked), position="absolute", left=6, top=62, gap=6, align_items="center",
                   background="#faf8f2", padding=(2, 0)), position="absolute", left=38, top=0)

    swing = box(box(classes="bob"), classes="swing", rotate=computed(lambda: radians(17 * sin(3.4 * time()))))
    return box(swing, error_boundary(whole, all_down) if around == "the box" else whole(), classes="circuit")


# What cannot be had in the sheet itself is had in a sheet of its own, run ahead: with no boundary the whole of a sketch is what fails,
# and a click needs a pointer.

class Trial:
    """The same circuit by itself, that somebody works by hand: the volts go and come back, and a click is a click."""

    def __init__(self, where: str, around: str | None):
        self.volts = signal(LIVE)
        self.where, self.around, self.raised = where, around, 0
        self.swing = None

    def element(self) -> Element:
        time = use_time()
        return kit.stage(circuit(self.where, self.around, self.volts, time, signal(0)), stylesheet=[*STYLESHEET, rule(".stage", padding=0)])

    def step(self, page: Mounted, frames: int) -> None:
        for _ in range(frames):
            try:
                page.advance()
            except (NoVolts, RuntimeError):
                self.raised += 1

    def fail(self, page: Mounted) -> None:
        self.volts.set(0.0)
        if self.where == "a handler":
            try:
                page.click(38 + EACH + 43.5, 39.5)
            except (NoVolts, RuntimeError):
                self.raised += 1


def tried(where: str, around: str | None) -> tuple[Image, str]:
    """A still of a circuit some time after its volts went, and what became of it in words that the run itself bears out."""
    trial = Trial(where, around)
    with mount(lambda: trial.element(), size=(WIDE, HIGH), pixel_ratio=2, fps=30) as page:
        trial.step(page, 15)
        trial.fail(page)
        trial.step(page, 1)
        first = page.image().rgba8()
        trial.step(page, 14)
        last = page.image()
        stops = bytes(first) == bytes(last.rgba8())
    return last, "left clear, and everything stops" if stops else "left clear, and the rest goes on" if around is None else ""


def moments() -> list[tuple[str, Image]]:
    """One circuit from right to wrong and back, with the boundary round the signal."""
    trial, shown = Trial("a computed", "the signal"), []
    with mount(lambda: trial.element(), size=(WIDE, HIGH), pixel_ratio=2, fps=30) as page:
        def show(words: str, frames: int = 5) -> None:
            trial.step(page, frames)
            shown.append((words, page.image()))

        show("clear")
        trial.volts.set(0.0)
        show("the volts are gone: danger")
        page.click(page.find("Try again"))
        show("asked too soon: danger")
        trial.volts.set(LIVE)
        show("the volts are back: still danger")
        page.click(page.find("Try again"))
        show("asked: clear")
    return shown


def cells() -> Element:
    """The five places by the four boundaries. What can fail in the sheet itself does, over and over; the rest are stills."""
    time, volts, asked = use_time(), signal(LIVE), signal(0)

    @use_frame
    def go(frame):
        into = frame.time % ROUND
        volts.set(0.0 if FAILS <= into < MENDED else LIVE)
        asked.set(int((frame.time + ROUND - ASKED) // ROUND))

    made = [box()]
    for around, comes_of_it in ROUND_WHAT.items():
        made.append(box(text(f"round {around}" if around else "none", font_weight=700, font_size=12), text(comes_of_it, font_size=10.5, line_height="13px", color=ASH), gap=2, padding_bottom=4))
    for where, written in PLACES.items():
        made.append(box(text(where, font_size=13, font_weight=700), text(written, font_family=kit.MONO, font_size=9.5, color=ASH), justify_content="center", gap=2))
        for around in ROUND_WHAT:
            if around and where != "a handler":
                made.append(circuit(where, around, volts, time, asked))
            else:
                still, words = tried(where, around)
                made.append(box(image(still, width=WIDE, height=HIGH), text(words, font_size=10.5, font_weight=600, color=RED, position="absolute", left=40, bottom=1, background="#faf8f2") if words else None,
                                text("still", font_size=9, color=ASH, position="absolute", right=5, top=4), position="relative", width=WIDE, height=HIGH))
    return grid(*made, grid_template_columns=f"1fr repeat(4, {WIDE}px)", gap=10, row_gap=8)


def in_time() -> Element:
    return row(*(box(image(still, width=WIDE, height=HIGH), text(words, font_size=11, color=INK), gap=6) for words, still in moments()), justify_content="space-between")


def one_for_three() -> tuple[Element, Element]:
    """Three signals that read one value which fails, each with a boundary of its own. The middle one is asked again and the others are not."""
    volts, asked, never = signal(LIVE), signal(0), signal(0)
    count = {"runs": 0, "asks": 0}                      # since the volts last went
    at_danger: set[str] = set()
    ran, asks, fallen = signal(0), signal(0), signal(0)

    def worked() -> str:
        count["runs"] += 1
        return look(volts())

    shown = computed(worked)

    @use_frame
    def go(frame):
        into = frame.time % ROUND
        now = 0.0 if FAILS <= into < MENDED else LIVE
        if now < volts.peek() or into < 0.5:
            count.update(runs=0, asks=0)
        volts.set(now)
        asked.set(int((frame.time + ROUND - MENDED - 0.5) // ROUND))
        never.set(int((frame.time + ROUND - ASKED) // ROUND))
        ran.set(count["runs"])
        asks.set(count["asks"])
        fallen.set(len(at_danger))

    def one(name: str, ask: Asked) -> object:
        def danger(error: Exception, try_again: Callable[[], None]) -> Element:
            at_danger.add(name)

            def once_more() -> None:
                count["asks"] += 1
                at_danger.discard(name)
                try_again()

            return post(box(classes="burner", left=38, top=34, background=RED), box(text(str(error), classes="says"), again(once_more, ask), position="absolute", left=8, top=58,
                        gap=2, align_items="flex-start", background="#faf8f2"), angle=0, color=RED)

        return error_boundary(lambda: post(box(classes="burner", left=38, top=34, background=shown)), danger)

    names = ("left", "middle", "right")
    counted = kit.table([("at danger now", computed(lambda: f"{fallen()} of {len(names)}")), ("times it was worked out since the volts went", computed(lambda: f"{ran()}")),
                         ("times that anyone asked again", computed(lambda: f"{asks()}"))])
    return box(row(*(one(name, asked if name == "middle" else never) for name in names), position="absolute", left=18, top=0, gap=0), classes="circuit"), counted
