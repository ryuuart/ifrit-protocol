"""Boxes out of the flow: what one is measured against, where it stands unasked, and what cuts a thing that is larger than its room."""

from typing import Any

from sigil import kit
from sigil.elements import Element, box, canvas, row, rule, text
from sigil.signals import computed
from . import lakes
from .lakes import HELD, HOLDS

FIELD, WIDE, TALL = 150, 301, 100
BORDER, PADDING = 10, 16
RED, INK, CELL, PAPER, SKY, ROSE = (getattr(kit.PALETTE, name) for name in ("warm", "figure", "cell", "background", "sky", "rose"))
AGAINST = {"outline": (2, "solid", RED)}           # round what a loose box is measured against, and what a box is too large for

STYLESHEET = [
    rule(".ground", height=FIELD, padding=12, background=CELL, font_size=11),
    rule(".pictured", width=WIDE, height=TALL, flex_shrink=0, background=PAPER),
    rule(".loose", padding=(3, 6), background=RED, color=PAPER, font_size=11, font_weight=600, line_height="14px", white_space="nowrap"),
    rule(".bar_of", height=22, flex_shrink=0, background=INK, color=PAPER, font_size=11, line_height="14px", padding=(4, 6), white_space="nowrap"),
]


def loose(week: Any) -> Element:
    """Eight fields, each with a picture of a year in one region and a name that is to stay on it."""
    def year(region: str, **placed: Any) -> Element:
        def draw(pen):
            held = HELD[region]
            step = pen.width / (len(held) - 1)
            pen.no_stroke()
            pen.fill(INK)
            pen.polygon([(0, pen.height), *((place * step, pen.height * (1 - each / HOLDS[region])) for place, each in enumerate(held)), (pen.width, pen.height)])
        return canvas(draw, position="absolute", inset=0, **placed)

    def name(region: str, **placed: Any) -> Element:
        return text(computed(lambda: f"{region}  {lakes.percent(lakes.share(week(), region))}"), classes="loose", position="absolute", **placed)

    def ground(*content: Any, **declared: Any) -> Element:
        return box(*content, classes="ground", **{"position": "relative", **declared})

    def narrow(overflow: str) -> Element:
        return row(box(box("wider than its room", classes="bar_of", width=132), width=88, height=32, background=SKY, overflow=overflow, flex_shrink=0, justify_content="center", **AGAINST),
                   text(f'"{overflow}"', classes="code"), gap=58, align_items="center")

    def short(**declared: Any) -> Element:
        return box(box("38 high", classes="bar_of", height=38), box("30 high", height=30, background=SKY, **declared), text("after it", classes="caption"),
                   height=52, width=130, **AGAINST)

    def padded(pen):
        """The room between the border and the content, and its width at the right."""
        pen.no_stroke()
        pen.fill(ROSE)
        pen.rect(0, 0, pen.width, PADDING)
        pen.rect(0, pen.height - PADDING, pen.width, PADDING)
        pen.rect(0, PADDING, PADDING, pen.height - 2 * PADDING)
        pen.rect(pen.width - PADDING, PADDING, PADDING, pen.height - 2 * PADDING)
        pen.fill(RED)
        pen.text_align("center", "middle")
        pen.text(f"{PADDING}", pen.width - PADDING / 2, pen.height / 2)
    figures = [
        ("Against its picture", 'position="absolute", right=6, bottom=6',
         ground(box(year("Valais"), name("Valais", right=6, bottom=6), classes="pictured", position="relative", **AGAINST)),
         "The picture is relative, so the name is counted from its corner and goes where it goes."),
        ("Against what is round the picture", 'position="absolute", right=6, bottom=6',
         ground(box(box(year("Grisons"), position="relative", width=WIDE, height=TALL), name("Grisons", right=6, bottom=6), classes="pictured"), **AGAINST),
         "The same name and the same words. The picture is static and is passed over, and the name has left it."),
        ("With no inset", 'position="absolute"',
         ground(box(year("Ticino"), name("Ticino"), classes="pictured", position="relative", align_items="center", justify_content="center", **AGAINST)),
         "It stands where its parent would put it alone. This one centres what it holds."),
        ("Inside the border, over the padding", 'position="absolute", left=0, top=0',
         ground(box(canvas(padded, position="absolute", inset=0), box(year("Elsewhere"), position="relative", flex_grow=1), name("Elsewhere", left=0, top=0),
                    box(position="absolute", inset=0, border=(2, "solid", RED)), classes="pictured", position="relative", border=(BORDER, "solid", SKY), padding=PADDING)),
         f"The grey border is outside its room, and the {PADDING} px of padding are in it, in pink. The red line is a box with inset=0."),
        ("In the middle, with no word for it", 'inset=0, margin="auto", width=80, height=22',
         ground(box(year("Valais"), text(computed(lambda: lakes.percent(lakes.share(week(), "Valais"))), classes="loose", position="absolute", inset=0, margin="auto", width=80, height=22, text_align="center", line_height="16px"), classes="pictured", position="relative", **AGAINST)),
         "Pulled to all four sides and too small for them, it shares what is left on each side."),
        ("Wider than its room", "overflow=…", ground(*map(narrow, ("visible", "hidden", "clip")), gap=13, justify_content="center"),
         "The room is grey, 88 wide, and the bar 132. visible lets it out; hidden and clip cut it alike."),
        ("Higher than there is room for", "height=30, overflow=…",
         ground(row(box(text('"visible"', classes="code"), short(), gap=6), box(text('"hidden"', classes="code"), short(overflow="hidden"), gap=6), gap=24)),
         "Three things in 52 px. One that cuts may shrink under what it holds, and here to nothing: on a page too full a field goes, and no word is said."),
        ("Cut by a box it is not measured against", 'overflow="hidden" on the picture, which is static',
         ground(box(box(year("Ticino"), position="relative", width=WIDE, height=TALL), name("Ticino", left=270, top=70), classes="pictured", overflow="hidden"), **AGAINST),
         "It is counted from the field, and the picture between them cuts it all the same. In CSS it would be whole."),
    ]
    return kit.comparison((kit.figure(field, label=label, code=code, caption=caption) for label, code, field, caption in figures), columns=4, row_gap=18)
