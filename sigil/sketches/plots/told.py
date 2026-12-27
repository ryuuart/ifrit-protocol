"""One row told five ways, how well each is read, and a chance to be asked oneself.

How far people miss is from Jeffrey Heer and Michael Bostock, "Crowdsourcing Graphical Perception" (2010), read off their fourth figure: they
were shown two marks and said what share the one is of the other. A bar that shares its foot with the other is read by where it ends, so they
count it as a place; a length is a piece of a stack, with nothing to range it by. Tone and hue were not asked about.
"""

from itertools import accumulate
from math import sqrt
from typing import NamedTuple

from sigil import Graphics, kit, scales
from sigil.color import mix
from sigil.elements import Element, box, canvas, text
from sigil.events import PointerEvent
from sigil.plot import axis, bars, dots, label, plot, rules
from sigil.signals import computed, signal

from plots.worlds import ASH, FOLLOWED, INK, LARGE_MOONS, NAMED, PAPER, RULE, WARM, ink

MOONS = [NAMED[name] for name in LARGE_MOONS]
CHANNELS = "place", "length", "area", "tone", "hue"
MEASURES = [("Distance", "distance_km", "1,221,900 km", 2.0e6), ("Period", "period_d", "15.95 days", 30.0), ("Mass", "mass_kg", "1.345 × 10²³ kg", 1.6e23), ("Radius", "radius_km", "2,575 km", 2800.0)]
ASIDE = 28                                      # units left free after each cell of the crossing

# Log₂ of the points missed and an eighth: the mean, and the two ends of where it lies nineteen times in twenty.
MISSED = {"place": [("on one line", 1.25, 1.00, 1.50)], "length": [("across two stacks", 1.98, 1.76, 2.21), ("within one stack", 2.25, 2.01, 2.49)], "area": [("two discs", 2.64, 2.41, 2.87)]}


def points(logarithm: float) -> float:
    """What is missed, in points of a hundred."""
    return 2 ** logarithm - 0.125


def misses() -> Element:
    """How far off the answer is, over the columns it is about."""
    said = [(channel, (0 if len(found) == 1 else 26 * place - 13) - ASIDE / 2, points(mean), points(low), points(high), words) for channel, found in MISSED.items() for place, (words, mean, low, high) in enumerate(found)]

    def spans(pen: Graphics, field):
        for channel, aside, mean, low, high, words in said:
            (x, middle), (_, foot), (_, top) = (field.at(channel, value) for value in (mean, low, high))
            pen.stroke(INK)
            pen.stroke_width(1)
            pen.lines([(x + aside, foot, x + aside, top), (x + aside - 3, foot, x + aside + 3, foot), (x + aside - 3, top, x + aside + 3, top)])
            pen.no_stroke()
            pen.fill(INK)
            pen.circle(x + aside, middle, 3.4)
            right = aside > -ASIDE / 2 - 1
            pen.text_align("left" if right else "right", "middle")
            pen.text_style(font_size=17, font_weight=700, font_variant_numeric="tabular-nums")
            pen.text(f"{mean:.1f}", x + aside + (8 if right else -8), middle - 1)
            pen.text_style(font_size=10, font_weight=400)
            pen.fill(ASH)
            pen.text(words, x + aside + (8 if right else -8), middle + 14)

    return plot(axis("y", ticks=(0, 2, 4, 6, 8), grid=True, line=False, tick_size=0, margin=0, color="transparent"), spans,
                [label("not in that test", channel, 3, offset=(-ASIDE / 2, 0), color=ASH) for channel in ("tone", "hue")],
                [label(f"{value}", "place", value, text_align="right", text_baseline="bottom", offset=(-108, -1), color=ASH) for value in (0, 2, 4, 6, 8)],
                x=scales.band(CHANNELS, padding=0), y=(0, 8.4), height=150, font_size=10.5)


