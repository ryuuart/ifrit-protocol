"""The rule of a branch: every letter that has a rule is replaced by its word, all in the same instant, and a turtle reads what comes of it."""

from math import cos, degrees, pi, radians, sin, sqrt
from typing import NamedTuple

import numpy as np

from sigil import Graphics, Path, arrange, kit, motion, use_time
from sigil.elements import Element, box, canvas, span, text
from sigil.signals import computed

from growth.drawing import ASH, FAINT, INK, PAPER, RED, RULE, broken, filled, grown, pictured, stroked, words


class Grammar(NamedTuple):
    start: str
    rules: dict[str, str]
    generations: int
    angle: float                                # the one it was written for, in degrees
    forward: str = "F"


GRAMMARS = {
    "A filling curve": Grammar("A", {"A": "-BF+AFA+FB-", "B": "+AF-BFB-FA+"}, 4, 90),
    "A coast": Grammar("F", {"F": "F+F--F+F"}, 4, 60),
    "An arrowhead": Grammar("A", {"A": "B-A-B", "B": "A+B+A"}, 6, 60, "AB"),
    "A crown": Grammar("F", {"F": "FF+[+F-F-F]-[-F+F+F]"}, 4, 25),
    "A weed": Grammar("X", {"X": "F-[[X]+X]+F[+FX]-X", "F": "FF"}, 5, 25),
}
ANGLES = (18, 25, 36, 60, 90)
CURVE, TREE = GRAMMARS["A filling curve"]._replace(generations=5), GRAMMARS["A crown"]
SPRIG = Grammar("F", {"F": "F[+F]F[-F]F"}, 4, 25.7)


def rewrite(grammar: Grammar, generations: int | None = None) -> str:
    """The word after every letter with a rule has been replaced by its rule's word, once for each generation."""
    word = grammar.start
    for _ in range(grammar.generations if generations is None else generations):
        word = word.translate(str.maketrans(grammar.rules))
    return word


class Read(NamedTuple):
    """What a turtle was at every letter, and what each line it drew grew out of."""

    at: np.ndarray                              # a place, a heading and how many brackets are open, for each letter
    held: list[tuple]                           # what the open brackets remember at each letter
    lines: np.ndarray
    letters: np.ndarray                         # which letter drew each line
    under: list[int]                            # the line that each line stands on, or -1


def read(word: str, angle: float, forward: str = "F", grows=lambda _: 1.0) -> Read:
    """Walk a word and keep the turtle's state at each letter.

    arrange.turtle says where the lines went. Where the turtle stands at a letter, what a bracket holds and what a line grew out of
    it does not say, and a branch is as thick as that makes it.
    """
    x, y, heading, on, held, said, lines, letters, under, open_ = 0.0, 0.0, -pi / 2, -1, [], [], [], [], [], []
    for index, letter in enumerate(word):
        if letter in forward:
            step = grows(index)
            to = x + step * cos(heading), y + step * sin(heading)
            lines.append((x, y, *to))
            letters.append(index)
            under.append(on)
            on, (x, y) = len(lines) - 1, to
        elif letter in "+-":
            heading += radians(angle) * (1 if letter == "+" else -1)
        elif letter == "[":
            open_.append((x, y, heading, on))
        elif letter == "]":
            x, y, heading, on = open_.pop()
        said.append((x, y, heading, len(open_)))
        held.append(tuple(open_))
    return Read(np.array(said), held, np.array(lines).reshape(-1, 4), np.array(letters), under)


def carried(under: list[int]) -> np.ndarray:
    """How many twigs each line carries. A twig carries itself."""
    twigs = np.zeros(len(under))
    for index in range(len(under) - 1, -1, -1):
        twigs[index] = max(twigs[index], 1)
        if under[index] >= 0:
            twigs[under[index]] += twigs[index]
    return twigs


def spelled(word: str, most: int | None = None) -> list:
    """A word with its brackets in red and its letters paler the more brackets they are in, cut off after ``most``."""
    greys, depth, parts, run = (INK, "#6d685f", "#9c968a", FAINT), 0, [], ""

    def end(color: str) -> None:
        nonlocal run
        if run:
            parts.append(span(run, color=color))
        run = ""
    for letter in word[:most]:
        if letter in "[]":
            end(greys[min(depth, 3)])
            depth += 1 if letter == "[" else -1
            parts.append(span(letter, color=RED))
        else:
            run += letter
    end(greys[min(depth, 3)])
    return parts


