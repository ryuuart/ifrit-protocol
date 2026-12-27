"""The patch read in four ways: as it lies, by one cord, as a diagram, and by what every jack carries; and the same with one plug elsewhere."""

from collections.abc import Callable

import numpy as np

from sigil import Frame, Graphics, Image, kit, paths, route, shapes, use_bounds, use_frame
from sigil.color import with_alpha
from sigil.elements import Element, box, canvas, image, text
from sigil.signals import Readable, computed, signal
from wires_function.case import TOPS, WAY, WIDE, Case, Round
from wires_function.cords import Look, Points, cord, hung
from wires_function.modules import HEIGHT, MODULES, ROWS, UNIT, socket
from wires_function.patch import RATE, ROUND, Cord, Jack, Volts, carried, strikes

PALETTE = kit.PALETTE


def crossed(lines: list[Points]) -> int:
    return len(paths.crossings(*(shapes.curve(points.tolist()) for points in lines), width=1))


def counted(case: Case) -> Readable[int]:
    """How often the cords cross as they lie, counted twice a second."""
    count = signal(0)

    @use_frame(time_step=0.5)
    def recount(_: Frame):
        count.set(crossed([points for _, points in case.lying()]))

    return count


def key(case: Case, says: dict[str, str]) -> Element:
    """A piece of each cord with what it carries, and how many there are of it and how long they are together."""
    def piece(look: Look) -> Callable[[Graphics], None]:
        return lambda pen: cord(pen, hung((14, 10), (92, 10), 80), look, wide=6.5)

    def alike(name: str) -> list:
        case.patched()
        return [strand for strand in case.strands if strand.carries == name]

    def of(name: str) -> tuple:
        return (canvas(piece(case.looks[name]), width=106, height=27), says[name], computed(lambda: f"{len(alike(name))}"),
                computed(lambda: f"{sum(strand.millimetres for strand in alike(name)) / 1000:.2f} m"))

    return kit.table([of(name) for name in case.looks], heads=("", "a cord of this colour carries", "cords", "in all"), left=[1],
                     grid_template_columns="112px 1fr auto auto")


def tangle(case: Case, spoken: Callable[[Cord], bool] | None = None) -> Element:
    """The cords without their panels, over a dot for each jack. Those that are spoken of are in red and the others stand back."""
    def draw(pen: Graphics):
        scale = pen.width / WIDE
        pen.scale(scale)
        pen.translate(0, -172)
        pen.no_stroke()
        pen.fill(PALETTE.sky)
        for jack in case.ports:
            pen.circle(*case.at(jack), 7)
        pen.no_fill()
        pen.stroke_linecap("round")
        for strand, points in sorted(case.lying(), key=lambda each: bool(spoken and spoken(each[0].cord))):
            line = shapes.curve(points.tolist())
            if spoken is None:
                pen.stroke([(case.looks[strand.carries].color, 6.5), (case.looks[strand.carries].edge, 9.5)])
            else:
                pen.stroke([(PALETTE.warm, 7), (PALETTE.cell, 14)] if spoken(strand.cord) else [(PALETTE.rule, 6)])
            pen.path(line)
            if spoken and spoken(strand.cord):
                pen.no_stroke()
                pen.fill(PALETTE.warm)
                for end in (points[0], points[-1]):
                    pen.circle(*end, 11)
                pen.no_fill()

    return canvas(draw)


#: Where each half of a module stands in the diagram: how many cords from the hand, and how far down.
STEPS: dict[tuple[str, str], tuple[float, float]] = {
    ("Hand", ""): (0, 1.5), ("Noise", ""): (0, 3), ("Fall", ""): (1, 0.3), ("Copy", ""): (2, 0.1), ("Turn over", "A"): (3, 1),
    ("Clock", ""): (4, 1.4), ("Strike", ""): (5, 1.4), ("Walk", ""): (5, 3), ("Level", "A"): (6, 0.75), ("Level", "B"): (7, 1.9),
    ("Turn over", "B"): (6, 3), ("Filter", ""): (7, 0.8), ("Scope", ""): (8, 0), ("Mix", ""): (8, 1.2), ("Room", ""): (9, 1.2),
    ("Out", ""): (10, 1.2),
}
HEAD, ROW = 45, 11      # the units of a box over its first jack, and from each jack to the next


