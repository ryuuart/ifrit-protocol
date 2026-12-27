"""What is done once: a line that is let go before the next is taken, a bell that strikes as a train comes on, and what a pulse is told by."""

from collections.abc import Callable
from math import pi, sin

from sigil import Frame, Graphics, effect, kit, use_frame
from sigil.elements import Element, canvas
from sigil.motion import noise, smoothstep, step_index
from sigil.signals import Readable, computed, signal

INK, RED, ASH, HAIR, SKY, CELL, ROSE = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "ash", "rule", "sky", "cell", "rose"))

BOXES = ["Moss Road", "Fell Junction", "Tarn Quarry"]           # who is on the one telephone, in turn
SPELL = 1.3                                                     # the seconds that each is


def telephone() -> tuple[Element, Element, Readable]:
    """One wire and three boxes on it. The effect answers what lets go, and that is called before the next is taken."""
    address, calls = signal(BOXES[0]), signal([])
    now = [0.0]

    @use_frame
    def switch(frame: Frame):
        now[0] = frame.time
        address.set(BOXES[step_index(frame.time, period=SPELL) % len(BOXES)])

    def note(what: str, name: str) -> None:
        calls.set([*calls.peek(), (now[0], what, name)][-9:])

    def listen(name: str) -> Callable[[], None]:
        note("taken", name)
        return lambda: note("let go", name)

    effect(address, listen)

    def bars(pen: Graphics):
        """Each call of the effect is a place across, so that of two in one frame it is seen which came first."""
        told = calls()
        step = (pen.width - 4) / 9
        lanes = {name: 20 + 25 * lane for lane, name in enumerate(BOXES)}
        for top, shifted, color in ((0, 0, RED), (108, 1, SKY)):
            pen.text_style(kit.SANS, 10.5, font_weight=700)
            pen.no_stroke()
            pen.fill(INK if not shifted else ASH)
            pen.text("as it is called" if not shifted else "were the next taken first", 0, top + 8)
            for place, (_, what, name) in enumerate(told):
                if what != "taken":
                    continue
                gone = next((later for later in range(place + 1, len(told)) if told[later][1:] == ("let go", name)), None)
                start = place - shifted * (place > 0)
                end = (gone + shifted if gone is not None else 9)
                y = top + lanes[name]
                pen.fill(color if gone is None or shifted else INK)
                pen.rect(start * step + 1.5, y, max((min(end, 9) - start) * step - 3, 2), 13, 2)
                pen.fill("white")
                pen.text_style(kit.SANS, 9, font_weight=600)
                pen.text(name, start * step + 7, y + 10)
        # Where two lie over each other the wrong way round.
        pen.stroke(ASH)
        pen.stroke_width(1)
        pen.stroke_dasharray((2, 3))
        for place, (_, what, _) in enumerate(told):
            if what == "taken" and place:
                pen.line(place * step, 18, place * step, 84)
                pen.line((place - 1) * step, 126, (place - 1) * step, 192)
                pen.line((place + 0) * step, 126, (place + 0) * step, 192)

    log = kit.table(computed(lambda: [(f"{time:.1f}", what, name) for time, what, name in calls()[-6:]]), heads=("at", "", "whom"), left=[1, 2], min_rows=6,
                    grid_template_columns="44px 56px 1fr")
    return canvas(bars, height=200), log, address


# The bell.

LOOP, BEGIN = 5.0, 3.7          # the seconds of a round, and how far into one the sketch starts
PICKS, DROPS, MARK = 0.7, 0.3, 0.5


def rail(share: float, rust: float) -> float:
    """The volts at a relay over a round: a train comes on, stands on the rails and goes. Through rust its wheels make a bad contact."""
    on, off = smoothstep(0.08, 0.6, share), smoothstep(0.7, 0.92, share)
    worn = 4 * (on * (1 - on) + off * (1 - off))
    return 1 - 0.9 * (on - off) + 0.22 * rust * worn * sin(76 * pi * share) * noise(share, 0.55, 1, frequency=19)


def one_mark(volts: Readable[float]) -> Readable[bool]:
    return computed(lambda: volts() < MARK)


def two_marks(volts: Readable[float]) -> Readable[bool]:
    is_down = signal(False)

    @effect(volts)
    def relay(level: float):
        if level < DROPS:
            is_down.set(True)
        elif level > PICKS:
            is_down.set(False)

    return is_down


