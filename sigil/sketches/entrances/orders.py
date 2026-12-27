"""Who starts: the origins of a stagger, each as the ladder of its delays with the company as one moment has it, and orders of one's own on a house of seats."""

from collections.abc import Callable, Sequence
from math import atan2, hypot, tau

from sigil import Graphics, Path, kit, motion
from sigil.elements import canvas
from sigil.signals import computed, signal

from entrances.drawing import ASH, CAUGHT, INK, PALE, ROUND, WARM, caught_in, doll, drawn_by_chance, filled, ladder, present, stroked, words

COUNT, EVEN, EACH = 9, 8, 0.09                  # how many there are, and in the even company, and the seconds between two
CUES = [0.0, 0.05, 0.10, 0.30, 0.35, 0.40, 0.60, 0.65, 0.70]       # three threes, as a song would have them

ORIGINS: dict[str, tuple[dict, str, str]] = {
    "First": (dict(each=EACH), f"each={EACH}", "One after another."),
    "Last": (dict(each=EACH, origin="last"), 'origin="last"', "The same, from the other end."),
    "Center": (dict(each=EACH, origin="center"), 'origin="center"', "One cause, and the eye finds it. Of the eight, two go first."),
    "Edges": (dict(each=EACH, origin="edges"), 'origin="edges"', "Two causes, which meet. Of the eight, two are the last."),
    "An index": (dict(each=EACH, origin=2), "origin=2", "From whoever is spoken of."),
    "A list": (dict(each=CUES), "each=CUES", "A time for each, as cues are."),
}


def delays_of(said: dict, count: int) -> list[float]:
    """When each of a company sets out. A list of times is as long as the company."""
    if isinstance(said["each"], list):
        said = said | {"each": said["each"][:count]}
    return [motion.stagger(place, count=count, **said) for place in range(count)]


def company(pen: Graphics, delays: Sequence[float], time: float, floor: float, high: float, color=INK, room: float | None = None):
    """The dolls of a company as they stand at a moment, each growing from the floor, in the outline of its full height."""
    apart = (room or pen.width) / len(delays)
    for place, delay in enumerate(delays):
        doll(pen, apart * (place + 0.5), floor, high * present(time, delay, max(delays)), color)
    stroked(pen, INK, 1)
    pen.line(0, floor, room or pen.width, floor)


STEP, HIGH = 9, 48                              # of a ladder, and how high a doll is


def one_origin(delays: Sequence[float]):
    """The ladder, the company caught, and when each sets out."""
    count = len(delays)

    def draw(pen: Graphics):
        ladder(pen, delays, 0, 6, STEP, pen.width / 1.15, high=STEP - 2.5)
        floor = 6 + STEP * COUNT + 14 + HIGH
        company(pen, delays, CAUGHT, floor, HIGH)
        for place, delay in enumerate(delays):
            words(pen, f"{delay:.2f}"[1:] if delay < 1 else f"{delay:.2f}", pen.width / count * (place + 0.5), floor + 13, 9, ASH if delay > CAUGHT else INK, align="center")
    return draw


def even(delays: Sequence[float]):
    """A company of eight at the same moment, smaller, with when each sets out."""
    def draw(pen: Graphics):
        company(pen, delays, CAUGHT, 32, 30, ASH)
        for place, delay in enumerate(delays):
            words(pen, f"{delay:.2f}"[1:], pen.width / len(delays) * (place + 0.5), 44, 9, ASH if delay > CAUGHT else INK, align="center")
    return draw


def origins(time):
    """The six, each with a company of eight under the nine, and with one that goes on doing it."""
    figures = []
    for name, (said, code, says) in ORIGINS.items():
        delays = delays_of(said, COUNT)
        figures.append(kit.figure(
            canvas(one_origin(delays), height=6 + STEP * COUNT + 14 + HIGH + 18),
            canvas(even(delays_of(said, EVEN)), height=49),
            canvas(lambda pen, delays=delays: company(pen, delays, caught_in(time() + 0.18), 34, 32, WARM), height=36),
            label=name, code=code, caption=says))
    return kit.comparison(*figures)


# A house of seats, seen from above. An order of one's own is a line that ranks a seat.

COLUMNS, ROWS = 9, 6
FAR = hypot((COLUMNS - 1) / 2, (ROWS - 1) / 2)
SHUFFLED = drawn_by_chance(COLUMNS * ROWS)
SEATS = 0.8                                     # seconds, from the first to set out to the last

