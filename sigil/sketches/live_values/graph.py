"""The box as a graph: every signal, computed and effect of it at its place, and lit those that ran for one thing that was done."""

from collections.abc import Callable

from sigil import Graphics, effect, kit, use_frame
from sigil.elements import Element, canvas
from sigil.signals import Readable, computed, signal

from live_values.circuit import COMPUTED, EFFECT, SIGNAL, Circuit, Spread
from live_values.junction import LEVERS
from live_values.works import Works

INK, RED, ASH, HAIR, SKY = kit.PALETTE.foreground, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.rule, kit.PALETTE.sky

COLUMNS = ("what is written", "how it stands", "may it move", "what it works", "what is told", "what is shown", "what is done")
LEFT, STEP, TOP, ROW = 150, 99, 46, 20.5
#: Each name after its family, and the column that family stands in.
FAMILIES = {"stroke": 0, "volts": 0, "stands": 1, "relay": 1, "held": 2, "arm": 3, "blades": 3, "told": 4, "read": 4, "plate": 5, "track": 5}
PLACES = {
    "train": (0, 12), "up train": (0, 13), "line clear down": (0, 14), "line clear up": (0, 15), "turned out": (0, 16), "tile": (0, 20.5),
    "beyond": (1, 12), "up near": (1, 13), "up points": (1, 14), "up beyond": (1, 15), "route": (4, 4), "route held": (6, 4),
}
ROWS = {"A": 17, "B": 18, "C": 19, "down": 0, "junction": 1, "main": 2, "branch": 3, "up": 7, "up junction": 8, "up on": 9, "up branch": 10}
NAMES = {12: "the down train", 13: "the up train", 14: "Line Clear, down", 15: "Line Clear, up", 16: "which way it went", 17: "volts at A", 18: "volts at B", 19: "volts at C",
         20.5: "a tile of the panel"}


def place(name: str) -> tuple[float, float]:
    if name in PLACES:
        column, row = PLACES[name]
    else:
        family, _, rest = name.partition(" ")
        column = FAMILIES[family]
        column += 2 * (name in ("told A", "told B", "told C"))      # what is told of a relay is said aloud, and that is done
        row = 19.4 + 0.75 * int(rest) - 0.1 if family == "plate" else int(rest) - 1 if rest.isdigit() else ROWS[rest]
    return LEFT + STEP * column, TOP + ROW * row


HIGH = TOP + ROW * 23.2
WIDE = LEFT + STEP * 6 + 30


def mark(pen: Graphics, kind: str, x: float, y: float, size: float) -> None:
    """A square for what is written, a round for what is worked out, a point for what is done."""
    if kind == SIGNAL:
        pen.rect(x - size, y - size, 2 * size, 2 * size)
    elif kind == COMPUTED:
        pen.circle(x, y, 1.1 * size)
    else:
        pen.triangle(x - size, y - 1.15 * size, x + 1.25 * size, y, x - size, y + 1.15 * size)


def graph(works: Works, what: str, *, named: bool = True) -> Callable[[Graphics], None]:
    circuit = works.circuit
    spread_of = circuit.spreads[what]

    def draw(pen: Graphics):
        spread: Spread = spread_of()
        left = 0 if named else LEFT - 16
        wide = WIDE - left
        scale = min(pen.width / wide, pen.height / HIGH)
        spread_out = 1 if named else pen.width / scale / wide       # with no words to keep whole, the columns take all the room there is
        pen.translate((pen.width - wide * scale * spread_out) / 2, 0)
        pen.scale(scale)

        def at(name: str) -> tuple[float, float]:
            x, y = place(name)
            return (x - left) * spread_out, y

        # What is pointed at anywhere on the sheet: the row of its lever, and a ring round the value it follows.
        number, follows, _ = works.meant() if named else (0, "", None)
        if number:
            pen.no_stroke()
            pen.fill(kit.PALETTE.rose)
            pen.rect(0, TOP + ROW * (number - 1) - ROW / 2, WIDE - 12, ROW, 3)
            pen.no_fill()
            pen.stroke(INK)
            pen.stroke_width(1.2)
            pen.circle(*at(follows), 8.5)

        # The wires, those that were read last and over the rest. One that was there to be read and was not is broken.
        pen.no_fill()
        for pass_ in range(2):
            for source, reader in sorted(circuit.wires):
                was_read = (source, reader) in spread.read
                if was_read != bool(pass_):
                    continue
                (x, y), (to_x, to_y) = at(source), at(reader)
                carried = was_read and spread.other[source]
                passed_by = not was_read and spread.ran[reader]
                pen.stroke(RED if carried else kit.PALETTE.rose if was_read else SKY if passed_by else HAIR)
                pen.stroke_width(1.7 if carried else 1.5 if was_read else 0.9 if passed_by else 0.7)
                pen.stroke_dasharray((3, 3) if passed_by else None)
                bend = 0.45 * (to_x - x)
                pen.bezier(x + 5, y, x + bend, y, to_x - bend, to_y, to_x - 6, to_y)
        pen.stroke_dasharray(None)

        for name, node in circuit.nodes.items():
            x, y = at(name)
            if spread.other[name]:
                pen.no_stroke()
                pen.fill(RED)
                mark(pen, node.kind, x, y, 4.8)
            elif spread.ran[name]:
                pen.stroke(RED)
                pen.stroke_width(1.8)
                pen.fill(kit.PALETTE.cell)
                mark(pen, node.kind, x, y, 4)
            else:
                pen.stroke(ASH)
                pen.stroke_width(1)
                pen.fill(kit.PALETTE.cell)
                mark(pen, node.kind, x, y, 3.2)
        if not named:
            return
        pen.no_stroke()
        pen.text_style(kit.SANS, 9.5, font_weight=400)
        pen.text_align("right")
        for number, duty in LEVERS.items():
            pen.fill(RED if spread.ran[f"stroke {number}"] else INK)
            pen.text(f"{duty.name}  {number}", LEFT - 14, TOP + ROW * (number - 1) + 3.4)
        for row, words in NAMES.items():
            pen.fill(INK)
            pen.text(words, LEFT - 14, TOP + ROW * row + 3.4)
        pen.text_align("center")
        pen.text_style(kit.SANS, 10, font_weight=700)
        pen.fill(INK)
        for column, words in enumerate(COLUMNS):
            pen.text(words, LEFT + STEP * column, 20)
        pen.text_align("left")

    return draw


