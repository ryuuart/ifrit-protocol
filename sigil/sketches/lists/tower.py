"""The timing tower: a row for every car that runs, of a height of its own, that travels to where the race has it.

A row answers two things. The *slot* stands in the flow of the tower. It has
the height of the row, changes that at once, and as its car goes it holds the
place for a while and then closes at once. The *card* lies over all the slots
and is what is seen. It follows its slot by the ``translate`` of the
stylesheet. The flow knows how tall everything above a row is, and moves
nothing on its way; a transition moves things, and knows nothing of the flow.
No one word says both, so there are two things for one row.
"""

from sigil import Frame, Graphics, effect, on_cleanup, use_bounds, use_frame
from sigil.elements import Element, box, canvas, row, rule, text
from sigil.signals import Readable, computed, each, signal, when

from lists.board import Board, last_of, stint
from lists.drawing import ASH, INK, PAPER, RULE, SKY, WARM, filled, stroked, words
from lists.race import ENTRIES
from lists.record import Line, Record

ROW, LEADER, LAPS_SHOWN = 30, 42, 52            # how high a row is, the first one, and what an opened one has more
HOLD = 0.9                                      # seconds that the place of a car that went is held open
TRAVEL = 0.35                                   # seconds of a row on its way to another place
WIDTH = 374
HIGH = 11 * ROW + LEADER + 3 * LAPS_SHOWN        # the two that fight are open, and one that has come back

STYLESHEET = [
    rule(".tower", position="relative", width=WIDTH, height=HIGH, overflow="hidden"),
    rule(".slot", flex_shrink=0, ending_style=dict(height=0, transition=f"height 1ms linear {HOLD}s")),
    rule(".car", position="absolute", left=0, top=0, width=WIDTH, background=PAPER, border_width=(1, 0, 0, 0), border_color=RULE, overflow="hidden",
         transition=f"translate {TRAVEL}s ease-in-out, height {TRAVEL}s ease-in-out, opacity 200ms", starting_style=dict(opacity=0, translate_x=-18),
         ending_style=dict(opacity=0, translate_x=26, transition=f"opacity 300ms linear {HOLD}s, translate 300ms ease-in {HOLD}s")),
    rule(".car:hover", background="#e9e5da"),
    rule(".car.leaving", color=WARM),
    rule(".line", position="absolute", left=0, top=0, width=WIDTH, gap=0, align_items="center", font_size=12.5, font_variant_numeric="tabular-nums",
         transition=f"height {TRAVEL}s ease-in-out"),
    rule(".place", width=26, font_weight=700, font_size=14),
    rule(".place.first", font_size=22),
    rule(".won", width=32, font_size=10, color=ASH),
    rule(".plate", width=25, height=16, font_size=11, font_weight=700, line_height="14px", text_align="center", border=(1, "solid", INK), margin_right=8),
    rule(".plate.prototype", background=INK, color=PAPER),
    rule(".driver", width=95, font_weight=600),
    rule(".word", font_weight=700, color=WARM, font_size=12.5),
    rule(".right", text_align="right"),
    rule(".vacant", flex_shrink=0, height=ROW, border_width=(1, 0, 0, 0), border_color=RULE, padding=(8, 0), color="#b4ae9f", font_size=11),
    rule(".empty", position="absolute", left=0, top=12, color=ASH, font_size=13, transition="opacity 300ms", starting_style=dict(opacity=0), ending_style=dict(opacity=0)),
]


def clock(age: Readable[float]) -> Element:
    """The row's own hand: once round in six seconds of its life, and still while it is on its way out."""
    def draw(pen: Graphics) -> None:
        stroked(pen, ASH, 1)
        pen.circle(6, 6, 5)

    hand = box(position="absolute", left=5.5, top=1.5, width=1.3, height=5, background="currentcolor", transform_origin="50% 90%",
               rotate=computed(lambda: f"{60 * age():.1f}deg"))
    return box(canvas(draw, position="absolute", inset=0), hand, position="relative", width=12, height=12, margin_right=10)


