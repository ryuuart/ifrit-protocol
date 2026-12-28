"""What is set where a face lacks what is asked of it: a weight filled out, a slant sheared, a width squeezed, a letter from elsewhere."""

from functools import cache

from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, span, text
from sigil.text import families, layout

from .faces import FLEX, MACHINE, STIX, STIX_ONE
from .pen import INK, RED, drawn, filled, outline, stroked

MINCHO = "'Hiragino Mincho ProN', serif"

# What is asked, how a family that has it is told, how one that lacks it is, and the word it is shown on.
ASKED = [
    ("A bold", "font_weight=700", dict(font_family=STIX, font_weight=700), dict(font_family=STIX_ONE, font_weight=700), "Handle",
     "Every edge is moved out by as much, so the thin strokes grow like the thick, and the letters keep their room and stand closer."),
    ("An italic", 'font_style="italic"', dict(font_family=STIX, font_style="italic"), dict(font_family=STIX_ONE, font_style="italic"), "of a quay",
     "The upright letters lean by 14 degrees. A drawn italic is another hand: its a has one storey and its f a tail."),
    ("A narrow", "font_stretch=0.6, horizontal_scale=0.6", dict(font_family=FLEX, font_stretch=0.6), dict(font_family=FLEX, horizontal_scale=0.6), "Handle",
     "Squeezed, the uprights are thinned and the level strokes are not. Drawn narrow, both are as they were."),
]


def crossing() -> Element:
    """What is asked, down. Drawn, made up, and the one over the other, across."""
    size, wide, tall = 64, 280, 84

    def cell(said: str, *ways: tuple[dict, str | None]) -> Element:
        def draw(pen: Graphics) -> None:
            for style, line in ways:
                if line is None:
                    filled(pen, INK if len(ways) == 1 else "#c9c4b8")
                else:
                    stroked(pen, line, 1.4)
                drawn(pen, outline(said, font_size=size, **style), 0, 58)
                end = layout(said, font_size=size, **style).width
                stroked(pen, line or INK, 1)
                pen.line(end, 64, end, 74)

        return canvas(draw, width=wide, height=tall)

    rows = []
    for name, code, own, made, said, note in ASKED:
        lengths = [1000 * layout(said, font_size=size, **style).width / size for style in (own, made)]
        rows.append((box(text(name, font_size=13, font_weight=600), text(code.replace(", ", "\n"), classes="code"), gap=3), cell(said, (own, None)), cell(said, (made, None)), cell(said, (own, None), (made, RED)),
                     box(text(f"{lengths[0]:,.0f} drawn, {lengths[1]:,.0f} made up", font_weight=600), text(note, classes="caption"), gap=4)))
    return kit.table(rows, heads=("asked for", "drawn", "made up", "made up in red, over drawn", "how long the word is, in thousandths of the size"), left=[1, 2, 3, 4],
                     grid_template_columns=f"150px {wide}px {wide}px {wide}px 1fr")


def steps() -> Element:
    """A family of one weight asked for more and more of it: nothing until 600, and one thickening for all after."""
    def one(weight: int) -> Element:
        thickness = outline("l", font_family=STIX_ONE, font_size=1000, font_weight=weight).bounds()[2]
        made = weight > 600
        return kit.figure(text("Rg", font_family=STIX_ONE, font_size=70, font_weight=weight, line_height=1.05, color=RED if made else INK),
                          text(f"{weight}", font_weight=600, color=RED if made else INK), text(f"l is {thickness:.0f} wide", classes="caption"), gap=3)

    return kit.comparison(map(one, (400, 500, 600, 601, 700, 900)))


def leaning() -> Element:
    """The same angles asked of a family that has no slant and of one that has an axis for it."""
    angles = [-12, 0, 10, 14, 20, 30]

    def line(family: str, name: str) -> tuple:
        def lean(angle: int) -> Element:
            style = f"oblique {angle}deg" if angle else "normal"
            stuck = angle not in (0, 10) and family == FLEX
            return box(text("Rl", font_family=family, font_size=54, font_style=style, line_height=1.1, color=RED if stuck else INK), padding_left=6)

        return (text(name, padding_top=22 if family == STIX_ONE else 14), *map(lean, angles))

    return kit.table([line(STIX_ONE, "a family with no slant"), line(FLEX, "one with an axis of it, from 0 to 10")],
                     heads=("oblique by", *(f"{angle}\u00b0".replace("-", "\u2212") for angle in angles)), left=[1, 2, 3, 4, 5, 6], grid_template_columns="128px repeat(6, minmax(0px, 1fr))")


def other_ways() -> Element:
    japanese = dict(font_family=MINCHO, font_size=52, lang="ja", line_height="62px")
    machine = dict(font_size=46, line_height="62px", white_space="nowrap")

    def one(label: str, code: str, shown: Element) -> Element:
        return kit.figure(shown, text(code, classes="code"), label=label)

    return kit.comparison(
        one("Its heaviest, filled out", "font_weight=900", text("明朝体", font_weight=900, **japanese)),
        one("Only a slant may be made up", 'font_synthesis="style"', text("明朝体", font_weight=900, font_synthesis="style", **japanese)),
        one("Bars, thickened", "font_weight=700", text("SIGNAL", font_family=MACHINE, font_weight=700, **machine)),
        one("Bars, leant over", 'font_style="italic"', text("SIGNAL", font_family=MACHINE, font_style="italic", **machine)),
        one("Small letters from the next family", 'font_family="…, Roboto Flex"', text("S", span("ignal", color=RED), " 42", font_family=f"'{MACHINE}', '{FLEX}'", **machine)),
        one("Wider by hand", "horizontal_scale=1.3", text("Ragged", font_family=STIX, horizontal_scale=1.3, **machine)))


# -- Who stands in -----------------------------------------------------

LAST = ".LastResort"            # the family of this system that has a drawing, a frame with a sign in it, for every character


@cache
def drawing(said: str, family: str, lang: str, **asked: object) -> tuple[str, ...]:
    """What some characters come to in a list of families, each glyph as its outline about its own place."""
    line = layout(said, font_family=family, lang=lang, font_size=1000, **asked)
    try:
        return tuple(line.outline(glyph).to_svg() for glyph in line.glyphs)
    except ValueError:      # a family of pictures, which have no outline
        return ()


@cache
def stand_ins(said: str, lang: str, family: str = FLEX, named: str = "", **asked: object) -> list[str]:
    """Every family that draws some characters as they came out where a face lacks them, those with ``named`` in their name first.

    No layout says it, so it is found by trying. A family that lacks the characters would be stood in for like any other and
    look as if it had them, so behind each is put the one that has every character and draws none as it is written. What
    comes out as the wanted drawing is then the family's own. Two may draw a word alike, and then no one can say which it was.
    """
    if LAST not in families():
        return []
    wanted = drawing(said, family, lang, **asked)
    found = [each for each in families() if each.isascii() and not each.startswith((".", "Specimen")) and drawing(said, f"'{each}', '{LAST}'", lang, **asked) == wanted]
    return sorted(found, key=lambda each: named not in each)


def parts() -> list[Element]:
    return [
        kit.section("What is made up", crossing(), note="Drawn is a family that has it. Made up is the same roman, or the same face, asked for what it lacks."),
        kit.columns(
            kit.section("Where a weight begins to be made", steps(), note="A family of one weight, 400."),
            kit.section("How far a slant goes", leaning(), note="Red: not the angle that was asked for."), spans=(6, 6)),
        kit.section("The same of other faces", other_ways(), note="A face for Japanese at its heaviest, and the face of bars, which has one weight, no slant and no small letters."),
    ]