def told(channel: str, key: str, most: float) -> Element:
    """Seven moons by one measure, in one way of telling it. Whichever way it is, nought is nothing of it."""
    share = lambda row: row[key] / most
    hue = lambda row: f"oklch(0.68 0.1 {30 + 300 * share(row):.0f})"
    across = scales.point(LARGE_MOONS, padding=0.5)
    of = dict(x="body", y=lambda row: 0.5)
    squares = lambda paint: (bars(MOONS, x="body", y=lambda row: 0.78, base=0.22, width=26, fill=paint), dots([(FOLLOWED, 0.02)], radius=2.6, fill=WARM))
    if channel == "place":
        return plot(rules(y=0.5, stroke=RULE), dots(MOONS, x=share, y=lambda row: 0.5, radius=3.4, fill=ink), dots([(NAMED[FOLLOWED][key] / most, 0.5)], radius=3.4, fill=WARM),
                    rules(x=(0, 1), stroke=INK), x=(0, 1), y=(0, 1), height=52, margin=(0, ASIDE, 0, 0))
    if channel == "length":
        stacks = MOONS[:4], MOONS[4:]
        pieces = [(before + row[key], place, before, row) for place, stack in enumerate(stacks) for row, before in zip(stack, accumulate((row[key] for row in stack), initial=0))]
        longest = max(sum(row[key] for row in stack) for stack in stacks)
        return plot(bars([(end - longest / 200, *rest) for end, *rest in pieces], x=0, y=1, base=lambda piece: piece[2], width=17, fill=lambda piece: ink(piece[3])),
                    x=(0, longest), y=scales.band((1, 0), padding=0.1), height=52, margin=(0, ASIDE, 0, 0))
    layers = {"area": lambda: dots(MOONS, **of, radius=lambda row: 16 * sqrt(share(row)), fill=ink),
              "tone": lambda: squares(lambda row: mix(PAPER, INK, share(row))), "hue": lambda: squares(hue)}[channel]()
    return plot(layers, x=across, y=(0, 1), height=52, margin=(0, ASIDE, 0, 0))


def ways() -> Element:
    return box(
        text(""), [text(name.capitalize(), classes="label") for name in CHANNELS],
        text("Points of a hundred that are missed", classes="caption"), box(misses(), grid_column="2 / span 5"),
        [[box(text(name, classes="label"), text(reading, classes="caption", color=WARM), gap=2, align_self="center"), [told(channel, key, most) for channel in CHANNELS]] for name, key, reading, most in MEASURES],
        text(""), [text(words, classes="caption") for words in (
            "Near and far, and by how much. A bar from a common foot is read as a place.", "By how much, with no foot to share.", "More and less. How much is a guess.", "More and less, if they touch.", "Another, and never more.")],
        classes="ways")


class Pair(NamedTuple):
    """Two bodies by one measure, in one way of telling it. The question is what share the red is of the black."""

    channel: str
    measure: str
    key: str
    black: str

    @property
    def share(self) -> float:
        return NAMED[FOLLOWED][self.key] / NAMED[self.black][self.key]


PAIRS = [Pair("place", "Distance", "distance_km", "Callisto"), Pair("length", "Radius", "radius_km", "Earth"), Pair("area", "Mass", "mass_kg", "Ganymede"),
         Pair("area", "Period", "period_d", "Moon"), Pair("tone", "Radius", "radius_km", "Mars")]
TURN, SHOWS = 5.0, 2.4                          # seconds a question stays when nobody is there, and when in them its answer is


