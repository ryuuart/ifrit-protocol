"""Three ways to keep an angle: what a handler wrote, what each frame adds to, and what follows the time."""

from collections.abc import Callable
from math import cos, degrees, pi, radians, tau

from sigil import Frame, Graphics, kit, sketch, use_frame, use_time
from sigil.elements import Element, box, canvas, row, text
from sigil.events import WheelEvent
from sigil.session import Session
from sigil.signals import Readable, computed, signal
from sigil.testing import mount
from sigil.world import camera, cylinder, group

from .instrument import head
from .yard import FAR, PALE, dull, shade, turntable

INK, RED, ASH, HAIR, CELL = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "ash", "rule", "cell"))
SPEED, NOTCH = radians(30), radians(15)
ROUND, HELD = 9.0, (4.0, 6.0)                   # the seconds of a round, and in it when all three are held still
SHOWN = 8.0                                     # the seconds a trace goes back
MIDDLE, SWING = 1.0, 0.22


BREATH = 5.0                                    # the seconds in which the block of the third grows and shrinks once


def size_at(seconds: float) -> float:
    return MIDDLE - SWING * cos(tau * seconds / BREATH)


def turned(table) -> float:
    """How far a table is turned now. What follows a signal is read back as that signal, and what was assigned as a number."""
    angle = table.rotation.y
    return angle.peek() if isinstance(angle, Readable) else angle


def picture(table) -> Element:
    return kit.studio(table, shade(1.1, 1.1, 0.25, 0.45, position=(0, 0.003, 0)), camera((0, 2.3, 4.6), (0, 0.24, 0), fov="17.5deg"), reach=1.1, target=(0, 0.3, 0),
                      floor=0, ground=PALE, background=FAR, width="100%", height=250)


def trace(past: Readable, held: Readable[bool], color: str = INK) -> Element:
    """An angle over the last seconds, from 0 to 360 and round again, with the time it was held in grey."""
    def draw(pen: Graphics) -> None:
        wide, high, now = pen.width - 34, pen.height - 18, past()[-1][0] if past() else 0.0
        across, up = lambda time: wide * (1 - (now - time) / SHOWN), lambda angle: 4 + (high - 4) * (1 - degrees(angle) % 360 / 360)
        pen.no_stroke()
        pen.fill(CELL)
        for (start, _, is_held), (end, *_) in zip(past(), past()[1:]):
            if is_held:
                pen.rect(across(start), 4, across(end) - across(start) + 0.6, high - 4)
        pen.text_style(font_family="Helvetica Neue", font_size=11)
        for angle in (0, 180, 360):
            y = 4 + (high - 4) * (1 - angle / 360)
            pen.stroke(HAIR if angle else INK)
            pen.stroke_width(1)
            pen.line(0, y, wide, y)
            pen.no_stroke()
            pen.fill(ASH)
            pen.text(f"{angle}°", wide + 7, y + 4)
        for seconds in (8, 4, 0):
            pen.text(f"\N{MINUS SIGN}{seconds} s" if seconds else "now", wide * (1 - seconds / SHOWN) - (22 if not seconds else 0), pen.height - 3)
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(2)
        run: list = []
        for time, angle, _ in past():
            at = across(time), up(angle)
            if run and at[1] - run[-1][1] > high / 2:               # it has come round
                pen.polygon(run, closed=False)
                run = []
            run.append(at)
        if len(run) > 1:
            pen.polygon(run, closed=False)
        if run:
            pen.no_stroke()
            pen.fill(RED)
            pen.circle(*run[-1], 4)

    return canvas(draw, width="100%", height=104)