def generations() -> Element:
    """One word, generation by generation, each beside what the turtle makes of it."""
    rows = []
    for generation in range(SPRIG.generations + 1):
        word = rewrite(SPRIG, generation)
        lines = arrange.turtle(word, f"{SPRIG.angle}deg").lines

        def draw(pen: Graphics, lines=lines) -> None:
            stroked(pen, INK, 1.5 if len(lines) < 10 else 1 if len(lines) < 200 else 0.7)
            pen.lines(arrange.contain(lines, 0, 0, pen.width, pen.height, padding=3))
        most = 420
        rows += [
            text(str(generation), classes="heading"),
            text(*spelled(word, most), *([span(f" … and {len(word) - most:,} more", color=ASH)] if len(word) > most else []), font_family=kit.MONO, font_size=10, line_height=1.5,
                 overflow_wrap="anywhere"),
            text(f"{len(word):,}\n{word.count('F'):,}", classes="tiny", text_align="right", white_space="pre"),
            canvas(draw, height=(30, 44, 70, 96, 136)[generation])]
    return kit.figure(
        box(text("", classes="tiny"), text("the word", classes="tiny"), text("letters\nstrokes", classes="tiny", text_align="right", white_space="pre"), text("", classes="tiny"),
            *rows, display="grid", grid_template_columns="22px 1fr 44px 84px", gap=(9, 14), align_items="center"),
        label="One letter, five times over", code=f"F → {SPRIG.rules['F']}, {SPRIG.angle:g}°",
        caption="Every F of a word becomes the whole rule in the next, so the strokes go by fives. A bracket is red, and what is in it is paler the deeper it lies.")


def turtle_at_work(time) -> Element:
    """The turtle reading, with what its brackets hold laid in a pile beside it."""
    word = rewrite(SPRIG, 2)
    went = read(word, SPRIG.angle)
    reached = computed(lambda: min(len(word) - 1, int(grown(time()) * len(word))))
    ends = went.lines.reshape(-1, 2)

    def arrowhead(pen: Graphics, x: float, y: float, heading: float, size: float, color, hollow: bool = False) -> None:
        with pen.state():
            pen.translate(x, y)
            pen.rotate(heading)
            stroked(pen, color, 1.6) if hollow else filled(pen, color)
            pen.polygon([(size, 0), (-0.7 * size, -0.62 * size), (-0.35 * size, 0), (-0.7 * size, 0.62 * size)])

    def draw(pen: Graphics) -> None:
        k, wide = reached(), pen.width - 104
        lines = arrange.contain(went.lines, 0, 0, wide, pen.height, padding=22)
        stroked(pen, RULE, 1.4)
        pen.lines(lines)
        stroked(pen, INK, 2)
        pen.lines(lines[went.letters <= k])
        remembered = went.held[k]
        for place in remembered:
            x, y = arrange.contain([place[:2]], 0, 0, wide, pen.height, padding=22, of=ends)[0]
            stroked(pen, RED, 1.6)
            pen.circle(x, y, 7)
        x, y = arrange.contain([went.at[k, :2]], 0, 0, wide, pen.height, padding=22, of=ends)[0]
        arrowhead(pen, x, y, went.at[k, 2], 12, RED)
        left, foot = wide + 8, pen.height - 24
        words(pen, "remembered", left, foot + 14, 10, ASH)
        for depth in range(2):
            top = foot - 46 * (depth + 1)
            stroked(pen, RULE, 1)
            pen.rect(left, top, 78, 42)
            if depth < len(remembered):
                filled(pen, PAPER)
                pen.rect(left, top, 78, 42)
                arrowhead(pen, left + 20, top + 21, remembered[depth][2], 9, RED, hollow=True)
                words(pen, f"{remembered[depth][0]:.1f}, {-remembered[depth][1]:.1f}", left + 36, top + 19, 9.5)
                words(pen, f"{90 + degrees(remembered[depth][2]):.0f}°", left + 36, top + 32, 9.5)

    def said() -> str:
        letter = word[reached()]
        return {"F": "F: a step, and a line", "+": "+: a turn to the right", "-": "-: a turn to the left", "[": "[: remember where I am and which way I face",
                "]": "]: go back to what was remembered last"}[letter]
    line_of_words = text(computed(lambda: [span(word[:reached()], color=INK), span(word[reached()], color=PAPER, background=RED), span(word[reached() + 1:], color=FAINT)]),
                         font_family=kit.MONO, font_size=11.5, line_height=1.5, overflow_wrap="anywhere")
    return kit.figure(pictured(draw, 306), line_of_words, text(computed(said), font_size=12, font_weight=700, color=RED),
                      label="The turtle that reads it", caption="It knows a place and a heading, and nothing else. The bracket is a memory, a pile of both, and that is all that branching is.")


def filling(time) -> Element:
    """The curve in its first four generations, and the fifth read by the clock."""
    word = rewrite(CURVE)
    walk = arrange.turtle(word, "90deg")
    sizes = motion.random(walk.place_letters, 2.2, 7)

    def order(generation: int):
        lines = arrange.turtle(rewrite(CURVE, generation), "90deg").lines

        def draw(pen: Graphics) -> None:
            stroked(pen, INK, 1.4)
            pen.lines(arrange.contain(lines, 0, 0, pen.width, pen.height, padding=9))
        return pictured(draw, 71)

    def draw(pen: Graphics) -> None:
        shown = int(len(word) * min(1, 0.59 - 0.41 * cos((time() - 7.6) * 0.42)))
        lines = arrange.contain(walk.lines, 0, 0, pen.width, pen.height, padding=14)
        leaves = arrange.contain(walk.places, 0, 0, pen.width, pen.height, padding=14, of=walk.lines)
        met = walk.place_letters < shown
        filled(pen, FAINT)
        pen.instances(Path.circle(0, 0, 0.5), leaves[met], scale=sizes[met])
        stroked(pen, INK, 1.3)
        drawn = walk.line_letters < shown
        pen.lines(lines[drawn])
        filled(pen, RED)
        pen.circle(*lines[drawn][-1, 2:], 3.6)
    return kit.figure(
        box(box(*(order(generation) for generation in range(1, 5)), gap=8), pictured(draw, 308), display="grid", grid_template_columns="71px 1fr", gap=8),
        label="No bracket: a line that fills a square", code="A → -BF+AFA+FB-   B → +AF-BFB-FA+",
        caption="The same turtle. A and B are no steps. Where it meets one it leaves a leaf, of a size that the letter's own place settles, by motion.random.")


