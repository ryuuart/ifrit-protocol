"""One message, opened: the pulses, the bits and the bytes of a frame with its fields boxed, and what a frame does not say alone."""


from sigil import Graphics, kit
from sigil.elements import Element, canvas, text
from sigil.signals import computed

from feed_doors.drawing import ASH, CELL, FAINT, INK, PAPER, RED, RULE, filled, line, pictured, stroked, words
from feed_doors.frames import BITS, LETTERS, PLACES, POSITION, ZONES, Name, Position, bits, latitudes, remainder

PREAMBLE = (0, 1, 3.5, 4.5)             # microseconds at which the four pulses before a frame begin
BEFORE = 8                              # microseconds from the first of them to the first bit
OPENED = 296
MEANS = {                               # what the number in each field of a frame about a place stands for
    "downlink format": lambda n: "sent without being asked", "capability": lambda n: "it is in the air", "address": lambda n: "this airframe, for as long as it flies",
    "type code": lambda n: "a place in the air", "surveillance status": lambda n: "no alarm", "antenna": lambda n: "two of them",
    "altitude": lambda n: f"25 × {(n >> 5) * 16 + (n & 15):,} − 1,000 = {25 * ((n >> 5) * 16 + (n & 15)) - 1000:,} ft",
    "time sync": lambda n: "not by the clock", "CPR format": lambda n: "odd: 59 zones" if n else "even: 60 zones",
    "latitude": lambda n: f"{n / PLACES:.4f} of the way up its zone", "longitude": lambda n: f"{n / PLACES:.4f} of the way along its zone",
    "parity": lambda n: "the whole frame divides by 1FFF409"}
LOW = {"downlink format": 2, "capability": 1, "type code": 3, "surveillance status": 2, "antenna": 1, "time sync": 2, "CPR format": 1}   # how far down each has its words


def opened(sky, now, address: int) -> Element:
    """The newest frame of where one flight is, from the air to its meaning."""
    def draw(pen: Graphics) -> None:
        now()
        if (address, Position) not in sky.newest:
            words(pen, "Nothing has been heard of it yet", 0, 20, 12, ASH)
            return
        _, frame = sky.newest[address, Position]
        number, unit = int.from_bytes(frame), pen.width / (BITS + BEFORE)

        def across(bit: float) -> float:
            return (BEFORE + bit) * unit

        # The microseconds, and the pulses in them.
        for mark in range(0, BEFORE + BITS + 1, 8):
            stroked(pen, RULE)
            pen.line(mark * unit, 12, mark * unit, 60)
            if mark < BEFORE + BITS:
                words(pen, f"{mark} µs" if not mark else mark, mark * unit + 3, 9, 9, ASH)
        halves = [any(place <= half / 2 < place + 0.5 for place in PREAMBLE) for half in range(2 * BEFORE)]
        for bit in range(BITS):
            set_ = number >> BITS - 1 - bit & 1
            halves += [set_, not set_]
        way = []
        for half, high in enumerate(halves):
            way += [(half * unit / 2, 24 if high else 54), ((half + 1) * unit / 2, 24 if high else 54)]
        stroked(pen, INK, 1.1)
        line(pen, way)
        words(pen, "a frame begins", 0, 76, 10, ASH)
        # The bits, and the bytes they come to.
        for bit in range(BITS):
            set_ = number >> BITS - 1 - bit & 1
            filled(pen, INK if set_ else CELL)
            pen.rect(across(bit) + 0.5, 66, unit - 1, 17)
            words(pen, set_, across(bit + 0.5), 78.5, 9.5, PAPER if set_ else ASH, align="center", face=kit.MONO)
        for place, byte in enumerate(frame):
            filled(pen, CELL)
            pen.rect(across(8 * place) + 0.5, 88, 8 * unit - 1, 20)
            words(pen, f"{byte:02X}", across(8 * place + 4), 102.5, 13, INK, 500, "center", kit.MONO)
        # The fields, through all three.
        for field in POSITION:
            name, first, count = field
            value, left, wide = bits(frame, field), across(first), count * unit
            told = name in ("altitude", "latitude", "longitude")
            stroked(pen, RED if told else INK, 1.6 if told else 1)
            pen.rect(left, 19, wide, 93)
            down = 128 + 42 * LOW.get(name, 0)
            stroked(pen, RED if told else FAINT, 1)
            pen.line(left + 0.5, 112, left + 0.5, down + 25)
            if name in ("address", "parity"):
                shown = f"{value:06X}"
            else:
                shown = f"{value:,}"
            words(pen, name, left + 5, down, 11, RED if told else INK, 700)
            words(pen, shown, left + 5, down + 14, 11, RED if told else INK, face=kit.MONO)
            words(pen, MEANS[name](value), left + 5, down + 27, 10, ASH)

    return kit.figure(pictured(draw, OPENED, background=PAPER), caption="In red are height and place. A 1 is a pulse in the first half of its microsecond and a 0 one in the "
                      "second half, so every frame has 112 pulses. The fields are not whole bytes: an altitude is 12 bits, and begins and ends where it has to.")