def three_ways() -> Element:
    """The same table three times, thirty degrees a second, held still for two seconds of every nine."""
    held, time = signal(False), use_time()
    ran = {name: signal(0) for name in ("handler", "frame", "computed")}
    past = [signal([]) for _ in range(3)]

    def ran_once(name: str) -> None:
        ran[name].set(ran[name].peek() + 1)

    # By hand: a handler writes, and what follows the signal is turned.
    angle = signal(0.0)

    def on_wheel(event: WheelEvent) -> None:
        angle.set(angle.peek() + event.delta_y / 40 * NOTCH)
        ran_once("handler")

    first, _ = turntable(rotation=(0, angle, 0), on_wheel=on_wheel)

    # By clockwork: each frame adds to what it finds.
    second, _ = turntable()

    # By the clock: worked out from the time, with nothing kept.
    worked = [0]
    stopped = signal(0.0)

    def by_the_clock() -> float:
        worked[0] += 1
        return SPEED * (stopped() if held() else time())

    size = computed(lambda: size_at(time()))
    third, _ = turntable(size=size, rotation=(0, computed(by_the_clock), 0))
    beats = signal(0)

    @use_frame
    def go(frame: Frame) -> None:
        into = frame.time % ROUND
        if held.peek() != (HELD[0] <= into < HELD[1]):
            held.set(not held.peek())
            stopped.set(frame.time)
        if not held.peek():
            second.rotation.y += SPEED * frame.delta
            ran_once("frame")
            # Whoever turns the wheel does so by a notch every half second.
            for _ in range(int(frame.time / 0.5) - beats.peek()):
                first.on_wheel(WheelEvent(type="wheel", delta_y=40, current_target=first))
        beats.set(int(frame.time / 0.5))
        ran["computed"].set(worked[0])
        for kept, table in zip(past, (first, second, third)):
            kept.set([*(each for each in kept.peek() if each[0] > frame.time - SHOWN), (frame.time, turned(table), held.peek())])

    def way(table, kept, name: str, heading: str, code: tuple[str, ...], marked: str, often: Callable[[], str], says: str) -> Element:
        return box(
            box(picture(table), text(computed(lambda: "held" if held() else ""), position="absolute", right=10, top=8, color=RED, font_size=12, font_weight=700), position="relative"),
            row(text(heading, font_weight=700, font_size=15), text(computed(often), font_size=12, color=RED, font_variant_numeric="tabular-nums"), justify_content="space-between", align_items="baseline"),
            kit.listing(*code, marked=marked, font_size=11.5),
            trace(kept, held),
            text(says, classes="caption"), gap=8)

    return kit.columns(
        way(first, past[0], "handler", "By hand", ("on_wheel: angle.set(angle.peek() + notch)", "table.rotation.y = angle"), "set", lambda: f"the handler ran {ran['handler']()} times",
            "It keeps what was written last. Let go, and it stays, and nothing runs until the next touch."),
        way(second, past[1], "frame", "By clockwork", ("use_frame:", "    table.rotation.y += speed * frame.delta"), "+=", lambda: f"added to in {ran['frame']()} frames",
            "It keeps where it is and goes on from there. Held for two seconds, it is two seconds behind for good."),
        way(third, past[2], "computed", "By the clock", ("table.rotation.y = computed(lambda: speed * time())", "block.scale = computed(lambda: size_at(time()))"), "computed", lambda: f"worked out {ran['computed']()} times",
            "It keeps nothing. Let go, it is where it would have been, with a jump. The size of the block is another such value."),
        spans=(4, 4, 4))


# Three trials: the same tables with no picture, run ahead on clocks of their own.

def run(way: str, fps: float, seconds: float, brake: tuple[float, float] | None = None) -> list[tuple[float, float]]:
    """The angle of a table in degrees at each frame, turned in one of three ways."""
    found: list[tuple[float, float]] = []

    def page() -> Element:
        table = signal(0.0)

        @use_frame
        def go(frame: Frame) -> None:
            if not (brake and brake[0] <= frame.time < brake[1]):
                if way == "the clock":
                    table.set(SPEED * frame.time)
                else:
                    table.set(table.peek() + (SPEED * frame.delta if way == "clockwork" else SPEED / 60))
            found.append((frame.time, degrees(table.peek())))

        return box(text(table), width=40, height=20)

    with mount(page, size=(40, 20), fps=fps, pixel_ratio=1, target="cpu") as shown:
        shown.advance(seconds=seconds)
    return found


def asked_at(way: str, seconds: float) -> float:
    """The angle in the first picture that is asked for, that many seconds in."""
    found = [0.0]

    @sketch(size=(40, 20))
    def page() -> Element:
        time, table = use_time(), signal(0.0)

        @use_frame
        def go(frame: Frame) -> None:
            if way == "clockwork":
                table.set(table.peek() + SPEED * frame.delta)
            else:
                table.set(SPEED * time.peek())
            found[0] = degrees(table.peek())

        return box(text(table), width=40, height=20)

    Session(page).frame(seconds)
    return found[0]