def pipes() -> Element:
    """One plant drawn with one pen, and with each limb as thick as what it carries."""
    went = read(rewrite(TREE, 3), TREE.angle)
    twigs = carried(went.under)

    def plain(pen: Graphics) -> None:
        stroked(pen, INK, 1.1)
        pen.lines(arrange.contain(went.lines, 0, 0, pen.width, pen.height, padding=12))

    def thick(pen: Graphics) -> None:
        lines = arrange.contain(went.lines, 0, 0, pen.width, pen.height, padding=12)
        way, wide = lines[:, 2:] - lines[:, :2], 0.72 * np.sqrt(twigs)
        filled(pen, INK)
        # A pen has one width for all its lines, so each limb is a bar laid along it, with a round at its end.
        pen.instances(Path.rect(0, -0.5, 1, 1), lines[:, :2], rotate=np.arctan2(way[:, 1], way[:, 0]), scale=np.stack([np.hypot(*way.T), wide], axis=1))
        pen.instances(Path.circle(0, 0, 0.5), lines[:, 2:], scale=wide)
        words(pen, f"{twigs[0]:.0f} twigs, and a foot", 12, 20, 10.5, ASH)
        words(pen, f"{sqrt(twigs[0]):.0f} times as thick", 12, 34, 10.5, ASH)
    return kit.figure(kit.comparison(pictured(plain, 308), pictured(thick, 308), gap=8), label="Wood is as thick as what it carries", code="area = sum of the areas it bears",
                      caption="One pen for all, and the rule that Leonardo wrote down: a limb has the area of its twigs together. Where each letter's line grew from is what the brackets say.")


def two_faults() -> list[Element]:
    word = rewrite(SPRIG, 3)
    bare = word.replace("[", "").replace("]", "")
    alone = SPRIG.start
    for _ in range(6):
        alone = alone.replace("F", SPRIG.rules["F"], 1)

    def drawing(said: str):
        lines = arrange.turtle(said, f"{SPRIG.angle}deg").lines

        def draw(pen: Graphics) -> None:
            stroked(pen, INK, 1)
            pen.lines(arrange.contain(lines, 0, 0, pen.width, pen.height, padding=12))
        return pictured(draw, 122)
    return [broken(drawing(bare), label="No memory", caption=f"The third word with its {word.count('[')} pairs of brackets left out. One line, which goes on."),
            broken(drawing(alone), label="One at a time", caption="Six letters replaced, as from 0 to 2 above, but one after another and always the first. All of it grows at the foot.")]


def crossing(time) -> Element:
    """Any grammar at any angle: the word of a row is one word."""
    cells = [text("", classes="tiny"), *(text(f"{angle}°", classes="label") for angle in ANGLES)]
    for name, grammar in GRAMMARS.items():
        word = rewrite(grammar)
        rule = "\n".join(f"{letter} → {made}" for letter, made in grammar.rules.items())
        cells.append(box(text(name, classes="label"), text(rule, classes="code", font_size=9.5, white_space="pre-wrap"),
                         text(f"{grammar.generations} generations, {len(word):,} letters", classes="tiny"), gap=4))
        for angle in ANGLES:
            own = angle == grammar.angle

            def draw(pen: Graphics, word=word, grammar=grammar, angle=angle, breathes=name == "A crown" and own) -> None:
                turned = angle + (3 * sin(time() * 0.55) if breathes else 0)
                lines = arrange.turtle(word, f"{turned}deg", forward=grammar.forward).lines
                stroked(pen, INK, 0.55 if len(lines) > 2000 else 0.8)
                pen.lines(arrange.contain(lines, 0, 0, pen.width, pen.height, padding=8))
            cells.append(pictured(draw, 106, **({"outline": (1.5, "solid", RED)} if own else {})))
    return kit.figure(box(*cells, display="grid", grid_template_columns=f"230px repeat({len(ANGLES)}, 1fr)", gap=(8, 10), align_items="start"),
                      caption="Along a row nothing is changed but the angle. In red is the one that each was written for. The crown there breathes by three degrees to each side.")


def section() -> list[Element]:
    time = use_time()
    return [kit.columns(generations(), turtle_at_work(time), spans=(8, 4)),
            box(filling(time), pipes(), box(*two_faults(), gap=14), display="grid", grid_template_columns="390px 1fr 250px", gap=20),
            crossing(time)]