def half(jack: Jack) -> tuple[str, str]:
    """The part of a module a jack is of: two of them are two alike in one panel."""
    return jack[0], jack[1][0] if jack[0] in ("Turn over", "Level") else ""


def diagram(case: Case, height: float) -> tuple[Element, Readable[int]]:
    """The same list drawn from left to right by what feeds what, each box with what it gives over the round and the jacks in use."""
    wide, high, top = 84, HEAD + 3 * ROW, 14
    pitch, down = (WIDE - wide - 20) / 10, (height - high - top - 12) / 3
    gives: dict[tuple[str, str], Jack] = {}
    for jack in case.ports:
        if MODULES[jack[0]].jacks[jack[1]].carries:
            gives.setdefault(half(jack), jack)

    def trace(part: tuple[str, str]) -> Callable[[Graphics], None]:
        def draw(pen: Graphics):
            if part not in gives:
                return
            volts = case.volts()[gives[part]].reshape(90, -1)
            low, most = volts.min(1), volts.max(1)
            peak = max(float(np.abs(volts).max()), 0.02)
            x = np.linspace(0, pen.width, 90)
            base = pen.height * (0.5 if low.min() < -0.01 else 0.95)
            tall = pen.height * (0.48 if low.min() < -0.01 else 0.9) / peak
            pen.stroke(PALETTE.foreground)
            pen.stroke_width(0.8)
            pen.lines(np.column_stack((x, base - tall * low + 0.4, x, base - tall * most - 0.4)))

        return draw

    @computed
    def met() -> list[tuple[Jack, Jack, float, float]]:
        """Every cord that joins two jacks, and how far down the side of its two boxes: in the order of where each goes, so that few cross."""
        cords = case.whole(case.patched())

        def rank(jack: Jack, others: list[Jack]) -> int:
            return sorted(dict.fromkeys(others), key=lambda each: (STEPS[half(each)][1], each)).index(jack)

        found = []
        for source, target in cords:
            row = rank(target, [to for one, to in cords if half(one) == half(source)])
            into = [(one, to) for one, to in cords if half(to) == half(target)]
            to_row = sorted(into, key=lambda each: (STEPS[half(each[0])][1], each[1])).index((source, target))
            found.append((source, target, HEAD + ROW * row, HEAD + ROW * to_row))
        return found

    def tall(part: tuple[str, str]) -> Readable[float]:
        return computed(lambda: 9 + max([HEAD, *(y for source, _, y, _ in met() if half(source) == part),
                                         *(y for _, target, _, y in met() if half(target) == part)]))

    boxes = {}
    for part, (step, row) in STEPS.items():
        name, letter = part
        boxes[part] = box(text(f"{name} {letter}".strip(), font_size=10.5, font_weight=600), canvas(trace(part), height=15, flex_shrink=0),
                          position="absolute", left=round(10 + step * pitch), top=round(top + row * down), width=wide, height=tall(part),
                          padding=(4, 6), gap=1, background=PALETTE.background, border=f"1px solid {PALETTE.foreground}")
    at = {part: use_bounds(thing) for part, thing in boxes.items()}

    def lines() -> list[tuple[Jack, object]]:
        found = []
        for index, (source, target, y, to_y) in enumerate(met()):
            out, into = at[half(source)](), at[half(target)]()
            found.append((target, route.wire((out.x, out.y + y, out.width, 0), (into.x, into.y + to_y, into.width, 0), source_side="right",
                                             target_side="left", corner_radius=5, clearance=6 + 2.5 * (index % 4))))
        return found

    def draw(pen: Graphics):
        pen.translate(-hold().x, -hold().y)
        pen.no_fill()
        for target, line in lines():
            spoken = target in WAY
            pen.stroke([(PALETTE.warm if spoken else PALETTE.foreground, 2.4 if spoken else 1.3), (PALETTE.cell, 5)])
            pen.path(line)

    def names(pen: Graphics):
        pen.translate(-hold().x, -hold().y)
        pen.no_stroke()
        pen.text_style(kit.SANS, 8.5, font_weight=400)
        for source, target, y, to_y in met():
            out, into = at[half(source)](), at[half(target)]()
            for jack, x, down, side in ((source, out.x + out.width - 5, out.y + y, "right"), (target, into.x + 5, into.y + to_y, "left")):
                pen.fill(PALETTE.warm if target in WAY else PALETTE.ash)
                pen.text_align(side)
                pen.text(jack[1], x, down + 3)
        pen.text_align("left")

    field = box(canvas(draw, position="absolute", inset=0), *boxes.values(), canvas(names, position="absolute", inset=0), position="relative",
                height=height, background=PALETTE.cell)
    hold = use_bounds(field)
    return field, computed(lambda: len(paths.crossings(*(line for _, line in lines()), width=1)))