def bell(rust: float, relay: Callable[[Readable[float]], Readable[bool]], marks: tuple[float, ...]) -> tuple[Element, Readable[int], Readable[int]]:
    """A round of the rail, with a stroke of the bell at each place the effect was called, and how many frames the train was there."""
    share, rounds = signal(0.0), [0]
    volts = computed(lambda: rail(share(), rust))
    is_down = relay(volts)
    struck, frames = signal(()), signal(0)

    @use_frame
    def run(frame: Frame):
        turns, share_now = divmod((frame.time + BEGIN) / LOOP, 1)
        if turns != rounds[0]:
            rounds[0] = turns
            struck.set(())
            frames.set(0)
        share.set(share_now)
        if is_down.peek():
            frames.set(frames.peek() + 1)

    @effect(is_down, defer=True)
    def ring(down: bool):
        if down:
            struck.set((*struck.peek(), share.peek()))

    whole = [(at / 600, rail(at / 600, rust)) for at in range(601)]

    def draw(pen: Graphics):
        wide, top, high = pen.width, 26, pen.height - 40
        y = lambda level: top + high * (1.05 - level) / 1.05
        pen.stroke(ASH)
        pen.stroke_width(1)
        pen.stroke_dasharray((3, 3))
        for mark in marks:
            pen.line(0, y(mark), wide, y(mark))
        pen.stroke_dasharray(None)
        pen.stroke(HAIR)
        pen.line(0, y(0), wide, y(0))
        pen.no_fill()
        pen.stroke(SKY)
        pen.stroke_width(1)
        pen.polygon([(wide * at, y(level)) for at, level in whole], closed=False)
        pen.stroke(INK)
        pen.stroke_width(1.8)
        so_far = [(wide * at, y(level)) for at, level in whole if at <= share()]
        if len(so_far) > 1:
            pen.polygon(so_far, closed=False)
        pen.stroke(RED)
        pen.stroke_width(1.4)
        for at in struck():
            pen.line(wide * at, 16, wide * at, y(rail(at, rust)))
        pen.no_stroke()
        pen.fill(RED)
        for at in struck():
            pen.arc(wide * at, 14, 6, 8, 3.14159, 6.28318)
            pen.circle(wide * at, 16, 1.6)
        pen.circle(wide * share(), y(volts()), 3.6)

    return canvas(draw, width="100%", height="100%"), computed(lambda: len(struck())), frames


# A treadle.

def treadle() -> tuple[Element, dict[str, Readable[int]]]:
    """A wheel presses a treadle for two steps of the clock, which is less than a picture. Two things are written of it, and an effect hears of each."""
    pressed, times = signal(False), signal(0)
    heard = {"pressed": signal(0), "times": signal(0)}
    steps = [0]

    @use_frame(time_step=1 / 240)
    def step(_: Frame):
        steps[0] += 1
        place = steps[0] % 360
        if place == 2:
            pressed.set(True)
            times.set(times.peek() + 1)
        elif place == 4:
            pressed.set(False)

    effect(pressed, lambda: heard["pressed"].set(heard["pressed"].peek() + 1), defer=True)
    effect(times, lambda: heard["times"].set(heard["times"].peek() + 1), defer=True)

    def draw(pen: Graphics):
        count, side = 24, (pen.width - 1) / 24
        pen.no_stroke()
        for at in range(count):
            pen.fill(RED if at in (9, 10) else CELL)
            pen.rect(at * side + 1, 22, side - 2, 26)
        pen.stroke(INK)
        pen.stroke_width(1.4)
        for frame in range(7):
            pen.line(min(frame * 4 * side + 0.7, pen.width - 0.7), 14, min(frame * 4 * side + 0.7, pen.width - 0.7), 56)
        pen.no_stroke()
        pen.fill(ASH)
        pen.text_style(kit.SANS, 10)
        pen.text("one picture", 4, 9)
        pen.fill(RED)
        pen.text("pressed", 9 * side, 68)

    return canvas(draw, height=74), {**heard, "written": times}


def deferred() -> Element:
    """The same signal heard by two effects, one of which is not called for what it is at the start."""
    aspect, told = signal("danger"), {False: signal(()), True: signal(())}
    use_frame(lambda frame: aspect.set("clear" if 2 < frame.time % 9 < 7 else "danger"))
    for late in (False, True):
        effect(aspect, lambda now, late=late: told[late].set((*told[late].peek(), now)[-3:]), defer=late)
    return kit.table([("effect(aspect, tell)", computed(lambda: ", ".join(told[False]()))), ("effect(aspect, tell, defer=True)", computed(lambda: ", ".join(told[True]()) or "nothing yet"))],
                     heads=("", "is told"), left=[1], grid_template_columns="1fr 1fr")