def lettered(sky, now, address: int) -> Element:
    """The frame of a name, six bits to a letter."""
    def draw(pen: Graphics) -> None:
        now()
        frame = sky.newest.get((address, Name), (0, b""))[1]
        if not frame:
            return
        wide = (pen.width - 24) / 8
        for place in range(8):
            code = bits(frame, ("letter", 40 + 6 * place, 6))
            left = 12 + place * wide
            for bit in range(6):
                set_ = code >> 5 - bit & 1
                filled(pen, INK if set_ else PAPER)
                pen.rect(left + 2, 14 + 13 * bit, wide - 4, 12)
                words(pen, set_, left + wide / 2, 23.5 + 13 * bit, 9.5, PAPER if set_ else ASH, align="center", face=kit.MONO)
            words(pen, code, left + wide / 2, 108, 10, ASH, align="center", face=kit.MONO)
            words(pen, "␣" if LETTERS[code] == " " else LETTERS[code], left + wide / 2, 134, 22, FAINT if LETTERS[code] == " " else INK, 700, "center")

    return kit.figure(pictured(draw, 150), label="A letter is six bits", caption="A is 1, Z is 26, 0 is 48 and a space is 32. The name comes in a frame of its own every five seconds. Until the first has come, an aircraft is only its address.")


def zoned(sky, now, address: int) -> Element:
    """The latitudes that each half of a place may mean, and the one that both do."""
    def halves():
        now()
        found = sky.pairs.halves.get((address, 0)), sky.pairs.halves.get((address, 1))
        return tuple(half[1] for half in found) if all(found) else None

    kept = computed(halves)

    def draw(pen: Graphics) -> None:
        if (both := kept()) is None:
            return
        low, high = 0, 90
        def across(latitude: float) -> float:
            return 14 + (pen.width - 28) * (latitude - low) / (high - low)
        rows = [[each for each in latitudes(half) if low <= each <= high] for half in both]
        for row, places in enumerate(rows):
            filled(pen, PAPER)
            pen.rect(14, 26 + 33 * row, pen.width - 28, 17)
            for place in places:
                stroked(pen, INK, 1.4)
                pen.line(across(place), 26 + 33 * row, across(place), 43 + 33 * row)
            words(pen, f"{('even', 'odd')[row]} frame, {ZONES - row} zones: one latitude in each", 14, 21 + 33 * row, 9.5, ASH)
        gaps = [(even, 60 * min(abs(even - odd) for odd in rows[1])) for even in rows[0]]
        nearest = min(gaps, key=lambda gap: gap[1])
        for even, gap in gaps:
            met = (even, gap) == nearest
            filled(pen, RED if met else INK)
            pen.rect(across(even) - 2.5, 134 - 0.75 * gap, 5, max(0.75 * gap, 2))
            if met:
                stroked(pen, RED, 1.6)
                pen.line(across(even), 26, across(even), 134)
                words(pen, f"{even:.2f}° north", across(even) + 6, 97, 11, RED, 700)
        words(pen, "how many miles the two are apart", 14, 145, 9.5, ASH)

    return kit.figure(pictured(draw, 150), label="One frame does not say where", caption="A frame gives the place within a zone and not which zone (compact position reporting, CPR). Even frames cut the world into 60 zones and odd ones into 59, so only one latitude fits both.")