def pile(order: tuple[int, ...], looks: list[Look]) -> Element:
    """Three cords that cross, patched in an order: the last lies on all that is under it, the whole way."""
    ends = [((34, 30), (330, 30), 336), ((100, 30), (262, 30), 240), ((180, 30), (338, 76), 220)]

    def draw(pen: Graphics):
        with pen.state():
            pen.scale(UNIT)
            for place in {end for start, to, _ in ends for end in (start, to)}:
                socket(pen, place[0] / UNIT, place[1] / UNIT)
        for index in order:
            start, end, length = ends[index]
            cord(pen, hung(start, end, length), looks[index])

    return canvas(draw)


# What the jacks carry.


LANES: list[tuple[Jack, str, str]] = [
    (("Hand", "gate"), "The hand", "a gate, open or shut"),
    (("Fall", "out"), "The fall", "5 volts down to none"),
    (("Turn over", "A out"), "The fall, turned over", "a volt is an octave"),
    (("Clock", "pulse"), "The clock", "a pulse for each strike"),
    (("Strike", "out"), "The strike", "to a third in 12 milliseconds"),
    (("Level", "A out"), "At its level", "as loud as the fall is high"),
    (("Turn over", "B out"), "By chance", "a pitch a little off at each"),
    (("Level", "B out"), "The noise", "as loud as that, and as short"),
    (("Filter", "band"), "The filter", "rings at each"),
    (("Room", "left"), "The room", "and what is heard"),
]