def picture(works: Works, what: str, height: float, *, named: bool = True) -> Element:
    return kit.well(canvas(graph(works, what, named=named), width="100%", height="100%"), height=height, padding=10, place="stretch")


def tally(circuit: Circuit, what: str) -> dict[str, tuple[int, int]]:
    """Of each kind of node, how many ran for the last of these things, and how many there are."""
    spread = circuit.spreads[what]()
    return {kind: (sum(1 for name in spread.ran if circuit.nodes[name].kind == kind), circuit.count(kind)) for kind in (SIGNAL, COMPUTED, EFFECT)}


def counts(circuit: Circuit, what: str) -> Element:
    """How many of each kind ran, and how many did not."""
    def rows() -> list[tuple[str, str]]:
        spread, kinds = circuit.spreads[what](), tally(circuit, what)
        ran, there = kinds[COMPUTED]
        other = sum(1 for name in spread.other if circuit.nodes[name].kind == COMPUTED)
        return [("signals written", f"{kinds[SIGNAL][0]} of {kinds[SIGNAL][1]}"), ("computeds worked out", f"{ran} of {there}"),
                ("of those, came out another", f"{other}"), ("effects done", f"{kinds[EFFECT][0]} of {kinds[EFFECT][1]}"), ("left alone", f"{len(circuit.nodes) - len(spread.ran)} of {len(circuit.nodes)}")]

    return kit.table(computed(rows))


def small(works: Works, what: str, label: str) -> Element:
    """The same graph without its names, for another thing that was done, with its count in words."""
    circuit = works.circuit

    def says() -> str:
        spread, kinds = circuit.spreads[what](), tally(circuit, what)
        other = sum(1 for name in spread.other if circuit.nodes[name].kind == COMPUTED)
        done = kinds[EFFECT][0]
        return f"{kinds[SIGNAL][0]} written, {kinds[COMPUTED][0]} worked out, {other} another, {done} {'effect' if done == 1 else 'effects'} done, {len(circuit.nodes) - len(spread.ran)} left alone."

    return kit.figure(picture(works, what, 194, named=False), label=computed(lambda: f"{circuit.spreads[what]().title or 'Nothing yet'}{label}"), caption=computed(says))


def chain(circuit: Circuit, number: Readable[int]) -> Element:
    """The one way from the last lever pulled to what is said of its arm: how often each ran in that stroke, and how often it was another."""
    def names() -> list[str]:
        lever = number()
        others = [name for name in circuit.spreads["pull"]().ran if name.startswith("held ")]
        return [name for name in (f"stroke {lever}", f"stands {lever}", *others, f"arm {lever}", f"blades {lever}", f"told {lever}") if name in circuit.nodes]

    def rows() -> list[tuple[str, str, str]]:
        spread = circuit.spreads["pull"]()
        return [(name, f"{spread.ran[name]}", f"{spread.other[name]}") for name in names()]

    return kit.table(computed(rows), heads=("in this stroke", "ran", "came out another"), min_rows=7)


