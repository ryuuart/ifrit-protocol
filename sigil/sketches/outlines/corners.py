"""Six words for a corner, which are places on one number. What follows an element's edge follows all of them."""

from collections.abc import Callable
from functools import partial
from math import inf, sin, sqrt, tau

from outlines.drawn import CARD, INK, RED, ROSE, code, crossing, drawing, filled, lined, small
from outlines.things import At, Plate
from sigil import kit, paths, shapes, use_time
from sigil.elements import Element, Shadow, box, column, text
from sigil.shapes import contain, inset, rounded
from sigil.signals import computed

WORDS = {"round": 1, "squircle": 2, "bevel": 0, "scoop": -1, "notch": -inf, "square": inf}      # the exponent of the curve is 2 to this power

WIDE, HIGH, TOOL = 124, 72, 26                  # of a plate, and of what the tool takes from its corner


def torn(depth: float, root: float) -> float:
    """How many times harder than its middle the end of a notch is pulled, when the card is: one and twice the root of depth over radius."""
    return 1 + 2 * sqrt(depth / root)


def six() -> Element:
    """Every word down, and what follows it across."""
    plate = {"width": WIDE, "height": HIGH, "background": CARD}
    pull = {"round": "It has no inward corner.", "squircle": "It has none, and bends more slowly.", "bevel": "None. It has two blunt ones, outward.",
            "scoop": f"{torn(6, 6):.0f} times, at two points.", "notch": f"{torn(6, 0.35):.0f} times, at a root as sharp as the rule.", "square": "None. It is bruised instead."}

    def tool(word: str) -> Element:
        whole, cut = inset(WIDE, HIGH), inset(WIDE, HIGH, corner_radius=TOOL, corner_shape=word)
        return drawing(*filled(paths.subtract(whole, cut) if word != "square" else paths.subtract(whole, whole), RED), *filled(cut, CARD), *lined(cut, INK, 1.5),
                       of=(-24, -12, WIDE + 48, HIGH + 24), height=104)

    def worn(word: str, **said) -> Element:
        return kit.well(box(**plate, border_radius=TOOL, corner_shape=WORDS[word], **said), height=112)

    def by_shape(word: str) -> Element:
        return kit.well(box(**plate, border_shape=partial(inset, corner_radius=TOOL, corner_shape=word), border=f"7px solid {INK}"), height=112)
    heads = [column(text(word, classes="label"), code(f"corner_shape={number:g}"), gap=4) for word, number in WORDS.items()]

    def row(name: str, call: str, remark: str, cell) -> tuple:
        return (column(text(name, classes="label"), code(call), small(remark), gap=5), *(cell(word) for word in WORDS))
    return crossing(heads, [
        row("What the tool takes", "border_radius=26", "In red. The radius says how far along each side it reaches, and the word what it leaves.", tool),
        row("Border and shadow", 'border="7px solid ink"', "The inner edge of the border keeps its distance from the outer one round every corner, and the shadow is the outer one again.",
            lambda word: worn(word, border=f"7px solid {INK}", box_shadow=Shadow(7, 8, 0, color=kit.PALETTE.sky))),
        row("Two lines round it", "outline_offset=7", "Red is the spread of a shadow, and past it an outline. What is hollow stays hollow.",
            lambda word: worn(word, box_shadow=Shadow(0, 0, 0, 4, RED), outline=f"1.5px solid {INK}", outline_offset=7)),
        row("Said as a shape", "partial(inset, …)", "The same six from a function. A border follows, but a shadow with a spread is refused.", by_shape),
        (column(text("How hard it is pulled", classes="label"), code("1 + 2√(depth / root)"), small("Where a card begins to tear when somebody pulls at it. A 6 mm cut, by a rule bent to 0.35 mm."), gap=5),
            *(small(words, color=RED if word in ("scoop", "notch") else INK) for word, words in pull.items())),
    ], lead=170, gap=(18, 14))


SEEDED = shapes.star(8, inner_radius=0.72)
MIXED: list[tuple[Callable[[], Callable], str]] = [
    (lambda: partial(inset, corner_radius=(26, 0), corner_shape="bevel"), "One pair across from each other: a tab."),
    (lambda: partial(inset, corner_radius=22, corner_shape=("bevel", "square")), "Two words, dealt round the four."),
    (lambda: partial(inset, corner_radius=(30, 20, 12, 4), corner_shape=("scoop", "round", "bevel", "notch")), "Four words, and four radii."),
    (lambda: partial(inset, corner_radius=((26, 10),) * 4, corner_shape="notch"), "26 along and 10 down."),
    (lambda: partial(inset, corner_radius=(26, 26, 0, 0), corner_shape="notch"), "The upper pair. The lower stays square."),
    (lambda: rounded(partial(inset, corner_radius=22, corner_shape="notch"), 5), "A rule over a rule: twelve corners, each bent 5 to either side."),
    (lambda: contain(rounded(SEEDED, 0.12)), "Corners that no box has. The length is in the star's own units."),
]


def mixed() -> Element:
    """Corners that are not all alike, over the calls that made them."""
    return kit.comparison(*(kit.figure(kit.well(box(width=WIDE, height=HIGH, background=CARD, border_shape=call(), stroke=INK, stroke_width=1.75), height=104),
                                       code=kit.source(call), caption=remark) for call, remark in MIXED), columns=7)


def moved(loop: float) -> Element:
    """A corner that goes from word to word, which it does as a number and not as a word."""
    time = use_time()
    number = computed(lambda: 3 * sin(tau * (time() / loop + 0.6845)))

    def shape() -> At:
        """The plate by the number as it is now."""
        # workaround: a number within a few hundredths of 0 but not 0 may end in a complex number inside the library, so there it is a bevel.
        return At(Plate(30, 0 if abs(number()) < 0.08 else round(number(), 3)), 3.4)

    def fan() -> list:
        """One corner by every eighth of the number, the words in ink."""
        lines = []
        for eighth in range(-24, 25):
            value = eighth / 8
            corner = inset(80, 80, corner_radius=40, corner_shape=value)
            named = value in (-1, 0, 1, 2)
            lines += lined(corner, INK if named else ROSE, 1.75 if named else 0.75)
        return lines
    return kit.columns(
        kit.figure(kit.well(box(width=470, height=208, background=CARD, border_shape=computed(shape), stroke=INK, stroke_width=2), text(computed(lambda: f"{number():+.2f}".replace("-", "−")),
                                                                                                                            position="absolute", font_size=64, font_weight=700, color=RED, font_variant_numeric="tabular-nums"),
                            height=252, position="relative"),
                   label="The number between the words", code="corner_shape=number",
                   caption="It runs from 3, which is nearly square, through round and bevel to −3, which is nearly a notch. A transition from one word to another jumps. From one number to another it goes."),
        kit.figure(drawing(*fan(), of=(-2, -2, 84, 84), height=252), label="All of them at once", code="[inset(80, 80, corner_radius=40, corner_shape=eighth / 8) for eighth in range(-24, 25)]",
                   caption="One corner tool for each eighth of the number. In ink, from without inward: squircle 2, round 1, bevel 0, scoop −1."),
        spans=(7, 5))