def folded(volts: Volts, count: int) -> tuple[np.ndarray, np.ndarray]:
    """The least and the most of each of so many stretches, so that no pulse falls between two columns."""
    rows = volts[:len(volts) // count * count].reshape(count, -1)
    low, most = rows.min(1), rows.max(1)
    # Each reaches to where the one before it ended, so that a step is a line and no gap.
    return np.minimum(low, np.append(most[:1], most[:-1])), np.maximum(most, np.append(low[:1], low[:-1]))


def ratios(seconds: np.ndarray) -> np.ndarray:
    """Each time between two strikes, as a share of the time before it."""
    between = np.diff(seconds)
    return between[1:] / between[:-1]


def told(seconds: np.ndarray) -> tuple[str, str]:
    """How long each wait is beside the one before, as a figure and in words that are true of all of them."""
    shares = ratios(seconds)
    if not len(seconds):
        return "\N{EM DASH}", "Nothing strikes."
    if not len(shares):
        return "\N{EM DASH}", "It strikes once." if len(seconds) == 1 else "It strikes twice, and there is one wait alone."
    middle, least, most = float(np.median(shares)), float(shares.min()), float(shares.max())
    if most - least < 0.02:
        same = "as long as the one before" if abs(middle - 1) < 0.005 else f"{middle:.2f} as long as the one before"
        said = f"Each {'bounce' if middle < 0.995 else 'wait'} lasts {same}."
    elif least > 0.995 or most < 1.005:
        way = "longer" if least > 0.995 else "shorter"
        return f"{shares[0]:.2f}", f"Each wait is {way} than the one before: {shares[0]:.2f} times as long at first, {shares[-1]:.2f} times at the end."
    else:
        said = f"No wait tells of the next: this is the middle, from {least:.2f} to {most:.2f}."
    return f"{middle:.2f}", said


def heading(case: Case) -> tuple[str, str]:
    """What the patch is at this moment, and what there is at each strike."""
    now = case.round()
    if now:
        return now.name, now.touch
    return ("Another patch", "how loud each strike is") if len(case.struck()[0]) else ("Silence", "no strike is heard")


def apart(seconds: np.ndarray, which: int) -> str:
    """The milliseconds between the first two strikes or the last, or a dash where there are not two."""
    return f"{1000 * np.diff(seconds)[which]:.0f} ms" if len(seconds) > 1 else "\N{EM DASH}"


def arcs(seconds: np.ndarray, moments: np.ndarray) -> np.ndarray:
    """How high a ball is that touches the ground at each of these seconds, as a share of its highest: up and down again, as things fall."""
    place = np.searchsorted(seconds, moments, side="right")
    flies = (place > 0) & (place < len(seconds))
    start, end = seconds[np.where(flies, place - 1, 0)] if len(seconds) else 0, seconds[np.where(flies, place, 0)] if len(seconds) else 0
    longest = float(np.diff(seconds).max(initial=1e-9))
    return np.where(flies, 4 * (moments - start) * (end - moments) / longest ** 2, 0)


def course(struck: tuple[np.ndarray, np.ndarray], moments: np.ndarray) -> np.ndarray:
    """What is seen of the strikes: where a ball is, if each wait is the same share of the last and less, and if not how loud each is, dying away."""
    seconds, loud = struck
    shares = ratios(seconds)
    if len(shares) and np.ptp(shares) < 0.02 and shares.max() < 0.97:
        return arcs(seconds, moments)
    if not len(seconds):
        return np.zeros_like(moments)
    place = np.searchsorted(seconds, moments, side="right") - 1
    return np.where(place >= 0, loud[place] * np.exp(-(moments - seconds[place]) / 0.05), 0)


def drawn(pen: Graphics, high: np.ndarray, wide: float, ground: float, tall: float, width: float = 1.4) -> None:
    """A height for each moment of the round, evenly far apart, as a line over the ground."""
    pen.no_fill()
    pen.stroke(PALETTE.foreground)
    pen.stroke_width(width)
    pen.polygon(np.column_stack((np.linspace(0, wide, len(high)), ground - tall * high)), closed=False)


def every(count: int) -> np.ndarray:
    return np.linspace(0, ROUND, count)


def ruler(case: Case, **declared) -> Element:
    return kit.timeline([(second / ROUND, "0 s" if second == 0 else f"{second}") for second in range(5)],
                        at=computed(lambda: case.phase() / ROUND), **declared)


def strikes_seen(case: Case, high: float) -> Element:
    """The strikes of the round as large as the sheet has room for, with where it is in it."""
    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(PALETTE.foreground)
        pen.rect(0, pen.height - 1, pen.width, 1)
        drawn(pen, course(case.struck(), every(2400)), pen.width, pen.height - 2, pen.height - 16, 2)

    def marked(pen: Graphics):
        moment = case.phase()
        pen.no_stroke()
        pen.fill(PALETTE.warm)
        pen.circle(pen.width * moment / ROUND, pen.height - 10 - (pen.height - 22) * float(course(case.struck(), np.array([moment]))[0]), 9)

    return box(box(canvas(draw, position="absolute", inset=0), canvas(marked, position="absolute", inset=0), position="relative", height=high),
               ruler(case, margin_top=4))


def traces(case: Case, lane: float = 40, air: float = 104) -> Element:
    """The ball, and everything it is made of under one ruler, in volts, with a hairline down through all of it at each strike."""
    left, right = 172, 44
    deep = air + lane * len(LANES)

    def named(pen: Graphics, foot: float, name: str, says: str):
        pen.no_stroke()
        pen.fill(PALETTE.rule)
        pen.rect(0, foot + 6.5, pen.width, 0.5)
        pen.fill(PALETTE.foreground)
        pen.text_style(kit.SANS, 12, font_weight=500)
        pen.text(name, 0, foot - 13)
        pen.fill(PALETTE.ash)
        pen.text_style(kit.SANS, 10.5, font_weight=400)
        pen.text(says, 0, foot)

    def draw(pen: Graphics):
        wide, volts, seconds = pen.width - left - right, case.volts(), case.struck()[0]
        pen.no_stroke()
        pen.fill(with_alpha(PALETTE.sky, 0.55))
        for second in seconds:
            pen.rect(left + wide * second / ROUND - 0.3, 0, 0.6, deep)
        named(pen, air - 7, *heading(case))
        with pen.state():
            pen.translate(left, 0)
            drawn(pen, course(case.struck(), every(2400)), wide, air - 7, air - 28)
        x = left + wide * np.arange(900) / 900
        for row, (jack, name, says) in enumerate(LANES):
            low, most = folded(volts[jack], 900)
            least, top = min(0.0, float(low.min())), float(most.max()) if most.max() > 0.001 else 1.0
            foot, tall = air + lane * (row + 1) - 7, lane - 12
            scale = tall / (top - least)
            pen.stroke(PALETTE.foreground)
            pen.stroke_width(1.1)
            pen.lines(np.column_stack((x, foot - scale * (low - least) + 0.5, x, foot - scale * (most - least) - 0.5)))
            named(pen, foot, name, says)
            pen.text_align("right")
            digits = 0 if top >= 1 else 1 if top >= 0.1 else 2
            pen.text(f"{top:.{digits}f} V", pen.width, foot - tall + 8)
            pen.text(f"{least:.{digits}f}".replace("-", "\N{MINUS SIGN}") if least < -0.001 else "0", pen.width, foot + 1)
            pen.text_align("left")

    def marked(pen: Graphics):
        wide, moment = pen.width - left - right, case.phase()
        pen.no_stroke()
        pen.fill(PALETTE.warm)
        x = left + wide * moment / ROUND
        pen.rect(x - 0.75, air - 7, 1.5, deep - air + 7)
        pen.circle(x, air - 7 - 6 - (air - 28) * float(course(case.struck(), np.array([moment]))[0]), 6)

    return box(box(canvas(draw, position="absolute", inset=0), canvas(marked, position="absolute", inset=0), position="relative", height=deep),
               ruler(case, margin=(4, right, 0, left)))


CURVES = {"logarithmic": "Each time is 0.82 of the one before, to the end.", "linear": "It loses much at first, and then hardly any.",
          "exponential": "It is nearly still at once, and then will not rest."}


def by_curve(patch: tuple[Cord, ...]) -> Element:
    """The same patch with the knob of the fall at each of its three curves, as a ratio and as the ball it would be."""
    struck = {name: strikes(carried(patch, name))[0] for name in CURVES}
    chart = kit.chart({name: list(enumerate(ratios(seconds)[:16].tolist(), 2)) for name, seconds in struck.items()}, x=(1, 17), y=(0.4, 1), y_ticks=(0.4, 0.6, 0.8, 1),
                      x_ticks={2: "bounce 2", 6: "6", 10: "10", 14: "14"}, marked="logarithmic",
                      names_at={"logarithmic": 14, "linear": 2.4, "exponential": 7}, height=196)

    def ball(seconds: np.ndarray) -> Callable[[Graphics], None]:
        def draw(pen: Graphics):
            pen.no_stroke()
            pen.fill(PALETTE.sky)
            pen.rect(0, pen.height - 1, pen.width, 0.6)
            drawn(pen, arcs(seconds, every(1200)), pen.width, pen.height - 1, pen.height - 6)

        return draw

    return box(kit.figure(chart, label="The time between two strikes, as a share of the time before"),
               *(kit.figure(canvas(ball(seconds), height=46), label=f"The knob at {name}", caption=CURVES[name])
                 for name, seconds in struck.items()), gap=14)


# One plug, elsewhere.


def spectrogram(volts: Volts, wide: int = 280, highest: float = 1000) -> Image:
    """How much there is of each pitch at each moment, in ink."""
    size = 512
    padded = np.concatenate((np.zeros(size // 2), volts, np.zeros(size)))
    starts = np.linspace(0, len(volts) - 1, wide).astype(int)
    found = np.abs(np.fft.rfft(padded[starts[:, None] + np.arange(size)] * np.hanning(size), 2 * size))
    found = found[:, 3:int(highest * 2 * size / RATE)].T[::-1]
    share = np.clip(1 + np.log10(np.maximum(found / found.max(), 1e-9)) / 2.3, 0, 1)
    pixels = np.zeros((*share.shape, 4), np.uint8)
    pixels[..., :3] = 20, 20, 16
    pixels[..., 3] = 255 * share ** 1.3
    return Image.from_rgba8(share.shape[1], share.shape[0], pixels.tobytes())


def whereabouts(case: Case, source: Jack | None, target: Jack) -> Callable[[Graphics], None]:
    """The part of the upper row the cord goes about in: its panels in outline, its two jacks by name and the cord at its own length."""
    left, right, top = 86, 704, TOPS[0] + 62 * UNIT
    length = case.wanderer.length

    def draw(pen: Graphics):
        scale = pen.width / (right - left)
        pen.scale(scale)
        pen.translate(-left, -top)
        pen.text_style(kit.SANS, 10 / scale, font_weight=600)
        pen.text_align("center")
        for name in (*ROWS[0][:6], "Strike", "Level", "Mix"):      # and a gap where the filter is out
            x, y = case.home[name]
            wide = MODULES[name].wide * UNIT
            pen.stroke(PALETTE.rule)
            pen.stroke_width(1 / scale)
            pen.fill(PALETTE.background)
            pen.rect(x, y, wide, HEIGHT * UNIT)
            pen.no_stroke()
            pen.fill(PALETTE.sky)
            pen.text(name, x + wide / 2, y + 16.5 * UNIT)
        for jack in case.ports:
            if jack[0] not in ROWS[0][:6]:
                continue
            x, y = np.add(case.home[jack[0]], np.multiply(MODULES[jack[0]].jacks[jack[1]][:2], UNIT))
            pen.no_stroke()
            pen.fill(PALETTE.foreground if jack in (source, target) else PALETTE.rule)
            pen.circle(x, y, 9)
        ends = [None if jack is None else tuple(np.add(case.home[jack[0]], np.multiply(MODULES[jack[0]].jacks[jack[1]][:2], UNIT)).tolist())
                for jack in (source, target)]
        x, y = ends[1]
        # With its other plug in nothing it hangs straight down, as far as it is long.
        points = hung(*ends, length) if ends[0] else np.linspace((x, y + length), (x, y), 28)
        cord(pen, points, case.looks["pitch"], wide=9, free=(ends[0] is None, False))
        pen.no_stroke()
        pen.fill(PALETTE.foreground)
        for jack, place, side in zip((source, target), ends, ("right", "left")):
            if jack:            # to the outer side of each, where the cord does not go
                said = f"{jack[0]} {jack[1]}"
                across, x, y = pen.text_layout(said).width + 6 / scale, place[0] + (9 if side == "right" else -9), place[1] - 13 / scale
                pen.fill(PALETTE.background)
                pen.rect(x - across + 3 / scale if side == "right" else x - 3 / scale, y - 10 / scale, across, 13 / scale)
                pen.fill(PALETTE.foreground)
                pen.text_align(side)
                pen.text(said, x, y)
        pen.text_align("left")

    return draw


def elsewhere(case: Case, each: Round) -> Element:
    """The whole patch with one plug of one cord in another jack: where that is, what is heard, and at what pitches."""
    volts = carried(case.with_source(each.source), case.curve)
    heard, (seconds, _) = volts["Mix", "out"], strikes(volts)

    def wave(pen: Graphics):
        low, most = folded(heard, int(pen.width))
        scale = 0.48 * pen.height / max(float(np.abs(heard).max()), 1e-9)
        x = np.arange(len(low)) + 0.5
        pen.stroke(PALETTE.foreground)
        pen.stroke_width(1)
        pen.lines(np.column_stack((x, pen.height / 2 - scale * low + 0.4, x, pen.height / 2 - scale * most - 0.4)))

    return kit.figure(
        kit.well(whereabouts(case, each.source, case.pulled), height=280, padding=0), canvas(wave, height=74),
        image(spectrogram(heard), width="100%", height=84, object_fit="fill"),
        kit.output({"strikes": f"{len(seconds)}", "first apart": apart(seconds, 0), "last apart": apart(seconds, -1)}),
        label=each.name, code=f"source = {each.source}".replace("'", '"'), caption=each.caption)