ORDERS: dict[str, tuple[Callable[[int, int], float], str]] = {
    "By column": (lambda column, row: column, "A wipe: whoever shares a column goes together, and it is one edge."),
    "By row": (lambda column, row: row, "The same edge, the other way."),
    "By both": (lambda column, row: column + row, "A diagonal, from the corner where both are 0."),
    "By distance": (lambda column, row: hypot(column - 4, row - 2.5), "A ring that grows. The corners come last, by themselves."),
    "By distance, eased": (lambda column, row: motion.ease("quad-in")(hypot(column - 4, row - 2.5) / FAR), "The middle is crowded together, and the far seats wait."),
    "By angle": (lambda column, row: atan2(column - 4, 2.5 - row) % tau, "A hand that goes round once, from the top."),
    "By chance": (lambda column, row: SHUFFLED[9 * row + column], "No cause to be found, so it is weather. A seed has it be the same each time."),
}


def fitted(rank: Callable[[int, int], float], total: float = SEATS) -> list[float]:
    """When each seat goes, by a rank of any sort: the lowest at 0 and the highest at the ``total``.

    A stagger fits a total to how many there are and not to how far the
    farthest is, so a rank that is no count is fitted here, and handed to it
    as a list of times.
    """
    ranks = [rank(column, row) for row in range(ROWS) for column in range(COLUMNS)]
    low, high = min(ranks), max(ranks)
    return [total * (each - low) / (high - low) for each in ranks]


DOWN, GAP = 21, 3


def seats(delays: Sequence[float], time: Callable[[], float], numbers: bool = True, chosen: Callable[[], int] | None = None):
    """Every seat with its delay, filled from its front as far as it has come."""
    def draw(pen: Graphics):
        across = (pen.width + GAP) / COLUMNS
        now, asked = time(), access(delays)
        last = max(asked)
        for seat, listed in enumerate(asked):
            delay = motion.stagger(seat, asked)
            x, y = across * (seat % COLUMNS), DOWN * (seat // COLUMNS)
            there = present(now, delay, last)
            wide, high = across - GAP, DOWN - GAP
            filled(pen, PALE)
            pen.rect(x, y, wide, high)
            filled(pen, INK)
            pen.rect(x, y + high * (1 - there), wide, high * there)
            said = f"{delay:.2f}".lstrip("0") if delay else "0"
            words(pen, said, x + wide / 2, y + high - 5.5, 9, "white" if there == 1 else ASH, 400, "center")
            if 0 < there < 1:                   # the figure is light as far as the seat is dark
                with pen.layer(clip=Path.rect(x, y + high * (1 - there), wide, high * there)):
                    words(pen, said, x + wide / 2, y + high - 5.5, 9, "white", 400, "center")
            if chosen is not None and seat == chosen():
                stroked(pen, WARM, 2)
                pen.rect(x + 1, y + 1, wide - 2, high - 2)
    return draw


def access(delays):
    return delays() if callable(delays) else delays


def own_orders(time):
    """Seven that are ranked by a line, and one from the seat that is clicked."""
    high = DOWN * ROWS
    figures = [kit.figure(canvas(seats(fitted(rank), lambda: CAUGHT), height=high), label=name, code=kit.source(rank).replace("lambda column, row: ", ""), caption=says)
               for name, (rank, says) in ORDERS.items()]
    chosen = signal(COLUMNS * 4 + 6)
    since = signal(None)

    delays = computed(lambda: fitted(lambda column, row: hypot(column - chosen() % COLUMNS, row - chosen() // COLUMNS)))
    now = computed(lambda: caught_in(time()) if since() is None else (time() - since()) % ROUND)
    house = canvas(seats(delays, now, chosen=chosen), height=high)

    def pick(event):
        across, down = house.to_local(event.x, event.y)
        column, row = int(motion.clamp(across / house.place.width, 0, 0.999) * COLUMNS), int(motion.clamp(down / high, 0, 0.999) * ROWS)
        chosen.set(COLUMNS * row + column)
        since.set(time())

    house.on_click = pick
    figures.append(kit.figure(house, label="From the seat you click", code="hypot(column - clicked[0], row - clicked[1])", caption="It goes on doing this, and empties from the far seats. The seat in red is the one."))
    return kit.comparison(*figures, columns=4)
