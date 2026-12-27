"""The patch read in four ways: as it lies, by one cord, as a diagram, and by what every jack carries; and the same with one plug elsewhere."""

from collections.abc import Callable

import numpy as np

from sigil import Frame, Graphics, Image, kit, paths, route, shapes, use_bounds, use_frame
from sigil.color import with_alpha
from sigil.elements import Element, box, canvas, image, text
from sigil.signals import Readable, computed, signal
from wires_function.case import WAY, WIDE, Case
from wires_function.cords import Look, Points, cord, hung
from wires_function.modules import UNIT, socket
from wires_function.patch import RATE, ROUND, Cord, Jack, Volts, bounces, carried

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
        pen.translate(0, -90)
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
    ("Hand", ""): (0, 1.8), ("Noise", ""): (0, 3.1), ("Fall", ""): (1, 0.2), ("Copy", ""): (2, 0.2), ("Turn over", "A"): (3, 1),
    ("Clock", ""): (4, 1.5), ("Strike", ""): (5, 1.5), ("Walk", ""): (5, 3.1), ("Level", "A"): (6, 0.6), ("Level", "B"): (6, 2.05),
    ("Turn over", "B"): (6, 3.1), ("Filter", ""): (7, 1), ("Scope", ""): (8, 0), ("Mix", ""): (8, 1.6), ("Room", ""): (9, 1.6),
    ("Out", ""): (10, 1.6),
}


def half(jack: Jack) -> tuple[str, str]:
    """The part of a module a jack is of: two of them are two alike in one panel."""
    return jack[0], jack[1][0] if jack[0] in ("Turn over", "Level") else ""


def diagram(case: Case, height: float) -> tuple[Element, Readable[int]]:
    """The same list drawn from left to right by what feeds what, each box with what it gives over the round."""
    wide, high, top = 76, 50, 16
    pitch, down = (WIDE - wide - 20) / 10, (height - high - top - 16) / 3.1
    gives = {}
    for (name, jack), port in case.ports.items():
        from_it = half((name, jack))
        if (name, jack) in case.volts.peek():
            gives.setdefault(from_it, (name, jack))

    def trace(part: tuple[str, str]) -> Callable[[Graphics], None]:
        def draw(pen: Graphics):
            if part not in gives:
                return
            volts = case.volts()[gives[part]].reshape(90, -1)
            low, most = volts.min(1), volts.max(1)
            peak = max(float(np.abs(volts).max()), 0.5)
            x = np.linspace(0, pen.width, 90)
            base = pen.height * (0.5 if low.min() < -0.1 else 0.95)
            tall = pen.height * (0.48 if low.min() < -0.1 else 0.9) / peak
            pen.stroke(PALETTE.foreground)
            pen.stroke_width(0.8)
            pen.lines(np.column_stack((x, base - tall * low + 0.4, x, base - tall * most - 0.4)))

        return draw

    boxes = {}
    for part, (step, row) in STEPS.items():
        name, letter = part
        boxes[part] = box(text(f"{name} {letter}".strip(), font_size=10.5, font_weight=600), canvas(trace(part), height=20),
                          position="absolute", left=round(10 + step * pitch), top=round(top + row * down), width=wide, height=high,
                          padding=(4, 6), gap=2, background=PALETTE.background, border=f"1px solid {PALETTE.foreground}")
    at = {part: use_bounds(thing) for part, thing in boxes.items()}

    def lines() -> list[tuple[Cord, object]]:
        """Each side of a box shares out the wires that meet there, in the order of what they come from."""
        cords = [cord for cord in case.patched() if None not in cord]
        found = []
        for source, target in cords:
            out, into = at[half(source)](), at[half(target)]()
            leave = sorted({(at[half(t)]().y, t) for s, t in cords if half(s) == half(source)})
            enter = sorted({(at[half(s)]().y, t) for s, t in cords if half(t) == half(target)})
            y = out.y + out.height * (leave.index((into.y, target)) + 1) / (len(leave) + 1)
            to_y = into.y + into.height * (enter.index((out.y, target)) + 1) / (len(enter) + 1)
            found.append(((source, target), route.wire((out.x, y, out.width, 0), (into.x, to_y, into.width, 0), source_side="right",
                                                       target_side="left", corner_radius=7, clearance=9 + 3 * leave.index((into.y, target)))))
        return found

    def draw(pen: Graphics):
        pen.translate(-hold().x, -hold().y)
        pen.no_fill()
        for (source, target), line in lines():
            spoken = target in WAY
            pen.stroke([(PALETTE.warm if spoken else PALETTE.foreground, 2.4 if spoken else 1.3), (PALETTE.cell, 5)])
            pen.path(line)

    field = box(canvas(draw, position="absolute", inset=0), *boxes.values(), position="relative", height=height, background=PALETTE.cell)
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