def together() -> tuple[Element, Readable[str]]:
    """Three writes to three signals in one frame, twice a second, and one computed and one effect that hear of all three."""
    parts = [signal(0) for _ in range(3)]
    ran, done, wrote = [0], [0], [0]
    said, marks = signal((0, 0, 0)), signal(())

    def add() -> int:
        ran[0] += 1
        return sum(part() for part in parts)

    total = computed(add)
    effect(total, lambda _: done.__setitem__(0, done[0] + 1), defer=True)
    before = [0, 0, 0]

    @use_frame
    def write(frame):
        said.set((wrote[0], ran[0] - 1, done[0]))
        now = ran[0], done[0], wrote[0]
        marks.set((*marks.peek(), tuple(after - was for after, was in zip(now, before)))[-26:])
        before[:] = now
        if round(frame.time * 60) % 12 == 0:
            for part in parts:
                part.set(part.peek() + 1)
                wrote[0] += 1

    def draw(pen: Graphics):
        """The last pictures, one after the other: above how many writes each had, under it how often the sum was worked out."""
        step = pen.width / 26
        pen.no_stroke()
        for place, (runs, effects, writes) in enumerate(marks()):
            x = place * step
            pen.fill(HAIR)
            pen.rect(x, 38, step - 1.5, 2)
            for at in range(writes):
                pen.fill(INK)
                pen.rect(x, 28 - 10 * at, step - 1.5, 8)
            for at in range(runs):
                pen.fill(RED)
                pen.circle(x + step / 2 - 0.75, 50 + 10 * at, 4)
            if effects:
                pen.fill(INK)
                pen.triangle(x + 1, 58, x + 9, 63, x + 1, 68)

    return canvas(draw, height=72, key="together"), computed(lambda: "{} writes, {} times worked out, {} times done.".format(*said()))


#: Who holds, from which second of a round to which. The first two let go while another still holds.
HOLDS = {"2 is over": (0.3, 2.5), "3 is over": (0.9, 3.5), "a train is there": (1.5, 4.6)}
HOLDS_ROUND, HOLDS_BEGIN = 6.0, 5.2


def still_held() -> tuple[Element, Readable[str]]:
    """Three things that hold one lever. It is worked out as each comes and goes, and what follows it hears of the first and the last."""
    by = {name: signal(False) for name in HOLDS}
    into, told, ran = signal(0.0), [], []

    def any_of_them() -> bool:
        answer = any([one() for one in by.values()])
        ran.append((into.peek(), answer))
        return answer

    held = computed(any_of_them)
    effect(held, lambda now: told.append((into.peek(), now)), defer=True)

    @use_frame
    def go(frame):
        now = (frame.time + HOLDS_BEGIN) % HOLDS_ROUND
        if now < into.peek():
            ran.clear()
            told.clear()
        into.set(now)
        for name, (start, end) in HOLDS.items():
            by[name].set(start <= now < end)

    def draw(pen: Graphics):
        left = 96
        wide, now = (pen.width - left - 6) / 5.2, min(into(), 5.2)
        pen.text_style(kit.SANS, 10)
        pen.no_stroke()
        for row, (name, (start, end)) in enumerate(HOLDS.items()):
            y = 8 + 17 * row
            pen.fill(INK)
            pen.text(name, 0, y + 4)
            pen.fill(HAIR)
            pen.rect(left, y - 0.5, 5.2 * wide, 1)
            if now > start:
                pen.fill(INK)
                pen.rect(left + start * wide, y - 4, (min(now, end) - start) * wide, 8)
        y = 74
        pen.text_style(kit.SANS, 10, font_weight=700)
        pen.fill(RED)
        pen.text("5 is held", 0, y + 4)
        pen.fill(HAIR)
        pen.rect(left, y - 0.5, 5.2 * wide, 1)
        before = False
        for place, (at, answer) in enumerate(ran):
            until = ran[place + 1][0] if place + 1 < len(ran) else now
            if answer:
                pen.fill(RED)
                pen.rect(left + at * wide, y - 4, (until - at) * wide, 8)
        for at, answer in ran:
            pen.stroke(RED)
            pen.stroke_width(1.6)
            pen.fill(RED if answer != before else kit.PALETTE.background)
            pen.circle(left + at * wide, y + 16, 3.6)
            before = answer
        pen.no_stroke()
        pen.fill(INK)
        for at, _ in told:
            pen.triangle(left + at * wide - 4, y + 27, left + at * wide + 5, y + 32, left + at * wide - 4, y + 37)

    def says() -> str:
        into()
        return f"Worked out {len(ran)} times, another {len(told)} times, and what follows is done {len(told)} times."

    return canvas(draw, height=114), computed(says)