def laps_of(number: str, board: Board, line: Line, came: int) -> Element:
    """Every lap of a car as a bar, the longer the slower: the best in ink, those with a stop open, and a red line between those before this row was made and after."""
    kept = board.cars[number]

    def draw(pen: Graphics) -> None:
        laps = kept.laps()
        if not laps:
            return
        least = ENTRIES[number].lap - 0.4
        best = min(laps)
        for place, (seconds, stopped) in enumerate(laps):
            high = 24 if stopped else max(3.0, min(24.0, 3 + 8 * (seconds - least)))
            if stopped:
                stroked(pen, INK, 1)
                pen.rect(0.5 + 9 * place, 28.5 - high, 5, high)
            else:
                filled(pen, INK if laps[place] == best else SKY)
                pen.rect(9 * place, 29 - high, 6, high)
        if line.kept:
            stroked(pen, WARM, 1.5)
            pen.line(9 * line.kept - 1.5, 3, 9 * line.kept - 1.5, 31)
            words(pen, f"{line.kept} laps, then this new row, which has counted {line.laps()}", 0, 42, 10, WARM)
        else:
            words(pen, f"{len(laps)} laps, the best {last_of([best])}", 0, 42, 10, ASH)
        words(pen, f"row {line.number()}, made in place {came}", pen.width, 42, 10, ASH, align="right")

    return canvas(draw, position="absolute", left=26, right=2, bottom=4, height=45, transition="opacity 200ms", starting_style=dict(opacity=0), ending_style=dict(opacity=0))


def tower(board: Board, record: Record, cards: dict[Line, tuple[Element, Element]], pointed: signal) -> Element:
    grid = [*ENTRIES]

    def car(number: str, place: Readable[int]) -> list[Element]:
        kept, entry = board.cars[number], ENTRIES[number]
        age, rises, told = signal(0.0), signal(False), signal(None)
        line = Line(number, len(kept.laps.peek()))
        came = place.peek() + 1                 # read once, as the row is made: it is the row's, and goes with it
        is_open = computed(lambda: number in board.fight() or number == board.returned() if told() is None else told())
        is_running = computed(lambda: not kept.word())
        is_first = computed(lambda: place() == 0)

        def won() -> str:
            gained = grid.index(number) - place() if is_running() else 0
            return f"\N{BLACK UP-POINTING TRIANGLE}{gained}" if gained > 0 else f"\N{BLACK DOWN-POINTING TRIANGLE}{-gained}" if gained < 0 else ""

        height = computed(lambda: (LEADER if is_first() else ROW) + (LAPS_SHOWN if is_open() else 0))
        slot = box(classes="slot", height=height)
        at = use_bounds(slot)
        used = computed(lambda: min(1.0, stint(kept.laps()) / entry.tank))
        head = row(
            text(computed(lambda: str(place() + 1) if is_running() else ""), classes=["place", {"first": is_first}]),
            text(computed(won), classes="won"), clock(age),
            text(number, classes=["plate", {"prototype": entry.group == "P"}]), text(entry.name, classes="driver"),
            box(box(height=3, width=computed(lambda: 40 * used()), background="currentcolor"), width=40, height=3, background=RULE, margin_right=10),
            when(is_running, lambda: row(text(computed(lambda: last_of(kept.laps())), width=54, classes="right"), text(kept.gap, width=62, classes="right"), gap=0),
                 fallback=lambda: text(kept.word, classes="word")),
            classes="line", height=computed(lambda: LEADER if is_first() else ROW))
        card = box(head, when(is_open, lambda: laps_of(number, board, line, came)), classes=["car", {"leaving": computed(lambda: bool(kept.word()))}], height=height,
                   translate_y=computed(lambda: at().y - hold().y), z_index=computed(lambda: 2 if rises() else 1),
                   on_click=lambda: told.set(not is_open()), on_pointer_enter=lambda: pointed.set(number), on_pointer_leave=lambda: pointed.set(""))
        on_cleanup(lambda: record.end(line))

        @use_frame
        def live(frame: Frame) -> None:
            age.set(age() + frame.delta)
            record.beat(line, frame.delta)
            cards[line] = card, head

        @effect(place, defer=True)
        def passing(now: int, before: int) -> None:
            rises.set(now < before)             # the one that gains lies over the one it passes

        @effect(kept.laps, defer=True)
        def another(laps: tuple) -> None:
            line.laps.set(line.laps() + 1)

        return [slot, card]

    slots = box(
        each(board.order, car, fallback=lambda: text("Nobody on the grid", classes="empty")),
        each(computed(lambda: range(max(len(board.order()), 1), len(ENTRIES))), lambda place: text(str(place + 1), classes="vacant")),
        classes="tower")
    hold = use_bounds(slots)
    return slots


def heads() -> Element:
    """What stands in each part of a row, said under the tower."""
    said = (("place", 0, "left"), ("grid", 27, "left"), ("hand", 55, "left"), ("car", 80, "left"), ("tank", 208, "left"), ("last lap", 312, "right"), ("behind", WIDTH, "right"))

    def draw(pen: Graphics) -> None:
        for name, x, align in said:
            words(pen, name, x, 14, 10, ASH, align=align)
        words(pen, "grid: places won or lost since the start. hand: the row's own clock, 6 s a turn.", 0, 34, 10, ASH)

    return canvas(draw, height=40, width=WIDTH)