def three_trials() -> Element:
    brake = (2.0, 4.0)
    braked = {"clockwork": run("clockwork", 30, 6, brake), "the clock": run("the clock", 30, 6, brake)}
    rates = {f"{fps} a second": run("a step", fps, 4) for fps in (60, 30, 12)}
    by_delta = {fps: run("clockwork", fps, 4)[-1][1] for fps in (60, 30, 12)}
    asked = [(asked_at("clockwork", 4.0)), asked_at("the clock", 4.0)]
    time, sizes = use_time(), [(step / 10, size_at(step / 10)) for step in range(int(20 * BREATH) + 1)]
    return kit.columns(
        kit.figure(kit.chart(braked, marked="the clock", x=(0, 6), y=(0, 180), y_ticks=(0, 60, 120, 180), x_ticks={0: "0", 2: "held", 4: "let go", 6: "6 s"}, y_tick_format=lambda value: f"{value:.0f}°", height=190),
                   label="Held for two seconds", caption="One goes on from where it was held. The other is at once where the clock has it."),
        kit.figure(kit.chart(rates, marked="12 a second", x=(0, 4), y=(0, 120), y_ticks=(0, 40, 80, 120), x_ticks={0: "0", 2: "2", 4: "4 s"}, y_tick_format=lambda value: f"{value:.0f}°", height=190),
                   label="The same step in every frame, at three rates",
                   caption="+= speed / 60 goes as fast as the machine does. With frame.delta all three are at " + " or ".join(dict.fromkeys(f"{value:.0f}°" for value in by_delta.values())) + " after four seconds."),
        box(kit.figure(kit.table([("by clockwork", f"{asked[0]:.0f}°", "in every frame on the way"), ("by the clock", f"{asked[1]:.0f}°", "at once")], heads=("asked first at 4 s", "it is at", "it needs to be run"),
                             left=[2]), label="Asked for in the middle",
                   caption="A still, a scrub back and a second machine ask for a moment and not for the way to it. What adds up has to be run from its start, and each frame shown."),
            kit.figure(kit.chart(sizes, marked=True, at=computed(lambda: time() % (2 * BREATH)), x=(0, 2 * BREATH), x_ticks={0: "0", BREATH: f"{BREATH:.0f}", 2 * BREATH: f"{2 * BREATH:.0f} s"}, y=(0.7, 1.3), y_ticks=(0.8, 1.0, 1.2), height=88),
                       label=computed(lambda: f"The block of the third is {size_at(time()):.2f} of its size at {time():.2f} s")), gap=10),
        spans=(4, 4, 4))


def samples() -> Element:
    """What a turn about one axis is, and a size: the head of the instrument at three values of each. The red rod is the axis."""
    def shelf(things: list, height: float, y: float) -> Element:
        return kit.studio(*things, camera((0, 3.2, 9), (0, y, 0), orthographic=height), reach=1, background=CELL, width="100%", height=170, ground=PALE)

    def stood(yaw: float, pitch: float, x: float, size: float = 1.0, axis: str | None = None):
        made, _ = head(signal(yaw), signal(pitch))
        # The upright is the axis of the whole head. The other is that of the telescope, which goes round with the head, so its rod is turned as the head is.
        rod = {"y": cylinder(0.005, 0.56, material=dull(RED)), "x": group(cylinder(0.006, 0.52, rotation=(0, 0, pi / 2), material=dull(RED)), rotation=(0, yaw, 0)), None: None}[axis]
        return group(group(made, scale=size), rod, position=(x, 0, 0), rotation=(0, 0.35, 0))

    round_, tipped, sized = (0.0, 0.7, 1.4), (0.0, 0.35, 0.7), (MIDDLE - SWING, MIDDLE, MIDDLE + SWING)
    named = lambda values, form: row(*(text(form(value), width="33.3%", text_align="center", font_size=12, font_variant_numeric="tabular-nums") for value in values))
    return kit.columns(
        box(shelf([stood(value, 0, 0.62 * (index - 1), axis="y") for index, value in enumerate(round_)], 0.72, -0.03), named(round_, lambda value: f"rotation.y = {value}"), gap=6),
        box(shelf([stood(0.55, value, 0.62 * (index - 1), axis="x") for index, value in enumerate(tipped)], 0.72, -0.03), named(tipped, lambda value: f"rotation.x = \N{MINUS SIGN}{value}" if value else "rotation.x = 0"), gap=6),
        box(shelf([stood(0.9, 0, 0.62 * (index - 1), value) for index, value in enumerate(sized)], 0.72, -0.03), named(sized, lambda value: f"scale = {value:.2f}"), gap=6),
        spans=(4, 4, 4))