# What is changed on the way, and what the parity says of it.

SYNDROMES = [remainder((1 << bit).to_bytes(14)) for bit in range(BITS)]


def changed(sky, now, address: int) -> Element:
    """One frame as it was, with one bit changed, with two, and with its last three bytes lost, and what is left of each when it is divided."""
    def frame() -> bytes:
        now()
        return sky.newest.get((address, Position), (0, bytes(14)))[1]

    faults = (("Nothing", ()), ("One bit", (60,)), ("Two bits", (47, 81)), ("The end, lost", tuple(range(88, 112))))
    whole = computed(frame)

    def came(bits_: tuple[int, ...]) -> bytes:
        number = int.from_bytes(whole())
        if len(bits_) > 2:
            return whole()[:11]
        for bit in bits_:
            number ^= 1 << BITS - 1 - bit
        return number.to_bytes(14)

    def shown(bits_: tuple[int, ...]) -> Element:
        def draw(pen: Graphics) -> None:
            number = int.from_bytes(came(bits_)) << (24 if len(bits_) > 2 else 0)
            for bit in range(BITS):
                x, y = (bit % 56) * pen.width / 56, 9 * (bit // 56)
                set_, bad = number >> BITS - 1 - bit & 1, bit in bits_
                if bad and len(bits_) > 2:
                    stroked(pen, RED, 0.8)
                    pen.rect(x + 1, y + 1, pen.width / 56 - 2, 6)
                    continue
                filled(pen, RED if bad else INK if set_ else FAINT)
                pen.rect(x + 0.5, y + (0 if set_ else 5), pen.width / 56 - 1, 8 if set_ else 3)
        return canvas(draw, height=18, width="100%")

    def left(bits_: tuple[int, ...]):
        def said() -> str:
            raw = came(bits_)
            return "–" if len(raw) < 14 else f"{remainder(raw):06X}"
        return computed(said)

    fates = ("kept", "thrown away", "thrown away", "refused: too short")
    rows = [(name, shown(bits_), text(left(bits_), classes="code"), fate) for (name, bits_), fate in zip(faults, fates)]
    singles = len({*SYNDROMES})
    pairs = sum(1 for a in range(BITS) for b in range(a) if SYNDROMES[a] ^ SYNDROMES[b] == 0)
    return kit.figure(kit.table(rows, heads=("Changed on the way", "the frame", "remainder", "and it is"), left=(1, 2, 3), grid_template_columns="120px 1fr 66px 116px"),
                      label="Parity", code="remainder(frame) == 0",
                      caption=f"A sound frame leaves the remainder 0. The {BITS} ways to change one bit leave {singles} different remainders, so that bit could be found and put right. Of the {BITS * (BITS - 1) // 2:,} ways to change two, {pairs or 'none'} leaves 0, so no such frame passes. This reader mends nothing: the next frame is half a second away.")


def heard_now(sky, now, time) -> Element:
    """The newest frame of each aircraft as it came, running by."""
    def one(place: int):
        def said() -> str:
            now()
            found = sorted(((at, address, frame) for (address, _), (at, frame) in sky.newest.items()), reverse=True)
            if place >= len(found):
                return "·" * 28
            return found[place][2].hex().upper()
        return text(computed(said), font_family=kit.MONO, font_size=12, white_space="nowrap")
    return kit.ticker(*(one(place) for place in range(8)), scrolled=computed(lambda: 36 * time()), gap=26, height=20)


def section(sky, now, time, address: int) -> list[Element]:
    return [heard_now(sky, now, time), opened(sky, now, address),
            kit.columns(lettered(sky, now, address), zoned(sky, now, address), changed(sky, now, address), spans=(3, 4, 5))]
