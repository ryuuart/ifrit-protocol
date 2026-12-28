"""What a specimen page has always had: every letter, and one text at the sizes it will be read at."""

from sigil import kit
from sigil.elements import Element, box, row, span, text

from .faces import FLEX
from .pen import ROSE, RULE

ROWS = ["ABCDEFGHIJKLM", "NOPQRSTUVWXYZ", "abcdefghijklm", "nopqrstuvwxyz", "0123456789½¼¾", "ÅÇÉÑÖØŞŽåçéñöøşžß", "&?!¿¡§¶†@#%‰€£$¥", "([{“‘«‹›»’”}])"]
TAKEN_APART = "noHO"        # the letters whose room the next parts are about

# Edward Johnston, Writing & Illuminating, & Lettering, 1906, pages 77 and 78.
PASSAGE = [
    "The letters of a word are fitted together so that there is a general effect of evenness.",
    " It is worth noting, however, that the white interspaces vary slightly, while the actual distances between the letters vary "
    "considerably, according to whether the adjacent strokes curve (or slant) away or are perpendicular.",
    " It is sufficient for the beginner to take care that two curved letters are made very near each other, and that two straight "
    "strokes are spaced well apart. If the curves are too far apart there will be spots of light, and where several heavy stems are "
    "made too close together, “blots” of dark, marring the evenness of the page.",
]
OTHERS = [("el", "Τα γράμματα μιας λέξης ταιριάζουν."), ("ru", "Буквы слова пригнаны друг к другу."),
          ("vi", "Các chữ cái của một từ khít vào nhau.")]


def alphabet() -> Element:
    def letter(each: str) -> Element:
        return text(each, line_height="54px", background=ROSE if each in TAKEN_APART else None)

    def line(letters: list[str]) -> Element:
        return row(map(letter, letters), justify_content="space-between", border_width=(1, 0, 0, 0), border_color=RULE, padding=(9, 0, 8),
                   font_size=48 if len(letters) < 15 else 38)

    return kit.section("Every letter", box((line(each) for each in ROWS), font_family=FLEX),
                       note="Behind n, o, H and O is the room each stands in. The parts after this take it apart.")


def reading() -> Element:
    def noted(size: int, *content: object, leading: float, **declared: object) -> Element:
        return box(text(f"{size}, on lines of {size * leading:.0f}", classes="caption"),
                   text(*content, font_family=FLEX, font_size=size, line_height=leading, text_wrap="pretty", lang="en", **declared), gap=6)

    first, middle, last = PASSAGE
    return kit.section(
        "One text at three sizes",
        noted(36, first, middle, leading=1.14, letter_spacing=-0.2),
        row(box(noted(18, span("T", initial_letter=3, font_weight=1000, letter_spacing=5), first[1:], middle, last, leading=1.36), flex_grow=1, flex_basis=0),
            box(noted(10, first, middle, last, leading=1.45),
                box((text(said, lang=language, font_family=FLEX, font_size=15, line_height=1.5) for language, said in OTHERS), margin_top=14), width=300),
            gap=30),
        note="Edward Johnston on the subject of this sheet, 1906. Each size is set in the drawing made for it.")