# What every jack carries.


LANES: list[tuple[Jack, str, str]] = [
    (("Hand", "gate"), "The hand", "a gate, open or shut"),
    (("Fall", "out"), "The fall", "5 volts down to none"),
    (("Turn over", "A out"), "Turned over", "a volt is an octave"),
    (("Clock", "pulse"), "The clock", "a pulse for each strike"),
    (("Strike", "out"), "The strike", "to a third in 12 milliseconds"),
    (("Level", "A out"), "At its level", "as loud as the fall is high"),
    (("Turn over", "B out"), "By chance", "each strike a little off"),
    (("Level", "B out"), "The noise", "let through as it strikes"),
    (("Filter", "band"), "The filter", "rings at each"),
    (("Room", "left"), "The room", "and what is heard"),
]


def folded(volts: Volts, count: int) -> tuple[np.ndarray, np.ndarray]:
    """The least and the most of each of so many stretches, so that no pulse falls between two columns."""
    rows = volts[:len(volts) // count * count].reshape(count, -1)
    low, most = rows.min(1), rows.max(1)
    # Each reaches to where the one before it ended, so that a step is a line and no gap.
    return np.minimum(low, np.append(most[:1], most[:-1])), np.maximum(most, np.append(low[:1], low[:-1]))


def arcs(seconds: np.ndarray, high: float) -> Callable[[float], float]:
    """How high a ball is at a moment that touches the ground at each of these: up and down again between two, as things fall."""
    longest = float(np.diff(seconds).max(initial=1e-9))

    def height(moment: float) -> float:
        place = int(np.searchsorted(seconds, moment, side="right"))
        if place == 0 or place == len(seconds):
            return 0
        start, end = seconds[place - 1], seconds[place]
        return high * 4 * (moment - start) * (end - moment) / longest ** 2

    return height


def flight(pen: Graphics, seconds: np.ndarray, wide: float, ground: float, high: float) -> None:
    height = arcs(seconds, high)
    pen.no_fill()
    pen.stroke(PALETTE.foreground)
    pen.stroke_width(1.4)
    pen.polygon([(wide * moment / ROUND, ground - height(moment)) for moment in np.linspace(0, ROUND, int(3 * wide))], closed=False)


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
        named(pen, air - 7, "What it is", "a ball that touches at each strike")
        with pen.state():
            pen.translate(left, 0)
            flight(pen, seconds, wide, air - 7, air - 28)
        x = left + wide * np.arange(900) / 900
        for row, (jack, name, says) in enumerate(LANES):
            low, most = folded(volts[jack], 900)
            least, top = min(0.0, float(low.min())), max(float(most.max()), 0.4)
            foot, tall = air + lane * (row + 1) - 7, lane - 12
            scale = tall / (top - least)
            pen.stroke(PALETTE.foreground)
            pen.stroke_width(1.1)
            pen.lines(np.column_stack((x, foot - scale * (low - least) + 0.5, x, foot - scale * (most - least) - 0.5)))
            named(pen, foot, name, says)
            pen.text_align("right")
            digits = 0 if top >= 1 else 1
            pen.text(f"{top:.{digits}f} V", pen.width, foot - tall + 8)
            pen.text(f"{least:.{digits}f}".replace("-", "\N{MINUS SIGN}") if least < -0.1 else "0", pen.width, foot + 1)
            pen.text_align("left")

    def marked(pen: Graphics):
        wide, moment = pen.width - left - right, case.phase()
        pen.no_stroke()
        pen.fill(PALETTE.warm)
        x = left + wide * moment / ROUND
        pen.rect(x - 0.75, air - 7, 1.5, deep - air + 7)
        pen.circle(x, air - 7 - 6 - arcs(case.struck()[0], air - 28)(moment), 6)

    ruler = box(kit.timeline([(second / ROUND, "0 s" if second == 0 else f"{second}") for second in range(5)],
                           at=computed(lambda: case.phase() / ROUND)),
                margin=(4, right, 0, left))
    return box(box(canvas(draw, position="absolute", inset=0), canvas(marked, position="absolute", inset=0), position="relative", height=deep), ruler)


def ratios(seconds: np.ndarray) -> list[tuple[int, float]]:
    """Each time between two strikes, as a share of the time before it."""
    between = np.diff(seconds)
    return [(index + 2, float(after / before)) for index, (before, after) in enumerate(zip(between, between[1:]))]


CURVES = {"logarithmic": "Each time is 0.82 of the one before, to the end.", "linear": "It loses much at first, and then hardly any.",
          "exponential": "It is nearly still at once, and then will not rest."}


def by_curve(patch: tuple[Cord, ...]) -> Element:
    """The same patch with the knob of the fall at each of its three curves, as a ratio and as the ball it would be."""
    struck = {name: bounces(carried(patch, name))[0] for name in CURVES}
    chart = kit.chart({name: ratios(seconds)[:16] for name, seconds in struck.items()}, x=(1, 17), y=(0.4, 1), y_ticks=(0.4, 0.6, 0.8, 1),
                      x_ticks={2: "bounce 2", 6: "6", 10: "10", 14: "14"}, marked="logarithmic",
                      names_at={"logarithmic": 14, "linear": 2.4, "exponential": 7}, height=196)

    def ball(seconds: np.ndarray) -> Callable[[Graphics], None]:
        def draw(pen: Graphics):
            pen.no_stroke()
            pen.fill(PALETTE.sky)
            pen.rect(0, pen.height - 1, pen.width, 0.6)
            flight(pen, seconds, pen.width, pen.height - 1, pen.height - 6)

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


def elsewhere(case: Case, source: Jack | None, target: Jack, patch: tuple[Cord, ...], name: str, caption: str) -> Element:
    """The whole patch with one plug of one cord in another jack: where that is, what is heard, and at what pitches."""
    cords = tuple((source, to) if to == target else (one, to) for one, to in patch if to != target or source)
    volts = carried(cords)
    heard, (seconds, _) = volts["Mix", "out"], bounces(volts)

    def place(pen: Graphics):
        pen.scale(pen.width / WIDE)
        pen.translate(0, -110)
        pen.no_stroke()
        for jack in case.ports:
            pen.fill(PALETTE.warm if jack in (source, target) else PALETTE.sky)
            pen.circle(*case.at(jack), 16 if jack in (source, target) else 7)
        if source:
            pen.no_fill()
            pen.stroke(PALETTE.warm)
            pen.stroke_width(9)
            pen.stroke_linecap("round")
            (x, y), (to_x, to_y) = case.at(source), case.at(target)
            pen.path(shapes.curve([(x, y), ((x + to_x) / 2, max(y, to_y) + 90), (to_x, to_y)]))

    def wave(pen: Graphics):
        low, most = folded(heard, int(pen.width))
        scale = 0.48 * pen.height / max(float(np.abs(heard).max()), 1e-9)
        x = np.arange(len(low)) + 0.5
        pen.stroke(PALETTE.foreground)
        pen.stroke_width(1)
        pen.lines(np.column_stack((x, pen.height / 2 - scale * low + 0.4, x, pen.height / 2 - scale * most - 0.4)))

    between = np.diff(seconds)
    return kit.figure(
        kit.well(place, height=184, padding=0), canvas(wave, height=74), image(spectrogram(heard), width="100%", height=84, object_fit="fill"),
        kit.output({"strikes": f"{len(seconds)}", "first apart": f"{1000 * between[0]:.0f} ms", "last apart": f"{1000 * between[-1]:.0f} ms"}),
        label=name, code=f"source = {source}".replace("'", '"'), caption=caption)
