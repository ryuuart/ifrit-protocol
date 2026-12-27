"""Six words for a corner, which are places on one number. What follows an element's edge follows all of them."""

from collections.abc import Callable
from functools import partial
from math import inf, sin, sqrt, tau

from outlines.drawn import ASH, CARD, INK, RED, ROSE, code, crossing, drawing, filled, lined, small
from outlines.things import At, Plate
from sigil import Path, kit, paths, shapes, use_time
from sigil.elements import Element, Shadow, box, column, text
from sigil.shapes import contain, inset, rounded
from sigil.signals import computed

WORDS = {"round": 1, "squircle": 2, "bevel": 0, "scoop": -1, "notch": -inf, "square": inf}      # the exponent of the curve is 2 to this power

WIDE, HIGH, TOOL = 124, 72, 26                  # of a plate, and of what the tool takes from its corner
DEEP, ROOT = 6, 0.35                            # mm: a cut into a card, and what the rule that made it is bent to at its end
LENS = 18                                       # the radius that the root is seen in from near


def torn(depth: float, root: float) -> float:
    """How many times harder than the rest the end of a cut in the side of a wide sheet is pulled: one and twice the root of depth over radius."""
    return 1 + 2 * sqrt(depth / root)


def _root(x: float, y: float, near: float) -> Path:
    """The card round the root of a notch, so many times as large, as far as a lens round it shows."""
    radius, far = ROOT * TOOL / DEEP * near, 2 * LENS
    taken = paths.union(Path.rect(x - far, y - far, far, far - radius), Path.rect(x - far, y - far, far - radius, far), Path.circle(x - radius, y - radius, radius))
    return paths.subtract(Path.circle(x, y, LENS), taken)


def six() -> Element:
    """Every word down, and what follows it across."""
    plate = {"width": WIDE, "height": HIGH, "background": CARD}
    tight = 3 / 2 ** 0.25                       # how many times as sharply as a circle of its radius a squircle bends at its middle
    said = {"round": "It bends alike all the way: a circle of 26.",
            "squircle": f"It begins to bend sooner and more gently, and is {tight:.1f} times as tight at its middle: a circle of {TOOL / tight:.0f}.",
            "bevel": "Two folds, both outward.", "scoop": f"{torn(6, 6):.0f} times. Its hollow is as wide as it is deep.",
            "notch": f"{torn(DEEP, ROOT):.0f} times, at a root as sharp as the rule.", "square": "Nothing is cut in. It is bruised instead."}

    def pulled(word: str) -> Element:
        """The corner from near with the circle of its sharpest bend, and a bar for how hard it is pulled there."""
        cut = inset(6 * TOOL, 6 * TOOL, corner_radius=TOOL, corner_shape=word)
        middle, radius = {"round": (TOOL, TOOL), "squircle": (TOOL * (1 - 2 ** -0.25) + TOOL / tight / sqrt(2), TOOL / tight), "scoop": (0, TOOL),
                          "notch": (TOOL - ROOT * TOOL / DEEP, ROOT * TOOL / DEEP)}.get(word, (0, None))
        times = {"scoop": torn(6, 6), "notch": torn(DEEP, ROOT)}.get(word, 1)
        inward = times > 1
        lines = [*filled(cut, CARD), *lined(cut, INK, 1.75), *(lined(Path.circle(middle, middle, radius), RED if inward else ASH, 1.25) if radius else [])]
        if word == "notch":                     # its root once more, five times as large
            near, x, y = 5, 51, 21
            lines += [*filled(Path.circle(x, y, LENS), kit.PALETTE.cell), *filled(_root(x, y, near), CARD), *lined(_root(x, y, near), INK, 1.25),
                      *lined(Path.circle(x - radius * near, y - radius * near, radius * near), RED, 1.75), *lined(Path.circle(x, y, LENS), INK, 1.25),
                      *lined(Path.line(TOOL + 1, TOOL, x - LENS + 0.4, y + 3), INK, 0.75)]
        return column(drawing(*lines, of=(-9, -6, 85, 48), height=104),
                      box(width=f"{times / torn(DEEP, ROOT):.1%}", height=9, background=RED if inward else INK), small(said[word], color=RED if inward else None), gap=6)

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
        row("How sharp, and how hard it is pulled", "1 + 2√(depth / root)",
            f"A rule cracks where it bends most sharply, and a card tears where it is cut in. The bar is for a cut {DEEP} mm deep with a root of {ROOT}, in the side of a wide sheet. "
            "Of the corner of a plate it says only which is worse.", pulled),
    ], lead=170, gap=(18, 14))


SEEDED = shapes.star(8, inner_radius=0.72)
MIXED: list[tuple[Callable[[], Callable], str]] = [
    (lambda: partial(inset, corner_radius=(26, 26, 0, 0), corner_shape="bevel"), "The upper pair: the tab of a folder."),
    (lambda: partial(inset, corner_radius=22, corner_shape=("bevel", "square")), "Two words, dealt round the four: a pair across from each other."),
    (lambda: partial(inset, corner_radius=(30, 20, 12, 4), corner_shape=("scoop", "round", "bevel", "notch")), "Four words, and four radii."),
    (lambda: partial(inset, corner_radius=((26, 10),) * 4, corner_shape="notch"), "26 along and 10 down."),
    (lambda: partial(inset, corner_radius=(0, 26, 26, 0), corner_shape="notch"), "The right pair: a tenon."),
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