def asked(time) -> Element:
    """Five questions. The pointer sets an answer, letting go shows the true one, and what was missed is kept on a line under all of them."""
    guesses, answered, missed = [signal(None) for _ in PAIRS], [signal(False) for _ in PAIRS], signal(())
    touched = signal(False)

    def shown(place: int) -> bool:
        """Whether an answer is to be seen: once it was asked for, or by turns while nobody has touched any of them."""
        return answered[place]() if touched() else (time() - 0.5 * place) % TURN > SHOWS

    def question(place: int, pair: Pair) -> Element:
        share = pair.share

        def draw(pen: Graphics):
            wide, middle = pen.width, 40
            pen.no_stroke()
            if pair.channel == "place":
                pen.stroke(RULE)
                pen.line(0.5, middle, wide, middle)
                pen.stroke(INK)
                pen.line(0.5, middle - 8, 0.5, middle + 8)
                pen.no_stroke()
                for at, color in ((1, INK), (share, WARM)):
                    pen.fill(color)
                    pen.circle(4 + at * (wide - 12), middle, 4.5)
            elif pair.channel == "length":
                # A piece of each of two stacks. Neither the feet nor the ends are in line.
                long = 0.62 * wide
                for at, color, left, top in ((1, INK, 0.3 * wide, middle - 22), (share, WARM, 0.12 * wide, middle + 4)):
                    pen.fill(color)
                    pen.rect(left, top, at * long, 18)
                    pen.no_fill()
                    pen.stroke(ASH)
                    pen.rect(0.5, top + 0.5, wide - 1, 17)
                    pen.no_stroke()
            elif pair.channel == "area":
                for at, color, x in ((1, INK, 42), (share, WARM, 132)):
                    pen.fill(color)
                    pen.circle(x, middle, 34 * sqrt(at))
            else:
                for at, x in ((1, 6), (share, 96)):
                    pen.fill(mix(PAPER, INK, at))
                    pen.rect(x, middle - 26, 72, 52)
                pen.fill(WARM)
                pen.circle(132, middle + 34, 2.6)

        def rail(pen: Graphics):
            guess, wide = guesses[place](), pen.width - 8
            pen.stroke(INK)
            pen.stroke_width(1)
            pen.line(4, 12.5, 4 + wide, 12.5)
            pen.lines([(4 + wide * tenth / 10, 12.5, 4 + wide * tenth / 10, 17 if tenth % 5 else 20) for tenth in range(11)])
            pen.no_stroke()
            pen.text_style(font_size=9.5)
            pen.fill(ASH)
            for at, words, align in ((0, "0", "left"), (0.5, "half", "center"), (1, "all", "right")):
                pen.text_align(align, "top")
                pen.text(words, 4 + wide * at + (-3 if at == 0 else 3 if at == 1 else 0), 22)
            if guess is not None:
                pen.fill(INK)
                pen.triangle(4 + wide * guess, 12, 4 + wide * guess - 5, 3, 4 + wide * guess + 5, 3)
            if shown(place):
                pen.fill(WARM)
                pen.rect(4 + wide * share - 1.25, 2, 2.5, 18)

        def set_out(event: PointerEvent):
            event.set_pointer_capture()
            touched.set(True)
            answered[place].set(False)
            slide(event)

        def slide(event: PointerEvent):
            if event.has_pointer_capture():
                x, _ = slider.to_local(event.x, event.y)
                guesses[place].set(max(0.0, min(1.0, (x - 4) / (slider.bounds.width - 8))))

        def let_go(event: PointerEvent):
            # A press that began elsewhere may end here, and that is no answer.
            if not event.has_pointer_capture():
                return
            answered[place].set(True)
            missed.set(missed.peek() + ((place, 100 * abs(guesses[place].peek() - share)),))

        slider = canvas(rail, height=36, on_pointer_down=set_out, on_pointer_move=slide, on_pointer_up=let_go)

        def says() -> str:
            if not shown(place):
                return f"{pair.measure}. Titan, and {'the ' if pair.black == 'Moon' else ''}{pair.black}."
            guess = guesses[place]()
            return f"{100 * share:.0f} in a hundred." + (f" You said {100 * guess:.0f}." if guess is not None and touched() else "")

        return kit.figure(canvas(draw, height=78), slider, text(computed(says), classes="caption"), label=pair.channel.capitalize(), gap=4)

    def yours():
        held = missed()
        return [dots([(min(off, 42), PAIRS[place].channel) for place, off in held], radius=3.4, fill=WARM)] if held else [label("Set an answer on any of the five, and what you miss stands here.", 25, "length", color=ASH, background=PAPER, padding=(0, 8))]

    theirs = [(points(mean), channel) for channel, found in MISSED.items() for _, mean, _, _ in found]
    return box(kit.comparison(*(question(place, pair) for place, pair in enumerate(PAIRS))),
               plot(axis("x", ticks=(0, 10, 20, 30, 40), line=False, tick_size=0, tick_format=lambda off: f"{off:g} points off" if off == 40 else f"{off:g}"), axis("y", ticks=CHANNELS[:4], line=False, tick_size=0), rules(y=CHANNELS[:4], stroke=RULE),
                    dots(theirs, radius=3.4, fill=INK), computed(yours), x=(0, 42), y=scales.point(CHANNELS[3::-1]), height=96, font_size=10.5), gap=14)


def grounds() -> Element:
    """One grey twice, on two grounds."""
    def draw(pen: Graphics):
        pen.no_stroke()
        half = pen.width / 2
        for left, ground in ((0, INK), (half, "#dedacf")):
            pen.fill(ground)
            pen.rect(left, 0, half, pen.height)
        pen.fill("#8b877c")
        for middle in (half / 2, half * 1.5):
            pen.rect(middle - 32, pen.height / 2 - 32, 64, 64)

    return canvas(draw, height=150)


def stage(time) -> list[Element]:
    return [
        kit.section("One row, five ways to tell it", ways(), note="Titan in red among the seven large moons: the Moon, Io, Europa, Ganymede, Callisto, Titan, Triton.",
                    code="after Heer and Bostock, 2010, read off their figure 4"),
        kit.columns(
            kit.section("What share is the red of the black?", asked(time), minor=True, note="Drag along a line, and let go for the answer."),
            kit.section("One grey", grounds(), text("Both squares are #8b877c. A tone is read against what is round it, a place is not.", classes="caption"), minor=True),
            spans=(9, 3)),
    ]
